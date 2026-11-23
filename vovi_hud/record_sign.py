"""Record sign clips from the webcam into the sign dictionary.

    python -m vovi_hud.record_sign 회의 --words 회의 미팅
    python -m vovi_hud.record_sign 안녕하세요 --words 안녕하세요 안녕
    python -m vovi_hud.record_sign 지문자:ㄱ
    python -m vovi_hud.record_sign --fingerspelling        # every 지문자 jamo not recorded yet, in order

Keys: SPACE start (3 s countdown) / stop, p preview, s save, r retake, n skip (--fingerspelling), q quit.
Stand so that your head, shoulders and both hands are visible.
Use a reference such as the 국립국어원 한국수어사전 for the correct sign.
"""
from __future__ import annotations

import argparse
import time

import cv2
import numpy as np

from . import textdraw as td
from .sign.dictionary import SignClip, SignDictionary
from .sign.svgrender import PRESETS, SvgRenderer as Renderer
from .vision import HolisticTracker

PW, PH = 360, 400


def trim(frames: list[dict]) -> list[dict]:
    """Drop leading/trailing frames where no hand is visible."""
    has = [f["lh"] is not None or f["rh"] is not None for f in frames]
    if not any(has):
        return frames
    a = has.index(True)
    b = len(has) - has[::-1].index(True)
    return frames[max(0, a - 2):min(len(frames), b + 2)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gloss", nargs="?")
    ap.add_argument("--fingerspelling", action="store_true",
                    help="record the 지문자 jamo (지문자:ㄱ ...) that have no clip yet, one after another")
    ap.add_argument("--words", nargs="*", help="Korean lemmas mapped to this sign (default: gloss)")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--fps", type=float, default=25.0)
    ap.add_argument("--complexity", type=int, default=1, help="Holistic model 0/1/2 (1 = better hands)")
    args = ap.parse_args()

    dic = SignDictionary().load()
    if args.fingerspelling:
        from .sign.gloss import FS_JAMO
        queue = [f"지문자:{j}" for j in FS_JAMO if f"지문자:{j}" not in dic.clips]
        print(f"[fingerspelling] {len(FS_JAMO) - len(queue)}/{len(FS_JAMO)} recorded; to do: "
              + " ".join(g.split(":")[1] for g in queue))
        if not queue:
            return
    elif args.gloss:
        queue = [args.gloss]
    else:
        ap.error("give a gloss or --fingerspelling")
    args.gloss = queue.pop(0)
    cap = cv2.VideoCapture(args.camera, cv2.CAP_AVFOUNDATION)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    hol = HolisticTracker(args.complexity)
    ren = Renderer(PW, PH)
    state, frames, t_count, t_last, preview_i = "idle", [], 0.0, 0.0, 0
    msg = "SPACE: 녹화 시작"
    cv2.namedWindow("VoVi sign recorder", cv2.WINDOW_NORMAL)
    while True:
        ok, raw = cap.read()
        if not ok:
            break
        kpf, res = hol.process(raw)
        view = cv2.flip(raw, 1)
        now = time.monotonic()
        if state == "count" and now >= t_count:
            state, frames, t_last = "rec", [], 0.0
        if state == "rec" and kpf is not None and now - t_last >= 1.0 / args.fps - 1e-3:
            frames.append(kpf)
            t_last = now

        show = kpf
        if state == "preview" and frames:
            show = frames[preview_i % len(frames)]
            preview_i += 1
        panel, _ = ren.draw(show, PRESETS["full"])
        H, W = view.shape[:2]
        view[H - PH - 20:H - 20, W - PW - 20:W - 20] = panel

        hands = ("L" if kpf and kpf["lh"] is not None else "-") + ("R" if kpf and kpf["rh"] is not None else "-")
        top = f"[{args.gloss}]  {msg}  · 손 인식 {hands} · 프레임 {len(frames)}"
        if state == "count":
            top = f"[{args.gloss}]  {int(t_count - now) + 1}…"
        elif state == "rec":
            top = f"[{args.gloss}]  ● 녹화 중 {len(frames) / args.fps:.1f}s  (SPACE: 정지)"
            cv2.rectangle(view, (0, 0), (W - 1, H - 1), (0, 0, 255), 8)
        td.put_text(view, top, 20, 20, 26)
        cv2.imshow("VoVi sign recorder", view)
        k = cv2.waitKey(1) & 0xFF
        if k in (ord("q"), 27):
            break
        if k == ord(" "):
            if state == "rec":
                frames = trim(frames)
                state, preview_i = "preview", 0
                msg = f"{len(frames) / args.fps:.1f}s 녹화됨 · s 저장 / r 다시 / p 미리보기"
            elif state in ("idle", "preview"):
                state, t_count = "count", now + 3
        elif k == ord("r"):
            state, frames, msg = "idle", [], "SPACE: 녹화 시작"
        elif k == ord("p") and frames:
            state, preview_i = "preview", 0
        elif k == ord("s") and frames:
            words = args.words if args.words and not args.fingerspelling else [args.gloss]
            clip = SignClip(args.gloss, words, args.fps, frames, "self-recorded")
            path = dic.save(clip)
            msg = f"저장됨 → {path.name}"
            print(f"[saved] {path}  ({len(frames)} frames, words={words})")
            state = "idle"
            if args.fingerspelling:
                if not queue:
                    break
                args.gloss, frames = queue.pop(0), []
                msg = f"다음 지문자 · SPACE: 녹화 시작  (남은 {len(queue) + 1}개)"
        elif k == ord("n") and args.fingerspelling and queue:
            args.gloss, frames, state = queue.pop(0), [], "idle"
            msg = f"건너뜀 · SPACE: 녹화 시작  (남은 {len(queue) + 1}개)"
    hol.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
