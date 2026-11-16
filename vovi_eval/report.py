"""Summaries and charts for a benchmark run.

    python -m vovi_eval.report results/stt/<name>

CER is corpus-level (total character edits / total reference characters), with a
95% bootstrap confidence interval over utterances (1000 resamples, fixed seed).
The headline metric ("err") is CER for Korean sets and WER for English sets
(datasets.LANG): Korean spacing is unreliable, English words are the natural unit.
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from .datasets import LANG

# Fixed categorical order (reference palette, light mode). Colour follows the
# engine name, never its rank, so the same engine keeps its colour across charts.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
ENGINE_ORDER = ["whisper-small", "sensevoice", "zipformer", "whisper-large-v3-turbo", "whisper-base",
                "whisper-medium", "whisper-small.en", "whisper-tiny"]
TEXT, TEXT2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def engine_color(name: str, seen: list[str]) -> str:
    base = name.split(":")[0]
    if base in ENGINE_ORDER:
        return SERIES[ENGINE_ORDER.index(base) % len(SERIES)]
    if base not in seen:
        seen.append(base)
    return SERIES[(len(ENGINE_ORDER) + seen.index(base)) % len(SERIES)]


def _cer_ci(err: np.ndarray, length: np.ndarray, rng) -> tuple[float, float]:
    n = len(err)
    if n < 2:
        return float("nan"), float("nan")
    idx = rng.integers(0, n, (1000, n))
    boots = err[idx].sum(1) / np.maximum(length[idx].sum(1), 1)
    return float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def summarize(rows: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for r in rows:
        groups[(r["dataset"], r["engine"], r["denoise"], r["noise"], r["snr"])].append(r)
    rng = np.random.default_rng(0)
    out = []
    for (ds, eng, dn, nz, snr), g in sorted(groups.items()):
        ce = np.array([int(r["char_err"]) for r in g])
        cl = np.array([int(r["char_len"]) for r in g])
        nd = np.array([r["has_digit"] == "0" for r in g])
        we = sum(int(r["word_err"]) for r in g)
        wl = sum(int(r["word_len"]) for r in g)
        dur = np.array([float(r["duration"]) for r in g])
        stt = np.array([float(r["stt_s"]) for r in g])
        dns = np.array([float(r.get("denoise_s") or 0) for r in g])
        lo, hi = _cer_ci(ce, cl, rng)
        wea = np.array([int(r["word_err"]) for r in g])
        wla = np.array([int(r["word_len"]) for r in g])
        wlo, whi = _cer_ci(wea, wla, rng)
        en = LANG.get(ds, "ko") == "en"
        ea, la = (wea, wla) if en else (ce, cl)
        out.append({
            "dataset": ds, "engine": eng, "denoise": dn, "noise": nz, "snr": snr, "n": len(g),
            "cer": round(ce.sum() / max(cl.sum(), 1), 4), "cer_ci_low": round(lo, 4), "cer_ci_high": round(hi, 4),
            "cer_no_digit": round(ce[nd].sum() / max(cl[nd].sum(), 1), 4), "n_no_digit": int(nd.sum()),
            "wer": round(we / max(wl, 1), 4),
            "rtf": round(stt.sum() / dur.sum(), 3),
            "denoise_rtf": round(dns.sum() / dur.sum(), 3),
            "total_rtf": round((stt.sum() + dns.sum()) / dur.sum(), 3),
            "latency_p50_s": round(float(np.median(stt)), 3), "latency_p95_s": round(float(np.percentile(stt, 95)), 3),
            "audio_s_mean": round(float(dur.mean()), 2),
            "wer_ci_low": round(wlo, 4), "wer_ci_high": round(whi, 4),
            "metric": "WER" if en else "CER",
            "err": round(ea.sum() / max(la.sum(), 1), 4),
            "err_ci_low": round(wlo if en else lo, 4), "err_ci_high": round(whi if en else hi, 4),
            "err_no_digit": round(ea[nd].sum() / max(la[nd].sum(), 1), 4),
        })
    return out


def _style(ax):
    ax.set_facecolor(SURFACE)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=TEXT2, labelsize=10)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _snr_key(s):
    return 1e9 if s == "clean" else float(s)


def plot(summary: list[dict], out: Path) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    files = []
    seen: list[str] = []
    by = defaultdict(list)
    for s in summary:
        by[(s["dataset"], s["denoise"])].append(s)
    for (ds, dn), rows in by.items():
        noises = sorted({r["noise"] for r in rows if r["noise"] != "-"})
        engines_ = sorted({r["engine"] for r in rows}, key=lambda e: (ENGINE_ORDER.index(e.split(":")[0])
                                                                     if e.split(":")[0] in ENGINE_ORDER else 99, e))
        if not noises:
            continue
        fig, axes = plt.subplots(1, len(noises), figsize=(max(4.6 * len(noises), 8.0), 3.8), sharey=True, squeeze=False)
        fig.patch.set_facecolor(SURFACE)
        for ax, nz in zip(axes[0], noises):
            _style(ax)
            snrs = sorted({r["snr"] for r in rows if r["noise"] in (nz, "-")}, key=_snr_key, reverse=True)
            xs = np.arange(len(snrs))
            for eng in engines_:
                pts = {r["snr"]: r for r in rows if r["engine"] == eng and r["noise"] in (nz, "-")}
                y = [pts[s]["err"] * 100 if s in pts else np.nan for s in snrs]
                lo = [pts[s]["err_ci_low"] * 100 if s in pts else np.nan for s in snrs]
                hi = [pts[s]["err_ci_high"] * 100 if s in pts else np.nan for s in snrs]
                c = engine_color(eng, seen)
                ax.fill_between(xs, lo, hi, color=c, alpha=0.12, linewidth=0)
                ax.plot(xs, y, color=c, linewidth=2, marker="o", markersize=6,
                        markeredgecolor=SURFACE, markeredgewidth=1.5, label=eng)
            ax.set_xticks(xs, [("clean" if s == "clean" else f"{s} dB") for s in snrs])
            ax.set_title(f"noise: {nz}", color=TEXT, fontsize=11, loc="left")
            ax.set_xlabel("SNR", color=TEXT2, fontsize=10)
        axes[0][0].set_ylabel(f"{rows[0]['metric']} (%)  ↓ better", color=TEXT2, fontsize=10)
        axes[0][0].set_ylim(bottom=0)
        handles, labels = axes[0][0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="upper right", frameon=False, fontsize=10, labelcolor=TEXT)
        fig.suptitle(f"STT {rows[0]['metric']} vs noise — {ds}, denoise={dn}  (shaded: 95% CI)", color=TEXT, fontsize=12, x=0.01, ha="left")
        fig.tight_layout(rect=(0, 0, 0.86, 0.94))
        p = out / f"cer_vs_snr_{ds}_{dn}.png"
        fig.savefig(p, dpi=160)
        plt.close(fig)
        files.append(p)

    # denoiser comparison: one chart per (dataset, engine), one line per denoiser
    # a blend "<base>@<a>" keeps its base denoiser's colour; the weight is the line style
    DENOISE_ORDER = ["none", "spectral", "gtcrn", "dpdfnet2", "dpdfnet8"]
    _base = lambda d: d.split("@")[0]
    dn_color = lambda d: SERIES[DENOISE_ORDER.index(_base(d)) % len(SERIES)] if _base(d) in DENOISE_ORDER else SERIES[-1]
    _alpha = lambda d: float(d.split("@")[1]) if "@" in d else 1.0
    dn_dash = lambda d: "-" if _alpha(d) >= 1 else ((0, (1, 2)) if _alpha(d) < 0.5 else (0, (5, 2)))
    _dn_key = lambda d: ((DENOISE_ORDER.index(_base(d)) if _base(d) in DENOISE_ORDER else 99), -_alpha(d))
    by2 = defaultdict(list)
    for s in summary:
        by2[(s["dataset"], s["engine"])].append(s)
    for (ds, eng), rows in by2.items():
        dens = sorted({r["denoise"] for r in rows}, key=_dn_key)
        noises = sorted({r["noise"] for r in rows if r["noise"] != "-"})
        if len(dens) < 2 or not noises:
            continue
        fig, axes = plt.subplots(1, len(noises), figsize=(max(4.6 * len(noises), 8.0), 3.8), sharey=True, squeeze=False)
        fig.patch.set_facecolor(SURFACE)
        for ax, nz in zip(axes[0], noises):
            _style(ax)
            snrs = sorted({r["snr"] for r in rows if r["noise"] in (nz, "-")}, key=_snr_key, reverse=True)
            xs = np.arange(len(snrs))
            for dn in dens:
                pts = {r["snr"]: r for r in rows if r["denoise"] == dn and r["noise"] in (nz, "-")}
                y = [pts[s]["err"] * 100 if s in pts else np.nan for s in snrs]
                lo = [pts[s]["err_ci_low"] * 100 if s in pts else np.nan for s in snrs]
                hi = [pts[s]["err_ci_high"] * 100 if s in pts else np.nan for s in snrs]
                c = dn_color(dn)
                if "@" not in dn:   # CI bands only for the full-strength series, blends would hide them
                    ax.fill_between(xs, lo, hi, color=c, alpha=0.10, linewidth=0)
                ax.plot(xs, y, color=c, linewidth=2, linestyle=dn_dash(dn), marker="o", markersize=6, markeredgecolor=SURFACE,
                        markeredgewidth=1.5, label=dn)
            ax.set_xticks(xs, [("clean" if s == "clean" else f"{s} dB") for s in snrs])
            ax.set_title(f"noise: {nz}", color=TEXT, fontsize=11, loc="left")
            ax.set_xlabel("SNR", color=TEXT2, fontsize=10)
        axes[0][0].set_ylabel(f"{rows[0]['metric']} (%)  ↓ better", color=TEXT2, fontsize=10)
        axes[0][0].set_ylim(bottom=0)
        handles, labels = axes[0][0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="upper right", frameon=False, fontsize=10, labelcolor=TEXT, title="denoise")
        fig.suptitle(f"Denoising front-end vs STT {rows[0]['metric']} — {ds}, {eng}  (shaded: 95% CI)", color=TEXT, fontsize=12,
                     x=0.01, ha="left")
        fig.tight_layout(rect=(0, 0, 0.86, 0.94))
        p = out / f"denoise_{ds}_{eng}.png"
        fig.savefig(p, dpi=160)
        plt.close(fig)
        files.append(p)

    # accuracy vs speed on clean audio
    clean = [s for s in summary if s["snr"] == "clean" and s["denoise"] == "none"]
    for ds in sorted({s["dataset"] for s in clean}):
        rows = [s for s in clean if s["dataset"] == ds]
        fig, ax = plt.subplots(figsize=(5.6, 4.0))
        fig.patch.set_facecolor(SURFACE)
        _style(ax)
        for r in rows:
            c = engine_color(r["engine"], seen)
            ax.errorbar(r["rtf"], r["err"] * 100, yerr=[[100 * (r["err"] - r["err_ci_low"])], [100 * (r["err_ci_high"] - r["err"])]],
                        fmt="o", color=c, markersize=8, markeredgecolor=SURFACE, markeredgewidth=2, elinewidth=1.5, capsize=0)
            ax.annotate(r["engine"], (r["rtf"], r["err"] * 100), textcoords="offset points", xytext=(8, 4),
                        fontsize=10, color=TEXT)
        ax.axvline(1.0, color=TEXT2, linewidth=1, linestyle=(0, (4, 3)))
        ax.text(1.0, ax.get_ylim()[1], " real-time limit (RTF=1)", color=TEXT2, fontsize=9, va="top")
        ax.set_xlabel("RTF on this CPU  ← faster", color=TEXT2, fontsize=10)
        ax.set_ylabel(f"{rows[0]['metric']} (%)  ↓ better", color=TEXT2, fontsize=10)
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
        ax.set_title(f"Accuracy vs speed — {ds}, clean", color=TEXT, fontsize=12, loc="left")
        fig.tight_layout()
        p = out / f"accuracy_vs_speed_{ds}.png"
        fig.savefig(p, dpi=160)
        plt.close(fig)
        files.append(p)
    return files


def build(out: Path) -> None:
    with open(out / "per_utt.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        print("no rows yet")
        return
    summary = summarize(rows)
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    files = plot(summary, out)
    print(f"[report] {out / 'summary.csv'}")
    hdr = f"{'dataset':8} {'engine':24} {'denoise':8} {'noise':8} {'snr':>5} {'n':>4} {'err%':>6} {'95% CI':>13} {'noDigit':>7} {'RTF':>5}"
    print(hdr)
    for s in summary:
        print(f"{s['dataset']:8} {s['engine']:24} {s['denoise']:8} {s['noise']:8} {s['snr']:>5} {s['n']:>4} "
              f"{100 * s['err']:6.1f} {100 * s['err_ci_low']:6.1f}-{100 * s['err_ci_high']:<6.1f} "
              f"{100 * s['err_no_digit']:7.1f} {s['rtf']:5.2f} {s['metric']}")
    for p in files:
        print(f"[chart] {p}")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
