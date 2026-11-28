"""Loudness -> left / right vibration, with the left / right estimator validated in VOVI-1.0.

Left / right (VOVI-1.0 hwsw_integration/CPU/pc/server.py DirectionEstimator + direction.py, MIC/README.md):
    150 Hz high-pass per mic (65-96 % of quiet-room energy is below 80 Hz)
    mean power over ~0.5 s (VOVI-1.0: 32 packets)
    minus each mic's noise power, keeping at least 10 % (a quiet mic must not drop to 0 -> false side)
    PL, PR = mean power of the left / right mics of the chosen pair (1_3 default, see MICS)
    D = 10 log10(PL / PR)   (+ = LEFT, - = RIGHT)
    LEFT if D - offset > threshold, RIGHT if < -threshold, else CENTER
  2026-10-23 calibration (MIC/data/10sec_energy, 0.5 m, 150 Hz, noise removed): offset -0.19 dB,
  threshold 0.95 dB -> 3-class macro-F1 0.86 / accuracy 0.80 (optimistic: same windows); held-out
  accuracy by mic pair 1_3 = 0.85, all = 0.75, 2_4 = 0.65. Medians: CENTER -0.24, LEFT +1.26, RIGHT -3.17 dB.
  At 1 m the classes overlapped completely - keep the speaker within ~0.5 m.
  The offset depends on how the mics sit: re-measure it with --calib (speech from straight ahead).

Strength: how far the louder side is above its noise, 0 at +ON_DB, 1 at +ON_DB+RANGE_DB.
Motors (motor i by mic i): LEFT -> left pair, RIGHT -> right pair, CENTER -> all four at A * sqrt(1/2)
(energy model, the same total as one side).

Measuring and buzzing never overlap - the motors' own vibration reaches the mics on the frame
(2026-11-28: +8..+13 dB above the noise, above ON_DB, so it re-triggered itself and buzzed nonstop):
    LISTEN (>= MIN_STEPS of audio) -> side + strength decided -> BUZZ for BUZZ_S at that fixed strength
    -> motors off -> mics IGNORED until ECHO_S after the buzz ended -> window cleared -> LISTEN
Timed by the Mac's clock, not by audio samples: the motor noise turned up in the received audio
0.55-1.05 s after a 0.3 s buzz command (serial round trip ~70 ms; the rest is the ERM motor spinning
up and down), so ECHO_S = 0.9 s. Ignored audio enters neither the direction window nor the noise floor.
While someone keeps talking this gives one pulse about every 1.4 s.

    .venv/bin/python Demonstration/oled_sign_demo/loud_haptics.py              # motors + live readout
    .venv/bin/python Demonstration/oled_sign_demo/loud_haptics.py --calib      # talk from straight ahead, 10 s
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from collections import deque
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from board_link import SR, BoardLink  # noqa: E402

MICS = {"1_3": ((3,), (1,)), "all": ((3, 4), (1, 2)), "2_4": ((4,), (2,))}   # (left mics, right mics)
OFFSET_DB = -0.19      # D of a CENTER source (VOVI-1.0 10sec_energy)
THRESHOLD_DB = 0.95
CALIB = HERE / "haptic_calib.json"
STEP_S = 0.05
WINDOW_STEPS = 10      # 0.5 s power window
FLOOR_STEPS = 100      # 5 s history for each mic's noise power
MIN_STEPS = 4          # >= 0.2 s of clean audio before a decision (VOVI-1.0 arrow: >= 0.2 s)
BUZZ_S = 0.30          # one vibration burst
ECHO_S = 0.90          # after the burst: mics still hear the motors (measured 0.55-1.05 s after the command)
ON_DB = 6.0
RANGE_DB = 24.0
MOTOR_NAMES = ("R-front", "R-back", "L-front", "L-back")


def load_calib() -> dict:
    if CALIB.exists():
        return json.loads(CALIB.read_text())
    return {"offset_db": OFFSET_DB, "threshold_db": THRESHOLD_DB, "source": "VOVI-1.0 10sec_energy (2026-10-23)"}


class LoudnessHaptics:
    def __init__(self, mics: str = "1_3", calib: dict | None = None, highpass_hz: float = 150.0,
                 buzz: bool = True):
        self.left, self.right = ([m - 1 for m in g] for g in MICS[mics])
        c = calib or load_calib()
        self.offset, self.threshold = float(c["offset_db"]), float(c["threshold_db"])
        self.sos = butter(4, highpass_hz, "hp", fs=SR, output="sos")
        self.zi = np.repeat(sosfilt_zi(self.sos)[:, :, None] * 0.0, 4, axis=2)
        self.step_n = int(STEP_S * SR)
        self.acc = np.zeros(4)
        self.n = 0
        self.win: deque[np.ndarray] = deque(maxlen=WINDOW_STEPS)
        self.hist: deque[np.ndarray] = deque(maxlen=FLOOR_STEPS)
        self.buzz = buzz                # False: measure only (calibration), never vibrate
        self.amp = np.zeros(4)
        self.side = "CENTER"
        self.state = "LISTEN"
        self.buzz_until = 0.0           # time.monotonic(): motors on until then
        self.deaf_until = 0.0           # ... and the mics are ignored until then
        self.d_db: float | None = None
        self.loud_db = 0.0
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
        t = time.monotonic()
        with self.lock:
            if t < self.deaf_until:                         # the mics may be hearing the motors
                self.state = "BUZZ" if t < self.buzz_until else "ECHO"
                return
            if self.state != "LISTEN":
                self.state = "LISTEN"
                self.win.clear()                            # start the next window from clean audio
        self.hist.append(power)
        self.win.append(power)
        noise = np.percentile(np.array(self.hist), 20, axis=0)          # each mic's quiet power
        mean = np.mean(np.array(self.win), axis=0)
        clean = np.maximum(mean - noise, 0.1 * mean)                       # VOVI-1.0: keep >= 10 %
        pl, pr = clean[self.left].mean(), clean[self.right].mean()
        d = float(10 * np.log10((pl + 1e-15) / (pr + 1e-15)))
        now_db = 10 * np.log10((power + 1e-15) / (noise + 1e-15))
        loud = float(max(now_db[self.left].mean(), now_db[self.right].mean()))
        a = float(np.clip((loud - ON_DB) / RANGE_DB, 0, 1))
        cls = "LEFT" if d - self.offset > self.threshold else "RIGHT" if d - self.offset < -self.threshold else "CENTER"
        with self.lock:
            self.d_db, self.loud_db = d, loud
            if self.buzz and a > 0 and len(self.win) >= MIN_STEPS and len(self.hist) >= 20:
                self.side = cls
                self.amp = (np.array([0, 0, a, a]) if cls == "LEFT" else np.array([a, a, 0, 0]) if cls == "RIGHT"
                            else np.full(4, a * np.sqrt(0.5)))
                self.state = "BUZZ"
                self.buzz_until = t + BUZZ_S
                self.deaf_until = t + BUZZ_S + ECHO_S

    def amplitudes(self) -> np.ndarray:
        with self.lock:
            return self.amp.copy() if time.monotonic() < self.buzz_until else np.zeros(4)


def send(link: BoardLink, amp: np.ndarray, hold_ms: int = 300):
    link.send_motors(np.round(np.clip(amp, 0, 1) * 255).astype(int).tolist(), hold_ms)


def bar(v: float, n: int = 10) -> str:
    k = int(round(v * n))
    return "#" * k + "." * (n - k)


def calibrate(hp: LoudnessHaptics, seconds: float = 10.0):
    """Speech / sound from straight AHEAD: the median D of the loud windows becomes the centre offset."""
    print(f"talk from straight AHEAD (about 0.5 m) for {seconds:.0f} s ...", flush=True)
    ds = []
    t0 = time.time()
    while time.time() - t0 < seconds:
        time.sleep(STEP_S)
        with hp.lock:
            if hp.loud_db > ON_DB + 4 and hp.d_db is not None:
                ds.append(hp.d_db)
    if len(ds) < 20:
        raise SystemExit(f"only {len(ds)} loud windows - talk louder / closer and run again")
    off = float(np.median(ds))
    c = {"offset_db": round(off, 2), "threshold_db": THRESHOLD_DB,
         "source": f"--calib {time.strftime('%Y-%m-%d %H:%M')}, {len(ds)} windows, "
                   f"IQR {np.percentile(ds, 25):+.2f}..{np.percentile(ds, 75):+.2f} dB"}
    CALIB.write_text(json.dumps(c, indent=2))
    print(f"centre offset {off:+.2f} dB -> {CALIB.name}  (VOVI-1.0 had {OFFSET_DB:+.2f})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mics", choices=list(MICS), default="1_3", help="mics for PL / PR (VOVI-1.0 best: 1_3)")
    ap.add_argument("--shift", type=int, default=13, help="I2S slot >> shift before mu-law (lower = louder)")
    ap.add_argument("--calib", action="store_true", help="measure the centre offset (talk from ahead, 10 s)")
    ap.add_argument("--seconds", type=float, default=0)
    a = ap.parse_args()
    hp = LoudnessHaptics(a.mics, buzz=not a.calib)
    link = BoardLink(on_audio=hp.feed)
    link.set_gain(a.shift)
    time.sleep(1.0)
    if a.calib:
        calibrate(hp)
        link.close()
        return
    print(f"offset {hp.offset:+.2f} dB, threshold +-{hp.threshold:.2f} dB, mics {a.mics}. "
          "Talk on each side; Ctrl+C to stop", flush=True)
    t0 = time.time()
    last_print = 0.0
    try:
        while not a.seconds or time.time() - t0 < a.seconds:
            amp = hp.amplitudes()
            send(link, amp)
            now = time.time()
            if amp.max() > 0.05 and now - last_print > 0.25:
                last_print = now
                print(f"{now - t0:6.1f}s  {hp.side:6s}  L {bar(max(amp[2], amp[3]))} | R {bar(max(amp[0], amp[1]))}"
                      f"   D {hp.d_db:+5.2f} dB (centre {hp.offset:+.2f})  loud +{hp.loud_db:4.1f} dB", flush=True)
            time.sleep(STEP_S)
    except KeyboardInterrupt:
        pass
    send(link, np.zeros(4), 0)
    time.sleep(0.1)
    link.close()


if __name__ == "__main__":
    main()
