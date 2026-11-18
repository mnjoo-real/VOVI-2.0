"""Would sign recognition work from a camera on a hearing person's glasses?  (simulation)

    python -m vovi_eval.recog_viewpoint --track --workers 3      # video conditions (downloads clips)
    python -m vovi_eval.recog_viewpoint --report                 # all conditions -> results/recog_viewpoint/

The recogniser (models/recog/t500_noface) was trained on ASL Citizen: signers in front of their own
webcam. A glasses camera on the person they talk to differs in ways we can reproduce on the
held-out test signers (ASL Citizen test split, never seen in training):

  video (re-tracked with the same MediaPipe Holistic settings as training)
    low320        the frame scaled to 320 px wide + JPEG quality 40 (an ESP32-S3 camera stream)
    far           the signer shrunk to 0.6x inside the frame (~1.5 m instead of ~0.9 m), full resolution
    low320_far    both
  keypoints (applied to the original keypoints)
    jitter        head-worn camera: slow random roll (sd 2 deg), shift (sd 2 % of the frame) and zoom
                  (sd 3 %) per frame, low-pass filtered like head motion
    yaw15, yaw30  the camera 15 / 30 deg to the side, by rotating the 3-D keypoints about the
                  body's vertical axis (MediaPipe depth is coarse and occlusion changes are not
                  modelled -> an optimistic estimate)
    low320_far_jitter   the worst realistic case: low320_far keypoints + jitter

Accuracy = whole-clip top-1 / top-5 over the 500 signs; also the share of frames with a hand found.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from vovi_recog import extract as X

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "aslc_recog" / "viewpoint"
RES = ROOT / "results" / "recog_viewpoint"
VIDEO_CONDS = ("low320", "far", "low320_far")


def select(n: int, seed: int) -> list[dict]:
    gl = set(X.vocab(500))
    rows = [r for r in X.rows() if r["split"] == "test" and r["Gloss"] in gl and X.npz_path(r).exists()]
    random.Random(seed).shuffle(rows)
    return rows[:n]


def transform(img, cond: str):
    import cv2
    h, w = img.shape[:2]
    if "far" in cond:                                   # signer at 0.6x: shrink around the centre
        s = 0.6
        M = np.float32([[s, 0, (1 - s) * w / 2], [0, s, (1 - s) * h / 2]])
        img = cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
    if "low320" in cond:
        img = cv2.resize(img, (320, int(round(h * 320 / w))), interpolation=cv2.INTER_AREA)
        ok, j = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 40])
        img = cv2.imdecode(j, cv2.IMREAD_COLOR)
    return img


def track(path: Path, cond: str) -> dict:
    import cv2
    import mediapipe as mp
    h = mp.solutions.holistic.Holistic(model_complexity=1, smooth_landmarks=True, refine_face_landmarks=False,
                                       min_detection_confidence=0.5, min_tracking_confidence=0.5)
    cap = cv2.VideoCapture(str(path))
    P, L, R = [], [], []
    i = 0
    size = None
    try:
        while True:
            ok, img = cap.read()
            if not ok:
                break
            i += 1
            if (i - 1) % X.STEP:
                continue
            size = img.shape[:2]
            res = h.process(cv2.cvtColor(transform(img, cond), cv2.COLOR_BGR2RGB))
            P.append(X._arr(res.pose_landmarks, 33, 4))
            L.append(X._arr(res.left_hand_landmarks, 21, 3))
            R.append(X._arr(res.right_hand_landmarks, 21, 3))
    finally:
        h.close()
        cap.release()
    st = lambda a, shp: np.stack(a).astype(np.float16) if a else np.zeros((0, *shp), np.float16)  # noqa: E731
    return {"pose": st(P, (33, 4)), "lh": st(L, (21, 3)), "rh": st(R, (21, 3)),
            "src_hw": np.array(size or (0, 0))}


def _job(r):
    import tempfile
    stem = Path(r["Video file"]).stem.replace(" ", "_")
    todo = [c for c in VIDEO_CONDS if not (OUT / c / f"{stem}.npz").exists()]
    if not todo:
        return "skip"
    for attempt in range(4):
        try:
            data = X._z.read(f"ASL_Citizen/videos/{r['Video file']}")
            break
        except Exception:  # noqa: BLE001
            time.sleep(20 * (attempt + 1))
            try:
                from vovi_hud.sign.aslcitizen import URL
                X._init(URL)
            except Exception:  # noqa: BLE001
                pass
    else:
        return "download failed"
    with tempfile.NamedTemporaryFile(suffix=".mp4") as tf:
        tf.write(data)
        tf.flush()
        for c in todo:
            d = track(Path(tf.name), c)
            (OUT / c).mkdir(parents=True, exist_ok=True)
            np.savez_compressed(OUT / c / f"{stem}.npz", gloss=r["Gloss"], **d)
    return "ok"


def run_tracking(rows, workers: int):
    from vovi_hud.sign.aslcitizen import URL
    t0, done = time.time(), 0
    with Pool(workers, initializer=X._init, initargs=(URL,)) as pool:
        for st in pool.imap_unordered(_job, rows):
            done += 1
            if done % 25 == 0 or done == len(rows):
                rate = done / (time.time() - t0) * 60
                print(f"[viewpoint] {done}/{len(rows)} {rate:.1f} videos/min ETA {(len(rows) - done) / max(rate, 1e-6):.0f} min ({st})",
                      flush=True)


# ---------------------------------------------------------------- keypoint conditions
def _lowpass_noise(n, sd, rng, k=8):
    x = rng.normal(0, 1, n + 2 * k)
    x = np.convolve(x, np.ones(k) / k, mode="same")[k:-k] if n else x[:0]
    return x / (x.std() + 1e-9) * sd


def jitter(pose, lh, rh, rng):
    n = len(pose)
    roll = np.radians(_lowpass_noise(n, 2.0, rng))
    tx, ty = _lowpass_noise(n, 0.02, rng), _lowpass_noise(n, 0.02, rng)
    zm = 1 + _lowpass_noise(n, 0.03, rng)
    out = []
    for a in (pose, lh, rh):
        a = a.copy()
        xy = a[..., :2] - 0.5
        c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]
        x = (c * xy[..., 0] - s * xy[..., 1]) * zm[:, None] + 0.5 + tx[:, None]
        y = (s * xy[..., 0] + c * xy[..., 1]) * zm[:, None] + 0.5 + ty[:, None]
        a[..., 0], a[..., 1] = x, y
        out.append(a)
    return out


def yaw(pose, lh, rh, deg, aspect):
    """Rotate about the vertical axis through the mid-shoulder point. MediaPipe x is a fraction of
    the image width and z is on roughly the same scale; hand z is relative to the wrist, so the
    pose wrist depth is added."""
    t = np.radians(deg)
    cx = np.nanmean(pose[:, [11, 12], 0], 1, keepdims=True)
    cz = np.nanmean(pose[:, [11, 12], 2], 1, keepdims=True)
    def rot(a, z):
        a = a.copy()
        x = a[..., 0] - cx
        zz = z - cz                                     # MediaPipe: z on roughly the scale of x
        a[..., 0] = cx + x * np.cos(t) + zz * np.sin(t)
        return a
    p = rot(pose, pose[..., 2])
    hl = rot(lh, lh[..., 2] + pose[:, [15], 2])        # left wrist depth
    hr = rot(rh, rh[..., 2] + pose[:, [16], 2])
    return p, hl, hr


# ---------------------------------------------------------------- evaluation
def evaluate(rows, seed: int, model: str | None = None, name: str = "summary"):
    from vovi_recog.live import DEFAULT, SignRecognizer
    rec = SignRecognizer(model or DEFAULT)
    gi = {g: i for i, g in enumerate(rec.glosses)}
    nb = np.full(52, np.nan, np.float32)
    nh = np.full(3, np.nan, np.float32)
    rng = np.random.default_rng(seed)
    conds = ["original", *VIDEO_CONDS, "jitter", "yaw15", "yaw30", "low320_far_jitter"]
    stats = {c: {"top1": [], "top5": [], "hands": []} for c in conds}
    for r in rows:
        stem = Path(r["Video file"]).stem.replace(" ", "_")
        if not all((OUT / c / f"{stem}.npz").exists() for c in VIDEO_CONDS):
            continue
        y = gi[r["Gloss"]]
        o = np.load(X.npz_path(r))
        base = tuple(o[k].astype(np.float32) for k in ("pose", "lh", "rh"))
        if len(base[0]) == 0:
            continue
        aspect = 16 / 9
        clips = {"original": base}
        for c in VIDEO_CONDS:
            d = np.load(OUT / c / f"{stem}.npz")
            clips[c] = tuple(d[k].astype(np.float32) for k in ("pose", "lh", "rh"))
            hw = d["src_hw"]
            if hw[0]:
                aspect = hw[1] / hw[0]
        clips["jitter"] = tuple(jitter(*base, rng))
        clips["yaw15"] = yaw(*base, 15, aspect)
        clips["yaw30"] = yaw(*base, 30, aspect)
        clips["low320_far_jitter"] = tuple(jitter(*clips["low320_far"], rng))
        for c, (p, l, rr) in clips.items():
            T = len(p)
            if T == 0:
                stats[c]["top1"].append(0); stats[c]["top5"].append(0); stats[c]["hands"].append(0)
                continue
            pr = rec.classify_arrays(p, l, rr, np.tile(nb, (T, 1)), np.tile(nh, (T, 1)))
            top = np.argsort(-pr)[:5]
            stats[c]["top1"].append(int(top[0] == y))
            stats[c]["top5"].append(int(y in top))
            stats[c]["hands"].append(float(np.mean(np.isfinite(l[:, 0, 0]) | np.isfinite(rr[:, 0, 0]))))
    RES.mkdir(parents=True, exist_ok=True)
    out = []
    n = len(stats["original"]["top1"])
    for c in conds:
        s = stats[c]
        a1, a5 = np.array(s["top1"]), np.array(s["top5"])
        lo, hi = _wilson(a1.sum(), len(a1))
        out.append({"condition": c, "videos": len(a1), "top1": round(a1.mean(), 4), "top1_ci95": f"{lo:.3f}-{hi:.3f}",
                    "top5": round(a5.mean(), 4), "hand_frames": round(float(np.mean(s["hands"])), 3),
                    "top1_drop_pts": round(100 * (np.mean(stats["original"]["top1"]) - a1.mean()), 1)})
    with open(RES / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    (RES / f"{name}_metadata.json").write_text(json.dumps({"videos": n, "seed": seed, "model": rec.name,
                                                    "stabilize": rec.stabilize,
                                                    "date": time.strftime("%Y-%m-%d %H:%M")}, indent=1))
    for o in out:
        print(o)


def _wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=600)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--track", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--model", help="model folder (default models/recog/t500_noface)")
    ap.add_argument("--name", default="summary", help="results file name in results/recog_viewpoint/")
    a = ap.parse_args()
    rows = select(a.n, a.seed)
    print(f"[viewpoint] {len(rows)} test videos (unseen signers)", flush=True)
    if a.track:
        run_tracking(rows, a.workers)
    if a.report:
        evaluate(rows, a.seed, a.model, a.name)


if __name__ == "__main__":
    main()
