"""Scene 7 - From prototype to impact. Solid mint = exists today; dashed orange = what the grant would fund."""
from pathlib import Path

from scenes.common import *  # noqa: F403
from draw import image_file

ROOT = Path(__file__).resolve().parents[3]


def tile(i, x, y, w, h, inner, label, sub, op):
    clip = f'<clipPath id="tile{i}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22"/></clipPath>'
    return group(clip + rect(x, y, w, h, rx=22, fill="#000000")
                 + f'<g clip-path="url(#tile{i})">{inner}</g>'
                 + rect(x, y, w, h, rx=22, stroke="#2B3545", sw=3)
                 + text(x, y + h + 46, label, 30, C["text"], 700)
                 + text(x, y + h + 82, sub, 24, C["text2"], 500), op)


def render(ctx, t, sc):
    b = sc["beats"]
    out = ""
    # ---------------- what exists
    p1 = 1 - ease(seg(t, b["grant"] - 0.4, b["grant"]))
    if p1 > 0:
        a = text(90, 120, "Built so far", 54, C["text"], 700, op=ease(seg(t, 0, 0.4)))
        imgs = sc["proto_images"]
        tw, th, ty = 540, 360, 175
        xs = [90, 690, 1290]
        o = [ease_out(seg(t, b["proto"] + 0.2 * i, b["proto"] + 0.2 * i + 0.5)) for i in range(3)]
        a += tile(0, xs[0], ty, tw, th, rect(xs[0], ty, tw, th, fill="#F7F7F7") + image_file(ROOT / imgs[0], xs[0] - tw * 0.2, ty - th * 0.2, tw * 1.4, th * 1.4),
                  "Glasses for Deaf signers", "Prototype (3D design): display, 4 mics, 4 motors", o[0])
        av = ctx.question_sign((t * 1.0) % 4.4)
        a += tile(1, xs[1], ty, tw, th, neon_panel(ctx, av, xs[1] + (tw - 360 * 0.88) / 2, ty + 6, 0.88),
                  "Speech-to-sign avatar", "Real VOVI renderer output (KSL)", o[1])
        a += tile(2, xs[2], ty, tw, th, rect(xs[2], ty, tw, th, fill="#F7F7F7") + image_file(ROOT / imgs[1], xs[2] - tw * 0.2, ty - th * 0.2, tw * 1.4, th * 1.4),
                  "Glasses for hearing staff", "Prototype (3D design): camera, see-through display", o[2])
        bo = ease(seg(t, b["badges"], b["badges"] + 0.5))
        for i, s_ in enumerate(sc["achievements"]):
            a += chip(960, 760 + i * 80, s_, C["mint"], filled=True, size=34, anchor="middle",
                      op=ease(seg(t, b["badges"] + 0.3 * i, b["badges"] + 0.3 * i + 0.4)))
        a += text(960, 935, "KSL sign recognition: 2,791 isolated signs · speech → KSL with grammar markers", 26, C["text2"], 500,
                  "middle", op=bo)
        out += group(a, p1)
    # ---------------- what the grant enables
    p2 = ease(seg(t, b["grant"] - 0.2, b["grant"] + 0.3)) * (1 - ease(seg(t, b["end"] - 0.4, b["end"])))
    if p2 > 0:
        a = text(960, 250, "With the MoveNow grant", 58, C["text"], 700, "middle")
        a += text(960, 315, "Next steps (planned)", 30, C["orange"], 600, "middle")
        for i, s_ in enumerate(sc["grant_plans"]):
            cx, cy = 960 + (-330 if i % 2 == 0 else 330), 470 + (i // 2) * 130
            a += chip(cx, cy, s_, C["orange"], dashed=True, size=36, anchor="middle",
                      op=ease(seg(t, b["grant"] + 0.25 * i, b["grant"] + 0.25 * i + 0.4)))
        a += text(960, 790, "Developed and evaluated together with Deaf signers", 32, C["text2"], 500, "middle",
                  op=ease(seg(t, b["grant"] + 1.4, b["grant"] + 1.9)))
        out += group(a, p2)
    # ---------------- end card
    p3 = ease(seg(t, b["end"], b["end"] + 0.6))
    if p3 > 0:
        a = wordmark(710, 170, 0.62)
        a += text(960, 520, "Equal Communication.", 76, C["text"], 700, "middle")
        a += text(960, 615, "Equal Access to Healthcare.", 76, C["mint"], 700, "middle", op=ease(seg(t, b["end"] + 0.4, b["end"] + 1.0)))
        a += text(960, 760, "VOVI is designed to complement — not replace — professional sign language interpreters.", 28, C["text2"], 500, "middle",
                  op=ease(seg(t, b["end"] + 0.9, b["end"] + 1.4)))
        a += text(960, 990, "Scenes are simulated; the app and hospital deployment are concepts. "
                  "KSL motion data: 한국저작권위원회 「일상생활 수어」 (2022), 공유마당, CC BY.",
                  20, C["dim"], 500, "middle", op=ease(seg(t, b["end"] + 0.9, b["end"] + 1.4)))
        out += group(a, p3)
    return out
