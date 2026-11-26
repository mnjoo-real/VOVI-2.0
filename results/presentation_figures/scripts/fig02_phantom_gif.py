"""Phantom sensation GIF for the MULTIMODAL slide, drawn like the haptics simulator
(python -m vovi_hud.haptics): top view of the head, 4 motors on the temples that glow with their
amplitude, an arrow from the centre = the sound's direction.

    .venv/bin/python results/presentation_figures/scripts/fig02_phantom_gif.py

Each sound: the arrow points to it (arrow length + width = loudness), the 4 motors glow with the REAL
mapping (vovi_hud.haptics.weights, energy model between the two neighbouring motors) x loudness.
No text: labels go in the slide.

Output: results/presentation_figures/02_multimodal/figure_02_phantom_sensation<suffix>.gif
  _262626 (slide screenshot colour), "" on #212121, _white.
"""
from __future__ import annotations

import io
import math

import resvg_py
from PIL import Image

import common as C
from vovi_hud.haptics import weights

OUT = C.OUT / "02_multimodal"
W, H = 800, 800
CX, CY = W / 2, H / 2 + 15
R = 200                           # head size (simulator: r = 0.27 * size)
FPS = 25
EV = 50                           # frames per sound (2 s)
# (direction deg, + = right, 0 = ahead; loudness 0..1)
EVENTS = [(0, 0.6), (90, 1.0), (-45, 0.4), (150, 0.8), (-120, 0.6), (45, 1.0), (180, 0.5)]
# R-front, R-back, L-front, L-back (simulator positions)
MOTOR_XY = {0: (R * 0.95, -R * 0.45), 1: (R * 0.95, R * 0.35), 2: (-R * 0.95, -R * 0.45), 3: (-R * 0.95, R * 0.35)}
THEMES = (("#262626", "#3A3A3A", "#5A5A5A", "_262626"), (C.SLIDE, "#363636", "#5A5A5A", ""),
          ("#FFFFFF", "#E6E1DC", "#999999", "_white"))


def ramp(x, a, b):
    return min(1.0, max(0.0, (x - a) / (b - a)))


def frame(n, bg, headc, idle):
    k, t = divmod(n, EV)
    theta, loud = EVENTS[k]
    env = ramp(t, 0, 5) * (1 - ramp(t, EV - 8, EV - 1))
    amp = weights(theta) * loud * env
    el = [f'<rect width="{W}" height="{H}" fill="{bg}"/>']
    # head + nose + temples
    el.append(f'<ellipse cx="{CX}" cy="{CY}" rx="{R * 0.85}" ry="{R}" fill="{headc}"/>')
    el.append(f'<ellipse cx="{CX}" cy="{CY - R}" rx="24" ry="18" fill="{headc}"/>')
    for s in (1, -1):
        el.append(C.line(CX + s * R * 0.95, CY - R * 0.75, CX + s * R * 0.95, CY + R * 0.6, color=idle, w=10))
    # motors: glow size = amplitude
    for i, (dx, dy) in MOTOR_XY.items():
        a = amp[i]
        x, y = CX + dx, CY + dy
        if a > 0.01:
            el.append(C.dot(x, y, 24 + 60 * a, color=C.ACCENT, opacity=0.25 + 0.35 * a))
        el.append(C.dot(x, y, 20, color=C.ACCENT if a > 0.01 else idle))
    # direction arrow from the centre (length + width = loudness)
    a = math.radians(theta)
    L = R * (0.9 + 0.9 * loud)
    tip = (CX + L * math.sin(a), CY - L * math.cos(a))
    el.append(f'<g opacity="{env:.3f}">' + C.arrow(CX, CY, tip[0], tip[1], color=C.ACCENT, w=4 + 8 * loud,
                                                  head=22 + 16 * loud) + "</g>")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            + "".join(el) + "</svg>")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    N = EV * len(EVENTS)
    for bg, headc, idle, suffix in THEMES:
        imgs = [Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=frame(n, bg, headc, idle), width=W, height=H))))
                .convert("RGB") for n in range(N)]
        pal = [im.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in imgs]
        out = OUT / f"figure_02_phantom_sensation{suffix}.gif"
        pal[0].save(out, save_all=True, append_images=pal[1:], duration=1000 // FPS, loop=0, optimize=True, disposal=1)
        print("wrote", out.name, f"{W}x{H}, {N} frames, {out.stat().st_size / 1e6:.1f} MB")
        if suffix == "_262626":
            picks = [imgs[k * EV + 25] for k in range(len(EVENTS))]
            sheet = Image.new("RGB", (W * 4, H * 2), bg)
            for m, im in enumerate(picks):
                sheet.paste(im, ((m % 4) * W, (m // 4) * H))
            sheet.thumbnail((2000, 1000))
            sheet.save(C.OUT / "previews" / "figure_02_phantom_sensation_sheet.jpg", quality=85)


if __name__ == "__main__":
    main()
