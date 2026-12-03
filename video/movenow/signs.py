"""Sign assets for the MoveNow video, built with the real VOVI pipeline.

Licence rule for this public video: every signing motion comes from the 공유마당 KSL videos
(한국저작권위원회 「일상생활 수어」 2022, CC BY). AI-Hub / ASL Citizen derived clips are never used
here (their terms forbid redistribution), even though the HUD app's own dictionary mixes them.

    speech -> sign : vovi_hud.sign.gloss.GlossTranslator (Kiwi) + grammar.classify + SignPlayer,
                     run on a small dictionary that holds only CC BY clips (assets/signs_ccby/)
    sign -> text   : vovi_recog.live.SignRecognizer (models/recog/ksl, 2,791 KSL glosses) on the
                     공유마당 test-signer clips (data/ksl_recog/clips/gongu/*.npz) - the real model
                     output is written to assets/recognition.json and shown as-is in the video.

SignPlayer runs on time.monotonic(); here it gets a virtual clock so the same player produces
frames offline at exactly 30 fps.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from vovi_hud.sign import grammar as G                      # noqa: E402
from vovi_hud.sign import keypoints as kp                   # noqa: E402
from vovi_hud.sign import player as P                       # noqa: E402
from vovi_hud.sign.dictionary import SignClip, SignDictionary, read_clip, reindex, safe_name  # noqa: E402
from vovi_hud.sign.gloss import GlossToken                  # noqa: E402

ASSETS = HERE / "assets"
CCBY_DIR = ASSETS / "signs_ccby"
SRC_DICT = ROOT / "data" / "signs"
GONGU_NPZ = ROOT / "data" / "ksl_recog" / "clips" / "gongu"
CCBY_PREFIX = "한국저작권위원회"
FPS = 30


# ------------------------------------------------------------------ dictionary
def _words_from_source(source: str) -> list[str]:
    """All meanings in the 공유마당 file name ('..._어느,무엇,...,어디.mkv' -> [어느, 무엇, ..., 어디]).
    The HUD dictionary dropped words that an AI-Hub clip already covered; here the CC BY clip is
    the only one, so it gets every meaning its own source title lists."""
    from vovi_hud.sign.gongu import words_of
    m = re.search(r"수어_[^_]+_(.+?)\.(mkv|mp4)", source)
    return words_of(m.group(1)) if m else []


def build_ccby_dict(glosses: list[str]) -> SignDictionary:
    """Copy the chosen CC BY clips from data/signs into assets/signs_ccby (refuses any other source)."""
    CCBY_DIR.mkdir(parents=True, exist_ok=True)
    for g in glosses:
        dst = CCBY_DIR / f"{safe_name(g)}.json"
        if dst.exists():
            continue
        src = SRC_DICT / f"{safe_name(g)}.json"
        d = json.loads(src.read_text(encoding="utf-8"))
        if not d.get("source", "").startswith(CCBY_PREFIX):
            raise SystemExit(f"{g}: not a CC BY 공유마당 clip ({d.get('source', '')[:40]}) - not usable in the video")
        words = list(dict.fromkeys(d["words"] + _words_from_source(d["source"])))
        d["words"] = words
        dst.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    reindex(CCBY_DIR)
    return SignDictionary(CCBY_DIR).load()


def npz_clip(sn: int, gloss: str) -> SignClip:
    """A 공유마당 recognition clip (raw MediaPipe arrays, image-normalised, ~15 fps, no face)
    -> VOVI keypoint frames (shoulder-normalised, true aspect: x * 16/9 like keypoints.from_holistic)."""
    d = np.load(GONGU_NPZ / f"{sn}.npz", allow_pickle=True)
    aspect = 1920 / 1080
    frames = []
    pose_all = d["pose"].astype(np.float32)
    sh = pose_all[:, [kp.L_SH, kp.R_SH], :2].copy()
    sh[..., 0] *= aspect
    mid = np.nanmedian(sh.mean(1), 0)
    scale = float(np.nanmedian(np.linalg.norm(sh[:, 0] - sh[:, 1], axis=1)))
    last = {"lh": None, "rh": None}

    def norm(a):
        a = a[:, :3].astype(np.float32).copy()
        a[:, 0] *= aspect
        a[:, :2] = (a[:, :2] - mid) / scale
        a[:, 2] = 0.0
        return a

    for t in range(len(pose_all)):
        pose = norm(pose_all[t])
        f = {"pose": pose, "face": None, "nmm": None, "head": None}
        for side in ("lh", "rh"):
            h = d[side][t]
            if np.isfinite(h[0, 0]):
                last[side] = norm(h)
                f[side] = last[side]
            else:
                f[side] = None
        frames.append(f)
    return SignClip(gloss=gloss, words=[gloss], fps=15.0, frames=frames,
                    source=f"{CCBY_PREFIX} 공유마당 CC BY, wrtSn {sn} (recognition test clip)")


# ------------------------------------------------------------- offline player
class _Clock:
    t = 0.0

    def monotonic(self):
        return self.t


def play(tokens: list[GlossToken], grammar: G.Grammar | None, seconds: float, lead: float = 0.0,
         mouthing: bool = True) -> tuple[list[dict], list[str | None]]:
    """Run SignPlayer with a virtual clock -> (frames at 30 fps, current token label per frame)."""
    clock = _Clock()
    real = P.time
    P.time = clock
    try:
        pl = P.SignPlayer(fps=FPS)
        pl.mouthing_on = mouthing
        frames, labels = [], []
        n = int(round(seconds * FPS))
        queued = False
        for i in range(n):
            clock.t = i / FPS
            if not queued and clock.t >= lead:
                pl.enqueue(tokens, 1, grammar)
                queued = True
            f, tok, _ = pl.tick()
            frames.append(f)
            labels.append(tok.label if tok is not None else None)
        return frames, labels
    finally:
        P.time = real


def speech_to_sign(dic: SignDictionary, text: str, seconds: float, lead: float = 0.3):
    """The HUD's speech -> sign path for one recognised sentence (app.py: translate + classify + enqueue)."""
    from vovi_hud.sign.gloss import GlossTranslator
    tr = GlossTranslator(dic)
    tokens = tr.translate(text)
    gram = G.classify(text)
    frames, labels = play(tokens, gram, seconds, lead)
    return {"text": text, "grammar": gram.kind, "tokens": [(t.kind, t.label) for t in tokens],
            "frames": frames, "labels": labels}


def signed(tokens: list[GlossToken], seconds: float, lead: float = 0.3):
    """A person signing (not a translation): the same player, declarative, no mouthing."""
    frames, labels = play(tokens, G.Grammar(), seconds, lead, mouthing=False)
    return {"frames": frames, "labels": labels}


# --------------------------------------------------------------- recognition
def recognize(items: list[tuple[int, str]], model: str = "models/recog/ksl") -> list[dict]:
    """Real model output on 공유마당 (held-out signer) clips, full vocabulary."""
    from vovi_recog.live import SignRecognizer
    rec = SignRecognizer(ROOT / model)
    out = []
    for sn, expected in items:
        d = np.load(GONGU_NPZ / f"{sn}.npz", allow_pickle=True)
        T = len(d["pose"])
        p = rec.classify_arrays(d["pose"].astype(np.float32), d["lh"].astype(np.float32),
                                d["rh"].astype(np.float32), np.full((T, 52), np.nan, np.float32),
                                np.full((T, 3), np.nan, np.float32))
        top = np.argsort(-p)[:3]
        out.append({"wrtSn": sn, "clip_gloss": str(d["gloss"]), "expected": expected,
                    "top": [(rec.glosses[i], round(float(p[i]), 3)) for i in top],
                    "vocabulary": len(rec.glosses), "model": model})
    return out


def frame_to_json(f):
    return kp.to_json(f) | {"head_cue": f.get("head_cue")}


def frame_from_json(d):
    f = kp.from_json(d)
    f["head_cue"] = d.get("head_cue")
    return f
