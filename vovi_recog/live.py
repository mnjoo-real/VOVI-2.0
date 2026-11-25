"""Live isolated-sign recognition for the HUD: camera keypoints -> sign segments -> gloss.

    rec = SignRecognizer()                       # models/recog/t500_noface (best test top-1)
    out = rec.feed_holistic(res, t)              # every camera frame (raw MediaPipe Holistic result)
    if out: print(out.gloss, out.prob, out.top)  # a finished sign

Uses the model trained by vovi_recog.train (model.onnx + model_meta.npz, onnxruntime only)
and the same input as training: MediaPipe Holistic pose / hands at ~15 fps (every 2nd frame
of 30 fps video), shoulder-normalised, dominant hand mirrored (train.normalise / features).

Segmentation (isolated signs, one at a time): in the ASL Citizen clips the hands are not
found in the first / last frame of 98 % of the videos (resting below the frame) and are found
in 85 % of mid-sign frames. So a sign starts when a hand is visible and raised (wrist above
REST_Y shoulder widths below the shoulder line) and ends after GAP_S without one; a few
empty frames are kept around it, as in the training clips. Signs shorter than MIN_FRAMES or
with a top-1 probability below MIN_PROB are not shown.

Simulated live use on 600 test-split clips (unseen signers, frame by frame with rest gaps):
whole-clip top-1 78.8 %; live segmentation + MIN_PROB 0.2 / MIN_FRAMES 5: 79.0 % correct,
84.5 % of shown results correct, 6.5 % of signs give no result, 2.3 % more than one.
(0.35 / 8: 74.2 % correct, 87.8 % precision, 19 % silent.) Classification 6 ms per sign.
ASL Citizen licence: research use - only model.onnx + model_meta.npz of the runtime models (ksl,
t500_noface) are in the private repo for the team; training data and other runs stay local.
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .train import L, features, normalise, resample

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "models" / "recog" / "t500_noface"
FPS = 15.0
REST_Y = 1.3          # wrist this many shoulder widths below the shoulder line = resting
GAP_S = 0.5           # no raised hand for this long ends a sign
PAD = 3               # empty frames kept before / after a sign (training clips have them)
MIN_FRAMES = 5
MAX_FRAMES = 90       # 6 s: longer = not an isolated sign, cut and classify
MIN_PROB = 0.2


@dataclass
class Result:
    gloss: str
    prob: float
    top: list[tuple[str, float]]
    frames: int
    t_end: float          # time the sign ended (s)
    t_done: float         # time the result was ready (s)


def _arr(lms, n, k):
    if lms is None:
        return np.full((n, k), np.nan, np.float32)
    if k == 4:
        return np.array([[p.x, p.y, p.z, p.visibility] for p in lms.landmark], np.float32)
    return np.array([[p.x, p.y, p.z] for p in lms.landmark], np.float32)


def read_vocab(path: str | Path) -> list[str]:
    """Gloss list file: one gloss per line (anything after '|' and '#' comments ignored)."""
    out = []
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        g = ln.split("#")[0].split("|")[0].strip()
        if g:
            out.append(g)
    return out


class SignRecognizer:
    def __init__(self, model_dir: str | Path = DEFAULT, threads: int = 2, vocab: list[str] | None = None):
        import onnxruntime as ort
        d = Path(model_dir)
        meta = np.load(d / "model_meta.npz")
        self.mean, self.std = meta["mean"], meta["std"]
        self.glosses = [str(g) for g in meta["glosses"]]
        self.face = bool(meta["face"])
        self.stabilize = bool(meta["stabilize"]) if "stabilize" in meta.files else False   # per-frame shoulder frame
        self.zero_z = bool(meta["zero_z"]) if "zero_z" in meta.files else False   # KSL: trained on 2-D keypoints
        self.lang = str(meta["lang"]) if "lang" in meta.files else "ASL"
        so = ort.SessionOptions()
        so.intra_op_num_threads = threads
        self.sess = ort.InferenceSession(str(d / "model.onnx"), so, providers=["CPUExecutionProvider"])
        self.name = d.name
        # optional: only these signs can be the answer (a conversation vocabulary instead of all 500:
        # rare signs like PHILOSOPHY / SHARK1 no longer win over HELLO). Unknown names are ignored.
        self.allowed = None
        if vocab:
            idx = {g: i for i, g in enumerate(self.glosses)}
            keep = [idx[v] for v in vocab if v in idx]
            if keep:
                self.allowed = np.zeros(len(self.glosses), bool)
                self.allowed[keep] = True
        self.buf: list[tuple] = []          # frames of the current sign (incl. leading pad)
        self.pre: deque = deque(maxlen=PAD)
        self.active = False
        self.quiet = 0
        self.t_last = -1e9
        self.last: Result | None = None

    # ---------------------------------------------------------------- input
    def feed_holistic(self, res, t: float | None = None) -> Result | None:
        """Raw MediaPipe Holistic result of one camera frame (unmirrored image)."""
        return self.feed(_arr(res.pose_landmarks, 33, 4), _arr(res.left_hand_landmarks, 21, 3),
                         _arr(res.right_hand_landmarks, 21, 3), t=t)

    def feed(self, pose, lh, rh, bs=None, head=None, t: float | None = None) -> Result | None:
        t = time.monotonic() if t is None else t
        if t - self.t_last < 1 / FPS - 0.01:          # keep ~15 fps like the training data
            return None
        self.t_last = t
        bs = np.full(52, np.nan, np.float32) if bs is None else bs
        head = np.full(3, np.nan, np.float32) if head is None else head
        fr = (pose, lh, rh, bs, head)
        up = self._raised(pose, lh, rh)
        if not self.active:
            if up:
                self.active, self.quiet = True, 0
                self.buf = list(self.pre) + [fr]
                self.pre.clear()
            else:
                self.pre.append(fr)
            return None
        self.buf.append(fr)
        self.quiet = 0 if up else self.quiet + 1
        if self.quiet >= GAP_S * FPS or len(self.buf) >= MAX_FRAMES:
            n_keep = len(self.buf) - max(0, self.quiet - PAD)
            seg = self.buf[:n_keep]
            self.active, self.buf, self.quiet = False, [], 0
            return self._classify(seg, t)
        return None

    @staticmethod
    def _raised(pose, lh, rh) -> bool:
        sh = pose[[11, 12], :2]
        if not np.all(np.isfinite(sh)):
            return False
        w = float(np.linalg.norm(sh[0] - sh[1]))
        if w < 1e-3:
            return False
        y0 = float(sh[:, 1].mean())
        return any(np.isfinite(h[0, 1]) and (h[0, 1] - y0) / w < REST_Y for h in (lh, rh))

    # ------------------------------------------------------------- classify
    def classify_arrays(self, pose, lh, rh, bs, head) -> np.ndarray:
        """Softmax over glosses for one clip (T frames)."""
        if self.zero_z:
            lh, rh = lh.astype(np.float32).copy(), rh.astype(np.float32).copy()
            lh[..., 2] = np.where(np.isfinite(lh[..., 0]), 0, np.nan)
            rh[..., 2] = np.where(np.isfinite(rh[..., 0]), 0, np.nan)
        v = normalise(pose.astype(np.float32), lh.astype(np.float32), rh.astype(np.float32),
                      bs.astype(np.float32), head.astype(np.float32), self.stabilize)
        x = (features(v, self.face) - self.mean) / self.std
        x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0).clip(-8, 8)
        x, n = resample(x)
        m = np.zeros((1, L), bool)
        m[0, :n] = True
        lo = self.sess.run(None, {"x": x[None].astype(np.float32), "mask": m})[0][0]
        e = np.exp(lo - lo.max())
        if self.allowed is not None:
            e = np.where(self.allowed, e, 0.0)
        return e / e.sum()

    def _classify(self, seg, t_end) -> Result | None:
        hands = sum(np.isfinite(f[1][0, 0]) or np.isfinite(f[2][0, 0]) for f in seg)
        if hands < MIN_FRAMES:
            return None
        p = self.classify_arrays(*(np.stack([f[i] for f in seg]) for i in range(5)))
        top = np.argsort(-p)[:3]
        r = Result(self.glosses[top[0]], float(p[top[0]]), [(self.glosses[i], float(p[i])) for i in top],
                   len(seg), t_end, time.monotonic())
        if r.prob < MIN_PROB:
            return None
        self.last = r
        return r
