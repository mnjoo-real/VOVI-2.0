"""Figure 01 screens - what each user sees, drawn on the real display modules, for the Two-way slide.

  deaf    1.69" 240x280 ST7789 LCD module (board 31.1 x 48.0 mm MEASURED, active area 27.97 x 32.63,
          hardware/glasses/cad/glasses_3m.scad lcd_b / lcd_a; 8-pin header kept). Content =
          App.render_lcd_avatar (240 x 240, LCD_CROP of the 360 x 400 panel) centred on the 240 x 280
          panel like the firmware (20 black rows above / below). The avatar is the HUD player's output for
          "안녕하세요." through the glasses SvgRenderer (bare, neon "line" + glow = the app's --neon line).
          -> one PNG caught mid-sign + a looping GIF of the whole sign.
  hearing 1.51" 128x64 SSD1309 transparent OLED (glass 42.0 x 27.1, active 35.7 x 18.6 at 2.5 from the
          left / 3.1 from the top, flex 12.6 wide at the bottom, driver board 41.1 x 22.9, holes 20.1 apart,
          glasses_3m.scad toled*). Content = App.render_hearing_mono layout: the newest recognised sign,
          biggest font that fits.

Screens are drawn at higher resolution than the panels (same layout, crisp for slides) plus a
presentation glow ("fluorescent"); board details (silkscreen, pin labels, flex) are illustrative.
Outputs (01_two_way/screens):
  screen_lcd_deaf.png, screen_toled_hearing.png      transparent background (+ _262626 on the slide bg)
  screen_lcd_deaf.gif                                 the sign, looping (transparent; + _262626)
  preview_on_slide.png                                placed on the slide screenshot (if given)
Run: .venv/bin/python results/presentation_figures/scripts/fig01_screens.py [q] [slide.png]
"""
from __future__ import annotations

import sys

import cv2
import numpy as np
from PIL import Image

import avatar as A
import common as C
from vovi_hud import textdraw as td
from vovi_hud.sign.svgrender import PRESETS, SvgRenderer

OUT = C.OUT / "01_two_way" / "screens"
PANEL_W, PANEL_H = 360, 400
LCD_CROP = (20, 55, 340, 385)               # App.LCD_CROP
TEXT, WORD = "안녕하세요.", "안녕하세요"
PX = 18                                      # image px per mm
BG = (0x26, 0x26, 0x26)

# ---- measured module geometry (mm)
LCD_B, LCD_A = (31.1, 48.0), (27.97, 32.63)
LCD_GLASS = (30.07, 37.43)                   # glass outline (datasheet-typical for 1.69" 240x280)
TOL_G, TOL_A, TOL_A_OFF = (42.0, 27.1), (35.7, 18.6), (2.5, 3.1)
TOL_FPC_W, TOL_FPC_L = 12.6, 14.0            # flex shown shortened (real 35.5)
TOL_DRV, TOL_HOLE = (41.1, 22.9), 20.1
TOLED_RGB = (255, 220, 150)                  # BGR: pale ice-blue


def mm(v):
    return int(round(v * PX))


# ------------------------------------------------------------------ screen content
def sign_seq():
    frames, labels, _ = A.sign_frames("ko", TEXT)
    return frames, labels


def lcd_contents(frames, ks, scale=4):
    """Glasses-renderer panels (motion state carried through every frame) -> LCD content images
    (240 x 280 layout at `scale`), for frame indices ks."""
    import resvg_py
    r = SvgRenderer(PANEL_W, PANEL_H, bare=True)
    r.neon = "line"
    st = PRESETS["sketch"]
    want, out = set(ks), {}
    for k in range(max(ks) + 1):
        svg = r.to_svg(frames[k], st)
        if k not in want:
            continue
        svg = svg.replace(f'width="{PANEL_W}"', f'width="{PANEL_W * scale}"', 1).replace(
            f'height="{PANEL_H}"', f'height="{PANEL_H * scale}"', 1)
        panel = cv2.imdecode(np.frombuffer(bytes(resvg_py.svg_to_bytes(svg_string=svg)), np.uint8), cv2.IMREAD_COLOR)
        x0, y0, x1, y1 = (v * scale for v in LCD_CROP)
        img = panel[y0:y1, x0:x1]
        S = 240 * scale
        sc = min(S / img.shape[1], S / img.shape[0])
        img = cv2.resize(img, (int(img.shape[1] * sc), int(img.shape[0] * sc)), interpolation=cv2.INTER_AREA)
        scr = np.zeros((280 * scale, S, 3), np.uint8)
        ox, oy = (S - img.shape[1]) // 2, (280 * scale - img.shape[0]) // 2
        scr[oy:oy + img.shape[0], ox:ox + img.shape[1]] = img
        out[k] = scr
    return out


def toled_content(k=8):
    W, H = 128 * k, 64 * k
    out = np.zeros((H, W, 3), np.uint8)
    for size in (30, 26, 22, 18, 16):            # render_hearing_mono: biggest font that fits
        b = td.text_box(WORD, size * k, W, fg=(255, 255, 255, 255), bg=(0, 0, 0, 0), pad=0, max_lines=4)
        if b.shape[0] <= H - 6 * k and b.shape[1] <= W:
            break
    td.blend(out, b, (W - b.shape[1]) // 2, max(0, (H - 6 * k - b.shape[0]) // 2))
    m = out.max(2, keepdims=True).astype(np.float32) / 255
    return (m * np.array(TOLED_RGB, np.float32)).astype(np.uint8)


# ------------------------------------------------------------------ drawing helpers (float BGRA canvas)
def rr_mask(shape, x, y, w, h, r):
    m = np.zeros(shape[:2], np.uint8)
    x, y, w, h, r = (int(round(v)) for v in (x, y, w, h, r))
    cv2.rectangle(m, (x + r, y), (x + w - r, y + h), 255, -1)
    cv2.rectangle(m, (x, y + r), (x + w, y + h - r), 255, -1)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r), (x + r, y + h - r), (x + w - r, y + h - r)):
        cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m.astype(np.float32) / 255


def fill(cv, mask, bgr, a=1.0):
    m = (mask * a)[..., None]
    cv[..., :3] = cv[..., :3] * (1 - m) + np.array(bgr, np.float32) * m
    cv[..., 3:] = cv[..., 3:] + (1 - cv[..., 3:]) * m


def text(cv, s, x, y, size, bgr, anchor="mm"):
    from PIL import ImageDraw
    im = Image.new("L", (cv.shape[1], cv.shape[0]), 0)
    ImageDraw.Draw(im).text((x, y), s, fill=255, font=td.get_font(size), anchor=anchor)
    fill(cv, np.asarray(im, np.float32) / 255, bgr)


def pin_header(cv, x, y, n, labels, up=True):
    """Male header (black plastic + gold pins) along a board edge, labels on the silkscreen."""
    p = 2.54
    w = n * p
    fill(cv, rr_mask(cv.shape, mm(x), mm(y), mm(w), mm(p), mm(0.3)), (28, 28, 28))
    for i in range(n):
        cx = x + p * (i + 0.5)
        fill(cv, rr_mask(cv.shape, mm(cx - 0.32), mm(y + p / 2 - 0.32), mm(0.64), mm(0.64), 1), (60, 175, 215))
        ly = y + p + 1.1 if up else y - 1.1
        if labels:
            text(cv, labels[i], mm(cx), mm(ly), mm(0.95), (235, 235, 235))


def emit(cv, img, x, y, sigma, gain, core_white, spill=True):
    """Place a glowing screen image (BGR, black = off) at (x, y) px: lit pixels + halo (additive)."""
    f = img.astype(np.float32)
    lum = f.max(2, keepdims=True)
    f = f + core_white * (lum - f) * (lum / 255)
    H, W = f.shape[:2]
    big = np.zeros((cv.shape[0], cv.shape[1], 3), np.float32)
    big[y:y + H, x:x + W] = f
    halo = gain * cv2.GaussianBlur(big, (0, 0), sigma) + 0.6 * gain * cv2.GaussianBlur(big, (0, 0), sigma * 3)
    if not spill:
        clip = np.zeros(cv.shape[:2], np.float32)
        clip[y:y + H, x:x + W] = 1
        halo *= clip[..., None]
    light = big + halo
    l = np.clip(light.max(2, keepdims=True) / 255, 0, 1)
    a = cv[..., 3:]
    # premultiplied add, then un-premultiply
    pre = cv[..., :3] * a + light
    a2 = np.clip(a + (1 - a) * l, 0, 1)
    cv[..., :3] = np.clip(pre / np.maximum(a2, 1e-4), 0, 255)
    cv[..., 3:] = a2


def to_u8(cv):
    o = cv.copy()
    o[..., 3] *= 255
    return np.clip(o, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ the two modules
M = 3.0                                       # margin around the module (mm) for the glow


def lcd_module(content):
    """1.69" LCD module (front), screen content glowing on it -> BGRA uint8."""
    W, H = LCD_B[0] + 2 * M, LCD_B[1] + 2 * M + 4.0            # + header sticking out on top
    cv = np.zeros((mm(H), mm(W), 4), np.float32)
    bx, by = M, M + 4.0
    pin_header(cv, bx + (LCD_B[0] - 8 * 2.54) / 2, by - 2.6, 8, None)
    fill(cv, rr_mask(cv.shape, mm(bx), mm(by), mm(LCD_B[0]), mm(LCD_B[1]), mm(1.2)), (120, 62, 18))    # blue PCB
    for hx in (bx + 2.2, bx + LCD_B[0] - 2.2):                                                       # holes
        for hy in (by + 2.2, by + LCD_B[1] - 2.2):
            cv2.circle(cv, (mm(hx), mm(hy)), mm(1.4), (60, 175, 215, 1), -1, cv2.LINE_AA)
            cv2.circle(cv, (mm(hx), mm(hy)), mm(0.8), (0, 0, 0, 0), -1, cv2.LINE_AA)
    labels = ["GND", "VCC", "SCL", "SDA", "RES", "DC", "CS", "BLK"]
    for i, s in enumerate(labels):
        text(cv, s, mm(bx + (LCD_B[0] - 8 * 2.54) / 2 + 2.54 * (i + 0.5)), mm(by + 1.4), mm(0.95), (235, 235, 235))
    gx, gy = bx + (LCD_B[0] - LCD_GLASS[0]) / 2, by + (LCD_B[1] - LCD_GLASS[1]) / 2 + 1.0
    fill(cv, rr_mask(cv.shape, mm(gx), mm(gy), mm(LCD_GLASS[0]), mm(LCD_GLASS[1]), mm(3.4)), (22, 22, 24))   # glass
    ax, ay = gx + (LCD_GLASS[0] - LCD_A[0]) / 2, gy + (LCD_GLASS[1] - LCD_A[1]) / 2 - 1.2
    fill(cv, rr_mask(cv.shape, mm(ax), mm(ay), mm(LCD_A[0]), mm(LCD_A[1]), mm(3.0)), (4, 4, 5))        # panel (off)
    text(cv, "1.69\" IPS 240x280", mm(bx + LCD_B[0] / 2), mm(by + LCD_B[1] - 1.6), mm(1.1), (215, 215, 215))
    scr = cv2.resize(content, (mm(LCD_A[0]), mm(LCD_A[1])), interpolation=cv2.INTER_AREA)
    corner = rr_mask((scr.shape[0], scr.shape[1]), 0, 0, scr.shape[1] - 1, scr.shape[0] - 1, mm(3.0))
    scr = (scr * corner[..., None]).astype(np.uint8)
    emit(cv, scr, mm(ax), mm(ay), sigma=mm(0.55), gain=1.3, core_white=0.3)
    # glass sheen
    sheen = np.zeros(cv.shape[:2], np.float32)
    pts = np.array([[mm(gx), mm(gy)], [mm(gx + LCD_GLASS[0] * 0.55), mm(gy)], [mm(gx), mm(gy + LCD_GLASS[1] * 0.4)]])
    cv2.fillPoly(sheen, [pts], 1.0, cv2.LINE_AA)
    sheen *= rr_mask(cv.shape, mm(gx), mm(gy), mm(LCD_GLASS[0]), mm(LCD_GLASS[1]), mm(3.4))
    cv[..., :3] += 0.05 * 255 * sheen[..., None]
    return to_u8(cv)


def toled_module(content):
    """1.51" transparent OLED: glass + flex + driver board -> BGRA uint8 (the glass is see-through)."""
    W = TOL_DRV[0] + 2 * M
    H = TOL_G[1] + TOL_FPC_L + TOL_DRV[1] + 2 * M
    cv = np.zeros((mm(H), mm(W), 4), np.float32)
    gx, gy = (W - TOL_G[0]) / 2, M
    # driver board (black) with header + mounting holes
    dx, dy = M, gy + TOL_G[1] + TOL_FPC_L
    board = rr_mask(cv.shape, mm(dx), mm(dy), mm(TOL_DRV[0]), mm(TOL_DRV[1]), mm(1.2))
    fill(cv, board, (120, 62, 18))                                                       # blue PCB
    for hx in (dx + TOL_DRV[0] / 2 - TOL_HOLE / 2, dx + TOL_DRV[0] / 2 + TOL_HOLE / 2):
        cv2.circle(cv, (mm(hx), mm(dy + TOL_DRV[1] - 3.6)), mm(2.3), (60, 175, 215, 1), -1, cv2.LINE_AA)
        cv2.circle(cv, (mm(hx), mm(dy + TOL_DRV[1] - 3.6)), mm(1.6), (0, 0, 0, 0), -1, cv2.LINE_AA)
    pin_header(cv, dx + (TOL_DRV[0] - 7 * 2.54) / 2, dy + 9.4, 7,
               ["GND", "VCC", "SCL", "SDA", "RES", "DC", "CS"])
    text(cv, "SSD1309 128x64", mm(dx + TOL_DRV[0] / 2), mm(dy + 6.8), mm(1.15), (215, 215, 215))
    # flex cable (amber, translucent) from the glass bottom into the socket
    fx = gx + TOL_A_OFF[0] + TOL_A[0] / 2 - TOL_FPC_W / 2
    fill(cv, rr_mask(cv.shape, mm(fx), mm(gy + TOL_G[1] - 1.0), mm(TOL_FPC_W), mm(TOL_FPC_L + 2.2), mm(0.5)),
         (30, 135, 215), 0.85)
    for i in range(10):                                                                  # traces
        tx = fx + 1.2 + i * (TOL_FPC_W - 2.4) / 9
        cv2.line(cv, (mm(tx), mm(gy + TOL_G[1])), (mm(tx), mm(dy + 1.2)), (60, 170, 230, 1), max(1, mm(0.18)), cv2.LINE_AA)
    fill(cv, rr_mask(cv.shape, mm(dx + TOL_DRV[0] / 2 - 8), mm(dy + 0.8), mm(16), mm(3.2), mm(0.4)), (205, 205, 205))  # FPC socket
    # glass: see-through, faint tint + bright edges
    g = rr_mask(cv.shape, mm(gx), mm(gy), mm(TOL_G[0]), mm(TOL_G[1]), mm(0.6))
    fill(cv, g, (235, 222, 205), 0.12)
    edge = cv2.morphologyEx((g * 255).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8)).astype(np.float32) / 255
    fill(cv, edge, (240, 232, 222), 0.6)
    ax, ay = gx + TOL_A_OFF[0], gy + TOL_A_OFF[1]
    a = rr_mask(cv.shape, mm(ax), mm(ay), mm(TOL_A[0]), mm(TOL_A[1]), 2)
    fill(cv, a, (90, 80, 70), 0.10)                                                     # active-area grid tint
    scr = cv2.resize(content, (mm(TOL_A[0]), mm(TOL_A[1])), interpolation=cv2.INTER_AREA)
    emit(cv, scr, mm(ax), mm(ay), sigma=mm(0.5), gain=1.3, core_white=0.2)
    return to_u8(cv)


# ------------------------------------------------------------------ output
def on_bg(bgra, bg=BG):
    a = bgra[..., 3:4].astype(np.float32) / 255
    return (bgra[..., :3] * a + np.array(bg, np.float32) * (1 - a)).astype(np.uint8)


def paste(dst, bgra, x, y, w):
    h = int(bgra.shape[0] * w / bgra.shape[1])
    s = cv2.resize(bgra, (w, h), interpolation=cv2.INTER_AREA)
    a = s[..., 3:4].astype(np.float32) / 255
    roi = dst[y:y + h, x:x + w].astype(np.float32)
    dst[y:y + h, x:x + w] = (s[..., :3] * a + roi * (1 - a)).astype(np.uint8)


def write_gif(path, bgras, fps, width, bg=None):
    """Looping GIF; bg=None -> 1-bit transparency (alpha < 50% = clear)."""
    ims = []
    for f in bgras:
        h = int(f.shape[0] * width / f.shape[1])
        f = cv2.resize(f, (width, h), interpolation=cv2.INTER_AREA)
        if bg is not None:
            ims.append(Image.fromarray(cv2.cvtColor(on_bg(f, bg), cv2.COLOR_BGR2RGB)).convert("P", palette=Image.ADAPTIVE, colors=255))
        else:
            rgb = cv2.cvtColor(on_bg(f, (0, 0, 0)), cv2.COLOR_BGR2RGB)
            p = Image.fromarray(rgb).convert("P", palette=Image.ADAPTIVE, colors=255)
            arr = np.array(p)
            arr[f[..., 3] < 128] = 255
            p = Image.fromarray(arr, "P")
            p.putpalette(Image.fromarray(rgb).convert("P", palette=Image.ADAPTIVE, colors=255).getpalette())
            p.info["transparency"] = 255
            ims.append(p)
    kw = dict(save_all=True, append_images=ims[1:], duration=int(1000 / fps), loop=0, disposal=2)
    if bg is None:
        kw["transparency"] = 255
    ims[0].save(path, **kw)


def main():
    q = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35
    OUT.mkdir(parents=True, exist_ok=True)
    frames, labels = sign_seq()
    idx = [i for i, lab in enumerate(labels) if lab is not None]
    k = idx[int(q * (len(idx) - 1))]

    lcd = lcd_module(lcd_contents(frames, [k])[k])
    tol = toled_module(toled_content())
    for name, img in (("screen_lcd_deaf", lcd), ("screen_toled_hearing", tol)):
        cv2.imwrite(str(OUT / f"{name}.png"), img)
        cv2.imwrite(str(OUT / f"{name}_262626.png"), on_bg(img))
        print("wrote", OUT / f"{name}.png", img.shape)

    # GIF: the whole sentence as the HUD plays it (0.04 s per frame = 25 fps) + a short rest hold
    allk = list(range(len(frames)))
    cont = lcd_contents(frames, allk, scale=2)
    mods = [lcd_module(cont[i]) for i in allk]
    mods += [mods[-1]] * 12 + [mods[0]] * 0
    for suffix, bg in (("", None), ("_262626", BG)):
        write_gif(OUT / f"screen_lcd_deaf{suffix}.gif", mods, 25, 520, bg)
    print("wrote gif:", len(mods), "frames")

    if len(sys.argv) > 2:                                       # preview on the slide screenshot
        slide = cv2.imread(sys.argv[2])
        Hs, Ws = slide.shape[:2]
        paste(slide, tol, int(Ws * 0.37), int(Hs * 0.20), int(Ws * 0.16))     # hearing: TOLED
        paste(slide, lcd, int(Ws * 0.535), int(Hs * 0.34), int(Ws * 0.10))    # deaf: LCD
        cv2.imwrite(str(OUT / "preview_on_slide.png"), slide)


if __name__ == "__main__":
    main()
