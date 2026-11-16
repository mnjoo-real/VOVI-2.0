"""Non-manual markers (비수지 표현) measured from face/pose keypoints.

In KSL the face and head carry grammar, not only feeling: raised brows mark
yes/no questions and topics, furrowed brows mark wh-questions, a head shake
negates, mouth shapes act as adverbs/adjectives (e.g. puffed cheeks = big,
pursed lips = small/thin), and eye aperture marks intensity. These are the
signals kept by the simplified face.

All measures are scale-free (divided by face height/width) so they compare
across signers and camera distance:

    brow_raise_l/r   eye-to-brow gap / face height          (up  = raised)
    brow_furrow      inner-brow distance / face width       (low = furrowed)
    eye_open_l/r     eye aperture / eye width
    mouth_open       inner-lip gap / face height
    mouth_width      lip-corner distance / face width       (high = spread, low = pursed)
    mouth_corner     (lip centre y - corner y) / face height (+ = corners up)
    cheek_puff       cheek-to-cheek width / face width
    head_yaw         nose offset from face centre / half face width   (-1..1, + = signer's left)
    head_pitch       (nose y - eye-line y) / face height  (+ = chin down / nod)
    head_roll        eye-line angle in radians
    shoulder_raise   (nose y - shoulder y) shrink vs neutral: + = shoulders up

`NEUTRAL` holds typical relaxed values; `calibrate()` replaces them with a
signer's own neutral face so that only *deviations* are drawn and exaggerated.
"""
from __future__ import annotations

import math

import numpy as np

from . import keypoints as kp

NEUTRAL = {
    "brow_raise_l": 0.105, "brow_raise_r": 0.105, "brow_furrow": 0.26,
    "eye_open_l": 0.30, "eye_open_r": 0.30,
    "mouth_open": 0.0, "mouth_width": 0.38, "mouth_corner": 0.0, "cheek_puff": 0.80,
    "head_yaw": 0.0, "head_pitch": 0.13, "head_roll": 0.0, "neck": 0.95,
}


def _d(a, b) -> float:
    return float(np.linalg.norm(np.asarray(a)[:2] - np.asarray(b)[:2]))


def _eye_open(g: np.ndarray) -> float:
    # [0] corner, [1][2] upper lid, [3] corner, [4][5] lower lid (pairs 1-5, 2-4)
    w = _d(g[0], g[3]) + 1e-6
    return (_d(g[1], g[5]) + _d(g[2], g[4])) / 2 / w


def features(frame: dict | None) -> dict | None:
    if frame is None or frame.get("face") is None:
        return None
    f = frame["face"]
    oval = f["oval"]
    top, chin, right, left = oval[0], oval[18], oval[8], oval[28]   # 10, 152, 454, 234
    face_h = _d(top, chin) + 1e-6
    face_w = _d(left, right) + 1e-6
    cx = (left[0] + right[0]) / 2
    eye_l, eye_r = f["eye_l"].mean(0), f["eye_r"].mean(0)
    eye_mid = (eye_l + eye_r) / 2

    def inner(g):  # brow point closest to the face midline
        return g[np.argmin(np.abs(g[:, 0] - cx))]

    lo, li = f["lips_out"], f["lips_in"]
    lip_mid_y = (lo[3][1] + lo[9][1]) / 2               # 0 (top) and 17 (bottom)
    corner_y = (lo[0][1] + lo[6][1]) / 2                # 61, 291
    nose = f["nose"][0] if "nose" in f else frame["pose"][kp.NOSE]
    out = {
        "brow_raise_l": (eye_l[1] - f["brow_l"][:, 1].mean()) / face_h,
        "brow_raise_r": (eye_r[1] - f["brow_r"][:, 1].mean()) / face_h,
        "brow_furrow": _d(inner(f["brow_l"]), inner(f["brow_r"])) / face_w,
        "eye_open_l": _eye_open(f["eye_l"]),
        "eye_open_r": _eye_open(f["eye_r"]),
        "mouth_open": _d(li[2], li[6]) / face_h,             # 13, 14
        "mouth_width": _d(lo[0], lo[6]) / face_w,
        "mouth_corner": (lip_mid_y - corner_y) / face_h,
        "cheek_puff": _d(f["cheeks"][0], f["cheeks"][1]) / face_w if "cheeks" in f else NEUTRAL["cheek_puff"],
        "head_yaw": (nose[0] - cx) / (face_w / 2),
        "head_pitch": (nose[1] - eye_mid[1]) / face_h,
        "head_roll": math.atan2(eye_l[1] - eye_r[1], eye_l[0] - eye_r[0]),
    }
    pose = frame.get("pose")
    if pose is not None:  # origin = shoulder midpoint, unit = shoulder width
        out["neck"] = float(-pose[kp.NOSE][1])
    return {k: float(v) for k, v in out.items()}


def calibrate(samples: list[dict]) -> dict:
    """Neutral = median of feature dicts recorded while the signer rests."""
    keys = set(NEUTRAL) & set().union(*samples) if samples else set()
    neutral = dict(NEUTRAL)
    for k in keys:
        vals = [s[k] for s in samples if k in s]
        if vals:
            neutral[k] = float(np.median(vals))
    return neutral


def deviations(feat: dict | None, neutral: dict) -> dict:
    """Feature minus neutral (0 everywhere when no face is visible)."""
    if feat is None:
        return {k: 0.0 for k in NEUTRAL}
    return {k: feat.get(k, neutral[k]) - neutral[k] for k in NEUTRAL}
