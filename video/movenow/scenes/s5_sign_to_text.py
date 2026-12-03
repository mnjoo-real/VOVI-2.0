"""Scene 5 - Sign language to text, seen through the receptionist's glasses.
The camera overlay draws the tracked keypoints of the clip being played; the recognised glosses and
their probabilities are the real output of models/recog/ksl on these 공유마당 clips
(assets/recognition.json, written by render.py -> signs.recognize)."""
from scenes.common import *  # noqa: F403
from avatar import idle

POV_PAT = (300, -40, 1.75)


def keypoint_overlay(ctx, fr, x, y, s, op=1.0):
    """Dots on what the camera tracks: shoulders, elbows, wrists and both hands (21 points)."""
    if fr is None:
        return ""
    r = ctx.patient.r
    out = ""
    pts = r._px(fr["pose"][[11, 12, 13, 14, 15, 16]])
    for p in pts:
        out += circle(x + p[0] * s, y + p[1] * s, 6, fill=C["lblue"])
    for side in ("lh", "rh"):
        h = fr.get(side)
        if h is None:
            continue
        P = r._px(h)
        for a, b2 in ((0, 1), (0, 5), (5, 9), (9, 13), (13, 17), (0, 17), (1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 8),
                      (9, 10), (10, 11), (11, 12), (13, 14), (14, 15), (15, 16), (17, 18), (18, 19), (19, 20)):
            out += line(x + P[a, 0] * s, y + P[a, 1] * s, x + P[b2, 0] * s, y + P[b2, 1] * s, C["lblue"], 2, op=0.8)
        for p in P:
            out += circle(x + p[0] * s, y + p[1] * s, 4, fill=C["text"])
    return group(out, op)


def brackets(x0, y0, x1, y1, col, L=60, sw=5):
    out = ""
    for (cx, cy, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        out += path(f"M{cx},{cy + dy * L} L{cx},{cy} L{cx + dx * L},{cy}", col, sw)
    return out


def render(ctx, t, sc):
    b = sc["beats"]
    z0, z1 = b["zoom"]
    out = ""
    to = 1 - ease(seg(t, z1 - 0.4, z1))
    if to > 0:
        scene = desk_scene(ctx, t, glasses=True, glow=1.0)
        rx, ry, rs = ctx.pos["reception"]
        out += zoom(scene, seg(t, z0, z1), rx + 300 * rs, ry + 222 * rs, 4.5, op=to)
    po = ease(seg(t, z1 - 0.5, z1))
    if po <= 0:
        return out
    st = t - b["sign_start"]
    fr = ctx.patient_sign(st, look=(0.0, 0.0))
    x, y, s = POV_PAT
    world = rect(0, 0, W, H, fill=C["bg"]) + rect(0, 0, W, 300, fill="#121925")
    world += ctx.patient.svg(fr, x, y, s, glasses="deaf", glow=0.6)
    pov = group(world, 0.92)
    # camera: brackets + tracked keypoints (only while a sign is being made)
    signing = 0 <= st <= ctx.ps_spans[-1][2] + 0.2 if ctx.ps_spans else False
    pov += group(brackets(250, 150, 1330, 900, C["lblue"]) + text(270, 138, "CAMERA · TRACKING HANDS + BODY", 22, C["lblue"], 700, ls=2), 0.9)
    pov += keypoint_overlay(ctx, fr if signing else None, x, y, s, op=0.85)
    # recognised signs (TOLED panel, right)
    hud = rect(1380, 170, 460, 470, rx=24, fill="#0A1220", stroke=C["lblue"], sw=2.5, op=0.92)
    hud += text(1410, 222, "RECOGNIZED SIGNS", 24, C["lblue"], 700, ls=2)
    rec = {r["expected"]: r for r in ctx.recog}
    shown = []
    for k, (sg, (lab, a, e)) in enumerate(zip(ctx.story["patient_signs"], [s_ for s_ in ctx.ps_spans if s_[0] is not None])):
        ta = e + b["result_delay"]
        o = ease(seg(st, ta, ta + 0.3))
        r = rec.get(sg["gloss"])
        if r is None or o <= 0:
            continue
        g, p = r["top"][0]
        yy = 300 + k * 120
        hud += group(text(1410, yy, g, 50, C["text"], 700, family=FONT_KO)
                     + text(1410 + text_width(g, 50) + 24, yy, sg["en"], 30, C["text2"], 600)
                     + text(1810, yy, f"{p * 100:.0f}%", 34, C["lblue"], 700, "end")
                     + rect(1410, yy + 22, 400 * p, 8, rx=4, fill=C["lblue"])
                     + rect(1410, yy + 22, 400, 8, rx=4, fill="none", stroke="#2B3A50", sw=1.5), o)
        shown.append(g)
    hud += text(1410, 600, "Real model output · isolated signs", 20, C["text2"], 500)
    hud += text(1410, 626, "2,791-sign KSL vocabulary · unseen signer", 20, C["text2"], 500)
    # sentence line (front caption area)
    so = ease(seg(t, b["sentence"], b["sentence"] + 0.4))
    if shown:
        cap = " ".join(shown)
        hud += group(rect(420, 815, 820, 84, rx=18, fill="#0A1220", stroke=C["lblue"], sw=2, op=0.9)
                     + text(830, 872, cap + "   →   " + " · ".join(sg["en"] for sg in ctx.story["patient_signs"][:len(shown)]),
                            44, "#FFFFFF", 700, "middle", family=FONT_KO), max(so, 0.0) if len(shown) == len(ctx.story["patient_signs"]) else 0.0)
    pov += hud
    pov += lens_frame(label="RECEPTIONIST’S VIEW", color=C["lblue"])
    act = 1 + seg(st, 0.6, 1.0) + seg(t, b["sentence"] - 0.6, b["sentence"] - 0.2)
    pov += pipeline(960, 80, ["Sign language", "AI recognition", "Text"], act, [C["mint"], C["text"], C["lblue"]], size=28)
    return out + group(pov, po)
