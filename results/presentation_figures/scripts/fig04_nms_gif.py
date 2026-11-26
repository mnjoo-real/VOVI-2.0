"""Same signing, three renderings: no non-manual signals | with non-manual signals | + motion augmentation.

    .venv/bin/python results/presentation_figures/scripts/fig04_nms_gif.py [set ...]

One sentence goes through the real HUD pipeline once (avatar.simulate_emph: dictionary + translator +
grammar + intensity + SignPlayer); the very same frames are drawn three times with the HUD renderer,
only the Style changes (as in paper/make_figures.fig_renderer):
  1  no NMS          face=0: head outline only, no brows / eyes / mouth / cheeks / head cue
                     (the "manual signs only" condition most SLP systems produce)
  2  NMS only        face at its recorded strength (nmm_gain 1.0, PRESETS "nmm_plain"), no
                     augmentation at all: no motion trail / depth / impact and no drawn nod / shake
                     marks (the head itself still turns / tilts with the NMM)
  3  NMS + motion    the HUD sketch preset (face x1.3) + nod / shake marks + motion trail, depth,
                     impact, amplitude x1.3
The hands are identical in 1 and 2, so any difference is the face/head channel. No text: labels go
in the slide.

Output, results/presentation_figures/04_sign_language_translator/figure_04_nms3_<set><suffix>.gif
(suffix "", _262626, _white as in fig04_intensity_gif.py).
"""
from __future__ import annotations

import io
import sys
from dataclasses import replace

import numpy as np
import resvg_py
from PIL import Image

import avatar as A
import common as C
from vovi_hud.sign.svgrender import INK

OUT = C.OUT / "04_sign_language_translator"
SETS = {   # (language, text): sentences where the face carries grammar
    "very_hot": ("ko", "매우 덥다"),             # puffed cheeks + bigger sign
    "question": ("ko", "덥다?"),                 # yes/no question: brows up, eyes wide, chin in
    "negation": ("ko", "안 덥다"),               # head shake, brows down, mouth corners down
    "where": ("ko", "회의실 어디에 있어요?"),     # wh-question
}
STYLES = (replace(A.STYLE, face=0, motion=False),                       # no NMS
          replace(A.STYLE, nmm_gain=1.0, motion=False),                 # NMS only
          replace(A.STYLE, motion=True, depth=True, impact=True, amplify=1.3))   # NMS + augmentation
CUE_MARKS = (False, False, True)     # drawn nod / shake marks are an augmentation cue, not the NMS
STEP, PRE, HOLD = 0.04, 8, 22
W, H, TOP = 1800, 513, 40     # same size as every fig04 GIF (fig04_intensity_gif.W/H)
PANEL_W = W // 3
THEMES = ((C.SLIDE, INK, C.DIM, ""), ("#262626", INK, C.DIM, "_262626"),
          ("#FFFFFF", "#333333", "#E0E0E0", "_white"))


def bbox(svg_inner, margin=300, pad=14):
    w, h = A.AV_W + 2 * margin, A.AV_H + 2 * margin
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="{-margin} {-margin} {w} {h}">{svg_inner}</svg>')
    im = np.asarray(Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))))[..., 3]
    ys, xs = np.where(im > 10)
    return xs.min() - margin - pad, ys.min() - margin - pad, xs.max() - margin + pad, ys.max() - margin + pad


def make(name, code, text):
    seq, _, _ = A.simulate_emph(code, text, step=STEP)
    fr = [f for _, f, _, _ in seq if f is not None]
    full = [fr[0]] * PRE + fr + [fr[-1]] * HOLD
    panels = []
    for st, marks in zip(STYLES, CUE_MARKS):
        r = A.SvgRenderer(A.AV_W, A.AV_H)        # one renderer per panel: trails need history
        # head_cue only draws the dashed nod / shake marks (the renderer draws them even with face=0)
        src = full if marks else [{**f, "head_cue": None} for f in full]
        panels.append([A.render(f, style=st, renderer=r).svg(False) for f in src])
    boxes = [bbox(s) for p in panels for s in p[::3]]
    crop = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    s = min((PANEL_W - 60) / (crop[2] - crop[0]), (H - 2 * TOP) / (crop[3] - crop[1]))
    av_h = (crop[3] - crop[1]) * s
    av_w = (crop[2] - crop[0]) * s
    oy = (H - av_h) / 2
    for bg, ink, dim, suffix in THEMES:
        imgs = []
        for i in range(len(full)):
            el = [f'<rect width="{W}" height="{H}" fill="{bg}"/>']
            for j in (1, 2):
                el.append(C.line(j * PANEL_W, 40, j * PANEL_W, H - 40, color=dim, w=C.SW3))
            for j, p in enumerate(panels):
                inner = p[i].replace(f'"{C.SLIDE}"', f'"{bg}"').replace(f'"{INK}"', f'"{ink}"')
                el.append(A.place(inner, j * PANEL_W + (PANEL_W - av_w) / 2, oy, av_h, crop))
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                   f'width="{W}" height="{H}" viewBox="0 0 {W} {H}">' + "".join(el) + "</svg>")
            fr_im = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=W, height=H)))).convert("RGB")
            imgs.append(fr_im)
        pal = [im.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in imgs]
        out = OUT / f"figure_04_nms3_{name}{suffix}.gif"
        pal[0].save(out, save_all=True, append_images=pal[1:], duration=int(STEP * 1000), loop=0,
                    optimize=True, disposal=1)
        print("wrote", out.name, f"{W}x{H}, {len(imgs)} frames, {out.stat().st_size / 1e6:.1f} MB", flush=True)
        if suffix == "_white":
            n = len(imgs) - HOLD
            picks = [imgs[PRE + int(q * (n - PRE - 1))] for q in (0.3, 0.5, 0.7, 0.9)]
            sheet = Image.new("RGB", (W, H * 4))
            for m, im in enumerate(picks):
                sheet.paste(im, (0, H * m))
            sheet.thumbnail((1600, 4000))
            sheet.save(C.OUT / "previews" / f"figure_04_nms3_{name}_sheet.jpg", quality=85)


def main():
    for name in sys.argv[1:] or list(SETS):
        print(name, SETS[name], flush=True)
        make(name, *SETS[name])


if __name__ == "__main__":
    main()
