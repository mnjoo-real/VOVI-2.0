"""Same sign, different meaning: comparison GIFs of the real HUD sign output for the SLP slide.

    .venv/bin/python results/presentation_figures/scripts/fig04_intensity_gif.py [set ...]

Every avatar is the real HUD player output (avatar.simulate_emph = dictionary + translator +
grammar + intensity.apply + SignPlayer), the research avatar as the HUD draws it (no glasses),
all panels of a set played in sync. Degree words are not signed on their own: their meaning moves
into the sign they modify (intensity.py: 매우 x1.35, 조금 x0.7) - bigger / smaller path, longer /
shorter sign, and for 매우 puffed cheeks ({양쪽볼부풀림}, 국립국어원 『한국수어 문법』 2021 p.207).
Sentence type is carried by the face and head only (grammar.py: yes/no question = brows raised,
eyes wide, chin in; negation = head shake, brows down, mouth corners down).

Presentation-only layer: a bar under each avatar whose length is the sign intensity (intensity
sets only). No text: labels go in the slide.

SETS (panels left -> right), chosen from a survey of 26 adjectives for the clearest difference
(palm path / extent of the moving hand, renderer units):
  hot          덥다 | 매우 덥다                 cheeks; path +10 %
  high         높다 | 매우 높다                 path +37 %, extent +16 %
  long         길다 | 매우 길다                 path +38 %
  cold         춥다 | 매우 춥다                 extent +18 %
  small        작다 | 매우 작다                 'very small' is made SMALLER (extent -25 %): degree is
                                               not just "bigger", it follows the sign's meaning
  many         조금 많다 | 많다                 'a little' = smaller (extent -30 %)
  pain3        조금 아프다 | 아프다 | 매우 아프다   path 160 / 197 / 222, extent 83 / 103 / 107
  hard3        조금 힘들다 | 힘들다 | 매우 힘들다   path 177 / 195 / 237, extent 166 / 177 / 189
  wide3        조금 넓다 | 넓다 | 매우 넓다       path 196 / 206 / 250, extent 95 / 100 / 110
  sentence     덥다 | 덥다? | 안 덥다            statement / question (same hands, face only) / negation (head shake, frown + 안 sign)

Output, results/presentation_figures/04_sign_language_translator/figure_04_cmp_<set><suffix>.gif:
  ""        on #212121 (design-guideline slide colour)
  _262626   on #262626 (the colour the slide screenshot shows)
  _white    on #FFFFFF, avatar ink #333333
"""
from __future__ import annotations

import io
import sys

import numpy as np
import resvg_py
from PIL import Image

import avatar as A
import common as C
from vovi_hud.sign.svgrender import INK

OUT = C.OUT / "04_sign_language_translator"
SETS = {
    "hot": ["덥다", "매우 덥다"],
    "high": ["높다", "매우 높다"],
    "long": ["길다", "매우 길다"],
    "cold": ["춥다", "매우 춥다"],
    "small": ["작다", "매우 작다"],
    "many": ["조금 많다", "많다"],
    "sentence": ["덥다", "덥다?", "안 덥다"],
    # three degrees side by side: the words where 조금 < 보통 < 매우 is monotonic in the survey
    "pain3": ["조금 아프다", "아프다", "매우 아프다"],
    "hard3": ["조금 힘들다", "힘들다", "매우 힘들다"],
    "wide3": ["조금 넓다", "넓다", "매우 넓다"],
}
STEP = 0.04                 # player tick = GIF frame (25 fps)
PRE, HOLD = 8, 22           # frames of rest before / hold after the longest sign
W, H = 1800, 513            # every GIF the same size (canvas units = GIF pixels); panels = W / n
TOP, GAP_BAR, BOTTOM = 40, 60, 50
BAR_MAX = 300               # intensity bar length at x1.35
THEMES = ((C.SLIDE, INK, C.DIM, ""), ("#262626", INK, C.DIM, "_262626"),
          ("#FFFFFF", "#333333", "#E0E0E0", "_white"))


def ink_bbox(frame, pad=14, margin=300):
    """Drawn extent in renderer units, rasterised on a canvas `margin` larger on every side
    (avatar.ink_bbox clips at the 360 x 400 renderer canvas; spread arms / low hands leave it)."""
    a = A.render(frame).svg(False)
    w, h = A.AV_W + 2 * margin, A.AV_H + 2 * margin
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="{-margin} {-margin} {w} {h}">{a}</svg>')
    im = np.asarray(Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))))[..., 3]
    ys, xs = np.where(im > 10)
    return xs.min() - margin - pad, ys.min() - margin - pad, xs.max() - margin + pad, ys.max() - margin + pad


def run(text, code="ko"):
    seq, toks, _ = A.simulate_emph(code, text, step=STEP)
    frames = [fr for _, fr, _, _ in seq if fr is not None]
    k = max((t.intensity for t in toks), default=1.0)
    return frames, k


def make(name: str, texts: list[str], code: str = "ko", tag: str = "cmp", show_bars: bool = True):
    """tag 'cmp': KSL sets above; fig04_rylo_gif.py calls it with code 'en', tag 'asl' (ASL)."""
    runs = [run(t, code) for t in texts]
    ks = [k for _, k in runs]
    bars = show_bars and any(abs(k - 1) > 1e-6 for k in ks)
    n = max(len(f) for f, _ in runs)
    seqs = [[f[0]] * PRE + f + [f[-1]] * (n - len(f) + HOLD) for f, _ in runs]

    # one crop for all panels (same scale so sizes compare)
    boxes = [ink_bbox(fr) for full in seqs for fr in full[::2]]
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
    crop = (x0, y0, x1, y1)
    PANEL_W = W / len(texts)
    room_h = H - TOP - (GAP_BAR + BOTTOM if bars else TOP)
    s = min((PANEL_W - 60) / (x1 - x0), room_h / (y1 - y0))
    av_w, av_h = (x1 - x0) * s, (y1 - y0) * s
    oy = TOP + (room_h - av_h) / 2
    bar_y = H - BOTTOM

    sides = []
    for full in seqs:
        r = A.SvgRenderer(A.AV_W, A.AV_H)          # one renderer per panel: motion trail needs history
        sides.append([A.render(fr, renderer=r).svg(False) for fr in full])

    for bg, ink, dim, suffix in THEMES:
        imgs = []
        for i in range(len(seqs[0])):
            el = [f'<rect width="{W}" height="{H}" fill="{bg}"/>']
            for j in range(1, len(texts)):
                el.append(C.line(j * PANEL_W, 40, j * PANEL_W, H - 40, color=dim, w=C.SW3))
            for j, (svgs, k) in enumerate(zip(sides, ks)):
                ox = j * PANEL_W + (PANEL_W - av_w) / 2
                inner = svgs[i].replace(f'"{C.SLIDE}"', f'"{bg}"').replace(f'"{INK}"', f'"{ink}"')
                el.append(A.place(inner, ox, oy, av_h, crop))
                if bars:
                    cx = j * PANEL_W + PANEL_W / 2
                    L = BAR_MAX * min(k, 1.35) / 1.35
                    el.append(C.line(cx - BAR_MAX / 2, bar_y, cx + BAR_MAX / 2, bar_y, color=dim, w=10))
                    el.append(C.line(cx - BAR_MAX / 2, bar_y, cx - BAR_MAX / 2 + L, bar_y, color=C.ACCENT, w=10))
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                   f'width="{W}" height="{H}" viewBox="0 0 {W} {H}">' + "".join(el) + "</svg>")
            png = bytes(resvg_py.svg_to_bytes(svg_string=svg, width=W, height=H))
            imgs.append(Image.open(io.BytesIO(png)).convert("RGB"))
        pal = [im.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in imgs]
        out = OUT / f"figure_04_{tag}_{name}{suffix}.gif"
        OUT.mkdir(parents=True, exist_ok=True)
        pal[0].save(out, save_all=True, append_images=pal[1:], duration=int(STEP * 1000), loop=0,
                    optimize=True, disposal=1)
        print("wrote", out.name, f"{W}x{H}, {len(imgs)} frames, {out.stat().st_size / 1e6:.1f} MB")
        if not suffix:   # contact sheet: 4 moments of the dark version, stacked
            picks = [imgs[int(q * (len(imgs) - HOLD - 1))] for q in (0.35, 0.5, 0.65, 0.8)]
            sheet = Image.new("RGB", (W, H * 4))
            for m, im in enumerate(picks):
                sheet.paste(im, (0, H * m))
            sheet.thumbnail((1600, 4000))
            sheet.save(C.OUT / "previews" / f"figure_04_{tag}_{name}_sheet.jpg", quality=85)


def main():
    names = sys.argv[1:] or list(SETS)
    for name in names:
        print(name, SETS[name])
        make(name, SETS[name])


if __name__ == "__main__":
    main()
