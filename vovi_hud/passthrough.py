"""Video passthrough: make the laptop screen look transparent.

A camera on the back of the lid (facing the people the user is talking to) is shown behind
the HUD, cropped so the screen works like a window:

  size     the screen covers 2 * atan(screen_w / 2 / eye) of the user's view (14" laptop,
           31 cm wide, eyes 55 cm away: 31 deg). The camera image is cropped to that angle,
           so people appear life-size: crop width = tan(screen half-angle) / tan(camera half-FOV)
           of the image (a 78 deg webcam: 35 %).
  offset   the camera sits above the screen centre (on the lid edge); for people SCENE_M
           away the crop is moved down by f * offset / distance pixels.
  parallax optional, with the built-in front camera: a real window shows a different part of
           the room when the head moves, so the crop moves opposite to the head (head
           offset dx cm -> f * dx / eye pixels). Head position = face centre in the front
           camera, relative to a calibrated neutral position (key c).
"""
from __future__ import annotations

import math

import cv2
import numpy as np


class PassthroughView:
    def __init__(self, screen_cm: float = 31.0, eye_cm: float = 55.0, cam_hfov: float = 78.0,
                 offset_cm: float = 10.0, scene_m: float = 1.5, front_hfov: float = 78.0,
                 smooth: float = 0.25):
        self.screen_cm, self.eye_cm = screen_cm, eye_cm
        self.cam_hfov, self.front_hfov = cam_hfov, front_hfov
        self.offset_cm, self.scene_m = offset_cm, scene_m
        self.smooth = smooth
        self.head = np.zeros(2)                 # smoothed (right, up) head offset in cm
        self._neutral: np.ndarray | None = None
        self._raw = None
        self.rect = (0.0, 0.0, 1.0, 1.0)        # crop x0, y0, w, h in camera pixels
        self.out = (1, 1)

    # ------------------------------------------------------------ geometry
    def crop_fraction(self) -> float:
        """Share of the camera image width the screen covers (1 = whole image)."""
        return math.tan(math.atan(self.screen_cm / 2 / self.eye_cm)) / math.tan(math.radians(self.cam_hfov) / 2)

    def window(self, cam_w: int, cam_h: int, out_w: int, out_h: int):
        f = (cam_w / 2) / math.tan(math.radians(self.cam_hfov) / 2)
        w = cam_w * self.crop_fraction()
        h = w * out_h / out_w
        if w > cam_w or h > cam_h:              # camera narrower than the window: use it all
            s = min(cam_w / w, cam_h / h)
            w, h = w * s, h * s
        cx = cam_w / 2 - f * self.head[0] / self.eye_cm
        cy = cam_h / 2 + f * self.offset_cm / (self.scene_m * 100) + f * self.head[1] / self.eye_cm
        cx = float(np.clip(cx, w / 2, cam_w - w / 2))
        cy = float(np.clip(cy, h / 2, cam_h - h / 2))
        return cx - w / 2, cy - h / 2, w, h

    def render(self, frame: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
        H, W = frame.shape[:2]
        x0, y0, w, h = self.window(W, H, out_w, out_h)
        self.rect, self.out = (x0, y0, w, h), (out_w, out_h)
        M = np.array([[out_w / w, 0, -x0 * out_w / w], [0, out_h / h, -y0 * out_h / h]], np.float32)
        return cv2.warpAffine(frame, M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def to_view(self, x: float, y: float) -> tuple[float, float]:
        """Camera pixel -> screen pixel (may be outside the screen)."""
        x0, y0, w, h = self.rect
        return (x - x0) * self.out[0] / w, (y - y0) * self.out[1] / h

    # ---------------------------------------------------------------- head
    def update_head(self, face_center, front_w: int, front_h: int) -> None:
        """Face centre (pixels) in the unmirrored front camera. The user's right appears on the
        image's left, so moving right = smaller x."""
        if face_center is None:
            return
        tx = math.tan(math.radians(self.front_hfov) / 2)
        ty = tx * front_h / front_w
        u, v = face_center[0] / front_w, face_center[1] / front_h
        raw = np.array([(0.5 - u) * 2 * tx * self.eye_cm, (0.5 - v) * 2 * ty * self.eye_cm])
        self._raw = raw
        if self._neutral is None:
            self._neutral = raw.copy()
        self.head = (1 - self.smooth) * self.head + self.smooth * (raw - self._neutral)

    def calibrate(self) -> None:
        """Current head position = straight in front of the screen."""
        if self._raw is not None:
            self._neutral = self._raw.copy()
        self.head[:] = 0
