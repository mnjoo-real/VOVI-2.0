"""Shared style, SVG primitives and export for the ISEF presentation figures.

Every figure is built as one SVG (viewBox in "slide units", 1920 x 1080 for a 16:9 figure) and
exported twice: the .svg itself and an RGBA .png rendered by resvg (transparent background,
anti-aliased, 3840 px wide for a full-slide figure). No <text> element is ever written: all
words are added later in Google Slides.

Icons drawn here (person-free): arrows, glasses, HUD frames, mic, camera, phone, waveform,
vibration marks, motors. People are always the project's own avatar (avatar.py).
"""
from __future__ import annotations

import base64
import io
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent                                 # results/presentation_figures
ROOT = OUT.parents[1]                             # repo root
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import resvg_py  # noqa: E402
from PIL import Image  # noqa: E402

# ------------------------------------------------------------------ palette (design guideline)
SLIDE = "#212121"        # target slide background (never drawn as a background)
ACCENT = "#47C7DB"       # primary accent (cyan)
LINE = "#D5D5D5"         # primary outline
LINE2 = "#808080"        # secondary outline
TRAJ = "#62A3FF"         # motion trajectory
DIM = "#4A4A4A"          # tertiary (inactive) - between slide and LINE2

# stroke widths in slide units (1920-wide canvas)
SW = 5.0                 # primary outline
SW2 = 3.5                # secondary outline
SW3 = 2.5                # fine detail
FULL_W, FULL_H = 1920, 1080
PNG_W = 3840             # full-slide PNG width (3840 x 2160)


def f(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def pts(p) -> str:
    return " ".join(f"{f(x)},{f(y)}" for x, y in p)


# ------------------------------------------------------------------ primitives (return SVG strings)
def line(x1, y1, x2, y2, color=LINE, w=SW, dash=None, opacity=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' opacity="{opacity}"' if opacity is not None else ""
    return (f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="{color}" stroke-width="{f(w)}" '
            f'stroke-linecap="round"{d}{o}/>')


def path(d, color=LINE, w=SW, fill="none", dash=None, opacity=None, join="round"):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' opacity="{opacity}"' if opacity is not None else ""
    sw = f' stroke="{color}" stroke-width="{f(w)}"' if color else ""
    return (f'<path d="{d}" fill="{fill}"{sw} stroke-linecap="round" stroke-linejoin="{join}"{ds}{o}/>')


def poly(p, color=LINE, w=SW, closed=False, fill="none", dash=None, opacity=None):
    tag = "polygon" if closed else "polyline"
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' opacity="{opacity}"' if opacity is not None else ""
    return (f'<{tag} points="{pts(p)}" fill="{fill}" stroke="{color}" stroke-width="{f(w)}" '
            f'stroke-linecap="round" stroke-linejoin="round"{ds}{o}/>')


def circle(cx, cy, r, color=LINE, w=SW, fill="none", dash=None, opacity=None):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' opacity="{opacity}"' if opacity is not None else ""
    st = f' stroke="{color}" stroke-width="{f(w)}"' if color else ""
    return f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{fill}"{st}{ds}{o}/>'


def dot(cx, cy, r, color=ACCENT, opacity=None):
    return circle(cx, cy, r, color=None, fill=color, opacity=opacity)


def rrect(x, y, w, h, r=24, color=LINE2, sw=SW2, fill="none", dash=None, opacity=None):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' opacity="{opacity}"' if opacity is not None else ""
    st = f' stroke="{color}" stroke-width="{f(sw)}"' if color else ""
    return (f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(r)}" fill="{fill}"{st}'
            f' stroke-linejoin="round"{ds}{o}/>')


def group(inner: str, tx=0.0, ty=0.0, s=1.0, opacity=None) -> str:
    o = f' opacity="{opacity}"' if opacity is not None else ""
    return f'<g transform="translate({f(tx)} {f(ty)}) scale({f(s)})"{o}>{inner}</g>'


_CLIP_N = [0]


def clipped(inner: str, x, y, w, h, r=0.0) -> str:
    """inner, clipped to a rounded rectangle (e.g. an avatar inside a HUD panel)."""
    _CLIP_N[0] += 1
    cid = f"clip{_CLIP_N[0]}"
    return (f'<defs><clipPath id="{cid}"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(r)}"/>'
            f'</clipPath></defs><g clip-path="url(#{cid})">{inner}</g>')


def image(png_bytes: bytes, x, y, w, h, opacity=None) -> str:
    o = f' opacity="{opacity}"' if opacity is not None else ""
    b = base64.b64encode(png_bytes).decode()
    return (f'<image x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" preserveAspectRatio="none"{o} '
            f'href="data:image/png;base64,{b}"/>')


def png_bytes(arr: np.ndarray) -> bytes:
    """uint8 RGB/RGBA array -> PNG bytes."""
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG", optimize=True)
    return buf.getvalue()


# ------------------------------------------------------------------ arrows (open chevron heads, round caps)
def chevron(tip, direction, size=22, color=ACCENT, w=SW):
    """Open arrow head ('>') at tip pointing along direction."""
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d) + 1e-9
    n = np.array([-d[1], d[0]])
    t = np.asarray(tip, float)
    a, b = t - d * size + n * size * 0.75, t - d * size - n * size * 0.75
    return poly([a, t, b], color=color, w=w)


def arrow(x1, y1, x2, y2, color=ACCENT, w=SW, head=22, dash=None, both=False, gap=None):
    """Straight arrow. gap=(g0, g1): leave the stretch between fractions g0..g1 empty (room for a label)."""
    p, q = np.array([x1, y1], float), np.array([x2, y2], float)
    out = []
    if gap:
        g0, g1 = gap
        m0, m1 = p + (q - p) * g0, p + (q - p) * g1
        out += [line(*p, *m0, color=color, w=w, dash=dash), line(*m1, *q, color=color, w=w, dash=dash)]
    else:
        out.append(line(*p, *q, color=color, w=w, dash=dash))
    out.append(chevron(q, q - p, head, color, w))
    if both:
        out.append(chevron(p, p - q, head, color, w))
    return "".join(out)


def curved_arrow(p, c, q, color=ACCENT, w=SW, head=20, dash=None, both=False):
    """Quadratic curve p -> q with control c, chevron at q (and p if both)."""
    d = f"M{f(p[0])},{f(p[1])} Q{f(c[0])},{f(c[1])} {f(q[0])},{f(q[1])}"
    out = path(d, color=color, w=w, dash=dash)
    out += chevron(q, np.subtract(q, c), head, color, w)
    if both:
        out += chevron(p, np.subtract(p, c), head, color, w)
    return out


# ------------------------------------------------------------------ icons
def glasses_icon(cx, cy, s=1.0, color=ACCENT, w=SW, display=False):
    """Front view of a pair of glasses, width ~ 200 s. display: the right-eye display module of the
    VOVI prototype (a small panel in front of the wearer's right eye = viewer's left lens)."""
    lw, lh, gap = 80 * s, 52 * s, 22 * s
    out = []
    for sx in (-1, 1):
        x0 = cx + sx * (gap / 2) - (lw if sx < 0 else 0)
        out.append(rrect(x0, cy - lh / 2, lw, lh, 18 * s, color, w))
        tx = cx + sx * (gap / 2 + lw)
        out.append(line(tx, cy - lh * 0.25, tx + sx * 18 * s, cy - lh * 0.35, color, w))
    out.append(path(f"M{f(cx - gap / 2)},{f(cy - lh * 0.15)} Q{f(cx)},{f(cy - lh * 0.42)} {f(cx + gap / 2)},{f(cy - lh * 0.15)}",
                    color, w))
    if display:
        x0 = cx - gap / 2 - lw
        out.append(rrect(x0 + lw * 0.18, cy - lh * 0.95, lw * 0.64, lh * 0.42, 6 * s, color, w * 0.8, fill=ACCENT,
                         opacity=None))
    return "".join(out)


def mic_icon(cx, cy, s=1.0, color=ACCENT, w=SW):
    """Microphone (capsule + cradle + stand), height ~ 150 s."""
    cw, ch = 46 * s, 82 * s
    out = [rrect(cx - cw / 2, cy - 75 * s, cw, ch, cw / 2, color, w)]
    out.append(path(f"M{f(cx - 40 * s)},{f(cy - 20 * s)} Q{f(cx - 40 * s)},{f(cy + 38 * s)} {f(cx)},{f(cy + 38 * s)} "
                    f"Q{f(cx + 40 * s)},{f(cy + 38 * s)} {f(cx + 40 * s)},{f(cy - 20 * s)}", color, w))
    out.append(line(cx, cy + 38 * s, cx, cy + 66 * s, color, w))
    out.append(line(cx - 26 * s, cy + 70 * s, cx + 26 * s, cy + 70 * s, color, w))
    return "".join(out)


def camera_icon(cx, cy, s=1.0, color=ACCENT, w=SW):
    """Video camera: body + lens cone, width ~ 170 s."""
    out = [rrect(cx - 85 * s, cy - 48 * s, 120 * s, 96 * s, 18 * s, color, w)]
    out.append(poly([(cx + 35 * s, cy - 14 * s), (cx + 85 * s, cy - 40 * s), (cx + 85 * s, cy + 40 * s),
                     (cx + 35 * s, cy + 14 * s)], color, w, closed=True))
    out.append(circle(cx - 25 * s, cy, 20 * s, color, w * 0.8))
    return "".join(out)


def phone_icon(cx, cy, s=1.0, color=ACCENT, w=SW, angle=0.0, screen_lines=True):
    """Smartphone, 70 x 128 at s = 1, rotated by angle (deg)."""
    pw, ph = 70 * s, 128 * s
    inner = [rrect(-pw / 2, -ph / 2, pw, ph, 12 * s, color, w)]
    inner.append(line(-10 * s, -ph / 2 + 12 * s, 10 * s, -ph / 2 + 12 * s, color, w * 0.6))
    if screen_lines:
        for k, ww in enumerate((0.62, 0.48, 0.56)):
            y = -ph * 0.18 + k * 20 * s
            inner.append(line(-pw * ww / 2, y, pw * ww / 2, y, color, w * 0.6, opacity=0.8))
    return f'<g transform="translate({f(cx)} {f(cy)}) rotate({f(angle)})">' + "".join(inner) + "</g>"


def text_lines(x, y, widths, gap=26, color=LINE, w=SW, colors=None, ws=None):
    """Stand-in for text: horizontal round-capped bars (no glyphs)."""
    out = []
    for i, ww in enumerate(widths):
        c = colors[i] if colors else color
        lw = ws[i] if ws else w
        out.append(line(x, y + i * gap, x + ww, y + i * gap, c, lw))
    return "".join(out)


def speech_bubble(x, y, w, h, color=LINE, sw=SW, tail="left"):
    """Rounded speech bubble with a tail under its left or right quarter."""
    r = min(28, h / 3)
    tx = x + w * (0.22 if tail == "left" else 0.78)
    s = 1 if tail == "left" else -1
    bottom = (f"L{f(tx + s * 30)},{f(y + h)} L{f(tx - s * 6)},{f(y + h + 34)} L{f(tx)},{f(y + h)}" if tail == "left"
              else f"L{f(tx)},{f(y + h)} L{f(tx - s * 6)},{f(y + h + 34)} L{f(tx + s * 30)},{f(y + h)}")
    d = (f"M{f(x + r)},{f(y)} L{f(x + w - r)},{f(y)} Q{f(x + w)},{f(y)} {f(x + w)},{f(y + r)} "
         f"L{f(x + w)},{f(y + h - r)} Q{f(x + w)},{f(y + h)} {f(x + w - r)},{f(y + h)} "
         f"{bottom} L{f(x + r)},{f(y + h)} Q{f(x)},{f(y + h)} {f(x)},{f(y + h - r)} "
         f"L{f(x)},{f(y + r)} Q{f(x)},{f(y)} {f(x + r)},{f(y)} Z")
    return path(d, color, sw)


def sound_waves(x, y, s=1.0, color=ACCENT, w=SW, n=3, direction=1, opacity_step=0.0):
    """Concentric arcs leaving a point (speech / sound), opening toward direction (+1 right, -1 left)."""
    out = []
    for k in range(n):
        r = (22 + 20 * k) * s
        a0, a1 = math.radians(-38), math.radians(38)
        p = (x + direction * r * math.cos(a0), y + r * math.sin(a0))
        q = (x + direction * r * math.cos(a1), y + r * math.sin(a1))
        sweep = 1 if direction > 0 else 0
        o = 1.0 - opacity_step * k
        out.append(f'<path d="M{f(p[0])},{f(p[1])} A{f(r)},{f(r)} 0 0 {sweep} {f(q[0])},{f(q[1])}" fill="none" '
                   f'stroke="{color}" stroke-width="{f(w)}" stroke-linecap="round" opacity="{f(o)}"/>')
    return "".join(out)


def vibration_marks(x, y, s=1.0, color=ACCENT, w=SW, n=2, direction=1, amp=1.0):
    """Short zig-zag 'buzz' marks beside a point (haptic cue); amp 0..1 scales size and opacity."""
    out = []
    for k in range(n):
        x0 = x + direction * (14 + 16 * k) * s
        h = (16 + 10 * k) * s * (0.5 + 0.5 * amp)
        zz = [(x0, y - h), (x0 + direction * 6 * s, y - h / 3), (x0 - direction * 2 * s, y + h / 3),
              (x0 + direction * 4 * s, y + h)]
        out.append(poly(zz, color, w * (0.6 + 0.4 * amp), opacity=f(0.35 + 0.65 * amp)))
    return "".join(out)


def waveform(x, y, w, h, samples: np.ndarray, color=LINE, sw=SW3, highlight=None, hl_color=ACCENT,
             bars: int = 120, gapf=0.45):
    """Real audio drawn as a bar envelope (RMS per bar), centred on y; highlight = list of (t0, t1)
    fractions of the duration to draw in hl_color."""
    n = len(samples)
    edges = np.linspace(0, n, bars + 1).astype(int)
    env = np.array([np.sqrt(np.mean(samples[a:b] ** 2)) if b > a else 0 for a, b in zip(edges[:-1], edges[1:])])
    env = env / (env.max() + 1e-9)
    env = np.maximum(env, 0.02)
    bw = w / bars
    out = []
    for i, e in enumerate(env):
        cx = x + (i + 0.5) * bw
        fr = (i + 0.5) / bars
        col = hl_color if highlight and any(a <= fr <= b for a, b in highlight) else color
        hh = max(e * h / 2, sw * 0.4)
        out.append(line(cx, y - hh, cx, y + hh, col, max(1.0, bw * (1 - gapf))))
    return "".join(out)


def motor_symbol(cx, cy, s=1.0, color=ACCENT, w=SW, fill="none", dash=None):
    """Coin vibration motor (top view = small disc in a cup): circle with a centre dot."""
    out = circle(cx, cy, 15 * s, color, w, fill=fill, dash=dash)
    if not dash:
        out += dot(cx, cy, 4.5 * s, color if fill == "none" else SLIDE)
    return out


def mic_dot(cx, cy, s=1.0, color=LINE, w=SW3):
    """Microphone port (top view): small ring with a dot."""
    return circle(cx, cy, 9 * s, color, w) + dot(cx, cy, 3.2 * s, color)


def head_top(cx, cy, s=1.0, color=LINE, w=SW, glasses=True, gl_color=ACCENT, theta_deg=0.0):
    """Top view of the wearer's head (nose = front = up), with the glasses frame (front bar + two
    temples ending at the ears). Returns (svg, geometry dict in canvas units). Positions of mics and
    motors follow hardware/glasses/drawings/mic_motor_layout.svg (scaled; mics at the hinge and at
    the ear bend of each temple, motor on the inner temple in front of the ear)."""
    rx, ry = 112 * s, 150 * s
    out = [f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(rx)}" ry="{f(ry)}" fill="none" stroke="{color}" '
           f'stroke-width="{f(w)}"/>']
    out.append(path(f"M{f(cx - 16 * s)},{f(cy - ry + 3 * s)} Q{f(cx)},{f(cy - ry - 26 * s)} {f(cx + 16 * s)},{f(cy - ry + 3 * s)}",
                    color, w))                                                         # nose
    for sx in (-1, 1):                                                                 # ears
        out.append(path(f"M{f(cx + sx * rx * 0.995)},{f(cy + 30 * s)} Q{f(cx + sx * (rx + 22 * s))},{f(cy + 50 * s)} "
                        f"{f(cx + sx * rx * 0.985)},{f(cy + 72 * s)}", color, w))
    # mic_motor_layout.svg: head ellipse c=(340,250) rx 112 ry 150; temples x = 216 / 464, y 98..292;
    # mics at y 118 / 284 (x 206 / 474), motors y 246..268 (centre 257); front bar y ~ 98.
    k = s
    geo = {"c": (cx, cy), "rx": rx, "ry": ry}
    tx = 124 * k
    y_front, y_end = cy - 152 * k, cy + 42 * k
    geo["mics"] = [(cx - 134 * k, cy - 132 * k), (cx - 134 * k, cy + 34 * k),
                   (cx + 134 * k, cy - 132 * k), (cx + 134 * k, cy + 34 * k)]
    geo["motors"] = {"L": (cx - 112 * k, cy + 7 * k), "R": (cx + 112 * k, cy + 7 * k)}
    if glasses:
        out.append(path(f"M{f(cx - tx)},{f(y_front)} Q{f(cx)},{f(y_front - 28 * k)} {f(cx + tx)},{f(y_front)}", gl_color, w))
        for sx in (-1, 1):
            out.append(line(cx + sx * tx, y_front, cx + sx * tx, y_end, gl_color, w))
    return "".join(out), geo


# ------------------------------------------------------------------ document + export
class Doc:
    def __init__(self, w=FULL_W, h=FULL_H):
        self.w, self.h = w, h
        self.el: list[str] = []

    def add(self, *s: str):
        self.el.extend(s)
        return self

    def svg(self) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">' + "".join(self.el) + "</svg>")


SAVED: list[Path] = []


def _check_no_text(svg: str, name: str):
    if re.search(r"<text\b|<tspan\b", svg):
        raise AssertionError(f"{name}: SVG contains text")


def save(doc_or_svg, out_noext: Path, png_w: int | None = None, svg: bool = True) -> Path:
    """Write <out>.svg and an RGBA <out>.png (transparent). png_w defaults to 2x the viewBox width
    (3840 px for a 1920-unit figure)."""
    s = doc_or_svg.svg() if isinstance(doc_or_svg, Doc) else doc_or_svg
    _check_no_text(s, str(out_noext))
    out_noext.parent.mkdir(parents=True, exist_ok=True)
    m = re.search(r'viewBox="([\d.\-]+) ([\d.\-]+) ([\d.]+) ([\d.]+)"', s)
    vw, vh = float(m.group(3)), float(m.group(4))
    png_w = png_w or int(round(vw * 2))
    png_h = int(round(png_w * vh / vw))
    if svg:
        out_noext.with_suffix(".svg").write_text(s, encoding="utf-8")
    png = bytes(resvg_py.svg_to_bytes(svg_string=s, width=png_w, height=png_h))
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    im.save(out_noext.with_suffix(".png"), optimize=True)
    SAVED.append(out_noext.with_suffix(".png"))
    print("wrote", out_noext.with_suffix(".png"), im.size)
    return out_noext.with_suffix(".png")


def crop_svg(inner: str, x, y, w, h) -> str:
    """A standalone SVG of a region of a figure (component export with minimal margins)."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{f(w)}" height="{f(h)}" viewBox="{f(x)} {f(y)} {f(w)} {f(h)}">{inner}</svg>')


def save_part(inner: str, box, out_noext: Path, scale: float = 4.0):
    """Component file: `inner` SVG elements cropped to box=(x, y, w, h), PNG at `scale` px per unit."""
    x, y, w, h = box
    return save(crop_svg(inner, x, y, w, h), out_noext, png_w=int(round(w * scale)))


def preview(png: Path, out: Path, width=1600):
    """The PNG composited on the slide colour (#212121) - what it will look like in the deck."""
    im = Image.open(png).convert("RGBA")
    bg = Image.new("RGBA", im.size, SLIDE)
    bg.alpha_composite(im)
    r = width / im.width
    bg = bg.convert("RGB").resize((width, int(im.height * r)), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    bg.save(out, quality=92)
    return out
