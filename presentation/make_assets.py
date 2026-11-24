"""Slide images for the ISEF selection deck (presentation/assets/), dark theme of ISEF_DECK_PLAN.md.

    .venv/bin/python -m presentation.make_assets            # all
    .venv/bin/python -m presentation.make_assets haptics    # one group: haptics | srp | avatar | motion

Everything is computed from the project's own code - no measured numbers are invented:
  haptics  vovi_hud.haptics.weights2 / weights (commanded intensities = design values, not perception)
  srp      vovi_hud.glasses_mic SRP-PHAT on SYNTHETIC multichannel noise (simulation, not hardware)
  avatar   the HUD's dictionary + translator + grammar + player + SvgRenderer (paper.make_figures._simulate)
  motion   same, rendered with motion cues off / on (GIF + still)
"""
from __future__ import annotations

import io
import sys
from dataclasses import replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from paper.make_figures import _pick, _simulate, _svg_png  # noqa: E402
import paper.make_figures as _mf  # noqa: E402

_mf.LIGHT = False                                   # slides keep the dark screen look

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

BG, BG2, TXT, TXT2 = "#10141C", "#111820", "#FFFFFF", "#B0BCCA"
MINT, BLUE, TRAJ, ORANGE, GRAY = "#53E4C5", "#5089D6", "#62A3FF", "#D97757", "#434B55"
plt.rcParams.update({
    "font.family": "AppleGothic", "axes.unicode_minus": False, "font.size": 13,
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
    "text.color": TXT, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2,
    "axes.edgecolor": GRAY, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#232a35", "grid.linewidth": 0.8, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 200,
})


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    print("wrote", OUT / name)


# ---------------------------------------------------------------- haptics
def haptics():
    from vovi_hud.haptics import behind, weights2

    th = np.arange(-180, 181, 1.0)
    w = np.array([weights2(t) for t in th])              # slots: 0 = R, 2 = L
    R, L = w[:, 0], w[:, 2]
    fig, ax = plt.subplots(figsize=(11, 4.6))
    for lo, hi in ((-180, -90), (90, 180)):
        ax.axvspan(lo, hi, color=ORANGE, alpha=0.10, lw=0)
    ax.text(-135, 0.04, "behind → double tap", color=ORANGE, ha="center", fontsize=12)
    ax.text(135, 0.04, "behind → double tap", color=ORANGE, ha="center", fontsize=12)
    ax.text(0, 0.04, "front → single tap", color=TXT2, ha="center", fontsize=12)
    ax.plot(th, R, color=MINT, lw=3, label="right temple motor  A_R = √b")
    ax.plot(th, L, color=BLUE, lw=3, label="left temple motor  A_L = √(1 - b)")
    ax.plot(th, R ** 2 + L ** 2, color=GRAY, lw=1.5, ls="--", label="A_R² + A_L² (constant)")
    for t in (0, 30, 90, 150):
        r, l = weights2(t)[0], weights2(t)[2]
        ax.plot([t, t], [r, l], color=TXT2, lw=0.8, ls=":")
        ax.annotate(f"{t:+d}°\nR {r:.2f} · L {l:.2f}", (t, max(r, l)), xytext=(6, 6),
                    textcoords="offset points", fontsize=10, color=TXT)
    ax.set_xlim(-180, 180)
    ax.set_ylim(0, 1.22)
    ax.set_xticks([-180, -90, 0, 90, 180], ["-180° (back)", "-90° (left)", "0° (front)", "+90° (right)", "180° (back)"])
    ax.set_ylabel("commanded amplitude (× A_max)")
    ax.legend(loc="lower center", ncol=3, fontsize=11, bbox_to_anchor=(0.5, -0.32))
    ax.set_title("b = (1 + sin θ) / 2   ·   design values from vovi_hud/haptics.py, not perception",
                 color=TXT2, fontsize=11, loc="left")
    save(fig, "haptics_intensity_curve.png")

    # top views
    angles = [0, 30, 90, 150]
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.9))
    for ax, t in zip(axes, angles):
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_xlim(-1.7, 1.7)
        ax.set_ylim(-2.3, 1.85)
        ax.add_patch(plt.Circle((0, 0), 0.75, fill=False, ec=TXT2, lw=2))
        ax.add_patch(plt.Polygon([[-0.12, 0.72], [0.12, 0.72], [0, 0.92]], color=TXT2))   # nose = front
        w = weights2(t)
        for x, a in ((0.82, w[0]), (-0.82, w[2])):
            ax.add_patch(plt.Circle((x, 0), 0.10 + 0.22 * a, color=BLUE, alpha=0.25 + 0.75 * a))
            ax.text(x * 1.55, 0.3, f"{a:.2f}", ha="center", color=TXT, fontsize=12)
        r = np.radians(t)
        u = np.array([np.sin(r), np.cos(r)])
        ax.annotate("", xy=u * 0.95, xytext=u * 1.55,
                    arrowprops=dict(arrowstyle="-|>", color=MINT, lw=2.5, mutation_scale=18))
        ax.add_patch(plt.Circle(u * 1.6, 0.13, color=MINT))
        ax.text(0, -1.9, f"speaker {t:+d}°" + ("\n(double tap)" if behind(t) else ""),
                ha="center", va="top", color=ORANGE if behind(t) else TXT, fontsize=13)
    fig.suptitle("2 coin motors (left / right temple): intensity panning, top view", color=TXT2, fontsize=12, y=0.98)
    save(fig, "haptics_topview_examples.png")


# ---------------------------------------------------------------- SRP-PHAT simulation
def srp():
    from vovi_hud import glasses_mic as gm

    fs, n = 32000, 4096
    rng = np.random.default_rng(1)
    thetas = np.arange(-180, 180, 1.0)

    def curve(block):
        d = gm.arrival_delays(thetas)
        s = np.zeros(len(thetas))
        for i, j in gm.PAIRS:
            r = gm.gcc_phat(block[:, i], block[:, j], 8)
            mid = len(r) // 2
            lag = np.rint((d[:, j] - d[:, i]) * fs * 8).astype(int) + mid
            s += r[np.clip(lag, 0, len(r) - 1)]
        return s

    def block(angle, snr_db):
        src = rng.standard_normal(n + 64)
        spec = np.fft.rfft(src)
        fr = np.fft.rfftfreq(len(src), 1 / fs)
        spec[(fr < 200) | (fr > 6000)] = 0
        src = np.fft.irfft(spec, len(src))
        d = gm.arrival_delays(angle) * fs
        sig = np.stack([gm.fractional_delay(src, di)[32:32 + n] for di in d], -1)
        sig /= sig.std()
        return sig + 10 ** (-snr_db / 20) * rng.standard_normal(sig.shape)

    # (a) SRP curves for a few sources
    srcs = [0, 60, 150, -120]
    cols = [MINT, BLUE, ORANGE, TXT2]
    fig = plt.figure(figsize=(8, 6.4))
    ax = fig.add_subplot(1, 1, 1, projection="polar")
    ax.set_facecolor(BG)
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)                      # + = right (clockwise from the top)
    for a, c in zip(srcs, cols):
        s = curve(block(a, 10))
        s = (s - s.min()) / (s.max() - s.min())
        ax.plot(np.radians(thetas), s, color=c, lw=2, label=f"source {a:+d}° → est. {thetas[np.argmax(s)]:+.0f}°")
    ax.set_yticklabels([])
    ax.set_xticks(np.radians([0, 90, 180, 270]), ["0° front", "+90° right", "180° back", "-90° left"])
    ax.grid(color="#2a3240")
    ax.legend(loc="upper left", bbox_to_anchor=(-0.35, 1.12), fontsize=10)
    ax.set_title("SRP-PHAT power over direction (normalised)", color=TXT2, fontsize=11, pad=28)

    fig.text(0.5, -0.04, "SIMULATION (10 dB per-mic noise): free field, no head shadow, no reverberation,\n"
             "band-limited noise source, mic geometry of the glasses (104 mm front–back, 155 mm left–right). Not a hardware measurement.",
             ha="center", color=ORANGE, fontsize=10.5)
    save(fig, "srp_phat_simulation.png")


# ---------------------------------------------------------------- avatar
def _render(fr, st, r=None):
    from vovi_hud.sign.svgrender import SvgRenderer
    r = r or SvgRenderer(360, 400)
    return _svg_png(r.to_svg(fr, st))


def _crop(img, top=0.0, bottom=1.0):
    h = img.shape[0]
    return img[int(h * top): int(h * bottom)]


def _sim_with(code, text, g):
    """_simulate, but with a given sentence grammar (same manual signs, different NMM)."""
    import paper.make_figures as mf
    from vovi_hud.lang import PROFILES
    real_profiles = dict(PROFILES)

    class P:  # wraps the profile class so classify returns g
        def __init__(self):
            self._p = real_profiles[code]()

        def __getattr__(self, k):
            return getattr(self._p, k)

        def classify(self, _):
            return g
    PROFILES[code] = P
    try:
        return mf._simulate(code, text)
    finally:
        PROFILES[code] = real_profiles[code]


def avatar():
    from vovi_hud.lang import PROFILES
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer, Style

    st = PRESETS["sketch"]

    # (1) same hands, different face (KSL)
    text = "회의실 있어요."
    prof = PROFILES["ko"]()
    g0 = prof.classify(text)
    cases = [("Statement", g0), ("Yes/No question", prof.classify("회의실 있어요?")),
             ("Negation", prof.classify("회의실 없어요."))]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 4.4))
    for ax, (lab, g) in zip(axes, cases):
        seq, _, gg = _sim_with("ko", text, g)
        picks = _pick(seq)
        name, fr = picks[-1]
        ax.imshow(_render(fr, st))
        ax.axis("off")
        ax.set_title(f"{lab}\n{name} · {gg.label}", color=TXT, fontsize=13)
    fig.suptitle("Same manual signs (KSL 회의실 · 있다), different non-manual grammar", color=TXT2, fontsize=12)
    save(fig, "nmm_same_hands_ksl.png")

    # (2) WH question: KSL brows up vs ASL brows down
    rows = [("ko", "회의실 어디에 있어요?", "어디", "KSL WH-question\nbrows up + eyes wide"),
            ("en", "Where is the meeting?", "WHERE", "ASL WH-question\nbrows down + head forward")]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 4.4))
    for ax, (code, txt, want, lab) in zip(axes, rows):
        seq, _, _ = _simulate(code, txt)
        picks = dict(_pick(seq))
        fr = picks.get(want) or list(picks.values())[-1]
        ax.imshow(_render(fr, st))
        ax.axis("off")
        ax.set_title(lab, color=TXT, fontsize=13)
    fig.suptitle("Same sentence type, different language → different face", color=TXT2, fontsize=12)
    save(fig, "nmm_wh_ksl_vs_asl.png")

    # (3) channel levels at one frame + complexity the renderer logs
    seq, _, _ = _simulate("ko", "회의실 어디에 있어요?")
    _, fr = _pick(seq)[1]
    variants = [("full skeleton\nhand 3 · body 2 · plain face", Style(hand=3, body=2, nmm_gain=1.0, motion=False)),
                ("VOVI sketch (default)\nfinger fan · shoulder arc · NMM ×1.3", replace(PRESETS["sketch"], motion=False)),
                ("no face channel\n(manual only control)", replace(PRESETS["manual_only"], motion=False)),
                ("hands as dots\nhand 1", Style(hand=1, body=1, motion=False))]
    fig, axes = plt.subplots(1, 4, figsize=(14, 4.9))
    for ax, (lab, s) in zip(axes, variants):
        r = SvgRenderer(360, 400)
        _, info = r.draw(fr, s)
        ax.imshow(_svg_png(r.last_svg))
        ax.axis("off")
        ax.set_title(lab, color=TXT, fontsize=12)
        ax.text(0.5, -0.04, f"primitives {info['primitives']} · ink {info['ink'] * 100:.1f} %",
                transform=ax.transAxes, ha="center", va="top", color=MINT, fontsize=12)
    fig.suptitle("Channel-wise simplification (Style levels) — renderer logs visual complexity per frame",
                 color=TXT2, fontsize=12)
    save(fig, "channel_levels.png")


# ---------------------------------------------------------------- motion
def _dashed_length(svg: str) -> float:
    import re
    tot = 0.0
    for m in re.finditer(r'<polyline points="([^"]+)"[^>]*stroke-dasharray', svg):
        p = np.array([[float(v) for v in xy.split(",")] for xy in m.group(1).split()])
        if (p[:, 1] > 380).any() or (p[:, 0] < 15).any() or (p[:, 0] > 345).any():
            return 0.0                                     # trail leaves the card (rest -> sign onset)
        tot += float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())
    return tot

def motion():
    from vovi_hud.sign.svgrender import PRESETS, SvgRenderer

    for code, text, tag in (("ko", "회의실 어디에 있어요?", "ksl"), ("en", "We are not meeting today.", "asl")):
        seq, _, _ = _simulate(code, text)
        frames = [fr for _, fr, _ in seq if fr is not None]
        off, on = SvgRenderer(360, 400), SvgRenderer(360, 400)
        st_off = replace(PRESETS["nmm_plain"], motion=False)
        st_on = replace(st_off, motion=True, depth=True, impact=True, amplify=1.3)   # only the motion cues differ
        imgs, trail_len = [], []
        for i, fr in enumerate(frames):
            a = (_svg_png(off.to_svg(fr, st_off))[..., :3] * 255).astype(np.uint8)
            svg_on = on.to_svg(fr, st_on)
            b = (_svg_png(svg_on)[..., :3] * 255).astype(np.uint8)
            trail_len.append(_dashed_length(svg_on))
            gap = np.full((a.shape[0], 16, 3), 0x10, np.uint8)
            imgs.append(Image.fromarray(np.concatenate([a, gap, b], 1)))
        imgs[0].save(OUT / f"motion_off_on_{tag}.gif", save_all=True, append_images=imgs[1::2],
                     duration=80, loop=0, optimize=True)
        print("wrote", OUT / f"motion_off_on_{tag}.gif", f"({len(imgs[::2])} frames)")
        k = int(np.argmax(trail_len))                     # still: the frame with the longest drawn trail
        fig, axes = plt.subplots(1, 2, figsize=(7.6, 4.6))
        for ax, im, lab in zip(axes, (imgs[k].crop((0, 0, 360, 400)), imgs[k].crop((376, 0, 736, 400))),
                               ("Standard 2D", "Motion-augmented\n(trail · depth · impact · ×1.3)")):
            ax.imshow(im)
            ax.axis("off")
            ax.set_title(lab, color=MINT if "Motion" in lab else TXT, fontsize=13)
        fig.suptitle(f"Same frame, same sign ({text})", color=TXT2, fontsize=12)
        save(fig, f"motion_off_on_{tag}.png")


GROUPS = {"haptics": haptics, "srp": srp, "avatar": avatar, "motion": motion}

if __name__ == "__main__":
    for name in (sys.argv[1:] or GROUPS):
        GROUPS[name]()
