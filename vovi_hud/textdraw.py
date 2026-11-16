"""Korean text rendering for OpenCV frames (OpenCV's putText cannot draw Hangul).

Text boxes are rendered once with Pillow into small RGBA images, cached, and
alpha-blended onto the camera frame with numpy, so per-frame cost stays low.
"""
from __future__ import annotations

import functools

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    "/Library/Fonts/NanumGothic.ttf",
]


@functools.lru_cache(maxsize=32)
def get_font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap(text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    """Wrap by words; break inside a word only when the word alone is too wide."""
    lines: list[str] = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split(" "):
            cand = word if not cur else cur + " " + word
            if font.getlength(cand) <= max_w:
                cur = cand
                continue
            if cur:
                lines.append(cur)
            cur = ""
            for ch in word:  # word longer than a line: split by character
                if font.getlength(cur + ch) > max_w and cur:
                    lines.append(cur)
                    cur = ch
                else:
                    cur += ch
        lines.append(cur)
    return lines


@functools.lru_cache(maxsize=256)
def text_box(
    text: str,
    size: int = 26,
    max_w: int = 520,
    fg: tuple = (255, 255, 255, 255),
    bg: tuple = (20, 20, 28, 200),
    pad: int = 12,
    radius: int = 14,
    max_lines: int = 4,
    tail: str = "",  # "", "left" or "down": speech-bubble tail
) -> np.ndarray:
    """Return a BGRA uint8 image of a rounded text box."""
    font = get_font(size)
    lines = _wrap(text, font, max_w - 2 * pad)
    if len(lines) > max_lines:  # keep the newest text visible
        lines = lines[-max_lines:]
        lines[0] = "…" + lines[0]
    line_h = int(size * 1.35)
    w = int(max(font.getlength(l) for l in lines)) + 2 * pad if lines else 2 * pad
    h = line_h * len(lines) + 2 * pad
    tail_sz = 14 if tail else 0
    W = w + (tail_sz if tail == "left" else 0)
    H = h + (tail_sz if tail == "down" else 0)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ox = tail_sz if tail == "left" else 0
    d.rounded_rectangle([ox, 0, ox + w - 1, h - 1], radius=radius, fill=bg)
    if tail == "left":
        d.polygon([(0, h // 2), (tail_sz + 1, h // 2 - 9), (tail_sz + 1, h // 2 + 9)], fill=bg)
    elif tail == "down":
        d.polygon([(w // 2 - 10, h - 1), (w // 2 + 10, h - 1), (w // 2, h + tail_sz)], fill=bg)
    for i, line in enumerate(lines):
        d.text((ox + pad, pad + i * line_h), line, font=font, fill=fg)
    rgba = np.asarray(img)
    return rgba[:, :, [2, 1, 0, 3]].copy()  # RGBA -> BGRA


def blend(frame: np.ndarray, bgra: np.ndarray, x: int, y: int) -> None:
    """Alpha-blend a BGRA image onto a BGR frame in place, clipped to bounds."""
    H, W = frame.shape[:2]
    h, w = bgra.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return
    src = bgra[y0 - y:y1 - y, x0 - x:x1 - x]
    a = src[:, :, 3:4].astype(np.float32) / 255.0
    roi = frame[y0:y1, x0:x1]
    roi[:] = (src[:, :, :3] * a + roi * (1.0 - a)).astype(np.uint8)


def put_text(frame: np.ndarray, text: str, x: int, y: int, size: int = 20,
             fg=(255, 255, 255, 255), bg=(0, 0, 0, 150), max_w: int = 900) -> None:
    blend(frame, text_box(text, size, max_w, fg, bg, pad=6, radius=6), x, y)
