"""Simple diagrams for the short DoctorSIGN design brief (공모전 첨부용, 비전문가용).

    .venv/bin/python -m doctorsign.brief.make_brief_figures

Example sentences/glosses are real outputs of the VOVI code (grammar/gloss translator and
vovi_recog.sentence); people and avatars are rough sketches.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from doctorsign.make_figures import (BL, BL_L, CON, DK, GR, INK2, PU, PU_L, Circle, FancyBboxPatch, Polygon,
                                     Rectangle, arrow, box, cam_icon, canvas, mic_icon, plt, sketch_signer)

OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(exist_ok=True)


def save(fig, name):
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print("wrote", name)


def text_lines(ax, cx, cy, w, col, n=3):
    for i in range(n):
        ax.add_patch(FancyBboxPatch((cx - w / 2, cy + 2.2 - i * 2.2), w * (1 if i < n - 1 else 0.6), 1.2,
                                    boxstyle="round,pad=0,rounding_size=0.5", fc=col, ec="none", alpha=0.55, zorder=5))


def fig_how():
    from vovi_hud.lang import PROFILES
    from vovi_hud.sign.dictionary import SignDictionary
    from vovi_recog.sentence import translate
    prof = PROFILES["ko"]()
    tr = prof.make_translator(SignDictionary(prof.sign_dir).load())
    q = "어디가 아프세요?"
    gl = [t.label for t in tr.translate(q)]
    ans_gl = ["배", "아프다", "어제"]
    ans = translate(ans_gl)

    fig, ax, H = canvas(7.2, 3.45)
    xs = [1, 26, 51, 76]
    w, h = 23, 15.5

    def row(y, col, light, title, steps):
        ax.text(1, y + h + 2.6, title, fontsize=8.6, weight="bold", color=col, va="center")
        for i, (x, (head, draw, ex)) in enumerate(zip(xs, steps)):
            box(ax, x, y, w, h, col=col, fc=light if i in (0, 3) else "white", lw=1.3)
            ax.text(x + w / 2, y + h - 2.0, head, fontsize=6.9, weight="bold", ha="center", va="center", color=DK)
            draw(x + w / 2, y + 7.4)
            ax.text(x + w / 2, y + 2.0, ex, fontsize=6.3, ha="center", va="center", color=col, weight="bold")
            if i < 3:
                arrow(ax, (x + w + 0.2, y + h / 2), (xs[i + 1] - 0.2, y + h / 2), col, lw=1.6, ms=9)

    def word(t, col):
        return lambda cx, cy: ax.text(cx, cy, t, fontsize=7.6, ha="center", va="center", color=DK,
                                      bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=col, lw=0.9))

    def glosses(gs, col):
        def f(cx, cy):
            n = len(gs)
            for k, g in enumerate(gs):
                bx = cx + (k - (n - 1) / 2) * 6.6
                ax.text(bx, cy, f"[{g}]", fontsize=6.8, ha="center", va="center", weight="bold", color=DK,
                        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=col, lw=0.9))
        return f

    def points(cx, cy):
        rng = np.random.default_rng(3)
        sketch_signer(ax, cx, cy - 1.5, 1.6, col="#c9d3da", lw=0.9, hand="chin")
        for (px, py) in ((cx - 2.0, cy - 1.5), (cx + 2.0, cy - 1.5), (cx, cy + 0.4), (cx + 0.9, cy - 0.95),
                         (cx - 2.4, cy - 2.8), (cx + 2.5, cy - 2.8)):
            ax.add_patch(Circle((px, py), 0.35, fc=BL, ec="none", zorder=9))
        for k in range(7):
            ax.add_patch(Circle((cx + 0.9 + rng.normal(0, 0.45), cy - 0.95 + rng.normal(0, 0.45)), 0.2, fc=PU,
                                ec="none", zorder=9))

    row(H - 23, PU, PU_L, "① 의료진 → 환자 : 말을 수어로", [
        ("의료진이 말해요", lambda cx, cy: mic_icon(ax, cx, cy - 0.5, 1.2, col=PU), f"“{q}”"),
        ("AI가 말을 글자로 받아써요", word(q, PU), "음성 인식"),
        ("글자를 수어 단어로 바꿔요", glosses(gl, PU), "수어 단어 순서 + 표정 정보"),
        ("아바타가 수어로 보여줘요", lambda cx, cy: sketch_signer(ax, cx, cy - 1.0, 1.7, col=BL, brow=1, eye=1.4,
                                                          lw=1.1), "환자쪽 투명 화면"),
    ])
    row(2.5, BL, BL_L, "② 환자 → 의료진 : 수어를 글자로", [
        ("환자가 수어로 답해요", lambda cx, cy: sketch_signer(ax, cx, cy - 1.0, 1.7, col=BL, lw=1.1), "카메라로 촬영"),
        ("AI가 손과 몸의 움직임을 읽어요", points, "손·팔·어깨 위치를 점으로"),
        ("어떤 수어 단어인지 알아맞혀요", glosses(ans_gl, BL), "수어 단어를 하나씩 인식"),
        ("한국어 문장으로 보여줘요", word(ans, BL), "의료진쪽 화면"),
    ])
    ax.text(99, 0.6, "그림 속 단어와 문장은 VOVI 시제품 코드에 실제로 넣어 얻은 결과 · 사람과 아바타는 개략도", fontsize=5.4,
            ha="right", color=GR)
    save(fig, "b2_how_it_works")


def fig_optics():
    fig, ax, H = canvas(7.2, 2.6)
    # base + display + plate (side view, simplified)
    bx0, bx1, by = 36, 64, 6
    ax.add_patch(Rectangle((bx0, by), bx1 - bx0, 3.2, fc="#d9dadc", ec=DK, lw=0.8))
    ax.add_patch(Rectangle((bx0 + 2, by + 3.2), 17, 0.8, fc="#2b2f36", ec="none"))
    top, bot = (bx0 + 1.5, by + 3.4 + 19), (bx0 + 20.5, by + 3.4)
    ax.plot(*zip(top, bot), color="#6fa3c8", lw=3.2, zorder=3)
    ax.add_patch(Rectangle((bx1 - 3.5, by + 3.2), 1.0, 9, fc="#5b5f66", ec="none"))
    # people
    for cx, col, lab in ((9, "#a9c9f1", "농인 환자"), (91, "#c4bdf1", "의료진")):
        ax.add_patch(Circle((cx, 20), 4.2, fc=col, ec="none"))
        ax.add_patch(FancyBboxPatch((cx - 5, 2), 10, 12, boxstyle="round,pad=0,rounding_size=3", fc=col, ec="none"))
        ax.text(cx, 27.5, lab, fontsize=7.4, weight="bold", ha="center", color=BL if cx < 50 else PU)
    # rays: display light up -> plate -> to patient
    for x in (bx0 + 7, bx0 + 13):
        yy = by + 3.4 + (bot[0] - x)
        ax.plot([x, x], [by + 4.0, yy], color=BL, lw=1.3)
        arrow(ax, (x, yy), (14, yy), BL, lw=1.3, ms=8)
    arrow(ax, (86, 21), (14, 21), GR, lw=1.1, ls=(0, (3, 2)), ms=8)
    ax.text(73, 23.0, "의료진의 모습은 투명한 판을\n그대로 통과해서 보여요", fontsize=6.4, ha="center", va="bottom", color=INK2, linespacing=1.3)
    ax.text(27, 9.6, "판에 비친 화면\n(수어 아바타 · 자막)", fontsize=6.6, ha="center", va="center", color=BL, weight="bold",
            linespacing=1.4)
    ax.annotate("화면 (위를 보게 눕힘)", (bx0 + 12, by + 4.0), (bx0 + 6, 2.2), fontsize=6.4, ha="center", color=DK,
                arrowprops=dict(arrowstyle="-", lw=0.6, color=GR))
    ax.annotate("반투명 판 (45°)", (bx0 + 4, by + 3.4 + 16.5), (27, 25.6), fontsize=6.4, ha="center", color=DK,
                arrowprops=dict(arrowstyle="-", lw=0.6, color=GR))
    ax.annotate("의료진용 작은 화면 · 마이크", (bx1 - 3, by + 10), (bx1 + 10, 6.2), fontsize=6.4, ha="center", color=PU,
                arrowprops=dict(arrowstyle="-", lw=0.6, color=GR))
    save(fig, "b3_transparent_screen")


def fig_city():
    fig, ax, H = canvas(7.2, 2.2)
    ins = [("건강보험심사평가원\n의료기관 위치 · 시설 정보", DK), ("닥터SIGN 설치 · 운영 현황", PU),
           ("시설별 이용 건수\n(개인을 알 수 없는 통계)", BL)]
    for i, (t, c) in enumerate(ins):
        y = H - 9 - i * 9.5
        box(ax, 1, y, 27, 7.4, t, col=c, fs=6.6)
        arrow(ax, (28.2, y + 3.7), (37.8, H / 2), c, lw=1.2, ms=8)
    box(ax, 38, H / 2 - 6.5, 25, 13, "도시 의료 접근성\n정보", col=DK, fc="#f4f4f2", fs=8.2, weight="bold", lw=1.5)
    outs = [("시민", "가까운 ‘수어 소통 가능’ 병원 ·\n보건소를 찾아 혼자 방문", BL),
            ("세종시 · 부산시", "이용이 많은 지역을 파악해\n단말 추가 설치 · 확대", PU)]
    for i, (who, t, c) in enumerate(outs):
        y = H / 2 + 2.6 - i * 13
        arrow(ax, (63.2, H / 2 + (3 - 6 * i)), (71.8, y + 4.6), c, lw=1.4, ms=9)
        box(ax, 72, y, 27, 9.2, col=c, fc=BL_L if c == BL else PU_L)
        ax.text(85.5, y + 7.2, who, fontsize=7.2, weight="bold", ha="center", va="center", color=c)
        ax.text(85.5, y + 3.3, t, fontsize=6.3, ha="center", va="center", color=DK, linespacing=1.35)
    save(fig, "b4_city_data")


if __name__ == "__main__":
    fig_how()
    fig_optics()
    fig_city()
