"""Overlapped-speech benchmark: two talkers at once, how much of each can VoVi caption?

    python -m vovi_eval.overlap --dataset zeroth fleurs --sep none convtasnet \
        --overlap 0 0.25 0.5 1.0 --sir 0 --limit 40 --name ovl_v1

Pairs
    Each utterance A gets a partner B (different speaker in Zeroth, different utterance in
    FLEURS), chosen with a fixed seed. Both are trimmed to their speech span, B is scaled
    to the requested SIR (active-speech RMS, A relative to B) and placed so that the
    speech overlap equals `ratio` x the shorter utterance:
        ratio 0     B starts right after A ends (turn-taking, no overlap)
        ratio 0.5   B starts while A is still talking
        ratio 1     the shorter utterance lies entirely inside the longer one
    The mixture is level-normalised to -20 dBFS, like the STT benchmark.

Systems
    none        STT on the mixture, one caption stream (VoVi 1.0 behaviour)
    <separator> separate into 2 streams, each normalised and transcribed
    oracle      STT on A and B alone (perfect separation, upper bound; ratio-independent)

Metrics
    cpCER   concatenated minimum-permutation CER (CHiME-6 style, characters): every stream
            is matched to one speaker so the total edits are smallest; a missing stream
            counts as an empty hypothesis. "Can the reader follow each person?"
    bagCER  CER of all streams joined vs A+B joined (best order). "Was the content heard at all?"
    overlap detection  frame precision / recall / F1 of P(overlap) >= 0.5 against the
            ground-truth overlap mask (both sources active, energy VAD on each source).

Outputs results/overlap/<name>/: per_pair.csv, detect.csv, summary.csv, metadata.json, *.png
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

from . import datasets, engines, separate, textnorm
from .datasets import ROOT, SR
from .noise import active_rms
from .report import GRID, SERIES, SURFACE, TEXT, TEXT2, _cer_ci, _style

FRAME = 160  # 10 ms VAD frame


def speech_mask(x: np.ndarray, rel_db: float = -20.0) -> np.ndarray:
    """Per-10 ms frame: is this source talking? (frame RMS within rel_db of its active RMS)"""
    n = len(x) // FRAME
    e = np.sqrt((x[: n * FRAME].reshape(n, FRAME).astype(np.float64) ** 2).mean(1))
    m = e >= active_rms(x) * 10 ** (rel_db / 20)
    # close 100 ms gaps so short pauses inside a sentence still count as talking
    m2 = m.copy()
    idx = np.flatnonzero(m)
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= 10:
            m2[a:b] = True
    return m2


def trim(x: np.ndarray, pad_s: float = 0.1) -> np.ndarray:
    m = speech_mask(x)
    if not m.any():
        return x
    i0, i1 = np.flatnonzero(m)[[0, -1]]
    p = int(pad_s * SR)
    return x[max(0, i0 * FRAME - p): min(len(x), (i1 + 1) * FRAME + p)]


def place(a: np.ndarray, b: np.ndarray, ratio: float, sir_db: float):
    """Returns (mixture, a_track, b_track) of equal length; b starts so that the speech
    overlap is ratio * min(len)."""
    b = b * (active_rms(a) / active_rms(b)) / 10 ** (sir_db / 20)
    ov = int(round(ratio * min(len(a), len(b))))
    start = len(a) - ov
    if ratio >= 1 and len(b) < len(a):          # shorter one fully inside, centred
        start = (len(a) - len(b)) // 2
    elif ratio >= 1:
        start = 0
    n = max(len(a), start + len(b))
    ta = np.zeros(n, np.float32); ta[: len(a)] = a
    tb = np.zeros(n, np.float32); tb[start:start + len(b)] = b
    return ta + tb, ta, tb


def level(x: np.ndarray, dbfs: float = -20.0) -> np.ndarray:
    y = x * (10 ** (dbfs / 20) / active_rms(x))
    pk = float(np.abs(y).max())
    return (y * (0.99 / pk) if pk > 0.99 else y).astype(np.float32)


def pairs(rows: list[dict], pool: list[dict], seed: int, by_speaker: bool) -> list[tuple[dict, dict]]:
    out = []
    for a in rows:
        h = int.from_bytes(hashlib.sha256(f"{seed}|{a['id']}".encode()).digest()[:8], "little")
        rng = np.random.default_rng(h)
        cand = [b for b in pool if b["id"] != a["id"] and (not by_speaker or b["speaker"] != a["speaker"])]
        out.append((a, cand[int(rng.integers(len(cand)))]))
    return out


def cp_errors(refs: list[str], hyps: list[str]) -> tuple[int, int, list[int]]:
    """min over assignments of streams to speakers; extra streams are dropped,
    missing ones count as empty. Returns (errors, ref length, best order)."""
    hyps = hyps + [""] * max(0, len(refs) - len(hyps))
    best = None
    for perm in itertools.permutations(range(len(hyps)), len(refs)):
        e = sum(textnorm.char_errors(r, hyps[p])[0] for r, p in zip(refs, perm))
        if best is None or e < best[0]:
            best = (e, list(perm))
    length = sum(textnorm.char_errors(r, "")[1] for r in refs)
    return best[0], length, best[1]


def segments(mix: np.ndarray, min_gap_s: float = 0.15, max_n: int = 12) -> list[tuple[int, int]]:
    """Energy-VAD turns of the mixture (sample ranges), split at pauses >= min_gap_s.
    This is what the HUD's own VAD does; at most max_n turns (closest gaps merged)."""
    m = speech_mask(mix, rel_db=-25.0)
    idx = np.flatnonzero(m)
    if not len(idx):
        return [(0, len(mix))]
    segs, s, prev = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - prev > min_gap_s * SR / FRAME:
            segs.append([s, prev + 1]); s = i
        prev = i
    segs.append([s, prev + 1])
    segs = [g for g in segs if (g[1] - g[0]) * FRAME >= 0.2 * SR] or segs
    while len(segs) > max_n:
        k = int(np.argmin([segs[j + 1][0] - segs[j][1] for j in range(len(segs) - 1)]))
        segs[k][1] = segs.pop(k + 1)[1]
    p = int(0.1 * SR)
    return [(max(0, a * FRAME - p), min(len(mix), b * FRAME + p)) for a, b in segs]


def _ed(r: str, h: str) -> int:
    from rapidfuzz.distance import Levenshtein
    return Levenshtein.distance(r, h)


def assign_errors(refs: list[str], pieces: list[str]) -> tuple[int, int, list[str]]:
    """Speaker-labelled turns: every piece goes to whichever speaker gives the fewest
    total edits (oracle speaker labels, i.e. assumes the HUD's face/mouth attribution
    is right). Pieces keep time order inside each speaker's caption."""
    r = [textnorm.no_space(x) for x in refs]
    p = [textnorm.no_space(x) for x in pieces]
    best = None
    for mask in range(1 << len(p)):
        a = "".join(x for i, x in enumerate(p) if not mask >> i & 1)
        b = "".join(x for i, x in enumerate(p) if mask >> i & 1)
        e = _ed(r[0], a) + _ed(r[1], b)
        if best is None or e < best[0]:
            best = (e, mask)
    mask = best[1]
    caps = [" ".join(x for i, x in enumerate(pieces) if not mask >> i & 1),
            " ".join(x for i, x in enumerate(pieces) if mask >> i & 1)]
    return best[0], len(r[0]) + len(r[1]), caps


def bag_errors(refs: list[str], hyps: list[str]) -> tuple[int, int]:
    ref = " ".join(refs)
    e = min(textnorm.char_errors(ref, " ".join(hyps[i] for i in p))[0]
            for p in itertools.permutations(range(len(hyps))))
    return e, textnorm.char_errors(ref, "")[1]


FIELDS = ["dataset", "pair_id", "a_id", "b_id", "system", "overlap", "sir", "dur_mix", "speech_overlap_s",
          "ref_a", "ref_b", "hyps", "cp_err", "bag_err", "char_len", "err_a", "len_a", "err_b", "len_b",
          "sep_s", "stt_s", "n_pieces"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", nargs="+", default=["zeroth"])
    ap.add_argument("--engine", default="sensevoice")
    ap.add_argument("--sep", nargs="+", default=["none", "convtasnet"])
    ap.add_argument("--overlap", nargs="+", type=float, default=[0, 0.25, 0.5, 1.0])
    ap.add_argument("--sir", nargs="+", type=float, default=[0.0])
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--seed", type=int, default=20261116)
    ap.add_argument("--no-oracle", action="store_true")
    ap.add_argument("--no-detect", action="store_true")
    ap.add_argument("--name", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()

    out = ROOT / "results" / "overlap" / args.name
    out.mkdir(parents=True, exist_ok=True)
    per = out / "per_pair.csv"
    done = set()
    if per.exists():
        with open(per, encoding="utf-8") as f:
            done = {(r["dataset"], r["pair_id"], r["system"], r["overlap"], r["sir"]) for r in csv.DictReader(f)}
    fout = open(per, "a", newline="", encoding="utf-8")
    w = csv.DictWriter(fout, FIELDS)
    if not done and per.stat().st_size == 0:
        w.writeheader()
    det_rows = []

    eng = engines.make(args.engine)
    eng.load()
    eng.transcribe(np.zeros(SR, np.float32))
    TURN = {"vad", "gated"}
    seps = {s: separate.make(s) for s in args.sep if s not in TURN}
    if "gated" in args.sep and "convtasnet" not in seps:
        seps_extra = {"convtasnet": separate.make("convtasnet")}
    else:
        seps_extra = {}
    for s in list(seps.values()) + list(seps_extra.values()):
        s.load()
        s(np.zeros(SR, np.float32))  # warm-up
    sep_net = seps.get("convtasnet") or seps_extra.get("convtasnet")
    det = None
    if not args.no_detect or "gated" in args.sep:
        det = separate.OverlapDetector()
        det.load()

    meta = {"args": vars(args), "engine": eng.info, "separators": {k: v.info for k, v in seps.items()},
            "detector": det.info if det else None, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
            "datasets": {}}
    try:
        for dname in args.dataset:
            rows = datasets.load(dname, args.limit, args.seed)
            pool = datasets.load(dname)
            by_spk = dname == "zeroth"
            prs = pairs(rows, pool, args.seed, by_spk)
            meta["datasets"][dname] = {"pairs": len(prs), "partner": "different speaker" if by_spk else "different utterance"}
            for k, (ra, rb) in enumerate(prs):
                pid = f"{ra['id']}+{rb['id']}"
                a, b = trim(datasets.read_audio(ra)), trim(datasets.read_audio(rb))
                refs = [ra["text"], rb["text"]]
                conds = [(r, s) for s in args.sir for r in args.overlap]
                if not args.no_oracle and (dname, pid, "oracle", "-", "-") not in done:
                    t = time.perf_counter()
                    hyps = [eng.transcribe(level(a)), eng.transcribe(level(b))]
                    stt_s = time.perf_counter() - t
                    _write(w, dname, pid, ra, rb, "oracle", "-", "-", len(a) + len(b), 0.0, refs, hyps, 0.0, stt_s)
                for ratio, sir in conds:
                    mix, ta, tb = place(a, b, ratio, sir)
                    ma, mb = speech_mask(ta), speech_mask(tb)
                    truth = ma & mb
                    mix = level(mix)
                    for sname, sp in seps.items():
                        key = (dname, pid, sname, f"{ratio:g}", f"{sir:g}")
                        if key in done:
                            continue
                        t = time.perf_counter()
                        streams = sp(mix)
                        sep_s = time.perf_counter() - t
                        t = time.perf_counter()
                        hyps = [eng.transcribe(level(s)) for s in streams]
                        stt_s = time.perf_counter() - t
                        _write(w, dname, pid, ra, rb, sname, f"{ratio:g}", f"{sir:g}", len(mix),
                               truth.sum() * FRAME / SR, refs, hyps, sep_s, stt_s)
                    for sname in [x for x in args.sep if x in TURN]:
                        key = (dname, pid, sname, f"{ratio:g}", f"{sir:g}")
                        if key in done:
                            continue
                        pieces, sep_s, stt_s = turn_system(sname, mix, eng, sep_net, det)
                        _write(w, dname, pid, ra, rb, sname, f"{ratio:g}", f"{sir:g}", len(mix),
                               truth.sum() * FRAME / SR, refs, [], sep_s, stt_s, pieces=pieces)
                    if det is not None and not args.no_detect:
                        t = time.perf_counter()
                        p = det.overlap_prob(mix)
                        det_s = time.perf_counter() - t
                        fi = np.clip((det.frame_times(len(p)) * SR / FRAME).astype(int), 0, len(truth) - 1)
                        gt = truth[fi]
                        cnt = {}
                        for thr in (0.3, 0.5):
                            pr = p >= thr
                            cnt.update({f"tp{thr:g}": int((pr & gt).sum()), f"fp{thr:g}": int((pr & ~gt).sum()),
                                        f"fn{thr:g}": int((~pr & gt).sum())})
                        det_rows.append({"dataset": dname, "pair_id": pid, "overlap": f"{ratio:g}", "sir": f"{sir:g}",
                                         **cnt, "frames": len(p),
                                         "frame_s": det.SHIFT / SR, "det_s": round(det_s, 4),
                                         "dur": round(len(mix) / SR, 3)})
                fout.flush()
                print(f"\r[{dname}] pair {k + 1}/{len(prs)}", end="", flush=True)
            print()
    finally:
        fout.close()
        if det_rows:
            dp = out / "detect.csv"
            new = not dp.exists()
            with open(dp, "a", newline="", encoding="utf-8") as f:
                dw = csv.DictWriter(f, list(det_rows[0]))
                if new:
                    dw.writeheader()
                dw.writerows(det_rows)
        meta["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
        (out / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    build(out)


GATE_THR = 0.3      # P(overlap) threshold used for gating (see detection sweep in the report)
GATE_MIN_S = 0.3    # an overlap shorter than this inside a turn does not trigger separation


def turn_system(name, mix, eng, sep_net, det):
    """vad:   split the mixture into VAD turns and caption each turn (no separation).
    gated: same turns, but a turn with detected overlap is separated into two streams
           first (Conv-TasNet), so separation only runs where two people talk at once.
    Returns (time-ordered text pieces, separation+detection seconds, STT seconds)."""
    pieces, sep_s, stt_s = [], 0.0, 0.0
    t = time.perf_counter()
    po = det.overlap_prob(mix) if name == "gated" else None
    sep_s += time.perf_counter() - t
    for a, b in segments(mix):
        seg = mix[a:b]
        streams = [seg]
        if po is not None:
            f0, f1 = a // det.SHIFT, max(a // det.SHIFT + 1, (b - det.FIELD) // det.SHIFT)
            if (po[f0:f1] >= GATE_THR).sum() * det.SHIFT / SR >= GATE_MIN_S:
                t = time.perf_counter()
                streams = sep_net(seg)
                sep_s += time.perf_counter() - t
        t = time.perf_counter()
        for s in streams:
            txt = eng.transcribe(level(s))
            if txt:
                pieces.append(txt)
        stt_s += time.perf_counter() - t
    return pieces, sep_s, stt_s


def _write(w, dname, pid, ra, rb, system, ratio, sir, n, ov_s, refs, hyps, sep_s, stt_s, pieces=None):
    if pieces is not None:          # turn-level system: oracle speaker labels per turn
        _, _, hyps = assign_errors(refs, pieces)
        bag = min(textnorm.char_errors(" ".join(rr), " ".join(pieces))[0] for rr in (refs, refs[::-1]))
    else:
        bag, _ = bag_errors(refs, hyps)
    cp, length, order = cp_errors(refs, hyps)
    hp = hyps + [""] * 2
    ea, la = textnorm.char_errors(refs[0], hp[order[0]])
    eb, lb = textnorm.char_errors(refs[1], hp[order[1]])
    w.writerow({"dataset": dname, "pair_id": pid, "a_id": ra["id"], "b_id": rb["id"], "system": system,
                "overlap": ratio, "sir": sir, "dur_mix": round(n / SR, 3), "speech_overlap_s": round(ov_s, 3),
                "ref_a": refs[0], "ref_b": refs[1], "hyps": json.dumps(hyps, ensure_ascii=False),
                "cp_err": cp, "bag_err": bag, "char_len": length, "err_a": ea, "len_a": la, "err_b": eb,
                "len_b": lb, "sep_s": round(sep_s, 4), "stt_s": round(stt_s, 4),
                "n_pieces": len(pieces) if pieces is not None else len(hyps)})


def summarize(out: Path) -> list[dict]:
    with open(out / "per_pair.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    det = defaultdict(list)
    if (out / "detect.csv").exists():
        with open(out / "detect.csv", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                det[(r["dataset"], r["overlap"], r["sir"])].append(r)
    groups = defaultdict(list)
    for r in rows:
        groups[(r["dataset"], r["system"], r["overlap"], r["sir"])].append(r)
    rng = np.random.default_rng(0)
    summ = []
    for (ds, sysn, ov, sir), g in sorted(groups.items()):
        cl = np.array([int(r["char_len"]) for r in g])
        cp = np.array([int(r["cp_err"]) for r in g])
        bag = np.array([int(r["bag_err"]) for r in g])
        dur = sum(float(r["dur_mix"]) for r in g)
        lo, hi = _cer_ci(cp, cl, rng)
        row = {"dataset": ds, "system": sysn, "overlap": ov, "sir": sir, "n": len(g),
               "cpcer": round(cp.sum() / cl.sum(), 4), "cpcer_ci_low": round(lo, 4), "cpcer_ci_high": round(hi, 4),
               "bagcer": round(bag.sum() / cl.sum(), 4),
               "cer_a": round(sum(int(r["err_a"]) for r in g) / max(1, sum(int(r["len_a"]) for r in g)), 4),
               "cer_b": round(sum(int(r["err_b"]) for r in g) / max(1, sum(int(r["len_b"]) for r in g)), 4),
               "sep_rtf": round(sum(float(r["sep_s"]) for r in g) / dur, 3),
               "stt_rtf": round(sum(float(r["stt_s"]) for r in g) / dur, 3),
               "speech_overlap_s_mean": round(float(np.mean([float(r["speech_overlap_s"]) for r in g])), 2)}
        d = det.get((ds, ov, sir))
        if d and sysn == "none":   # detection does not depend on the system: report once
            fs = float(d[0]["frame_s"])
            mins = sum(float(x["dur"]) for x in d) / 60
            for thr in ("0.3", "0.5"):
                tp, fp, fn = (sum(int(x[k + thr]) for x in d) for k in ("tp", "fp", "fn"))
                row.update({f"det{thr}_precision": round(tp / max(tp + fp, 1), 3),
                            f"det{thr}_recall": round(tp / max(tp + fn, 1), 3),
                            f"det{thr}_f1": round(2 * tp / max(2 * tp + fp + fn, 1), 3),
                            f"det{thr}_false_alarm_s_per_min": round(fp * fs / mins, 2)})
            row["det_rtf"] = round(sum(float(x["det_s"]) for x in d) / (mins * 60), 4)
        summ.append(row)
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        keys = list(dict.fromkeys(k for r in summ for k in r))
        cw = csv.DictWriter(f, keys)
        cw.writeheader()
        cw.writerows(summ)
    return summ


SYS_ORDER = ["none", "convtasnet", "oracle", "vad", "gated"]


SYS_LABEL = {"none": "one caption (no split)", "vad": "VAD turns", "convtasnet": "Conv-TasNet (always)",
             "gated": "gated: separate only on overlap"}


def build(out: Path) -> None:
    summ = summarize(out)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    color = lambda s: SERIES[SYS_ORDER.index(s)] if s in SYS_ORDER else SERIES[-1]
    for ds in sorted({r["dataset"] for r in summ}):
        for sir in sorted({r["sir"] for r in summ if r["sir"] != "-"}):
            rows = [r for r in summ if r["dataset"] == ds and r["sir"] in (sir, "-")]
            ovs = sorted({r["overlap"] for r in rows if r["overlap"] != "-"}, key=float)
            if not ovs:
                continue
            fig, axes = plt.subplots(1, 2, figsize=(10, 3.9), sharey=True)
            fig.patch.set_facecolor(SURFACE)
            xs = np.arange(len(ovs))
            for ax, metric, title in ((axes[0], "cpcer", "cpCER: each speaker's own caption"),
                                      (axes[1], "bagcer", "bagCER: content heard at all")):
                _style(ax)
                for sysn in sorted({r["system"] for r in rows}, key=lambda s: SYS_ORDER.index(s) if s in SYS_ORDER else 9):
                    c = color(sysn)
                    if sysn == "oracle":
                        o = [r for r in rows if r["system"] == "oracle"][0]
                        ax.axhline(o[metric] * 100, color=c, linewidth=1.5, linestyle=(0, (4, 3)))
                        ax.text(xs[-1], o[metric] * 100, " oracle (separate recordings)", color=TEXT2, fontsize=9,
                                va="bottom", ha="right")
                        continue
                    pts = {r["overlap"]: r for r in rows if r["system"] == sysn}
                    y = [pts[o][metric] * 100 if o in pts else np.nan for o in ovs]
                    if metric == "cpcer":
                        lo = [pts[o]["cpcer_ci_low"] * 100 if o in pts else np.nan for o in ovs]
                        hi = [pts[o]["cpcer_ci_high"] * 100 if o in pts else np.nan for o in ovs]
                        ax.fill_between(xs, lo, hi, color=c, alpha=0.12, linewidth=0)
                    ax.plot(xs, y, color=c, linewidth=2, marker="o", markersize=6, markeredgecolor=SURFACE,
                            markeredgewidth=1.5, label=SYS_LABEL.get(sysn, sysn))
                ax.set_xticks(xs, [f"{float(o) * 100:.0f}%" for o in ovs])
                ax.set_xlabel("speech overlap (of the shorter utterance)", color=TEXT2, fontsize=10)
                ax.set_title(title, color=TEXT, fontsize=11, loc="left")
            axes[0].set_ylabel("CER (%)  ↓ better", color=TEXT2, fontsize=10)
            h, l = axes[0].get_legend_handles_labels()
            fig.legend(h, l, loc="upper right", frameon=False, fontsize=10, labelcolor=TEXT)
            fig.suptitle(f"Two talkers — {ds}, SIR {sir} dB, SenseVoice  (shaded: 95% CI)", color=TEXT,
                         fontsize=12, x=0.01, ha="left")
            fig.tight_layout(rect=(0, 0, 0.8, 0.93))
            p = out / f"overlap_{ds}_sir{sir}.png"
            fig.savefig(p, dpi=150, facecolor=SURFACE)
            plt.close(fig)
            print("[chart]", p)
    print("[summary]", out / "summary.csv")


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 2 and Path(sys.argv[1]).is_dir():
        build(Path(sys.argv[1]))
    else:
        main()
