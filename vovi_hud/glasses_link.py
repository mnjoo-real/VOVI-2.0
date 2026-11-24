"""Wi-Fi link to the glasses display (ESP32-S3 + 240x240 LCD / 128x128 OLED).

The laptop draws the glasses frame (App.render_glasses) and sends it; the glasses only decode
and show it (hardware/glasses/firmware/vovi_glasses_display). Protocol, TCP (glasses = server):

    one eye:   b"VG" | uint32 big-endian length | JPEG
    two eyes:  b"VB" | uint32 length | JPEG left | uint32 length | JPEG right
    glasses -> laptop, once per shown frame: one byte b"A" (ack)
    vibration: b"VH" | 4 bytes motor amplitude 0-255 (R-front, R-back, L-front, L-back) |
               uint16 BE hold ms (the glasses stop the motors if no newer message comes) - no ack

Only the newest frame is kept: if the glasses are still busy, older frames are dropped, so lag
never builds up. One frame in flight at a time (wait for the ack) caps the rate at what the
glasses can decode and draw. Reconnects by itself.

    python -m vovi_hud.glasses_link --emulate              # fake glasses on this computer (port 3333)
    python -m vovi_hud.app --display glasses --glasses-host 127.0.0.1
"""
from __future__ import annotations

import argparse
import socket
import struct
import threading
import time

import cv2
import numpy as np

PORT = 3333
MAGIC = b"VG"
MAGIC2 = b"VB"
MAGIC_H = b"VH"
HAPTIC_HOLD_MS = 150


class GlassesLink:
    def __init__(self, host: str, port: int = PORT, quality: int = 80, max_fps: float = 20.0):
        self.addr = (host, port)
        self.quality, self.min_dt = quality, 1.0 / max_fps
        self._frame: np.ndarray | None = None
        self._cv = threading.Condition()
        self._stop = False
        self.connected = False
        self.sent = 0
        self.dropped = 0
        self.bytes = 0
        self.rtt_ms = 0.0                        # send -> ack (decode + draw on the glasses)
        self._haptic: bytes | None = None        # newest unsent vibration message
        self._h_last, self._h_t = b"\0\0\0\0", 0.0
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()

    def send(self, img_bgr) -> None:
        """Queue the newest frame: one image, or a (left, right) pair for two displays.
        Non-blocking; replaces an unsent frame."""
        with self._cv:
            if self._frame is not None:
                self.dropped += 1
            self._frame = img_bgr
            self._cv.notify()

    def haptic(self, amps) -> None:
        """Queue the 4 motor amplitudes (0..1). Sent at most every 40 ms while buzzing, and once
        when it stops; the glasses switch the motors off by themselves after HAPTIC_HOLD_MS."""
        b = bytes(int(round(255 * min(1.0, max(0.0, float(a))))) for a in amps)
        now = time.monotonic()
        if b == self._h_last and (not any(b) or now - self._h_t < 0.04):
            return
        self._h_last, self._h_t = b, now
        with self._cv:
            self._haptic = MAGIC_H + b + struct.pack(">H", HAPTIC_HOLD_MS)
            self._cv.notify()

    def status(self) -> str:
        if not self.connected:
            return f"glasses {self.addr[0]}: not connected"
        return f"glasses: {self.sent} frames, {self.rtt_ms:.0f} ms/frame, dropped {self.dropped}"

    def close(self) -> None:
        self._stop = True
        with self._cv:
            self._cv.notify()

    def _run(self):
        while not self._stop:
            try:
                with socket.create_connection(self.addr, timeout=3) as s:
                    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    s.settimeout(2)
                    self.connected = True
                    print(f"[glasses] connected to {self.addr[0]}:{self.addr[1]}")
                    last = 0.0
                    while not self._stop:
                        with self._cv:
                            while self._frame is None and self._haptic is None and not self._stop:
                                self._cv.wait(0.5)
                            img, self._frame = self._frame, None
                            hap, self._haptic = self._haptic, None
                        if hap is not None:
                            s.sendall(hap)                  # vibration: no ack, never waits for a frame
                        if img is None:
                            continue
                        wait = self.min_dt - (time.monotonic() - last)
                        if wait > 0:
                            time.sleep(wait)
                        parts = []
                        for im in (img if isinstance(img, tuple) else (img,)):
                            ok, jpg = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, self.quality])
                            parts.append(jpg.tobytes())
                        msg = (MAGIC2 if len(parts) == 2 else MAGIC) + b"".join(struct.pack(">I", len(b)) + b for b in parts)
                        b = msg
                        t0 = time.monotonic()
                        s.sendall(msg)
                        if s.recv(1) != b"A":
                            raise ConnectionError("no ack")
                        last = time.monotonic()
                        self.rtt_ms = 0.8 * self.rtt_ms + 0.2 * 1000 * (last - t0) if self.sent else 1000 * (last - t0)
                        self.sent += 1
                        self.bytes += len(b)
            except OSError as e:
                if self.connected:
                    print(f"[glasses] disconnected ({e}); retrying")
                self.connected = False
                time.sleep(1.0)


def emulate(port: int = PORT, scale: int = 2, decode_ms: float = 0.0):
    """Fake glasses: receive, decode and show frames (decode_ms: extra delay to mimic the ESP32)."""
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(1)
    print(f"[emulator] waiting on port {port}")
    while True:
        c, a = srv.accept()
        print(f"[emulator] connected from {a[0]}")
        n, t0 = 0, time.monotonic()
        try:
            while True:
                kind = _recv(c, 2)
                if kind == MAGIC_H:                          # vibration: show the 4 motors
                    m = _recv(c, 6)
                    _show_motors(m[:4])
                    continue
                if kind not in (MAGIC, MAGIC2):
                    raise ConnectionError("bad header")
                imgs = []
                for _ in range(2 if kind == MAGIC2 else 1):
                    jpg = _recv(c, struct.unpack(">I", _recv(c, 4))[0])
                    imgs.append(cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR))
                img = np.hstack([imgs[0], np.zeros((imgs[0].shape[0], 8, 3), np.uint8), imgs[1]]) if len(imgs) == 2 else imgs[0]
                if decode_ms:
                    time.sleep(decode_ms / 1000)
                c.sendall(b"A")
                n += 1
                cv2.imshow("glasses (emulated)", cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST))
                if cv2.waitKey(1) & 0xFF in (27, ord("q")):
                    return
                if n % 50 == 0:
                    print(f"[emulator] {n} frames, {n / (time.monotonic() - t0):.1f} fps, {len(jpg)} B/frame")
        except (ConnectionError, OSError) as e:
            print(f"[emulator] {e}")
        finally:
            c.close()


def _show_motors(amp: bytes):
    """Emulator: the 4 motors as bars (what the glasses' motors would do)."""
    img = np.full((120, 360, 3), 245, np.uint8)
    for i, (name, a) in enumerate(zip(("R-front", "R-back", "L-front", "L-back"), amp)):
        x = 20 + i * 85
        cv2.rectangle(img, (x, 95 - int(70 * a / 255)), (x + 50, 95), (20, 90, 230), -1)
        cv2.rectangle(img, (x, 25), (x + 50, 95), (150, 150, 150), 1)
        cv2.putText(img, name, (x - 4, 112), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (40, 40, 40), 1)
    cv2.imshow("glasses motors (emulated)", img)
    cv2.waitKey(1)


def _recv(c, n):
    b = bytearray()
    while len(b) < n:
        chunk = c.recv(n - len(b))
        if not chunk:
            raise ConnectionError("closed")
        b += chunk
    return bytes(b)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--emulate", action="store_true")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--decode-ms", type=float, default=0.0)
    a = ap.parse_args()
    if a.emulate:
        emulate(a.port, decode_ms=a.decode_ms)


if __name__ == "__main__":
    main()
