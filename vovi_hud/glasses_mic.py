"""Microphones of the deaf user's glasses (INMP441 on the ESP32-S3) -> laptop, over Wi-Fi.

11/28 build (2026-11-25): TWO mics, one at each hinge (channel 1 = LEFT, channel 2 = RIGHT), 144 mm apart on
one clock -> left / right only: with two mics a sound from behind looks like its mirror in front, so the
2-mic direction is reported in -90..+90 (front half).

Earlier 4-mic layout (hardware/glasses/drawings/mic_motor_layout.png), all four sampled on ONE clock:
    mic 1 left temple front    mic 2 left temple back (ear bend)
    mic 3 right temple front   mic 4 right temple back
    front <-> back 104 mm on each temple, left <-> right 155 mm

Protocol, TCP (glasses = server, port 3336), glasses -> laptop only:
    once:  b"VM" | uint8 channels | uint8 bits (16) | uint32 BE sample rate
    then:  b"VA" | uint16 BE frames | frames x channels x int16 little-endian (mic 1, 2, 3, 4)

Direction (first version, for bench tests): SRP-PHAT - for every candidate direction (1 deg steps) the
GCC-PHAT correlations of all 6 mic pairs are read at the delays that direction would cause (far field,
free field: the head's shadow is ignored) and summed; the best direction wins. 0 deg = ahead, + = right,
+-180 = behind (same convention as vovi_hud/haptics.py).

    python -m vovi_hud.glasses_mic --emulate --angle 60          # fake glasses: noise from 60 deg right
    python -m vovi_hud.glasses_mic 127.0.0.1                     # levels + direction, twice a second
    python -m vovi_hud.glasses_mic vovi-glasses.local --seconds 10 --out mics.wav
"""
from __future__ import annotations

import argparse
import socket
import struct
import threading
import time
import wave

import numpy as np

PORT = 3336
C_SOUND = 343.0                                   # m/s
# mic positions, metres, head frame: x forward (pupil plane 0), y to the LEFT
MIC_POS = np.array([[0.013, 0.0775], [-0.091, 0.0775], [0.013, -0.0775], [-0.091, -0.0775]])
# 2 mics at the hinges of the 3M 1611 (hinge-to-hinge 143.9 mm outside, mic on the outer face): left, right
MIC_POS_2 = np.array([[-0.008, 0.075], [-0.008, -0.075]])
PAIRS = [(i, j) for i in range(4) for j in range(i + 1, 4)]


def mic_pos(ch: int) -> np.ndarray:
    return MIC_POS_2 if ch == 2 else MIC_POS


def arrival_delays(theta_deg: np.ndarray | float, pos: np.ndarray = MIC_POS) -> np.ndarray:
    """Far-field arrival time of each mic (s, relative to the head centre) for a source at theta
    (0 = ahead, + = right). Shape (..., n_mics)."""
    t = np.radians(np.asarray(theta_deg, float))
    u = np.stack([np.cos(t), -np.sin(t)], -1)     # unit vector toward the source (right = -y)
    return -(u @ pos.T) / C_SOUND                 # closer to the source -> earlier (negative)


def gcc_phat(x: np.ndarray, y: np.ndarray, interp: int = 8) -> np.ndarray:
    """PHAT-weighted cross-correlation r[lag] of x and y, lag in samples / interp, centred (index
    len // 2 = lag 0). A peak at lag k means y arrives k samples after x."""
    n = len(x) + len(y)
    X, Y = np.fft.rfft(x, n), np.fft.rfft(y, n)
    R = Y * np.conj(X)
    R /= np.abs(R) + 1e-12
    r = np.fft.irfft(R, n * interp)
    return np.fft.fftshift(r)


def direction(block: np.ndarray, fs: int, interp: int = 8) -> tuple[float, float]:
    """block: (frames, 4 or 2) float. Returns (theta deg, confidence = peak / mean of the SRP curve).
    2 mics: theta in -90..+90 (front / back cannot be told apart)."""
    ch = block.shape[1]
    pos = mic_pos(ch)
    thetas = np.arange(-90, 91, 1.0) if ch == 2 else np.arange(-180, 180, 1.0)
    d = arrival_delays(thetas, pos)               # (n_theta, ch)
    srp = np.zeros(len(thetas))
    for i, j in [(i, j) for i in range(ch) for j in range(i + 1, ch)]:
        r = gcc_phat(block[:, i], block[:, j], interp)
        mid = len(r) // 2
        lag = np.rint((d[:, j] - d[:, i]) * fs * interp).astype(int) + mid
        srp += r[np.clip(lag, 0, len(r) - 1)]
    k = int(np.argmax(srp))
    conf = float(srp[k] / (np.mean(np.abs(srp)) + 1e-12))
    return float(thetas[k]), conf


class MicStream:
    """Connects to the glasses' mic port and keeps the last `keep_s` seconds (int16, (frames, ch))."""

    def __init__(self, host: str, port: int = PORT, keep_s: float = 4.0):
        self.sock = socket.create_connection((host, port), timeout=5)
        self.sock.settimeout(5)
        h = self._read(8)
        if h[:2] != b"VM":
            raise ConnectionError(f"not a VoVi mic stream: {h!r}")
        self.ch, self.bits = h[2], h[3]
        self.fs = struct.unpack(">I", h[4:8])[0]
        self.keep = int(keep_s * self.fs)
        self.buf = np.zeros((0, self.ch), np.int16)
        self.total = 0
        self.lock = threading.Lock()
        self.alive = True
        self.recording: list[np.ndarray] | None = None
        threading.Thread(target=self._run, daemon=True).start()

    def _read(self, n: int) -> bytes:
        out = b""
        while len(out) < n:
            part = self.sock.recv(n - len(out))
            if not part:
                raise ConnectionError("glasses closed the mic stream")
            out += part
        return out

    def _run(self):
        try:
            while self.alive:
                h = self._read(4)
                if h[:2] != b"VA":
                    raise ConnectionError(f"bad block header {h!r}")
                frames = struct.unpack(">H", h[2:4])[0]
                a = np.frombuffer(self._read(frames * self.ch * 2), "<i2").reshape(frames, self.ch)
                with self.lock:
                    self.buf = np.concatenate([self.buf, a])[-self.keep:]
                    self.total += frames
                    if self.recording is not None:
                        self.recording.append(a.copy())
        except (OSError, ConnectionError) as e:
            if self.alive:
                print(f"[mic] stream ended: {e}")
            self.alive = False

    def latest(self, seconds: float) -> np.ndarray:
        with self.lock:
            return self.buf[-int(seconds * self.fs):].copy()

    def close(self):
        self.alive = False
        try:
            self.sock.close()
        except OSError:
            pass


def levels_dbfs(a: np.ndarray) -> np.ndarray:
    x = a.astype(np.float64) / 32768.0
    return 20 * np.log10(np.sqrt(np.mean(x ** 2, axis=0)) + 1e-9)


# ------------------------------------------------------------------ emulator (fake glasses)
def fractional_delay(x: np.ndarray, delay_samples: float) -> np.ndarray:
    n = len(x)
    f = np.fft.rfftfreq(n)
    return np.fft.irfft(np.fft.rfft(x) * np.exp(-2j * np.pi * f * delay_samples), n)


def emulate(port: int, angle: float, fs: int = 32000, ch: int = 2, block: int = 256):
    """Pretends to be the glasses: band-limited noise from `angle`, delayed per mic, + a little
    independent noise per mic. Real-time pace."""
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(1)
    print(f"[emulator] fake mic glasses on port {port}: source at {angle:+.0f} deg, {fs} Hz, {ch} mics")
    rng = np.random.default_rng(0)
    d = arrival_delays(angle, mic_pos(ch)) * fs    # samples
    while True:
        c, addr = srv.accept()
        print(f"[emulator] laptop connected from {addr[0]}")
        c.sendall(b"VM" + bytes([ch, 16]) + struct.pack(">I", fs))
        chunk = fs // 2                             # make half a second at a time, send it in blocks
        t0, sent = time.monotonic(), 0
        try:
            while True:
                src = rng.standard_normal(chunk + 64)
                spec = np.fft.rfft(src)
                fr = np.fft.rfftfreq(len(src), 1 / fs)
                spec[(fr < 200) | (fr > 6000)] = 0      # speech-like band
                src = np.fft.irfft(spec, len(src))
                sig = np.stack([fractional_delay(src, di)[32:32 + chunk] for di in d], -1)
                sig += 0.05 * rng.standard_normal(sig.shape)
                sig = np.clip(sig / np.abs(sig).max() * 8000, -32768, 32767).astype("<i2")
                for k in range(0, chunk, block):
                    b = sig[k:k + block]
                    c.sendall(b"VA" + struct.pack(">H", len(b)) + b.tobytes())
                    sent += len(b)
                    wait = t0 + sent / fs - time.monotonic()
                    if wait > 0:
                        time.sleep(wait)
        except OSError:
            print("[emulator] laptop gone")
            c.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("host", nargs="?", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--emulate", action="store_true", help="be the fake glasses instead")
    ap.add_argument("--angle", type=float, default=45.0, help="emulator: source direction (deg, + = right)")
    ap.add_argument("--seconds", type=float, default=0.0, help="stop after this long (0 = until Ctrl-C)")
    ap.add_argument("--mics", type=int, default=2, choices=[2, 4], help="emulator: number of mics (11/28 build: 2)")
    ap.add_argument("--out", default=None, help="also record everything to this WAV file")
    ap.add_argument("--window", type=float, default=0.5, help="seconds per direction estimate")
    a = ap.parse_args()
    if a.emulate:
        emulate(a.port, a.angle, ch=a.mics)
        return
    m = MicStream(a.host, a.port)
    print(f"[mic] {a.host}:{a.port}: {m.ch} mics, {m.fs} Hz, {m.bits} bit")
    if a.out:
        m.recording = []
    t0 = time.monotonic()
    try:
        while m.alive and (a.seconds <= 0 or time.monotonic() - t0 < a.seconds):
            time.sleep(a.window)
            blk = m.latest(a.window)
            if len(blk) < m.fs * a.window * 0.9:
                continue
            lv = " ".join(f"{x:6.1f}" for x in levels_dbfs(blk))
            msg = f"[mic] dBFS {lv}"
            if m.ch in (2, 4):
                th, conf = direction(blk.astype(np.float64), m.fs)
                msg += f"   direction {th:+5.0f} deg  (confidence {conf:.1f})"
            print(msg)
    except KeyboardInterrupt:
        pass
    m.close()
    if a.out and m.recording:
        data = np.concatenate(m.recording)
        with wave.open(a.out, "wb") as w:
            w.setnchannels(m.ch)
            w.setsampwidth(2)
            w.setframerate(m.fs)
            w.writeframes(data.astype("<i2").tobytes())
        print(f"[mic] wrote {a.out}: {len(data) / m.fs:.1f} s x {m.ch} channels")


if __name__ == "__main__":
    main()
