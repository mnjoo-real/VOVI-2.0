"""KSL (Korean Sign Language) isolated-sign recognition data: AI-Hub 수어 영상 + 공유마당 videos.

    python -m vovi_recog.ksl --index                 # vocabulary: AI-Hub words that 공유마당 also has
    python -m vovi_recog.ksl --aihub --signers 01    # AI-Hub keypoints (OpenPose json in the zip) -> clips
    AIHUB_APIKEY=... python -m vovi_recog.ksl --fetch 02 03 04   # download (AI-Hub API) -> clips -> delete, per signer
    python -m vovi_recog.ksl --gongu --workers 3     # 공유마당 videos -> MediaPipe -> clips (other signers)
    python -m vovi_recog.ksl --pack 100 300 880      # -> data/ksl_recog/ksl_kp_<N>_s<signers>.npz (train.py input)
    python -m vovi_recog.ksl --sentences             # demo words missing from WORD, cut out of AI-Hub sentences
    python -m vovi_recog.ksl --pack 2771 --with-sen  # -> ksl_kp_2771_s16_sen.npz (2771 + those glosses)
    python -m vovi_recog.train --data data/ksl_recog/ksl_kp_300.npz --no-face --stabilize --jitter-aug \
        --out models/recog/ksl300

Sources
  AI-Hub 「수어 영상」 WORD (REAL signers, 3,000 words, 5 camera views F/U/D/L/R, OpenPose
  BODY_25 + hands + face keypoints per frame, 1920x1080). On disk: signer REAL01 only
  (01_real_word_keypoint.zip); every other signer is one more zip (REALxx) - put it next to
  the first one and run --aihub --signers xx. Licence: AI-Hub terms, no redistribution - the
  clips, packs and models stay local (git-ignored).
  공유마당 「일상생활 수어」 (한국저작권위원회 2022, CC BY): front view, a different signer, tracked
  with the same MediaPipe Holistic as the live camera -> the cross-signer, cross-tracker test.

Format: the same raw arrays as the ASL Citizen packs (vovi_recog.extract), ~15 fps:
  pose (T,33,4) MediaPipe pose indices, image-normalised x, y, z=0, visibility
  lh / rh (T,21,3) hands (OpenPose and MediaPipe use the same 21-point hand), z = 0 everywhere
       (OpenPose is 2-D; the live recogniser zeroes z too, meta flag "zero_z")
  bs (T,52), head (T,3) NaN (no face channel: train with --no-face)
OpenPose -> MediaPipe pose: nose, eyes, ears, mouth corners (face 48 / 54), shoulders, elbows,
wrists; the pose's pinky / index / thumb points come from the hand (17 / 5 / 3).
Clips are trimmed like the live recogniser segments signs: frames with a raised hand + 3.

Split: AI-Hub (every view) = train. 공유마당 clips = val / test (half of the words each, by a fixed
hash): accuracy is measured on a signer and a tracker the model never saw.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import random
import re
import shutil
import tempfile
import time
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
AIHUB = ROOT / "data" / "aihub_raw" / "004.수어영상" / "1.Training" / "라벨링데이터" / "REAL" / "WORD"
OUT = ROOT / "data" / "ksl_recog"
INDEX = OUT / "index.json"
CLIPS = OUT / "clips"
DEMO = ROOT / "data" / "aihub_vocab_demo.txt"
VIEWS = "FUDLR"
W, H = 1920.0, 1080.0          # AI-Hub frame size: keypoints in pixels -> image-normalised like MediaPipe
STEP = 2                       # 30 fps -> ~15 fps
PAD = 3
REST_Y = 1.3
MIN_CONF = 0.1

# MediaPipe pose index -> OpenPose BODY_25 index
BODY = {0: 0, 2: 16, 5: 15, 7: 18, 8: 17, 11: 5, 12: 2, 13: 6, 14: 3, 15: 7, 16: 4}
FACE = {9: 54, 10: 48}                          # mouth left / right (signer's) <- OpenPose face 70
HAND = {17: ("l", 17), 18: ("r", 17), 19: ("l", 5), 20: ("r", 5), 21: ("l", 3), 22: ("r", 3)}


# ---------------------------------------------------------------- vocabulary
def build_index() -> dict:
    """AI-Hub WORD id -> gloss (REAL01 morpheme labels) + 공유마당 videos of the same words."""
    from vovi_hud.sign.gongu import entries
    z = zipfile.ZipFile(AIHUB / "01_real_word_morpheme.zip")
    words = {}
    for n in z.namelist():
        m = re.search(r"NIA_SL_WORD(\d+)_REAL01_F_morpheme\.json$", n)
        if m:
            d = json.loads(z.read(n))
            a = [x["attributes"][0]["name"] for x in d["data"] if x.get("attributes")]
            if len(a) == 1:
                words[int(m.group(1))] = a[0].strip()
    gongu = defaultdict(list)
    for e in entries():
        if e["kind"] != "일상생활":
            continue
        for w in e["words"]:
            gongu[w].append({"sn": e["sn"], "file": e["file"]})
    names = sorted(set(words.values()))
    both = [g for g in names if g in gongu]
    demo = [l.strip() for l in DEMO.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    demo = [g for g in dict.fromkeys(demo) if g in both]
    rest = [g for g in both if g not in demo]
    random.Random(0).shuffle(rest)
    order = demo + rest                                   # nested tiers: 100 within 300 within 882 ...
    only = [g for g in names if g not in gongu]
    random.Random(0).shuffle(only)
    order = order + only                                  # ... within all AI-Hub words (no 공유마당 test clip)
    idx = {"glosses": order, "n_tested": len(both),
           "aihub": {g: sorted(i for i, w in words.items() if w == g) for g in order},
           "gongu": {g: gongu[g][0] for g in both}}        # first video of the word
    OUT.mkdir(parents=True, exist_ok=True)
    INDEX.write_text(json.dumps(idx, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"[ksl] {len(words)} AI-Hub words ({len(names)} glosses), {len(gongu)} 공유마당 words, "
          f"{len(order)} in both (demo {len(demo)}) -> {INDEX}")
    return idx


def index() -> dict:
    return json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else build_index()


def vocab(n: int | None) -> list[str]:
    g = index()["glosses"]
    return g if not n else g[:n]


# ---------------------------------------------------------------- shared helpers
def raised(pose, lh, rh) -> np.ndarray:
    """Per frame: a wrist above the resting line (same rule as live.SignRecognizer)."""
    sh = pose[:, [11, 12], :2]
    w = np.linalg.norm(sh[:, 0] - sh[:, 1], axis=1)
    y0 = sh[:, :, 1].mean(1)
    up = np.zeros(len(pose), bool)
    for h in (lh, rh):
        with np.errstate(invalid="ignore"):
            up |= np.isfinite(h[:, 0, 1]) & ((h[:, 0, 1] - y0) / np.where(w > 1e-3, w, np.nan) < REST_Y)
    return up


def trim(d: dict, fallback: tuple[int, int] | None = None) -> dict:
    up = np.flatnonzero(raised(d["pose"], d["lh"], d["rh"]))
    if len(up):
        a, b = max(0, up[0] - PAD), min(len(d["pose"]), up[-1] + 1 + PAD)
    elif fallback:
        a, b = fallback
    else:
        return {k: v[:0] for k, v in d.items()}
    return {k: v[a:b] for k, v in d.items()}


def save(path: Path, d: dict, **meta):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, **{k: v.astype(np.float16) for k, v in d.items()}, **meta)
    tmp.replace(path)


# ---------------------------------------------------------------- AI-Hub download (API key)
# AI-Hub serves a tar of 1 GB parts (<name>.zip.part0, part1, ...). The disk has room for one
# signer at a time, so: stream the tar (resuming with HTTP Range after a dropped connection) and
# write the parts, read the zip straight from the parts (no merged copy), convert, delete.
API = "https://api.aihub.or.kr/down/0.6/103.do"
WORD_KEY = {"01": 39600, "02": 39602, "03": 39603, "04": 39604, "05": 39605, "06": 39606, "07": 39607,
            "08": 39608, "09": 39609, "10": 39610, "11": 39611, "12": 39612, "13": 39613, "14": 39614,
            "15": 39615, "16": 39616}
PARTS = ROOT / "data" / "aihub_raw" / "parts"


class _Resume(io.RawIOBase):
    """HTTP body that reconnects with a Range header where it broke off."""

    def __init__(self, url: str, headers: dict):
        self.url, self.headers, self.pos, self.r = url, headers, 0, None
        self.total = None

    def _open(self):
        import urllib.request
        h = dict(self.headers, **({"Range": f"bytes={self.pos}-"} if self.pos else {}))
        for attempt in range(30):
            try:
                import ssl
                import certifi
                ctx = ssl.create_default_context(cafile=certifi.where())
                self.r = urllib.request.urlopen(urllib.request.Request(self.url, headers=h), timeout=120, context=ctx)
                if self.total is None:
                    self.total = int(self.r.headers.get("Content-Length") or 0)
                if self.pos and self.r.status != 206:
                    # AI-Hub ignores Range: start over and throw away what we already have
                    print(f"[ksl] server ignored Range: re-reading {self.pos / 1e9:.2f} GB to resume", flush=True)
                    left, buf = self.pos, bytearray(1 << 20)
                    while left:
                        n = self.r.readinto(memoryview(buf)[: min(len(buf), left)])
                        if not n:
                            raise IOError("ended while skipping")
                        left -= n
                return
            except Exception as e:  # noqa: BLE001
                print(f"[ksl] download: {e}; retry {attempt + 1}", flush=True)
                time.sleep(min(300, 10 * (attempt + 1)))
        raise IOError("download failed")

    def readable(self):
        return True

    def readinto(self, b):
        for _ in range(30):
            if self.r is None:
                self._open()
            try:
                n = self.r.readinto(b)
                if n == 0 and self.total and self.pos < self.total:
                    raise IOError("early end")
                self.pos += n
                return n
            except Exception as e:  # noqa: BLE001
                print(f"[ksl] download dropped at {self.pos / 1e9:.2f} GB ({e}); resuming", flush=True)
                self.r = None
                time.sleep(10)
        raise IOError("download failed")


def fetch(signer: str) -> Path:
    """Download one signer's WORD keypoint zip parts into data/aihub_raw/parts/<signer>/."""
    return _fetch_tar(WORD_KEY[signer], PARTS / signer, f"REAL{signer}")


def _fetch_tar(file_key: int, out: Path, label: str) -> Path:
    import tarfile
    key = os.environ.get("AIHUB_APIKEY")
    if not key:
        raise SystemExit("set AIHUB_APIKEY (AI-Hub > 마이페이지 > API 키)")
    done = out / ".done"
    if done.exists():
        return out
    out.mkdir(parents=True, exist_ok=True)
    src = _Resume(f"{API}?fileSn={file_key}", {"apikey": key})
    signer = label
    t0 = time.time()
    with tarfile.open(fileobj=io.BufferedReader(src, 1 << 20), mode="r|") as tf:
        for m in tf:
            if not m.isfile():
                continue
            dst = out / Path(m.name).name
            with tf.extractfile(m) as f, open(dst, "wb") as g:
                shutil.copyfileobj(f, g, 1 << 20)
            print(f"[ksl] {signer}: {dst.name} ({src.pos / 1e9:.1f} GB, "
                  f"{src.pos / 1e6 / max(1, time.time() - t0):.1f} MB/s)", flush=True)
    done.touch()
    return out


class Parts(io.RawIOBase):
    """Read-only, seekable view of <name>.zip.part0, part1, ... as one file (for zipfile)."""

    def __init__(self, files: list[Path]):
        self.f = sorted(files, key=lambda p: int(re.search(r"part(\d+)$", p.name).group(1)))
        self.sizes = [p.stat().st_size for p in self.f]
        self.starts = np.cumsum([0] + self.sizes[:-1])
        self.size = sum(self.sizes)
        self.pos = 0
        self.h = [None] * len(self.f)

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
        i = int(np.searchsorted(self.starts, self.pos, side="right") - 1)
        if self.h[i] is None:
            self.h[i] = open(self.f[i], "rb")
        self.h[i].seek(self.pos - int(self.starts[i]))
        n = self.h[i].readinto(memoryview(b)[: min(len(b), int(self.starts[i]) + self.sizes[i] - self.pos)])
        self.pos += n
        return n


def open_keypoint_zip(signer: str) -> zipfile.ZipFile:
    zp = AIHUB / f"{signer}_real_word_keypoint.zip"
    if zp.exists():
        return zipfile.ZipFile(zp)
    parts = list((PARTS / signer).glob(f"{signer}_real_word_keypoint.zip.part*"))
    if not parts:
        raise SystemExit(f"[ksl] no keypoints for REAL{signer}: run --fetch {signer} (AIHUB_APIKEY) or put "
                         f"{zp.name} in {AIHUB}")
    return zipfile.ZipFile(io.BufferedReader(Parts(parts), 1 << 20))


# ---------------------------------------------------------------- AI-Hub (OpenPose json)
def _pts(a, n):
    a = np.asarray(a or [np.nan] * (3 * n), np.float32).reshape(n, 3)
    a[:, 0] /= W
    a[:, 1] /= H
    return a


def openpose_frame(js: dict):
    """One OpenPose frame -> (pose (33,4), lh (21,3), rh (21,3)) in MediaPipe layout."""
    p = js.get("people") or {}
    if isinstance(p, list):
        p = p[0] if p else {}
    body, face = _pts(p.get("pose_keypoints_2d"), 25), _pts(p.get("face_keypoints_2d"), 70)
    hands = {}
    for s, k in (("l", "hand_left_keypoints_2d"), ("r", "hand_right_keypoints_2d")):
        h = _pts(p.get(k), 21)
        ok = np.isfinite(h[:, 2]) & (h[:, 2] >= MIN_CONF)
        if ok.sum() < 11 or h[ok, 2].mean() < 0.3:            # hand not found: whole hand missing (as MediaPipe)
            h[:] = np.nan
        else:
            h[~ok, :2] = np.nan
        hands[s] = h
    pose = np.full((33, 4), np.nan, np.float32)
    for mp_i, op_i in BODY.items():
        x, y, c = body[op_i]
        pose[mp_i] = (x, y, 0, c) if c > 0 else (np.nan, np.nan, 0, 0)
    for mp_i, op_i in FACE.items():
        x, y, c = face[op_i]
        pose[mp_i] = (x, y, 0, c) if c > 0 else (np.nan, np.nan, 0, 0)
    for mp_i, (s, hi) in HAND.items():
        x, y, _ = hands[s][hi]
        pose[mp_i] = (x, y, 0, 1.0 if np.isfinite(x) else 0.0)
    lh, rh = hands["l"].copy(), hands["r"].copy()
    lh[:, 2], rh[:, 2] = 0, 0
    lh[~np.isfinite(lh[:, 0])] = np.nan
    rh[~np.isfinite(rh[:, 0])] = np.nan
    return pose, lh, rh


def _aihub_signer(signer: str, glosses: list[str], ids: dict, morph: dict):
    z = open_keypoint_zip(signer)
    frames = defaultdict(list)
    for n in z.namelist():
        m = re.search(r"NIA_SL_WORD(\d+)_REAL(\d+)_([A-Z])_(\d+)_keypoints\.json$", n)
        if m:
            frames[(int(m.group(1)), m.group(3))].append((int(m.group(4)), n))
    want = {i: g for g in glosses for i in ids[g]}
    done = skipped = 0
    for (wid, view), fl in sorted(frames.items()):
        if wid not in want:
            continue
        out = CLIPS / "aihub" / f"{wid:04d}_REAL{signer}_{view}.npz"
        if out.exists():
            continue
        fl.sort()
        P, Lh, Rh = [], [], []
        for _, n in fl[::STEP]:
            p, l, r = openpose_frame(json.loads(z.read(n)))
            P.append(p), Lh.append(l), Rh.append(r)
        d = {"pose": np.stack(P), "lh": np.stack(Lh), "rh": np.stack(Rh)}
        st, en = morph.get((wid, signer), (None, None))
        fb = (int(st * 30 / STEP) - PAD, int(en * 30 / STEP) + PAD) if st is not None else None
        d = trim(d, (max(0, fb[0]), fb[1]) if fb else None)
        if len(d["pose"]) < 5:
            skipped += 1
            continue
        save(out, d, gloss=want[wid], word=wid, signer=f"REAL{signer}", view=view, source="aihub")
        done += 1
        if done % 200 == 0:
            print(f"[ksl] AI-Hub REAL{signer}: {done} clips", flush=True)
    print(f"[ksl] AI-Hub REAL{signer}: {done} new clips, {skipped} without a raised hand", flush=True)


MORPH_KEY = 39601                                   # 01_real_word_morpheme.zip (all REAL signers' word labels)


def morph_zip() -> Path:
    """The word label zip; downloaded with the API key on a PC that does not have it."""
    zp = AIHUB / "01_real_word_morpheme.zip"
    if zp.exists():
        return zp
    tmp = _fetch_tar(MORPH_KEY, PARTS / "morpheme", "word labels")
    parts = sorted(tmp.glob("01_real_word_morpheme.zip*"),
                   key=lambda p: int(re.search(r"part(\d+)$", p.name).group(1)) if "part" in p.name else 0)
    AIHUB.mkdir(parents=True, exist_ok=True)
    with open(zp, "wb") as g:
        for p in parts:
            with open(p, "rb") as f:
                shutil.copyfileobj(f, g, 1 << 20)
    shutil.rmtree(tmp)
    return zp


def word_ids() -> dict:
    """Gloss -> AI-Hub WORD ids from the labels (same glosses as build_index, no 공유마당 list needed)."""
    z = zipfile.ZipFile(morph_zip())
    words = {}
    for n in z.namelist():
        m = re.search(r"NIA_SL_WORD(\d+)_REAL01_F_morpheme\.json$", n)
        if m:
            d = json.loads(z.read(n))
            a = [x["attributes"][0]["name"] for x in d["data"] if x.get("attributes")]
            if len(a) == 1:
                words[int(m.group(1))] = a[0].strip()
    out = defaultdict(list)
    for i, g in sorted(words.items()):
        out[g].append(i)
    return dict(out)


def _morph() -> dict:
    z = zipfile.ZipFile(morph_zip())
    morph = {}
    for name in z.namelist():
        m = re.search(r"NIA_SL_WORD(\d+)_REAL(\d+)_F_morpheme\.json$", name)
        if m:
            d = json.loads(z.read(name))
            if d["data"]:
                morph[(int(m.group(1)), m.group(2))] = (d["data"][0]["start"], d["data"][-1]["end"])
    return morph


def aihub(signers: list[str], n: int | None):
    idx, gl, morph = index(), vocab(n), _morph()
    for s in signers:
        _aihub_signer(s, gl, idx["aihub"], morph)


def fetch_convert(signers: list[str], n: int | None, keep: bool = False, all_words: bool = False):
    """Per signer: download -> clips -> delete the parts (one signer on disk at a time).
    all_words: every AI-Hub word straight from the labels (a second PC without the 공유마당 list / index)."""
    if all_words:
        ids = word_ids()
        idx, gl = {"aihub": ids}, sorted(ids)
    else:
        idx, gl = index(), vocab(n)
    morph = _morph()
    for s in signers:
        mark = CLIPS / "aihub" / f".REAL{s}.{len(gl)}.done"
        if mark.exists():
            print(f"[ksl] REAL{s}: already converted", flush=True)
            continue
        free = shutil.disk_usage(ROOT).free / 1e9
        if free < 16 and not (PARTS / s / ".done").exists():
            raise SystemExit(f"[ksl] only {free:.0f} GB free - need ~16 GB for one signer")
        fetch(s)
        _aihub_signer(s, gl, idx["aihub"], morph)
        mark.touch()
        if not keep:
            shutil.rmtree(PARTS / s)
            print(f"[ksl] REAL{s}: parts deleted", flush=True)


# ---------------------------------------------------------------- 공유마당 (video -> MediaPipe)
def _gongu_job(args):
    g, e = args
    out = CLIPS / "gongu" / f"{e['sn']}.npz"
    if out.exists():
        return "skip", g
    from vovi_hud.sign.gongu import SITE, _get
    from .extract import track_video
    try:
        b = _get(f"{SITE}/gongu/wrt/cmmn/wrtFileDownload.do?wrtSn={e['sn']}&fileSn=1")
        with tempfile.NamedTemporaryFile(suffix=Path(e["file"]).suffix) as tf:
            tf.write(b)
            tf.flush()
            d = track_video(Path(tf.name))
    except Exception as ex:  # noqa: BLE001
        return f"failed ({ex})", g
    d = {k: d[k].astype(np.float32) for k in ("pose", "lh", "rh")}
    for k in ("lh", "rh"):
        d[k][..., 2] = np.where(np.isfinite(d[k][..., 0]), 0, np.nan)
    d["pose"][..., 2] = 0
    d = trim(d)
    if len(d["pose"]) < 5:
        return "no raised hand", g
    save(out, d, gloss=g, word=-1, signer="GONGU", view="F", source="gongu", sn=e["sn"])
    return "ok", g


def gongu(n: int | None, workers: int):
    idx = index()
    todo = [(g, idx["gongu"][g]) for g in vocab(n) if g in idx["gongu"]
            and not (CLIPS / "gongu" / f"{idx['gongu'][g]['sn']}.npz").exists()]
    print(f"[ksl] 공유마당: {len(todo)} videos to track", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for k, (st, g) in enumerate(ex.map(_gongu_job, todo), 1):
            if st != "ok":
                print(f"[ksl] {g}: {st}", flush=True)
            if k % 25 == 0 or k == len(todo):
                print(f"[ksl] 공유마당 {k}/{len(todo)}", flush=True)


# ---------------------------------------------------------------- pack
# ---------------------------------------------------------------- AI-Hub SEN (words cut out of sentences)
# The WORD set lacks everyday words (안녕하세요, 감사합니다, 오늘, 왜, 누구 ...); the SENTENCE set has them,
# with per-gloss start / end times in its morpheme labels. Each labelled segment (+ PAD frames) becomes
# one training clip (source "aihub_sen"). Only signers whose sentence keypoint zip is on disk.
SEN = AIHUB.parent / "SEN"
SEN_CAP = 200                                        # clips per gloss at most (다음 / 무엇 have thousands)


def sentence_targets() -> list[str]:
    """Demo-conversation glosses the word vocabulary does not have."""
    have = set(index()["glosses"])
    return [g for g in (ln.split("#")[0].split("|")[0].strip() for ln in DEMO.read_text(encoding="utf-8").splitlines())
            if g and g not in have]


def sentences(targets: list[str] | None = None, cap: int = SEN_CAP):
    targets = set(targets or sentence_targets())
    mz = zipfile.ZipFile(SEN / "01_real_sen_morpheme.zip")
    segs = defaultdict(list)                         # gloss -> [(sen id, signer, view, k, start s, end s)]
    for name in mz.namelist():
        m = re.search(r"NIA_SL_SEN(\d+)_REAL(\d+)_([A-Z])_morpheme\.json$", name)
        if not m:
            continue
        for k, s in enumerate(json.loads(mz.read(name)).get("data") or []):
            g = (s.get("attributes") or [{}])[0].get("name", "").strip()
            if g in targets:
                segs[g].append((int(m.group(1)), m.group(2), m.group(3), k, float(s["start"]), float(s["end"])))
    zips = {p.name[:2]: zipfile.ZipFile(p) for p in SEN.glob("*_real_sen_keypoint.zip")}
    print(f"[ksl] sentences: keypoints for REAL{', REAL'.join(sorted(zips))}; "
          f"{len(segs)}/{len(targets)} target glosses labelled", flush=True)
    files = {s: {} for s in zips}                    # signer -> {(sen, view): [frame names]}
    for s, z in zips.items():
        for n in z.namelist():
            m = re.search(r"NIA_SL_SEN(\d+)_REAL\d+_([A-Z])_(\d+)_keypoints\.json$", n)
            if m:
                files[s].setdefault((int(m.group(1)), m.group(2)), []).append((int(m.group(3)), n))
    rng = random.Random(0)
    total = 0
    for g in sorted(segs):
        have = [x for x in segs[g] if x[1] in zips and (x[0], x[2]) in files[x[1]]]
        rng.shuffle(have)
        n = 0
        for sid, signer, view, k, st, en in sorted(have[:cap]):
            out = CLIPS / "aihub_sen" / f"SEN{sid:04d}_{k}_REAL{signer}_{view}.npz"
            if out.exists():
                n += 1
                continue
            fr = dict(files[signer][(sid, view)])
            a, b = max(0, int(st * 30) - PAD * STEP), int(en * 30) + PAD * STEP
            P, Lh, Rh = [], [], []
            for f in range(a, b + 1, STEP):
                if f in fr:
                    p, l, r = openpose_frame(json.loads(zips[signer].read(fr[f])))
                    P.append(p), Lh.append(l), Rh.append(r)
            if len(P) < 5:
                continue
            save(out, {"pose": np.stack(P), "lh": np.stack(Lh), "rh": np.stack(Rh)},
                 gloss=g, word=sid, signer=f"REAL{signer}", view=view, source="aihub_sen")
            n += 1
        total += n
        print(f"[ksl] sentences: {g}: {n} clips (of {len(segs[g])} labelled, any signer)", flush=True)
    missing = sorted(targets - set(segs))
    print(f"[ksl] sentences: {total} clips; not in the sentence labels either: {' '.join(missing)}", flush=True)


def _half(g: str) -> str:
    return "val" if hashlib.md5(g.encode("utf-8")).digest()[0] % 2 == 0 else "test"


def pack(n: int, max_signers: int | None = None, with_sen: bool = False) -> Path:
    """max_signers k: only AI-Hub signers REAL01..REALk (accuracy vs. number of training signers).
    with_sen: also the words cut out of sentences (--sentences); their new glosses go after the first n."""
    gl = vocab(n)
    files = sorted(p for p in CLIPS.glob("*/*.npz") if with_sen or p.parent.name != "aihub_sen")
    if with_sen:
        gl = gl + sorted({str(np.load(p)["gloss"]) for p in files if p.parent.name == "aihub_sen"} - set(gl))
    lab = {g: i for i, g in enumerate(gl)}
    cat, meta, off = defaultdict(list), defaultdict(list), 0
    for p in files:
        d = np.load(p)
        g = str(d["gloss"])
        if g not in lab or len(d["pose"]) == 0:
            continue
        src = str(d["source"])
        if max_signers and src.startswith("aihub") and int(str(d["signer"])[4:]) > max_signers:
            continue                                    # skip before appending frames, or start/offsets go wrong
        T = len(d["pose"])
        cat["pose"].append(d["pose"])
        cat["lh"].append(d["lh"])
        cat["rh"].append(d["rh"])
        cat["bs"].append(np.full((T, 52), np.nan, np.float16))
        cat["head"].append(np.full((T, 3), np.nan, np.float16))
        meta["label"].append(lab[g])
        meta["signer"].append(str(d["signer"]))
        meta["view"].append(str(d["view"]))
        meta["split"].append("train" if src.startswith("aihub") else _half(g))
        meta["start"].append(off)
        meta["length"].append(T)
        off += T
    k = len({sg for sg, sp in zip(meta["signer"], meta["split"]) if sp == "train"})
    out = OUT / f"ksl_kp_{n}_s{k:02d}{'_sen' if with_sen else ''}.npz"   # vocabulary size + number of AI-Hub signers
    np.savez_compressed(out, glosses=np.array(gl), fps=np.float32(30 / STEP), zero_z=True,
                        **{k: np.concatenate(v) for k, v in cat.items()},
                        label=np.array(meta["label"], np.int16), signer=np.array(meta["signer"]),
                        view=np.array(meta["view"]), split=np.array(meta["split"]),
                        start=np.array(meta["start"], np.int64), length=np.array(meta["length"], np.int32))
    sp = np.array(meta["split"])
    print(f"[ksl] {out}: {len(sp)} clips (train {np.sum(sp == 'train')}, val {np.sum(sp == 'val')}, "
          f"test {np.sum(sp == 'test')}), {off} frames, {out.stat().st_size / 1e6:.0f} MB")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--index", action="store_true")
    ap.add_argument("--aihub", action="store_true")
    ap.add_argument("--signers", nargs="*", default=["01"])
    ap.add_argument("--fetch", nargs="*", metavar="SIGNER", help="download + convert + delete, e.g. 02 03")
    ap.add_argument("--keep-parts", action="store_true")
    ap.add_argument("--labels", action="store_true", help="only download the AI-Hub word labels (once, before parallel --fetch runs)")
    ap.add_argument("--all-words", action="store_true",
                    help="with --fetch: every AI-Hub word from the labels, no index / 공유마당 list (second PC)")
    ap.add_argument("--gongu", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--vocab", type=int, default=None, help="first N glosses only (default: all)")
    ap.add_argument("--sentences", action="store_true",
                    help="cut the demo words the WORD set lacks out of AI-Hub sentences (clips/aihub_sen)")
    ap.add_argument("--pack", type=int, nargs="*")
    ap.add_argument("--with-sen", action="store_true", help="packs include the sentence clips (+ their glosses)")
    ap.add_argument("--pack-signers", type=int, nargs="*", default=[0],
                    help="also packs with only the first k AI-Hub signers, e.g. 1 4 8 16 (0 = all)")
    a = ap.parse_args()
    if a.index:
        build_index()
    if a.aihub:
        aihub(a.signers, a.vocab)
    if a.labels:
        print(f"[ksl] word labels: {morph_zip()}")
    if a.fetch:
        fetch_convert(a.fetch, a.vocab, a.keep_parts, a.all_words)
    if a.gongu:
        gongu(a.vocab, a.workers)
    if a.sentences:
        sentences()
    for n in a.pack or []:
        for k in a.pack_signers:
            pack(n, k or None, a.with_sen)


if __name__ == "__main__":
    main()
