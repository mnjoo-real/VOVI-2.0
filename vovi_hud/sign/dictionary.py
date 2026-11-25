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

Large dictionaries (ASL Citizen, ~2.7k clips / ~1.2 GB) carry an `_index.json`
(gloss -> file, words, tracking score). Then only the index is read at start-up and a
clip's frames are loaded the first time a sentence needs it. Clips whose tracking score
is below `min_score` are left out.

A parsed clip is kept as a pickle in `<dir>/_cache/` (rebuilt when its JSON is newer), because
JSON parsing was ~90 % of the text -> gloss time (~18 ms per clip vs ~2 ms from the cache).
Build it for every clip once:  python -m vovi_hud.sign.dictionary data/signs data/signs_asl
"""
from __future__ import annotations

import json
import os
import pickle
import re
from collections.abc import Mapping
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


CACHE = "_cache"   # parsed clips (pickle) next to the JSON files: ~8x faster to load, ~4x smaller


def _cache_path(p: Path) -> Path:
    return p.parent / CACHE / (p.stem + ".pkl")


def _read_cached(p: Path) -> SignClip | None:
    """The clip from its pickle cache if the cache is newer than the JSON file, else None."""
    c = _cache_path(p)
    try:
        if c.stat().st_mtime_ns < p.stat().st_mtime_ns:
            return None
        with open(c, "rb") as f:
            d = pickle.load(f)
        return SignClip(d["gloss"], d["words"], d["fps"], d["frames"], d["source"], p)
    except (OSError, EOFError, KeyError, pickle.UnpicklingError, AttributeError, ValueError):
        return None


def _write_cache(p: Path, clip: SignClip) -> None:
    c = _cache_path(p)
    try:
        c.parent.mkdir(exist_ok=True)
        tmp = c.with_suffix(f".tmp{os.getpid()}")
        with open(tmp, "wb") as f:
            pickle.dump({"gloss": clip.gloss, "words": clip.words, "fps": clip.fps, "frames": clip.frames,
                         "source": clip.source}, f, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.replace(c)
    except OSError as e:  # read-only folder: the JSON still works
        print(f"[sign] no cache for {p.name}: {e}")


def read_clip(p: Path, cache: bool = True) -> SignClip | None:
    if cache and (clip := _read_cached(p)) is not None:
        return clip if clip.frames else None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        clip = SignClip(d["gloss"], d.get("words") or [d["gloss"]], float(d.get("fps", 25)),
                        [kp.from_json(f) for f in d["frames"]], d.get("source", ""), p)
    except (OSError, KeyError, ValueError, json.JSONDecodeError) as e:
        print(f"[sign] skip {p.name}: {e}")
        return None
    if cache:
        _write_cache(p, clip)
    return clip if clip.frames else None


def build_cache(root: Path = DEFAULT_DIR) -> int:
    """Parse every clip once so that no sentence pays for JSON parsing (python -m vovi_hud.sign.dictionary)."""
    ps = [p for p in sorted(root.glob("*.json")) if not p.name.startswith("_")]
    n = 0
    for i, p in enumerate(ps):
        if _read_cached(p) is None:
            read_clip(p)
            n += 1
        if (i + 1) % 500 == 0:
            print(f"[sign] cache {i + 1}/{len(ps)} ({n} built)")
    print(f"[sign] cache: {n} built, {len(ps) - n} already up to date -> {root / CACHE}")
    return n


class LazyClips(Mapping):
    """gloss -> SignClip, reading a clip file on first access (then cached)."""

    def __init__(self, files: dict[str, Path]):
        self.files = files
        self.cache: dict[str, SignClip | None] = {}

    def __getitem__(self, gloss):
        if gloss not in self.files:
            raise KeyError(gloss)
        if gloss not in self.cache:
            self.cache[gloss] = read_clip(self.files[gloss])
        if self.cache[gloss] is None:
            raise KeyError(gloss)
        return self.cache[gloss]

    def __iter__(self):
        return iter(self.files)

    def __len__(self):
        return len(self.files)

    def __contains__(self, gloss):
        return gloss in self.files

    def __setitem__(self, gloss, clip):      # clips saved / recorded during this run
        self.files[gloss] = clip.path
        self.cache[gloss] = clip

    def pop(self, gloss, default=None):
        self.cache.pop(gloss, None)
        return self.files.pop(gloss, default)


def _variant(gloss: str) -> int:
    m = re.search(r"(\d+)$", gloss)
    return int(m.group(1)) if m else 0


@dataclass
class SignDictionary:
    root: Path = DEFAULT_DIR
    clips: dict[str, SignClip] = field(default_factory=dict)
    word_index: dict[str, str] = field(default_factory=dict)
    min_score: float = 0.3

    def load(self) -> "SignDictionary":
        self.word_index = {}
        self.root.mkdir(parents=True, exist_ok=True)
        idx_path = self.root / "_index.json"
        if idx_path.exists():
            idx = json.loads(idx_path.read_text(encoding="utf-8"))
            files = {}
            # variant 1 is added last so that it wins a shared word (EAT1 over EAT2)
            for g, e in sorted(idx.items(), key=lambda kv: -_variant(kv[0])):
                if e.get("score") is not None and e["score"] < self.min_score:
                    continue
                files[g] = self.root / e["file"]
                for w in e["words"]:
                    self.word_index[w] = g
            self.clips = LazyClips(files)
            indexed = {e["file"] for e in idx.values()}
            extra = [p for p in self.root.glob("*.json") if not p.name.startswith("_") and p.name not in indexed]
        else:
            self.clips = {}
            extra = [p for p in sorted(self.root.glob("*.json")) if not p.name.startswith("_")]
        for p in extra:                                  # small dictionaries: read everything now
            clip = read_clip(p)
            if clip is not None:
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
        g = self.word_index.get(lemma) if lemma else None
        return self.clips.get(g) if g else None


def _header(path: Path) -> dict:
    """gloss / words / fps / source without parsing the frames (they come last in the file)."""
    with open(path, encoding="utf-8") as f:
        head = f.read(8192)
    i = head.find('"frames":')
    return json.loads(head[:i] + '"frames": []}') if i > 0 else json.loads(path.read_text(encoding="utf-8"))


def reindex(out: Path = DEFAULT_DIR) -> Path:
    idx = {}
    for p in sorted(out.glob("*.json")):
        if p.name.startswith("_"):
            continue
        h = _header(p)
        m = re.search(r"tracked ([\d.]+)", h.get("source", ""))
        idx[h["gloss"]] = {"file": p.name, "words": h.get("words") or [h["gloss"]], "fps": h.get("fps", 30),
                           "source": h.get("source", ""), "score": float(m.group(1)) if m else None}
    path = out / "_index.json"
    tmp = path.with_suffix(f".tmp{os.getpid()}")
    tmp.write_text(json.dumps(idx, ensure_ascii=False, indent=0), encoding="utf-8")
    tmp.replace(path)
    print(f"[sign] index: {len(idx)} clips -> {path}")
    return path


if __name__ == "__main__":
    import sys
    for d in sys.argv[1:] or [str(DEFAULT_DIR)]:
        build_cache(Path(d))
