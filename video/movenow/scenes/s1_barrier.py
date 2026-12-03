"""Scene 1 - The communication barrier: speech does not reach the patient, signs do not reach the
receptionist. The failure is drawn on the channel (the arrows), not on the person."""
from scenes.common import *  # noqa: F403
from avatar import speaking, idle


def render(ctx, t, sc):
    b = sc["beats"]
    s0, s1 = b["speak"]
    sign0 = b["sign_start"]
    rec_fr = speaking(t, ctx.story["reception_question_ko"], s0, s1 - s0, seed=0.5, look=(-0.25, 0.0))
    pat_fr = ctx.patient_sign(t - sign0, look=(0.25, 0.0)) if t >= sign0 else idle(t, seed=0.1, look=(0.25, 0.0))
    over = ""
    # receptionist talks: a waveform bubble, sound arcs, and a speech arrow that greys out before the patient
    over += speech_bubble(1040, 80, t, C["lblue"], s0 <= t <= s1, fade(t, s0 - 0.1, 3.4), tail="right", label="SPEECH")
    mx, my, _ = ctx.reception.mouth_px(rec_fr, *ctx.pos["reception"][:2])
    over += sound_waves(mx - 90, my, t, C["lblue"], direction=-1, op=fade(t, s0, s1 + 0.2))
    p_sp = seg(t, s0 + 0.3, b["speech_blocked"])
    over += arrow(1060, 330, 680, 330, C["lblue"], 5, op=fade(t, s0 + 0.3, b["headline"] + 2.5, fo=0.01) * (1 - 0.55 * seg(t, b["speech_blocked"] - 0.2, b["speech_blocked"] + 0.3)),
                  dash="14 12", prog=p_sp)
    xo = ease_out(seg(t, b["speech_blocked"], b["speech_blocked"] + 0.35))
    over += cross(640, 330, 26 * xo, C["orange"], op=xo)
    over += text(640, 400, "Speech only", 26, C["orange"], 600, "middle", op=xo)
    # patient signs back: a sign arrow that stops at the counter
    p_sg = seg(t, sign0 + 0.8, b["sign_blocked"])
    over += arrow(700, 470, 1060, 470, C["mint"], 5, op=fade(t, sign0 + 0.8, 20, fo=0.01) * (1 - 0.55 * seg(t, b["sign_blocked"] - 0.2, b["sign_blocked"] + 0.3)),
                  dash="14 12", prog=p_sg)
    xo2 = ease_out(seg(t, b["sign_blocked"], b["sign_blocked"] + 0.35))
    over += cross(1100, 470, 26 * xo2, C["orange"], op=xo2)
    over += text(1100, 540, "Sign language not understood", 26, C["orange"], 600, "middle", op=xo2)
    # receptionist's puzzled bubble
    qo = fade(t, b["sign_blocked"] - 0.2, 20, fo=0.01)
    over += group(bubble(1180, 170, 120, 100, C["text2"], "right") + text(1240, 245, "?", 64, C["text"], 700, "middle"), qo)
    scene = desk_scene(ctx, t, pat_fr, rec_fr, extra_over=over)
    # headline
    ho = fade(t, b["headline"], 99, fo=0.01)
    head = group(rect(560, 905, 800, 70, rx=35, fill=C["bg"], stroke=C["orange"], sw=2.5)
                 + text(960, 952, "Communication breaks down — both ways", 34, C["text"], 700, "middle"), ho)
    return scene + tag(60, 50, "SIMULATED SCENARIO") + head
