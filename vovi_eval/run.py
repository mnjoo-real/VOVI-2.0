"""STT robustness benchmark: dataset x engine x denoiser x noise x SNR.

    python -m vovi_eval.run --dataset zeroth --engines whisper-small sensevoice zipformer \
        --noise meeting cafe --snr clean 20 10 5 0 --limit 100 --name pilot

Outputs results/stt/<name>/
    per_utt.csv     one row per (utterance, condition): reference, hypothesis, errors, timing
    summary.csv     corpus-level CER (with 95% bootstrap CI), CER without digit rows, WER, RTF
    metadata.json   arguments, machine, package versions, dataset / noise sources, engine settings
    *.png           CER-vs-SNR and accuracy-vs-speed charts
A run can be resumed: rows already in per_utt.csv are skipped.
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
import subprocess
import time
from importlib import metadata as md

import numpy as np

from . import datasets, denoise, engines, noise, report, textnorm
from .datasets import ROOT

FIELDS = ["dataset", "utt_id", "engine", "denoise", "noise", "snr", "duration", "ref", "hyp",
          "char_err", "char_len", "word_err", "word_len", "has_digit", "stt_s", "denoise_s"]


def machine_info() -> dict:
    cpu = platform.processor()
    try:
        cpu = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True,
                             text=True).stdout.strip() or cpu
    except OSError:
        pass
    pkgs = {}
    for p in ("faster-whisper", "ctranslate2", "sherpa-onnx", "numpy", "jiwer", "soundfile"):
        try:
            pkgs[p] = md.version(p)
        except md.PackageNotFoundError:
            pass
    return {"cpu": cpu, "platform": platform.platform(), "python": platform.python_version(), "packages": pkgs}


def conditions(args):
    for snr in args.snr:
        if snr == "clean":
            yield "-", "clean"
        else:
            for n in args.noise:
                yield n, snr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", nargs="+", default=["zeroth"])
    ap.add_argument("--engines", nargs="+", default=["whisper-small"])
    ap.add_argument("--denoise", nargs="+", default=["none"])
    ap.add_argument("--noise", nargs="+", default=["meeting"])
    ap.add_argument("--snr", nargs="+", default=["clean", "20", "10", "5", "0"])
    ap.add_argument("--limit", type=int, default=None, help="fixed seeded subset per dataset")
    ap.add_argument("--seed", type=int, default=20261116)
    ap.add_argument("--name", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--level-dbfs", type=float, default=-20.0,
                    help="normalise speech-active level before STT (same for every engine); nan = off")
    args = ap.parse_args()

    out = ROOT / "results" / "stt" / args.name
    out.mkdir(parents=True, exist_ok=True)
    per_utt = out / "per_utt.csv"
    done = set()
    if per_utt.exists():
        with open(per_utt, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                done.add((r["dataset"], r["utt_id"], r["engine"], r["denoise"], r["noise"], r["snr"]))
    sets = {d: datasets.load(d, args.limit, args.seed) for d in args.dataset}

    meta = {"args": vars(args), "machine": machine_info(), "started": time.strftime("%Y-%m-%d %H:%M:%S"),
            "datasets": {}, "noise": {}, "engines": {}, "denoisers": {}}
    for d in args.dataset:
        src = json.loads((datasets.DATA / d / "source.json").read_text(encoding="utf-8"))
        meta["datasets"][d] = {**src, "n_used": len(sets[d]), "hours_used": round(sum(r["duration"] for r in sets[d]) / 3600, 3)}
    for n in args.noise:
        p = noise.NOISE_DIR / f"{n}.json"
        meta["noise"][n] = json.loads(p.read_text()) if p.exists() else {"source": "user recording"}

    new_file = not per_utt.exists()
    fout = open(per_utt, "a", newline="", encoding="utf-8")
    w = csv.DictWriter(fout, FIELDS)
    if new_file:
        w.writeheader()

    dens = {s: denoise.make(s) for s in args.denoise}
    for dn in dens.values():
        dn.load()
        meta["denoisers"][dn.name] = dn.info
    conds = list(conditions(args))
    try:
        for spec in args.engines:
            eng = engines.make(spec)
            t = time.perf_counter()
            eng.load()
            load_s = time.perf_counter() - t
            eng.transcribe(np.zeros(datasets.SR, np.float32))  # warm-up, not timed
            meta["engines"][eng.name] = {**eng.info, "load_s": round(load_s, 2)}
            total = sum(len(v) for v in sets.values()) * len(conds) * len(dens)
            k = 0
            for dname, rows in sets.items():
                lang = datasets.LANG.get(dname, "ko")
                if lang not in eng.langs:
                    print(f"[{eng.name}] skips {dname} (language {lang})")
                    k += len(rows) * len(conds) * len(dens)
                    continue
                eng.lang = lang
                for row in rows:
                    clean = datasets.read_audio(row)
                    for dn_name, dn in dens.items():
                        for nz, snr in conds:
                            k += 1
                            key = (dname, row["id"], eng.name, dn_name, nz, snr)
                            if key in done:
                                continue
                            audio = clean if snr == "clean" else noise.mix(clean, nz, float(snr), row["id"])
                            if not np.isnan(args.level_dbfs):  # mimic a mic AGC: equal input level for all engines
                                g = 10 ** (args.level_dbfs / 20) / noise.active_rms(audio)
                                audio = audio * g
                                pk = float(np.abs(audio).max())
                                if pk > 0.99:
                                    audio *= 0.99 / pk
                            t = time.perf_counter()
                            audio = dn(audio)
                            dn_s = time.perf_counter() - t
                            hyp, stt_s = engines.timed(eng, audio)
                            ce, cl = textnorm.char_errors(row["text"], hyp)
                            we, wl = textnorm.word_errors(row["text"], hyp)
                            w.writerow({"dataset": dname, "utt_id": row["id"], "engine": eng.name,
                                        "denoise": dn_name, "noise": nz, "snr": snr,
                                        "duration": row["duration"], "ref": row["text"], "hyp": hyp,
                                        "char_err": ce, "char_len": cl, "word_err": we, "word_len": wl,
                                        "has_digit": int(textnorm.has_digit(row["text"], hyp)),
                                        "stt_s": round(stt_s, 4), "denoise_s": round(dn_s, 4)})
                            if k % 10 == 0 or k == total:
                                fout.flush()
                                print(f"\r[{eng.name}] {k}/{total}  last CER {ce / max(cl, 1):.2f}  "
                                      f"RTF {stt_s / row['duration']:.2f}   ", end="", flush=True)
            print()
            del eng
    finally:
        fout.close()
        meta["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
        old = out / "metadata.json"
        if old.exists():  # keep engine info from earlier (resumed) runs
            prev = json.loads(old.read_text(encoding="utf-8"))
            for k2 in ("engines", "denoisers"):
                meta[k2] = {**prev.get(k2, {}), **meta[k2]}
        old.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    report.build(out)


if __name__ == "__main__":
    main()
