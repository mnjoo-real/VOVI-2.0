"""Sign-internal timing: holds and movement, for intensity and phrase-final lengthening.

A sign = initial hold -> movement -> final hold (Liddell & Johnson's Move-Hold model).
The clips (ASL Citizen / AI-Hub) also contain the transition up from and back down to
rest, so the holds are searched inside the "raised" span of the dominant wrist:

    raised   wrist above the clip's rest height (the clip starts and ends at rest)
    h0       slowest frame in the first 40 % of the raised span  -> initial hold
    h1       slowest frame in the last 40 % of the raised span   -> final hold

What is changed, and the evidence:
  intensified (k > 1)
    - longer initial hold ("delayed release")      Aonuki 2019 (98 adjectives, p < .001);
                                                   Wilbur, Malaia & Shay 2012
    - longer final hold                            Aonuki 2019 (p < .001)
    - larger path, between the holds only          Aonuki 2019 (57/69 signs larger)
    - movement somewhat longer, NOT faster         Aonuki 2019: movement duration longer,
                                                   rate (Visible Amplitude) n.s.
    - repetitions kept (frames are not dropped)    Aonuki 2019
  reduced (k < 1): smaller path, no extra holds, slightly shorter.
  KSL (국립국어원 『한국수어 문법』 2021, p.55 표 2-19, p.211): speed, stress and repetition
    of the movement add adverbial meaning, and "without a separate adverb, changes in the
    size and speed of the movement with non-manual markers" express it -> larger path and
    duration as above; the ASL hold findings are not applied to KSL (holds=False).
  phrase-final sign: longer final hold, the release slowed
                                                   Tyrone et al. 2010 (release ~+40 %)
The papers give significance, not effect sizes, so the hold lengths below are our own
estimates (HOLD_S), not measured values.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import keypoints as kp

HOLD_S = 0.22            # extra initial / final hold at full intensity (estimate)
MOVE_STRETCH = 0.3       # movement duration x (1 + MOVE_STRETCH * (k - 1)) for k > 1
FINAL_HOLD_S = 0.30      # phrase-final: extra final hold
FINAL_RELEASE = 1.4      # phrase-final: frames after the final hold played this much slower


@dataclass
class Segments:
    h0: int              # initial hold frame
    h1: int              # final hold frame
    hand: int            # dominant wrist (kp.L_WR or kp.R_WR)


def _smooth(x: np.ndarray, n: int = 5) -> np.ndarray:
    if len(x) < n:
        return x
    pad = n // 2
    xp = np.pad(x, ((pad, pad),) + ((0, 0),) * (x.ndim - 1), mode="edge")
    return np.stack([np.median(xp[i:i + n], axis=0) for i in range(len(x))])   # median: kills jumps


def segments(frames: list[dict]) -> Segments:
    n = len(frames)
    W = np.stack([f["pose"][[kp.L_WR, kp.R_WR], :2] for f in frames])
    W = _smooth(W)
    path = np.abs(np.diff(W, axis=0)).sum((0, 2)) if n > 1 else np.zeros(2)
    d = int(np.argmax(path))
    w = W[:, d]
    y = w[:, 1]
    rest, top = float(y.max()), float(y.min())
    raised = np.where(y < rest - 0.25 * (rest - top))[0] if rest - top > 0.1 else np.arange(n)
    a, b = (int(raised[0]), int(raised[-1])) if len(raised) >= 4 else (0, n - 1)
    s = np.r_[0.0, np.linalg.norm(np.diff(w, axis=0), axis=1)]
    span = b - a
    h0 = a + int(np.argmin(s[a:a + max(1, int(0.4 * span)) + 1]))
    lo = b - int(0.4 * span)
    h1 = lo + int(np.argmin(s[lo:b + 1]))
    if h1 <= h0:
        h0, h1 = a, b
    return Segments(h0, h1, kp.L_WR if d == 0 else kp.R_WR)


def _hold(frames: list[dict], i: int, n: int) -> list[dict]:
    return frames[:i + 1] + [frames[i]] * n + frames[i + 1:]


def _enlarge(frames: list[dict], h0: int, h1: int, k: float) -> list[dict]:
    """Scale arm displacement by k between the holds only, fading in/out at the holds so
    the hand still starts and ends where the sign does (rigid hands, as keypoints.amplify)."""
    if abs(k - 1) < 1e-3 or h1 - h0 < 2:
        return frames
    arm = [kp.L_EL, kp.R_EL, kp.L_WR, kp.R_WR]
    mean = np.stack([f["pose"][arm] for f in frames[h0:h1 + 1]]).mean(0)
    out = list(frames)
    for i in range(h0, h1 + 1):
        u = (i - h0) / (h1 - h0)
        wgt = np.sin(np.pi * u) ** 0.5            # 0 at both holds, 1 in the middle
        f = dict(frames[i])
        p = f["pose"].copy()
        delta = (p[arm] - mean) * (k - 1) * wgt
        delta[:, 2] = 0
        p[arm] += delta
        f["pose"] = p
        for key, wr in (("lh", kp.L_WR), ("rh", kp.R_WR)):
            if f.get(key) is not None:
                h = f[key].copy()
                h[:, :2] += delta[arm.index(wr), :2]
                f[key] = h
        out[i] = f
    return out


@dataclass
class Shaped:
    frames: list[dict]
    stretch: float       # playback time scale
    onset: float         # movement onset as a fraction of the shaped sign (0..1)
    move_end: float      # end of movement / start of final hold (0..1)
    hand: int


def shape(frames: list[dict], fps: float, k: float = 1.0, final: bool = False, holds: bool = True) -> Shaped:
    """Frames of one sign with intensity k and (optionally) phrase-final lengthening.
    holds=False (KSL): no extra intensity holds - the KSL grammar (NIKL 2021) describes
    size / speed / stress / repetition of the movement, not holds."""
    if len(frames) < 6:
        return Shaped(frames, 1.0, 0.0, 1.0, kp.R_WR)
    seg = segments(frames)
    h0, h1 = seg.h0, seg.h1
    out = _enlarge(frames, h0, h1, k)
    a = min(1.0, max(0.0, k - 1.0) / 0.35)           # 0..1 strength of intensification
    n_hold = int(round(HOLD_S * a * fps)) if holds else 0
    n_final = int(round(FINAL_HOLD_S * fps)) if final else 0
    out = _hold(out, h1, n_hold + n_final)           # final hold first (indices before it stay)
    out = _hold(out, h0, n_hold)
    h1s = h1 + n_hold                                # h1 shifted by the initial-hold frames
    if final:                                        # slow release: repeat frames after the hold
        tail_start = h1s + n_hold + n_final + 1
        tail = out[tail_start:]
        idx = np.minimum((np.arange(int(len(tail) * FINAL_RELEASE)) / FINAL_RELEASE).astype(int),
                         len(tail) - 1) if tail else []
        out = out[:tail_start] + [tail[i] for i in idx]
    stretch = 1.0 + MOVE_STRETCH * (k - 1.0) if k > 1 else 1.0 + 0.5 * (k - 1.0)
    L = len(out)
    return Shaped(out, stretch, (h0 + n_hold) / L, h1s / L, seg.hand)
