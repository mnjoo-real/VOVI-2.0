"""English research figures (figures/*.png), used by the README.

    .venv/bin/python -m figures.make_figures

All numbers are read from results/ and logs/; sign frames come from the same
dictionary, translator, grammar and player the HUD uses (a fake clock replaces
time.monotonic so the frames are reproducible).
"""
from __future__ import annotations

import csv
import io
import re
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
OUT = ROOT / "figures"
OUT.mkdir(parents=True, exist_ok=True)



def _fonts() -> str:
    """Apple SD Gothic Neo has real SemiBold / Bold faces (AppleGothic has one thin weight), so the
    text stays readable when the paper is printed. The faces are copied out of the system .ttc into
    a temp folder once (not into the repo); AppleGothic is the fallback."""
    import tempfile
    ttc = Path("/System/Library/Fonts/AppleSDGothicNeo.ttc")
    try:
        from fontTools.ttLib import TTCollection
        cache = Path(tempfile.gettempdir()) / "vovi_fonts"
        cache.mkdir(exist_ok=True)
        col = None
        for i, name in ((0, "Regular"), (2, "Medium"), (4, "SemiBold"), (6, "Bold"), (14, "ExtraBold")):
            f = cache / f"AppleSDGothicNeo-{name}.otf"
            if not f.exists():
                col = col or TTCollection(str(ttc))
                col.fonts[i].save(str(f))
            font_manager.fontManager.addfont(str(f))
        return "Apple SD Gothic Neo"
    except Exception as e:                                   # noqa: BLE001
        print("font fallback (AppleGothic):", e)
        font_manager.fontManager.addfont("/System/Library/Fonts/Supplemental/AppleGothic.ttf")
        return "AppleGothic"


FONT = _fonts()
plt.rcParams.update({
    "font.family": FONT, "font.weight": "semibold", "axes.titleweight": "bold", "axes.labelweight": "semibold",
    "axes.unicode_minus": False, "font.size": 9,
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
def _base_frame(code="ko", text="회의실 어디에 있어요?", k=1):
    seq, _, _ = _simulate(code, text)
    return _pick(seq)[k][1]


def _neon_screen(fr, S=240):
    """What the deaf glasses' LCD shows (vovi_hud.app.render_lcd_avatar): the neon-line avatar alone,
    centred, on black (black = the unlit screen)."""
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer
    r = SvgRenderer(360, 400)
    r.neon = "line"
    img = _svg_png(r.to_svg(fr, PRESETS["sketch"]), light=False)[..., :3]
    x0, y0, x1, y1 = 20, 55, 340, 385                         # app.App.LCD_CROP
    img = img[y0:y1, x0:x1]
    out = np.zeros((S, S, 3))
    from PIL import Image
    sc = min(S / img.shape[1], S / img.shape[0])
    im = Image.fromarray((img * 255).astype(np.uint8)).resize((int(img.shape[1] * sc), int(img.shape[0] * sc)))
    a = np.asarray(im) / 255
    oy, ox = (S - a.shape[0]) // 2, (S - a.shape[1]) // 2
    out[oy:oy + a.shape[0], ox:ox + a.shape[1]] = a
    return out


def fig_pipeline():
    """System workflow in four steps per direction (capture -> recognise -> convert -> output),
    with the real screen of each glasses at the end and the hardware chain below."""
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer, Style

    fig, ax = plt.subplots(figsize=(7.2, 4.65))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 64)
    ax.axis("off")
    BL, PU, DK = "#2a78d6", "#6250d6", "#161616"
    xs = [1.0, 25.5, 50.0, 74.5]
    cw, chh = 24.5, 5.2

    def chevron(x, y, w, h, col, first, label):
        d = 2.0
        pts = [(x, y), (x + w - d, y), (x + w, y + h / 2), (x + w - d, y + h), (x, y + h)]
        pts += [] if first else [(x + d, y + h / 2)]
        ax.add_patch(plt.Polygon(pts, closed=True, fc=col, ec="white", lw=1.5))
        ax.text(x + w / 2 + (0 if first else d / 2), y + h / 2, label, ha="center", va="center",
                fontsize=8.6, weight="bold", color="white")

    def lane(y, col, shades, title, steps):
        ax.add_patch(FancyBboxPatch((1, y + 23.2), 98, 3.6, boxstyle="round,pad=0,rounding_size=0.8",
                                    fc=col, ec="none"))
        ax.text(50, y + 25.0, title, ha="center", va="center", fontsize=9.2, weight="bold", color="white")
        for i, (x, (lab, draw, cap)) in enumerate(zip(xs, steps)):
            chevron(x, y + 17.2, cw - 0.6, chh, shades[i], i == 0, lab)
            draw(x + cw / 2, y + 10.4)
            ax.text(x + cw / 2, y + 2.1, cap, ha="center", va="center", fontsize=6.6, weight="bold",
                    color=DK, linespacing=1.25)
            if i < 3:
                ax.add_patch(FancyArrowPatch((x + cw - 2.6, y + 10.4), (x + cw + 1.4, y + 10.4),
                                             arrowstyle="simple,head_width=5,head_length=4", mutation_scale=1.6,
                                             fc="white", ec=DK, lw=0.9))

    def img_at(img, cx, cy, h, frame=None):
        H, W = img.shape[:2]
        w = h * W / H * (7.2 / 100) / (4.65 / 64)                # keep the pixel aspect in data units
        ax.imshow(img, extent=(cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2), zorder=3)
        if frame:
            ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0.25,rounding_size=0.6",
                                        fc="none", ec=frame, lw=1.6, zorder=4))

    def mic(cx, cy):
        ax.add_patch(FancyBboxPatch((cx - 1.4, cy - 0.6), 2.8, 5.0, boxstyle="round,pad=0,rounding_size=1.4",
                                    fc=DK, ec=DK))
        t = np.linspace(np.pi, 2 * np.pi, 30)
        ax.plot(cx + 2.4 * np.cos(t), cy + 0.9 + 2.6 * np.sin(t), color=DK, lw=2.2)
        ax.plot([cx, cx], [cy - 1.7, cy - 3.6], color=DK, lw=2.2)
        ax.plot([cx - 1.8, cx + 1.8], [cy - 3.6, cy - 3.6], color=DK, lw=2.2)

    def camera(cx, cy):
        ax.add_patch(FancyBboxPatch((cx - 4.2, cy - 2.8), 8.4, 5.6, boxstyle="round,pad=0,rounding_size=0.9",
                                    fc=DK, ec=DK))
        ax.add_patch(plt.Polygon([(cx - 1.6, cy + 2.8), (cx - 0.9, cy + 3.9), (cx + 0.9, cy + 3.9),
                                  (cx + 1.6, cy + 2.8)], fc=DK, ec=DK))
        ax.add_patch(plt.Circle((cx, cy - 0.1), 1.9, fc="white", ec="white"))
        ax.add_patch(plt.Circle((cx, cy - 0.1), 1.2, fc=DK, ec=DK))

    def word(text, sub):
        def f(cx, cy):
            ax.text(cx, cy + 1.0, text, ha="center", va="center", fontsize=15, weight="heavy", color=DK)
            ax.plot([cx - 4.5, cx + 4.5], [cy - 1.4, cy - 1.4], color=DK, lw=2.4)
            ax.text(cx, cy - 3.2, sub, ha="center", va="center", fontsize=6.0, weight="bold", color=INK2)
        return f

    fr = _base_frame()
    r = SvgRenderer(360, 400)
    avatar_light = _svg_png(r.to_svg(fr, PRESETS["sketch"]))[60:390, 30:330, :3]
    skel = _svg_png(SvgRenderer(360, 400).to_svg(fr, Style(hand=1, body=1, face=0, motion=False)))[60:390, 30:330, :3]
    neon = _neon_screen(fr)

    def hearing_screen(cx, cy):
        S = np.zeros((240, 240, 3))
        img_at(S, cx, cy, 8.6, frame="#8a8984")
        ax.text(cx, cy + 3.1, "KSL → text", ha="center", va="center", fontsize=4.6, color="#9a9a9a", zorder=5)
        ax.text(cx, cy + 1.5, "MEETING ROOM", ha="center", va="center", fontsize=4.2, color="#a8a8a8", zorder=5)
        ax.text(cx, cy - 1.2, "WHERE", ha="center", va="center", fontsize=8.0, weight="bold", color="white", zorder=5)

    lane(36.5, BL, ["#a9c9f1", "#7eaeea", "#4f90df", BL], "Hearing → Deaf: speech to captions and signs (Deaf user's glasses)", [
        ("Listen", mic, "Microphone\nhearing speaker"),
        ("Recognize speech", word("STT", "SenseVoice / Whisper"), "Captions + speaker ID\n(face · voice)"),
        ("Convert to sign", lambda cx, cy: img_at(avatar_light, cx, cy, 9.2), "Dictionary clip retrieval\n+ grammar face · intensity"),
        ("Output", lambda cx, cy: img_at(neon, cx, cy, 9.2, frame="#8a8984"), "Deaf glasses LCD\nneon avatar + haptics"),
    ])
    lane(7.0, PU, ["#c4bdf1", "#a397e8", "#7f70df", PU], "Deaf → Hearing: signs to text (hearing user's glasses)", [
        ("Capture", camera, "Hearing glasses camera\n(ESP32-CAM)"),
        ("Track", lambda cx, cy: img_at(skel, cx, cy, 9.2), "MediaPipe Holistic\nupper-body · hand keypoints"),
        ("Recognize sign", word("ISLR", "Transformer · ONNX"), "Isolated sign recognition\nKSL / ASL"),
        ("Output", hearing_screen, "Hearing glasses LCD\nrecognized word"),
    ])
    # hardware chain
    y0 = 0.4
    boxes = [(1, 26, "Input: camera · 4 mics", BL), (37, 26, "One laptop (CPU, offline)", DK),
             (73, 26, "Output: 2 LCDs · 2 motors", BL)]
    for x, w, t, c in boxes:
        ax.add_patch(FancyBboxPatch((x, y0), w, 4.6, boxstyle="round,pad=0,rounding_size=0.8", fc="white",
                                    ec=c, lw=1.6))
        ax.text(x + w / 2, y0 + 2.3, t, ha="center", va="center", fontsize=7.4, weight="bold", color=DK)
    for xa, xb, lab in ((27, 37, "Wi-Fi"), (63, 73, "Wi-Fi")):
        ax.add_patch(FancyArrowPatch((xa + 0.6, y0 + 2.3), (xb - 0.6, y0 + 2.3), arrowstyle="<|-|>",
                                     mutation_scale=9, lw=1.4, color=DK))
        ax.text((xa + xb) / 2, y0 + 3.6, lab, ha="center", fontsize=6, weight="bold", color=INK2)
    save(fig, "fig1_pipeline.png")


# ---------------------------------------------------------------- sign frames
# The HUD renderer draws white line art on a dark card (for the screens). Paper figures are printed
# on white A4, so the same SVG is recoloured: white card, near-black lines, blue accents kept.
# presentation.make_assets (dark slides) sets LIGHT = False.
LIGHT = True
_LIGHT_MAP = {"#1e1e1e": "#ffffff", "#262626": "#ffffff", "#484848": "#c8c8c8", "#f5f5f5": "#161616",
              "#4a90e2": "#2a78d6"}


def _svg_png(svg: str, light: bool | None = None) -> np.ndarray:
    if (LIGHT if light is None else light) and 'fill="#000000"/>' not in svg[:400]:   # never recolour neon/black
        for a, b in _LIGHT_MAP.items():
            svg = svg.replace(a, b)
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


# English labels for the KSL example (the avatar still signs the Korean input sentence)
EN_TEXT = {"회의실 어디에 있어요?": "Where is the meeting room? (Korean input)"}
EN_GLOSS = {"회의실": "MEETING-ROOM", "어디": "WHERE", "있다": "BE-THERE"}
EN_TYPE = {"설명의문문": "wh-question", "판정의문문": "yes/no question", "평서문": "statement", "부정문": "negation"}


def fig_sentences():
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer

    rows = [("en", "Where is the meeting?", "(a) ASL wh-question"),
            ("en", "We are not meeting today.", "(b) ASL negation"),
            ("ko", "회의실 어디에 있어요?", "(c) KSL wh-question")]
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
                ax.set_title(EN_GLOSS.get(lab, lab), fontsize=8, pad=2)
        shown = EN_TEXT.get(text, text)
        axes[ri, 0].text(-0.05, 1.18, f"{title}  “{shown}”  →  {EN_TYPE.get(g.label, g.label)}", transform=axes[ri, 0].transAxes,
                         fontsize=8.5, weight="bold", ha="left")
    fig.subplots_adjust(hspace=0.45, wspace=0.04)
    save(fig, "fig3_sentences.png")


def fig_nmm_gallery():
    """Non-manual channels drawn by the current renderer on the same frame (one channel at a time)."""
    from dataclasses import replace as _rep
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer

    base = dict(_base_frame("ko", "회의실 어디에 있어요?", 0))
    S = ("Left", "Right")
    cases = [("Neutral", {}, (0, 0, 0)),
             ("Brows raised\n(yes/no question)", {"browInnerUp": 0.8, **{f"browOuterUp{x}": 0.8 for x in S},
                                         **{f"eyeWide{x}": 0.5 for x in S}}, (0, 0, 0)),
             ("Brows lowered\n(ASL wh-question)", {**{f"browDown{x}": 0.8 for x in S}, **{f"eyeSquint{x}": 0.5 for x in S}},
              (0, 0, 0)),
             ("Head tilt", {}, (0, 0, 0.28)),
             ("Puffed cheeks\n(KSL intensifier)", {"cheekPuff": 0.75}, (0, 0, 0)),
             ("OO mouth\n(ASL diminutive)", {"mouthFunnel": 0.6, "mouthPucker": 0.6}, (0, 0, 0))]
    fig, axes = plt.subplots(1, len(cases), figsize=(7.2, 1.9))
    r = SvgRenderer(360, 400)
    st = _rep(PRESETS["sketch"], motion=False)
    for ax, (lab, nm, head) in zip(axes, cases):
        fr = dict(base)
        fr["nmm"], fr["head"] = nm, head
        img = _svg_png(r.to_svg(fr, st))
        h, w = img.shape[:2]
        ax.imshow(img[int(h * 0.08): int(h * 0.55), int(w * 0.15): int(w * 0.85)])
        ax.set_title(lab, fontsize=7.4, pad=3)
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
    levels = [(0.7, "Weakened (a little hot)", C[2]), (1.0, "Neutral (hot)", C[0]), (1.35, "Intensified (very hot)", C[1])]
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
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Wrist height (shoulder widths, from start)")
    ax.legend(loc="upper right", fontsize=7.5)
    ax.set_title("(a) Dominant-wrist trajectory of ASL HOT", fontsize=8.5, loc="left")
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
    fig.text(0.585, 0.86, "(b) Face during movement (hands omitted)", fontsize=8.5)
    save(fig, "fig4_intensity.png")
    return stats


# ---------------------------------------------------------------- results
def fig_stt():
    rows = read("results/stt/pilot_norm/summary.csv")
    eng = [("sensevoice", "SenseVoice-Small", C[0]), ("whisper-small", "Whisper small", C[1]),
           ("zipformer", "Zipformer (streaming)", C[2])]
    snr_x = {"clean": 0, "10": 1, "0": 2}
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.6), gridspec_kw={"width_ratios": [1, 1, 1.05]})
    for ai, (noise, nlab) in enumerate((("meeting", "meeting-room noise"), ("cafe", "cafe noise"))):
        ax = axes[ai]
        for e, lab, col in eng:
            pts = sorted([(snr_x[r["snr"]], float(r["cer"]) * 100, float(r["cer_ci_low"]) * 100,
                           float(r["cer_ci_high"]) * 100) for r in rows
                          if r["engine"] == e and (r["noise"] in (noise, "-"))], key=lambda x: x[0])
            x, y, lo, hi = map(np.array, zip(*pts))
            ax.errorbar(x, y, yerr=[y - lo, hi - y], color=col, lw=2, marker="o", ms=4.5, capsize=2.5,
                        label=lab, mec="white", mew=0.8)
        ax.set_xticks([0, 1, 2], ["Clean", "10 dB", "0 dB"])
        ax.set_ylim(0, 100)
        ax.set_title(f"({'ab'[ai]}) Korean Zeroth, {nlab}", fontsize=8.5, loc="left")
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
    ax.set_xlabel("RTF (lower = faster)")
    ax.set_ylabel("CER (%), meeting noise 0 dB")
    ax.set_title("(c) Accuracy vs. speed", fontsize=8.5, loc="left")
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
        ax.set_xticks([0, 1, 2], ["Clean", "Meeting 5 dB", "Meeting 0 dB"])
        ax.set_title(f"({'ab'[ai]}) English {dl}", fontsize=8.5, loc="left")
    axes[0].set_ylabel("WER (%)")
    axes[0].legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    save(fig, "fig6_stt_en.png")


def fig_denoise():
    rows = read("results/stt/blend_v1/summary.csv")
    systems = [("none", "No denoising", C[0]), ("gtcrn", "GTCRN", C[1]), ("dpdfnet2", "DPDFNet2", C[3]),
               ("gtcrn@0.3", "GTCRN 30% + original 70%", C[2]), ("dpdfnet2@0.3", "DPDFNet2 30% + original 70%", C[4])]
    conds = [("zeroth", "meeting"), ("zeroth", "cafe"), ("fleurs", "meeting"), ("fleurs", "cafe")]
    clab = ["Zeroth\nmeeting 0 dB", "Zeroth\ncafe 0 dB", "FLEURS\nmeeting 0 dB", "FLEURS\ncafe 0 dB"]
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
    systems = [("none", "No separation (1 caption line)", C[5]), ("vad", "Pause-based turn split (VAD)", C[3]),
               ("convtasnet", "Conv-TasNet, always separate", C[1]), ("gated", "Separate only on overlap (gated)", C[0])]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), sharey=True)
    for ai, (ds, dl) in enumerate((("zeroth", "Zeroth (Korean)"), ("fleurs", "FLEURS (Korean)"))):
        ax = axes[ai]
        for s, lab, col in systems:
            pts = sorted([(float(r["overlap"]) * 100, float(r["cpcer"]) * 100) for r in rows
                          if r["dataset"] == ds and r["system"] == s])
            x, y = zip(*pts)
            ax.plot(x, y, color=col, lw=2, marker="o", ms=4.5, mec="white", mew=0.8, label=lab)
        orc = [r for r in rows if r["dataset"] == ds and r["system"] == "oracle"][0]
        ax.axhline(float(orc["cpcer"]) * 100, color="#8a8984", lw=1, ls="--")
        ax.text(100, float(orc["cpcer"]) * 100 + 2, "Separate recordings (upper bound)", fontsize=6.8, color=INK2, ha="right")
        ax.set_xticks([0, 25, 50, 100])
        ax.set_xlabel("Overlap ratio (%)")
        ax.set_title(f"({'ab'[ai]}) {dl}, SIR 0 dB, n=40 pairs", fontsize=8.5, loc="left")
    axes[0].set_ylabel("Per-speaker cpCER (%)")
    axes[0].set_ylim(0, 100)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, fontsize=7.5, ncol=4, loc="lower center", bbox_to_anchor=(0.5, -0.05))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, "fig8_overlap.png")


def fig_latency():
    """Median time of each stage after the person stops speaking / signing (results/latency/latency_stages.json,
    Intel i7-7820HQ, no GPU). Bar ends are stage medians; the label is the measured end-to-end median."""
    import json
    d = json.load(open(ROOT / "results/latency/latency_stages.json", encoding="utf-8"))
    slp, slt = d["slp"], d["slt"]
    st = slp["stages"]
    vad = st["1_speech_to_text"]["vad_end_wait_ms"]
    stt = st["1_speech_to_text"]["total_after_vad_end"]["median_ms"]
    sign_extra = (st["2_gloss_mapping"]["median_ms"] + st["3_rearranging_sentence"]["median_ms"]
                  + st["4_avatar_animation"]["first_frame"]["median_ms"])
    ts = slt["stages"]
    rows = [
        ("Sign end → recognized text", [("Wait for end of speech / sign", ts["3_gloss_recognition"]["end_of_sign_wait"]["median_ms"], C[3]),
                                         ("Tracking (1 frame)", ts["2_motion_tracking_per_frame"]["median_ms"], C[2]),
                                         ("Classify", ts["3_gloss_recognition"]["classify"]["median_ms"], C[5])],
         slt["end_to_end"]["sign_end_to_text"]),
        ("Speech end → first sign frame", [("Wait for end of speech / sign", vad, C[3]), ("STT + speaker ID + prosody", stt, C[0]),
                                            ("Gloss + reorder + first frame", sign_extra, C[1])],
         slp["end_to_end"]["speech_end_to_first_sign_frame"]),
        ("Speech end → caption", [("Wait for end of speech / sign", vad, C[3]), ("STT + speaker ID + prosody", stt, C[0])],
         slp["end_to_end"]["speech_end_to_text"]),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 2.2))
    seen = set()
    for i, (lab, parts, e2e) in enumerate(rows):
        x = 0
        for name, ms, col in parts:
            ax.barh(i, ms, left=x, height=0.55, color=col, edgecolor="white", lw=0.8,
                    label=None if name in seen else name)
            seen.add(name)
            x += ms
        ax.text(x + 25, i, f"median {e2e['median_ms']:,.0f} ms (n={e2e['n']})", va="center", fontsize=7.5)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_xlim(0, 2100)
    ax.set_xlabel("Latency after the speaker / signer stops (ms, stage medians)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.32), ncol=5, fontsize=6.6)
    save(fig, "fig9_latency.png")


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
    for face, col, lab in ((False, C[0], "Hands + body (no face)"), (True, C[1], "Hands + body + face")):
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
    a.set_xlabel("Vocabulary size (signs)")
    a.set_ylabel("Accuracy on unseen signers (%)")
    a.set_ylim(60, 100)
    a.legend(fontsize=6.6, loc="lower left")
    a.text(3900, 97.5, "dotted: top-5", fontsize=6.5, color=INK2, ha="right")
    a.set_title("(a) Vocabulary size and face channel (ASL Citizen)", fontsize=8.5, loc="left")

    names = {"original": "Original", "low320": "320 px+JPEG", "far": "0.6× distance", "low320_far": "Low-res + distance",
             "jitter": "Head jitter", "yaw15": "Side 15°", "yaw30": "Side 30°", "low320_far_jitter": "Low-res + distance + jitter"}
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
    b.set_xlabel("Top-1 accuracy (%, error bars: 95% Wilson CI)")
    b.grid(axis="y", visible=False)
    b.set_title(f"(b) Simulated head-mounted camera views (500 signs, n={vp[0]['videos']})", fontsize=8.5, loc="left")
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
        (crop(G / "cad/preview_top.png"), "(a) Optical path, top section (red = chief ray)"),
        (crop(G / "cad/preview_iso.png"), "(b) Single-eye module (lid removed)"),
        (crop(G / "cad/preview_wear_binocular.png"), "(c) Binocular glasses (2 modules + frame)"),
        (crop(G / "display_128_vs_240.png", (0, 0, 980, 490)), "(d) Glasses screen: 128×128 (left) / 240×240 (right)"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 5.0))
    for ax, ((img, _), t) in zip(axes.flat, panels):
        ax.imshow(img)
        ax.axis("off")
        ax.set_title(t, fontsize=8, loc="left", pad=4)
    ax = axes[0, 0]
    (x0, y0) = panels[0][0][1]
    # label positions in the original 1100 x 800 render (hardware/glasses/cad/preview_top.png)
    for (px, py), lab in (((372, 560), "LCD"), ((800, 540), "45° mirror"), ((600, 430), "Lens"),
                          ((800, 170), "Half mirror"), ((525, 213), "Eye")):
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
                    lw=1.4, capsize=2.5, label=f"{signs:,} signs (n={n}): {100 * t1[0]:.1f} → {100 * t1[-1]:.1f}%")
        ax.plot(xo, [100 * float(r["test_top5"]) for r in rr], "o:", color=col, ms=3, lw=1, alpha=.7)
    ax.set_xscale("log")
    ax.set_xticks([1, 4, 8, 16], ["1", "4", "8", "16"])
    ax.minorticks_off()
    ax.set_xlim(0.8, 19)
    ax.set_ylim(15, 62)
    ax.set_xlabel("Number of AI-Hub training signers")
    ax.set_ylabel("Accuracy on unseen signers (%)")
    ax.legend(fontsize=6.6, loc="lower right")
    ax.text(0.85, 60, "dotted: top-5 · error bars: 95% Wilson CI", fontsize=6.5, color=INK2, va="top")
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

    fig = plt.figure(figsize=(7.2, 5.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 0.85], hspace=0.32, wspace=0.08)
    a = fig.add_subplot(gs[0, 0])
    a.imshow(trim(G / "cad/preview_onepiece_120_iso.png"))
    a.axis("off")
    a.set_title("(a) Prototype: 3M 1611 safety glasses + LCD (12 cm from eye)", fontsize=7.6, loc="left")
    b = fig.add_subplot(gs[0, 1])
    b.imshow(trim(G / "drawings/mic_motor_layout.png"))
    b.axis("off")
    b.set_title("(b) Deaf glasses: 4 mics · 2 vibration motors (top view)", fontsize=7.6, loc="left")
    c = fig.add_subplot(gs[1, :])
    th = np.linspace(-180, 180, 721)
    bb = (1 + np.sin(np.radians(th))) / 2
    back = np.abs(th) > 90
    for lo, hi in ((-180, -90), (90, 180)):
        c.axvspan(lo, hi, color="#f3e3da", lw=0)
    c.plot(th, np.sqrt(bb), color=C[2], lw=1.6, label="Right motor √b")
    c.plot(th, np.sqrt(1 - bb), color=C[0], lw=1.6, label="Left motor √(1-b)")
    c.text(-135, 1.05, "Behind: double pulse", fontsize=7, ha="center", color=C[1])
    c.text(135, 1.05, "Behind: double pulse", fontsize=7, ha="center", color=C[1])
    c.text(0, 1.05, "Front: single pulse", fontsize=7, ha="center", color=INK2)
    c.set_xticks([-180, -90, 0, 90, 180], ["-180° back", "-90° left", "0° front", "90° right", "180° back"],
                 fontsize=7)
    c.set_ylim(0, 1.18)
    c.set_xlim(-180, 180)
    c.set_ylabel("Drive level", fontsize=7.2)
    c.tick_params(axis="y", labelsize=6.8)
    c.legend(fontsize=7, loc="center left", bbox_to_anchor=(1.0, 0.5))
    c.set_title("(c) Speaker direction θ → motor drive (b = (1+sin θ)/2, design)", fontsize=7.6, loc="left")
    save(fig, "fig13_proto.png")


# ---------------------------------------------------------------- 14/15. renderer features, SRP-PHAT (from presentation/assets)
def _dashed_length(svg: str) -> float:
    """Drawn length of the motion trail (dashed polylines) in an SVG frame; 0 if it leaves the card
    (same rule as presentation.make_assets)."""
    tot = 0.0
    for m in re.finditer(r'<polyline points="([^"]+)"[^>]*stroke-dasharray', svg):
        p = np.array([[float(v) for v in xy.split(",")] for xy in m.group(1).split()])
        if (p[:, 1] > 380).any() or (p[:, 0] < 15).any() or (p[:, 0] > 345).any():
            return 0.0
        tot += float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())
    return tot


def fig_renderer():
    """(a) channel levels + logged complexity, (b) KSL vs ASL wh-question face, (c) motion cues off/on -
    the same renderer and player as the HUD (presentation.make_assets draws the dark slide versions)."""
    from dataclasses import replace as _rep
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer, Style

    fig = plt.figure(figsize=(7.2, 4.6))
    gs = fig.add_gridspec(2, 4, height_ratios=[1, 1], hspace=0.42, wspace=0.06)
    fr = _base_frame()
    variants = [("Full skeleton\nhand 3 · body 2 · base face", Style(hand=3, body=2, nmm_gain=1.0, motion=False)),
                ("VOVI default (sketch)\nfinger fan · shoulder arc", _rep(PRESETS["sketch"], motion=False)),
                ("No face channel\n(manual-only control)", _rep(PRESETS["manual_only"], motion=False)),
                ("Hands as dots\nhand 1", Style(hand=1, body=1, motion=False))]
    for i, (lab, st) in enumerate(variants):
        ax = fig.add_subplot(gs[0, i])
        r = SvgRenderer(360, 400)
        _, info = r.draw(fr, st)
        ax.imshow(_svg_png(r.last_svg)[40:400, 20:340])
        ax.axis("off")
        ax.set_title(("(a) " if i == 0 else "") + lab, fontsize=7.2, pad=3)
        ax.text(0.5, -0.03, f"{info['primitives']} primitives · ink {info['ink'] * 100:.1f}%", transform=ax.transAxes,
                ha="center", va="top", fontsize=6.8, color=C[0], weight="bold")
    st = PRESETS["sketch"]
    for i, (code, txt, want, lab) in enumerate((("ko", "회의실 어디에 있어요?", "어디", "(b) KSL wh-question\nbrows up + eyes wide"),
                                                ("en", "Where is the meeting?", "WHERE", "ASL wh-question\nbrows down + head forward"))):
        seq, _, _ = _simulate(code, txt)
        picks = dict(_pick(seq))
        f = picks.get(want) or list(picks.values())[-1]
        ax = fig.add_subplot(gs[1, i])
        ax.imshow(_svg_png(SvgRenderer(360, 400).to_svg(f, st))[40:400, 20:340])
        ax.axis("off")
        ax.set_title(lab, fontsize=7.2, pad=3)
    seq, _, _ = _simulate("ko", "회의실 어디에 있어요?")
    frames = [f for _, f, _ in seq if f is not None]
    off, on = SvgRenderer(360, 400), SvgRenderer(360, 400)
    st_off = _rep(PRESETS["nmm_plain"], motion=False)
    st_on = _rep(st_off, motion=True, depth=True, impact=True, amplify=1.3)
    best, k = -1, 0
    imgs = []
    for j, f in enumerate(frames):
        a = off.to_svg(f, st_off)
        b = on.to_svg(f, st_on)
        L = _dashed_length(b)
        imgs.append((a, b))
        if L > best:
            best, k = L, j
    for i, (svg, lab) in enumerate(((imgs[k][0], "(c) Basic 2D"), (imgs[k][1], "Motion-enhanced\ntrail · depth · impact · ×1.3"))):
        ax = fig.add_subplot(gs[1, 2 + i])
        ax.imshow(_svg_png(svg)[40:400, 20:340])
        ax.axis("off")
        ax.set_title(lab if i else lab + "\n", fontsize=7.2, pad=3)
    save(fig, "fig14_renderer.png")


def fig_srp():
    """SRP-PHAT over direction for four simulated sources (vovi_hud.glasses_mic, synthetic noise)."""
    from vovi_hud import glasses_mic as gm
    fs, n = 32000, 4096
    rng = np.random.default_rng(1)
    th = np.arange(-180, 180, 1.0)

    def curve(block):
        d = gm.arrival_delays(th)
        out = np.zeros(len(th))
        for i, j in gm.PAIRS:
            r = gm.gcc_phat(block[:, i], block[:, j], 8)
            mid = len(r) // 2
            lag = np.rint((d[:, j] - d[:, i]) * fs * 8).astype(int) + mid
            out += r[np.clip(lag, 0, len(r) - 1)]
        return out

    def block(angle, snr_db):
        src = rng.standard_normal(n + 64)
        spec = np.fft.rfft(src)
        f = np.fft.rfftfreq(len(src), 1 / fs)
        spec[(f < 200) | (f > 6000)] = 0
        src = np.fft.irfft(spec, len(src))
        d = gm.arrival_delays(angle) * fs
        sig = np.stack([gm.fractional_delay(src, di)[32:32 + n] for di in d], -1)
        sig /= sig.std()
        return sig + 10 ** (-snr_db / 20) * rng.standard_normal(sig.shape)

    fig = plt.figure(figsize=(3.6, 3.5))
    ax = fig.add_subplot(1, 1, 1, projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    for a, c in zip((0, 60, 150, -120), (C[2], C[0], C[1], C[5])):
        v = curve(block(a, 10))
        v = (v - v.min()) / (v.max() - v.min())
        ax.plot(np.radians(th), v, color=c, lw=1.6, label=f"source {a:+d}° → estimate {th[np.argmax(v)]:+.0f}°")
    ax.set_yticklabels([])
    ax.set_xticks(np.radians([0, 90, 180, 270]), ["0° front", "90° right", "180° back", "-90° left"], fontsize=7)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), fontsize=6.6, ncol=2)
    save(fig, "fig15_srp.png")


if __name__ == "__main__":
    import sys
    only = set(sys.argv[1:])
    for name, fn in [("pipeline", fig_pipeline), ("nmm", fig_nmm_gallery), ("sentences", fig_sentences),
                     ("intensity", fig_intensity), ("stt", fig_stt), ("stt_en", fig_stt_en),
                     ("denoise", fig_denoise), ("overlap", fig_overlap), ("latency", fig_latency),
                     ("recog", fig_recog), ("ksl", fig_ksl), ("proto", fig_proto),
                     ("renderer", fig_renderer), ("srp", fig_srp)]:
        if not only or name in only:
            res = fn()
            if res is not None:
                print(name, res)
