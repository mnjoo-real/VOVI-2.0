"""Render the VOVI MoveNow pitch video, frame by frame (offline, reproducible).

    ../../.venv/bin/python render.py                        # full video -> output/VOVI_MoveNow_Pitch.mp4
    ../../.venv/bin/python render.py --still s4_speech_to_sign 5.0   # one PNG for checking a moment
    ../../.venv/bin/python render.py --scene s5_sign_to_text  # one scene only (output/scene_<id>.mp4)
    ../../.venv/bin/python render.py --contact               # contact sheet of every scene (output/contact.png)
    ../../.venv/bin/python render.py --srt                   # subtitles.srt only

Everything editable lives in timeline.json (durations, beats, captions, sentences, positions,
image paths). Scenes are scenes/<id>.py: render(ctx, t, scene_cfg) -> SVG body for local time t.
Frames are SVG -> PNG with resvg (the same rasteriser as the HUD), then H.264 with PyAV.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
import time
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(HERE)

import numpy as np  # noqa: E402
import resvg_py  # noqa: E402

import signs as S  # noqa: E402
from draw import DEFS, C, W, H, caption_bar, fade, rect  # noqa: E402

FONTS = [p for p in ("/System/Library/Fonts/Avenir Next.ttc", "/System/Library/Fonts/AppleSDGothicNeo.ttc",
                     "/System/Library/Fonts/Supplemental/Arial Unicode.ttf") if os.path.exists(p)]


def load_cfg():
    return json.loads((HERE / "timeline.json").read_text(encoding="utf-8"))


def scene_starts(cfg):
    out, t = [], 0.0
    for sc in cfg["scenes"]:
        out.append(t)
        t += sc["duration"]
    return out, t


# --------------------------------------------------------------------- frames
_CTX = None
_MODS = {}


def _ctx(cfg):
    global _CTX
    if _CTX is None:
        from scenes.common import Ctx
        _CTX = Ctx(cfg)
    return _CTX


def frame_svg(cfg, si: int, t: float) -> str:
    sc = cfg["scenes"][si]
    if sc["id"] not in _MODS:
        _MODS[sc["id"]] = importlib.import_module(f"scenes.{sc['id']}")
    body = _MODS[sc["id"]].render(_ctx(cfg), t, sc)
    cap = ""
    for a, b, s in sc.get("captions", []):
        cap += caption_bar(s, fade(t, a, b, 0.2, 0.2))
    # dip to black between scenes (none before the first fade-in / after the end card)
    fd = cfg.get("fade", 0.5) / 2
    k = 1.0
    k = min(k, min(t / fd, 1.0) if fd > 0 else 1.0)
    if si < len(cfg["scenes"]) - 1:
        k = min(k, min((sc["duration"] - t) / fd, 1.0) if fd > 0 else 1.0)
    black = rect(0, 0, W, H, fill="#000000", op=1 - max(k, 0.0))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" '
            f'viewBox="0 0 {W} {H}">{DEFS}<rect width="{W}" height="{H}" fill="{C["bg"]}"/>{body}{cap}{black}</svg>')


def raster(svg: str) -> np.ndarray:
    import cv2
    png = resvg_py.svg_to_bytes(svg_string=svg, skip_system_fonts=True, font_files=FONTS)
    img = cv2.imdecode(np.frombuffer(bytes(png), np.uint8), cv2.IMREAD_COLOR)
    return img[..., ::-1]  # RGB


def _job(args):
    cfg, si, n0, n1, outdir = args
    fps = cfg["fps"]
    for n in range(n0, n1):
        p = Path(outdir) / f"{si:02d}_{n:05d}.png"
        if p.exists():
            continue
        png = resvg_py.svg_to_bytes(svg_string=frame_svg(cfg, si, n / fps), skip_system_fonts=True, font_files=FONTS)
        p.write_bytes(bytes(png))
    return n1 - n0


def render_frames(cfg, scenes: list[int], workers: int, outdir: Path):
    outdir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for si in scenes:
        n = int(round(cfg["scenes"][si]["duration"] * cfg["fps"]))
        step = 30
        jobs += [(cfg, si, a, min(a + step, n), str(outdir)) for a in range(0, n, step)]
    t0 = time.time()
    done = 0
    with get_context("spawn").Pool(workers) as pool:
        for k in pool.imap_unordered(_job, jobs):
            done += k
            print(f"\r[render] {done} frames  {time.time() - t0:.0f}s", end="", flush=True)
    print()


def encode(cfg, scenes: list[int], outdir: Path, out: Path):
    import av
    out.parent.mkdir(parents=True, exist_ok=True)
    c = av.open(str(out), "w")
    vs = c.add_stream("libx264", rate=cfg["fps"])
    vs.width, vs.height, vs.pix_fmt = W, H, "yuv420p"
    vs.options = {"crf": str(cfg.get("crf", 18)), "preset": "slow", "profile:v": "high", "movflags": "+faststart"}
    for si in scenes:
        n = int(round(cfg["scenes"][si]["duration"] * cfg["fps"]))
        for k in range(n):
            import cv2
            img = cv2.imread(str(outdir / f"{si:02d}_{k:05d}.png"), cv2.IMREAD_COLOR)[..., ::-1]
            for pkt in vs.encode(av.VideoFrame.from_ndarray(img, format="rgb24")):
                c.mux(pkt)
    for pkt in vs.encode():
        c.mux(pkt)
    c.close()
    print(f"[encode] {out}")


# --------------------------------------------------------------------- text outputs
def srt(cfg) -> str:
    starts, _ = scene_starts(cfg)
    rows = []
    for st, sc in zip(starts, cfg["scenes"]):
        for a, b, s in sc.get("captions", []):
            rows.append((st + a, st + b, s))
    rows += [(st + a, st + b, s) for st, sc in zip(starts, cfg["scenes"]) for a, b, s in sc.get("onscreen_text", [])]
    rows.sort()

    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    return "\n".join(f"{i + 1}\n{ts(a)} --> {ts(b)}\n{s}\n" for i, (a, b, s) in enumerate(rows))


def ensure_recognition(cfg):
    p = HERE / "assets" / "recognition.json"
    if p.exists():
        return
    st = cfg["story"]
    items = [(s["recog_wrtSn"], s["gloss"]) for s in st["patient_signs"]]
    res = S.recognize(items, st["recognition_model"])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("[recog]", [(r["expected"], r["top"][0]) for r in res])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scene")
    ap.add_argument("--still", nargs=2, metavar=("SCENE", "T"))
    ap.add_argument("--contact", action="store_true")
    ap.add_argument("--srt", action="store_true")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 1))
    ap.add_argument("--keep-frames", action="store_true")
    a = ap.parse_args()
    cfg = load_cfg()
    ids = [s["id"] for s in cfg["scenes"]]
    (HERE / "subtitles.srt").write_text(srt(cfg), encoding="utf-8")
    if a.srt:
        return
    ensure_recognition(cfg)
    if a.still:
        si = ids.index(a.still[0])
        from PIL import Image
        p = HERE / "output" / f"still_{a.still[0]}_{float(a.still[1]):05.2f}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(raster(frame_svg(cfg, si, float(a.still[1])))).save(p)
        print(p)
        return
    if a.contact:
        from PIL import Image
        tiles = []
        for si, sc in enumerate(cfg["scenes"]):
            for u in (0.15, 0.4, 0.65, 0.9):
                tiles.append(Image.fromarray(raster(frame_svg(cfg, si, sc["duration"] * u))).resize((480, 270)))
        sheet = Image.new("RGB", (480 * 4, 270 * len(cfg["scenes"])))
        for i, im in enumerate(tiles):
            sheet.paste(im, ((i % 4) * 480, (i // 4) * 270))
        p = HERE / "output" / "contact.png"
        sheet.save(p)
        print(p)
        return
    scenes = [ids.index(a.scene)] if a.scene else list(range(len(ids)))
    frames = HERE / "output" / "frames"
    if not a.keep_frames:
        for p in frames.glob("*.png"):
            p.unlink()
    render_frames(cfg, scenes, a.workers, frames)
    out = HERE / (cfg["output"] if not a.scene else f"output/scene_{a.scene}.mp4")
    encode(cfg, scenes, frames, out)
    if not a.keep_frames:
        for p in frames.glob("*.png"):
            p.unlink()


if __name__ == "__main__":
    main()
