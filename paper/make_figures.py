"""Figures for the KSEF paper (paper/figures/*.png).

    .venv/bin/python -m paper.make_figures

All numbers are read from results/ and logs/; sign frames come from the same
dictionary, translator, grammar and player the HUD uses (a fake clock replaces
time.monotonic so the frames are reproducible).
"""
from __future__ import annotations

import csv
import io
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import resvg_py  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

for f in ("/System/Library/Fonts/Supplemental/AppleGothic.ttf",):
    font_manager.fontManager.addfont(f)
plt.rcParams.update({
    "font.family": "AppleGothic", "axes.unicode_minus": False, "font.size": 9,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#8a8984", "axes.labelcolor": "#0b0b0b", "xtick.color": "#52514e",
    "ytick.color": "#52514e", "axes.grid": True, "grid.color": "#e6e5e0", "grid.linewidth": 0.6,
    "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 300,
})
# reference categorical palette (dataviz skill), fixed order
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#6250d6"]
INK2 = "#52514e"


def read(p):
    return list(csv.DictReader(open(ROOT / p, encoding="utf-8")))


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", OUT / name)


# ---------------------------------------------------------------- 1. pipeline
def fig_pipeline():
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ax.set_xlim(0, 100)
    ax.set_ylim(-14.5, 47)
    ax.axis("off")
    W, H = 17, 11

    def box(x, y, title, sub, color, w=W, h=H):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2",
                                    fc=color + "1f", ec=color, lw=1.2))
        ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=8.2, weight="bold")
        ax.text(x + w / 2, y + h * 0.3, sub, ha="center", va="center", fontsize=6.2, color=INK2,
                linespacing=1.25)

    def arrow(pts):
        for p, q in zip(pts[:-2], pts[1:-1]):
            ax.plot([p[0], q[0]], [p[1], q[1]], color="#52514e", lw=1.0)
        ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=9, lw=1.0,
                                     color="#52514e", shrinkA=0, shrinkB=0))

    xs = [1, 21, 41, 61]
    top, mid, bot = 33, 17.5, 2
    for x, (t, s_) in zip(xs, [("마이크 (노트북)", "16 kHz 단일 채널"), ("에너지 VAD", "30 ms 프레임\n소음 바닥 +10 dB"),
                               ("음성 인식 (STT)", "ko SenseVoice\nen Whisper small.en"),
                               ("텍스트 후처리", "띄어쓰기 교정\n환각·군말 제거")]):
        box(x, top, t, s_, C[0])
    for x, (t, s_) in zip(xs, [("문장 유형 판별", "의문·부정·조건\n→ 비수지 표지"), ("글로스 변환", "사전 검색·동의어\n없으면 글자 카드"),
                               ("강도 추정", "정도 부사\n+ 목소리 운율"), ("수어 플레이어", "멈춤·경로 조정\nSVG 렌더러")]):
        box(x, mid, t, s_, C[1])
    box(xs[0], bot, "카메라", "MediaPipe FaceMesh\n최대 4명", C[2])
    box(xs[1], bot, "화자 판정", "입 열림이 큰 얼굴\n+ 목소리 (CAM++)", C[2])
    box(82, bot, "농인용 안경", "화자 방향·이름\n+ 자막\n+ 수어 아바타\n+ 진동(방향)\n(노트북 → Wi-Fi\nJPEG 화면)", C[3], w=17, h=42)
    # sign recognition lane (deaf signer -> hearing person)
    rb = -13.5
    for x, (t, s_) in zip(xs, [("안경 카메라", "청인용 ESP32-CAM\n→ Wi-Fi JPEG"),
                               ("키포인트 추적", "MediaPipe Holistic\n15 fps, 어깨 정규화"),
                               ("수어 분할", "손을 든 구간\n0.5 s 멈추면 끝"),
                               ("단어 인식", "Transformer (ONNX)\n고립 수어 KSL/ASL")]):
        box(x, rb, t, s_, C[5])
    for x in xs[:3]:
        arrow([(x + W + 0.4, rb + H / 2), (x + W + 2.6, rb + H / 2)])
    box(82, rb, "청인용 안경", "인식된 단어 표시\n(농인용 안경에도)", C[5], w=17, h=H)
    arrow([(xs[3] + W + 0.4, rb + H / 2), (81.6, rb + H / 2)])
    ax.text(xs[0], rb + H + 1.0, "농인의 수어 → 텍스트 (청인용 안경 카메라 → 노트북 → 청인용 안경)", fontsize=7.2, color=C[5], weight="bold")
    for x in xs[:3]:
        arrow([(x + W + 0.4, top + H / 2), (x + W + 2.6, top + H / 2)])
        arrow([(x + W + 0.4, mid + H / 2), (x + W + 2.6, mid + H / 2)])
    arrow([(xs[3] + W + 0.4, top + H / 2), (81.6, top + H / 2)])          # caption text -> HUD
    arrow([(xs[3] + W + 0.4, mid + H / 2), (81.6, mid + H / 2)])          # sign frames -> HUD
    arrow([(xs[1] + W + 0.4, bot + H / 2), (81.6, bot + H / 2)])          # speaker position -> HUD
    arrow([(xs[3] + W / 2, top - 0.4), (xs[3] + W / 2, top - 2), (xs[0] + W / 2, top - 2), (xs[0] + W / 2, mid + H + 0.4)])
    ax.text(xs[0], top + H + 2.2, "청인의 말 → 텍스트", fontsize=7.2, color=C[0], weight="bold")
    ax.text(xs[0], mid + H + 2.2 - 2.6, "", fontsize=7)
    ax.text(52, bot + H / 2 + 1, "화자 위치", fontsize=6.6, color=INK2, ha="center")
    ax.text(xs[0], bot + H + 1.0, "영상 → 화자", fontsize=7.2, color=C[2], weight="bold")
    ax.text(xs[1] + 1, mid + H + 0.9, "텍스트 → 수어", fontsize=7.2, color=C[1], weight="bold")
    save(fig, "fig1_pipeline.png")


# ---------------------------------------------------------------- sign frames
def _svg_png(svg: str) -> np.ndarray:
    png = bytes(resvg_py.svg_to_bytes(svg_string=svg))
    return plt.imread(io.BytesIO(png), format="png")


def _simulate(code: str, text: str, step: float = 0.04):
    """Run the HUD player on `text` with a fake clock; returns [(t, frame, token_label)]."""
    from vovi_hud.lang import PROFILES
    from vovi_hud.sign import intensity
    from vovi_hud.sign import player as PL
    from vovi_hud.sign.dictionary import SignDictionary

    prof = PROFILES[code]()
    tr = prof.make_translator(SignDictionary(prof.sign_dir).load())
    tokens = intensity.apply(text, tr.translate(text), code)
    g = prof.classify(text)
    clock = [1000.0]
    real = PL.time.monotonic
    PL.time.monotonic = lambda: clock[0]
    try:
        pl = PL.SignPlayer()
        pl.lang = code
        pl.enqueue(tokens, 1, g)
        total = sum(i.duration for i in pl.queue) / pl.speed
        out = []
        t = 0.0
        while t < total + 0.1:
            fr, tok, _ = pl.tick()
            out.append((t, fr, tok.label if tok is not None else None))
            clock[0] += step
            t += step
    finally:
        PL.time.monotonic = real
    return out, tokens, g


def _pick(seq, n_per_token=1):
    """Middle frame of each token's span (the most readable moment)."""
    spans = {}
    for i, (_, _, lab) in enumerate(seq):
        if lab is not None:
            spans.setdefault(lab, []).append(i)
    picks = []
    for lab, idx in spans.items():
        for q in np.linspace(0.35, 0.65, n_per_token):
            picks.append((lab, seq[idx[int(q * (len(idx) - 1))]][1]))
    return picks


def fig_sentences():
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer

    rows = [("en", "Where is the meeting?", "(a) ASL wh-의문문"),
            ("en", "We are not meeting today.", "(b) ASL 부정문"),
            ("ko", "회의실 어디에 있어요?", "(c) KSL 설명의문문")]
    data = []
    for code, text, title in rows:
        seq, toks, g = _simulate(code, text)
        data.append((title, text, g, _pick(seq)))
    ncol = max(len(d[3]) for d in data)
    fig, axes = plt.subplots(len(rows), ncol, figsize=(1.55 * ncol, 2.05 * len(rows)))
    r = SvgRenderer(360, 400)
    for ri, (title, text, g, picks) in enumerate(data):
        for ci in range(ncol):
            ax = axes[ri, ci]
            ax.axis("off")
            if ci < len(picks):
                lab, fr = picks[ci]
                ax.imshow(_svg_png(r.to_svg(fr, PRESETS["sketch"])))
                ax.set_title(lab, fontsize=8, pad=2)
        axes[ri, 0].text(-0.05, 1.18, f"{title}  “{text}”  →  {g.label}", transform=axes[ri, 0].transAxes,
                         fontsize=8.5, weight="bold", ha="left")
    fig.subplots_adjust(hspace=0.45, wspace=0.04)
    save(fig, "fig3_sentences.png")


def fig_nmm_gallery():
    names = [("nmm_neutral", "무표정"), ("nmm_brows_raised", "눈썹 올림\n(예/아니오 의문)"),
             ("nmm_brow_furrow_squint", "미간 찌푸림\n(ASL wh-의문)"), ("nmm_head_tilt", "고개 기울임"),
             ("nmm_puffed_cheeks", "양쪽 볼 부풀림\n(KSL 강조)"), ("nmm_oo_pursed", "OO 입모양\n(ASL 약화)")]
    fig, axes = plt.subplots(1, len(names), figsize=(7.2, 1.85))
    for ax, (n, lab) in zip(axes, names):
        svg = (ROOT / "results" / "svg" / f"{n}.svg").read_text(encoding="utf-8")
        img = _svg_png(svg)
        h, w = img.shape[:2]
        ax.imshow(img[: int(h * 0.62), int(w * 0.12): int(w * 0.88)])
        ax.set_title(lab, fontsize=7.5, pad=3)
        ax.axis("off")
    fig.subplots_adjust(wspace=0.05)
    save(fig, "fig2_nmm_channels.png")


def fig_intensity():
    from vovi_hud.lang import PROFILES
    from vovi_hud.sign import timing as T
    from vovi_hud.sign.dictionary import SignDictionary
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer
    from vovi_hud.sign import intensity as I

    p = PROFILES["en"]()
    clip = p.make_translator(SignDictionary(p.sign_dir).load()).translate("hot")[0].clip
    seg = T.segments(clip.frames)
    levels = [(0.7, "약화 (a little hot)", C[2]), (1.0, "보통 (hot)", C[0]), (1.35, "강조 (very hot)", C[1])]
    fig = plt.figure(figsize=(7.2, 3.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1], wspace=0.25)
    ax = fig.add_subplot(gs[0])
    r = SvgRenderer(360, 400)
    peaks = []
    stats = []
    for k, lab, col in levels:
        sh = T.shape(clip.frames, clip.fps, k)
        W = np.stack([f["pose"][seg.hand, :2] for f in sh.frames])
        dt = sh.stretch / clip.fps
        t = np.arange(len(W)) * dt
        y = -(W[:, 1] - W[0, 1])
        ax.plot(t, y, color=col, lw=2, label=lab)
        dur = len(sh.frames) * dt
        path = float(np.ptp(W, 0).max())
        stats.append((lab, dur, path))
        pk = int(np.argmax(y))
        peaks.append((k, lab, sh.frames[pk], pk / len(sh.frames)))
    ax.set_xlabel("시간 (s)")
    ax.set_ylabel("손목 높이 (어깨너비 단위, 시작점 기준)")
    ax.legend(loc="upper right", fontsize=7.5)
    ax.set_title("(a) ASL HOT의 주 손목 궤적", fontsize=8.5, loc="left")
    sub = gs[1].subgridspec(1, 3, wspace=0.03)
    for i, (k, lab, fr, u) in enumerate(peaks):
        a2 = fig.add_subplot(sub[i])
        fr = dict(fr)
        fx = I.face(k, 0.6, "en", onset=0.3)
        if fx:
            nm = dict(fr.get("nmm") or {})
            nm.update(fx)
            fr["nmm"] = nm
        from dataclasses import replace as _rep
        img = _svg_png(r.to_svg(fr, _rep(PRESETS["sketch"], hand=0)))
        h, w = img.shape[:2]
        a2.imshow(img[int(h * 0.12): int(h * 0.5), int(w * 0.22): int(w * 0.78)])
        a2.set_title(lab.split(" ")[0] + f"\nk={k}", fontsize=8, pad=2)
        a2.axis("off")
    fig.text(0.585, 0.86, "(b) 이동 구간의 얼굴 (손은 생략)", fontsize=8.5)
    save(fig, "fig4_intensity.png")
    return stats


# ---------------------------------------------------------------- results
def fig_stt():
    rows = read("results/stt/pilot_norm/summary.csv")
    eng = [("sensevoice", "SenseVoice-Small", C[0]), ("whisper-small", "Whisper small", C[1]),
           ("zipformer", "Zipformer (스트리밍)", C[2])]
    snr_x = {"clean": 0, "10": 1, "0": 2}
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.6), gridspec_kw={"width_ratios": [1, 1, 1.05]})
    for ai, (noise, nlab) in enumerate((("meeting", "회의실 소음"), ("cafe", "카페 소음"))):
        ax = axes[ai]
        for e, lab, col in eng:
            pts = sorted([(snr_x[r["snr"]], float(r["cer"]) * 100, float(r["cer_ci_low"]) * 100,
                           float(r["cer_ci_high"]) * 100) for r in rows
                          if r["engine"] == e and (r["noise"] in (noise, "-"))], key=lambda x: x[0])
            x, y, lo, hi = map(np.array, zip(*pts))
            ax.errorbar(x, y, yerr=[y - lo, hi - y], color=col, lw=2, marker="o", ms=4.5, capsize=2.5,
                        label=lab, mec="white", mew=0.8)
        ax.set_xticks([0, 1, 2], ["깨끗함", "10 dB", "0 dB"])
        ax.set_ylim(0, 100)
        ax.set_title(f"({'ab'[ai]}) 한국어 Zeroth, {nlab}", fontsize=8.5, loc="left")
        ax.set_ylabel("CER (%)" if ai == 0 else "")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, fontsize=7.5, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.06))
    ax = axes[2]
    for e, lab, col in eng:
        rr = [r for r in rows if r["engine"] == e and r["noise"] == "meeting" and r["snr"] == "0"][0]
        rtf = statistics.median(float(r["rtf"]) for r in rows if r["engine"] == e)
        ax.scatter(rtf, float(rr["cer"]) * 100, s=60, color=col, edgecolor="white", lw=1, zorder=3)
        ax.annotate(lab.split(" ")[0], (rtf, float(rr["cer"]) * 100), xytext=(6, -3),
                    textcoords="offset points", fontsize=7.5)
    ax.set_xlim(0, 0.6)
    ax.set_ylim(0, 100)
    ax.set_xlabel("RTF (낮을수록 빠름)")
    ax.set_ylabel("CER (%), 회의 0 dB")
    ax.set_title("(c) 정확도 대 속도", fontsize=8.5, loc="left")
    fig.tight_layout(w_pad=1.2, rect=(0, 0.06, 1, 1))
    save(fig, "fig5_stt_ko.png")


def fig_stt_en():
    rows = read("results/stt/en_pilot/summary.csv")
    eng = [("sensevoice", "SenseVoice-Small", C[0]), ("whisper-small", "Whisper small", C[1]),
           ("whisper-small.en", "Whisper small.en", C[5])]
    snr_x = {"clean": 0, "5": 1, "0": 2}
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.5), sharey=True)
    for ai, (ds, dl) in enumerate((("fleurs_en", "FLEURS-en"), ("librispeech", "LibriSpeech test-clean"))):
        ax = axes[ai]
        for e, lab, col in eng:
            pts = sorted([(snr_x[r["snr"]], float(r["wer"]) * 100, float(r["wer_ci_low"]) * 100,
                           float(r["wer_ci_high"]) * 100) for r in rows if r["engine"] == e and r["dataset"] == ds],
                         key=lambda x: x[0])
            x, y, lo, hi = map(np.array, zip(*pts))
            ax.errorbar(x + (eng.index((e, lab, col)) - 1) * 0.06, y, yerr=[y - lo, hi - y], color=col, lw=2,
                        marker="o", ms=4.5, capsize=2.5, label=lab, mec="white", mew=0.8)
        ax.set_xticks([0, 1, 2], ["깨끗함", "회의 5 dB", "회의 0 dB"])
        ax.set_title(f"({'ab'[ai]}) 영어 {dl}", fontsize=8.5, loc="left")
    axes[0].set_ylabel("WER (%)")
    axes[0].legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    save(fig, "fig6_stt_en.png")


def fig_denoise():
    rows = read("results/stt/blend_v1/summary.csv")
    systems = [("none", "제거 안 함", C[0]), ("gtcrn", "GTCRN", C[1]), ("dpdfnet2", "DPDFNet2", C[3]),
               ("gtcrn@0.3", "GTCRN 30% + 원음 70%", C[2]), ("dpdfnet2@0.3", "DPDFNet2 30% + 원음 70%", C[4])]
    conds = [("zeroth", "meeting"), ("zeroth", "cafe"), ("fleurs", "meeting"), ("fleurs", "cafe")]
    clab = ["Zeroth\n회의 0 dB", "Zeroth\n카페 0 dB", "FLEURS\n회의 0 dB", "FLEURS\n카페 0 dB"]
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    w = 0.16
    for si, (s, lab, col) in enumerate(systems):
        ys, lo, hi = [], [], []
        for ds, nz in conds:
            r = [r for r in rows if r["dataset"] == ds and r["denoise"] == s and r["noise"] == nz and r["snr"] == "0"][0]
            ys.append(float(r["cer"]) * 100)
            lo.append(float(r["cer_ci_low"]) * 100)
            hi.append(float(r["cer_ci_high"]) * 100)
        x = np.arange(len(conds)) + (si - 2) * (w + 0.012)
        ys, lo, hi = map(np.array, (ys, lo, hi))
        ax.bar(x, ys, w, color=col, label=lab, edgecolor="white", lw=0.8)
        ax.errorbar(x, ys, yerr=[ys - lo, hi - ys], fmt="none", ecolor="#52514e", lw=0.8, capsize=1.8)
    ax.set_xticks(np.arange(len(conds)), clab)
    ax.set_ylabel("CER (%)  SenseVoice")
    ax.grid(axis="x", visible=False)
    ax.legend(fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.25))
    save(fig, "fig7_denoise.png")


def fig_overlap():
    rows = read("results/overlap/ovl_v1/summary.csv")
    systems = [("none", "분리 없음 (자막 1줄)", C[5]), ("vad", "쉼 기준 턴 분할", C[3]),
               ("convtasnet", "Conv-TasNet 항상 분리", C[1]), ("gated", "겹칠 때만 분리 (gated)", C[0])]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), sharey=True)
    for ai, (ds, dl) in enumerate((("zeroth", "Zeroth (한국어)"), ("fleurs", "FLEURS (한국어)"))):
        ax = axes[ai]
        for s, lab, col in systems:
            pts = sorted([(float(r["overlap"]) * 100, float(r["cpcer"]) * 100) for r in rows
                          if r["dataset"] == ds and r["system"] == s])
            x, y = zip(*pts)
            ax.plot(x, y, color=col, lw=2, marker="o", ms=4.5, mec="white", mew=0.8, label=lab)
        orc = [r for r in rows if r["dataset"] == ds and r["system"] == "oracle"][0]
        ax.axhline(float(orc["cpcer"]) * 100, color="#8a8984", lw=1, ls="--")
        ax.text(100, float(orc["cpcer"]) * 100 + 2, "따로 녹음(상한)", fontsize=6.8, color=INK2, ha="right")
        ax.set_xticks([0, 25, 50, 100])
        ax.set_xlabel("겹침 비율 (%)")
        ax.set_title(f"({'ab'[ai]}) {dl}, SIR 0 dB, n=40쌍", fontsize=8.5, loc="left")
    axes[0].set_ylabel("화자별 cpCER (%)")
    axes[0].set_ylim(0, 100)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, fontsize=7.5, ncol=4, loc="lower center", bbox_to_anchor=(0.5, -0.05))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, "fig8_overlap.png")


def fig_latency():
    rows = []
    for f in ("logs/latency_20261117_233541.csv", "logs/latency_20261117_233848.csv"):
        rows += read(f)
    txt = [float(r["speech_end_to_text_s"]) for r in rows]
    sgn = [float(r["speech_end_to_sign_s"]) for r in rows if r["speech_end_to_sign_s"]]
    fig, ax = plt.subplots(figsize=(7.2, 1.9))
    rng = np.random.default_rng(1)
    for i, (vals, lab, col) in enumerate(((txt, "발화 종료 → 자막", C[0]), (sgn, "발화 종료 → 수어 시작", C[1]))):
        y = i + rng.uniform(-0.12, 0.12, len(vals))
        ax.scatter(vals, y, s=22, color=col, edgecolor="white", lw=0.6, zorder=3)
        m = statistics.median(vals)
        ax.plot([m, m], [i - 0.28, i + 0.28], color="#0b0b0b", lw=1.6)
        ax.text(m, i + 0.33, f"중앙값 {m:.2f} s (n={len(vals)})", fontsize=7.5, ha="center")
    ax.set_yticks([0, 1], ["발화 종료 → 자막", "발화 종료 → 수어 시작"])
    ax.set_xscale("log")
    ax.set_xticks([0.2, 0.5, 1, 2, 5, 10], ["0.2", "0.5", "1", "2", "5", "10"])
    ax.set_xlabel("지연 (s, 로그 척도)")
    ax.set_ylim(-0.5, 1.6)
    ax.grid(axis="y", visible=False)
    save(fig, "fig9_latency.png")
    return statistics.median(txt), statistics.median(sgn), len(txt), len(sgn), max(sgn)


# ---------------------------------------------------------------- 10. sign recognition
def _wilson(p, n, z=1.96):
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def fig_recog():
    runs = read("models/recog/summary.csv")
    import json
    n_test = {int(r["signs"]): json.load(open(ROOT / "models/recog" / r["run"] / "metrics.json"))["videos"]["test"]
              for r in runs if r["jitter_aug"] == "False"}
    vp = read("results/recog_viewpoint/summary.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw={"width_ratios": [1.0, 1.2]})
    for face, col, lab in ((False, C[0], "손·몸 (얼굴 제외)"), (True, C[1], "손·몸 + 얼굴 표정")):
        rr = sorted([r for r in runs if (r["face"] == "True") == face and r["jitter_aug"] == "False"
                     and r["stabilize"] == "False"], key=lambda r: int(r["signs"]))
        x = [int(r["signs"]) for r in rr]
        t1 = [float(r["test_top1"]) for r in rr]
        ci = [_wilson(p, n_test[s]) for p, s in zip(t1, x)]
        a.errorbar(x, [100 * p for p in t1], yerr=[[100 * (p - l) for p, (l, _) in zip(t1, ci)],
                                                    [100 * (u - p) for p, (_, u) in zip(t1, ci)]],
                   fmt="o-", color=col, ms=4, lw=1.4, capsize=2.5, label=lab + " top-1")
        a.plot(x, [100 * float(r["test_top5"]) for r in rr], "o:", color=col, ms=3, lw=1, alpha=.7)
        for xi, p, (l, u) in zip(x, t1, ci):
            a.text(xi * 1.08, 100 * p + (0.7 if not face else -0.9), f"{100 * p:.1f}", fontsize=6.4, ha="left",
                   va="bottom" if not face else "top", color=col)
    a.set_xscale("log")
    a.set_xticks([100, 300, 800, 2731], ["100", "300", "800", "2,731"])
    a.minorticks_off()
    a.set_xlim(80, 4200)
    a.set_xlabel("어휘 수 (단어)")
    a.set_ylabel("처음 보는 수어자 정확도 (%)")
    a.set_ylim(60, 100)
    a.legend(fontsize=6.6, loc="lower left")
    a.text(3900, 97.5, "점선: top-5", fontsize=6.5, color=INK2, ha="right")
    a.set_title("(a) 어휘 수와 얼굴 채널 (ASL Citizen)", fontsize=8.5, loc="left")

    names = {"original": "원본", "low320": "320 px+JPEG", "far": "0.6배 거리", "low320_far": "저해상도+거리",
             "jitter": "머리 흔들림", "yaw15": "옆 15°", "yaw30": "옆 30°", "low320_far_jitter": "저해상도+거리+흔들림"}
    y = np.arange(len(vp))[::-1]
    t1 = np.array([float(r["top1"]) for r in vp])
    lo = np.array([float(r["top1_ci95"].split("-")[0]) for r in vp])
    hi = np.array([float(r["top1_ci95"].split("-")[1]) for r in vp])
    cols = [C[0] if r["condition"] == "original" else (C[2] if float(r["top1_drop_pts"]) < 10 else C[1]) for r in vp]
    b.barh(y, 100 * t1, color=cols, height=0.62)
    b.errorbar(100 * t1, y, xerr=[100 * (t1 - lo), 100 * (hi - t1)], fmt="none", ecolor="#0b0b0b", lw=0.8, capsize=2)
    for yi, p, h in zip(y, t1, hi):
        b.text(100 * h + 1.2, yi, f"{100 * p:.1f}", va="center", fontsize=7)
    b.set_yticks(y, [names[r["condition"]] for r in vp], fontsize=7.5)
    b.set_xlim(0, 100)
    b.set_xlabel("top-1 정확도 (%, 오차 막대: 95% Wilson 구간)")
    b.grid(axis="y", visible=False)
    b.set_title(f"(b) 청인 안경 카메라 시점 시뮬레이션 (500단어, n={vp[0]['videos']})", fontsize=8.5, loc="left")
    fig.tight_layout(w_pad=1.5)
    save(fig, "fig10_recog.png")


# ---------------------------------------------------------------- 11. glasses hardware
def fig_glasses():
    from PIL import Image
    G = ROOT / "hardware" / "glasses"

    def crop(p, box=None):
        """-> (image array, (x0, y0) offset of the crop in the original)"""
        im = Image.open(p).convert("RGB")
        if box is None:                          # trim the flat background
            arr = np.asarray(im).astype(int)
            m = np.abs(arr - arr[0, 0]).sum(2) > 18
            ys, xs = np.where(m)
            pad = 14
            box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0),
                   min(xs.max() + pad, im.width), min(ys.max() + pad, im.height))
        return np.asarray(im.crop(box)), box[:2]

    panels = [
        (crop(G / "cad/preview_top.png"), "(a) 광로: 위에서 본 단면 (빨간 선 = 중심 광선)"),
        (crop(G / "cad/preview_iso.png"), "(b) 한쪽 눈 모듈 (뚜껑을 뗀 모습)"),
        (crop(G / "cad/preview_wear_binocular.png"), "(c) 양쪽 눈 안경 (모듈 2개 + 안경테)"),
        (crop(G / "display_128_vs_240.png", (0, 0, 980, 490)), "(d) 안경 화면: 128×128 (왼쪽) / 240×240 (오른쪽)"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 5.0))
    for ax, ((img, _), t) in zip(axes.flat, panels):
        ax.imshow(img)
        ax.axis("off")
        ax.set_title(t, fontsize=8, loc="left", pad=4)
    ax = axes[0, 0]
    (x0, y0) = panels[0][0][1]
    # label positions in the original 1100 x 800 render (hardware/glasses/cad/preview_top.png)
    for (px, py), lab in (((372, 560), "LCD"), ((800, 540), "45° 거울"), ((600, 430), "렌즈"),
                          ((800, 170), "하프 미러"), ((525, 213), "눈")):
        ax.text(px - x0, py - y0, lab, fontsize=7, color="#0b0b0b", ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=.9))
    fig.subplots_adjust(wspace=0.05, hspace=0.12)
    save(fig, "fig11_glasses.png")

# ---------------------------------------------------------------- 12. KSL accuracy vs training signers
def fig_ksl():
    import json
    runs = read("models/recog/summary_ksl.csv")
    fig, ax = plt.subplots(figsize=(4.6, 2.9))
    for k, (signs, col) in enumerate(((300, C[0]), (880, C[2]), (2771, C[5]))):
        rr = sorted([r for r in runs if int(r["signs"]) == signs], key=lambda r: int(r["signers"]))
        x = np.array([int(r["signers"]) for r in rr])
        n = json.load(open(ROOT / "models/recog" / f"ksl{signs}_s16" / "metrics.json"))["videos"]["test"]
        t1 = np.array([float(r["test_top1"]) for r in rr])
        ci = np.array([_wilson(p, n) for p in t1])
        xo = x * (1 + 0.035 * (k - 1))                       # small offset so the error bars do not overlap
        ax.errorbar(xo, 100 * t1, yerr=[100 * (t1 - ci[:, 0]), 100 * (ci[:, 1] - t1)], fmt="o-", color=col, ms=4,
                    lw=1.4, capsize=2.5, label=f"{signs:,}단어 (n={n}): {100 * t1[0]:.1f} → {100 * t1[-1]:.1f}%")
        ax.plot(xo, [100 * float(r["test_top5"]) for r in rr], "o:", color=col, ms=3, lw=1, alpha=.7)
    ax.set_xscale("log")
    ax.set_xticks([1, 4, 8, 16], ["1", "4", "8", "16"])
    ax.minorticks_off()
    ax.set_xlim(0.8, 19)
    ax.set_ylim(15, 62)
    ax.set_xlabel("학습에 쓴 AI-Hub 수어자 수 (명)")
    ax.set_ylabel("처음 보는 수어자 정확도 (%)")
    ax.legend(fontsize=6.6, loc="lower right")
    ax.text(0.85, 60, "점선: top-5 · 오차 막대: 95% Wilson 구간", fontsize=6.5, color=INK2, va="top")
    save(fig, "fig12_ksl.png")


# ---------------------------------------------------------------- 13. 11/28 prototype + haptics
def fig_proto():
    from PIL import Image
    G = ROOT / "hardware" / "glasses"

    def trim(p):
        im = Image.open(p).convert("RGB")
        arr = np.asarray(im).astype(int)
        m = np.abs(arr - arr[0, 0]).sum(2) > 18
        ys, xs = np.where(m)
        pad = 12
        return np.asarray(im.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0),
                                   min(xs.max() + pad, im.width), min(ys.max() + pad, im.height))))

    fig = plt.figure(figsize=(7.4, 2.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.1, 0.95, 1.05], wspace=0.32)
    a = fig.add_subplot(gs[0])
    a.imshow(trim(G / "cad/preview_onepiece_120_iso.png"))
    a.axis("off")
    a.set_title("(a) 시제품: 보안경 + LCD 12 cm", fontsize=7.6, loc="left")
    b = fig.add_subplot(gs[1])
    b.imshow(trim(G / "drawings/mic_motor_layout.png"))
    b.axis("off")
    b.set_title("(b) 마이크 4 · 진동 모터 2", fontsize=7.6, loc="left")
    c = fig.add_subplot(gs[2])
    th = np.linspace(-180, 180, 721)
    bb = (1 + np.sin(np.radians(th))) / 2
    back = np.abs(th) > 90
    for lo, hi in ((-180, -90), (90, 180)):
        c.axvspan(lo, hi, color="#f3e3da", lw=0)
    c.plot(th, np.sqrt(bb), color=C[2], lw=1.6, label="오른쪽 √b")
    c.plot(th, np.sqrt(1 - bb), color=C[0], lw=1.6, label="왼쪽 √(1-b)")
    c.text(-135, 1.07, "뒤: 2번", fontsize=6.2, ha="center", color=C[1])
    c.text(135, 1.07, "뒤: 2번", fontsize=6.2, ha="center", color=C[1])
    c.text(0, 1.07, "앞: 1번", fontsize=6.2, ha="center", color=INK2)
    c.set_xticks([-180, -90, 0, 90, 180], ["-180°\n뒤", "-90°\n왼쪽", "0°\n정면", "90°\n오른쪽", "180°\n뒤"],
                 fontsize=6.2)
    c.set_ylim(0, 1.15)
    c.set_xlim(-180, 180)
    c.set_ylabel("명령 세기", fontsize=7.2)
    c.tick_params(axis="y", labelsize=6.8)
    c.legend(fontsize=6.4, loc="lower center", bbox_to_anchor=(0.5, -0.02))
    c.set_title("(c) 방향 → 진동 세기", fontsize=7.6, loc="left")
    save(fig, "fig13_proto.png")


# ---------------------------------------------------------------- 14/15. renderer features, SRP-PHAT (from presentation/assets)
def fig_renderer():
    """Stack the deck images made by presentation.make_assets (same renderer as the HUD)."""
    from PIL import Image
    A = ROOT / "presentation" / "assets"
    top = Image.open(A / "channel_levels.png").convert("RGB")
    b1 = Image.open(A / "nmm_wh_ksl_vs_asl.png").convert("RGB")
    b2 = Image.open(A / "motion_off_on_ksl.png").convert("RGB")
    W = top.width
    h = int(b1.height * (W / 2) / b1.width)
    b1 = b1.resize((W // 2, h))
    b2 = b2.resize((W - W // 2, int(b2.height * (W - W // 2) / b2.width)))
    hb = max(b1.height, b2.height)
    out = Image.new("RGB", (W, top.height + hb), "#10141C")
    out.paste(top, (0, 0))
    out.paste(b1, (0, top.height))
    out.paste(b2, (W // 2, top.height))
    from PIL import ImageDraw, ImageFont
    d = ImageDraw.Draw(out)
    f = ImageFont.truetype("/System/Library/Fonts/Supplemental/AppleGothic.ttf", 48)
    for xy, t in (((20, 14), "(a)"), ((20, top.height + 14), "(b)"), ((W // 2 + 20, top.height + 14), "(c)")):
        d.text(xy, t, font=f, fill="#53E4C5")
    out.save(OUT / "fig14_renderer.png")
    print("wrote", OUT / "fig14_renderer.png")


def fig_srp():
    from PIL import Image
    Image.open(ROOT / "presentation" / "assets" / "srp_phat_simulation.png").convert("RGB").save(OUT / "fig15_srp.png")
    print("wrote", OUT / "fig15_srp.png")


if __name__ == "__main__":
    import sys
    only = set(sys.argv[1:])
    for name, fn in [("pipeline", fig_pipeline), ("nmm", fig_nmm_gallery), ("sentences", fig_sentences),
                     ("intensity", fig_intensity), ("stt", fig_stt), ("stt_en", fig_stt_en),
                     ("denoise", fig_denoise), ("overlap", fig_overlap), ("latency", fig_latency),
                     ("recog", fig_recog), ("glasses", fig_glasses), ("ksl", fig_ksl), ("proto", fig_proto),
                     ("renderer", fig_renderer), ("srp", fig_srp)]:
        if not only or name in only:
            res = fn()
            if res is not None:
                print(name, res)
