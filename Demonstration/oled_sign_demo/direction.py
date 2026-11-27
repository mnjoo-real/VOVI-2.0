"""Sound direction from the board's 4 INMP441 mics (one shared I2S clock) -> phantom-sensation motor weights.

Mic layout (same as the VOVI-2.0 deaf glasses, VOVI-1.0 numbering: 1/2 = wearer RIGHT, 3/4 = LEFT):
    mic 1 right hinge (front)   mic 2 right ear bend (back)
    mic 3 left hinge (front)    mic 4 left ear bend (back)
Direction: SRP-PHAT over the 6 mic pairs (vovi_hud.glasses_mic.direction's method), 1 deg steps,
0 = ahead, + = right, +-180 = behind. Only loud events are used (speech / claps above the noise floor),
then the 4-motor phantom weights come from vovi_hud.haptics.weights (energy model, motors at +-45 / +-135).

    .venv/bin/python Demonstration/oled_sign_demo/direction.py            # live: angle + motor weights
    .venv/bin/python Demonstration/oled_sign_demo/direction.py --calib    # clap / talk straight AHEAD for 10 s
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
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
from board_link import SR, BoardLink  # noqa: E402
from vovi_hud.glasses_mic import arrival_delays, gcc_phat  # noqa: E402
from vovi_hud.haptics import MOTOR_AZ, NAMES, weights  # noqa: E402

# metres, head frame: x forward, y to the LEFT (vovi_hud.glasses_mic.MIC_POS, reordered to this board's numbering)
MIC_POS = np.array([[-0.005, -0.075],   # 1 right hinge
                    [-0.095, -0.083],   # 2 right ear bend
                    [-0.005, 0.075],    # 3 left hinge
                    [-0.095, 0.083]])   # 4 left ear bend
BUS = (0, 0, 1, 1)                      # I2S bus of each mic (bus 1 = slave)
CALIB = HERE / "mic_calib.json"
INTERP = 16
THETAS = np.arange(-180, 180, 1.0)


def load_calib() -> dict:
    return json.loads(CALIB.read_text()) if CALIB.exists() else {"bus_lag": 0.0, "theta_offset": 0.0}


class DirectionFinder:
    """Feed (n, 4) float blocks; call estimate() for the last `win` seconds."""

    def __init__(self, win: float = 0.25, band=(300, 5000), calib: dict | None = None):
        self.calib = calib or load_calib()
        self.n = int(win * SR)
        self.sos = butter(4, band, "bp", fs=SR, output="sos")
        self.zi = np.repeat(sosfilt_zi(self.sos)[:, :, None] * 0.0, 4, axis=2)
        self.buf = np.zeros((0, 4), np.float32)
        self.lock = threading.Lock()
        self.floor_db = -60.0
        d = arrival_delays(THETAS, MIC_POS)                           # (n_theta, 4) seconds
        self.pairs = [(i, j) for i in range(4) for j in range(i + 1, 4)]
        lag = self.calib["bus_lag"]
        # expected lag (in samples * INTERP) of each pair for each candidate direction
        self.exp = [np.rint(((d[:, j] - d[:, i]) * SR + lag * (BUS[j] - BUS[i])) * INTERP).astype(int)
                    for i, j in self.pairs]

    def feed(self, block: np.ndarray):
        y, self.zi = sosfilt(self.sos, block, axis=0, zi=self.zi)
        with self.lock:
            self.buf = np.concatenate([self.buf, y.astype(np.float32)])[-self.n:]

    def level_db(self) -> float:
        with self.lock:
            b = self.buf[-SR // 20:]
        return float(20 * np.log10(np.sqrt(np.mean(b ** 2)) + 1e-9)) if len(b) else -120.0

    def pair_lags(self) -> dict:
        """Measured lag (samples) of each pair, for calibration / debugging."""
        with self.lock:
            b = self.buf.copy()
        out = {}
        for i, j in self.pairs:
            r = gcc_phat(b[:, i], b[:, j], INTERP)
            m, w = len(r) // 2, 12 * INTERP
            out[(i + 1, j + 1)] = (int(np.argmax(r[m - w:m + w + 1])) - w) / INTERP
        return out

    def estimate(self) -> tuple[float, float]:
        """(theta deg, confidence = SRP peak / mean |SRP|)."""
        with self.lock:
            b = self.buf.copy()
        if len(b) < self.n:
            return 0.0, 0.0
        srp = np.zeros(len(THETAS))
        for (i, j), e in zip(self.pairs, self.exp):
            r = gcc_phat(b[:, i], b[:, j], INTERP)
            srp += r[np.clip(e + len(r) // 2, 0, len(r) - 1)]
        k = int(np.argmax(srp))
        th = (THETAS[k] - self.calib.get("theta_offset", 0.0) + 180) % 360 - 180
        return float(th), float(srp[k] / (np.mean(np.abs(srp)) + 1e-12))


class EventTracker:
    """Noise floor + loud-event gate; one direction per event (confidence-weighted circular mean)."""

    def __init__(self, margin_db: float = 8.0, min_conf: float = 2.0, max_s: float = 3.0):
        self.levels: deque[float] = deque(maxlen=50)   # last 5 s at 10 Hz
        self.floor = 0.0
        self.max_steps = int(max_s * 10)
        self.steps = 0
        self.margin = margin_db
        self.min_conf = min_conf
        self.active = False
        self.votes: list[tuple[float, float]] = []
        self.quiet = 0

    def step(self, level: float, th: float, conf: float) -> tuple[str, float | None, float]:
        """-> (state 'idle'|'event'|'end', theta so far / final, confidence)."""
        self.levels.append(level)
        self.floor = float(np.percentile(self.levels, 20))    # rolling noise floor
        loud = len(self.levels) >= 10 and level > self.floor + self.margin
        if not self.active:
            if not loud:
                return "idle", None, 0.0
            self.active, self.votes, self.quiet, self.steps = True, [], 0, 0
        self.steps += 1
        if loud and conf >= self.min_conf:
            self.votes.append((th, conf))
        self.quiet = 0 if loud else self.quiet + 1
        th_avg, c = self.mean()
        if self.quiet >= 4 or self.steps >= self.max_steps:
            self.active = False
            return "end", th_avg, c
        return "event", th_avg, c

    def mean(self) -> tuple[float | None, float]:
        if not self.votes:
            return None, 0.0
        t = np.radians([v[0] for v in self.votes])
        w = np.array([v[1] for v in self.votes])
        th = np.degrees(np.arctan2((w * np.sin(t)).sum(), (w * np.cos(t)).sum()))
        return float(th), float(w.mean())


def compass(th: float) -> str:
    names = ["앞", "앞-오른쪽", "오른쪽", "뒤-오른쪽", "뒤", "뒤-왼쪽", "왼쪽", "앞-왼쪽"]
    return names[int(((th + 22.5) % 360) // 45)]


def motor_text(th: float) -> str:
    w = weights(th)
    return " ".join(f"{n} {v:.2f}" for n, v in zip(NAMES, w))


def calibrate(link: BoardLink, df: DirectionFinder, seconds: float = 10.0):
    """Sound straight ahead: the left / right pairs (1-3, 2-4) should then have zero lag, so their
    measured lag is the bus offset (whole frames between the two I2S buses, plus fit asymmetry)."""
    print(f"clap or talk straight AHEAD of the glasses for {seconds:.0f} s ...", flush=True)
    tr = EventTracker(min_conf=0)
    lags = []
    t0 = time.time()
    while time.time() - t0 < seconds:
        time.sleep(0.1)
        st, _, _ = tr.step(df.level_db(), 0.0, 1.0)
        if st == "event":
            p = df.pair_lags()
            lags.append((p[(1, 3)], p[(2, 4)]))
    if len(lags) < 3:
        raise SystemExit("too few loud sounds - clap louder / closer and run again")
    lags = np.array(lags)
    bus_lag = float(np.median(lags))
    calib = {"bus_lag": round(bus_lag, 3), "theta_offset": 0.0,
             "measured": {"n": len(lags), "lag_1_3": float(np.median(lags[:, 0])),
                          "lag_2_4": float(np.median(lags[:, 1])), "date": time.strftime("%Y-%m-%d %H:%M")}}
    CALIB.write_text(json.dumps(calib, indent=2))
    print(f"bus_lag = {bus_lag:+.2f} samples from {len(lags)} windows -> {CALIB.name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--calib", action="store_true", help="sound straight ahead for 10 s -> mic_calib.json")
    ap.add_argument("--seconds", type=float, default=0, help="stop after this many seconds (0 = Ctrl+C)")
    ap.add_argument("--debug", action="store_true", help="also print the pair lags at each event's loudest moment")
    a = ap.parse_args()
    df = DirectionFinder()
    link = BoardLink(on_audio=df.feed)
    time.sleep(0.5)
    if a.calib:
        calibrate(link, df)
        link.close()
        return
    print(f"bus_lag {df.calib['bus_lag']:+.2f} samples. Clap / talk around the glasses; Ctrl+C to stop.", flush=True)
    tr = EventTracker()
    t0 = time.time()
    peak, peak_lags = -200.0, None
    last_beat = 0.0
    try:
        while not a.seconds or time.time() - t0 < a.seconds:
            time.sleep(0.1)
            th, conf = df.estimate()
            lv = df.level_db()
            st, th_ev, c = tr.step(lv, th, conf)
            if a.debug and time.time() - last_beat > 10:
                last_beat = time.time()
                print(f"        level {lv:6.1f} dB  floor {tr.floor:6.1f} dB", flush=True)
            if a.debug and st == "event" and lv > peak:
                peak, peak_lags = lv, df.pair_lags()
            if st == "end":
                if a.debug and peak_lags:
                    print("        lags " + " ".join(f"{i}-{j}:{v:+.2f}" for (i, j), v in peak_lags.items()),
                          flush=True)
                peak, peak_lags = -200.0, None
            if st == "end" and th_ev is not None:
                print(f"{time.time() - t0:6.1f}s  {th_ev:+5.0f} deg  {compass(th_ev):6s}  conf {c:4.1f}  "
                      f"motors: {motor_text(th_ev)}", flush=True)
    except KeyboardInterrupt:
        pass
    link.close()


if __name__ == "__main__":
    main()
