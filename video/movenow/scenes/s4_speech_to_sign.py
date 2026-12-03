"""Scene 4 - Speech to sign language, seen through the Deaf patient's glasses.
The sign panel plays the real speech->sign output (Kiwi gloss translation + KSL grammar markers +
SignPlayer) of the receptionist's sentence, rendered by the HUD's own SvgRenderer in neon mode."""
from scenes.common import *  # noqa: F403
from avatar import speaking, idle

POV_REC = (190, -40, 1.9)       # receptionist in the patient's view: box x, y, scale


def hud_patient(ctx, t, sc, rec_fr):
    b = sc["beats"]
    q = ctx.story["reception_question_ko"]
    x, y, s = POV_REC
    world = rect(0, 0, W, H, fill=C["bg"]) + rect(0, 0, W, 300, fill="#121925")
    world += rect(90, 150, 340, 100, rx=16, fill=C["bg2"], stroke="#2E3A4A", sw=3)
    world += text(130, 215, "접수  RECEPTION", 34, C["text2"], 700, family="Apple SD Gothic Neo")
    world += ctx.reception.svg(rec_fr, x, y, s, glasses="hearing")
    world += rect(0, 930, W, 200, fill="#161E2A") + line(0, 930, W, 930, "#3A4A5E", 8)
    out = group(world, 0.9)
    # ---- HUD (neon on the see-through display)
    hud = ""
    # speaker box + direction marker (front)
    hud += rect(500, 140, 520, 470, rx=40, stroke=C["neon_ink"], sw=3, dash="18 12")
    hud += text(520, 128, "SPEAKER · FRONT", 22, C["neon_ink"], 700, ls=2)
    # sign panel
    st = t - b["sign_start"]
    hud += neon_panel(ctx, ctx.question_sign(st), 1300, 150, 1.4)
    # gloss chips under the panel (highlight = sign being played)
    lab = ctx.question_label(st) if st >= 0 else None
    gx = 1300
    for kind, g in ctx.q["tokens"]:
        on = lab == g
        w = text_width(g, 30) + 40
        hud += rect(gx, 740, w, 50, rx=25, fill=C["neon_hand"] if on else "#000000", stroke=C["neon_hand"], sw=2.5,
                    op=0.35 + 0.65 * ease(seg(st, 0, 0.3)))
        hud += text(gx + w / 2, 775, g, 30, "#000000" if on else C["neon_hand"], 700, "middle", family=FONT_KO,
                    op=0.35 + 0.65 * ease(seg(st, 0, 0.3)))
        gx += w + 14
    if ctx.q["grammar"] == "wh_question":
        hud += text(1300, 830, "+ wh-question face (brows, head)", 24, C["neon_acc"], 600, op=ease(seg(st, 0, 0.4)))
    # STT caption (front caption area)
    co = ease(seg(t, b["caption"], b["caption"] + 0.25))
    out += f'<g filter="url(#glow)">{hud}</g>'
    out += group(rect(420, 815, 700, 84, rx=18, fill="#000000", op=0.85)
                 + text(770, 872, q, 46, "#FFFFFF", 700, "middle", family=FONT_KO), co)
    return out


def render(ctx, t, sc):
    b = sc["beats"]
    s0, s1 = b["speak"]
    z0, z1 = b["zoom"]
    rec_fr = speaking(t, ctx.story["reception_question_ko"], s0, s1 - s0, seed=0.5, look=(-0.25, 0.0))
    out = ""
    # third person: speech now flows into the patient's glasses
    to = 1 - ease(seg(t, z1 - 0.4, z1))
    if to > 0:
        over = sound_waves(1210, 420, t, C["mint"], direction=-1, op=fade(t, s0, 3))
        over += arrow(1060, 330, 640, 380, C["mint"], 5, dash="14 12", prog=seg(t, s0 + 0.2, s0 + 0.9))
        scene = desk_scene(ctx, t, rec_frame=rec_fr, glasses=True, glow=0.6 + 0.4 * seg(t, s0 + 0.6, s0 + 1.0),
                           extra_over=over)
        px, py, ps = ctx.pos["patient"]
        out += zoom(scene, seg(t, z0, z1), px + 300 * ps, py + 250 * ps, 4.5, op=to)
    po = ease(seg(t, z1 - 0.5, z1))
    if po > 0:
        pov = hud_patient(ctx, t, sc, speaking(t, ctx.story["reception_question_ko"], s0, s1 - s0, seed=0.5, look=(0.0, 0.0)))
        pov += lens_frame(label="DEAF SIGNER’S VIEW", color=C["mint"])
        steps = ["Speech", "AI translation", "Sign language"]
        act = 1 + seg(t, b["caption"] - 0.4, b["caption"]) + seg(t, b["sign_start"] - 0.2, b["sign_start"] + 0.2)
        pov += pipeline(960, 80, steps, act, [C["lblue"], C["text"], C["mint"]], size=28)
        out += group(pov, po)
    return out
