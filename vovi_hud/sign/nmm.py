"""Non-manual marker (NMM, 비수지 표현) channels — the renderer's face input.

Channel names follow Apple ARKit blendshapes, so the same data can come from
    * iPhone/iPad TrueDepth (ARKit, e.g. the Live Link Face app CSV)  -> livelink.py
    * MediaPipe FaceLandmarker blendshapes (no tongue)               -> from_mediapipe()
    * face-landmark geometry as a fallback                           -> from_geometry()
plus VoVi extras that neither tracker provides reliably (lipBite, teethShow);
these come from manual annotation or a future mouth-crop classifier.

Values are intensities in [0, 1] ("Left" = the signer's own left). Head
rotation is kept separately in radians: head = (yaw, pitch, roll), yaw + =
turn to the signer's left, pitch + = chin down, roll + = tilt to the signer's left.

Typical KSL functions (why each channel is kept):
    browInnerUp / browOuterUp*   yes/no question, topic, surprise
    browDown*                    wh-question, negation, effort
    eyeSquint* / eyeWide*        intensity, specificity ("exactly", "very")
    eyeBlink*                    clause boundary
    eyeLook*                     gaze: referencing a location, role shift
    noseSneer*                   negative evaluation, wrinkled-nose mouth gestures
    cheekPuff                    large / a lot
    cheekSquint*                 strong smile/squint intensity
    jawOpen, mouthFunnel/Pucker  mouth morphemes (e.g. "o"-shape, "oo" = thin/small)
    mouthSmile*/Frown*           evaluative stance
    mouthStretch*, mouthPress*, mouthRoll*   tension / effort mouth gestures
    mouthLeft/Right              lateral mouth gestures
    tongueOut                    "th" gesture: carelessly / without attention
    lipBite, teethShow           effort, difficulty
    head yaw / pitch / roll      negation (shake), affirmation (nod), role shift, conditionals
"""
from __future__ import annotations

import math

import numpy as np

SIDES = ("Left", "Right")
CHANNELS = [
    "browInnerUp", "browDownLeft", "browDownRight", "browOuterUpLeft", "browOuterUpRight",
    "eyeBlinkLeft", "eyeBlinkRight", "eyeSquintLeft", "eyeSquintRight", "eyeWideLeft", "eyeWideRight",
    "eyeLookUpLeft", "eyeLookUpRight", "eyeLookDownLeft", "eyeLookDownRight",
    "eyeLookInLeft", "eyeLookInRight", "eyeLookOutLeft", "eyeLookOutRight",
    "noseSneerLeft", "noseSneerRight", "cheekPuff", "cheekSquintLeft", "cheekSquintRight",
    "jawOpen", "jawForward", "jawLeft", "jawRight", "mouthClose", "mouthFunnel", "mouthPucker",
    "mouthLeft", "mouthRight", "mouthSmileLeft", "mouthSmileRight", "mouthFrownLeft", "mouthFrownRight",
    "mouthDimpleLeft", "mouthDimpleRight", "mouthStretchLeft", "mouthStretchRight",
    "mouthRollLower", "mouthRollUpper", "mouthShrugLower", "mouthShrugUpper",
    "mouthPressLeft", "mouthPressRight", "mouthLowerDownLeft", "mouthLowerDownRight",
    "mouthUpperUpLeft", "mouthUpperUpRight", "tongueOut",
    # VoVi extras
    "lipBite", "teethShow",
]


def empty() -> dict:
    return {c: 0.0 for c in CHANNELS}


def clean(d: dict | None) -> dict:
    out = empty()
    if d:
        for k, v in d.items():
            if k in out:
                out[k] = float(np.clip(v, 0.0, 1.0))
    return out


def head_from_matrix(m) -> tuple[float, float, float]:
    """Yaw, pitch, roll (radians) from a MediaPipe facial transformation matrix
    (camera image not mirrored)."""
    R = np.asarray(m, np.float64)[:3, :3]
    pitch = math.asin(float(np.clip(-R[1, 2], -1, 1)))
    yaw = math.atan2(R[0, 2], R[2, 2])
    roll = math.atan2(R[1, 0], R[1, 1])
    return (-yaw, -pitch, -roll)


def from_mediapipe(categories) -> dict:
    """MediaPipe FaceLandmarker blendshape list -> channel dict (tongueOut stays 0:
    MediaPipe's model does not output it)."""
    return clean({c.category_name: c.score for c in categories})


def from_geometry(feat: dict | None, neutral: dict) -> tuple[dict, tuple[float, float, float]]:
    """Rough channels from face-landmark geometry (nonmanual.features) when no
    blendshape tracker is available."""
    ch = empty()
    if feat is None:
        return ch, (0.0, 0.0, 0.0)
    d = {k: feat.get(k, neutral[k]) - neutral[k] for k in neutral}
    c = lambda x: float(np.clip(x, 0, 1))
    for s, k in (("Left", "l"), ("Right", "r")):
        up = c(d[f"brow_raise_{k}"] / 0.03)
        ch[f"browOuterUp{s}"] = up
        ch[f"browDown{s}"] = c(-d["brow_furrow"] / 0.04) + 0.5 * c(-d[f"brow_raise_{k}"] / 0.02)
        n = max(neutral[f"eye_open_{k}"], 1e-3)
        ch[f"eyeWide{s}"] = c(d[f"eye_open_{k}"] / (0.4 * n))
        ch[f"eyeSquint{s}"] = c(-d[f"eye_open_{k}"] / (0.4 * n))
        ch[f"eyeBlink{s}"] = c((0.35 * n - feat[f"eye_open_{k}"]) / (0.35 * n))
        ch[f"mouthSmile{s}"] = c(d["mouth_corner"] / 0.02)
        ch[f"mouthFrown{s}"] = c(-d["mouth_corner"] / 0.02)
        ch[f"mouthStretch{s}"] = c(d["mouth_width"] / 0.08)
    ch["browInnerUp"] = 0.5 * (ch["browOuterUpLeft"] + ch["browOuterUpRight"])
    ch["jawOpen"] = c(feat["mouth_open"] / 0.12)
    ch["mouthPucker"] = c(-d["mouth_width"] / 0.10)
    ch["cheekPuff"] = c(d["cheek_puff"] / 0.05)
    head = (float(d["head_yaw"]) * 0.9, float(d["head_pitch"]) * 3.0, float(feat["head_roll"]))
    return clean(ch), head


def lerp(a: dict | None, b: dict | None, t: float) -> dict | None:
    if a is None or b is None:
        return b if t >= 0.5 else a
    return {k: a.get(k, 0.0) + (b.get(k, 0.0) - a.get(k, 0.0)) * t for k in set(a) | set(b)}
