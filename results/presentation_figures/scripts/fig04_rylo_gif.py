"""VOVI vs Rylo Translate (sign.mt): same English sentences, both in ASL - VOVI on top, Rylo underneath.

    .venv/bin/python results/presentation_figures/scripts/fig04_rylo_gif.py [set ...]

Top row: VOVI's ASL output for the English text (profile 'en': ASL Citizen dictionary + grammar_en +
intensity), rendered by fig04_intensity_gif.make(..., code="en", tag="asl") into
figure_04_asl_<set><suffix>.gif, so both systems get the same input and the same target language.
Bottom row: what https://rylo.com/sign/translate/ shows for the English version of the same
sentences. The page draws the .pose file returned by the public sign.mt endpoint
spoken_text_to_signed_pose (spoken=en, signed=ase, American Sign Language; Rylo has no Korean Sign
Language), so the pose is fetched from that endpoint (cached in 04_sign_language_translator/rylo_pose/)
and drawn here with the file's own limbs and colours, as the site's skeleton viewer does. Both
are 25 fps; the shorter row holds its last frame. No text: labels go in the slide.
"""
from __future__ import annotations

import subprocess
import sys
import urllib.parse

import numpy as np
from PIL import Image, ImageDraw, ImageSequence
from pose_format import Pose

import common as C
import fig04_intensity_gif as FI

OUT = C.OUT / "04_sign_language_translator"
CACHE = OUT / "rylo_pose"
API = "https://us-central1-sign-mt.cloudfunctions.net/spoken_text_to_signed_pose"
SETS = {   # same order as fig04_intensity_gif.SETS, English as typed into Rylo
    "hot": ["hot", "very hot"],
    "high": ["high", "very high"],
    "long": ["long", "very long"],
    "cold": ["cold", "very cold"],
    "small": ["small", "very small"],
    "sentence": ["It is hot.", "Is it hot?", "It is not hot."],
    "pain3": ["a little painful", "painful", "very painful"],
    "hard3": ["a little hard", "hard", "very hard"],
    "wide3": ["a little wide", "wide", "very wide"],
    # four sentences where the face carries the grammar and Rylo's face does not move with it
    # (measured on the Rylo poses: 'very hot' has the same brows / mouth / face width as 'hot';
    # brows not raised for the yes/no or lowered for the wh-question; 'I don't understand.' has
    # the smallest head-turn range of all candidates, i.e. no negation head shake)
    "four": ["very hot", "Are you tired?", "I don't understand.", "Where is the bathroom?"],
}
SS = 3                     # supersampling for anti-aliased lines
LINE = 4                   # line width in output pixels
THEMES = ((C.SLIDE, ""), ("#262626", "_262626"), ("#FFFFFF", "_white"))


def fetch(text: str) -> Pose:
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / (text.lower().replace(" ", "_").strip(".?") + ("_q" if "?" in text else "") + ".pose")
    if not f.exists():
        q = urllib.parse.urlencode({"text": text, "spoken": "en", "signed": "ase"})
        # curl, not urllib: the framework Python on this Mac has no CA bundle
        subprocess.run(["curl", "-sf", "--max-time", "90", "-o", str(f), f"{API}?{q}"], check=True)
    return Pose.read(f.read_bytes())


def segments(pose: Pose):
    """[(frame) -> list of (p0, p1, rgb)] using the header's limbs and colours."""
    data = pose.body.data[:, 0]                       # (T, P, 3) masked
    conf = pose.body.confidence[:, 0]
    segs, off = [], 0
    for c in pose.header.components:
        cols = np.asarray(c.colors).reshape(-1, 3)
        for i, (a, b) in enumerate(c.limbs):
            segs.append((off + a, off + b, tuple(int(v) for v in cols[i % len(cols)])))
        off += len(c.points)
    xy = np.asarray(data.filled(np.nan))[..., :2]
    xy[conf <= 0] = np.nan
    return xy, segs


def draw(xy, segs, crop, scale, size, bg):
    W, H = size
    im = Image.new("RGB", (W * SS, H * SS), bg)
    d = ImageDraw.Draw(im)
    x0, y0, ox, oy = crop[0], crop[1], (W - (crop[2] - crop[0]) * scale) / 2, (H - (crop[3] - crop[1]) * scale) / 2
    for a, b, col in segs:
        p, q = xy[a], xy[b]
        if np.isnan(p).any() or np.isnan(q).any():
            continue
        P = ((ox + (p[0] - x0) * scale) * SS, (oy + (p[1] - y0) * scale) * SS)
        Q = ((ox + (q[0] - x0) * scale) * SS, (oy + (q[1] - y0) * scale) * SS)
        d.line([P, Q], fill=col, width=LINE * SS)
    return im.resize((W, H), Image.LANCZOS)


def gif_frames(path):
    with Image.open(path) as g:
        return [f.convert("RGB") for f in ImageSequence.Iterator(g)]


def make(name: str, texts: list[str]):
    FI.make(name, texts, code="en", tag="asl", show_bars=name != "four")   # bars only for degree sets
    poses = [segments(fetch(t)) for t in texts]
    allxy = np.concatenate([xy.reshape(-1, 2) for xy, _ in poses])
    crop = (*np.nanmin(allxy, 0) - 10, *np.nanmax(allxy, 0) + 10)
    for bg, suffix in THEMES:
        top = gif_frames(OUT / f"figure_04_asl_{name}{suffix}.gif")
        W, H = top[0].size
        PANEL_W = W // len(texts)                    # same panel grid as the VOVI row
        size = (PANEL_W, H)
        scale = min((PANEL_W - 60) / (crop[2] - crop[0]), (H - 60) / (crop[3] - crop[1]))
        n = max(len(top), *(len(xy) + 8 for xy, _ in poses))
        dim = C.DIM if suffix != "_white" else "#E0E0E0"
        imgs = []
        for i in range(n):
            im = Image.new("RGB", (W, 2 * H), bg)
            im.paste(top[min(i, len(top) - 1)], (0, 0))
            for j, (xy, segs) in enumerate(poses):
                k = min(max(i - 8, 0), len(xy) - 1)     # same 8-frame rest as the VOVI row
                im.paste(draw(xy[k], segs, crop, scale, size, bg), (j * PANEL_W, H))
            d = ImageDraw.Draw(im)
            d.line([(60, H), (W - 60, H)], fill=dim, width=2)
            for j in range(1, len(texts)):
                d.line([(j * PANEL_W, H + 40), (j * PANEL_W, 2 * H - 40)], fill=dim, width=3)
            imgs.append(im)
        pal = [im.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in imgs]
        out = OUT / f"figure_04_vs_rylo_{name}{suffix}.gif"
        pal[0].save(out, save_all=True, append_images=pal[1:], duration=40, loop=0, optimize=True, disposal=1)
        print("wrote", out.name, f"{W}x{2 * H}, {n} frames, {out.stat().st_size / 1e6:.1f} MB")
        if not suffix:
            picks = [imgs[int(q * (n - 1))] for q in (0.3, 0.5, 0.7)]
            sheet = Image.new("RGB", (W, 2 * H * 3))
            for m, im in enumerate(picks):
                sheet.paste(im, (0, 2 * H * m))
            sheet.thumbnail((1600, 4000))
            sheet.save(C.OUT / "previews" / f"figure_04_vs_rylo_{name}_sheet.jpg", quality=85)


def main():
    for name in sys.argv[1:] or list(SETS):
        print(name, SETS[name])
        make(name, SETS[name])


if __name__ == "__main__":
    main()
