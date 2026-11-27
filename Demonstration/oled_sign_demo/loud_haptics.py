"""Loudness -> left / right vibration (the simple stand-in for phantom-sensation direction).

Each side's mics (right = mic 1, 2; left = mic 3, 4) are measured as dB ABOVE THEIR OWN noise floor, so
mics with different sensitivity still compare fairly. Then
    strength  A = how loud the louder side is:  0 at +ON_DB above the floor, 1 at +ON_DB+RANGE_DB
    balance   b = 1 / (1 + 10^(-(right - left) / STEEP_DB))      (0 = all left, 0.5 = even, 1 = all right)
    right motors = A * sqrt(b),  left motors = A * sqrt(1 - b)      (energy model, as vovi_hud.haptics.weights2)
Both motors of a side get the same strength (--mode side), or each motor follows its own mic (--mode mic).
Fast attack, ~150 ms release, so a voice buzzes while it lasts and stops soon after.

    .venv/bin/python Demonstration/oled_sign_demo/loud_haptics.py              # motors + level bars
    .venv/bin/python Demonstration/oled_sign_demo/loud_haptics.py --mode mic
"""
from __future__ import annotations

import argparse
import sys
import threading
import time
from collections import deque
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from board_link import SR, BoardLink  # noqa: E402

ON_DB = 6.0        # dB above the floor where vibration starts
RANGE_DB = 24.0    # ... and reaches full strength
STEEP_DB = 6.0     # side difference that puts ~91 % of the energy on one side
RELEASE = 0.6      # per 50 ms step when getting quieter (~150 ms to fall by 2/3)
MOTOR_NAMES = ("R-front", "R-back", "L-front", "L-back")   # motor i = by mic i


class LoudnessHaptics:
    def __init__(self, mode: str = "side", band=(300, 6000), step_s: float = 0.05):
        self.mode = mode
        self.sos = butter(4, band, "bp", fs=SR, output="sos")
        self.zi = np.repeat(sosfilt_zi(self.sos)[:, :, None] * 0.0, 4, axis=2)
        self.step_n = int(step_s * SR)
        self.acc = np.zeros(4)
        self.n = 0
        self.lvl = np.full(4, -120.0)                    # dB per mic, last step
        self.hist: deque[np.ndarray] = deque(maxlen=int(5 / step_s))   # 5 s for the floor
        self.floor = np.full(4, -120.0)
        self.amp = np.zeros(4)
        self.side = (0.0, 0.0)                          # dB above floor (right, left), for display
        self.lock = threading.Lock()

    def feed(self, block: np.ndarray):
        """block: (n, 4) float, mic 1..4."""
        y, self.zi = sosfilt(self.sos, block, axis=0, zi=self.zi)
        i = 0
        while i < len(y):
            k = min(len(y) - i, self.step_n - self.n)
            self.acc += (y[i:i + k] ** 2).sum(0)
            self.n += k
            i += k
            if self.n >= self.step_n:
                self._step(self.acc / self.n)
                self.acc[:] = 0
                self.n = 0

    def _step(self, power: np.ndarray):
        lvl = 10 * np.log10(power + 1e-12)
        self.hist.append(lvl)
        floor = np.percentile(np.array(self.hist), 20, axis=0)
        above = np.maximum(lvl - floor, 0.0)
        # side level: energy mean of the side's two mics, relative to their floors
        pr = 10 * np.log10(np.mean(10 ** (above[:2] / 10)))
        pl = 10 * np.log10(np.mean(10 ** (above[2:] / 10)))
        a = float(np.clip((max(pr, pl) - ON_DB) / RANGE_DB, 0, 1))
        if self.mode == "mic":
            target = np.clip((above - ON_DB) / RANGE_DB, 0, 1)
        else:
            b = 1 / (1 + 10 ** (-(pr - pl) / STEEP_DB))
            r, l = a * np.sqrt(b), a * np.sqrt(1 - b)
            target = np.array([r, r, l, l])
        with self.lock:
            self.lvl, self.floor, self.side = lvl, floor, (pr, pl)
            self.amp = np.where(target >= self.amp, target, self.amp * RELEASE + target * (1 - RELEASE))

    def amplitudes(self) -> np.ndarray:
        with self.lock:
            return self.amp.copy()


def send(link: BoardLink, amp: np.ndarray, hold_ms: int = 300):
    link.send_motors(np.round(np.clip(amp, 0, 1) * 255).astype(int).tolist(), hold_ms)


def bar(v: float, n: int = 12) -> str:
    k = int(round(v * n))
    return "#" * k + "." * (n - k)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["side", "mic"], default="side")
    ap.add_argument("--shift", type=int, default=13, help="I2S slot >> shift before mu-law (lower = louder)")
    ap.add_argument("--seconds", type=float, default=0)
    a = ap.parse_args()
    hp = LoudnessHaptics(a.mode)
    link = BoardLink(on_audio=hp.feed)
    link.set_gain(a.shift)
    print("speak / clap on each side; Ctrl+C to stop", flush=True)
    t0 = time.time()
    last_print = 0.0
    try:
        while not a.seconds or time.time() - t0 < a.seconds:
            amp = hp.amplitudes()
            send(link, amp)
            now = time.time()
            if amp.max() > 0.05 and now - last_print > 0.2:
                last_print = now
                pr, pl = hp.side
                print(f"{now - t0:6.1f}s  L {bar(max(amp[2], amp[3]))} | R {bar(max(amp[0], amp[1]))}   "
                      f"left +{pl:4.1f} dB  right +{pr:4.1f} dB  motors " +
                      " ".join(f"{v:.2f}" for v in amp), flush=True)
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    send(link, np.zeros(4), 0)
    time.sleep(0.1)
    link.close()


if __name__ == "__main__":
    main()
