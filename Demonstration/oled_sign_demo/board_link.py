"""USB-serial link to the vovi_oled_sign firmware (protocol in vovi_oled_sign.ino).

    .venv/bin/python Demonstration/oled_sign_demo/board_link.py      # mic level meter (4 mics)
"""
from __future__ import annotations

import glob
import struct
import threading
import time
from collections import deque

import numpy as np
import serial

BAUD = 921600
SR = 16000
HDR = b"VOB1"


def _ulaw_table() -> np.ndarray:
    """G.711 mu-law byte -> float in -1..1 (int16 scale / 32768)."""
    u = ~np.arange(256, dtype=np.int32) & 0xFF
    sign, exp, mant = u & 0x80, (u >> 4) & 0x07, u & 0x0F
    mag = (((mant << 3) + 0x84) << exp) - 0x84
    return (np.where(sign, -mag, mag) / 32768.0).astype(np.float32)


ULAW = _ulaw_table()


def find_port() -> str:
    ports = sorted(glob.glob("/dev/cu.usbserial-*") + glob.glob("/dev/cu.SLAB_USBtoUART*"))
    if not ports:
        raise SystemExit("board not found: plug the CP2102 (UART) USB port in")
    return ports[0]


class BoardLink:
    """Reads mic packets in a thread (on_audio(float32 (n, 4): mic 1..4) callback), writes OLED frames."""

    def __init__(self, port: str | None = None, on_audio=None):
        self.ser = serial.Serial(port or find_port(), BAUD, timeout=0.1)
        self.ser.reset_input_buffer()
        self.on_audio = on_audio
        self.rms = np.zeros(4)               # per-mic RMS (int16 scale) of the last packet
        self.packets = 0
        self.acks: deque = deque(maxlen=50)   # (cmd, pwm-attach bits, values[4]) replies to VOH1 / VOD1
        self._wlock = threading.Lock()
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()

    def _run(self):
        buf = bytearray()
        while not self._stop.is_set():
            buf += self.ser.read(4096)
            while (j := buf.find(b"VOK1")) >= 0 and len(buf) >= j + 10:     # acks sit between packets
                self.acks.append((chr(buf[j + 4]), buf[j + 5], list(buf[j + 6:j + 10])))
                del buf[j:j + 10]
            while True:
                i = buf.find(HDR)
                if i < 0:
                    del buf[:-3]
                    break
                if len(buf) < i + 14:
                    del buf[:i]
                    break
                n, *rms = struct.unpack_from("<H4H", buf, i + 4)
                end = i + 14 + 4 * n
                if n > 2048:
                    del buf[:i + 4]
                    continue
                if len(buf) < end:
                    del buf[:i]
                    break
                pcm = ULAW[np.frombuffer(bytes(buf[i + 14:end]), np.uint8)].reshape(n, 4)
                del buf[:end]
                self.rms = np.array(rms, float)
                self.packets += 1
                if self.on_audio is not None:
                    self.on_audio(pcm)

    def send_frame(self, screen: int, bitmap: bytes):
        assert len(bitmap) == 1024 and screen in (0, 1)
        with self._wlock:
            self.ser.write(b"VOF1" + bytes([screen]) + bitmap)

    def send_motors(self, amps, hold_ms: int = 300):
        """4 motor amplitudes 0..255 (motor 1..4 = by mic 1..4); the board stops them after hold_ms."""
        a = bytes(int(max(0, min(255, v))) for v in amps)
        with self._wlock:
            self.ser.write(b"VOH1" + a + struct.pack("<H", hold_ms))

    def motors_dc(self, mask: int):
        """Wiring test: bit i = motor i fully on (plain 3.3 V on the base, no PWM); 0 = back to PWM."""
        with self._wlock:
            self.ser.write(b"VOD1" + bytes([mask & 0x0F]))

    def set_gain(self, shift: int = 13):
        """32-bit I2S slot >> shift before mu-law (lower = louder)."""
        with self._wlock:
            self.ser.write(b"VOM1" + bytes([0, shift]))

    def close(self):
        self._stop.set()
        self._t.join(1)
        self.ser.close()


def dbfs(x: float) -> float:
    return 20 * np.log10(max(x, 1e-3) / 32768)


if __name__ == "__main__":
    link = BoardLink()
    hist = deque(maxlen=30)
    t0 = time.time()
    try:
        while True:
            time.sleep(0.25)
            hist.append(link.rms.copy())
            peak = np.max(hist, axis=0)
            bars = "  ".join(f"M{c + 1} {dbfs(link.rms[c]):6.1f} dB (peak {dbfs(peak[c]):6.1f})" for c in range(4))
            print(f"{time.time() - t0:5.1f}s {link.packets:5d} pkt  {bars}", flush=True)
    except KeyboardInterrupt:
        link.close()
