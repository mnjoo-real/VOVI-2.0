"""STT model comparison on three Korean and three English test sets, for the SLP slide: accuracy and speed as separate charts.

    .venv/bin/python results/presentation_figures/scripts/fig04_stt_models.py

figure_04_stt_<lang>_<set>_<theme>         CER and latency side by side (one image)
figure_04_stt_cer_<lang>_<set>_<theme>     CER (95% CI) in clean speech and with meeting-room babble at 5 / 0 dB
figure_04_stt_speed_<lang>_<set>_<theme>   median latency per utterance (p50, CPU), clean speech
  Korean  Zeroth (read news), FLEURS (read Wikipedia), Pansori-TEDxKR (spontaneous talks)
  English FLEURS-en (read), LibriSpeech (audiobooks), AMI (spontaneous meetings)
  n = 40 per set and condition, every engine at its best decoding setting  (results/stt/multi_v1)
Two themes (_white, _dark: #212121); palette from the slide template (green / blue / slate).
Each is exported as PNG on its background, transparent PNG and SVG to
results/presentation_figures/04_sign_language_translator/stt_korean/ and stt_english/.
The first single-set charts (code ko / en: pilot_norm Zeroth, en_pilot FLEURS-en) are kept alongside.
Font: Noto Sans KR from shared_assets/fonts/ (NotoSansKR-*.otf/ttf) when present,
otherwise matplotlib's default sans.
"""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE.parent / "04_sign_language_translator"
FONTS = HERE.parent / "shared_assets" / "fonts"

# slide template palette: green, blue, slate (no engine is highlighted)
PALETTE = ["#85AD3F", "#1E69A7", "#414C59"]
THEMES = {
    # slate #414C59 is nearly invisible on #212121, so the dark theme uses a lighter slate
    "white": dict(bg="#FFFFFF", fg="#333333", grid="#EFEFEF", axis="#BFBFBF", ebar="#333333",
                  colors=PALETTE),
    "dark": dict(bg="#212121", fg="#E6E6E6", grid="#3A3A3A", axis="#808080", ebar="#E6E6E6",
                 colors=["#85AD3F", "#2F86D1", "#8C99A8"]),
}

# every engine at its best decoding setting: SenseVoice (CTC, no search to tune; language + ITN set),
# Whisper beam 5 (its reference default), Zipformer beam 4 + blank_penalty 2.0 (vovi_eval/engines.py)
KO = [("sensevoice", "SenseVoice"), ("whisper-small-b5", "Whisper-small"), ("zipformer-tuned", "Zipformer-KO")]
EN = [("sensevoice", "SenseVoice"), ("whisper-small-b5", "Whisper-small"), ("whisper-small.en-b5", "Whisper-small.en")]
CONDS = [("-", "clean", "Clean"), ("meeting", "5", "Meeting\n5 dB"), ("meeting", "0", "Meeting\n0 dB")]
# the first charts: one test set per language (Korean n = 20 with 10 / 0 dB, English n = 40 with 5 / 0 dB)
ORIGINAL = {
    "ko": dict(csv="results/stt/pilot_norm/summary.csv", dataset="zeroth", engines=KO,
               conds=[("-", "clean", "Clean"), ("meeting", "10", "Meeting\n10 dB"), ("meeting", "0", "Meeting\n0 dB")]),
    "en": dict(csv="results/stt/en_pilot/summary.csv", dataset="fleurs_en", engines=EN, conds=CONDS),
}
RUN = "results/stt/multi_v1/summary.csv"      # n = 40 per dataset and condition, same seed for every engine
# <lang>_<set>: dataset name in the run, engines, what kind of speech it is
SETS = {
    "ko_zeroth": dict(dataset="zeroth", engines=KO),          # read news
    "ko_fleurs": dict(dataset="fleurs", engines=KO),          # read Wikipedia sentences
    "ko_pansori": dict(dataset="pansori", engines=KO),        # spontaneous: TEDx talks
    "en_fleurs": dict(dataset="fleurs_en", engines=EN),       # read Wikipedia sentences
    "en_librispeech": dict(dataset="librispeech", engines=EN),  # read audiobooks
    "en_ami": dict(dataset="ami", engines=EN),                # spontaneous: meetings, headset mics
}
for spec in SETS.values():
    spec.update(csv=RUN, conds=CONDS)


def setup_font() -> str:
    """Register Noto Sans KR if its files are in shared_assets/fonts; return the family name."""
    found = sorted(FONTS.glob("NotoSansKR*.[ot]tf")) if FONTS.exists() else []
    for f in found:
        font_manager.fontManager.addfont(str(f))
    family = "Noto Sans KR" if found else "DejaVu Sans"
    plt.rcParams.update({"font.family": family, "font.weight": "normal", "axes.labelweight": "normal",
                         "axes.titleweight": "normal", "svg.fonttype": "path"})
    return family


def load(spec):
    rows = {}
    with open(ROOT / spec["csv"], encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["dataset"] == spec["dataset"] and r["denoise"] == "none":
                rows[(r["engine"], r["noise"], r["snr"])] = r
    return rows


def style(fig, ax, th, transparent):
    bg = "none" if transparent else th["bg"]
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(th["axis"])
        ax.spines[s].set_linewidth(1.5)
    ax.tick_params(colors=th["fg"], labelsize=14, width=1.5)
    ax.yaxis.grid(True, color=th["grid"], lw=1)
    ax.set_axisbelow(True)


def folder(code: str) -> Path:
    """Korean and English charts in their own folders: stt_korean/, stt_english/."""
    d = OUT / ("stt_korean" if code.startswith("ko") else "stt_english")
    d.mkdir(parents=True, exist_ok=True)
    return d


def save(fig, stem: Path, th, transparent):
    if transparent:
        fig.savefig(f"{stem}_transparent.png", dpi=250, transparent=True)
        fig.savefig(f"{stem}.svg", transparent=True)
    else:
        fig.savefig(f"{stem}.png", dpi=250, facecolor=th["bg"])
    plt.close(fig)


def draw_cer(ax, spec, th, title_pad=46):
    rows = load(spec)
    engines, conds = spec["engines"], spec["conds"]
    colors = th["colors"]
    w = 0.8 / len(engines)
    ymax = 0
    for i, (eng, label) in enumerate(engines):
        xs, ys, lo, hi = [], [], [], []
        for j, (noise, snr, _) in enumerate(conds):
            r = rows[(eng, noise, snr)]
            c = float(r["cer"]) * 100
            xs.append(j + (i - (len(engines) - 1) / 2) * w)
            ys.append(c)
            lo.append(c - float(r["cer_ci_low"]) * 100)
            hi.append(float(r["cer_ci_high"]) * 100 - c)
        ymax = max(ymax, max(y + h for y, h in zip(ys, hi)))
        ax.bar(xs, ys, w * 0.92, color=colors[i], label=label, zorder=2)
        ax.errorbar(xs, ys, yerr=[lo, hi], fmt="none", ecolor=th["ebar"], elinewidth=1.6, capsize=4, capthick=1.6, zorder=3)
        for x, y, h in zip(xs, ys, hi):
            ax.text(x, y + h + 0.6, f"{y:.1f}", ha="center", va="bottom", color=th["fg"], fontsize=13)
    ax.set_xticks(range(len(conds)), [c[2] for c in conds])
    ax.set_ylim(0, ymax * 1.1)
    ax.set_title("Character error rate (%)  ↓", color=th["fg"], fontsize=18, loc="left", pad=title_pad)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(engines), labelcolor=th["fg"],
              handlelength=1.2, borderaxespad=0.2, prop={"size": 13})


def draw_speed(ax, spec, th, title_pad=14):
    rows = load(spec)
    engines = spec["engines"]
    colors = th["colors"]
    lat = [float(rows[(e, "-", "clean")]["latency_p50_s"]) for e, _ in engines]
    xs = list(range(len(engines)))
    ax.bar(xs, lat, 0.68, color=colors[: len(engines)], zorder=2)
    for x, v in zip(xs, lat):
        ax.text(x, v + max(lat) * 0.02, f"{v:.2f} s", ha="center", va="bottom", color=th["fg"], fontsize=15)
    names = [l.split(" (")[0].replace("Whisper-", "Whisper-\n").replace("Zipformer-", "Zipformer-\n")
             for _, l in engines]
    ax.set_xticks(xs, names)
    ax.set_ylim(0, max(lat) * 1.18)
    ax.set_title("Latency per utterance, p50 (s)  ↓", color=th["fg"], fontsize=18, loc="left", pad=title_pad)


def plot(kind, code, spec, theme, transparent=False):
    """kind: "both" (CER + latency side by side, one image per language/set), "cer" or "speed"."""
    th = THEMES[theme]
    if kind == "both":
        fig, (ax, axs) = plt.subplots(1, 2, figsize=(16.5, 6.4), gridspec_kw={"width_ratios": [2.6, 1]},
                                      layout="constrained")
        fig.get_layout_engine().set(wspace=0.06)
        draw_cer(ax, spec, th)
        draw_speed(axs, spec, th, title_pad=46)      # titles on one line with the CER chart
        axes, name = (ax, axs), f"figure_04_stt_{code}_{theme}"
    else:
        fig, ax = plt.subplots(figsize=(10.5, 6) if kind == "cer" else (6, 6))
        (draw_cer if kind == "cer" else draw_speed)(ax, spec, th)
        axes, name = (ax,), f"figure_04_stt_{kind}_{code}_{theme}"
    for a in axes:
        style(fig, a, th, transparent)
    if kind != "both":
        fig.tight_layout()
    save(fig, folder(code) / name, th, transparent)


if __name__ == "__main__":
    print("font:", setup_font())
    OUT.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob("figure_04_stt_*")) + list(OUT.glob("stt_*/figure_04_stt_*")):
        old.unlink()
    sets = dict(ORIGINAL)
    if (ROOT / RUN).exists():
        done = {r["dataset"] for r in csv.DictReader(open(ROOT / RUN, encoding="utf-8"))}
        sets.update({k: v for k, v in SETS.items() if v["dataset"] in done})
    for code, spec in sets.items():
        for theme in THEMES:
            for t in (False, True):
                for kind in ("both", "cer", "speed"):
                    plot(kind, code, spec, theme, t)
    print(f"-> {OUT}")
