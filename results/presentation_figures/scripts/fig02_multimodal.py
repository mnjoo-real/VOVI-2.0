"""Figure 02 - MULTIMODAL (2 x 2) + 02a phantom-sensation principle + 02b direction encoding.

Sources
  linguistic   HUD player output, "회의실 어디에 있어요?" at 회의실 (KSL wh-question face)
  prosody      real speech: Zeroth test utterance 126_003_0166.wav ("스트레스를 받을 때 치킨을 사 먹는다던지
               여행을 가기도 할 것 같아요"), word timing from the HUD's SenseVoice path, per-word emphasis from
               vovi_hud.prosody.word_emphasis -> two words emphasised (k 1.27, 1.16, cyan bars); the
               avatar is the player's output for that utterance with that emphasis at the sign 여행
               (intensity 1.27 -> larger movement + KSL puffed cheeks, vovi_hud.sign.intensity.face)
  direction    top view of the deaf user's glasses: 4 mics + 2 temple motors at the positions of
               hardware/glasses/drawings/mic_motor_layout.svg; motor amplitudes = vovi_hud.haptics.weights2
  turn-taking  three avatars; the speaker (mouth moving = vision.py active-speaker cue) is cyan with its
               caption + speaker tag (app.py draws the caption at the speaking face); the switch arrow
               = a new speaker, which also triggers the haptic onset tap (app.step_haptics)
  02a          energy model of haptics.py: A_R = sqrt(b), A_L = sqrt(1 - b) (weights2), the felt
               point at b between the motors is the hypothesis (dashed)
  02b          weights2 for 7 directions; behind (|theta| > 90) = double tap (haptics.TAP2)
"""
from __future__ import annotations

import math

import numpy as np

import avatar as A
import common as C
import sources as S
from vovi_hud.haptics import behind, weights2

OUT = C.OUT / "02_multimodal"
CW, CH = 820, 430                 # card
CARDS = {"linguistic": (120, 70), "prosody": (980, 70), "direction": (120, 570), "turn_taking": (980, 570)}
GH = 285                          # graphic band height inside a card (the rest is for text)


def card(x, y):
    return C.rrect(x, y, CW, CH, 28, C.LINE2, C.SW2)


# ------------------------------------------------------------------ panels
def linguistic(x, y):
    out = [C.speech_bubble(x + 90, y + 70, 270, 150, C.LINE, C.SW, tail="right")]
    out.append(C.text_lines(x + 130, y + 112, [190, 150, 170], 34, C.ACCENT, 9))
    frames, k, _ = A.pick("ko", "회의실 어디에 있어요?", "회의실", 0.65)
    av = A.render_seq(frames, k)
    crop = (50, 70, 310, 330)
    out.append(A.place(av.svg(), x + 470, y + 28, GH - 10, crop))
    return "".join(out)


def prosody(x, y):
    sp = S.speech()
    a, words, ks = sp["audio"], sp["words"], sp["emphasis"]
    dur = len(a) / 16000
    t0 = max(0.0, words[0][0] - 0.25)
    t1 = min(dur, words[-1][1] + 0.25)
    seg = a[int(t0 * 16000): int(t1 * 16000)]
    hl = [((w0 - t0) / (t1 - t0), (w1 - t0) / (t1 - t0)) for (w0, w1, _), k in zip(words, ks) if k > 1.0]
    out = [C.waveform(x + 60, y + 30 + GH / 2, 470, 190, seg, C.LINE2, 2, hl, C.ACCENT, bars=96, gapf=0.42)]
    # the avatar: the player's output for this utterance with this emphasis, at the emphasised sign
    seq, toks, g = A.simulate_emph("ko", sp["text"], sp["spans"])
    frames = [fr for _, fr, _, _ in seq if fr is not None]
    labs = [(lab, k) for _, fr, lab, k in seq if fr is not None]
    big = max((k for _, k in labs), default=1.0)
    idx = [i for i, (lab, k) in enumerate(labs) if k == big]
    i = idx[int(0.5 * (len(idx) - 1))]
    av = A.render_seq(frames, i)
    crop = (10, 40, 350, 380)
    out.append(C.clipped(A.place(av.svg(), x + 535, y + 22, GH + 10, crop), x + 520, y + 14, CW - 534, GH + 20, 20))
    prosody.info = {"sign": labs[i][0], "k": big, "text": sp["text"], "file": sp["file"]}
    return "".join(out)


def speaker_top(cx, cy, s=1.0, color=C.LINE2, w=C.SW2, facing=None):
    """Another person seen from above, in the avatar's design language (presentation-only view):
    the shoulder arc with joint dots behind the head circle, facing `facing` (canvas angle)."""
    f = facing if facing is not None else -math.pi / 2
    u = np.array([math.cos(f), math.sin(f)])
    n = np.array([-u[1], u[0]])
    c = np.array([cx, cy])
    p, q = c - u * 4 * s + n * 46 * s, c - u * 4 * s - n * 46 * s
    m = c - u * 22 * s
    out = [C.path(f"M{C.f(p[0])},{C.f(p[1])} Q{C.f(m[0])},{C.f(m[1])} {C.f(q[0])},{C.f(q[1])}", color, w)]
    out += [C.dot(*p, w * 1.1, color), C.dot(*q, w * 1.1, color)]
    out.append(C.circle(*(c + u * 4 * s), 19 * s, color, w, fill=C.SLIDE))
    return "".join(out)


def direction_scene(cx, cy, s, active=50.0, others=(-65.0, 165.0), R=None, motor_rings=True, phantom=True):
    """Top view: head + glasses + mics + motors, speakers around at angles (0 = ahead, + = right)."""
    svg, geo = C.head_top(cx, cy, s, C.LINE, C.SW * min(1, s + 0.2))
    out = [svg]
    for m in geo["mics"]:
        out.append(C.mic_dot(*m, s, C.LINE2, C.SW3))
    R = R or 245 * s
    w = weights2(active)
    amp = {"R": w[0], "L": w[2]}
    for side, (mx, my) in geo["motors"].items():
        a = amp[side]
        if motor_rings:
            for k in range(2):
                out.append(C.circle(mx, my, (22 + 14 * k) * s * (0.6 + 0.6 * a), C.ACCENT, C.SW3,
                                    opacity=C.f(0.25 + 0.6 * a * (1 - 0.4 * k))))
        out.append(C.motor_symbol(mx, my, s, C.ACCENT, C.SW2, fill=C.ACCENT if a > 0.05 else "none"))
    if phantom:
        b = (1 + math.sin(math.radians(active))) / 2
        L, Rm = np.array(geo["motors"]["L"]), np.array(geo["motors"]["R"])
        p = L + b * (Rm - L)
        out.append(C.circle(p[0], p[1], 14 * s, C.ACCENT, C.SW3, dash="5 7"))
    for th in others:
        u = np.array([math.sin(math.radians(th)), -math.cos(math.radians(th))])
        pos = np.array([cx, cy]) + u * R
        out.append(speaker_top(*pos, s * 2.0, C.LINE2, C.SW3, math.atan2(-u[1], -u[0])))
    u = np.array([math.sin(math.radians(active)), -math.cos(math.radians(active))])
    pos = np.array([cx, cy]) + u * R
    out.append(speaker_top(*pos, s * 2.0, C.ACCENT, C.SW2, math.atan2(-u[1], -u[0])))
    a0, a1 = pos - u * 70 * s, np.array([cx, cy]) + u * 175 * s
    out.append(C.arrow(*a0, *a1, C.ACCENT, C.SW2, 16 * s + 4))
    return "".join(out)


def direction(x, y):
    return direction_scene(x + CW / 2, y + 30 + GH / 2 + 14, 0.6, active=62.0, others=(-68.0,), R=250)


def turn_taking(x, y):
    out = []
    xs = [x + 70, x + 300, x + 530]
    h = 200
    crop = (40, 62, 320, 372)
    wv = h * (crop[2] - crop[0]) / (crop[3] - crop[1])
    top = y + 30 + GH - h
    heads = []
    for i, xx in enumerate(xs):
        speaking = i == 1
        fr = A.rest({"jawOpen": 0.42} if speaking else None)
        av = A.render(fr, A.replace(A.STYLE, motion=False), recolor=C.ACCENT if speaking else C.LINE2)
        out.append(A.place(av.svg(), xx, top, h, crop))
        s = h / (crop[3] - crop[1])
        hc = (xx + (av.c[0] - crop[0]) * s, top + (av.c[1] - crop[1]) * s, av.r * s)
        heads.append(hc)
    # caption + speaker tag at the speaking face (app.py: captions per face)
    hx, hy, hr = heads[1]
    bw = 190
    out.append(C.speech_bubble(hx - bw / 2 + 40, top - 112, bw, 66, C.ACCENT, C.SW2, tail="left"))
    out.append(C.text_lines(hx - bw / 2 + 70, top - 87, [120, 80], 20, C.ACCENT, 7))
    # previous speaker's caption (older, dim)
    px, py, pr = heads[0]
    # switch: previous speaker -> current speaker
    p0 = np.array([px + pr * 0.9, py - pr * 0.9])
    p1 = np.array([hx - hr * 1.15, hy - hr * 0.55])
    out.append(C.curved_arrow(p0, (p0 + p1) / 2 + [0, -70], p1, C.ACCENT, C.SW2, 16, dash="10 10"))
    return "".join(out)


# ------------------------------------------------------------------ 02a: phantom sensation principle
def phantom_principle():
    doc = C.Doc()
    parts = {}
    xl, xr = 640, 1500
    rows = [0.2, 0.5, 0.8]
    for r, b in enumerate(rows):
        y = 250 + r * 290
        th = math.degrees(math.asin(2 * b - 1))
        w = weights2(th)
        aL, aR = w[2], w[0]
        el = []
        # skin
        el.append(C.path(f"M{xl - 170},{y} Q{(xl + xr) / 2},{y + 26} {xr + 170},{y}", C.LINE, C.SW))
        # amplitude bars (commanded, energy model)
        for xm, a in ((xl, aL), (xr, aR)):
            hh = 150 * a
            el.append(C.rrect(xm - 18, y - 46 - hh, 36, hh, 8, None, 0, fill=C.ACCENT))
            el.append(C.line(xm - 30, y - 46, xm + 30, y - 46, C.LINE2, C.SW3))
            # motor on the skin + real vibration (solid)
            el.append(C.rrect(xm - 34, y - 26, 68, 22, 8, C.ACCENT, C.SW2, fill=C.ACCENT))
            for k in range(3):
                rr = (34 + 22 * k) * (0.5 + 0.5 * a)
                el.append(f'<path d="M{C.f(xm - rr)},{C.f(y + 8)} A{C.f(rr)},{C.f(rr * 0.55)} 0 0 0 {C.f(xm + rr)},{C.f(y + 8)}" '
                          f'fill="none" stroke="{C.ACCENT}" stroke-width="{C.SW3}" stroke-linecap="round" '
                          f'opacity="{C.f((0.25 + 0.75 * a) * (1 - 0.25 * k))}"/>')
        # phantom (virtual) point: dashed
        xp = xl + b * (xr - xl)
        yp = y + 26 * 4 * ((xp - (xl - 170)) / (xr - xl + 340)) * (1 - (xp - (xl - 170)) / (xr - xl + 340))
        el.append(C.circle(xp, yp - 30, 22, C.ACCENT, C.SW2, dash="8 9"))
        for k in range(2):
            rr = 48 + 26 * k
            el.append(f'<path d="M{C.f(xp - rr)},{C.f(yp + 6)} A{C.f(rr)},{C.f(rr * 0.55)} 0 0 0 {C.f(xp + rr)},{C.f(yp + 6)}" '
                      f'fill="none" stroke="{C.ACCENT}" stroke-width="{C.SW3}" stroke-linecap="round" stroke-dasharray="8 9"/>')
        el.append(C.line(xp, yp - 56, xp, y - 150, C.ACCENT, C.SW3, dash="2 10"))
        svg = "".join(el)
        parts[f"row_b{int(b * 100):02d}"] = (svg, (xl - 190, y - 250, xr - xl + 380, 340))
        doc.add(svg)
    main = C.save(doc, OUT / "figure_02a_phantom_sensation")
    for n, (svg, box) in parts.items():
        C.save_part(svg, box, OUT / "parts_02a" / n)
    return main


# ------------------------------------------------------------------ 02b: direction encoding (2 motors)
def direction_encoding():
    doc = C.Doc()
    parts = {}
    angles = [-90, -45, 0, 45, 90, 150]
    xs = np.linspace(205, 1715, len(angles))
    cy = 330
    s = 0.62
    for th, cx in zip(angles, xs):
        svg, geo = C.head_top(cx, cy, s, C.LINE, C.SW2)
        el = [svg]
        for m in geo["mics"]:
            el.append(C.mic_dot(*m, s, C.LINE2, C.SW3 * 0.8))
        w = weights2(th)
        amp = {"R": w[0], "L": w[2]}
        dbl = behind(th)
        for side, (mx, my) in geo["motors"].items():
            a = amp[side]
            for k in range(3 if dbl else 2):
                rr = (20 + 13 * k) * (0.45 + 0.75 * a)
                el.append(C.circle(mx, my, rr, C.ACCENT, C.SW3, opacity=C.f(0.2 + 0.7 * a * (1 - 0.3 * k))))
            el.append(C.motor_symbol(mx, my, s, C.ACCENT, C.SW3, fill=C.ACCENT if a > 0.05 else "none"))
        if dbl:            # double tap: two short pulses (two dots outside each active motor)
            for side, (mx, my) in geo["motors"].items():
                if amp[side] > 0.05:
                    for k in (-1, 1):
                        el.append(C.dot(mx + k * 10, my + 48, 6.5, C.ACCENT))
        b = (1 + math.sin(math.radians(th))) / 2
        L, R = np.array(geo["motors"]["L"]), np.array(geo["motors"]["R"])
        p = L + b * (R - L)
        el.append(C.circle(p[0], p[1], 12, C.ACCENT, C.SW3, dash="4 6"))
        u = np.array([math.sin(math.radians(th)), -math.cos(math.radians(th))])
        src = np.array([cx, cy]) + u * np.array([170, 205])
        el.append(C.dot(*src, 11, C.ACCENT))
        el.append(C.arrow(*(src - u * 22), *(np.array([cx, cy]) + u * np.array([100, 125])), C.ACCENT, C.SW3, 13))
        svg = "".join(el)
        parts[f"head_{'m' if th < 0 else 'p'}{abs(th):03d}"] = (svg, (cx - 150, cy - 210, 300, 400))
        doc.add(svg)
    # commanded amplitude vs direction (weights2), no labels: R cyan, L light grey, markers at the 6 views
    gx0, gx1, gy0, gy1 = 205, 1715, 650, 900
    th = np.linspace(-180, 180, 361)
    W = np.array([weights2(t) for t in th])
    X = gx0 + (th + 180) / 360 * (gx1 - gx0)
    el = [C.line(gx0, gy1, gx1, gy1, C.LINE2, C.SW3)]
    for t in (-90, 90):                              # behind regions: |theta| > 90 (double tap)
        pass
    for lo, hi in ((-180, -90), (90, 180)):
        xa, xb = gx0 + (lo + 180) / 360 * (gx1 - gx0), gx0 + (hi + 180) / 360 * (gx1 - gx0)
        el.append(C.rrect(xa, gy0 - 10, xb - xa, gy1 - gy0 + 10, 0, None, 0, fill=C.LINE2, opacity=0.10))
    el.append(C.poly(list(zip(X, gy1 - W[:, 2] * (gy1 - gy0))), C.LINE, C.SW))
    el.append(C.poly(list(zip(X, gy1 - W[:, 0] * (gy1 - gy0))), C.ACCENT, C.SW))
    for t, cx in zip(angles, xs):
        xx = gx0 + (t + 180) / 360 * (gx1 - gx0)
        w = weights2(t)
        el.append(C.line(xx, gy1, xx, gy0 - 20, C.LINE2, C.SW3, dash="3 9"))
        el.append(C.dot(xx, gy1 - w[0] * (gy1 - gy0), 9, C.ACCENT))
        el.append(C.dot(xx, gy1 - w[2] * (gy1 - gy0), 9, C.LINE))
    svg = "".join(el)
    parts["amplitude_curve"] = (svg, (gx0 - 20, gy0 - 40, gx1 - gx0 + 40, gy1 - gy0 + 60))
    doc.add(svg)
    main = C.save(doc, OUT / "figure_02b_directional_haptics")
    for n, (svg, box) in parts.items():
        C.save_part(svg, box, OUT / "parts_02b" / n)
    return main


def build():
    doc = C.Doc()
    parts = {}
    for name, fn in (("linguistic", linguistic), ("prosody", prosody), ("direction", direction),
                     ("turn_taking", turn_taking)):
        x, y = CARDS[name]
        g = fn(x, y)
        parts[name] = (g, (x + 10, y + 10, CW - 20, GH + 30))
        doc.add(card(x, y), g)
        parts[f"card_{name}"] = (card(x, y) + g, (x - 4, y - 4, CW + 8, CH + 8))
    main = C.save(doc, OUT / "figure_02_multimodal")
    for n, (svg, box) in parts.items():
        C.save_part(svg, box, OUT / "parts" / n)
    # avatar-free icons, for the slide
    C.save_part(direction_scene(300, 300, 1.0, active=55.0, others=(-60.0,), R=250), (0, 0, 600, 600),
                OUT / "parts" / "direction_topview_large")
    print("prosody:", prosody.info)
    return [main, phantom_principle(), direction_encoding()]


if __name__ == "__main__":
    build()
