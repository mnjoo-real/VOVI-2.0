"""Small SVG drawing helpers for the MoveNow video (palette = presentation/deck/project/deck.css)."""
from __future__ import annotations

import base64
import math
from html import escape
from pathlib import Path

W, H = 1920, 1080

C = {
    "bg": "#10141C", "bg2": "#151C26", "panel": "#1A2230", "text": "#F4F6F8", "text2": "#B0BCCA",
    "dim": "#59626E", "mint": "#53E4C5", "blue": "#5089D6", "lblue": "#8DB4EC", "orange": "#D97757",
    "gray": "#434B55", "red": "#E86A6A", "nurse": "#B79CFF",
    "neon_ink": "#39ff14", "neon_hand": "#00f0ff", "neon_acc": "#ff2bd6",
}
FONT = "Avenir Next, Apple SD Gothic Neo, Arial Unicode MS"
FONT_KO = "Apple SD Gothic Neo, Avenir Next, Arial Unicode MS"


# ---------------------------------------------------------------- timing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def seg(t, a, b):
    """0 before a, 1 after b, linear between."""
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def fade(t, a, b, fi=0.35, fo=0.35):
    """Opacity of an element shown from a to b with fade in / out."""
    if t < a or t > b:
        return 0.0
    return ease(min(seg(t, a, a + fi) if fi > 0 else 1.0, 1 - seg(t, b - fo, b) if fo > 0 else 1.0))


# ---------------------------------------------------------------- primitives
def f(x):
    return f"{x:.1f}"


def text(x, y, s, size=40, fill=None, weight=500, anchor="start", op=1.0, family=FONT, ls=0, extra=""):
    if op <= 0.001 or not s:
        return ""
    fill = fill or C["text"]
    lsp = f' letter-spacing="{ls}"' if ls else ""
    return (f'<text x="{f(x)}" y="{f(y)}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" opacity="{op:.3f}"{lsp} {extra}>{escape(s)}</text>')


def rect(x, y, w, h, rx=0, fill="none", stroke="none", sw=2, op=1.0, dash=None, extra=""):
    if op <= 0.001:
        return ""
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(rx)}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}" opacity="{op:.3f}"{d} {extra}/>')


def line(x1, y1, x2, y2, stroke=None, sw=3, op=1.0, dash=None, cap="round"):
    if op <= 0.001:
        return ""
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="{stroke or C["text"]}" '
            f'stroke-width="{sw}" stroke-linecap="{cap}" opacity="{op:.3f}"{d}/>')


def circle(cx, cy, r, fill="none", stroke="none", sw=2, op=1.0, dash=None):
    if op <= 0.001:
        return ""
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{sw}" opacity="{op:.3f}"{d}/>')


def path(d, stroke=None, sw=3, fill="none", op=1.0, dash=None, extra=""):
    if op <= 0.001:
        return ""
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke or C["text"]}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" opacity="{op:.3f}"{ds} {extra}/>')


def group(body, op=1.0, tx=0.0, ty=0.0, s=1.0, extra=""):
    if op <= 0.001 or not body:
        return ""
    tr = f' transform="translate({f(tx)},{f(ty)}) scale({s:.4f})"' if (tx or ty or s != 1.0) else ""
    o = f' opacity="{op:.3f}"' if op < 0.999 else ""
    return f"<g{tr}{o} {extra}>{body}</g>"


def image(href_bytes: bytes, x, y, w, h, op=1.0, mime="image/png", preserve="xMidYMid slice", clip=None):
    if op <= 0.001:
        return ""
    b64 = base64.b64encode(href_bytes).decode()
    c = f' clip-path="url(#{clip})"' if clip else ""
    return (f'<image x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" opacity="{op:.3f}" '
            f'preserveAspectRatio="{preserve}"{c} href="data:{mime};base64,{b64}"/>')


_IMG_CACHE: dict[str, bytes] = {}


def image_file(p: str | Path, *a, **k):
    p = str(p)
    if p not in _IMG_CACHE:
        _IMG_CACHE[p] = Path(p).read_bytes()
    mime = "image/jpeg" if p.lower().endswith((".jpg", ".jpeg")) else "image/png"
    return image(_IMG_CACHE[p], *a, mime=mime, **k)


DEFS = (
    '<defs>'
    '<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5" result="b"/>'
    '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    '<filter id="softglow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="12"/></filter>'
    '<radialGradient id="vignette" cx="50%" cy="50%" r="75%"><stop offset="60%" stop-color="#000" stop-opacity="0"/>'
    '<stop offset="100%" stop-color="#000" stop-opacity="0.55"/></radialGradient>'
    '<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#151C26"/>'
    '<stop offset="1" stop-color="#0C1016"/></linearGradient>'
    '<clipPath id="hudclip"><rect x="0" y="0" width="1920" height="1080" rx="60"/></clipPath>'
    '</defs>'
)


# ---------------------------------------------------------------- widgets
def chip(x, y, label, color, filled=False, dashed=False, size=26, op=1.0, anchor="start", pad=22, weight=600):
    """Rounded label chip. Solid = done / real, dashed orange = concept / planned (deck.css convention)."""
    if op <= 0.001:
        return ""
    w = text_width(label, size) + 2 * pad
    h = size * 1.6
    x0 = x - w / 2 if anchor == "middle" else (x - w if anchor == "end" else x)
    bg = color if filled else C["bg"]
    fg = C["bg"] if filled else color
    return group(rect(x0, y - h / 2, w, h, rx=h / 2, fill=bg, stroke=color, sw=2.5, dash="9 7" if dashed else None)
                 + text(x0 + w / 2, y + size * 0.35, label, size, fg, weight, "middle"), op)


def text_width(s: str, size: float) -> float:
    """Rough advance width (Avenir Next / Apple SD Gothic) for layout."""
    wsum = 0.0
    for ch in s:
        if ord(ch) >= 0x1100:
            wsum += 0.92
        elif ch in "il.,:;'|!":
            wsum += 0.28
        elif ch == " ":
            wsum += 0.28
        elif ch.isupper() or ch in "mwMW%":
            wsum += 0.68
        else:
            wsum += 0.53
    return wsum * size


def bubble(x, y, w, h, color, tail="left", op=1.0, fill=None, sw=3, dash=None):
    """Speech bubble with its tail at bottom-left / bottom-right (x, y = top-left)."""
    if op <= 0.001:
        return ""
    r = 26
    tx = x + 60 if tail == "left" else x + w - 60
    d = (f"M{x + r},{y} H{x + w - r} Q{x + w},{y} {x + w},{y + r} V{y + h - r} Q{x + w},{y + h} {x + w - r},{y + h} "
         + (f"H{tx + 18} L{tx - 10},{y + h + 34} L{tx - 18},{y + h} " if tail == "left" else f"H{tx + 18} L{tx + 10},{y + h + 34} L{tx - 18},{y + h} ")
         + f"H{x + r} Q{x},{y + h} {x},{y + h - r} V{y + r} Q{x},{y} {x + r},{y} Z")
    return path(d, color, sw, fill or C["bg2"], op, dash)


def sound_waves(cx, cy, t, color, n=3, r0=18, gap=22, direction=1, op=1.0, spread=50):
    """Animated sound arcs ((((  ) leaving a mouth."""
    out = []
    for i in range(n):
        ph = (t * 1.6 + i / n) % 1.0
        r = r0 + ph * gap * n
        a = 1 - ph
        ang = math.radians(spread)
        x1, y1 = cx + direction * r * math.cos(ang), cy - r * math.sin(ang)
        x2, y2 = cx + direction * r * math.cos(ang), cy + r * math.sin(ang)
        sweep = 1 if direction > 0 else 0
        out.append(path(f"M{f(x1)},{f(y1)} A{f(r)},{f(r)} 0 0 {sweep} {f(x2)},{f(y2)}", color, 4, op=op * a))
    return "".join(out)


def cross(cx, cy, s, color, op=1.0, sw=7):
    return (line(cx - s, cy - s, cx + s, cy + s, color, sw, op) + line(cx - s, cy + s, cx + s, cy - s, color, sw, op))


def check(cx, cy, s, color, op=1.0, sw=7, prog=1.0):
    p = clamp(prog)
    a, b, c = (cx - s, cy), (cx - s * 0.3, cy + s * 0.7), (cx + s, cy - s * 0.8)
    if p < 0.4:
        k = p / 0.4
        return line(a[0], a[1], a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, color, sw, op)
    k = (p - 0.4) / 0.6
    return line(*a, *b, color, sw, op) + line(b[0], b[1], b[0] + (c[0] - b[0]) * k, b[1] + (c[1] - b[1]) * k, color, sw, op)


def arrow(x1, y1, x2, y2, color, sw=5, op=1.0, head=18, dash=None, prog=1.0):
    p = clamp(prog)
    if op <= 0.001 or p <= 0:
        return ""
    xe, ye = x1 + (x2 - x1) * p, y1 + (y2 - y1) * p
    ang = math.atan2(ye - y1, xe - x1)
    h1 = (xe - head * math.cos(ang - 0.45), ye - head * math.sin(ang - 0.45))
    h2 = (xe - head * math.cos(ang + 0.45), ye - head * math.sin(ang + 0.45))
    return (line(x1, y1, xe, ye, color, sw, op, dash)
            + path(f"M{f(h1[0])},{f(h1[1])} L{f(xe)},{f(ye)} L{f(h2[0])},{f(h2[1])}", color, sw, op=op))


def tag(x, y, label, color=None, op=1.0, size=22):
    """Small uppercase corner label (e.g. SIMULATED SCENARIO)."""
    color = color or C["text2"]
    w = text_width(label, size) * 1.08 + 30
    return group(rect(x, y, w, size * 1.7, rx=6, fill="none", stroke=color, sw=1.5)
                 + text(x + 15, y + size * 1.17, label, size, color, 600, ls=1.5), op)


def caption_bar(s: str, op: float, y=1000, size=38):
    """Burned-in subtitle (the video must read with sound off)."""
    if op <= 0.001 or not s:
        return ""
    w = text_width(s, size) + 64
    return group(rect(W / 2 - w / 2, y - size * 1.05, w, size * 1.6, rx=12, fill="#000000", op=0.62)
                 + text(W / 2, y + size * 0.2, s, size, C["text"], 500, "middle"), op)
