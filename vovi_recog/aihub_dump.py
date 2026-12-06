"""Dump whole AI-Hub keypoint zips to compact npz so the raw zips can be deleted.

    python -m vovi_recog.aihub_dump sen      # REAL/SEN/01_real_sen_keypoint.zip -> data/ksl_recog/full/sen/
    python -m vovi_recog.aihub_dump crowd    # CROWD/02_crowd_keypoint.zip      -> data/ksl_recog/full/crowd/
    python -m vovi_recog.aihub_dump fetch    # every AI-Hub keypoint zip not on disk: download -> dump -> delete

One npz per video (id + view), every frame (30 fps), the raw OpenPose arrays as float16:
  body (T,25,3), face (T,70,3), lh (T,21,3), rh (T,21,3)   x / W, y / H, confidence (NaN = person missing)
  frame (T,) original frame numbers; seg_start / seg_end (s) and seg_gloss: the morpheme labels.
Nothing is trimmed or remapped, so ksl.openpose_frame-style conversion can be redone from these
files later. Output sits outside data/ksl_recog/clips, so ksl.pack never picks it up.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import time
import sys
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "data" / "aihub_raw" / "004.수어영상" / "1.Training" / "라벨링데이터"
OUT = ROOT / "data" / "ksl_recog" / "full"
W, H = 1920.0, 1080.0
SETS = {
    "sen": (LAB / "REAL" / "SEN" / "01_real_sen_keypoint.zip",
            [LAB / "REAL" / "SEN" / "01_real_sen_morpheme.zip",
             LAB.parent / "2.Validation" / "라벨링데이터_231204_add" / "01_real_sen_morpheme.zip"]),
    "crowd": (LAB / "CROWD" / "02_crowd_keypoint.zip", [LAB / "CROWD" / "01_crowd_morpheme.zip"]),
}
KP = re.compile(r"NIA_SL_([A-Z]+\d+_[A-Z]+\d+_[A-Z])_(\d+)_keypoints\.json$")
MO = re.compile(r"NIA_SL_([A-Z]+\d+_[A-Z]+\d+_[A-Z])_morpheme\.json$")
PARTS = (("body", "pose_keypoints_2d", 25), ("face", "face_keypoints_2d", 70),
         ("lh", "hand_left_keypoints_2d", 21), ("rh", "hand_right_keypoints_2d", 21))


def labels(zips: list[Path]) -> dict:
    out = {}
    for zp in zips:
        if not zp.exists():
            continue
        z = zipfile.ZipFile(zp)
        for n in z.namelist():
            m = MO.search(n)
            if m:
                d = json.loads(z.read(n)).get("data") or []
                out[m.group(1)] = [(float(s["start"]), float(s["end"]),
                                    ((s.get("attributes") or [{}])[0].get("name") or "").strip()) for s in d]
    return out


def _arr(a, n):
    a = np.asarray(a if a else [np.nan] * (3 * n), np.float32).reshape(n, 3)
    a[:, 0] /= W
    a[:, 1] /= H
    return a


def _work(args):
    zp, out_dir, jobs, segs = args
    z = _zip(zp)
    done = 0
    for vid, frames in jobs:
        out = out_dir / f"{vid}.npz"
        if out.exists():
            continue
        frames.sort()
        cols = {k: [] for k, _, _ in PARTS}
        broken = []
        for f, n in frames:
            try:
                p = json.loads(z.read(n)).get("people") or {}
            except (ValueError, zipfile.BadZipFile) as e:       # a few json in AI-Hub's zips are cut off
                print(f"[dump] {vid} frame {f}: {e.__class__.__name__} - kept as missing", flush=True)
                broken.append(f)
                p = {}
            if isinstance(p, list):
                p = p[0] if p else {}
            for k, key, cnt in PARTS:
                cols[k].append(_arr(p.get(key), cnt))
        s = segs.get(vid, [])
        while shutil.disk_usage(out_dir).free < 2e9:              # disk nearly full (swap, other jobs): wait
            time.sleep(60)
        tmp = out.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, **{k: np.stack(v).astype(np.float16) for k, v in cols.items()},
                            frame=np.array([f for f, _ in frames], np.int32), fps=np.float32(30),
                            seg_start=np.array([a for a, _, _ in s], np.float32),
                            seg_end=np.array([b for _, b, _ in s], np.float32),
                            seg_gloss=np.array([g for _, _, g in s]), id=vid,
                            broken_frames=np.array(broken, np.int32))
        tmp.replace(out)
        done += 1
        if done % 200 == 0:
            print(f"[dump] {out_dir.name}: worker +{done}", flush=True)
    return done


def dump(name: str, workers: int, zp=None, mzips=None) -> bool:
    if zp is None:
        zp, mzips = SETS[name]
    out_dir = OUT / name
    out_dir.mkdir(parents=True, exist_ok=True)
    segs = labels(mzips)
    vids = defaultdict(list)
    for n in _zip(zp).namelist():
        m = KP.search(n)
        if m:
            vids[m.group(1)].append((int(m.group(2)), n))
    items = sorted(vids.items())
    print(f"[dump] {name}: {len(items)} videos, {sum(len(v) for _, v in items)} frames, "
          f"{sum(v in segs for v, _ in items)} labelled -> {out_dir}", flush=True)
    if not items:
        print(f"[dump] {name}: no keypoint json recognised - keeping the download", flush=True)
        return False
    chunks = [items[i::workers] for i in range(workers)]           # one zip open per worker
    total = 0
    with ProcessPoolExecutor(workers) as ex:
        for n in ex.map(_work, [(zp, out_dir, c, {v: segs.get(v, []) for v, _ in c}) for c in chunks]):
            total += n
    have = len([p for p in out_dir.glob("*.npz") if not p.name.endswith(".tmp.npz")])
    print(f"[dump] {name}: {total} new, {have}/{len(items)} on disk", flush=True)
    return have == len(items)


# ---------------------------------------------------------------- fetch what is not on disk yet
# AI-Hub 「수어 영상」 (dataset 103) label files we never downloaded: file key, output name.
# Videos (원천데이터, ~2.5 TB) are left out: AI-Hub's keypoint zips are the same videos already tracked.
# Largest first, so the disk peak (one zip + everything dumped so far) is as low as possible.
# REAL SEN keypoints 02..16 are files 39585..39599 (39584 is the sentence morpheme zip).
MORPH = {39475: "val_crowd_morpheme", 39478: "val_real_word_morpheme"}
FETCH = [(39477, "val_sen09"), (39479, "val_word09")] + \
        [(39584 + i, f"sen{i + 1:02d}") for i in range(1, 16)] + \
        [(39580, "crowd01"), (39474, "val_crowd01"), (39618, "syn_word"), (39617, "syn_sen"),
         (39480, "val_syn_sen"), (39481, "val_syn_word")]
GB = {39477: 22, 39479: 21, 39585: 10, 39586: 11, 39587: 11, 39588: 10, 39589: 11, 39590: 10, 39591: 10,
      39592: 11, 39593: 11, 39594: 10, 39595: 10, 39596: 10, 39597: 11, 39598: 11, 39599: 10,
      39580: 6, 39474: 1, 39618: 1, 39617: 1, 39480: 1, 39481: 1}     # AI-Hub's listed sizes
RAW = ROOT / "data" / "aihub_raw"


def _zip(src):
    """A zip path, or a directory of AI-Hub .zip.partN files read as one zip."""
    src = Path(src)
    if src.is_dir():
        from vovi_recog.ksl import Parts
        import io
        return zipfile.ZipFile(io.BufferedReader(Parts(list(src.glob("*.zip.part*"))), 1 << 20))
    return zipfile.ZipFile(src)


def morph_zips() -> list[Path]:
    return sorted(RAW.rglob("*morpheme*.zip"))


def fetch_all(workers: int):
    import getpass
    import os
    import shutil
    from vovi_recog.ksl import _fetch_tar
    if not os.environ.get("AIHUB_APIKEY"):
        os.environ["AIHUB_APIKEY"] = getpass.getpass("AI-Hub API key: ").strip()
    for key, name in MORPH.items():                                 # small label zips: keep them
        dst = RAW / "morpheme" / f"{name}.zip"
        if not dst.exists():
            tmp = _fetch_tar(key, RAW / "parts" / str(key), name)
            parts = sorted(tmp.glob("*.zip.part*"), key=lambda p: int(p.name.rsplit("part", 1)[1]))
            dst.parent.mkdir(parents=True, exist_ok=True)
            with open(dst, "wb") as g:
                for p in parts:
                    g.write(p.read_bytes())
            shutil.rmtree(tmp)
    skipped = []
    for key, name in FETCH:
        flag = OUT / f".{name}.done"
        if flag.exists():
            print(f"[fetch] {name}: done before", flush=True)
            continue
        tmp = RAW / "parts" / str(key)
        if tmp.exists() and not (tmp / ".done").exists():
            shutil.rmtree(tmp)                                      # half a download from a crash: start over
        have =sum(p.stat().st_size for p in tmp.glob("*")) / 1e9 if tmp.exists() and (tmp / ".done").exists() else 0
        free = shutil.disk_usage(ROOT).free / 1e9
        need = GB.get(key, 12) * 1.08 - have + 3                    # the zip + ~7 % for the npz + 3 GB slack (swap)
        print(f"[fetch] {name} (file {key}), {free:.1f} GB free, needs ~{need:.1f} GB", flush=True)
        if free < need:
            print(f"[fetch] skip for now: not enough disk for {name}", flush=True)
            skipped.append(name)
            continue
        tmp = _fetch_tar(key, tmp, name)
        if not dump(name, workers, tmp, morph_zips()):
            print(f"[fetch] STOP: {name} did not convert completely - download kept in {tmp}", flush=True)
            (OUT / ".fetch.stopped").write_text(f"dump: {name}\n")
            return False
        shutil.rmtree(tmp)                                          # converted: the download goes
        flag.touch()
    if skipped:
        print(f"[fetch] STOP: no disk for {' '.join(skipped)} - free space, then run fetch again", flush=True)
        (OUT / ".fetch.stopped").write_text(f"disk: {' '.join(skipped)}\n")
        return False
    print("[fetch] finished: every file downloaded and dumped", flush=True)
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sets", nargs="+", choices=sorted(SETS) + ["fetch"])
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    if a.sets == ["fetch"]:
        sys.exit(0 if fetch_all(a.workers) else 1)
    sys.exit(0 if all([dump(s, a.workers) for s in a.sets]) else 1)
