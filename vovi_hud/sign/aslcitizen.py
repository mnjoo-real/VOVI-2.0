"""Build the ASL sign dictionary (data/signs_asl/) from Microsoft ASL Citizen.

    python -m vovi_hud.sign.aslcitizen --list MEETING HELLO          # which glosses exist
    python -m vovi_hud.sign.aslcitizen --words-file data/asl_vocab_demo.txt
    python -m vovi_hud.sign.aslcitizen --all --shard 0/3      # every gloss, run shards 0..2 in parallel
    python -m vovi_hud.sign.aslcitizen --reindex              # rebuild data/signs_asl/_index.json

ASL Citizen (Desai et al., NeurIPS 2023): 83,399 webcam videos of 2,731 ASL signs by
52 signers, Microsoft Research licence (research only, no redistribution - the videos,
the split CSVs and the clips extracted here stay local and git-ignored).

--src is either the local ASL_Citizen.zip or its official download URL. With the URL
only the needed videos are read out of the 42.8 GB zip with HTTP range requests
(~0.6 MB per video), so the whole archive never has to be downloaded.

Per gloss
    1. up to --candidates videos (different signers) are scored with MediaPipe Holistic:
       share of frames with both shoulders + at least one hand + a face;
    2. the best video becomes the clip: Holistic body/hands + FaceLandmarker blendshapes
       (the same tracker as the webcam recorder, so the face channels are real ARKit-style
       values, not the coarse dlib points of the AI-Hub import);
    3. leading/trailing frames without hands are trimmed (keeping 0.2 s of rest).
Candidates are tried in order and the search stops at the first video tracked >= GOOD,
so most glosses cost one video. _index.json (gloss -> file, words, tracking score) lets
the HUD load only the clips a sentence needs instead of ~1.2 GB of JSON at start-up.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import ssl
import tempfile
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np

import json
import os
import time

from .dictionary import SignClip, SignDictionary, reindex, safe_name

ROOT = Path(__file__).resolve().parents[2]
URL = "https://download.microsoft.com/download/b/8/8/b88c0bae-e6c1-43e1-8726-98cf5af36ca4/ASL_Citizen.zip"
META = ROOT / "data" / "aslcitizen"
OUT = ROOT / "data" / "signs_asl"
GOOD = 0.5            # tracking score that stops the candidate search


# ------------------------------------------------------------------ archive access
class HttpFile(io.RawIOBase):
    """Seekable read-only file over HTTP range requests."""

    def __init__(self, url: str):
        import certifi
        self.url, self.pos = url, 0
        self.ctx = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), context=self.ctx, timeout=60) as r:
            self.size = int(r.headers["Content-Length"])
            if r.headers.get("Accept-Ranges") != "bytes":
                raise SystemExit("server does not support range requests; download the zip instead")

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos

    def readinto(self, b):
        if self.pos >= self.size:
            return 0
        end = min(self.pos + len(b), self.size) - 1
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}"})
        with urllib.request.urlopen(req, context=self.ctx, timeout=60) as r:
            data = r.read()
        b[: len(data)] = data
        self.pos += len(data)
        return len(data)


def open_zip(src: str) -> zipfile.ZipFile:
    if src.startswith("http"):
        return zipfile.ZipFile(io.BufferedReader(HttpFile(src), buffer_size=1 << 20))
    return zipfile.ZipFile(src)


def load_meta(z: zipfile.ZipFile) -> list[dict]:
    """All rows of the train/val/test split CSVs (cached in data/aslcitizen/)."""
    META.mkdir(parents=True, exist_ok=True)
    rows = []
    for split in ("train", "val", "test"):
        p = META / f"{split}.csv"
        if not p.exists():
            p.write_bytes(z.read(f"ASL_Citizen/splits/{split}.csv"))
        with open(p, encoding="utf-8") as f:
            rows += [dict(r, split=split) for r in csv.DictReader(f)]
    return rows


def words_for(gloss: str) -> list[str]:
    """'HELLO' -> ['hello'], 'THANK YOU' -> ['thank you'], 'BOOK1' -> ['book']"""
    g = re.sub(r"\d+$", "", gloss).strip().lower()
    out = {g, g.replace("-", " ")}
    return sorted(w for w in out if w)


# ------------------------------------------------------------------ extraction
def track(video: Path, complexity: int = 1) -> tuple[list[dict | None], float]:
    import cv2
    from ..vision import HolisticTracker
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    hol = HolisticTracker(complexity)
    frames = []
    try:
        while True:
            ok, img = cap.read()
            if not ok:
                break
            f, _ = hol.process(img)
            frames.append(f)
    finally:
        hol.close()
        cap.release()
    return frames, fps


def score(frames: list[dict | None]) -> float:
    ok = [f is not None and f["face"] is not None and (f["lh"] is not None or f["rh"] is not None) for f in frames]
    return float(np.mean(ok)) if ok else 0.0


def trim(frames: list[dict | None], fps: float, rest_s: float = 0.2) -> list[dict]:
    has = [f is not None and (f["lh"] is not None or f["rh"] is not None) for f in frames]
    if not any(has):
        return []
    a = has.index(True)
    b = len(has) - has[::-1].index(True)
    pad = int(rest_s * fps)
    seg = frames[max(0, a - pad):min(len(frames), b + pad)]
    last = next(f for f in seg if f is not None)
    out = []
    for f in seg:                     # fill dropped frames with the previous pose
        last = f if f is not None else last
        out.append(last)
    return out


def build(src: str, glosses: list[str], candidates: int = 3, out: Path = OUT, force: bool = False,
          extra: dict[str, list[str]] | None = None) -> None:
    z = open_zip(src)
    rows = load_meta(z)
    by = defaultdict(list)
    for r in rows:
        by[r["Gloss"]].append(r)
    dic = SignDictionary(out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="aslc_"))
    for g in glosses:
        if g not in by:
            print(f"[asl] {g}: not in ASL Citizen")
            continue
        if (out / f"{safe_name(g)}.json").exists() and not force:
            continue
        seen, cands = set(), []
        for r in sorted(by[g], key=lambda r: (r["split"] != "test", r["Participant ID"])):
            if r["Participant ID"] not in seen:      # one video per signer
                seen.add(r["Participant ID"])
                cands.append(r)
        best = None
        for r in cands[:candidates]:
            vp = tmp / Path(r["Video file"]).name
            for attempt in range(4):                  # network hiccups on long runs
                try:
                    vp.write_bytes(z.read(f"ASL_Citizen/videos/{r['Video file']}"))
                    break
                except Exception as e:  # noqa: BLE001
                    print(f"[asl] {g}: download retry {attempt + 1} ({e})")
                    time.sleep(30 * (attempt + 1))        # long enough to ride out a Wi-Fi drop
                    try:
                        z = open_zip(src)
                    except Exception as e2:  # noqa: BLE001
                        print(f"[asl] {g}: reopen failed ({e2})")
            else:
                continue
            frames, fps = track(vp)
            s = score(frames)
            vp.unlink()
            if best is None or s > best[0]:
                best = (s, frames, fps, r)
            if s >= GOOD:
                break
        if best is None:
            print(f"[asl] {g}: download failed")
            continue
        s, frames, fps, r = best
        clip_frames = trim(frames, fps)
        if len(clip_frames) < 5:
            print(f"[asl] {g}: no usable tracking (score {s:.2f})")
            continue
        clip = SignClip(gloss=g, words=sorted(set(words_for(g)) | set((extra or {}).get(g, []))), fps=fps,
                        frames=clip_frames,
                        source=f"ASL Citizen {r['Video file']} signer {r['Participant ID']} "
                               f"({r['split']}), tracked {s:.2f}")
        dic.save(clip)
        dic.clips.pop(g, None)                       # do not keep thousands of clips in memory
        print(f"[asl] {g:14s} {len(clip_frames):3d} frames  tracked {s:.2f}  signer {r['Participant ID']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("glosses", nargs="*")
    ap.add_argument("--src", default=URL, help="local ASL_Citizen.zip or its download URL (default)")
    ap.add_argument("--words-file", type=Path, help="one gloss per line ('#' comments)")
    ap.add_argument("--candidates", type=int, default=3)
    ap.add_argument("--list", action="store_true", help="only show matching glosses and counts")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--all", action="store_true", help="every gloss in ASL Citizen")
    ap.add_argument("--shard", default="0/1", help="i/n: process every n-th gloss starting at i")
    ap.add_argument("--reindex", action="store_true")
    a = ap.parse_args()
    if a.reindex:
        reindex(OUT)
        return
    gl = list(a.glosses)
    extra: dict[str, list[str]] = {}
    if a.words_file:   # "GLOSS" or "GLOSS | extra word, extra word"
        for line in a.words_file.read_text(encoding="utf-8").splitlines():
            line = line.split("#")[0].strip()
            if not line:
                continue
            g, _, more = line.partition("|")
            gl.append(g.strip())
            extra[g.strip()] = [w.strip().lower() for w in more.split(",") if w.strip()]
    if a.list:
        rows = load_meta(open_zip(a.src))
        cnt = defaultdict(int)
        for r in rows:
            cnt[r["Gloss"]] += 1
        for g in gl or sorted(cnt):
            hits = [k for k in cnt if k == g or re.sub(r"\d+$", "", k) == g or k.startswith(g + " ")]
            print(g, {h: cnt[h] for h in hits} or "-")
        return
    if a.all:
        gl += sorted({r["Gloss"] for r in load_meta(open_zip(a.src))} - set(gl))
    i, n = (int(x) for x in a.shard.split("/"))
    gl = gl[i::n]
    print(f"[asl] shard {i}/{n}: {len(gl)} glosses")
    build(a.src, gl, a.candidates, force=a.force, extra=extra)
    reindex(OUT)


if __name__ == "__main__":
    main()
