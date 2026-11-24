"""The VOVI avatar for figures: vovi_hud.sign.svgrender.SvgRenderer output, unchanged, on a
transparent background, plus presentation-only layers (glasses, recolouring for "active speaker").

What is the real renderer and what is presentation-only:
  real      every line of the face / body / hands, NMM channels, palm fill, hand halo, motion trail,
            depth, impact, neon modes, rest pose (player.rest_frame), dictionary clips, the HUD player
            (paper.make_figures._simulate = dictionary + translator + grammar + intensity + player)
  added     glasses drawn over the head (vector layer, positioned from the renderer's own head
            geometry), recolouring the avatar's lines (turn-taking highlight), synthetic arm poses that
            the dictionary has no clip for (holding a phone) - these are NOT sign output
"""
from __future__ import annotations

import math
import re
from dataclasses import replace

import numpy as np

import common as C
from vovi_hud.sign import keypoints as kp
from vovi_hud.sign import nmm as N
from vovi_hud.sign.svgrender import ACCENT as R_ACCENT
from vovi_hud.sign.svgrender import CARD, INK, NEON, PRESETS, SvgRenderer, Style

AV_W, AV_H = 360, 400           # renderer canvas (units)
STYLE = PRESETS["sketch"]       # the HUD default preset


def rest(nmm: dict | None = None, head=None) -> dict:
    from vovi_hud.sign.player import rest_frame
    fr = rest_frame()
    fr = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in fr.items()}
    if nmm is not None:
        fr["nmm"] = dict(nmm)
    if head is not None:
        fr["head"] = tuple(head)
    return fr


def with_face(frame: dict, nmm: dict | None = None, head=None, cue=None) -> dict:
    fr = dict(frame)
    if nmm is not None:
        fr["nmm"] = dict(nmm)
    if head is not None:
        fr["head"] = tuple(head)
    fr["head_cue"] = cue
    return fr


class Avatar:
    """One rendered avatar: inner SVG elements in the renderer's 360 x 400 frame + head geometry."""

    def __init__(self, inner: str, head_c, head_r, eye_shift, roll, mirror: bool, renderer: SvgRenderer):
        self.inner, self.c, self.r = inner, np.asarray(head_c), head_r
        self.shift, self.roll, self.mirror = np.asarray(eye_shift), roll, mirror
        self.R = renderer

    def P(self, x, y):
        """Head-frame point (unit = head radius, y down, eye-level features shifted with yaw) -> avatar units."""
        c, s = math.cos(self.roll), math.sin(self.roll)
        v = np.array([x, y]) + self.shift
        return self.c + self.r * np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])

    def glasses(self, color=C.ACCENT, w=None, display=False) -> str:
        """Glasses as a vector layer over the renderer's own eye positions (presentation-only)."""
        w = w or self.R.sw * 0.62
        out = []
        lens = []
        for sx in (1.0, -1.0):
            ex = 0.36 * sx * (-1 if self.mirror else 1)
            cxy = self.P(ex, -0.05)
            lw, lh = 0.47 * self.r, 0.33 * self.r
            out.append(C.rrect(cxy[0] - lw / 2, cxy[1] - lh / 2, lw, lh, lh * 0.38, color, w))
            lens.append(cxy)
        a, b = sorted(lens, key=lambda p: p[0])
        lw = 0.47 * self.r
        p, q = a + [lw / 2, -0.02 * self.r], b - [lw / 2, 0.02 * self.r]
        m = (p + q) / 2 - [0, 0.07 * self.r]
        out.append(C.path(f"M{C.f(p[0])},{C.f(p[1])} Q{C.f(m[0])},{C.f(m[1])} {C.f(q[0])},{C.f(q[1])}", color, w))
        # temples to the head outline (unshifted head circle)
        for lc, sgn in ((a, -1), (b, 1)):
            e = lc + [sgn * lw / 2, -0.06 * self.r]
            hx = self.c[0] + sgn * self.r * 0.985
            if (hx - e[0]) * sgn > 2:
                out.append(C.line(e[0], e[1], hx, e[1] - 0.04 * self.r, color, w))
        if display:      # the prototype's display: a small panel in front of the wearer's RIGHT eye
            rc = a if not self.mirror else b
            dw, dh = 0.40 * self.r, 0.26 * self.r
            out.append(C.rrect(rc[0] - dw / 2, rc[1] - 0.33 * self.r - dh, dw, dh, 4, color, w * 0.9, fill=color,
                               opacity=0.55))
        return "".join(out)

    def svg(self, glasses=False, display=False, gl_color=C.ACCENT) -> str:
        return self.inner + (self.glasses(gl_color, display=display) if glasses else "")


def _strip_bg(svg: str) -> str:
    body = svg[svg.index(">") + 1: svg.rindex("</svg>")]
    body = re.sub(r'^<rect width="[\d.]+" height="[\d.]+" fill="[^"]+"/>', "", body)
    body = re.sub(r'^<rect x="10" y="10"[^>]*/>', "", body)
    return body


def render(frame: dict | None, style: Style = STYLE, renderer: SvgRenderer | None = None, mirror=False,
           recolor: str | None = None, mask=C.SLIDE, neon: str = "") -> Avatar:
    """Render one frame with the project renderer; background removed (transparent).
    mask: colour that replaces the card colour the renderer uses to mask lines (hand halo, mouth
    interior) so they blend into the slide. recolor: draw the avatar's ink in this colour."""
    r = renderer or SvgRenderer(AV_W, AV_H, mirror=mirror)
    r.neon = neon
    svg = r.to_svg(frame, style)
    inner = _strip_bg(svg)
    inner = inner.replace(f'"{CARD}"', f'"{mask}"').replace('"#000000"', f'"{mask}"')
    if recolor:
        inner = inner.replace(f'"{INK}"', f'"{recolor}"').replace(f'"{R_ACCENT}"', f'"{recolor}"')
    c, rr = r._head_geom(frame["pose"], frame.get("face"))
    ch, (yaw, pitch, roll) = r._channels(frame)
    g = style.nmm_gain
    mx = -1.0 if r.mirror else 1.0
    shift = np.array([math.sin(np.clip(yaw * g, -1.2, 1.2)) * 0.55 * mx, math.sin(np.clip(pitch * g, -1.0, 1.0)) * 0.35])
    return Avatar(inner, c, rr, shift, roll * min(g, 1.5) * mx, r.mirror, r)


def render_seq(frames: list[dict], k: int, style: Style = STYLE, mirror=False, **kw) -> Avatar:
    """Frame k after feeding frames[:k] through one renderer (motion trail / impact need history)."""
    r = SvgRenderer(AV_W, AV_H, mirror=mirror)
    for fr in frames[:k]:
        r.to_svg(fr, style)
    return render(frames[k], style, renderer=r, **kw)


def ink_bbox(frame: dict, style: Style = STYLE, pad=12.0, **kw) -> tuple[float, float, float, float]:
    """Bounding box (x0, y0, x1, y1) of the drawn avatar in renderer units (rasterised alpha)."""
    import io

    import resvg_py
    from PIL import Image
    a = render(frame, style, **kw)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{AV_W}" height="{AV_H}" viewBox="0 0 {AV_W} {AV_H}">{a.svg(True)}</svg>'
    im = np.asarray(Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))))[..., 3]
    ys, xs = np.where(im > 10)
    return xs.min() - pad, ys.min() - pad, xs.max() + pad, ys.max() + pad


def place(av_svg: str, x: float, y: float, h: float, crop=(0, 0, AV_W, AV_H)) -> str:
    """Put an avatar (renderer units) so that the crop box's top-left lands at (x, y) and its
    height becomes h canvas units."""
    x0, y0, x1, y1 = crop
    s = h / (y1 - y0)
    return C.group(av_svg, x - x0 * s, y - y0 * s, s)


# ------------------------------------------------------------------ the HUD player (real sign output)
def simulate(code: str, text: str):
    from paper.make_figures import _simulate
    return _simulate(code, text)


def simulate_emph(code: str, text: str, word_emph=None, step: float = 0.04):
    """paper.make_figures._simulate with the voice emphasis passed to intensity.apply (as the HUD
    does with AudioPipeline.emphasis): [(t, frame, token_label, intensity)]."""
    from vovi_hud.lang import PROFILES
    from vovi_hud.sign import intensity
    from vovi_hud.sign import player as PL
    from vovi_hud.sign.dictionary import SignDictionary
    prof = PROFILES[code]()
    tr = prof.make_translator(SignDictionary(prof.sign_dir).load())
    tokens = intensity.apply(text, tr.translate(text), code, word_emph=word_emph)
    g = prof.classify(text)
    clock = [1000.0]
    real = PL.time.monotonic
    PL.time.monotonic = lambda: clock[0]
    try:
        pl = PL.SignPlayer()
        pl.lang = code
        pl.enqueue(tokens, 1, g)
        total = sum(i.duration for i in pl.queue) / pl.speed
        out, t = [], 0.0
        while t < total + 0.1:
            fr, tok, _ = pl.tick()
            out.append((t, fr, tok.label if tok is not None else None, tok.intensity if tok is not None else 1.0))
            clock[0] += step
            t += step
    finally:
        PL.time.monotonic = real
    return out, tokens, g


def sign_frames(code: str, text: str):
    """(frames, labels) of the whole signed sentence, as the HUD would play it."""
    seq, toks, g = simulate(code, text)
    return [fr for _, fr, _ in seq if fr is not None], [lab for _, fr, lab in seq if fr is not None], g


def pick(code: str, text: str, label: str | None = None, q: float = 0.5):
    """(frames, index) of the q-quantile frame inside token `label` (default: last token)."""
    frames, labels, g = sign_frames(code, text)
    spans: dict[str, list[int]] = {}
    for i, lab in enumerate(labels):
        if lab is not None:
            spans.setdefault(lab, []).append(i)
    lab = label if label in spans else list(spans)[-1]
    idx = spans[lab]
    return frames, idx[int(q * (len(idx) - 1))], g


def dictionary_clip(gloss: str, lang: str = "ko"):
    """The dictionary's SignClip for a gloss (data/signs or data/signs_asl)."""
    from vovi_hud.lang import PROFILES
    from vovi_hud.sign.dictionary import read_clip, safe_name
    return read_clip(PROFILES[lang]().sign_dir / f"{safe_name(gloss)}.json")


# ------------------------------------------------------------------ presentation-only poses
def phone_pose(base: dict, hand_src: dict | None = None) -> tuple[dict, np.ndarray]:
    """Rest pose with the signer's RIGHT forearm raised in front of the chest (holding a phone).
    NOT a sign: a synthetic arm pose for the 'external display' illustration. Returns (frame,
    phone centre in normalised coordinates)."""
    fr = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in base.items()}
    pose = fr["pose"].copy()
    sh = pose[kp.R_SH, :2]
    el = sh + np.array([-0.06, 0.62])
    wr = el + np.array([0.30, -0.30])
    pose[kp.R_EL, :2], pose[kp.R_WR, :2] = el, wr
    pose[kp.R_WR, 2] = -0.4
    fr["pose"] = pose
    if hand_src is not None and hand_src.get("rh") is not None:
        h = hand_src["rh"].copy()
        h[:, :2] += wr - h[0, :2]
        fr["rh"] = h
    else:
        fr["rh"] = None
    return fr, wr + np.array([0.10, -0.22])
