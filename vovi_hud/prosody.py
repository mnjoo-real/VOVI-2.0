"""Voice emphasis per word (prosody) for sign intensity.

Features per spoken word (Whisper word timestamps), each compared with the other words
of the same utterance (robust z-score: median / MAD), so they do not depend on mic gain
or on the speaker's natural voice:
    loudness   90th percentile frame level (dB) in the word
    pitch      median F0 (semitones) of its voiced frames  - stressed words go up
    stretch    seconds per letter                           - "너~무", "sooo"
emphasis = 0.5 z_loud + 0.3 z_pitch + 0.2 z_stretch; words with emphasis < 1 are left at
1.0 so ordinary variation does not make the avatar jittery.

Voice only ever makes a sign *larger*. Making it smaller is left to words (조금, a little):
an utterance naturally gets quieter and lower toward its end (declination), so a "weak"
last word is not a sign of meaning "a little". For the same reason the last word's
stretch is ignored (phrase-final lengthening), and utterances under MIN_WORDS words
have too little to compare against. Loudness and pitch are detrended over the utterance
first (declination), otherwise the first word always looks emphasised.

Utterance level: mean level of the utterance against the speaker's last utterances
(raising the voice for a whole sentence -> all its signs larger).
"""
from __future__ import annotations

from collections import deque

import numpy as np

SR = 16000
WIN, HOP = 640, 160          # 40 ms window, 10 ms hop
F0_MIN, F0_MAX = 70.0, 400.0
MIN_WORDS = 4


def frames(audio: np.ndarray) -> np.ndarray:
    n = max(0, 1 + (len(audio) - WIN) // HOP)
    if n == 0:
        return np.zeros((0, WIN), np.float32)
    idx = np.arange(WIN)[None, :] + HOP * np.arange(n)[:, None]
    return audio[idx]


def level_db(fr: np.ndarray) -> np.ndarray:
    return 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)


def pitch(fr: np.ndarray) -> np.ndarray:
    """F0 in Hz per frame by normalised autocorrelation (NaN = unvoiced)."""
    if len(fr) == 0:
        return np.zeros(0)
    x = fr - fr.mean(1, keepdims=True)
    x = x * np.hanning(WIN)[None, :]
    spec = np.fft.rfft(x, 2 * WIN, axis=1)
    ac = np.fft.irfft(np.abs(spec) ** 2, axis=1)[:, :WIN]
    ac = ac / (ac[:, :1] + 1e-12)
    lo, hi = int(SR / F0_MAX), int(SR / F0_MIN)
    lag = lo + ac[:, lo:hi].argmax(1)
    peak = ac[np.arange(len(ac)), lag]
    f0 = SR / lag
    f0[peak < 0.45] = np.nan
    return f0


def _detrend(x: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Remove the utterance's overall slope (declination: level and pitch fall from start
    to end), so the first words are not 'emphasised' just for being first. Theil-Sen slope
    (median of pairwise slopes) so one truly emphasised word does not tilt the line."""
    ok = ~np.isnan(x)
    if ok.sum() < 4:
        return x
    xs, ts = x[ok], t[ok]
    i, j = np.triu_indices(len(xs), 1)
    dt = ts[j] - ts[i]
    good = dt > 1e-3
    if not good.any():
        return x
    slope = float(np.median((xs[j] - xs[i])[good] / dt[good]))
    return x - slope * (t - np.median(ts))


def _z(x: np.ndarray, floor: float) -> np.ndarray:
    ok = ~np.isnan(x)
    if ok.sum() < 3:
        return np.zeros_like(x)
    med = np.median(x[ok])
    mad = max(1.4826 * np.median(np.abs(x[ok] - med)), floor)
    return np.where(ok, (x - med) / mad, 0.0)


def word_emphasis(audio: np.ndarray, words: list[tuple[float, float, str]]) -> list[float]:
    """Intensity factor per word (1.0 = neutral)."""
    if len(words) < MIN_WORDS:
        return [1.0] * len(words)
    fr = frames(audio)
    db, f0 = level_db(fr), pitch(fr)
    t = (np.arange(len(fr)) * HOP + WIN / 2) / SR
    loud, semi, stretch = [], [], []
    for a, b, w in words:
        m = (t >= a) & (t < b)
        loud.append(np.percentile(db[m], 90) if m.any() else np.nan)
        v = f0[m]
        v = v[~np.isnan(v)]
        semi.append(12 * np.log2(np.median(v) / 100.0) if len(v) >= 3 else np.nan)
        letters = sum(c.isalnum() for c in w)
        stretch.append((b - a) / letters if letters else np.nan)
    stretch[-1] = np.nan                                     # phrase-final lengthening
    mid = np.array([(a + b) / 2 for a, b, _ in words])
    loud_d, semi_d = _detrend(np.array(loud), mid), _detrend(np.array(semi), mid)
    e = (0.5 * _z(loud_d, 3.0) + 0.3 * _z(semi_d, 2.0)
         + 0.2 * _z(np.array(stretch), 0.03))
    return [float(np.clip(1 + 0.12 * x, 1.0, 1.4)) if x >= 1.0 else 1.0 for x in e]


class LevelTracker:
    """Utterance loudness against the speaker's recent utterances."""

    MIN_S = 1.0          # shorter utterances ("The.", a cough) neither get nor set the baseline
    MIN_HIST = 5
    THRESH_DB = 6.0      # ordinary turn-to-turn variation is a few dB; raising the voice is more

    def __init__(self, n: int = 10):
        self.hist: deque[float] = deque(maxlen=n)

    def __call__(self, audio: np.ndarray) -> float:
        if len(audio) < self.MIN_S * SR:
            return 1.0
        db = level_db(frames(audio))
        db = db[db >= np.percentile(db, 30)] if len(db) else db       # speech frames, not pauses
        lvl = float(db.mean()) if len(db) else -90.0
        k = 1.0
        if len(self.hist) >= self.MIN_HIST:
            d = lvl - float(np.median(self.hist))
            k = float(np.clip(1 + 0.03 * (d - self.THRESH_DB) + 0.1, 1.0, 1.3)) if d >= self.THRESH_DB else 1.0
        self.hist.append(lvl)
        return k
