"""Signer-independent keypoint format shared by the recorder, dictionary and renderer.

One frame = dict with numpy arrays (or None when not detected):
    pose : (33, 3)  MediaPipe Pose landmarks
    lh   : (21, 3)  signer's left hand
    rh   : (21, 3)  signer's right hand
    face : {group: (n, 3)} subset of FaceMesh landmarks (non-manual markers)

Coordinates are normalised so that the shoulder midpoint is the origin and the
shoulder width is 1.0 (x right, y down). This removes camera distance and
signer body size, so clips recorded by different people can be mixed, and an
external dataset (e.g. AI Hub OpenPose keypoints) only needs an adapter that
produces the same structure.
"""
from __future__ import annotations

import numpy as np

# Pose indices (MediaPipe Pose)
NOSE, L_SH, R_SH, L_EL, R_EL, L_WR, R_WR, L_HIP, R_HIP = 0, 11, 12, 13, 14, 15, 16, 23, 24

# Hand topology (MediaPipe Hands)
# head drawn when a frame has no face points (rest pose, face not tracked): centre offset
# from the nose and radius, shoulder-normalised; medians over ASL Citizen + AI-Hub clips
HEAD_DY, HEAD_R = -0.01, 0.27
REST_NOSE_Y = -0.6

FINGERS = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16], [17, 18, 19, 20]]
PALM = [0, 1, 5, 9, 13, 17]
HAND_EDGES = [(0, 1), (0, 5), (5, 9), (9, 13), (13, 17), (0, 17)] + [
    (f[i], f[i + 1]) for f in FINGERS for i in range(len(f) - 1)
]

# FaceMesh subsets that carry linguistic non-manual signals
FACE_GROUPS = {
    # _l / _r = the signer's own left / right (MediaPipe 33/133 is the signer's RIGHT eye)
    "brow_l": [336, 296, 334, 293, 300],
    "brow_r": [70, 63, 105, 66, 107],
    "eye_l": [362, 385, 387, 263, 373, 380],
    "eye_r": [33, 160, 158, 133, 153, 144],
    "lips_out": [61, 40, 37, 0, 267, 270, 291, 321, 314, 17, 84, 91],
    "lips_in": [78, 81, 13, 311, 308, 402, 14, 178],
    "oval": [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379,
             378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127,
             162, 21, 54, 103, 67, 109],
    "nose": [1],
    "cheeks": [205, 425],   # cheek surface points (puffed-cheek mouth gestures)
}


def _arr(lms, aspect: float) -> np.ndarray:
    a = np.array([[p.x * aspect, p.y, p.z * aspect] for p in lms.landmark], np.float32)
    return a


def from_holistic(res, width: int, height: int) -> dict | None:
    """Convert a MediaPipe Holistic result into a normalised frame."""
    if res.pose_landmarks is None:
        return None
    aspect = width / height
    pose = _arr(res.pose_landmarks, aspect)
    mid = (pose[L_SH] + pose[R_SH]) / 2
    scale = float(np.linalg.norm(pose[L_SH, :2] - pose[R_SH, :2]))
    if scale < 1e-4:
        return None

    def norm(a):
        out = a.copy()
        out[:, :2] = (a[:, :2] - mid[:2]) / scale
        out[:, 2] = a[:, 2] / scale
        return out

    frame = {"pose": norm(pose), "lh": None, "rh": None, "face": None}
    if res.left_hand_landmarks is not None:
        frame["lh"] = norm(_arr(res.left_hand_landmarks, aspect))
    if res.right_hand_landmarks is not None:
        frame["rh"] = norm(_arr(res.right_hand_landmarks, aspect))
    if res.face_landmarks is not None:
        f = norm(_arr(res.face_landmarks, aspect))
        frame["face"] = {g: f[idx] for g, idx in FACE_GROUPS.items()}
    return frame


def to_json(frame: dict) -> dict:
    r = lambda a: None if a is None else np.round(a, 4).tolist()
    return {
        "pose": r(frame["pose"]),
        "lh": r(frame["lh"]),
        "rh": r(frame["rh"]),
        "face": None if frame["face"] is None else {g: r(v) for g, v in frame["face"].items()},
        "nmm": None if frame.get("nmm") is None else {k: round(float(v), 3) for k, v in frame["nmm"].items() if v > 0.005},
        "head": None if frame.get("head") is None else [round(float(x), 4) for x in frame["head"]],
    }


def from_json(d: dict) -> dict:
    a = lambda v: None if v is None else np.asarray(v, np.float32)
    return {
        "pose": a(d["pose"]),
        "lh": a(d.get("lh")),
        "rh": a(d.get("rh")),
        "face": None if d.get("face") is None else {g: a(v) for g, v in d["face"].items()},
        "nmm": d.get("nmm"),
        "head": None if d.get("head") is None else tuple(d["head"]),
    }


def lerp(a: dict, b: dict, t: float) -> dict:
    """Interpolate two frames (used for transitions between signs)."""
    def mix(x, y):
        if x is None or y is None:
            return y if t >= 0.5 else x
        return x + (y - x) * t

    face = None
    if a["face"] is not None and b["face"] is not None:
        face = {g: mix(a["face"][g], b["face"][g]) for g in a["face"]}
    else:
        face = b["face"] if t >= 0.5 else a["face"]
    from . import nmm as N
    head = None
    if a.get("head") is not None and b.get("head") is not None:
        head = tuple(x + (y - x) * t for x, y in zip(a["head"], b["head"]))
    else:
        head = b.get("head") if t >= 0.5 else a.get("head")
    return {"pose": mix(a["pose"], b["pose"]), "lh": mix(a["lh"], b["lh"]),
            "rh": mix(a["rh"], b["rh"]), "face": face,
            "nmm": N.lerp(a.get("nmm"), b.get("nmm"), t), "head": head}


def amplify(frames: list[dict], k: float) -> list[dict]:
    """Exaggerate movement size: scale each arm/hand point's displacement from
    its clip-mean position by k (k=1 leaves the clip unchanged). Whole hands
    move rigidly with their wrist so handshape is preserved."""
    if abs(k - 1.0) < 1e-3 or not frames:
        return frames
    arm_idx = [L_EL, R_EL, L_WR, R_WR]
    poses = np.stack([f["pose"] for f in frames])
    mean = poses[:, arm_idx].mean(0)
    out = []
    for f in frames:
        g = dict(f)
        p = f["pose"].copy()
        delta = (p[arm_idx] - mean) * (k - 1.0)
        delta[:, 2] = 0
        p[arm_idx] += delta
        g["pose"] = p
        for key, wr in (("lh", L_WR), ("rh", R_WR)):
            if f[key] is not None:
                h = f[key].copy()
                h[:, :2] += delta[arm_idx.index(wr), :2]
                g[key] = h
        out.append(g)
    return out
