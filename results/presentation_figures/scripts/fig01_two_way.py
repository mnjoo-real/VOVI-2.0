"""Figure 01 - TWO-WAY.

Hearing user (left) speaks -> speech-to-sign -> the deaf user's glasses show the VOVI avatar.
Deaf user (right) signs  -> sign-to-text   -> the hearing user's glasses show the recognised words.

Sources
  people        avatar.render: player.rest_frame + jawOpen (speaking) / HUD player output for
                "만나서 반갑습니다." at the sign 만나다 (signing)
  glasses       presentation layer over the renderer's eye positions
  deaf HUD      layout of vovi_hud/app.py render_glasses (direction arrows in the top corners, speaker
                box left, avatar right, caption across the bottom = hardware/hud/HUD Design.jpg); the
                avatar is the HUD player's output for "회의실 어디에 있어요?" (KSL wh-question, brows up)
  hearing HUD   layout of vovi_hud/app.py render_hearing (header, two earlier words small and dim,
                newest recognised word large in the middle, three dots while the signer is signing)
"""
from __future__ import annotations

import avatar as A
import common as C

OUT = C.OUT / "01_two_way"
CROP = (40, 62, 320, 372)
PEOPLE = A.replace(A.STYLE, motion=False)   # the two users: no motion trail (that is a VOVI output feature)            # avatar box (renderer units): head + shoulders + arms at rest


def hud_hearing(x, y, w, h) -> str:
    out = [C.rrect(x, y, w, h, 26, C.LINE2, C.SW2)]
    cx = x + w / 2
    out.append(C.line(cx - 55, y + 34, cx + 55, y + 34, C.LINE2, C.SW3 + 1))               # header (lang -> text)
    out.append(C.line(cx - 80, y + 78, cx + 80, y + 78, C.DIM, 9))                          # earlier words
    out.append(C.line(cx - 58, y + 108, cx + 58, y + 108, C.DIM, 9))
    out.append(C.line(cx - 130, y + h * 0.60, cx + 130, y + h * 0.60, C.ACCENT, 22))         # newest word, large
    for i in range(3):                                                                       # signing ... dots
        out.append(C.dot(cx + (i - 1) * 26, y + h - 30, 6, C.LINE if i == 1 else C.DIM))
    return "".join(out)


def hud_deaf(x, y, w, h) -> str:
    out = [C.rrect(x, y, w, h, 26, C.LINE2, C.SW2)]
    a = 30
    for d, x0 in ((-1, x + 22), (1, x + w - 22 - a)):                                        # direction arrows
        tip = (x0, y + 32) if d < 0 else (x0 + a, y + 32)
        base = x0 + a if d < 0 else x0
        tri = [tip, (base, y + 32 - a * 0.55), (base, y + 32 + a * 0.55)]
        out.append(C.poly(tri, C.ACCENT if d < 0 else C.DIM, C.SW3, closed=True,
                          fill=C.ACCENT if d < 0 else "none"))
    cap_y = y + h - 46                                                                        # caption
    out.append(C.line(x + 40, cap_y, x + w - 40, cap_y, C.LINE, 9))
    out.append(C.line(x + 40, cap_y + 24, x + w * 0.55, cap_y + 24, C.LINE, 9))
    # speaker box (left)
    bx, by = x + 26, y + h * 0.42
    out.append(C.rrect(bx, by, 92, 46, 8, C.LINE2, C.SW3))
    out.append(C.line(bx + 18, by + 23, bx + 74, by + 23, C.LINE, 8))
    # sign avatar (right): HUD player output, KSL wh-question
    frames, k, _ = A.pick("ko", "회의실 어디에 있어요?", "회의실", 0.65)
    av = A.render_seq(frames, k)
    top, bottom = y + 50, cap_y - 24
    hh = bottom - top
    crop = (64, 74, 296, 300)
    ww = hh * (crop[2] - crop[0]) / (crop[3] - crop[1])
    out.append(C.clipped(A.place(av.svg(), x + w - ww - 24, top, hh, crop), x + w * 0.35, top, w * 0.65 - 8, hh))
    return "".join(out)


def build():
    parts = {}
    # --- people
    hear = A.render(A.rest({"jawOpen": 0.42, "mouthFunnel": 0.1}))
    H = 420
    W = H * (CROP[2] - CROP[0]) / (CROP[3] - CROP[1])
    lx, rx, py = 150, 1920 - 150 - W, 110
    s = H / (CROP[3] - CROP[1])
    mouth = hear.P(0.0, 0.45)
    mx, my = lx + (mouth[0] - CROP[0]) * s, py + (mouth[1] - CROP[1]) * s
    left = A.place(hear.svg(glasses=True), lx, py, H, CROP) + C.sound_waves(mx + 88, my, 1.0, C.ACCENT, C.SW, 3, 1)
    parts["hearing_user"] = (left, (lx - 10, py - 10, W + 150, H + 20))

    frames, k, _ = A.pick("ko", "만나서 반갑습니다.", "만나다", 0.65)
    deaf = A.render_seq(frames, k, PEOPLE)
    right = A.place(deaf.svg(glasses=True), rx, py, H, CROP)
    parts["deaf_signer"] = (right, (rx - 10, py - 10, W + 20, H + 20))

    # --- arrows (gap in the middle for the method name)
    x0, x1 = lx + W + 130, rx - 40
    a1 = C.arrow(x0, 250, x1, 250, C.ACCENT, C.SW, 24, gap=(0.27, 0.73))
    a2 = C.arrow(x1, 420, x0, 420, C.ACCENT, C.SW, 24, gap=(0.27, 0.73))
    parts["arrow_speech_to_sign"] = (a1, (x0 - 10, 215, x1 - x0 + 20, 70))
    parts["arrow_sign_to_text"] = (a2, (x0 - 10, 385, x1 - x0 + 20, 70))

    # --- HUDs (under each person)
    hw, hh = 500, 320
    hl = hud_hearing(lx + W / 2 - hw / 2, 650, hw, hh)
    hd = hud_deaf(rx + W / 2 - hw / 2, 650, hw, hh)
    parts["hud_hearing"] = (hl, (lx + W / 2 - hw / 2 - 6, 644, hw + 12, hh + 12))
    parts["hud_deaf"] = (hd, (rx + W / 2 - hw / 2 - 6, 644, hw + 12, hh + 12))

    doc = C.Doc()
    for svg, _ in parts.values():
        doc.add(svg)
    main = C.save(doc, OUT / "figure_01_two_way")
    for name, (svg, box) in parts.items():
        C.save_part(svg, box, OUT / "parts" / name)
    return main


if __name__ == "__main__":
    build()
