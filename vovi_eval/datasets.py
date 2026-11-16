"""Korean speech test sets with reference transcripts.

Each prepared set lives in data/eval/<name>/ as
    wavs/<id>.wav        16 kHz mono PCM16
    manifest.jsonl       {"id", "path", "text", "duration", "speaker"}
    source.json          where it came from, license, file hashes

    python -m vovi_eval.datasets zeroth
    python -m vovi_eval.datasets fleurs
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import tarfile
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "eval"
SR = 16000

SOURCES = {
    "zeroth": {
        "url": "https://huggingface.co/datasets/kresnik/zeroth_korean/resolve/main/data/test-00000-of-00001.parquet",
        "license": "CC BY 4.0 (Zeroth-Korean, OpenSLR SLR40)",
        "note": "read speech, test split (speakers disjoint from train)",
    },
    "fleurs": {
        "url_tsv": "https://huggingface.co/datasets/google/fleurs/resolve/main/data/ko_kr/test.tsv",
        "url_audio": "https://huggingface.co/datasets/google/fleurs/resolve/main/data/ko_kr/audio/test.tar.gz",
        "license": "CC BY 4.0 (Google FLEURS)",
        "note": "read Wikipedia sentences, ko_kr test split",
    },
}


def _download(url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"[download] {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "vovi-eval"})
    import ssl

    import certifi  # python.org builds ship without a CA bundle
    ctx = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(req, context=ctx) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while chunk := r.read(1 << 20):
            f.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r  {done / 1e6:.0f}/{total / 1e6:.0f} MB", end="", flush=True)
    print()
    tmp.rename(dest)
    return dest


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _to_16k_mono(audio: np.ndarray, sr: int) -> np.ndarray:
    if audio.ndim > 1:
        audio = audio.mean(1)
    if sr != SR:  # linear resampling is enough for these sources (already 16 kHz)
        n = int(round(len(audio) * SR / sr))
        audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio)
    return audio.astype(np.float32)


def _write(out: Path, rows: list[dict], meta: dict) -> None:
    with open(out / "manifest.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    meta["n_utterances"] = len(rows)
    meta["total_hours"] = round(sum(r["duration"] for r in rows) / 3600, 3)
    (out / "source.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[ok] {out.name}: {len(rows)} utterances, {meta['total_hours']} h")


def prepare_zeroth() -> Path:
    import pyarrow.parquet as pq

    src = SOURCES["zeroth"]
    out = DATA / "zeroth"
    raw = _download(src["url"], DATA / "_raw" / "zeroth_test.parquet")
    table = pq.read_table(raw).to_pylist()
    (out / "wavs").mkdir(parents=True, exist_ok=True)
    rows = []
    for i, rec in enumerate(table):
        audio_field = rec["audio"]
        audio, sr = sf.read(io.BytesIO(audio_field["bytes"]), dtype="float32")
        audio = _to_16k_mono(audio, sr)
        uid = str(rec.get("id") or f"zeroth_{i:05d}")
        path = out / "wavs" / f"{uid}.wav"
        sf.write(path, audio, SR, subtype="PCM_16")
        rows.append({"id": uid, "path": str(path.relative_to(ROOT)), "text": rec["text"].strip(),
                     "duration": round(len(audio) / SR, 3), "speaker": str(rec.get("speaker_id", ""))})
    _write(out, rows, {"name": "zeroth", **src, "raw_sha256": _sha256(raw)})
    return out


def prepare_fleurs() -> Path:
    src = SOURCES["fleurs"]
    out = DATA / "fleurs"
    tsv = _download(src["url_tsv"], DATA / "_raw" / "fleurs_ko_test.tsv")
    tgz = _download(src["url_audio"], DATA / "_raw" / "fleurs_ko_test.tar.gz")
    meta = {}
    with open(tsv, encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            # id, file_name, raw_transcription, transcription, phonemes, num_samples, gender
            meta[row[1]] = {"sid": row[0], "text": row[2], "gender": row[6] if len(row) > 6 else ""}
    (out / "wavs").mkdir(parents=True, exist_ok=True)
    rows = []
    with tarfile.open(tgz) as tar:
        for m in tar:
            name = Path(m.name).name
            if not m.isfile() or name not in meta:
                continue
            audio, sr = sf.read(io.BytesIO(tar.extractfile(m).read()), dtype="float32")
            audio = _to_16k_mono(audio, sr)
            uid = Path(name).stem
            path = out / "wavs" / f"{uid}.wav"
            sf.write(path, audio, SR, subtype="PCM_16")
            info = meta[name]
            rows.append({"id": uid, "path": str(path.relative_to(ROOT)), "text": info["text"].strip(),
                         "duration": round(len(audio) / SR, 3), "speaker": info["gender"],
                         "sentence_id": info["sid"]})
    rows.sort(key=lambda r: r["id"])
    _write(out, rows, {"name": "fleurs", **src, "tsv_sha256": _sha256(tsv), "audio_sha256": _sha256(tgz)})
    return out


PREPARE = {"zeroth": prepare_zeroth, "fleurs": prepare_fleurs}


def load(name: str, limit: int | None = None, seed: int = 0) -> list[dict]:
    """Load a prepared manifest. `limit` takes a fixed, seeded subset (same every run)."""
    path = DATA / name / "manifest.jsonl"
    if not path.exists():
        raise SystemExit(f"'{name}' is not prepared. Run: python -m vovi_eval.datasets {name}")
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if limit and limit < len(rows):
        rng = np.random.default_rng(seed)
        idx = sorted(rng.choice(len(rows), limit, replace=False))
        rows = [rows[i] for i in idx]
    return rows


def read_audio(row: dict) -> np.ndarray:
    audio, sr = sf.read(ROOT / row["path"], dtype="float32")
    return _to_16k_mono(audio, sr)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+", choices=list(PREPARE))
    for n in ap.parse_args().names:
        PREPARE[n]()
