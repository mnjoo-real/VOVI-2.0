"""Synthetic AI-Hub-format sample (OpenPose JSON per frame + morpheme JSON, zipped) to test
vovi_hud.sign.aihub without the real dataset. A signer rests, raises the right hand to the
chin in a flat handshape and taps twice, then rests; brows rise during the sign."""
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
FPS, N = 30, 90
rng = np.random.default_rng(0)

R_SH, L_SH = np.array([760., 600.]), np.array([1160., 600.])
NOSE = np.array([960., 380.])


def hand(wrist, angle, curl):
    """21-point hand: fingers fan upward from the wrist; curl 0 = flat, 1 = fist."""
    pts = [wrist]
    base_ang = [-0.9, -0.25, 0.0, 0.22, 0.45]
    lens = [(40, 30, 25, 20), (80, 35, 25, 20), (82, 40, 28, 22), (78, 36, 25, 20), (70, 28, 20, 18)]
    for f in range(5):
        a = angle + base_ang[f]
        p = wrist.copy()
        for j, L in enumerate(lens[f]):
            aa = a + (curl * 1.2 * j if f else curl * 0.5 * j)
            p = p + L * np.array([math.sin(aa), -math.cos(aa)])
            pts.append(p.copy())
    return np.array(pts)


def face(center, brow_up):
    pts = []
    for i in range(17):                                   # jaw, person's right (image left) -> left
        t = math.pi * i / 16
        pts.append(center + [-95 * math.cos(t), 10 + 115 * math.sin(t)])
    for side in (-1, 1):                                  # brows 17-21 (right), 22-26 (left)
        xs = np.linspace(-80, -20, 5) if side == -1 else np.linspace(20, 80, 5)
        for k, x in enumerate(xs):
            pts.append(center + [x, -55 - brow_up - 8 * math.sin(math.pi * k / 4)])
    for k in range(4):                                    # nose bridge 27-30
        pts.append(center + [0, -40 + 15 * k])
    for k in range(5):                                    # nostrils 31-35
        pts.append(center + [-20 + 10 * k, 25])
    for cx in (-45, 45):                                  # eyes 36-41, 42-47
        for a in (math.pi, 2.2, 1.0, 0, -1.0, -2.2):
            pts.append(center + [cx + 18 * math.cos(a), -25 - 7 * math.sin(a)])
    for k in range(12):                                   # outer lips 48-59
        a = math.pi - 2 * math.pi * k / 12
        pts.append(center + [35 * math.cos(a), 60 - 12 * math.sin(a)])
    for k in range(8):                                    # inner lips 60-67
        a = math.pi - 2 * math.pi * k / 8
        pts.append(center + [25 * math.cos(a), 60 - 4 * math.sin(a)])
    pts += [center + [-45, -25], center + [45, -25]]      # pupils
    return np.array(pts)


def flat(a, conf=0.9):
    a = np.asarray(a, float)
    return np.concatenate([a, np.full((len(a), 1), conf)], 1).ravel().round(2).tolist()


vid = "NIA_SL_WORD0042_REAL03_F"
zpath = out / "01_real_word_keypoint_sample.zip"
with zipfile.ZipFile(zpath, "w") as z:
    for i in range(N):
        t = i / FPS
        # sign between 1.0 s and 2.2 s
        up = np.clip((t - 0.8) / 0.4, 0, 1) * np.clip((2.4 - t) / 0.4, 0, 1)
        up = 0.5 - 0.5 * math.cos(math.pi * up)
        tap = 18 * max(0.0, math.sin(2 * math.pi * 3 * (t - 1.2))) if 1.2 < t < 2.0 else 0
        rest_r, chin = np.array([730., 1000.]), np.array([930., 520.])
        rw = rest_r + (chin - rest_r) * up + [0, tap]
        re = (R_SH + rw) / 2 + [-110 * up - 40, 60]
        lw, le = np.array([1190., 1000.]), np.array([1200., 800.])
        body = np.zeros((25, 3))
        for k, p in {0: NOSE, 1: (R_SH + L_SH) / 2, 2: R_SH, 3: re, 4: rw, 5: L_SH, 6: le, 7: lw,
                     8: [960, 1050], 9: [880, 1050], 12: [1040, 1050], 15: [915, 355], 16: [1005, 355],
                     17: [860, 370], 18: [1060, 370]}.items():
            body[k, :2] = np.asarray(p) + rng.normal(0, 1.5, 2)
            body[k, 2] = 0.85
        rh = hand(rw, -0.3 * up, 0.0) + rng.normal(0, 2, (21, 2))
        lh = hand(lw, 3.1, 0.6) + rng.normal(0, 2, (21, 2))
        lconf = 0.0 if 40 <= i <= 44 else 0.7                     # a short tracking dropout
        fc = face(NOSE + [0, 20], 14 * up) + rng.normal(0, 0.8, (70, 2))
        person = {"person_id": [-1], "pose_keypoints_2d": body.ravel().round(2).tolist(),
                  "hand_right_keypoints_2d": flat(rh, 0.8), "hand_left_keypoints_2d": flat(lh, lconf),
                  "face_keypoints_2d": flat(fc, 0.8)}
        z.writestr(f"{vid}/{vid}_{i:012d}_keypoints.json",
                   json.dumps({"version": 1.3, "people": person}))
morph = {"metaData": {"name": f"{vid}.mp4", "duration": N / FPS},
         "data": [{"start": 1.0, "end": 2.2, "attributes": [{"name": "생각1"}]}]}
(out / f"{vid}_morpheme.json").write_text(json.dumps(morph, ensure_ascii=False), encoding="utf-8")
print("wrote", zpath)
