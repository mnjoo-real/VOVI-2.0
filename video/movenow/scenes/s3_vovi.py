"""Scene 3 - Introducing VOVI: two kinds of glasses (prototype hardware exists), linked through a
proposed phone app (concept), lent to both sides by the hospital (concept)."""
import math

from scenes.common import *  # noqa: F403
from avatar import idle


def glasses_art(cx, cy, kind, t, op=1.0, s=1.0):
    """Front view of a VOVI pair, line art. Wearer's right = viewer's left."""
    col = C["mint"] if kind == "deaf" else C["lblue"]
    lw, lh, gap = 220, 140, 60
    out = ""
    for sx in (-1, 1):
        x = sx * (gap / 2 + lw / 2)
        out += rect(x - lw / 2, -lh / 2, lw, lh, rx=44, fill=col, stroke=col, sw=7, extra='fill-opacity="0.07"')
    out += path(f"M{-gap / 2},-20 Q0,-42 {gap / 2},-20", col, 7)
    for sx in (-1, 1):
        x0 = sx * (gap / 2 + lw)
        out += path(f"M{x0},-30 L{x0 + sx * 70},-44", col, 7)
    if kind == "deaf":
        # display module in front of the right eye, showing a tiny avatar
        out += rect(-gap / 2 - lw + 30, -lh / 2 - 70, 120, 70, rx=10, fill=C["bg"], stroke=col, sw=4)
        out += circle(-gap / 2 - lw + 90, -lh / 2 - 46, 11, stroke=C["neon_ink"], sw=3)
        out += path(f"M{-gap / 2 - lw + 66},{-lh / 2 - 18} Q{-gap / 2 - lw + 90},{-lh / 2 - 30} {-gap / 2 - lw + 114},{-lh / 2 - 18}", C["neon_ink"], 3)
        # four microphones + two vibration motors on the arms
        for sx in (-1, 1):
            for k, dx in enumerate((10, 60)):
                x = sx * (gap / 2 + lw + dx)
                out += circle(x, -36 - 7 * k * 1.0, 9, fill=C["text2"])
            mx = sx * (gap / 2 + lw + 36)
            out += rect(mx - 12, -12, 24, 34, rx=6, fill="none", stroke=C["orange"], sw=3)
            ph = (t * 1.5) % 1.0
            for r in (22, 34):
                out += path(f"M{mx - r * 0.6},{30 + r * 0.25} Q{mx},{30 + r * 0.9} {mx + r * 0.6},{30 + r * 0.25}",
                            C["orange"], 2.5, op=0.8 * (1 - ph) if r == 34 else 0.8)
    else:
        # see-through OLED text panel + two cameras facing the signer
        out += rect(gap / 2 + 30, -38, lw - 60, 70, rx=8, fill=col, stroke=col, sw=2, extra='fill-opacity="0.18"')
        out += rect(gap / 2 + 48, -18, 110, 8, rx=4, fill=C["text"]) + rect(gap / 2 + 48, 4, 70, 8, rx=4, fill=C["text"])
        for sx in (-1, 1):
            x = sx * (gap / 2 + lw - 26)
            out += circle(x, -lh / 2 - 4, 16, fill=C["bg"], stroke=col, sw=4) + circle(x, -lh / 2 - 4, 6, fill=col)
    return group(out, op, cx, cy, s)


def mini_glasses(x, y, col, s=1.0, op=1.0):
    return group(rect(-46, -14, 40, 28, rx=9, stroke=col, sw=4) + rect(6, -14, 40, 28, rx=9, stroke=col, sw=4)
                 + path("M-6,-6 Q0,-12 6,-6", col, 4), op, x, y, s)


def bullets(x, y, items, color, op=1.0):
    out = ""
    for i, s in enumerate(items):
        out += circle(x + 8, y + i * 48 - 9, 6, fill=color) + text(x + 28, y + i * 48, s, 28, C["text"], 500)
    return group(out, op)


def render(ctx, t, sc):
    b = sc["beats"]
    # ---------------- part A: the two devices and the (proposed) app
    ao = 1 - ease(seg(t, b["to_desk"], b["to_desk"] + 0.5))
    out = ""
    if ao > 0:
        a = ""
        a += wordmark(790, 30, 0.42, op=ease(seg(t, 0, 0.5)))
        a += text(960, 185, "Two-way sign language glasses", 36, C["text2"], 500, "middle", op=ease(seg(t, 0.2, 0.7)))
        d1 = ease_out(seg(t, b["devices"], b["devices"] + 0.6))
        d2 = ease_out(seg(t, b["devices"] + 0.25, b["devices"] + 0.85))
        a += group(rect(90, 250, 700, 600, rx=28, fill=C["bg2"], stroke="#26354A", sw=2)
                   + text(140, 320, "For Deaf signers", 40, C["mint"], 700)
                   + glasses_art(440, 500, "deaf", t)
                   + bullets(150, 660, ["Speech → sign language avatar", "Speaker direction (4 mics)", "Vibration cues"], C["mint"]),
                   d1, 0, 40 * (1 - d1))
        a += group(rect(1130, 250, 700, 600, rx=28, fill=C["bg2"], stroke="#26354A", sw=2)
                   + text(1180, 320, "For hearing staff", 40, C["lblue"], 700)
                   + glasses_art(1480, 500, "hearing", t)
                   + bullets(1190, 660, ["Cameras read the signs", "Sign recognition → text", "See-through text display"], C["lblue"]),
                   d2, 0, 40 * (1 - d2))
        # proposed phone app in between
        po = ease(seg(t, b["app"], b["app"] + 0.5))
        ph = rect(895, 430, 130, 230, rx=24, fill=C["bg"], stroke=C["orange"], sw=3, dash="10 8")
        ph += text(960, 555, "VOVI", 26, C["text"], 700, "middle") + text(960, 585, "app", 22, C["text2"], 500, "middle")
        for x1, x2 in ((790, 895), (1025, 1130)):
            k = (t * 0.8) % 1.0
            ph += line(x1, 545, x2, 545, C["orange"], 3, dash="6 8")
            ph += circle(x1 + (x2 - x1) * k, 545, 6, fill=C["orange"])
        ph += chip(960, 720, "CONCEPT", C["orange"], dashed=True, size=22, anchor="middle")
        a += group(ph, po)
        a += chip(960, 930, "Glasses: prototypes built   ·   App: proposed", C["text2"], size=24, anchor="middle",
                  op=ease(seg(t, b["app"] + 0.4, b["app"] + 0.9)))
        out += group(a, ao)

    # ---------------- part B: hospital lends the glasses at reception
    bo = ease(seg(t, b["to_desk"], b["to_desk"] + 0.5))
    if bo > 0:
        k = ease_out(seg(t, b["hand_out"], b["hand_out"] + 1.4))
        arrived = ease(seg(t, b["hand_out"] + 1.2, b["hand_out"] + 1.6))
        scene = desk_scene(ctx, t, glasses=True, glasses_op=arrived, glow=arrived)
        px, py, ps = ctx.pos["patient"]
        rx, ry, rs = ctx.pos["reception"]
        # tray on the counter, two pairs fly to the two faces
        fly = ""
        y0 = ctx.pos["counter_y"] - 22
        pe = ctx.patient.eyes_px(idle(t, seed=0.1, look=(0.25, 0)), px, py, ps)
        re_ = ctx.reception.eyes_px(idle(t, seed=0.5, look=(-0.25, 0)), rx, ry, rs)
        for col, (x0, x1, y1) in ((C["mint"], (1180, pe[0], pe[1])), (C["lblue"], (1300, re_[0], re_[1]))):
            x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k - 160 * math.sin(math.pi * k)
            fly += mini_glasses(x, y, col, 1.3, op=1 - arrived)
        fly += rect(1140, y0 + 4, 200, 14, rx=7, fill="#2B3747", op=1 - arrived)
        out += group(scene + fly + tag(60, 50, "CONCEPT · DEVICES LENT AT RECEPTION", C["orange"]), bo)
    return out
