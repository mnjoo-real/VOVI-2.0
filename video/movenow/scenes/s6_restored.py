"""Scene 6 - Communication restored: before / after at the desk, then the name call again, now with
a caption and a vibration cue from the caller's side (direction finding is in the prototype; its
use in a hospital waiting room is a concept)."""
from scenes.common import *  # noqa: F403
from avatar import idle, speaking


def mini_desk(ctx, t, after: bool, x, y, s, op):
    over = ""
    if after:
        k = (t * 0.7) % 1.0
        over += arrow(1060, 330, 660, 330, C["lblue"], 6, prog=1.0) + arrow(700, 470, 1080, 470, C["mint"], 6, prog=1.0)
        over += circle(1060 - 400 * k, 330, 9, fill=C["lblue"]) + circle(700 + 380 * k, 470, 9, fill=C["mint"])
        over += check(880, 230, 30, C["mint"], sw=9, prog=seg(t, 1.6, 2.2))
        pat = ctx.patient_sign((t - 0.6) % 4.2, look=(0.25, 0))
        scene = desk_scene(ctx, t, pat, glasses=True, glow=0.8, extra_over=over)
    else:
        over += arrow(1060, 330, 700, 330, C["lblue"], 6, op=0.5, dash="14 12") + cross(660, 330, 26, C["orange"])
        over += arrow(700, 470, 1060, 470, C["mint"], 6, op=0.5, dash="14 12") + cross(1100, 470, 26, C["orange"])
        scene = desk_scene(ctx, t, extra_over=over)
    clip = f'<clipPath id="mini{int(after)}"><rect x="0" y="0" width="{W}" height="{H}" rx="40"/></clipPath>'
    return group(clip + f'<g clip-path="url(#mini{int(after)})">{scene}</g>'
                 + rect(0, 0, W, H, rx=40, stroke=C["mint"] if after else "#3A4555", sw=6), op, x, y, s)


def render(ctx, t, sc):
    b = sc["beats"]
    out = ""
    # ---------------- before / after
    ao = 1 - ease(seg(t, b["waiting"] - 0.4, b["waiting"]))
    if ao > 0:
        a = text(60 + 420, 150, "BEFORE", 34, C["text2"], 700, "middle", ls=3)
        a += mini_desk(ctx, t, False, 60, 180, 0.437, 0.55)
        ai = ease(seg(t, b["after"], b["after"] + 0.5))
        a += text(1020 + 420, 150, "WITH VOVI", 34, C["mint"], 700, "middle", ls=3, op=ai)
        a += mini_desk(ctx, t, True, 1020, 180, 0.437, ai)
        for i, s_ in enumerate(["Speech only", "Communication breakdown"]):
            a += chip(480, 720 + i * 64, s_, C["text2"], size=28, anchor="middle")
        for i, s_ in enumerate(["Two-way communication", "Independent participation", "Equal access to information"]):
            a += chip(1440, 720 + i * 64, s_, C["mint"], filled=(i == 0), size=28, anchor="middle",
                      op=ease(seg(t, b["after"] + 0.6 + i * 0.35, b["after"] + 1.0 + i * 0.35)))
        a += tag(60, 40, "SIMULATED SCENARIO")
        out += group(a, ao)
    # ---------------- the name call, again
    bo = ease(seg(t, b["waiting"] - 0.4, b["waiting"]))
    if bo > 0:
        c0, c1 = b["call"]
        name = ctx.story["patient_name_ko"]
        nurse_fr = speaking(t, name, c0, c1 - c0, seed=0.9, look=(-0.2, 0)) if c0 <= t <= c1 else idle(t, seed=0.9, look=(-0.2, 0))
        turn = ease(seg(t, b["turn"], b["turn"] + 0.5))
        pat_fr = idle(t, seed=0.1, look=(-0.05 + 0.45 * turn, 0.25 * (1 - turn)))
        over = speech_bubble(1190, 120, t, C["nurse"], c0 <= t <= c1, fade(t, c0 - 0.1, c1 + 0.4), tail="right", label="CALLING A NAME")
        over += sound_waves(1530, 470, t, C["nurse"], direction=-1, op=fade(t, c0, c1 + 0.3))
        # haptic: vibration on the patient's left temple (the caller's side = viewer's right)
        ho = fade(t, b["haptic"], b["haptic"] + 1.6, 0.1, 0.3)
        hx, hy = 420 + 395 * 0.62, 300 + 222 * 0.62
        for i in range(3):
            ph = ((t - b["haptic"]) * 2.2 + i / 3) % 1.0
            over += circle(hx, hy, 14 + 40 * ph, stroke=C["orange"], sw=4, op=ho * (1 - ph))
        over += text(hx + 40, hy - 95, "vibrates on the caller\u2019s side", 24, C["orange"], 600, op=ho)
        # what the patient's display shows (inset)
        io = fade(t, b["haptic"] - 0.1, 99, 0.3, 0.01)
        inset = rect(0, 0, 470, 190, rx=24, fill="#000000", stroke=C["neon_hand"], sw=2.5)
        inset += text(24, 40, "PATIENT’S DISPLAY", 20, C["neon_ink"], 700, ls=2)
        inset += text(30, 120, name, 52, "#FFFFFF", 700, family=FONT_KO)
        inset += arrow(440, 104, 310, 104, C["neon_ink"], 8, head=24)
        inset += text(375, 160, "caller: your left", 22, C["neon_ink"], 600, "middle")
        over += group(f'<g filter="url(#glow)">{inset}</g>', io, 60, 120)
        ko = ease(seg(t, b["turn"] + 0.4, b["turn"] + 0.8))
        over += check(640, 300, 26, C["mint"], sw=8, prog=ko) + text(690, 312, "Call noticed", 30, C["mint"], 700, op=ko)
        out += group(waiting_scene(ctx, t, pat_fr, nurse_fr, pat_glasses=True, glow=0.8, extra_over=over)
                     + tag(60, 40, "DIRECTION CUE: PROTOTYPE  ·  HOSPITAL USE: CONCEPT", C["orange"]), bo)
    return out
