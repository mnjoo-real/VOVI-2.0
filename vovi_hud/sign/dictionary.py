"""Sign clip dictionary: one JSON file per gloss in data/signs/.

File format:
{
  "gloss": "회의",                 # gloss label (unique)
  "words": ["회의", "미팅"],        # Korean lemmas that map to this sign
  "fps": 25,
  "source": "self-recorded",       # provenance (self-recorded / AI Hub / ...)
  "frames": [ {pose, lh, rh, face}, ... ]   # see keypoints.py
}
Fingerspelling clips use gloss "지문자:ㄱ", "지문자:ㅏ", ...
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import keypoints as kp

DEFAULT_DIR = Path(__file__).resolve().parents[2] / "data" / "signs"


@dataclass
class SignClip:
    gloss: str
    words: list[str]
    fps: float
    frames: list[dict]
    source: str = ""
    path: Path | None = None

    @property
    def duration(self) -> float:
        return len(self.frames) / self.fps


def safe_name(gloss: str) -> str:
    return re.sub(r"[^\w가-힣ㄱ-ㅣ]+", "_", gloss).strip("_") or "sign"


@dataclass
class SignDictionary:
    root: Path = DEFAULT_DIR
    clips: dict[str, SignClip] = field(default_factory=dict)
    word_index: dict[str, str] = field(default_factory=dict)

    def load(self) -> "SignDictionary":
        self.clips.clear()
        self.word_index.clear()
        self.root.mkdir(parents=True, exist_ok=True)
        for p in sorted(self.root.glob("*.json")):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                clip = SignClip(d["gloss"], d.get("words") or [d["gloss"]], float(d.get("fps", 25)),
                                [kp.from_json(f) for f in d["frames"]], d.get("source", ""), p)
            except (KeyError, ValueError, json.JSONDecodeError) as e:
                print(f"[sign] skip {p.name}: {e}")
                continue
            if not clip.frames:
                continue
            self.add(clip)
        return self

    def add(self, clip: SignClip) -> None:
        self.clips[clip.gloss] = clip
        for w in clip.words:
            self.word_index[w] = clip.gloss

    def save(self, clip: SignClip) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / f"{safe_name(clip.gloss)}.json"
        data = {"gloss": clip.gloss, "words": clip.words, "fps": clip.fps, "source": clip.source,
                "frames": [kp.to_json(f) for f in clip.frames]}
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        clip.path = path
        self.add(clip)
        return path

    def lookup_word(self, lemma: str) -> SignClip | None:
        g = self.word_index.get(lemma)
        return self.clips.get(g) if g else None
