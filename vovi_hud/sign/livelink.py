"""Import iPhone/iPad ARKit face capture (Live Link Face app, CSV) into sign clips.

Why: MediaPipe gives body + hands well but its face model has no tongue channel
and misses lip/teeth gestures. A Face ID iPhone (TrueDepth + ARKit) records all
52 ARKit blendshapes incl. tongueOut and head rotation — the same channels the
VoVi renderer uses — so dictionary clips get full non-manual markers.

Recording (per sign):
  1. Laptop: `python -m vovi_hud.record_sign <gloss>` (body + hands from the webcam).
  2. iPhone, at the same time: Live Link Face app -> Live Link (ARKit) mode -> record.
     Mount the phone below the laptop camera, facing you. Blink twice firmly at the start
     (used for automatic time alignment).
  3. Export the take's CSV (Files/AirDrop) and merge:
        python -m vovi_hud.sign.livelink 회의 path/to/take.csv            # auto-align by blinks
        python -m vovi_hud.sign.livelink 회의 take.csv --offset 0.42       # or a manual offset (s)

CSV columns used: Timecode, the 52 blendshape columns (EyeBlinkLeft ... TongueOut),
HeadYaw, HeadPitch, HeadRoll. Blendshape "Left" = the signer's own left.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from . import nmm as N
from . import nonmanual as geo
from .dictionary import SignDictionary


def _timecode(tc: str, fps: float) -> float:
    """'HH:MM:SS:FF.fff' -> seconds."""
    h, m, s, f = tc.strip().split(":")
    return int(h) * 3600 + int(m) * 60 + int(s) + float(f) / fps


def read_csv(path: str | Path, fps: float = 60.0, flip_yaw: bool = False) -> tuple[np.ndarray, list[dict], list[tuple]]:
    times, chans, heads = [], [], []
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            try:
                t = _timecode(row["Timecode"], fps)
            except (KeyError, ValueError):
                continue
            d = {}
            for k, v in row.items():
                if not k or k in ("Timecode", "BlendShapeCount"):
                    continue
                name = k[0].lower() + k[1:]
                if name in N.CHANNELS:
                    try:
                        d[name] = float(v)
                    except ValueError:
                        pass
            yaw = float(row.get("HeadYaw", 0) or 0)
            heads.append(((-yaw if flip_yaw else yaw), float(row.get("HeadPitch", 0) or 0),
                          float(row.get("HeadRoll", 0) or 0)))
            times.append(t)
            chans.append(N.clean(d))
    if not times:
        raise SystemExit(f"{path}: no rows with a Timecode column — is this a Live Link Face (ARKit) CSV?")
    t = np.asarray(times)
    return t - t[0], chans, heads


def _blink_from_clip(frames: list[dict]) -> np.ndarray:
    """Blink signal from the webcam clip (eye aperture geometry), NaN where no face."""
    feats = [geo.features(f) for f in frames]
    vals = [f for f in feats if f]
    if not vals:
        return np.full(len(frames), np.nan)
    n = np.median([(f["eye_open_l"] + f["eye_open_r"]) / 2 for f in vals])
    return np.array([np.nan if f is None else 1 - ((f["eye_open_l"] + f["eye_open_r"]) / 2) / n for f in feats])


def auto_offset(frames: list[dict], fps: float, t: np.ndarray, chans: list[dict], max_lag: float = 10.0) -> float:
    """Offset (s) such that csv_time = clip_time + offset, by cross-correlating blinks."""
    a = _blink_from_clip(frames)
    grid = np.arange(0, t[-1], 1 / fps)
    b = np.interp(grid, t, [0.5 * (c["eyeBlinkLeft"] + c["eyeBlinkRight"]) for c in chans])
    a = np.nan_to_num(a - np.nanmean(a))
    b = b - b.mean()
    best, best_lag = -np.inf, 0
    for lag in range(-int(max_lag * fps), int(max_lag * fps) + 1):
        if lag >= 0:
            x, y = a[: max(0, min(len(a), len(b) - lag))], b[lag: lag + len(a)]
        else:
            x, y = a[-lag: -lag + len(b)], b[: max(0, len(a) + lag)]
        n = min(len(x), len(y))
        if n < fps:  # need at least 1 s of overlap
            continue
        score = float(np.dot(x[:n], y[:n]) / n)
        if score > best:
            best, best_lag = score, lag
    return best_lag / fps


def merge(gloss: str, csv_path: str, offset: str = "auto", fps_csv: float = 60.0, flip_yaw: bool = False) -> Path:
    dic = SignDictionary().load()
    clip = dic.clips.get(gloss)
    if clip is None:
        raise SystemExit(f"no clip '{gloss}' in {dic.root} — record it first with record_sign")
    t, chans, heads = read_csv(csv_path, fps_csv, flip_yaw)
    off = auto_offset(clip.frames, clip.fps, t, chans) if offset == "auto" else float(offset)
    covered = 0
    for i, f in enumerate(clip.frames):
        ts = i / clip.fps + off
        if 0 <= ts <= t[-1]:
            j = int(np.argmin(np.abs(t - ts)))
            f["nmm"], f["head"] = chans[j], heads[j]
            covered += 1
    clip.source = (clip.source + " + ARKit(Live Link Face)").strip(" +")
    path = dic.save(clip)
    meta = path.parent / "_sync" / f"{path.stem}.json"   # subfolder: not loaded as a clip
    meta.parent.mkdir(exist_ok=True)
    meta.write_text(json.dumps({"csv": str(csv_path), "offset_s": off, "frames_with_nmm": covered,
                                "frames": len(clip.frames)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[livelink] {gloss}: offset {off:+.2f} s, NMM on {covered}/{len(clip.frames)} frames -> {path.name}")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gloss")
    ap.add_argument("csv")
    ap.add_argument("--offset", default="auto", help="'auto' (blink alignment) or seconds")
    ap.add_argument("--csv-fps", type=float, default=60.0, help="Live Link Face timecode frame rate")
    ap.add_argument("--flip-yaw", action="store_true", help="if head turns come out mirrored")
    a = ap.parse_args()
    merge(a.gloss, a.csv, a.offset, a.csv_fps, a.flip_yaw)
