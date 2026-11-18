"""Per-eye alignment of the glasses display (one module = monocular, two = binocular).

For two eyes to fuse the two images into one HUD floating in front of the user:
  converge  each image moves toward the nose so the eyes' lines of sight meet at the image
            distance V (1.5 m): atan(IPD / 2 / V) per eye = 1.2 deg for IPD 63 mm
            = 17 px on the 240 px display (14.3 px/deg), 9 px on the 128 px one (7.8 px/deg)
  dx, dy, rot   per-eye corrections for what the mechanics get wrong; the eyes tolerate a
            little horizontal error but almost no vertical error -> calibrate:
            python -m vovi_hud.app --display glasses --glasses-eyes 2 --glasses-calib
            (crosshairs in both eyes; move one until they merge into one; s saves)
  flip      the optics mirror the screen; the left module is the mirror image of the right one,
            so by default its flip is the right one's with left/right swapped.
All shifts are in the eye's view (before the optical flip). Saved in data/glasses_calib.json.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CALIB = ROOT / "data" / "glasses_calib.json"
PX_PER_DEG = {128: 7.8, 240: 14.3}          # hardware/glasses/optics/optics.py (f 100 mm)
FLIP_CODE = {"h": 1, "v": 0, "hv": -1}
MIRROR_H = {"none": "h", "h": "none", "v": "hv", "hv": "v"}


class EyeCalib:
    def __init__(self, res: int, ipd_mm: float = 63.0, image_m: float = 1.5, flip_right: str = "none"):
        self.res, self.ipd, self.V = res, ipd_mm, image_m * 1000
        self.eyes = {"left": {"dx": 0.0, "dy": 0.0, "rot": 0.0, "flip": MIRROR_H[flip_right]},
                     "right": {"dx": 0.0, "dy": 0.0, "rot": 0.0, "flip": flip_right}}
        if CALIB.exists():
            d = json.loads(CALIB.read_text())
            if d.get("res") == res:
                for e in ("left", "right"):
                    self.eyes[e].update(d.get(e, {}))
                self.ipd = d.get("ipd_mm", self.ipd)

    def converge_px(self) -> float:
        return math.degrees(math.atan(self.ipd / 2 / self.V)) * PX_PER_DEG.get(self.res, self.res / 16.8)

    def save(self) -> Path:
        CALIB.parent.mkdir(parents=True, exist_ok=True)
        CALIB.write_text(json.dumps({"res": self.res, "ipd_mm": self.ipd, **self.eyes}, indent=1))
        return CALIB

    def apply(self, img: np.ndarray, eye: str, binocular: bool) -> np.ndarray:
        """View-space shift / rotation for one eye, then the optical flip."""
        e = self.eyes[eye]
        S = img.shape[1]
        inward = (self.converge_px() if binocular else 0.0) * (1 if eye == "left" else -1)   # toward the nose
        M = cv2.getRotationMatrix2D((S / 2, img.shape[0] / 2), e["rot"], 1.0)
        M[0, 2] += inward + e["dx"]
        M[1, 2] += e["dy"]
        out = cv2.warpAffine(img, M, (S, img.shape[0]), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0))
        return cv2.flip(out, FLIP_CODE[e["flip"]]) if e["flip"] != "none" else out


def pattern(S: int, eye: str, active: bool) -> np.ndarray:
    """Calibration target: centre cross + ring + horizon line (shared by both eyes) and an eye
    marker (left eye: bottom-left dot, right eye: bottom-right dot) to tell the eyes apart."""
    img = np.zeros((S, S, 3), np.uint8)
    c = S // 2
    col = (255, 255, 255)
    cv2.line(img, (c, int(S * 0.2)), (c, int(S * 0.8)), col, 1)
    cv2.line(img, (int(S * 0.1), c), (int(S * 0.9), c), col, 1)
    cv2.circle(img, (c, c), S // 6, col, 1, cv2.LINE_AA)
    for k in (-2, -1, 1, 2):                                   # ticks: spot rotation errors
        x = c + k * S // 8
        cv2.line(img, (x, c - 3), (x, c + 3), col, 1)
    mx = int(S * 0.12) if eye == "left" else int(S * 0.88)
    cv2.circle(img, (mx, int(S * 0.88)), max(2, S // 40), (80, 200, 255) if active else (120, 120, 120), -1)
    return img
