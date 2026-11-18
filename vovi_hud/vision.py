"""Face tracking + visual active-speaker cue (mouth movement).

Each tracked face keeps a short history of mouth openness. While the audio
VAD says someone is talking, the face whose mouth moves most accumulates
"talk evidence"; the finished transcript is attached to that face. This is
the visual half of speaker attribution (the audio half — direction of
arrival — can be fused in later with a mic array).
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np

UPPER_LIP, LOWER_LIP, FOREHEAD, CHIN = 13, 14, 10, 152


@dataclass
class Face:
    id: int
    bbox: tuple[int, int, int, int]          # x0, y0, x1, y1 in display pixels
    mouth: deque = field(default_factory=lambda: deque(maxlen=12))
    missed: int = 0
    talk: float = 0.0                        # accumulated evidence during current speech

    @property
    def center(self) -> np.ndarray:
        x0, y0, x1, y1 = self.bbox
        return np.array([(x0 + x1) / 2, (y0 + y1) / 2])

    @property
    def motion(self) -> float:
        """Mouth movement = std of mouth openness over the last ~0.4 s."""
        return float(np.std(self.mouth)) if len(self.mouth) >= 4 else 0.0


class FaceTracker:
    def __init__(self, max_faces: int = 4, infer_width: int = 640):
        self.mesh = mp.solutions.face_mesh.FaceMesh(
            max_num_faces=max_faces, refine_landmarks=False,
            min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.infer_width = infer_width
        self.faces: dict[int, Face] = {}
        self._next_id = 1

    def process(self, frame_bgr: np.ndarray) -> list[Face]:
        H, W = frame_bgr.shape[:2]
        s = self.infer_width / W
        small = cv2.resize(frame_bgr, (self.infer_width, int(H * s))) if s < 1 else frame_bgr
        res = self.mesh.process(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
        dets = []
        for lm in res.multi_face_landmarks or []:
            pts = np.array([(p.x * W, p.y * H) for p in lm.landmark], np.float32)
            x0, y0 = pts.min(0)
            x1, y1 = pts.max(0)
            face_h = np.linalg.norm(pts[FOREHEAD] - pts[CHIN]) + 1e-6
            mouth = np.linalg.norm(pts[UPPER_LIP] - pts[LOWER_LIP]) / face_h
            dets.append(((int(x0), int(y0), int(x1), int(y1)), float(mouth)))
        self._associate(dets, diag=np.hypot(W, H))
        # only faces seen in this frame are drawn; a face lost for a few frames stays in
        # self.faces (for re-association and its caption) but is not drawn at its old spot
        return [f for f in self.faces.values() if f.missed == 0]

    def _associate(self, dets, diag):
        unmatched = set(self.faces)
        for bbox, mouth in dets:
            c = np.array([(bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2])
            best, best_d = None, 0.15 * diag
            for fid in unmatched:
                d = np.linalg.norm(self.faces[fid].center - c)
                if d < best_d:
                    best, best_d = fid, d
            if best is None and unmatched:
                # nothing close: a fast head turn moves the face further than the gate in one
                # (low-fps) frame. A face that vanished in the same frame is almost always the
                # same person, so keep its id instead of starting a second track beside it.
                best = min(unmatched, key=lambda fid: np.linalg.norm(self.faces[fid].center - c))
                if self.faces[best].missed > 5:
                    best = None
            if best is None:
                best = self._next_id
                self._next_id += 1
                self.faces[best] = Face(best, bbox)
            else:
                unmatched.discard(best)
            f = self.faces[best]
            f.bbox, f.missed = bbox, 0
            f.mouth.append(mouth)
        for fid in unmatched:
            self.faces[fid].missed += 1
            if self.faces[fid].missed > 15:
                del self.faces[fid]

    # --------------------------------------------------- speaker attribution
    def reset_talk(self):
        for f in self.faces.values():
            f.talk = 0.0

    def accumulate_talk(self):
        """Call every frame while VAD reports speech."""
        if not self.faces:
            return
        best = max(self.faces.values(), key=lambda f: f.motion)
        if best.motion > 0.004:
            best.talk += best.motion

    def speaker(self) -> Face | None:
        if not self.faces:
            return None
        best = max(self.faces.values(), key=lambda f: f.talk)
        if best.talk > 0:
            return best
        return max(self.faces.values(), key=lambda f: (f.bbox[2] - f.bbox[0]))  # only/largest face

    def close(self):
        self.mesh.close()


FACE_MODEL = Path(__file__).resolve().parents[1] / "models" / "face_landmarker.task"
FACE_MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
                  "face_landmarker/float16/1/face_landmarker.task")


class HolisticTracker:
    """Full-body + hands + face keypoints for the sign mirror / recorder.

    With `blendshapes=True` a MediaPipe FaceLandmarker also runs on the same frame
    and adds ARKit-style non-manual channels (incl. gaze) and head rotation:
    frame["nmm"], frame["head"]. MediaPipe has no tongue channel; for full NMM
    capture use an iPhone (ARKit) recording, see sign/livelink.py.
    """

    def __init__(self, complexity: int = 0, blendshapes: bool = True):
        self.h = mp.solutions.holistic.Holistic(
            model_complexity=complexity, smooth_landmarks=True, refine_face_landmarks=False,
            min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.fl = None
        self._ts = 0
        if blendshapes:
            try:
                self.fl = self._face_landmarker()
            except Exception as e:  # model missing / offline: geometry fallback still works
                print(f"[nmm] FaceLandmarker unavailable ({e}); using landmark geometry")

    @staticmethod
    def _face_landmarker():
        from mediapipe.tasks.python import BaseOptions, vision
        if not FACE_MODEL.exists():
            import ssl
            import urllib.request

            import certifi
            FACE_MODEL.parent.mkdir(parents=True, exist_ok=True)
            ctx = ssl.create_default_context(cafile=certifi.where())
            with urllib.request.urlopen(FACE_MODEL_URL, context=ctx) as r:
                FACE_MODEL.write_bytes(r.read())
        opt = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(FACE_MODEL)),
            running_mode=vision.RunningMode.VIDEO, num_faces=1,
            output_face_blendshapes=True, output_facial_transformation_matrixes=True)
        return vision.FaceLandmarker.create_from_options(opt)

    def process(self, frame_bgr: np.ndarray):
        from .sign import keypoints as kp
        from .sign import nmm
        H, W = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        res = self.h.process(rgb)
        frame = kp.from_holistic(res, W, H)
        if frame is not None and self.fl is not None:
            self._ts += 33
            r = self.fl.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), self._ts)
            if r.face_blendshapes:
                frame["nmm"] = nmm.from_mediapipe(r.face_blendshapes[0])
                frame["head"] = nmm.head_from_matrix(r.facial_transformation_matrixes[0])
        return frame, res

    def close(self):
        self.h.close()
        if self.fl is not None:
            self.fl.close()
