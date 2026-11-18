"""ASL pointing signs (IX) built from a recorded index-finger handshape.

ASL Citizen has no IT / SHE / THIS clip. In ASL these are not separate words but pointing:
    he / her / him / she   index finger pointing to the side, to where the person is
                           (Gallaudet Dictionary of ASL, Valli 2005, p.212: one sign for all four)
    it                     the same third-person point (ASL pronouns do not mark gender or
                           animacy); the "dummy" it of "it is hot" is not signed at all
    this                   index finger pointing down in front of the body (Gallaudet p.475)

The handshape and the arm's timing come from the YOU clip (index finger extended, a
pointing sign); only where the hand goes and which way the finger points are changed:
during the sign the wrist is moved to the target and the hand is rotated (in the image
plane, around the wrist) so the index finger points in the target direction.
"""
from __future__ import annotations

import numpy as np

from . import keypoints as kp
from .dictionary import SignClip
from .timing import segments

INDEX_MCP, INDEX_TIP = 5, 8

# target wrist (x as a multiple of the dominant side, y) and pointing direction, shoulder-normalised
TARGETS = {
    "IX": ((0.95, 0.4), (1.0, -0.05), ["he", "she", "him", "her", "it"]),   # to the side
    "IX-HERE": ((0.35, 0.85), (0.1, 1.0), ["this"]),                         # down, in front
}


# 1-handshape (index extended, other fingers curled, thumb over them) in hand units:
# u along the pointing direction, v across it; wrist at 0, middle MCP at u = 0.9
_IX = np.array([
    (0, 0),                                                    # wrist
    (0.25, 0.32), (0.45, 0.40), (0.62, 0.30), (0.74, 0.14),    # thumb over the curled fingers
    (0.90, 0.24), (1.30, 0.26), (1.56, 0.27), (1.78, 0.28),    # index, straight
    (0.92, 0.06), (1.10, 0.02), (0.98, -0.04), (0.84, 0.00),   # middle, curled
    (0.88, -0.12), (1.04, -0.16), (0.92, -0.20), (0.79, -0.15),  # ring, curled
    (0.80, -0.27), (0.93, -0.30), (0.84, -0.33), (0.73, -0.28),  # pinky, curled
], np.float32)


def ix_hand(wrist: np.ndarray, d: np.ndarray, size: float, flip: float) -> np.ndarray:
    """21 hand points of the 1-handshape at `wrist`, index pointing along d (2-D)."""
    d = d / (np.linalg.norm(d) + 1e-9)
    nrm = np.array([-d[1], d[0]]) * flip
    unit = size / 0.9
    pts = np.zeros((21, 3), np.float32)
    pts[:, :2] = wrist[:2] + unit * (_IX[:, :1] * d + _IX[:, 1:] * nrm)
    pts[:, 2] = wrist[2] if len(wrist) > 2 else 0.0
    return pts


def _rot(v: np.ndarray, a: float) -> np.ndarray:
    c, s = np.cos(a), np.sin(a)
    out = v.copy()
    out[..., 0], out[..., 1] = c * v[..., 0] - s * v[..., 1], s * v[..., 0] + c * v[..., 1]
    return out


def build(you: SignClip) -> list[SignClip]:
    frames = you.frames
    seg = segments(frames)
    wr = seg.hand
    side_key = "lh" if wr == kp.L_WR else "rh"
    sh = kp.L_SH if wr == kp.L_WR else kp.R_SH
    el = kp.L_EL if wr == kp.L_WR else kp.R_EL
    hold = frames[(seg.h0 + seg.h1) // 2]
    if hold.get(side_key) is None:
        hold = next((f for f in frames if f.get(side_key) is not None), None)
        if hold is None:
            return []
    side = np.sign(hold["pose"][sh, 0]) or 1.0          # dominant side in normalised x
    d0 = hold[side_key][INDEX_TIP, :2] - hold[side_key][INDEX_MCP, :2]
    a0 = np.arctan2(d0[1], d0[0])
    w_hold = hold["pose"][wr, :2]
    n = len(frames)
    clips = []
    for gloss, ((tx, ty), (dx, dy), words) in TARGETS.items():
        target = np.array([tx * side, ty])
        da = np.arctan2(dy, dx * side) - a0
        out = []
        for i, f in enumerate(frames):
            # weight: 0 at the clip's start/end (rest), 1 over the sign's hold
            if i <= seg.h0:
                w = i / max(seg.h0, 1)
            elif i >= seg.h1:
                w = (n - 1 - i) / max(n - 1 - seg.h1, 1)
            else:
                w = 1.0
            w = float(np.clip(w, 0, 1)) ** 0.7
            g = dict(f)
            p = f["pose"].copy()
            wpos = p[wr, :2] + (target - w_hold) * w
            shift = wpos - p[wr, :2]
            elbow = p[sh, :2] + 0.5 * (wpos - p[sh, :2]) + np.array([0.15 * side, 0.2])
            p[el, :2] = p[el, :2] + (elbow - p[el, :2]) * w
            p[wr, :2] = wpos
            g["pose"] = p
            h = f.get(side_key)
            if h is not None:            # recorded hand -> clean 1-handshape pointing at the target
                h = h.copy()
                rel = h[:, :2] - f["pose"][wr, :2]
                h[:, :2] = wpos + _rot(rel, da * w)
                size = float(np.linalg.norm(rel[9])) or 0.12
                ix = ix_hand(np.r_[wpos, h[0, 2]], np.array([dx * side, dy]), size, -side)
                g[side_key] = (h + (ix - h) * w).astype(np.float32)
            other = "lh" if side_key == "rh" else "rh"     # pointing is one-handed: other hand down
            g[other] = None
            out.append(g)
        clips.append(SignClip(gloss=gloss, words=words, fps=you.fps, frames=out,
                              source=f"synthetic pointing from {you.gloss} handshape ({you.source})"))
    return clips
