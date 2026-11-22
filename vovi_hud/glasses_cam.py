"""Camera of the hearing person's glasses (XIAO ESP32S3 Sense) -> laptop, over Wi-Fi.

The camera looks at the signer in front of the wearer; the laptop recognises the signs
(vovi_recog.live) and sends the text back to the same glasses' display (vovi_hud.app
--hearing-glasses). Protocol, TCP (glasses = server, port 3334):

    glasses -> laptop:  b"VC" | uint32 big-endian length | JPEG     (one camera frame)
    laptop -> glasses:  b"A" after each frame (ack)

One frame in flight and the camera driver's "grab latest" mode: the laptop always gets the
newest picture, so lag never builds up (a slow link lowers the frame rate, not the freshness).

    python -m vovi_hud.glasses_cam --emulate                     # fake camera glasses: this webcam
    python -m vovi_hud.glasses_cam --emulate --video sign.mp4    # ... or a video (loops)
    python -m vovi_hud.glasses_cam --view 127.0.0.1              # show what arrives
"""
from __future__ import annotations

import argparse
import socket
import struct
import threading
import time

import cv2
import numpy as np

PORT = 3334
MAGIC = b"VC"
ROTATE = {0: None, 90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}


class LocalCamera:
    """Stand-in for the hearing glasses' camera on the laptop (no XIAO Sense): the same .latest() /
    .status() / .close() as GlassesCamera. index None: the app pushes the frames of its own camera
    (one webcam does both jobs); otherwise this opens camera <index> (e.g. an iPhone via Continuity
    Camera worn at head height) and reads it in the background."""

    def __init__(self, index: int | None = None, width: int = 640, height: int = 480):
        self._lock = threading.Lock()
        self._frame: np.ndarray | None = None
        self._t = 0.0
        self.n = 0
        self.fps = 0.0
        self.index = index
        self.connected = True
        self._stop = False
        if index is not None:
            self.cap = cv2.VideoCapture(index, cv2.CAP_AVFOUNDATION)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            if not self.cap.isOpened():
                raise SystemExit(f"hearing camera {index} not found")
            threading.Thread(target=self._run, daemon=True).start()

    def push(self, img):
        now = time.monotonic()
        with self._lock:
            self.fps = 0.9 * self.fps + 0.1 / max(now - self._t, 1e-3) if self.n else 0.0
            self._frame, self._t = img, now
            self.n += 1

    def latest(self):
        with self._lock:
            return self._frame, self.n, (time.monotonic() - self._t) if self._frame is not None else 1e9

    def status(self) -> str:
        src = "laptop camera" if self.index is None else f"camera {self.index}"
        return f"{src} (hearing side): {self.fps:.0f} fps"

    def close(self):
        self._stop = True

    def _run(self):
        while not self._stop:
            ok, img = self.cap.read()
            if ok:
                self.push(img)
            else:
                time.sleep(0.05)
        self.cap.release()


class LocalDisplay:
    """Stand-in for the hearing glasses' display: keeps the frame; the app shows it in its window."""

    def __init__(self):
        self.sent = 0

    def send(self, img):
        self.sent += 1

    def status(self) -> str:
        return "display: laptop window"

    def close(self):
        pass


class GlassesCamera:
    """Background receiver: .latest() -> (frame BGR or None, frame number, age in s)."""

    def __init__(self, host: str, port: int = PORT, rotate: int = 0):
        self.addr = (host, port)
        self.rot = ROTATE[rotate]
        self._lock = threading.Lock()
        self._frame: np.ndarray | None = None
        self._t = 0.0
        self.n = 0
        self.fps = 0.0
        self.bytes = 0
        self.connected = False
        self._stop = False
        threading.Thread(target=self._run, daemon=True).start()

    def latest(self):
        with self._lock:
            return self._frame, self.n, (time.monotonic() - self._t) if self._frame is not None else 1e9

    def status(self) -> str:
        if not self.connected:
            return f"camera {self.addr[0]}: not connected"
        return f"camera: {self.n} frames, {self.fps:.1f} fps, {self.bytes / max(1, self.n) / 1000:.0f} KB/frame"

    def close(self):
        self._stop = True

    def _run(self):
        while not self._stop:
            try:
                with socket.create_connection(self.addr, timeout=3) as s:
                    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    s.settimeout(5)
                    self.connected = True
                    print(f"[hearing-cam] connected to {self.addr[0]}:{self.addr[1]}")
                    t_prev = time.monotonic()
                    while not self._stop:
                        if _recv(s, 2) != MAGIC:
                            raise ConnectionError("bad header")
                        jpg = _recv(s, struct.unpack(">I", _recv(s, 4))[0])
                        s.sendall(b"A")                     # ack first: the camera grabs the next picture
                        img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
                        if img is None:
                            continue
                        if self.rot is not None:
                            img = cv2.rotate(img, self.rot)
                        now = time.monotonic()
                        with self._lock:
                            self._frame, self._t = img, now
                            self.n += 1
                        self.bytes += len(jpg)
                        self.fps = 0.9 * self.fps + 0.1 / max(now - t_prev, 1e-3) if self.n > 1 else 0.0
                        t_prev = now
            except OSError as e:
                if self.connected:
                    print(f"[hearing-cam] disconnected ({e}); retrying")
                self.connected = False
                time.sleep(1.0)


def _recv(c, n):
    b = bytearray()
    while len(b) < n:
        chunk = c.recv(n - len(b))
        if not chunk:
            raise ConnectionError("closed")
        b += chunk
    return bytes(b)


def emulate(port: int = PORT, camera: int = 0, video: str | None = None, size=(640, 480), quality: int = 80,
            fps: float = 20.0):
    """Fake camera glasses: serve this computer's webcam (or a looping video) with the glasses' protocol."""
    src = cv2.VideoCapture(video) if video else cv2.VideoCapture(camera, cv2.CAP_AVFOUNDATION)
    if not src.isOpened():
        raise SystemExit(f"cannot open {video or f'camera {camera}'}")
    vfps = src.get(cv2.CAP_PROP_FPS) or 30.0
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(1)
    print(f"[cam-emulator] {video or f'camera {camera}'} on port {port}, {size[0]}x{size[1]}")
    t_video, pos = time.monotonic(), 0
    while True:
        c, a = srv.accept()
        print(f"[cam-emulator] connected from {a[0]}")
        try:
            while True:
                if video:                                   # real-time playback: drop frames we are late for
                    want = int((time.monotonic() - t_video) * vfps)
                    while pos < want - 1 and src.grab():
                        pos += 1
                ok, img = src.read()
                pos += 1
                if not ok:                                  # loop the video
                    src.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    t_video, pos = time.monotonic(), 0
                    continue
                img = cv2.resize(img, size, interpolation=cv2.INTER_AREA)
                jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes()
                c.sendall(MAGIC + struct.pack(">I", len(jpg)) + jpg)
                if _recv(c, 1) != b"A":
                    raise ConnectionError("no ack")
                time.sleep(1 / fps)
        except (ConnectionError, OSError) as e:
            print(f"[cam-emulator] {e}")
        finally:
            c.close()


def view(host: str, port: int = PORT, rotate: int = 0):
    cam = GlassesCamera(host, port, rotate)
    last = -1
    while True:
        img, n, age = cam.latest()
        if img is not None and n != last:
            last = n
            cv2.putText(img, cam.status(), (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            cv2.imshow("hearing glasses camera", img)
        if cv2.waitKey(5) & 0xFF in (27, ord("q")):
            break


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--emulate", action="store_true")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--video")
    ap.add_argument("--view", metavar="HOST")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--rotate", type=int, default=0, choices=list(ROTATE))
    a = ap.parse_args()
    if a.emulate:
        emulate(a.port, a.camera, a.video)
    elif a.view:
        view(a.view, a.port, a.rotate)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
