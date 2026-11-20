"""Isolated-sign recognition on the ASL Citizen keypoint packs (vovi_recog.extract --pack).

    python -m vovi_recog.train --data data/aslc_recog/asl_kp_100.npz --out results/recog/t100
    python -m vovi_recog.train --data .../asl_kp_500.npz --no-face      # ablation: hands + body only

Runs on CPU (slow) or a Colab GPU (notebooks/train_recog_colab.ipynb). Self-contained:
needs only numpy + torch, so the notebook copies this file as is.

Input per frame (15 fps), after normalisation by the shoulders (centre = shoulder midpoint,
unit = shoulder width, median over the video):
    body   19 upper-body pose points (x, y)
    hands  dominant / non-dominant hand: position (x, y, z) and shape (points - wrist,
           divided by hand size), + a "hand found" flag
    face   52 blendshapes + head yaw/pitch/roll   (dropped with --no-face)
    motion frame-to-frame change of body and hand positions
Left-handed signers are mirrored so the dominant hand is always channel 0 (the hand that
is found in more frames). Missing values (hand or face not found) -> 0 after
standardisation with the training-set mean / std.

Model: linear -> 4-layer Transformer encoder (d 256) over 64 resampled frames ->
masked mean pool -> gloss. Augmentation: rotation, scale, shift, speed (random crop and
resample), hand drop-out. Split: ASL Citizen's own signer-independent train / val / test;
the checkpoint with the best val top-1 is evaluated once on test.

Outputs in --out: metrics.json (top-1 / top-5 on val and test, per epoch log),
model.pt (weights + normalisation + glosses), model.onnx + model_meta.npz (used by the HUD,
vovi_recog/live.py), confusion.npy (test).
ASL Citizen licence: research only - keep the packs and models private.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

POSE = [0, 2, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22]
L = 64                      # frames per sample after resampling


# ---------------------------------------------------------------- data
def load(path: str | Path, stabilize: bool = False, face: bool = True):
    """Clips are kept as float16 (the packs store float16 anyway) and, without face, with no
    blendshape / head columns: the 16-signer KSL packs (4-8 M frames) otherwise ran Colab out of RAM."""
    z = np.load(path)
    d = {k: z[k] for k in z.files if face or k not in ("bs", "head")}   # NpzFile re-reads on every access
    vids = []
    for i in range(len(d["label"])):
        s, n = int(d["start"][i]), int(d["length"][i])
        sl = slice(s, s + n)
        bs = d["bs"][sl].astype(np.float32) if face else np.full((n, 52), np.nan, np.float32)
        head = d["head"][sl].astype(np.float32) if face else np.full((n, 3), np.nan, np.float32)
        v = normalise(d["pose"][sl].astype(np.float32), d["lh"][sl].astype(np.float32),
                      d["rh"][sl].astype(np.float32), bs, head, stabilize)
        if not face:
            v["bs"], v["head"] = v["bs"][:, :0], v["head"][:, :0]
        vids.append({k: a.astype(np.float16) for k, a in v.items()})
    load.zero_z = bool(d["zero_z"]) if "zero_z" in d else False      # KSL packs: 2-D keypoints (hand z = 0)
    return vids, d["label"].astype(np.int64), d["split"], d["signer"], [str(g) for g in d["glosses"]]


def _smooth_track(x: np.ndarray, k: int = 5) -> np.ndarray:
    """Fill missing frames (nearest valid) and take a running median: a steady per-frame track."""
    x = x.astype(np.float64).copy()
    ok = np.isfinite(x)
    if not ok.any():
        return x
    idx = np.arange(len(x))
    x[~ok] = np.interp(idx[~ok], idx[ok], x[ok])
    pad = np.pad(x, (k // 2, k // 2), mode="edge")
    return np.array([np.median(pad[i:i + k]) for i in range(len(x))])


def normalise(pose, lh, rh, bs, head, stabilize: bool = False):
    """Shoulder frame + dominant hand first. Returns dict of float32 arrays (NaN = missing).

    stabilize: per frame instead of per clip - the shoulder midpoint, the shoulder-line angle and
    width are tracked (smoothed) and every frame is shifted, rotated and scaled to them. A camera
    that moves with the wearer's head (hearing person's glasses) then gives the same input as a
    fixed webcam (the head shake in vovi_eval.recog_viewpoint cost 15 points without it)."""
    sh = pose[:, [11, 12], :2]
    T = len(pose)
    vsh = sh[:, 0] - sh[:, 1]                                  # signer's left - right shoulder
    if stabilize and np.isfinite(vsh[:, 0]).any():
        mid = np.stack([_smooth_track(sh[:, :, i].mean(1)) for i in range(2)], 1)
        ang = _smooth_track(np.arctan2(vsh[:, 1], vsh[:, 0]))      # ~0 for an upright signer: no wrap-around
        wd = _smooth_track(np.linalg.norm(vsh, axis=1))
        wd = np.where(wd > 1e-3, wd, 0.25)
        cs, sn = np.cos(-ang), np.sin(-ang)

        def tf(p):                                             # p (T, N, 2) -> stabilised
            q = p - mid[:, None, :]
            x = cs[:, None] * q[..., 0] - sn[:, None] * q[..., 1]
            y = sn[:, None] * q[..., 0] + cs[:, None] * q[..., 1]
            return np.stack([x, y], -1) / wd[:, None, None]
        zs = wd[:, None]
    else:
        c = np.nanmedian(sh.mean(1), 0)
        w = np.nanmedian(np.linalg.norm(vsh, axis=1))
        if not np.isfinite(w) or w < 1e-3:
            w = 0.25
        if not np.all(np.isfinite(c)):
            c = np.array([0.5, 0.5], np.float32)

        def tf(p):
            return (p - c) / w
        zs = np.full((T, 1), w)
    body = tf(pose[:, POSE, :2])
    vis = pose[:, POSE, 3:4]
    body = np.where(vis > 0.3, body, np.nan)
    hands = []
    for h in (lh, rh):
        h = h.copy()
        h[..., :2] = tf(h[..., :2])
        h[..., 2] = h[..., 2] / zs
        hands.append(h)
    # MediaPipe "left" is the signer's left hand in a non-mirrored video; dominant = found more often
    found = [np.isfinite(h[:, 0, 0]).sum() for h in hands]
    if found[0] > found[1]:        # left-dominant signer -> mirror so the dominant hand is "right"
        body = body.copy()
        body[..., 0] *= -1
        hands = [hands[1], hands[0]]
        for h in hands:
            h[..., 0] *= -1
        bs = bs[:, _BS_MIRROR]
        head = head * np.array([-1, 1, -1], np.float32)
    return {"body": body.astype(np.float32), "dom": hands[1].astype(np.float32),
            "non": hands[0].astype(np.float32), "bs": bs.astype(np.float32),
            "head": head.astype(np.float32)}


# blendshape order = MediaPipe FaceLandmarker; swap the Left / Right pairs when mirroring
_BS_NAMES = ["_neutral", "browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft",
             "browOuterUpRight", "cheekPuff", "cheekSquintLeft", "cheekSquintRight", "eyeBlinkLeft",
             "eyeBlinkRight", "eyeLookDownLeft", "eyeLookDownRight", "eyeLookInLeft", "eyeLookInRight",
             "eyeLookOutLeft", "eyeLookOutRight", "eyeLookUpLeft", "eyeLookUpRight", "eyeSquintLeft",
             "eyeSquintRight", "eyeWideLeft", "eyeWideRight", "jawForward", "jawLeft", "jawOpen",
             "jawRight", "mouthClose", "mouthDimpleLeft", "mouthDimpleRight", "mouthFrownLeft",
             "mouthFrownRight", "mouthFunnel", "mouthLeft", "mouthLowerDownLeft", "mouthLowerDownRight",
             "mouthPressLeft", "mouthPressRight", "mouthPucker", "mouthRight", "mouthRollLower",
             "mouthRollUpper", "mouthShrugLower", "mouthShrugUpper", "mouthSmileLeft", "mouthSmileRight",
             "mouthStretchLeft", "mouthStretchRight", "mouthUpperUpLeft", "mouthUpperUpRight",
             "noseSneerLeft", "noseSneerRight"]


def _mirror_index():
    idx = []
    for n in _BS_NAMES:
        m = n.replace("Left", "#").replace("Right", "Left").replace("#", "Right")
        m = {"jawLeft": "jawRight", "jawRight": "jawLeft", "mouthLeft": "mouthRight",
             "mouthRight": "mouthLeft"}.get(n, m)
        idx.append(_BS_NAMES.index(m))
    return np.array(idx)


_BS_MIRROR = _mirror_index()


def _lowpass(n, sd, rng, k=8):
    x = np.convolve(rng.normal(0, 1, n + 2 * k), np.ones(k) / k, mode="same")[k:k + n]
    return x / (x.std() + 1e-9) * sd if n > 1 else np.zeros(n)


def frame_jitter(v, rng):
    """Per-frame camera shake in the shoulder frame (head-worn camera): slow random roll (sd 2 deg),
    shift (sd 0.07 shoulder widths ~ 2 % of the image) and zoom (sd 3 %)."""
    n = len(v["body"])
    a = np.radians(_lowpass(n, 2.0, rng))
    t = np.stack([_lowpass(n, 0.07, rng), _lowpass(n, 0.07, rng)], 1)
    z = 1 + _lowpass(n, 0.03, rng)
    c, s_ = np.cos(a)[:, None], np.sin(a)[:, None]

    def tf(p):
        x = (c * p[..., 0] - s_ * p[..., 1]) * z[:, None] + t[:, None, 0]
        y = (s_ * p[..., 0] + c * p[..., 1]) * z[:, None] + t[:, None, 1]
        return np.stack([x, y], -1)
    out = dict(v)
    out["body"] = tf(v["body"]).astype(np.float32)
    for k in ("dom", "non"):
        h = v[k].copy()
        h[..., :2] = tf(h[..., :2])
        out[k] = h
    return out


def augment(v, rng, jitter: bool = False, noise: float = 0.0, yaw: bool = False):
    ang = math.radians(rng.uniform(-15, 15))
    s = rng.uniform(0.85, 1.15)
    R = s * np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]], np.float32)
    t = rng.uniform(-0.1, 0.1, 2).astype(np.float32)
    if yaw:                                 # signer turned (or camera beside them): squeeze x
        R = R @ np.diag([rng.uniform(0.75, 1.0), 1.0]).astype(np.float32)
    out = dict(v)
    out["body"] = v["body"] @ R.T + t
    for k in ("dom", "non"):
        h = v[k].copy()
        h[..., :2] = h[..., :2] @ R.T + t
        h[..., 2] *= s
        if noise:                           # another tracker's keypoints (OpenPose <-> MediaPipe)
            h[..., :2] += rng.normal(0, noise, h[..., :2].shape).astype(np.float32)
        drop = rng.random(len(h)) < 0.08
        h[drop] = np.nan
        out[k] = h
    if noise:
        out["body"] = out["body"] + rng.normal(0, noise, out["body"].shape).astype(np.float32)
    return frame_jitter(out, rng) if jitter else out


def features(v, face: bool = True) -> np.ndarray:
    """(T, F) float32 with NaN for missing values."""
    T = len(v["body"])
    parts = [v["body"].reshape(T, -1)]
    for k in ("dom", "non"):
        h = v[k]
        size = np.linalg.norm(h[:, 9, :2] - h[:, 0, :2], axis=1, keepdims=True)[:, None] + 1e-6
        shape = (h - h[:, :1]) / size
        parts += [h.reshape(T, -1), shape.reshape(T, -1), np.isfinite(h[:, :1, 0]).astype(np.float32)]
    pos = np.concatenate([v["body"].reshape(T, -1), v["dom"][:, [0, 4, 8, 12, 16, 20]].reshape(T, -1),
                          v["non"][:, [0, 4, 8, 12, 16, 20]].reshape(T, -1)], 1)
    parts.append(np.diff(pos, axis=0, prepend=pos[:1]) * 15)        # per second
    if face:
        parts += [v["bs"], v["head"] / 30.0]
    return np.concatenate(parts, 1).astype(np.float32)


def resample(x: np.ndarray, rng=None) -> tuple[np.ndarray, int]:
    """Crop (augmentation) and resample to L frames. Short clips are padded, not stretched."""
    T = len(x)
    a, b = 0, T
    if rng is not None and T > 8:
        a = rng.integers(0, max(1, int(T * 0.1)) + 1)
        b = T - rng.integers(0, max(1, int(T * 0.1)) + 1)
    n = b - a
    if rng is not None:
        n = int(round(n * rng.uniform(0.8, 1.25)))      # speed change
    n = max(2, min(L, n))
    idx = np.linspace(a, b - 1, n).round().astype(int)
    out = np.zeros((L, x.shape[1]), np.float32)
    out[:n] = x[idx]
    return out, n


def f32(v):
    return {k: a.astype(np.float32) for k, a in v.items()}


class Data(torch.utils.data.Dataset):
    def __init__(self, vids, labels, mean, std, face, train, jitter=False, noise=0.0, yaw=False):
        self.v, self.y, self.mean, self.std, self.face, self.train = vids, labels, mean, std, face, train
        self.jitter, self.noise, self.yaw = jitter, noise, yaw
        self.rng = np.random.default_rng()

    def __len__(self):
        return len(self.v)

    def __getitem__(self, i):
        v = f32(self.v[i])
        v = augment(v, self.rng, self.jitter, self.noise, self.yaw) if self.train else v
        x = (features(v, self.face) - self.mean) / self.std
        x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0).clip(-8, 8)
        x, n = resample(x, self.rng if self.train else None)
        m = np.zeros(L, bool)
        m[:n] = True
        return torch.from_numpy(x), torch.from_numpy(m), int(self.y[i])

    def worker_init(self, wid):
        self.rng = np.random.default_rng(torch.initial_seed() % 2**32)


# ---------------------------------------------------------------- model
class Model(nn.Module):
    def __init__(self, f_in, n_cls, d=256, layers=4, heads=4, drop=0.2):
        super().__init__()
        self.inp = nn.Sequential(nn.Linear(f_in, d), nn.LayerNorm(d), nn.GELU(), nn.Dropout(drop))
        self.pos = nn.Parameter(torch.zeros(1, L, d))
        nn.init.normal_(self.pos, std=0.02)
        layer = nn.TransformerEncoderLayer(d, heads, 2 * d, drop, batch_first=True, norm_first=True,
                                           activation="gelu")
        self.enc = nn.TransformerEncoder(layer, layers)
        self.norm = nn.LayerNorm(d)
        self.head = nn.Sequential(nn.Dropout(0.3), nn.Linear(d, n_cls))

    def forward(self, x, m):
        h = self.enc(self.inp(x) + self.pos, src_key_padding_mask=~m)
        h = self.norm(h)
        mf = m.unsqueeze(-1).float()
        return self.head((h * mf).sum(1) / mf.sum(1).clamp(min=1))


# ---------------------------------------------------------------- ONNX
def export_onnx(model: nn.Module, f_in: int, path: Path) -> Path:
    """model.onnx with inputs x (B, 64, F) float32 and mask (B, 64) bool -> logits (B, glosses).

    Uses the TorchScript exporter (dynamo=False): since torch 2.9 the default exporter needs the
    extra package onnxscript, and without it the export failed on Colab. Needs `onnx`
    (on this Mac onnx 1.16.x: newer onnx wants protobuf >= 6, MediaPipe needs < 5)."""
    import inspect
    model = model.eval().cpu()
    kw = {"dynamo": False} if "dynamo" in inspect.signature(torch.onnx.export).parameters else {}
    torch.onnx.export(model, (torch.zeros(1, L, f_in), torch.ones(1, L, dtype=torch.bool)), str(path),
                      input_names=["x", "mask"], output_names=["logits"],
                      dynamic_axes={"x": {0: "b"}, "mask": {0: "b"}, "logits": {0: "b"}}, opset_version=17, **kw)
    return path


def export_checkpoint(ckpt: Path) -> Path:
    """model.pt -> model.onnx next to it, checked against PyTorch with onnxruntime."""
    ck = torch.load(ckpt, weights_only=False, map_location="cpu")
    model = Model(ck["f_in"], len(ck["glosses"]))
    model.load_state_dict(ck["model"])
    out = export_onnx(model, ck["f_in"], Path(ckpt).with_suffix(".onnx"))
    np.savez(Path(ckpt).with_name("model_meta.npz"), mean=ck["mean"], std=ck["std"],   # for the HUD (no torch)
             glosses=np.array(ck["glosses"]), face=np.bool_(ck["face"]), stabilize=np.bool_(ck.get("stabilize", False)),
             zero_z=np.bool_(ck.get("zero_z", False)), lang=ck.get("lang", "ASL"))
    try:
        import onnxruntime as ort
        x = torch.randn(3, L, ck["f_in"])
        m = torch.ones(3, L, dtype=torch.bool)
        m[1, 30:] = False
        m[2, 8:] = False
        got = ort.InferenceSession(str(out)).run(None, {"x": x.numpy(), "mask": m.numpy()})[0]
        with torch.no_grad():
            ref = model(x, m).numpy()
        print(f"[train] {out}: max |onnx - torch| {np.abs(got - ref).max():.1e}, "
              f"same top-1 {bool((got.argmax(1) == ref.argmax(1)).all())}", flush=True)
    except ImportError:
        print(f"[train] {out} (onnxruntime not installed: not checked)", flush=True)
    return out


# ---------------------------------------------------------------- train / eval
@torch.no_grad()
def evaluate(model, loader, dev, n_cls):
    model.eval()
    top1 = top5 = n = 0
    conf = np.zeros((n_cls, n_cls), np.int32)
    for x, m, y in loader:
        lo = model(x.to(dev), m.to(dev)).float().cpu()
        p5 = lo.topk(5, 1).indices
        top1 += (p5[:, 0] == y).sum().item()
        top5 += (p5 == y[:, None]).any(1).sum().item()
        n += len(y)
        np.add.at(conf, (y.numpy(), p5[:, 0].numpy()), 1)
    return top1 / max(n, 1), top5 / max(n, 1), conf


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data")
    ap.add_argument("--out")
    ap.add_argument("--export", nargs="+", type=Path, metavar="MODEL_PT",
                    help="only convert trained model.pt files to model.onnx")
    ap.add_argument("--epochs", type=int, default=80)
    ap.add_argument("--batch", type=int, default=128)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--no-face", action="store_true")
    ap.add_argument("--stabilize", action="store_true",
                    help="per-frame shoulder tracking (steady input from a moving, head-worn camera)")
    ap.add_argument("--jitter-aug", action="store_true", help="augment with per-frame camera shake")
    ap.add_argument("--kp-noise", type=float, default=0.0,
                    help="augment: keypoint noise, shoulder widths (other tracker / signer), e.g. 0.02")
    ap.add_argument("--yaw-aug", action="store_true", help="augment: horizontal squeeze (turned signer)")
    ap.add_argument("--lang", default=None, help="sign language label stored with the model (default: KSL for "
                    "KSL packs, else ASL)")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--limit", type=int, help="smoke test: only this many videos")
    a = ap.parse_args()
    if a.export:
        for p in a.export:
            export_checkpoint(p)
        return
    if not (a.data and a.out):
        ap.error("--data and --out are required for training")
    torch.manual_seed(a.seed)
    np.random.seed(a.seed)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    t0 = time.time()
    face = not a.no_face
    vids, y, split, signer, glosses = load(a.data, a.stabilize, face)
    if a.limit:
        keep = np.random.default_rng(0).permutation(len(y))[: a.limit]
        vids, y, split, signer = [vids[i] for i in keep], y[keep], split[keep], signer[keep]
    zero_z = getattr(load, "zero_z", False)
    lang = a.lang or ("KSL" if zero_z else "ASL")
    tr = [i for i in range(len(y)) if split[i] == "train"]
    va = [i for i in range(len(y)) if split[i] == "val"]
    te = [i for i in range(len(y)) if split[i] == "test"]
    st = tr if len(tr) <= 60000 else sorted(np.random.default_rng(0).choice(tr, 60000, replace=False))
    X = np.concatenate([features(f32(vids[i]), face) for i in st])     # normalisation stats (sample if huge)
    mean = np.nanmean(X, 0).astype(np.float32)
    std = (np.nanstd(X, 0) + 1e-3).astype(np.float32)
    mean, std = np.nan_to_num(mean), np.nan_to_num(std, nan=1.0)
    print(f"[train] {len(tr)}/{len(va)}/{len(te)} videos, {len(glosses)} glosses, {X.shape[1]} features, "
          f"face={face}, {dev}, loaded in {time.time() - t0:.0f} s", flush=True)
    X = X[:1].copy()                        # only the feature count is needed from here on (frees GBs)

    def loader(idx, train):
        ds = Data([vids[i] for i in idx], y[idx], mean, std, face, train, a.jitter_aug, a.kp_noise, a.yaw_aug)
        return torch.utils.data.DataLoader(ds, a.batch, shuffle=train, num_workers=a.workers,
                                           worker_init_fn=ds.worker_init, drop_last=train and len(idx) > a.batch,
                                           persistent_workers=a.workers > 0)

    dl_tr, dl_va, dl_te = loader(tr, True), loader(va, False), loader(te, False)
    model = Model(X.shape[1], len(glosses)).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.05)
    steps = a.epochs * len(dl_tr)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, a.lr, total_steps=steps, pct_start=0.1)
    scaler = torch.cuda.amp.GradScaler(enabled=dev == "cuda")
    log, best = [], -1.0
    for ep in range(a.epochs):
        model.train()
        tl = 0.0
        for x, m, yy in dl_tr:
            x, m, yy = x.to(dev), m.to(dev), yy.to(dev)
            with torch.autocast(dev, enabled=dev == "cuda"):
                loss = F.cross_entropy(model(x, m), yy, label_smoothing=0.1)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt)
            scaler.update()
            sched.step()
            tl += loss.item()
        v1, v5, _ = evaluate(model, dl_va, dev, len(glosses))
        log.append({"epoch": ep + 1, "loss": round(tl / len(dl_tr), 4), "val_top1": round(v1, 4),
                    "val_top5": round(v5, 4)})
        print(f"[train] ep {ep + 1:3d} loss {log[-1]['loss']:.3f} val top1 {v1:.3f} top5 {v5:.3f} "
              f"({time.time() - t0:.0f} s)", flush=True)
        if v1 > best:
            best = v1
            torch.save({"model": model.state_dict(), "mean": mean, "std": std, "glosses": glosses,
                        "stabilize": a.stabilize, "jitter_aug": a.jitter_aug, "zero_z": zero_z, "lang": lang,
                        "face": face, "f_in": X.shape[1], "epoch": ep + 1}, out / "model.pt")
    ck = torch.load(out / "model.pt", weights_only=False)
    model.load_state_dict(ck["model"])
    t1, t5, conf = evaluate(model, dl_te, dev, len(glosses))
    v1, v5, _ = evaluate(model, dl_va, dev, len(glosses))
    res = {"data": str(a.data), "glosses": len(glosses), "face": face, "best_epoch": ck["epoch"],
           "val_top1": round(v1, 4), "val_top5": round(v5, 4), "test_top1": round(t1, 4),
           "test_top5": round(t5, 4), "videos": {"train": len(tr), "val": len(va), "test": len(te)},
           "test_signers": sorted(set(signer[te].tolist())), "args": vars(a),
           "minutes": round((time.time() - t0) / 60, 1), "log": log}
    (out / "metrics.json").write_text(json.dumps(res, indent=1))
    np.save(out / "confusion.npy", conf)
    np.savez(out / "model_meta.npz", mean=mean, std=std, glosses=np.array(glosses), face=np.bool_(face),
             stabilize=np.bool_(a.stabilize), zero_z=np.bool_(zero_z), lang=lang)
    try:
        export_onnx(model, X.shape[1], out / "model.onnx")
    except Exception as e:  # noqa: BLE001
        print(f"[train] ONNX EXPORT FAILED ({type(e).__name__}: {e}) - model.pt is saved; "
              f"convert later with --export {out / 'model.pt'}", flush=True)
    print(f"[train] test top1 {t1:.3f} top5 {t5:.3f} (best val epoch {ck['epoch']}) -> {out}", flush=True)


if __name__ == "__main__":
    main()
