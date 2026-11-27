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
    python -m vovi_hud.glasses_cam --view serial                 # ESP32-CAM-MB over USB (no Wi-Fi)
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


SENSE_SIZES = {"vga": (640, 480), "qvga": (320, 240)}   # firmware CAM_SIZE options


class SenseCamera:
    """Makes a webcam picture look like what the XIAO ESP32S3 Sense camera sends (firmware settings
    in hardware/glasses/firmware/vovi_glasses_display.ino):
      - sensor OV3660 (datasheet: 2048x1536, 4:3; OV2640 / OV5640 on other batches) -> 4:3 centre crop
      - CAM_SIZE FRAMESIZE_VGA 640x480 (or QVGA 320x240)
      - JPEG, CAM_QUALITY 14 ~ 25-40 KB per VGA frame: the OpenCV quality is chosen so a frame is about
        target_kb (esp32-camera's 0-63 scale is not the same scale as libjpeg's 1-100)
      - frame rate: Wi-Fi with one frame in flight -> max_fps (an estimate until measured on the board)
      - optional: a narrower lens than the webcam (hfov_deg; the datasheet gives no field of view)."""

    def __init__(self, size: str = "vga", target_kb: float = 32.0, max_fps: float = 15.0,
                 hfov_deg: float | None = None, webcam_hfov_deg: float = 78.0):
        self.size = SENSE_SIZES[size]
        self.target = target_kb * (1 if size == "vga" else 0.25) * 1000
        self.min_dt = 1.0 / max_fps
        self.zoom = 1.0
        if hfov_deg and hfov_deg < webcam_hfov_deg:
            import math
            self.zoom = math.tan(math.radians(webcam_hfov_deg) / 2) / math.tan(math.radians(hfov_deg) / 2)
        self.q = 60
        self._t = 0.0
        self.kb = 0.0

    def due(self, now: float) -> bool:
        if now - self._t < self.min_dt:
            return False
        self._t = now
        return True

    def __call__(self, img):
        h, w = img.shape[:2]
        cw, ch = (w, w * 3 // 4) if w * 3 <= h * 4 else (h * 4 // 3, h)        # 4:3 sensor
        cw, ch = int(cw / self.zoom), int(ch / self.zoom)
        x, y = (w - cw) // 2, (h - ch) // 2
        img = cv2.resize(img[y:y + ch, x:x + cw], self.size, interpolation=cv2.INTER_AREA)
        jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, self.q])[1]
        n = len(jpg)                                       # steer the quality toward the target size
        self.q = int(np.clip(self.q + (2 if n < 0.85 * self.target else -2 if n > 1.15 * self.target else 0), 10, 95))
        self.kb = 0.9 * self.kb + 0.1 * n / 1000 if self.kb else n / 1000
        return cv2.imdecode(jpg, cv2.IMREAD_COLOR)

    def status(self) -> str:
        return f"Sense sim {self.size[0]}x{self.size[1]} JPEG q{self.q} {self.kb:.0f} KB"


class LocalCamera:
    """Stand-in for the hearing glasses' camera on the laptop (no XIAO Sense): the same .latest() /
    .status() / .close() as GlassesCamera. index None: the app pushes the frames of its own camera
    (one webcam does both jobs); otherwise this opens camera <index> (e.g. an iPhone via Continuity
    Camera worn at head height) and reads it in the background."""

    def __init__(self, index: int | None = None, width: int = 640, height: int = 480,
                 sense: "SenseCamera | None" = None):
        self.sense = sense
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
        if self.sense is not None:
            if not self.sense.due(now):
                return
            img = self.sense(img)
        with self._lock:
            self.fps = 0.9 * self.fps + 0.1 / max(now - self._t, 1e-3) if self.n else 0.0
            self._frame, self._t = img, now
            self.n += 1

    def latest(self):
        with self._lock:
            return self._frame, self.n, (time.monotonic() - self._t) if self._frame is not None else 1e9

    def status(self) -> str:
        src = "laptop camera" if self.index is None else f"camera {self.index}"
        sim = f" -> {self.sense.status()}" if self.sense is not None else ""
        return f"{src} (hearing side){sim}: {self.fps:.0f} fps"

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


class SerialCamera:
    """ESP32-CAM on the ESP32-CAM-MB plugged into the laptop (USB serial, no Wi-Fi; 11/28 backup).
    Same .latest() / .status() / .close() as GlassesCamera. The laptop sends b"S" + b"Q" (320x240) or b"V"
    (640x480); the camera answers with the usual b"VC" + length + JPEG frames, one 'A' per frame."""

    def __init__(self, port: str | None = None, baud: int = 2000000, size: str = "Q", rotate: int = 0):
        self.port, self.baud, self.size = port, baud, size
        self.rot = ROTATE[rotate]
        self.addr = (port or "serial", 0)
        self._lock = threading.Lock()
        self._frame: np.ndarray | None = None
        self._t = 0.0
        self.n = 0
        self.fps = 0.0
        self.bytes = 0
        self.connected = False
        self._stop = False
        threading.Thread(target=self._run, daemon=True).start()

    latest = GlassesCamera.latest

    def status(self) -> str:
        if not self.connected:
            return f"USB camera {self.port or '(searching)'}: not connected"
        return f"USB camera: {self.n} frames, {self.fps:.1f} fps, {self.bytes / max(1, self.n) / 1000:.0f} KB/frame"

    def close(self):
        self._stop = True

    @staticmethod
    def find_port() -> str | None:
        import glob
        ports = sorted(glob.glob("/dev/cu.usbserial-*") + glob.glob("/dev/cu.wchusbserial*"))
        return ports[0] if ports else None

    def _open(self):
        import serial
        port = self.port or self.find_port()
        if port is None:
            raise OSError("no USB serial port (ESP32-CAM-MB plugged in?)")
        s = serial.Serial()
        s.port, s.baudrate, s.timeout = port, self.baud, 0.5
        s.dtr = s.rts = False           # the MB wires DTR/RTS to IO0/EN: keep the camera running, not in download mode
        s.open()
        self.port = port
        return s

    def _read_frame(self, s) -> bytes:
        t0 = time.monotonic()
        prev = b""
        while True:                                       # resync on "VC" (boot text / broken frames are skipped)
            b = s.read(1)
            if not b:
                if time.monotonic() - t0 > 3.0:
                    raise TimeoutError("no frame")
                continue
            if prev == b"V" and b == b"C":
                break
            prev = b
        n = struct.unpack(">I", s.read(4))[0]
        if not 100 < n < 400_000:
            raise ValueError(f"bad length {n}")
        jpg = s.read(n)
        if len(jpg) != n:
            raise TimeoutError("short frame")
        return jpg

    def _run(self):
        while not self._stop:
            try:
                with self._open() as s:
                    s.reset_input_buffer()
                    s.write(b"S" + self.size.encode())
                    print(f"[hearing-cam] USB serial {self.port} @ {self.baud}")
                    t_prev = time.monotonic()
                    while not self._stop:
                        try:
                            jpg = self._read_frame(s)
                        except ValueError:
                            continue
                        except TimeoutError:                # camera reset or missed the request: ask again
                            s.write(b"S" + self.size.encode())
                            continue
                        s.write(b"A")
                        img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
                        if img is None:
                            continue
                        if self.rot is not None:
                            img = cv2.rotate(img, self.rot)
                        now = time.monotonic()
                        with self._lock:
                            self._frame, self._t = img, now
                            self.n += 1
                        self.connected = True
                        self.bytes += len(jpg)
                        self.fps = 0.9 * self.fps + 0.1 / max(now - t_prev, 1e-3) if self.n > 1 else 0.0
                        t_prev = now
            except Exception as e:                          # unplugged / port busy (Serial Monitor open?)
                if self.connected:
                    print(f"[hearing-cam] USB serial lost ({e}); retrying")
                self.connected = False
                time.sleep(1.0)


def make_camera(addr: str, rotate: int = 0):
    """--hearing-cam entry -> camera: "serial[:PORT]" / "usb[:PORT]" (+ "@vga" for 640x480) = SerialCamera,
    anything else = GlassesCamera at HOST[:PORT]."""
    a = addr.strip()
    size = "Q"
    if a.endswith("@vga"):
        a, size = a[:-4], "V"
    kind, _, rest = a.partition(":")
    if kind in ("serial", "usb"):
        return SerialCamera(rest or None, size=size, rotate=rotate)
    return GlassesCamera(kind, int(rest or PORT), rotate)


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
    cam = make_camera(host, rotate) if host.split(":")[0] in ("serial", "usb") else GlassesCamera(host, port, rotate)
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


class BestOfCameras:
    """Several cameras (11/28 hearing glasses: an ESP32-CAM on each side); .latest() gives the frames of the
    one that currently sees the signer best, so turning the head a little does not lose them.
    Every `every` seconds each camera's newest frame is scored by a quick face check (a big face near the
    middle = the person signing to the wearer); the best one is kept until another scores clearly higher
    (hysteresis, no flicker). A camera with no frame for a second scores nothing.
    Same interface as GlassesCamera: latest() -> (frame, frame number, age s), status(), close()."""

    def __init__(self, cams: list, names: list[str] | None = None, every: float = 1.0, margin: float = 1.3):
        import cv2
        self.cams, self.names = cams, names or [f"cam {i + 1}" for i in range(len(cams))]
        self.every, self.margin = every, margin
        self.face = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        self.active, self._t, self._last = 0, -1e9, (-1, -1)
        self.n = 0
        self.scores = [0.0] * len(cams)

    def score(self, img) -> float:
        """Biggest face's area (fraction of the frame) x how central it is; 0 when there is no face."""
        import cv2
        if img is None:
            return 0.0
        h, w = img.shape[:2]
        k = 320 / max(w, h)
        g = cv2.cvtColor(cv2.resize(img, (int(w * k), int(h * k))), cv2.COLOR_BGR2GRAY)
        faces = self.face.detectMultiScale(g, 1.15, 4, minSize=(16, 16))
        best = 0.0
        for x, y, fw, fh in faces:
            cx = (x + fw / 2) / g.shape[1] - 0.5
            best = max(best, (fw * fh) / (g.shape[0] * g.shape[1]) * (1.0 - min(1.0, abs(cx) * 1.5)))
        return best

    def pick(self, now: float | None = None):
        now = time.monotonic() if now is None else now
        if now - self._t < self.every:
            return
        self._t = now
        s = []
        for c in self.cams:
            img, _, age = c.latest()
            s.append(self.score(img) if age < 1.0 else 0.0)
        self.scores = s
        best = max(range(len(s)), key=lambda i: s[i])
        cur_ok = self.cams[self.active].latest()[2] < 1.0
        if not cur_ok or s[best] > self.margin * s[self.active] + 1e-4:
            self.active = best

    def latest(self):
        self.pick()
        img, n, age = self.cams[self.active].latest()
        key = (self.active, n)
        if key != self._last:                       # a new frame (or a switch) -> new number
            self._last, self.n = key, self.n + 1
        return img, self.n, age

    def status(self) -> str:
        parts = [f"{nm}{' *' if i == self.active else ''} {self.scores[i]:.3f}" for i, nm in enumerate(self.names)]
        return f"{self.names[self.active]} in use ({' | '.join(parts)}) - " + self.cams[self.active].status()

    def close(self):
        for c in self.cams:
            c.close()
