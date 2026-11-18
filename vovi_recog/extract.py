"""Keypoints for sign recognition from ASL Citizen (all signers of the chosen glosses).

    python -m vovi_recog.extract --vocab              # write data/asl_recog_vocab.txt (tiers)
    python -m vovi_recog.extract --tier 500 --workers 3
    python -m vovi_recog.extract --status
    python -m vovi_recog.extract --pack 100 300 500   # -> data/aslc_recog/asl_kp_<N>.npz

Vocabulary tiers are nested (100 within 300 within 500), so accuracy vs. vocabulary size
is measured on the same signs: tier 100 = the 56 demo glosses + random glosses (seed 0),
each larger tier adds random glosses. Random, not hand-picked, so the curve is not
cherry-picked.

Per video (all train / val / test videos of a gloss, ASL Citizen's own signer-independent
split): MediaPipe Holistic (complexity 1) + FaceLandmarker blendshapes on every 2nd frame
(~15 fps; recognition does not need 30 fps and it halves the run time). Stored raw:
    pose (T,33,4) x,y,z,visibility   lh / rh (T,21,3) (NaN when the hand is not found)
    bs (T,52) face blendshapes       head (T,3) yaw/pitch/roll  (NaN when no face)
Coordinates are image-normalised; normalisation (shoulders) is done at training time.

The videos stay in the Microsoft zip (read by HTTP range); only keypoints are saved.
ASL Citizen licence: research use, no redistribution - keep the .npz files private
(your own Drive / Colab only) and delete them after the research.
"""
from __future__ import annotations

import argparse
import csv
import random
import sys
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "data" / "aslcitizen"
OUT = ROOT / "data" / "aslc_recog"
VOCAB = ROOT / "data" / "asl_recog_vocab.txt"
DEMO = ROOT / "data" / "asl_vocab_demo.txt"
TIERS = (100, 300, 500)
STEP = 2               # keep every 2nd frame (~15 fps)


def rows() -> list[dict]:
    if not all((META / f"{sp}.csv").exists() for sp in ("train", "val", "test")):
        from vovi_hud.sign.aslcitizen import URL, load_meta, open_zip      # first run on a new PC
        load_meta(open_zip(URL))
    out = []
    for split in ("train", "val", "test"):
        with open(META / f"{split}.csv", encoding="utf-8") as f:
            out += [dict(r, split=split) for r in csv.DictReader(f)]
    return out


def make_vocab(seed: int = 0) -> list[str]:
    allg = sorted({r["Gloss"] for r in rows()})
    demo = [ln.split("|")[0].strip() for ln in DEMO.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")]
    demo = [g for g in dict.fromkeys(demo) if g in allg]
    rest = [g for g in allg if g not in demo]
    random.Random(seed).shuffle(rest)
    order = demo + rest
    lines = ["# ASL Citizen glosses for recognition, in tier order (tier N = first N lines).",
             f"# 1..{len(demo)}: demo glosses (asl_vocab_demo.txt); rest: random.Random({seed}).shuffle"]
    lines += order
    VOCAB.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[recog] {VOCAB} ({len(demo)} demo + {len(rest)} random)")
    return order


def vocab(n: int) -> list[str]:
    if not VOCAB.exists():
        make_vocab()
    g = [ln.strip() for ln in VOCAB.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    return g[:n]


def npz_path(r: dict) -> Path:
    return OUT / "videos" / r["split"] / (Path(r["Video file"]).stem.replace(" ", "_") + ".npz")


# ------------------------------------------------------------------ worker
_z = None
_trk = None


def _init(src: str):
    global _z, _trk
    from vovi_hud.sign.aslcitizen import open_zip
    _z = open_zip(src)
    _trk = None


def _tracker():
    import mediapipe as mp
    from vovi_hud.vision import HolisticTracker
    h = mp.solutions.holistic.Holistic(model_complexity=1, smooth_landmarks=True, refine_face_landmarks=False,
                                       min_detection_confidence=0.5, min_tracking_confidence=0.5)
    return h, HolisticTracker._face_landmarker()


def _arr(lms, n, k):
    if lms is None:
        return np.full((n, k), np.nan, np.float32)
    if k == 4:
        return np.array([[p.x, p.y, p.z, p.visibility] for p in lms.landmark], np.float32)
    return np.array([[p.x, p.y, p.z] for p in lms.landmark], np.float32)


def track_video(path: Path) -> dict:
    import cv2
    import mediapipe as mp
    from vovi_hud.sign import nmm
    h, fl = _tracker()
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    P, L, R, B, H = [], [], [], [], []
    i, ts = 0, 0
    try:
        while True:
            ok, img = cap.read()
            if not ok:
                break
            i += 1
            if (i - 1) % STEP:
                continue
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            res = h.process(rgb)
            P.append(_arr(res.pose_landmarks, 33, 4))
            L.append(_arr(res.left_hand_landmarks, 21, 3))
            R.append(_arr(res.right_hand_landmarks, 21, 3))
            ts += int(1000 * STEP / fps)
            fr = fl.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts)
            if fr.face_blendshapes:
                B.append(np.array([c.score for c in fr.face_blendshapes[0]], np.float32))
                H.append(np.array(nmm.head_from_matrix(fr.facial_transformation_matrixes[0]), np.float32))
            else:
                B.append(np.full(52, np.nan, np.float32))
                H.append(np.full(3, np.nan, np.float32))
    finally:
        h.close()
        fl.close()
        cap.release()
    st = lambda a, shp: np.stack(a).astype(np.float16) if a else np.zeros((0, *shp), np.float16)  # noqa: E731
    return {"pose": st(P, (33, 4)), "lh": st(L, (21, 3)), "rh": st(R, (21, 3)), "bs": st(B, (52,)),
            "head": st(H, (3,)), "fps": np.float32(fps / STEP)}


def _job(args):
    r, src = args
    out = npz_path(r)
    if out.exists():
        return "skip", r["Gloss"]
    import tempfile
    for attempt in range(4):
        try:
            data = _z.read(f"ASL_Citizen/videos/{r['Video file']}")
            break
        except Exception as e:  # noqa: BLE001
            time.sleep(30 * (attempt + 1))
            try:
                _init(src)
            except Exception:  # noqa: BLE001
                pass
            err = e
    else:
        return f"download failed ({err})", r["Gloss"]
    # delete=False + close before reading: Windows cannot open a temp file a second time while it is open
    tf = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        tf.write(data)
        tf.close()
        d = track_video(Path(tf.name))
    except Exception as e:  # noqa: BLE001
        return f"track failed ({e})", r["Gloss"]
    finally:
        Path(tf.name).unlink(missing_ok=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, gloss=r["Gloss"], signer=r["Participant ID"], split=r["split"],
                        video=r["Video file"], **d)
    tmp.replace(out)
    return "ok", r["Gloss"]


def extract(n: int, workers: int, src: str, skip: int = 0):
    """skip: leave the first `skip` glosses of the tier to another computer (split the work)."""
    gl = vocab(n)[skip:]
    want = set(gl)
    rank = {g: k for k, g in enumerate(gl)}
    todo = [r for r in rows() if r["Gloss"] in want and not npz_path(r).exists()]
    todo.sort(key=lambda r: (rank[r["Gloss"]], r["split"], r["Participant ID"]))   # tier 100 first
    print(f"[recog] tier {n}{f' (glosses {skip + 1}..{n})' if skip else ''}: {len(gl)} glosses, "
          f"{len(todo)} videos to do", flush=True)
    t0, done = time.time(), 0
    with Pool(workers, initializer=_init, initargs=(src,)) as pool:
        for status, g in pool.imap(_job, [(r, src) for r in todo], chunksize=1):
            done += 1
            if status != "ok":
                print(f"[recog] {g}: {status}", flush=True)
            if done % 100 == 0 or done == len(todo):
                rate = done / (time.time() - t0) * 60
                eta = (len(todo) - done) / max(rate, 1e-6) / 60
                print(f"[recog] {done}/{len(todo)}  {rate:.1f} videos/min  ETA {eta:.1f} h", flush=True)


def status():
    have = {p.stem for p in (OUT / "videos").glob("*/*.npz")}
    allr = rows()
    for n in TIERS:
        gl = set(vocab(n))
        rs = [r for r in allr if r["Gloss"] in gl]
        k = sum(Path(r["Video file"]).stem.replace(" ", "_") in have for r in rs)
        print(f"tier {n}: {k}/{len(rs)} videos")


def pack(n: int) -> Path:
    """One file per tier: frames of all videos concatenated + per-video offsets."""
    gl = vocab(n)
    want = set(gl)
    keys = ("pose", "lh", "rh", "bs", "head")
    cat = defaultdict(list)
    meta = defaultdict(list)
    off = 0
    missing = 0
    for r in rows():
        if r["Gloss"] not in want:
            continue
        p = npz_path(r)
        if not p.exists():
            missing += 1
            continue
        d = np.load(p)
        T = len(d["pose"])
        if T == 0:
            continue
        for k in keys:
            cat[k].append(d[k])
        meta["label"].append(gl.index(r["Gloss"]))
        meta["signer"].append(r["Participant ID"])
        meta["split"].append(r["split"])
        meta["start"].append(off)
        meta["length"].append(T)
        off += T
    out = OUT / f"asl_kp_{n}.npz"
    np.savez_compressed(out, glosses=np.array(gl), fps=np.float32(30 / STEP),
                        **{k: np.concatenate(v) for k, v in cat.items()},
                        label=np.array(meta["label"], np.int16), signer=np.array(meta["signer"]),
                        split=np.array(meta["split"]), start=np.array(meta["start"], np.int64),
                        length=np.array(meta["length"], np.int32))
    print(f"[recog] {out}: {len(meta['label'])} videos, {off} frames, {out.stat().st_size / 1e6:.0f} MB"
          + (f" ({missing} videos not extracted yet)" if missing else ""))
    return out


def main():
    from vovi_hud.sign.aslcitizen import URL
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vocab", action="store_true")
    ap.add_argument("--tier", type=int, default=100)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--src", default=URL)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--pack", type=int, nargs="*")
    ap.add_argument("--limit", type=int, help="testing: only this many videos")
    ap.add_argument("--skip-first", type=int, default=0,
                    help="extract only glosses after the first N of the tier (e.g. a second PC: --tier 2731 --skip-first 800)")
    a = ap.parse_args()
    if a.vocab:
        make_vocab()
    elif a.status:
        status()
    elif a.pack is not None:
        for n in a.pack or TIERS:
            pack(n)
    else:
        if a.limit:
            global rows
            full = rows()
            gl = set(vocab(a.tier))
            sel = [r for r in full if r["Gloss"] in gl][: a.limit]
            rows = lambda: sel  # noqa: E731
        extract(a.tier, a.workers, a.src, a.skip_first)
    sys.stdout.flush()


if __name__ == "__main__":
    main()
