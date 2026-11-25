"""Per-stage latency of both translator directions, run offline on this laptop.

    .venv/bin/python -m vovi_eval.latency_stages            # -> results/latency/
    .venv/bin/python -m vovi_eval.latency_stages --n-audio 20 --n-video 10

SLP (speech -> sign avatar), the same calls vovi_hud.app makes after a VAD segment ends:
    1 Speech -> Text      VAD end wait (700 ms, fixed) + SenseVoice STT (+ Kiwi re-spacing)
                          speaker ID runs alongside STT (thread), prosody after it
    2 Gloss Mapping       GlossTranslator.translate + intensity.apply
    3 Rearranging         grammar.classify (sentence type / NMM) + SignPlayer.enqueue (timeline)
    4 Avatar Animation    first SignPlayer.tick + SvgRenderer.draw (+ JPEG for the glasses)
SLT (signing video -> text), the same calls as App.step_haptics:
    1 Video               glasses camera VGA JPEG decode (ESP32-CAM sends 640x480 JPEG)
    2 Motion Tracking     MediaPipe Holistic (complexity 1, as in training) per frame
    3 Gloss Recognition   end-of-sign wait (GAP_S, fixed) + SignRecognizer classify (onnx)
    4 Rearranging -> Text vovi_recog.sentence: KSL order -> Korean sentence, rebuilt at every sign

Speech audio: Zeroth-Korean test wavs (data/eval/zeroth). Signing video: AI-Hub REAL word
clips, front view (수어 영상_경량데이터). Wi-Fi transfer to / from the glasses is not included.
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "latency"


def ms(xs):
    xs = sorted(xs)
    if not xs:
        return {}
    p = lambda q: xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]
    return {"n": len(xs), "median_ms": round(1000 * st.median(xs), 1), "mean_ms": round(1000 * st.mean(xs), 1),
            "p95_ms": round(1000 * p(0.95), 1), "min_ms": round(1000 * xs[0], 1), "max_ms": round(1000 * xs[-1], 1)}


# ---------------------------------------------------------------------------- SLP
def bench_slp(n_audio: int, threads: int) -> dict:
    from vovi_hud import lang as LANG
    from vovi_hud.audio import SR, AudioPipeline, VadConfig
    from vovi_hud.sign import intensity
    from vovi_hud.sign.dictionary import SignDictionary
    from vovi_hud.sign.player import SignPlayer
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer

    L = LANG.get("ko")
    t = time.perf_counter()
    dic = SignDictionary(L.sign_dir).load()
    tr = L.make_translator(dic)
    L.classify("워밍업 문장입니다")
    tr.translate("워밍업 문장입니다")
    load_dict = time.perf_counter() - t

    ap = AudioPipeline("sensevoice", cpu_threads=threads, language="ko", partials=False)
    ap._load()
    try:
        from vovi_hud.speaker import SpeakerID
        spk = SpeakerID()
        spk.identify(np.zeros(SR * 2, np.float32))
    except Exception as e:  # noqa: BLE001
        print(f"[speaker] off ({e})")
        spk = None
    pool = ThreadPoolExecutor(1)

    rows = [json.loads(l) for l in open(ROOT / "data/eval/zeroth/manifest.jsonl", encoding="utf-8")]
    rows = [r for r in rows if r["duration"] <= VadConfig().max_seg_s][:n_audio]
    renderer = SvgRenderer(360, 400)
    glasses = SvgRenderer(360, 400, bare=True)
    glasses.neon = "line"
    style = PRESETS["sketch"]
    per = []
    for i, r in enumerate(rows):
        audio, sr = sf.read(ROOT / r["path"], dtype="float32")
        assert sr == SR
        # --- 1 speech -> text (as AudioPipeline._loop after vad_end)
        t0 = time.perf_counter()
        job = pool.submit(spk.identify, audio) if spk else None
        t_s0 = time.perf_counter()
        words: list = []
        text = ap.transcribe(audio, beam=2, words=words)
        t_stt = time.perf_counter() - t_s0
        t_s1 = time.perf_counter()
        if job:
            job.result()
        t_spk_wait = time.perf_counter() - t_s1
        t_p0 = time.perf_counter()
        pro = ap.emphasis(audio, text, words) if text else None
        t_pro = time.perf_counter() - t_p0
        t_text = time.perf_counter() - t0
        # speaker ID alone (it overlaps STT in the app; measured serially here for its own cost)
        t_k0 = time.perf_counter()
        if spk:
            spk.identify(audio)
        t_spk = time.perf_counter() - t_k0
        # --- 2 gloss mapping (App.handle_text)
        t1 = time.perf_counter()
        tokens = tr.translate(text)
        tokens = intensity.apply(text, tokens, "ko", (pro or {}).get("words"), (pro or {}).get("level", 1.0))
        t_gloss = time.perf_counter() - t1
        # --- 3 rearranging (sentence type / NMM + timeline)
        t2 = time.perf_counter()
        gram = L.classify(text)
        player = SignPlayer()
        player.enqueue(tokens, i, gram)
        t_arr = time.perf_counter() - t2
        # --- 4 avatar animation: first frame drawn, then steady per-frame cost
        renderer.reset_motion()
        t3 = time.perf_counter()
        frame, _, _ = player.tick()
        img, _ = renderer.draw(frame, style)
        t_first = time.perf_counter() - t3
        fr_hud, fr_gl, fr_jpg = [], [], []
        for _ in range(15):
            a = time.perf_counter()
            frame, _, _ = player.tick()
            renderer.draw(frame, style)
            b = time.perf_counter()
            gimg, _ = glasses.draw(frame, style)
            c = time.perf_counter()
            cv2.imencode(".jpg", cv2.resize(gimg, (240, 240)), [cv2.IMWRITE_JPEG_QUALITY, 70])
            d = time.perf_counter()
            fr_hud.append(b - a)
            fr_gl.append(c - b)
            fr_jpg.append(d - c)
        per.append(dict(id=r["id"], audio_s=round(len(audio) / SR, 2), text=text, n_tokens=len(tokens),
                        stt=t_stt, speaker_wait=t_spk_wait, speaker_alone=t_spk, prosody=t_pro,
                        speech_to_text=t_text, gloss=t_gloss, rearrange=t_arr, first_frame=t_first,
                        frame_hud=st.median(fr_hud), frame_glasses=st.median(fr_gl), jpeg=st.median(fr_jpg)))
        print(f"[slp {i + 1}/{len(rows)}] {per[-1]['audio_s']:5.1f}s audio  stt {1000 * t_stt:6.0f}  "
              f"gloss {1000 * t_gloss:5.1f}  arr {1000 * t_arr:5.1f}  first {1000 * t_first:5.1f} ms  | {text[:30]}")
    vad_wait = VadConfig().end_ms / 1000
    k = lambda f: [p[f] for p in per]
    e2e_text = [vad_wait + p["speech_to_text"] for p in per]
    e2e_sign = [vad_wait + p["speech_to_text"] + p["gloss"] + p["rearrange"] + p["first_frame"] for p in per]
    return {
        "setup": {"stt": "SenseVoice-Small int8 (sherpa-onnx), beam 2, Kiwi re-spacing", "stt_threads": threads,
                  "speaker_id": spk is not None, "audio": "Zeroth-Korean test", "dictionary_load_s": round(load_dict, 2),
                  "audio_s_mean": round(st.mean(k("audio_s")), 2)},
        "stages": {
            "1_speech_to_text": {
                "vad_end_wait_ms": 1000 * vad_wait,
                "stt": ms(k("stt")),
                "stt_rtf_median": round(st.median(p["stt"] / p["audio_s"] for p in per), 3),
                "speaker_id_alone (parallel to STT)": ms(k("speaker_alone")),
                "speaker_id_extra_wait": ms(k("speaker_wait")),
                "prosody": ms(k("prosody")),
                "total_after_vad_end": ms(k("speech_to_text")),
            },
            "2_gloss_mapping": ms(k("gloss")),
            "3_rearranging_sentence": ms(k("rearrange")),
            "4_avatar_animation": {
                "first_frame": ms(k("first_frame")),
                "per_frame_hud": ms(k("frame_hud")),
                "per_frame_glasses_neon": ms(k("frame_glasses")),
                "glasses_jpeg_240": ms(k("jpeg")),
            },
        },
        "end_to_end": {"speech_end_to_text": ms(e2e_text), "speech_end_to_first_sign_frame": ms(e2e_sign)},
        "per_utterance": [{kk: (round(v, 4) if isinstance(v, float) else v) for kk, v in p.items()} for p in per],
    }


# ---------------------------------------------------------------------------- SLT
def bench_slt(n_video: int) -> dict:
    from vovi_hud.vision import HolisticTracker
    from vovi_recog.live import FPS, GAP_S, SignRecognizer

    model = ROOT / "models" / "recog" / "ksl"
    rec = SignRecognizer(model)
    _orig = rec._classify

    def _timed(seg, t_end):
        a = time.perf_counter()
        r = _orig(seg, t_end)
        rec.cls_t = time.perf_counter() - a
        return r
    rec._classify = _timed
    hol = HolisticTracker(complexity=1, blendshapes=False)
    vids = sorted((ROOT / "수어 영상_경량데이터" / "원천데이터").rglob("*_F.mp4"))[:n_video]
    dec, track, per = [], [], []
    for i, v in enumerate(vids):
        cap = cv2.VideoCapture(str(v))
        src_fps = cap.get(cv2.CAP_PROP_FPS) or 30
        step = max(1, round(src_fps / FPS))
        n, t_sim, result, last_up = 0, 0.0, None, None
        rec.t_last = -1e9
        rec.active, rec.buf, rec.quiet = False, [], 0
        while True:
            ok, img = cap.read()
            if not ok:
                break
            n += 1
            if (n - 1) % step:
                continue
            img = cv2.resize(img, (640, 480))                           # ESP32-CAM VGA
            jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])[1]
            a = time.perf_counter()
            img = cv2.imdecode(jpg, cv2.IMREAD_COLOR)
            b = time.perf_counter()
            _, res = hol.process(img)
            c = time.perf_counter()
            dec.append(b - a)
            track.append(c - b)
            t_sim += 1 / FPS
            r = rec.feed_holistic(res, t_sim)
            if rec.active and rec.quiet == 0:
                last_up = t_sim
            if r is not None:
                result = r
        # hands down after the clip: empty frames until the segment closes
        empty = type("R", (), {"pose_landmarks": None, "left_hand_landmarks": None, "right_hand_landmarks": None})()
        pose_ok = rec.buf[-1][0] if rec.buf else None
        k = 0
        while result is None and rec.active and k < 30:
            t_sim += 1 / FPS
            k += 1
            if pose_ok is not None:   # body still visible, hands lowered
                nan = np.full((21, 3), np.nan, np.float32)
                result = rec.feed(pose_ok, nan, nan, t=t_sim)
            else:
                result = rec.feed_holistic(empty, t_sim)
        if result is not None:
            wait = (result.t_end - last_up) if last_up is not None else None
            per.append(dict(video=v.name, gloss=result.gloss, prob=round(result.prob, 3), frames=result.frames,
                            end_wait_s=None if wait is None else round(wait, 3), classify_s=round(rec.cls_t, 4)))
        print(f"[slt {i + 1}/{len(vids)}] {v.name}: {result.gloss if result else '-'} "
              f"{'' if result is None else f'{result.prob:.2f}'}  holistic {1000 * st.median(track[-20:]):.0f} ms/frame")
    # classifier cost on its own (the call inside the frame that closes the segment)
    cls_only = [p["classify_s"] for p in per]
    waits = [p["end_wait_s"] for p in per if p["end_wait_s"] is not None]
    # last frame of the sign: decode + tracking, then the wait for GAP_S without a raised hand
    # (frames in the wait are also tracked, so the closing frame adds one more decode + tracking), classify
    fr = st.median(dec) + st.median(track)
    e2e = [p["end_wait_s"] + fr + p["classify_s"] for p in per if p["end_wait_s"] is not None]
    return {
        "setup": {"tracker": "MediaPipe Holistic complexity 1", "recogniser": f"{model.name} (onnx, 2 threads)",
                  "glosses": len(rec.glosses), "video": "AI-Hub REAL word clips, front view, VGA, 15 fps",
                  "gap_s": GAP_S, "fps": FPS},
        "stages": {
            "1_video_jpeg_decode": ms(dec),
            "2_motion_tracking_per_frame": ms(track),
            "3_gloss_recognition": {"end_of_sign_wait": ms(waits), "classify": ms(cls_only)},
            "4_rearranging_to_text": bench_sentence(),
        },
        "end_to_end": {"sign_end_to_text": ms(e2e)},
        "per_clip": per,
    }


def bench_sentence(reps: int = 20) -> dict:
    """SentenceBuilder.add for every sign of the test sentences (what the app runs per recognised sign)."""
    import sys
    sys.path.insert(0, str(ROOT))
    from tests.test_sentence import KSL
    from vovi_recog.sentence import SentenceBuilder
    sb = SentenceBuilder("KSL")
    sb.add("워밍업", 0.0)
    xs = []
    for r in range(reps):
        for n, (gl, _) in enumerate(KSL):
            t0 = 1000.0 * (r * len(KSL) + n)          # far apart: a new sentence each time
            for i, g in enumerate(gl):
                a = time.perf_counter()
                sb.add(g, t0 + 0.5 * i)
                xs.append(time.perf_counter() - a)
    return {"per_sign_rebuild": ms(xs), "sentences": len(KSL), "pause_to_finish_s": sb.end_s,
            "note": "the display updates at every sign, so the pause only finalises (copula / history)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-audio", type=int, default=20)
    ap.add_argument("--n-video", type=int, default=10)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--only", choices=["slp", "slt"])
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"machine": "MacBook Pro, Intel i7-7820HQ (4C/8T), no GPU", "date": time.strftime("%Y-%m-%d %H:%M")}
    if a.only != "slt":
        out["slp"] = bench_slp(a.n_audio, a.threads)
    if a.only != "slp":
        out["slt"] = bench_slt(a.n_video)
    path = OUT / f"latency_stages{'_' + a.only if a.only else ''}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v.get("stages") | {"END_TO_END": v["end_to_end"]} for k, v in out.items()
                      if isinstance(v, dict) and "stages" in v}, ensure_ascii=False, indent=1))
    print(f"-> {path}")


if __name__ == "__main__":
    main()
