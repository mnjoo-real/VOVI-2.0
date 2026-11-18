"""Speaker identification benchmark for the HUD's speaker labels.

    python -m vovi_eval.speaker --dataset zeroth librispeech --name spk_v1

For every test speaker one utterance is the enrollment, the others are queries, cut to
2 s / 4 s / full length (meeting turns are short). Reported per model x dataset x length:
    EER + its threshold   same- vs different-speaker cosine scores (verification)
    top-1 accuracy        closed set: nearest enrolled voice is the right one
    open-set accuracy     at the EER threshold: right name, or "unknown" for a speaker
                          that was not enrolled (half of the speakers are held out)
Results: results/speaker/<name>/summary.csv, metadata.json
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf

from .datasets import ROOT

MODELS = ["3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx", "wespeaker_en_voxceleb_resnet34.onnx"]
SR = 16000


def load(dataset: str, per_spk: int, seed: int):
    rows = [json.loads(l) for l in (ROOT / "data" / "eval" / dataset / "manifest.jsonl").read_text().splitlines()]
    by = defaultdict(list)
    for r in rows:
        if r.get("speaker"):
            by[r["speaker"]].append(r)
    rnd = random.Random(seed)
    out = {}
    for s, rs in sorted(by.items()):
        if len(rs) >= 3:
            rnd.shuffle(rs)
            out[s] = rs[:per_spk]
    return out


def eer(same: np.ndarray, diff: np.ndarray) -> tuple[float, float]:
    ts = np.unique(np.r_[same, diff])
    best = (1.0, 0.0)
    for t in ts:
        frr, far = float(np.mean(same < t)), float(np.mean(diff >= t))
        e = max(frr, far)
        if e < best[0]:
            best = ((frr + far) / 2, float(t))
    return best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", nargs="+", default=["zeroth", "librispeech"])
    ap.add_argument("--per-speaker", type=int, default=8)
    ap.add_argument("--seed", type=int, default=20261118)
    ap.add_argument("--name", default="spk_v1")
    a = ap.parse_args()
    import sherpa_onnx
    out_dir = ROOT / "results" / "speaker" / a.name
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    meta = {"args": vars(a), "started": time.strftime("%Y-%m-%d %H:%M:%S"), "datasets": {}}
    for model in MODELS:
        cfg = sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(ROOT / "models" / "speaker" / model), num_threads=3)
        ex = sherpa_onnx.SpeakerEmbeddingExtractor(cfg)

        def emb(x):
            s = ex.create_stream()
            s.accept_waveform(SR, x)
            s.input_finished()
            v = np.array(ex.compute(s), np.float32)
            return v / (np.linalg.norm(v) + 1e-9)

        for ds in a.dataset:
            spk = load(ds, a.per_speaker, a.seed)
            meta["datasets"][ds] = {"speakers": len(spk), "utterances": sum(map(len, spk.values()))}
            audio = {r["id"]: sf.read(ROOT / r["path"], dtype="float32")[0] for rs in spk.values() for r in rs}
            for L in (2.0, 4.0, None):
                t0 = time.time()
                E = {}
                for s, rs in spk.items():
                    E[s] = [emb(audio[r["id"]] if (L is None or k == 0) else audio[r["id"]][: int(L * SR)])
                            for k, r in enumerate(rs)]          # enrollment (k=0) always full length
                names = sorted(E)
                enrol = {s: E[s][0] for s in names}
                same, diff = [], []
                for s in names:
                    for q in E[s][1:]:
                        for t in names:
                            (same if t == s else diff).append(float(q @ enrol[t]))
                e, thr = eer(np.array(same), np.array(diff))
                top1 = np.mean([max(names, key=lambda t: q @ enrol[t]) == s for s in names for q in E[s][1:]])
                known = set(names[::2])                                       # open set: half enrolled
                ok = []
                for s in names:
                    for q in E[s][1:]:
                        best = max(known, key=lambda t: q @ enrol[t])
                        pred = best if float(q @ enrol[best]) >= thr else None
                        ok.append(pred == (s if s in known else None))
                rows.append({"model": model.split("_16k")[0].split(".onnx")[0], "dataset": ds,
                             "length": "full" if L is None else f"{L:.0f}s", "speakers": len(names),
                             "eer": round(e, 4), "threshold": round(thr, 3), "top1": round(float(top1), 4),
                             "open_set_acc": round(float(np.mean(ok)), 4),
                             "sec_per_utt": round((time.time() - t0) / sum(map(len, E.values())), 4)})
                print(rows[-1], flush=True)
    with open(out_dir / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out_dir / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
