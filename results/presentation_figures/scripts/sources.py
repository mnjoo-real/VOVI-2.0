"""Real data used by the figures (all local, nothing downloaded):

  KSL word videos   수어 영상_경량데이터/원천데이터/REAL/WORD/01/NIA_SL_WORD15xx_REAL01_F.mp4
                    (AI-Hub 「수어 영상」 sample, signer REAL01, front view; licence: no redistribution)
  tracking          vovi_hud.vision.HolisticTracker - the same tracker the dictionary builder
                    (sign/aslcitizen.track) and the HUD MIRROR mode use: MediaPipe Holistic +
                    FaceLandmarker blendshapes -> the renderer's frame format (keypoints.from_holistic)
  segmentation      MediaPipe selfie segmentation (background removal of the human signer frame)
  recognition       vovi_recog.live.SignRecognizer (KSL ISLR model, models/recog/ksl)
  speech            data/eval/zeroth/wavs (Zeroth Korean test speech) + vovi_hud.audio SenseVoice
                    word timing + vovi_hud.prosody.word_emphasis
Results are cached in results/presentation_figures/scripts/.cache (pickle).
"""
from __future__ import annotations

import pickle
from pathlib import Path

import cv2
import numpy as np

import common as C

CACHE = C.HERE / ".cache"
CACHE.mkdir(exist_ok=True)
VID = C.ROOT / "수어 영상_경량데이터" / "원천데이터" / "REAL" / "WORD" / "01"
WORDS = {1501: "운전면허", 1502: "골키퍼", 1503: "구경", 1504: "성토", 1505: "권투", 1506: "그립다", 1507: "키우다",
         1508: "힘", 1509: "망가지다", 1510: "꿈", 1511: "낚시", 1512: "남매", 1513: "운전면허정지", 1514: "노래",
         1515: "놀다", 1516: "누나", 1517: "울보", 1518: "여동생", 1519: "상처", 1520: "견제하다"}   # data/aihub_labels.csv


def video(word: int, view: str = "F") -> Path:
    return VID / f"NIA_SL_WORD{word}_REAL01_{view}.mp4"


CROP_X = (480, 1440)     # centre 960 x 1080 of the 1920 x 1080 video: the signer (FaceLandmarker misses
                         # the small face in the full frame; on this crop it finds it every frame)


def frames_bgr(path: Path, crop=True) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(path))
    out = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        out.append(im[:, CROP_X[0]:CROP_X[1]].copy() if crop else im)
    cap.release()
    return out


def _cached(name, fn):
    p = CACHE / f"{name}.pkl"
    if p.exists():
        return pickle.loads(p.read_bytes())
    v = fn()
    p.write_bytes(pickle.dumps(v))
    return v


def _lm(lms, n, k):
    if lms is None:
        return None
    return np.array([[p.x, p.y, p.z, getattr(p, "visibility", 1.0)][:k] for p in lms.landmark], np.float32)


def track(word: int, view: str = "F") -> dict:
    """HolisticTracker over the whole video: per frame the renderer frame (normalised, with NMM
    blendshapes) and the raw image-space landmarks (pose 33x4, hands 21x3, face 468x3)."""
    def run():
        from vovi_hud.vision import HolisticTracker
        hol = HolisticTracker(complexity=1, blendshapes=True)
        out = {"frames": [], "raw": []}
        try:
            for im in frames_bgr(video(word, view)):
                fr, res = hol.process(im)
                out["frames"].append(fr)
                out["raw"].append({"pose": _lm(res.pose_landmarks, 33, 4), "lh": _lm(res.left_hand_landmarks, 21, 3),
                                   "rh": _lm(res.right_hand_landmarks, 21, 3), "face": _lm(res.face_landmarks, 468, 3)})
        finally:
            hol.close()
        return out
    return _cached(f"track_{word}_{view}", run)


def person_rgba(img_bgr: np.ndarray) -> np.ndarray:
    """RGBA of the frame with the background removed (MediaPipe selfie segmentation, soft edge)."""
    import mediapipe as mp
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    with mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=0) as seg:
        m = seg.process(rgb).segmentation_mask
    a = np.clip((m - 0.35) / 0.3, 0, 1)
    a = cv2.GaussianBlur(a, (0, 0), 1.2)
    return np.dstack([rgb, (a * 255).astype(np.uint8)])


def lift(rgb: np.ndarray, gamma=0.75, gain=1.15) -> np.ndarray:
    """Brighten the (dark, black-shirt) studio footage so it reads on a #212121 slide."""
    x = (rgb.astype(np.float32) / 255.0) ** gamma * gain
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)


def bbox_alpha(a: np.ndarray, thr=20, pad=0):
    ys, xs = np.where(a > thr)
    return xs.min() - pad, ys.min() - pad, xs.max() + pad, ys.max() + pad


def full_frame(a: np.ndarray | None) -> np.ndarray | None:
    """Landmark x from the centre crop back to the full 1920-wide frame (normalised units)."""
    if a is None:
        return None
    a = a.copy()
    a[:, 0] = (a[:, 0] * (CROP_X[1] - CROP_X[0]) + CROP_X[0]) / 1920.0
    return a


def recognise(word: int) -> dict:
    """The live KSL recogniser (vovi_recog.live.SignRecognizer, models/recog/ksl) fed the tracked video
    frame by frame at its own 15 fps, exactly as live: hand-raise segmentation, then the Transformer.
    Returns the per-fed-frame wrist height / raised flag / active flag (segmentation timeline) and the
    softmax over glosses of the segment (top 8). Bar heights only; no numbers are shown."""
    def run():
        from vovi_recog import live as L
        tr = track(word)
        R = L.SignRecognizer(C.ROOT / "models" / "recog" / "ksl")
        got = {}
        orig = R.classify_arrays

        def spy(*a):
            p = orig(*a)
            got["p"] = p
            got["n"] = len(a[0])
            return p
        R.classify_arrays = spy
        nan = lambda n, k: np.full((n, k), np.nan, np.float32)
        tl = []
        for i, r in enumerate(tr["raw"] + [tr["raw"][-1]] * 20):          # hold the last (rest) frame
            if r["pose"] is None:
                continue
            pose, lh, rh = r["pose"], r["lh"] if r["lh"] is not None else nan(21, 3), r["rh"] if r["rh"] is not None else nan(21, 3)
            pose, lh, rh = full_frame(pose), full_frame(lh), full_frame(rh)      # the camera image is 1920 x 1080
            t = i / 30.0
            fed = (t - R.t_last) >= 1 / L.FPS - 0.01
            res = R.feed(pose, lh, rh, t=t)
            if fed:
                sh = pose[[11, 12], :2]
                w = float(np.linalg.norm(sh[0] - sh[1]))
                y0 = float(sh[:, 1].mean())
                ys = [(h[0, 1] - y0) / w for h in (lh, rh) if np.isfinite(h[0, 1])]
                tl.append({"t": t, "wrist": min(ys) if ys else np.nan, "raised": L.SignRecognizer._raised(pose, lh, rh),
                           "active": R.active or res is not None})
        p = got["p"]
        top = np.argsort(p)[::-1][:8]
        return {"probs": [float(p[i]) for i in top], "glosses": [R.glosses[i] for i in top],
                "timeline": tl, "rest_y": L.REST_Y, "seg_frames": got["n"]}
    return _cached(f"recog_{word}", run)


SPEECH_FILE = "126_003_0166.wav"   # neutral everyday sentence; chosen after scanning Zeroth for utterances
                                    # where prosody.word_emphasis marks at least one word (k > 1)


def speech(name: str = SPEECH_FILE) -> dict:
    """A Zeroth Korean test utterance through the HUD's own STT word timing (SenseVoice,
    vovi_hud.audio.AudioPipeline) and prosody (vovi_hud.prosody.word_emphasis):
    {file, audio, words [(t0, t1, word)], emphasis [k per word], text, spans [(char0, char1, k)]}."""
    def run():
        import soundfile as sf

        from vovi_hud.audio import AudioPipeline
        ap = AudioPipeline(model_size="sensevoice", language="ko", speaker_id=False)
        ap._load()
        a, sr = sf.read(C.ROOT / "data" / "eval" / "zeroth" / "wavs" / name, dtype="float32")
        words: list = []
        text = ap.transcribe(a, words=words)
        from vovi_hud import prosody
        ks = prosody.word_emphasis(a, words)
        pro = ap.emphasis(a, text, words)
        return {"file": name, "audio": a, "words": words, "emphasis": ks, "text": text, "spans": pro["words"]}
    return _cached("speech_" + name.replace(".wav", ""), run)
