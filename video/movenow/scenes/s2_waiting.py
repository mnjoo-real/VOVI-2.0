"""Scene 2 - An audio-only healthcare environment: the patient is called by voice and the call is
missed; then the survey evidence (National Institute of Korean Language, 2023 survey, pub. 2024)."""
import math

from scenes.common import *  # noqa: F403
from avatar import speaking, idle


def ring(cx, cy, r, frac, color, sw=26, op=1.0):
    """Progress ring from 12 o'clock, clockwise."""
    frac = clamp(frac, 0, 0.9999)
    a = 2 * math.pi * frac
    x1, y1 = cx, cy - r
    x2, y2 = cx + r * math.sin(a), cy - r * math.cos(a)
    large = 1 if frac > 0.5 else 0
    bg = circle(cx, cy, r, stroke="#253041", sw=sw)
    arc = path(f"M{f(x1)},{f(y1)} A{f(r)},{f(r)} 0 {large} 1 {f(x2)},{f(y2)}", color, sw) if frac > 0.001 else ""
    return group(bg + arc, op)


def render(ctx, t, sc):
    b = sc["beats"]
    name = ctx.story["patient_name_ko"]
    calls = [b["call1"], b["call2"]]
    nurse_fr = idle(t, seed=0.9, look=(-0.2, 0))
    for a, e in calls:
        if a <= t <= e:
            nurse_fr = speaking(t, name, a, e - a, seed=0.9, look=(-0.2, 0))
    over = ""
    for k, (a, e) in enumerate(calls):
        over += speech_bubble(1190, 120, t, C["nurse"], a <= t <= e, fade(t, a - 0.1, e + 0.5), tail="right",
                              w=300, label="CALLING A NAME" if k == 0 else "CALLING AGAIN")
    over += sound_waves(1530, 470, t, C["nurse"], direction=-1, op=fade(t, calls[0][0], calls[1][1] + 0.3))
    mo = ease_out(seg(t, b["missed"], b["missed"] + 0.35))
    over += group(cross(760, 300, 24 * mo, C["orange"]) + text(760, 365, "Call missed", 28, C["orange"], 600, "middle"), mo)
    dim = 1 - 0.9 * ease(seg(t, b["stats"], b["stats"] + 0.6))
    scene = waiting_scene(ctx, t, extra_over=over, op=dim)
    out = scene + tag(60, 50, "SIMULATED SCENARIO", op=dim)

    # ---- evidence card
    so = ease(seg(t, b["stats"], b["stats"] + 0.6))
    if so > 0:
        k = ease_out(seg(t, b["stats"] + 0.2, b["stats"] + 1.6))
        v = 83.0 * k
        card = ring(420, 420, 175, v / 100, C["mint"])
        card += text(420, 445, f"{v:.1f}%", 84, C["text"], 700, "middle")
        card += text(700, 330, "of primary sign language users in South Korea", 40, C["text"], 600)
        card += text(700, 385, "identified healthcare institutions as a priority area", 40, C["text"], 600)
        card += text(700, 440, "requiring sign language interpretation.", 40, C["text"], 600)
        s2 = ease(seg(t, b["stat2"], b["stat2"] + 0.5))
        k2 = ease_out(seg(t, b["stat2"], b["stat2"] + 1.2))
        v2 = 40.0 * k2
        card += group(ring(420, 760, 95, v2 / 100, C["blue"], sw=18)
                      + text(420, 778, f"{v2:.1f}%", 48, C["text"], 700, "middle")
                      + text(700, 735, "identified smart sign language interpretation devices", 34, C["text2"], 500)
                      + text(700, 782, "among their priority healthcare accessibility needs.", 34, C["text2"], 500), s2)
        card += text(700, 880, "Source: National Institute of Korean Language, 2023 Korean Sign Language Usage Survey (published 2024)",
                     22, C["dim"], 500)
        out += group(card, so)
    return out
