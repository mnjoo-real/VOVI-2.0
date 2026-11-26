"""Phantom sensation, head turned: the same sounds (fig02_phantom_gif.EVENTS: different directions and
loudness, on the page) heard with the wearer's head turned 4 ways (blue dashed motion trail = the turn) ->
which motors buzz. 2 x 2 panels in one GIF, same style as fig02_phantom_gif.py (haptics simulator look).

    .venv/bin/python results/presentation_figures/scripts/fig02_phantom_heads_gif.py

The sound's direction is fixed on the page (arrow from the head centre, the same in all 4 panels). The head (with its
glasses / motors) is rotated by YAW; the direction the glasses hear is theta = source - yaw, and the
motors glow with the REAL mapping vovi_hud.haptics.weights(theta) x loudness. No text.

Output: results/presentation_figures/02_multimodal/figure_02_phantom_heads<suffix>.gif
"""
from __future__ import annotations

import io
import math

import resvg_py
from PIL import Image

import common as C
import fig02_phantom_gif as P
from vovi_hud.haptics import weights

OUT = C.OUT / "02_multimodal"
YAWS = [0, -45, 90, 180]          # head turned: ahead, 45 left, 90 right, away  -> theta 0, +45, -90, 180
PW = 800                          # panel size (svg units)
OUT_W = 1200                      # GIF width (2 x 2 panels)
EV = 50                           # frames per buzz cycle (2 s)
FPS = 25


def turn_arc(yaw, cx, cy, R):
    """How the head turned: a dashed motion-trajectory line (avatar motion-trail style, C.TRAJ) round the
    head from straight ahead to where the nose points now, chevron at the end."""
    if abs(yaw) < 1:
        return ""
    r = R + 55
    sg = 1 if yaw > 0 else -1
    pt = lambda d: (cx + r * math.sin(math.radians(d)), cy - r * math.cos(math.radians(d)))
    a0, a1 = 12 * sg, yaw - 6 * sg                                   # keep clear of the arrow / nose
    (x0, y0), (x1, y1) = pt(a0), pt(a1)
    d = f"M{x0:.1f},{y0:.1f} A{r},{r} 0 {1 if abs(a1 - a0) > 180 else 0} {1 if sg > 0 else 0} {x1:.1f},{y1:.1f}"
    t = math.radians(a1)
    tangent = (sg * math.cos(t), sg * math.sin(t))
    return (C.path(d, color=C.TRAJ, w=7, dash="16 13")
            + C.chevron((x1, y1), tangent, 26, C.TRAJ, 7))


def panel(n, yaw, bg, headc, idle):
    k, t = divmod(n, EV)
    src, loud = P.EVENTS[k]                       # sound direction on the page (0 = up) + loudness
    env = P.ramp(t, 0, 5) * (1 - P.ramp(t, EV - 8, EV - 1))
    amp = weights(src - yaw) * loud * env
    cx, cy, R = P.CX, P.CY, P.R
    head = [f'<ellipse cx="{cx}" cy="{cy}" rx="{R * 0.85}" ry="{R}" fill="{headc}"/>',
            f'<ellipse cx="{cx}" cy="{cy - R}" rx="24" ry="18" fill="{headc}"/>']
    for s in (1, -1):
        head.append(C.line(cx + s * R * 0.95, cy - R * 0.75, cx + s * R * 0.95, cy + R * 0.6, color=idle, w=10))
    for i, (dx, dy) in P.MOTOR_XY.items():
        a = amp[i]
        if a > 0.01:
            head.append(C.dot(cx + dx, cy + dy, 24 + 60 * a, color=C.ACCENT, opacity=0.25 + 0.35 * a))
        head.append(C.dot(cx + dx, cy + dy, 20, color=C.ACCENT if a > 0.01 else idle))
    el = [f'<g transform="rotate({yaw} {cx} {cy})">' + "".join(head) + "</g>"]
    el.append(turn_arc(yaw, cx, cy, R))
    L = R * (0.9 + 0.9 * loud)
    a = math.radians(src)
    el.append(f'<g opacity="{env:.3f}">' + C.arrow(cx, cy, cx + L * math.sin(a), cy - L * math.cos(a), color=C.ACCENT,
                                                  w=4 + 8 * loud, head=22 + 16 * loud) + "</g>")
    return "".join(el)


def frame(t, bg, headc, idle):
    W = 2 * PW
    el = [f'<rect width="{W}" height="{W}" fill="{bg}"/>']
    for k, yaw in enumerate(YAWS):
        el.append(f'<g transform="translate({(k % 2) * PW} {(k // 2) * PW})">' + panel(t, yaw, bg, headc, idle) + "</g>")
    el.append(C.line(PW, 60, PW, W - 60, color=idle, w=3, opacity=0.5))
    el.append(C.line(60, PW, W - 60, PW, color=idle, w=3, opacity=0.5))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{W}" viewBox="0 0 {W} {W}">' + "".join(el) + "</svg>"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for bg, headc, idle, suffix in P.THEMES:
        imgs = [Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=frame(t, bg, headc, idle),
                                                                 width=OUT_W, height=OUT_W)))).convert("RGB")
                for t in range(EV * len(P.EVENTS))]
        pal = [im.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in imgs]
        out = OUT / f"figure_02_phantom_heads{suffix}.gif"
        pal[0].save(out, save_all=True, append_images=pal[1:], duration=1000 // FPS, loop=0, optimize=True, disposal=1)
        print("wrote", out.name, f"{OUT_W}x{OUT_W}, {len(imgs)} frames, {out.stat().st_size / 1e6:.1f} MB")
        if suffix == "_white":
            for k in (0, 1, 3):
                imgs[k * EV + 25].save(C.OUT / "previews" / f"figure_02_phantom_heads_{k}.jpg", quality=85)


if __name__ == "__main__":
    main()
