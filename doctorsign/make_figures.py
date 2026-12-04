"""닥터SIGN 기술 설계서 FIGURE 01~07 (doctorsign/figures/*.svg, *.png).

    .venv/bin/python -m doctorsign.make_figures            # all
    .venv/bin/python -m doctorsign.make_figures 02 07      # some

Diagrams only. Avatars are rough generic sketches (not the VOVI renderer output).
Every example text, gloss, rule value and number is produced by / read from the VOVI code and
data at run time (see doctorsign/figures/SOURCES.md):
  vovi_hud.sign.grammar / gloss / dictionary, vovi_recog.live / train / sentence,
  results/stt/pilot_norm, logs/latency_*.csv, models/recog/summary_ksl.csv, models/recog/ksl.
Solid boxes = implemented in VOVI; dashed orange = new DoctorSIGN design (not implemented).
"""
from __future__ import annotations

import csv
import glob
import json
import statistics
import sys
from pathlib import Path

import numpy as np

from paper.make_figures import C, FONT, INK2, _wilson, plt, read  # fonts + rcParams + palette
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle, Arc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "doctorsign" / "figures"
DATA = OUT / "data"
OUT.mkdir(parents=True, exist_ok=True)
DATA.mkdir(exist_ok=True)

BL, PU, DK, GR, OK, CON = C[0], C[5], "#161616", "#8a8984", C[2], C[1]
BL_L, PU_L, CON_L, GRAY_L = "#e7f0fb", "#ecebfa", "#fdf0ea", "#f4f4f2"
plt.rcParams.update({"axes.grid": False, "svg.fonttype": "path"})

# DoctorSIGN HUD parameters (mm) - same numbers as doctorsign/cad/doctorsign_hud.scad.
# Panel width / height come from hardware/hud/cad/vovi_hud.scad (W 300, H 200).
P = dict(W=300, PL=280, ANG=45, BASE_D=260, BASE_H=40, BASE_X=330, DISP_D=190, TOP_B=22,
         STAFF_W=180, STAFF_H=110, STAFF_TILT=20)


# ================================================================ helpers
def canvas(w_in, h_in, W=100.0):
    """Axes filling the figure, data units: x 0..W, y 0..W*h/w (equal aspect, circles stay round)."""
    fig = plt.figure(figsize=(w_in, h_in))
    ax = fig.add_axes([0, 0, 1, 1])
    H = W * h_in / w_in
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax, H


def save(fig, name):
    for ext in ("svg", "png"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print("wrote", OUT / f"{name}.svg|png")


def box(ax, x, y, w, h, text="", col=DK, concept=False, fc="white", fs=6.4, weight="semibold", tc=DK, lw=1.1,
        r=0.9, z=2, va="center"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=CON_L if concept and fc == "white" else fc, ec=CON if concept else col,
                                lw=lw, ls=(0, (3, 1.6)) if concept else "-", zorder=z))
    if text:
        ax.text(x + w / 2, y + h / 2 if va == "center" else y + h - 1.2, text, ha="center", va=va, fontsize=fs,
                weight=weight, color=tc, zorder=z + 1, linespacing=1.3)


def arrow(ax, p0, p1, col=DK, lw=1.1, ls="-", ms=7, z=1, rad=0.0, style="-|>"):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=ms, lw=lw, color=col, ls=ls,
                                 zorder=z, shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}"))


def tag(ax, x, y, kind, fs=5.2, ha="left"):
    """Small pill: '구현' (implemented in VOVI) / '설계 구상' (new, not implemented)."""
    t, c = {"impl": ("구현", OK), "concept": ("설계 구상", CON), "part": ("일부 구현", C[3])}[kind]
    ax.text(x, y, t, fontsize=fs, weight="bold", color="white", ha=ha, va="center", zorder=9,
            bbox=dict(boxstyle="round,pad=0.25,rounding_size=0.6", fc=c, ec="none"))


def legend_status(ax, x, y, fs=6.2):
    box(ax, x, y - 1.2, 4.0, 2.4, col=DK)
    ax.text(x + 5, y, "VOVI에서 구현된 기능", fontsize=fs, va="center", color=DK)
    box(ax, x + 25, y - 1.2, 4.0, 2.4, concept=True)
    ax.text(x + 30, y, "닥터SIGN 신규 설계 (미구현)", fontsize=fs, va="center", color=DK)


def panel_title(ax, x, y, t, fs=7.6, ha="left"):
    ax.text(x, y, t, fontsize=fs, weight="bold", color=DK, ha=ha, va="center")


# ---------------------------------------------------------------- rough generic sketches
def sketch_face(ax, cx, cy, r, col=DK, brow=0.0, eye=1.0, mouth="flat", lw=1.2, z=5):
    """Rough face: circle, brows (brow +1 raised .. -1 lowered/knit), eyes (eye >1 wide), mouth."""
    ax.add_patch(Circle((cx, cy), r, fc="white", ec=col, lw=lw, zorder=z))
    for s in (-1, 1):
        ex, ey = cx + s * 0.38 * r, cy + 0.12 * r
        ax.add_patch(Circle((ex, ey), 0.075 * r * eye, fc=col, ec=col, zorder=z + 1))
        by = ey + 0.26 * r + 0.16 * r * brow
        if brow > 0:                                           # raised: arched brow
            tt = np.linspace(0.15 * np.pi, 0.85 * np.pi, 16)
            ax.plot(ex + 0.19 * r * np.cos(tt), by - 0.06 * r + 0.08 * r * np.sin(tt), color=col, lw=lw, zorder=z + 1,
                    solid_capstyle="round")
        else:                                                  # lowered / knit: inner end down
            inner = by - 0.12 * r * max(-brow, 0)
            ax.plot([ex - s * 0.17 * r, ex + s * 0.17 * r], [inner, by], color=col, lw=lw, zorder=z + 1,
                    solid_capstyle="round")
    my = cy - 0.42 * r
    if mouth == "flat":
        ax.plot([cx - 0.2 * r, cx + 0.2 * r], [my, my], color=col, lw=lw, zorder=z + 1, solid_capstyle="round")
    elif mouth == "frown":
        t = np.linspace(0.15 * np.pi, 0.85 * np.pi, 20)
        ax.plot(cx + 0.24 * r * np.cos(t), my - 0.1 * r + 0.14 * r * np.sin(t), color=col, lw=lw, zorder=z + 1)
    elif mouth == "open":
        ax.add_patch(Circle((cx, my), 0.09 * r, fc="none", ec=col, lw=lw, zorder=z + 1))


def sketch_signer(ax, cx, cy, s, col=BL, brow=0.0, eye=1.0, mouth="flat", lw=1.3, hand="chin", z=5):
    """Rough upper-body signer sketch (head, shoulders, two arms, round hands). Not the VOVI avatar."""
    hr = 0.55 * s
    hy = cy + 1.15 * s
    ax.plot([cx - 1.25 * s, cx + 1.25 * s], [cy, cy], color=col, lw=lw, zorder=z, solid_capstyle="round")
    ax.plot([cx, cx], [cy, hy - hr], color=col, lw=lw, zorder=z)
    ax.plot([cx - 1.25 * s, cx - 1.0 * s], [cy, cy - 1.3 * s], color=col, lw=lw, zorder=z)
    ax.plot([cx + 1.25 * s, cx + 1.0 * s], [cy, cy - 1.3 * s], color=col, lw=lw, zorder=z)
    if hand == "chin":     # right hand up near the chin, left hand in neutral space
        pts = [(cx + 1.25 * s, cy), (cx + 1.55 * s, cy - 0.75 * s), (cx + 0.55 * s, cy + 0.35 * s)]
        pts2 = [(cx - 1.25 * s, cy), (cx - 1.5 * s, cy - 0.8 * s), (cx - 0.7 * s, cy - 0.55 * s)]
    else:                  # both hands in neutral space
        pts = [(cx + 1.25 * s, cy), (cx + 1.5 * s, cy - 0.8 * s), (cx + 0.6 * s, cy - 0.45 * s)]
        pts2 = [(cx - 1.25 * s, cy), (cx - 1.5 * s, cy - 0.8 * s), (cx - 0.6 * s, cy - 0.45 * s)]
    for pp in (pts, pts2):
        xs, ys = zip(*pp)
        ax.plot(xs, ys, color=col, lw=lw, zorder=z, solid_joinstyle="round")
        ax.add_patch(Circle(pp[-1], 0.2 * s, fc="white", ec=col, lw=lw, zorder=z + 1))
    sketch_face(ax, cx, hy, hr, col=col, brow=brow, eye=eye, mouth=mouth, lw=lw, z=z + 2)


def person_side(ax, x, y_seat, desk_y, facing=1, col=GR, s=1.0, floor=0.6):
    """Seated person, side view (facing = +1 looks right, -1 looks left). Returns the eye position."""
    f = facing
    hx, hy = x + 1.0 * f * s, y_seat + 15.5 * s
    ax.add_patch(Circle((hx, hy), 2.4 * s, fc=col, ec="none", zorder=3))
    body = [(x - 2.4 * f * s, y_seat), (x + 2.2 * f * s, y_seat), (x + 2.6 * f * s, y_seat + 12 * s),
            (x - 1.8 * f * s, y_seat + 12.4 * s)]
    ax.add_patch(Polygon(body, closed=True, fc=col, ec="none", zorder=3))
    ax.add_patch(Polygon([(x + 2.2 * f * s, y_seat + 2.4 * s), (x + 9 * f * s, y_seat + 2.4 * s),
                          (x + 9 * f * s, y_seat), (x - 2.4 * f * s, y_seat)], closed=True, fc=col, ec="none", zorder=3))
    ax.plot([x + 8.4 * f * s, x + 8.4 * f * s], [y_seat + 0.5, floor], color=col, lw=3.0, solid_capstyle="round", zorder=3)
    ax.plot([x + 2.0 * f * s, x + 5.0 * f * s, x + 9.5 * f * s], [y_seat + 10 * s, desk_y + 0.8, desk_y + 0.9],
            color=col, lw=2.4, solid_capstyle="round", zorder=4)
    ax.plot([x - 3.4 * f * s, x + 4.6 * f * s], [y_seat - 0.5, y_seat - 0.5], color="#b9b8b3", lw=2.0, zorder=2)
    ax.plot([x - 3.4 * f * s, x - 3.4 * f * s], [y_seat - 0.5, y_seat + 10 * s], color="#b9b8b3", lw=2.0, zorder=2)
    ax.plot([x + 0.6 * f * s, x + 0.6 * f * s], [y_seat - 0.5, floor], color="#b9b8b3", lw=1.8, zorder=2)
    return hx + 1.6 * f * s, hy + 0.4 * s


def mic_icon(ax, cx, cy, s=1.0, col=DK):
    ax.add_patch(FancyBboxPatch((cx - 0.9 * s, cy - 0.2 * s), 1.8 * s, 3.2 * s,
                                boxstyle=f"round,pad=0,rounding_size={0.9 * s}", fc=col, ec=col, zorder=5))
    t = np.linspace(np.pi, 2 * np.pi, 30)
    ax.plot(cx + 1.5 * s * np.cos(t), cy + 0.9 * s + 1.6 * s * np.sin(t), color=col, lw=1.4, zorder=5)
    ax.plot([cx, cx], [cy - 0.7 * s, cy - 1.8 * s], color=col, lw=1.4, zorder=5)
    ax.plot([cx - 1.1 * s, cx + 1.1 * s], [cy - 1.8 * s, cy - 1.8 * s], color=col, lw=1.4, zorder=5)


def cam_icon(ax, cx, cy, s=1.0, col=DK):
    ax.add_patch(FancyBboxPatch((cx - 2.6 * s, cy - 1.7 * s), 5.2 * s, 3.4 * s,
                                boxstyle=f"round,pad=0,rounding_size={0.6 * s}", fc=col, ec=col, zorder=5))
    ax.add_patch(Circle((cx, cy), 1.15 * s, fc="white", ec="white", zorder=6))
    ax.add_patch(Circle((cx, cy), 0.7 * s, fc=col, ec=col, zorder=7))


def chip_icon(ax, cx, cy, s=1.0, col=DK):
    ax.add_patch(Rectangle((cx - 2 * s, cy - 2 * s), 4 * s, 4 * s, fc=col, ec=col, zorder=5))
    for k in np.linspace(-1.4, 1.4, 4):
        for a, b in (((cx + k * s, cy + 2 * s), (cx + k * s, cy + 2.7 * s)), ((cx + k * s, cy - 2 * s), (cx + k * s, cy - 2.7 * s)),
                     ((cx + 2 * s, cy + k * s), (cx + 2.7 * s, cy + k * s)), ((cx - 2 * s, cy + k * s), (cx - 2.7 * s, cy + k * s))):
            ax.plot(*zip(a, b), color=col, lw=0.9, zorder=5)
    ax.text(cx, cy, "CPU", color="white", fontsize=4.6 * s, ha="center", va="center", weight="bold", zorder=6)


# ================================================================ real data used by several figures
def grammar_of(text):
    from vovi_hud.sign import grammar as G
    return G.classify(text)


def translate_ko(text):
    """-> [(label, kind, source)] from the HUD's real KSL translator (dictionary of 6,174 clips)."""
    from vovi_hud.lang import PROFILES
    from vovi_hud.sign.dictionary import SignDictionary
    global _TR
    try:
        tr = _TR
    except NameError:
        prof = PROFILES["ko"]()
        tr = _TR = prof.make_translator(SignDictionary(prof.sign_dir).load())
    out = []
    for t in tr.translate(text):
        c = getattr(t, "clip", None)
        if c is None:
            out.append((t.label, "text", "", 0, 0))
        else:
            src = "공유마당" if "공유마당" in c.source or "한국저작권위원회" in c.source else \
                  "AI-Hub" if "AI-Hub" in c.source else c.source.split()[0]
            out.append((t.label, "sign", src, len(c.frames), c.fps))
    return out


def kiwi_tokens(text):
    from kiwipiepy import Kiwi
    return [(t.form, t.tag) for t in Kiwi().tokenize(text)]


MED_WORDS = ['아프다', '머리', '병원', '약', '열', '두통', '감기', '주사', '의사', '간호사', '배', '기침', '검사', '언제',
             '어디', '괜찮다', '어제', '오늘', '설사', '코', '눈', '보건소', '먹다', '있다', '없다', '기다리다', '이름', '몸',
             '피', '수술', '치료', '입원', '토하다', '어지럽다', '다치다', '목', '귀', '팔', '다리', '허리', '피곤하다',
             '춥다', '가다', '오다', '끝']


def recog_medical():
    """Runtime KSL model (models/recog/ksl) on every 공유마당 clip whose gloss is in MED_WORDS.
    공유마당 clips are never used for training (val/test only, other signer + MediaPipe tracker).
    Cached in figures/data/recog_medical_subset.csv."""
    f = DATA / "recog_medical_subset.csv"
    if not f.exists():
        from vovi_recog.live import SignRecognizer
        rec = SignRecognizer(ROOT / "models/recog/ksl")
        rows = []
        for p in sorted(glob.glob(str(ROOT / "data/ksl_recog/clips/gongu/*.npz"))):
            z = np.load(p)
            g = str(z["gloss"])
            if g not in MED_WORDS:
                continue
            T = len(z["pose"])
            pr = rec.classify_arrays(z["pose"].astype(np.float32), z["lh"].astype(np.float32),
                                     z["rh"].astype(np.float32), np.full((T, 52), np.nan, np.float32),
                                     np.full((T, 3), np.nan, np.float32))
            top = np.argsort(-pr)[:5]
            rows.append({"clip": Path(p).name, "gloss": g, "top1": rec.glosses[top[0]],
                         "correct": int(rec.glosses[top[0]] == g),
                         "top5": "|".join(f"{rec.glosses[i]}:{pr[i]:.3f}" for i in top)})
        with open(f, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return list(csv.DictReader(open(f, encoding="utf-8")))


# ================================================================ FIGURE 01
def fig01():
    fig, ax, H = canvas(7.2, 4.3)
    tag(ax, 99, H - 2.2, "concept", fs=6, ha="right")

    def glass_panel(x, y, w, h, side):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8", fc="#3a3d42", ec="#3a3d42",
                                    zorder=2))
        gx, gy, gw, gh = x + 1.2, y + 1.2, w - 2.4, h - 4.2
        ax.add_patch(Rectangle((gx, gy), gw, gh, fc="#eef4f8", ec="#9fb6c6", lw=0.6, zorder=3))
        ax.add_patch(Rectangle((x - 1.5, y - 2.6), w + 3, 2.6, fc="#5b5f66", ec="none", zorder=2))   # base
        return gx, gy, gw, gh

    # (a) patient side
    panel_title(ax, 1, H - 2.2, "(a) 환자측 화면 (농인 환자가 보는 면)")
    gx, gy, gw, gh = glass_panel(3, 29, 36, 24, "patient")
    cam_icon(ax, 3 + 18, 29 + 24 - 1.5, 0.42, col="#c9d3da")
    ax.add_patch(Circle((3 + 18, 29 + 24 - 1.5), 0.25, fc=BL, ec="none", zorder=8))
    # ghost of the clinician behind the glass
    ax.add_patch(Circle((gx + 9, gy + 13), 3.2, fc="#d5dde3", ec="none", zorder=3.5))
    ax.add_patch(FancyBboxPatch((gx + 3.5, gy - 0.1), 11, 9, boxstyle="round,pad=0,rounding_size=3", fc="#d5dde3",
                                ec="none", zorder=3.5))
    sketch_signer(ax, gx + gw - 8.5, gy + 7.3, 2.4, col=BL, brow=1, eye=1.4, lw=1.1, z=6)
    ax.add_patch(FancyBboxPatch((gx + 1.5, gy + 0.8), gw - 3, 3.2, boxstyle="round,pad=0,rounding_size=0.6",
                                fc="white", ec=BL, lw=0.8, zorder=6))
    ax.text(gx + gw / 2, gy + 2.4, "의료진: 어디가 아프세요?", fontsize=5.6, ha="center", va="center", color=DK, zorder=7,
            weight="bold")
    ax.add_patch(FancyBboxPatch((gx + 1.5, gy + gh - 4.3), 16, 2.8, boxstyle="round,pad=0,rounding_size=0.6",
                                fc="white", ec=PU, lw=0.8, ls=(0, (2, 1)), zorder=6))
    ax.text(gx + 9.5, gy + gh - 2.9, "내 수어 ▶ 어제 배가 아팠어요.", fontsize=4.4, ha="center", va="center", color=PU, zorder=7)
    for txt, (px, py), (tx, ty) in (("수어 아바타 (개략도)", (gx + gw - 6.3, gy + 10.5), (44, 40)),
                                     ("자막 (의료진 발화)", (gx + gw - 1.6, gy + 2.4), (44, 31)),
                                     ("내 수어 인식 결과 확인", (gx + 17.5, gy + gh - 2.9), (44, 47)),
                                     ("환자 촬영 카메라", (3 + 18 + 1, 52.5), (44, 54))):
        ax.plot([px, tx - 0.6], [py, ty], color=GR, lw=0.6, zorder=8)
        ax.text(tx, ty, txt, fontsize=5.6, va="center", color=DK)
    ax.text(21, 24.0, "투명판 너머로 의료진의 얼굴과 표정을 보면서 번역 정보를 함께 확인", fontsize=5.4, ha="center",
            color=INK2)

    # (b) staff side
    panel_title(ax, 1, 20.5, "(b) 의료진측 화면")
    sx, sy = 3, 2.5
    ax.add_patch(FancyBboxPatch((sx, sy), 36, 14.5, boxstyle="round,pad=0,rounding_size=0.8", fc="#3a3d42",
                                ec="#3a3d42", zorder=2))
    ax.add_patch(Rectangle((sx + 1.2, sy + 1.2), 33.6, 12.1, fc="white", ec="#9fb6c6", lw=0.6, zorder=3))
    for i, (t, c, ls) in enumerate((("환자(수어): 어제 배가 아팠어요.", PU, "-"),
                                    ("인식 신뢰도 낮음 → 환자에게 다시 요청", CON, (0, (2, 1))),
                                    ("나: 어디가 아프세요?", GR, "-"))):
        yy = sy + 10.4 - i * 3.5
        ax.add_patch(FancyBboxPatch((sx + 2.2, yy - 1.3), 31.6, 2.6, boxstyle="round,pad=0,rounding_size=0.6",
                                    fc="white", ec=c, lw=0.8, ls=ls, zorder=4))
        ax.text(sx + 18, yy, t, fontsize=5.6, ha="center", va="center", color=DK if i == 0 else c, weight="bold",
                zorder=5)
    for x in (sx + 4, sx + 32):
        mic_icon(ax, x, sy + 15.8, 0.28, col="#c9d3da")
    ax.text(41, 10.5, "환자 수어 → 한국어\n의료진 발화 자막\n상단: 지향성 마이크",
            fontsize=5.4, va="center", color=DK, linespacing=1.5)

    # (c) installation, side view - to scale: 1 unit = 40 mm
    X0 = 58
    U = 1 / 40.0
    panel_title(ax, X0, H - 2.2, "(c) 설치 구상도 (측면, 실제 치수 비율)")
    floor = 2.0
    desk_y = floor + 720 * U
    seat = floor + 450 * U
    s_p = (1250 - 450) * U / 15.9                          # person scale: eye ~1250 mm when seated
    ax.plot([X0 - 1, 99.5], [floor, floor], color="#b9b8b3", lw=1)
    dx0, dx1 = X0 + 13, X0 + 13 + 800 * U
    ax.add_patch(Rectangle((dx0, desk_y - 30 * U), dx1 - dx0, 30 * U, fc="#c9c2b4", ec="none", zorder=2))
    for xx in (dx0 + 0.6, dx1 - 0.6):
        ax.plot([xx, xx], [desk_y - 30 * U, floor], color="#c9c2b4", lw=2.2, zorder=1)
    hx = (dx0 + dx1) / 2
    riser = 330 * U
    bh, bd = P["BASE_H"] * U, P["BASE_D"] * U
    ax.add_patch(Rectangle((hx - 1.2, desk_y), 2.4, riser, fc="#9a9ca1", ec="none", zorder=3))
    ax.add_patch(Rectangle((hx - 4, desk_y), 8, 0.5, fc="#9a9ca1", ec="none", zorder=3))
    b0 = desk_y + riser
    ax.add_patch(Rectangle((hx - bd / 2, b0), bd, bh, fc="#5b5f66", ec="none", zorder=4))
    L = P["PL"] * U
    yt = hx - bd / 2 + 10 * U
    top = (yt, b0 + bh + L * np.sin(np.radians(45)))
    bot = (yt + L * np.cos(np.radians(45)), b0 + bh)
    ax.plot(*zip(top, bot), color="#6fa3c8", lw=2.4, zorder=5)
    ax.add_patch(Circle((top[0] - 0.3, top[1] + 0.3), 0.45, fc=DK, ec="none", zorder=6))
    ax.add_patch(Rectangle((hx + bd / 2 - 0.5, b0 + bh), 0.5, P["STAFF_H"] * U, fc="#5b5f66", ec="none", zorder=4))
    eye_p = person_side(ax, X0 + 3.0, seat, desk_y, facing=1, col="#a9c9f1", s=s_p, floor=floor)
    eye_s = person_side(ax, X0 + 39.5, seat, desk_y, facing=-1, col="#c4bdf1", s=s_p, floor=floor)
    ax.plot([eye_p[0], eye_s[0]], [eye_p[1], eye_s[1]], color=GR, lw=0.8, ls=(0, (3, 2)), zorder=6)
    ax.text(X0 + 3.0, eye_p[1] + 5.0, "농인 환자", fontsize=6.4, weight="bold", color=BL, ha="center")
    ax.text(X0 + 39.5, eye_s[1] + 5.0, "의료진", fontsize=6.4, weight="bold", color=PU, ha="center")
    ax.annotate("닥터SIGN\n(반사판 45°)", (top[0] + 1.6, top[1] - 1.6), (hx, eye_p[1] + 8.5), fontsize=6.0,
                weight="bold", ha="center", color=DK, arrowprops=dict(arrowstyle="-", lw=0.6, color=GR))
    ax.annotate("높이 조절 받침\n(앉은 눈높이에 맞춤)", (hx - 1.2, desk_y + riser / 2), (hx - 8.0, desk_y + 1.6),
                fontsize=5.4, ha="center", color=CON, arrowprops=dict(arrowstyle="-", lw=0.6, color=CON))
    ax.text(hx, H - 7.8, "시선 높이(점선)가 투명판을 지나도록 배치:\n300×200 mm 초기 설계를 책상에 바로 두면\n"
            "앉은 눈높이(책상 위 약 50 cm)보다 낮음", fontsize=5.4, ha="center", va="center", color=INK2, linespacing=1.4)
    ax.text(hx, floor + 4.0, "책상 깊이 800 mm 가정", fontsize=5.2, ha="center", color=INK2,
            bbox=dict(fc="white", ec="none", pad=0.5), zorder=7)
    ax.text(99.5, floor - 1.2, "사람 · 아바타는 개략도", fontsize=5.0, color=GR, ha="right", va="center")
    save(fig, "fig01_product_design")


# ================================================================ FIGURE 02
def fig02():
    fig, ax, H = canvas(7.2, 4.32)
    # inputs
    box(ax, 1, 33, 13, 17, col=PU, fc=PU_L)
    mic_icon(ax, 7.5, 44.5, 0.9, col=PU)
    ax.text(7.5, 37.5, "지향성 마이크\n의료진 음성", fontsize=6.2, ha="center", va="center", weight="bold", linespacing=1.3)
    box(ax, 1, 8, 13, 17, col=BL, fc=BL_L)
    cam_icon(ax, 7.5, 19.5, 0.9, col=BL)
    ax.text(7.5, 12.5, "환자측 카메라\n수어 영상 15 fps", fontsize=6.2, ha="center", va="center", weight="bold",
            linespacing=1.3)

    # local compute region
    ax.add_patch(FancyBboxPatch((17, 3), 64, 54.5, boxstyle="round,pad=0,rounding_size=1.5", fc=GRAY_L, ec=GR, lw=0.9,
                                zorder=0))
    chip_icon(ax, 20.6, 54.0, 0.55)
    ax.text(23.0, 54.0, "로컬 연산 장치 · 오프라인 처리 (VOVI 측정 환경: GPU 없는 노트북 CPU)", fontsize=6.4,
            weight="bold", va="center", color=DK)

    def lane(y, col, title, steps, light):
        ax.text(19, y + 12.4, title, fontsize=6.8, weight="bold", color=col, va="center")
        n = len(steps)
        w, gap = 11.0, 1.6
        for i, (txt, st) in enumerate(steps):
            x = 19 + i * (w + gap)
            box(ax, x, y, w, 10, txt, col=col, concept=(st == "concept"), fc=light if st != "concept" else "white",
                fs=5.5)
            tag(ax, x + w - 0.3, y + 10, st, fs=4.4, ha="right")
            if i < n - 1:
                arrow(ax, (x + w + 0.1, y + 5), (x + w + gap - 0.1, y + 5), col, lw=1.0, ms=5)
        return 19 + n * (w + gap) - gap

    s2s = [("VAD\n발화 구간 검출", "impl"), ("음성 인식\nSenseVoice\n-Small int8", "impl"),
           ("형태소 · 문장 유형\nKiwi", "impl"), ("한국어 → 글로스\n+ 의료 어휘", "part"),
           ("수어 DB 검색\n6,174 클립\n+ 보간 · 비수지", "impl")]
    s2t = [("키포인트 추출\nMediaPipe\nHolistic", "impl"), ("어깨 기준 정규화\n+ 수어 구간 분할", "impl"),
           ("고립 수어 인식\nTransformer 4층\nONNX", "impl"), ("신뢰도 판정\n재입력 요청", "concept"),
           ("규칙 기반\n한국어 문장 구성", "impl")]
    xe = lane(36, PU, "Speech-to-Sign : 의료진 음성 → 수어 아바타", s2s, PU_L)
    lane(11, BL, "Sign-to-Text : 환자 수어 → 한국어 텍스트", s2t, BL_L)
    arrow(ax, (14.2, 41), (18.8, 41), PU, lw=1.2)
    arrow(ax, (14.2, 16), (18.8, 16), BL, lw=1.2)

    # outputs
    box(ax, 84, 33, 15, 17, col=BL, fc=BL_L)
    ax.text(91.5, 47.6, "환자측 투명 HUD", fontsize=6.4, weight="bold", ha="center", color=DK)
    sketch_signer(ax, 91.5, 40.0, 1.5, col=BL, brow=1, eye=1.3, lw=0.9)
    ax.text(91.5, 35.2, "수어 아바타 · 자막\n내 수어 인식 결과", fontsize=5.4, ha="center", va="center", linespacing=1.3)
    box(ax, 84, 8, 15, 17, col=PU, fc=PU_L)
    ax.text(91.5, 22.4, "의료진측 디스플레이", fontsize=6.4, weight="bold", ha="center", color=DK)
    for i in range(3):
        ax.add_patch(FancyBboxPatch((86, 17.4 - i * 2.4), 11, 1.6, boxstyle="round,pad=0,rounding_size=0.5",
                                    fc="white", ec=PU, lw=0.6, zorder=3))
    ax.text(91.5, 10.3, "한국어 텍스트\n(환자 수어 번역)", fontsize=5.4, ha="center", va="center", linespacing=1.3)

    arrow(ax, (xe + 0.1, 41), (83.8, 41), PU, lw=1.2)                       # avatar -> patient HUD
    arrow(ax, (xe + 0.1, 16), (83.8, 16), BL, lw=1.2)                       # text -> staff display
    # STT caption -> patient HUD (bypasses sign conversion)
    arrow(ax, (36.3, 46.2), (85.5, 46.0), PU, lw=0.8, ls=(0, (2, 1.5)), rad=-0.12, ms=5)
    ax.text(60, 50.2, "자막 (인식 텍스트)", fontsize=5.4, color=PU, ha="center")
    # confirmation loop: recognised text also to the patient HUD (implemented in VOVI)
    arrow(ax, (xe - 5, 21.2), (86.5, 32.8), BL, lw=0.9, ls=(0, (2, 1.5)), rad=0.0, ms=5)
    ax.text(79.5, 27.9, "확인 고리:\n환자 화면에도 표시", fontsize=5.2, color=BL, ha="right", va="center", linespacing=1.25)

    # new healthcare / city modules (concept)
    box(ax, 19, 4.4, 30, 4.4, "위험 상황(진단 · 투약 · 동의) → 전문 수어통역 연계", concept=True, fs=5.5)
    box(ax, 50.5, 4.4, 29, 4.4, "비식별 운영 통계 → 도시 의료시설 정보", concept=True, fs=5.5)
    ax.text(50, H - 1.8, "원본 음성 · 영상은 장치 밖으로 보내지 않고 저장하지 않는 구조 (설계 원칙)", fontsize=5.6,
            ha="center", va="center", color=INK2)
    legend_status(ax, 1, 1.4, fs=5.6)
    ax.text(99.3, 1.4, "일부 구현: 일반 어휘만 구현, 의료 어휘 확장 예정", fontsize=5.2, ha="right", va="center", color=INK2)
    save(fig, "fig02_system_architecture")


# ================================================================ FIGURE 03
YAW, PITCH = np.radians(-38), np.radians(24)


def _view(p):
    """Orthographic view from the patient side (-y), front-left and above. -> (u, v, depth)."""
    x, y, z = p
    xr = x * np.cos(YAW) + y * np.sin(YAW)
    d = -x * np.sin(YAW) + y * np.cos(YAW)
    return xr, z * np.cos(PITCH) + d * np.sin(PITCH), d * np.cos(PITCH) - z * np.sin(PITCH)


def _box6(x0, y0, z0, dx, dy, dz):
    X, Y, Z = (x0, x0 + dx), (y0, y0 + dy), (z0, z0 + dz)
    v = lambda i, j, k: (X[i], Y[j], Z[k])
    return [[v(0, 0, 0), v(1, 0, 0), v(1, 0, 1), v(0, 0, 1)], [v(0, 1, 0), v(1, 1, 0), v(1, 1, 1), v(0, 1, 1)],
            [v(0, 0, 0), v(0, 1, 0), v(0, 1, 1), v(0, 0, 1)], [v(1, 0, 0), v(1, 1, 0), v(1, 1, 1), v(1, 0, 1)],
            [v(0, 0, 0), v(1, 0, 0), v(1, 1, 0), v(0, 1, 0)], [v(0, 0, 1), v(1, 0, 1), v(1, 1, 1), v(0, 1, 1)]]


def hud_geometry():
    """3-D parts of the DoctorSIGN beam-splitter HUD (mm). y = toward the clinician, patient at -y.
    Same numbers as doctorsign/cad/doctorsign_hud.scad."""
    W, PL, BH, BD = P["W"], P["PL"], P["BASE_H"], P["BASE_D"]
    s45 = np.sin(np.radians(P["ANG"]))
    y_top = -BD / 2 + 10
    y_bot = y_top + PL * np.cos(np.radians(P["ANG"]))
    z_top, z_bot = BH + PL * s45, BH
    parts = [("base", f, "#d9dadc") for f in _box6(-W / 2 - 15, -BD / 2, 0, W + 30, BD, BH)]
    parts.append(("display", [(-W / 2, y_top, BH + 1), (W / 2, y_top, BH + 1), (W / 2, y_top + P["DISP_D"], BH + 1),
                              (-W / 2, y_top + P["DISP_D"], BH + 1)], "#2b2f36"))
    parts.append(("plate", [(-W / 2, y_bot, z_bot), (W / 2, y_bot, z_bot), (W / 2, y_top, z_top), (-W / 2, y_top, z_top)],
                  "#9fc8e6"))
    for xx in (-W / 2 - 8, W / 2):
        parts += [("side", f, "#9a9ca1") for f in _box6(xx, y_top - 2, BH, 8, 6, z_top - BH)]
    parts += [("topbar", f, "#5b5f66") for f in _box6(-W / 2 - 8, y_top - 12, z_top - 2, W + 16, 12, 12)]
    t = np.radians(P["STAFF_TILT"])
    sy, sh = BD / 2 - 14, P["STAFF_H"]
    sw = P["STAFF_W"]
    parts.append(("staffdisp", [(-sw / 2, sy, BH), (sw / 2, sy, BH), (sw / 2, sy + sh * np.sin(t), BH + sh * np.cos(t)),
                                (-sw / 2, sy + sh * np.sin(t), BH + sh * np.cos(t))], "#5b5f66"))
    return parts, dict(y_top=y_top, y_bot=y_bot, z_top=z_top, z_bot=z_bot, sy=sy)


def fig03():
    from matplotlib.gridspec import GridSpec
    fig = plt.figure(figsize=(7.2, 5.5))
    gs = GridSpec(2, 3, figure=fig, height_ratios=[1, 1], hspace=0.16, wspace=0.08)
    W, BH, BD = P["W"], P["BASE_H"], P["BASE_D"]
    parts, g = hud_geometry()
    yt, yb, zt, zb = g["y_top"], g["y_bot"], g["z_top"], g["z_bot"]

    def setup(a, title, xl, yl):
        a.set_xlim(*xl)
        a.set_ylim(*yl)
        a.set_aspect("equal")
        a.axis("off")
        a.set_title(title, fontsize=7.4, loc="left", weight="bold", pad=2)

    def dim(a, p0, p1, txt, rot=0):
        a.annotate("", p0, p1, arrowprops=dict(arrowstyle="<->", lw=0.6, color=INK2, shrinkA=0, shrinkB=0))
        a.text((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, txt, fontsize=5.6, ha="center", va="center", color=INK2,
               rotation=rot, bbox=dict(fc="white", ec="none", pad=0.6))

    def label(a, p, t, xy, fs=5.6, col=DK):
        a.annotate(t, p, xy, fontsize=fs, color=col, va="center", ha="left" if xy[0] >= p[0] else "right",
                   arrowprops=dict(arrowstyle="-", lw=0.5, color=GR, shrinkA=1, shrinkB=1), linespacing=1.3)

    # (a) front view (patient side)
    a = fig.add_subplot(gs[0, 0])
    setup(a, "(a) 정면도 (환자측)", (-215, 215), (-40, 300))
    a.add_patch(Rectangle((-W / 2 - 15, 0), W + 30, BH, fc="#d9dadc", ec=DK, lw=0.7))
    for sx in (-W / 2 - 8, W / 2):
        a.add_patch(Rectangle((sx, BH), 8, zt - BH, fc="#9a9ca1", ec=DK, lw=0.6))
    a.add_patch(Rectangle((-W / 2, BH), W, zt - BH, fc="#e6f1f8", ec="#6fa3c8", lw=0.8))
    a.add_patch(Rectangle((-W / 2 - 8, zt - 2), W + 16, 12, fc="#5b5f66", ec=DK, lw=0.6))
    a.add_patch(Circle((0, zt + 4), 4.5, fc="white", ec=DK, lw=0.6, zorder=4))
    sketch_signer(a, 78, BH + 82, 24, col=BL, brow=1, eye=1.3, lw=0.9)
    a.add_patch(Rectangle((-W / 2 + 12, BH + 10), W - 24, 22, fc="white", ec=BL, lw=0.6))
    a.text(0, BH + 21, "자막 영역", fontsize=5.4, ha="center", va="center", color=BL)
    dim(a, (-W / 2, -18), (W / 2, -18), f"{W}")
    dim(a, (W / 2 + 32, BH), (W / 2 + 32, zt), f"{zt - BH:.0f}", rot=90)
    label(a, (0, zt + 8), "① 환자 촬영 카메라", (-60, 285))
    label(a, (-90, 170), "② 반투명 반사판\n(빔스플리터)", (-160, 225))
    a.text(0, BH / 2, "③ 베이스 (연산 장치 · 디스플레이 구동)", fontsize=5.0, ha="center", va="center", color=DK)

    # (b) side view with optical path
    b = fig.add_subplot(gs[0, 1:])
    setup(b, "(b) 측면도 · 광경로 (단일 채널, 초기 실증안)", (-340, 340), (-40, 300))
    b.add_patch(Rectangle((-BD / 2, 0), BD, BH, fc="#d9dadc", ec=DK, lw=0.7))
    b.text(0, BH / 2, "③ 베이스", fontsize=5.2, ha="center", va="center")
    b.add_patch(Rectangle((yt, BH), P["DISP_D"], 5, fc="#2b2f36", ec=DK, lw=0.5))
    b.add_patch(Polygon([(yt - 2, zt), (yb, BH), (yt - 2, BH)], closed=True, fc="#f3f3f1", ec="#b9b8b3", lw=0.5, zorder=0))
    b.plot([yt, yb], [zt, zb], color="#6fa3c8", lw=2.6, zorder=3)
    b.add_patch(Rectangle((yt - 12, zt - 2), 12, 12, fc="#5b5f66", ec=DK, lw=0.6, zorder=4))
    b.plot([yt - 4, yt - 4], [BH, BH + 30], color="#5b5f66", lw=2.2)
    t = np.radians(P["STAFF_TILT"])
    sy0, sh = g["sy"], P["STAFF_H"]
    s_top = (sy0 + sh * np.sin(t), BH + sh * np.cos(t))
    b.plot([sy0, s_top[0]], [BH, s_top[1]], color="#5b5f66", lw=4)
    mic_icon(b, s_top[0] + 6, s_top[1] + 16, 6, col=PU)
    eye_z = 185
    for yy in (yt + 50, yt + 100):
        zz = zb + (yb - yy)
        b.plot([yy, yy], [BH + 5, zz], color=BL, lw=0.9)
        b.annotate("", (-330, zz), (yy, zz), arrowprops=dict(arrowstyle="-|>", lw=0.9, color=BL, shrinkA=0, shrinkB=0))
    b.annotate("", (-330, eye_z + 30), (330, eye_z + 30),
               arrowprops=dict(arrowstyle="-|>", lw=0.9, color=GR, ls=(0, (3, 2)), shrinkA=0, shrinkB=0))
    b.text(-330, eye_z + 41, "환자", fontsize=6, ha="left", va="center", color=BL, weight="bold")
    b.text(330, eye_z + 41, "의료진", fontsize=6, ha="right", va="center", color=PU, weight="bold")
    b.text(130, eye_z + 41, "의료진 모습: 반사판 투과", fontsize=5.4, color=INK2, ha="center")
    b.text(-245, 112, "디스플레이 영상이\n반사판에서 환자 쪽으로 반사", fontsize=5.4, color=BL, ha="center", va="center",
           linespacing=1.3)
    label(b, (yt - 6, zt + 10), "① 카메라", (-60, 285))
    label(b, (yt - 4, BH + 22), "⑤ 차광 후드 (디스플레이 직시 차단)", (-180, 60))
    label(b, (yt + 25, BH + 4), "④ 디스플레이 (위를 향해 눕힘)", (-180, 22))
    label(b, ((sy0 + s_top[0]) / 2, (BH + s_top[1]) / 2), "⑥ 의료진측\n소형 디스플레이", (205, 75))
    label(b, (s_top[0] + 10, s_top[1] + 18), "⑦ 지향성 마이크", (205, 150), col=PU)
    dim(b, (-BD / 2, -18), (BD / 2, -18), f"{BD}")
    b.text(yb - 34, BH + 10, "45°", fontsize=5.6, color=INK2)
    b.text(335, 290, "반사된 영상은 상하가 뒤집히므로\n소프트웨어에서 미리 반전해 출력", fontsize=5.2, ha="right", va="top",
           color=INK2, bbox=dict(fc="white", ec=GR, lw=0.5, boxstyle="round,pad=0.3"))

    # (c) perspective
    c = fig.add_subplot(gs[1, 0])
    setup(c, "(c) 투시도", (-240, 240), (-100, 300))
    faces = []
    for kind, face, col in parts:
        q = [_view(p) for p in face]
        faces.append((np.mean([d for _, _, d in q]), kind, [(u, v) for u, v, _ in q], col))
    for dpt, kind, pts, col in sorted(faces, key=lambda f: -f[0]):
        c.add_patch(Polygon(pts, closed=True, fc=col, ec=DK, lw=0.45, alpha=0.5 if kind == "plate" else 1.0,
                            zorder=2))
    u, v, _ = _view((0, yt - 12, zt + 4))
    c.add_patch(Circle((u, v), 5, fc="white", ec=DK, lw=0.6, zorder=8))
    for pt, t_, xy in (((0, yt - 12, zt + 6), "①", (0, 26)), ((-60, (yt + yb) / 2, (zt + zb) / 2), "②", (-30, 0)),
                       ((-W / 2 - 15, -BD / 2, BH / 2), "③", (-30, 12)), ((80, yt + 60, BH + 1), "④", (10, -14)),
                       ((-40, g["sy"] + 30, BH + 90), "⑥", (0, 22))):
        u, v, _ = _view(pt)
        c.annotate(t_, (u, v), (u + xy[0], v + xy[1]), fontsize=6.2, ha="center", va="center", color=DK, zorder=9,
                   arrowprops=dict(arrowstyle="-", lw=0.5, color=GR))
    c.text(40, -88, "환자측에서 본 모습", fontsize=5.4, color=INK2, ha="center")

    # (d) dual-channel concept (V arrangement)
    d = fig.add_subplot(gs[1, 1:])
    setup(d, "(d) 양면 독립 출력 개념 설계 (V형 이중 반사판)", (-340, 340), (-90, 300))
    tag(d, 335, 288, "concept", fs=5.6, ha="right")
    Ld, base_h = 220, 30
    off = Ld * np.cos(np.radians(45))
    d.add_patch(Rectangle((-off - 20, 0), 2 * off + 40, base_h, fc="#d9dadc", ec=DK, lw=0.7))
    for sgn, col, who, dl in ((-1, BL, "환자", "A: 수어 아바타"), (1, PU, "의료진", "B: 한국어 텍스트")):
        tip = (sgn * off, base_h + Ld * np.sin(np.radians(45)))
        d.plot([0, tip[0]], [base_h, tip[1]], color="#6fa3c8", lw=2.6, zorder=3)
        d.add_patch(Rectangle((min(0, sgn * (off - 8)), base_h), off - 8, 5, fc="#2b2f36", ec=DK, lw=0.5))
        for frac in (0.4, 0.75):
            yy = sgn * off * frac
            zz = base_h + abs(yy)
            d.plot([yy, yy], [base_h + 5, zz], color=col, lw=0.9)
            d.annotate("", (sgn * 330, zz), (yy, zz), arrowprops=dict(arrowstyle="-|>", lw=0.9, color=col,
                                                                    shrinkA=0, shrinkB=0))
        d.text(sgn * 330, 205, who, fontsize=6, color=col, weight="bold", ha="right" if sgn > 0 else "left")
        d.text(sgn * 125, -16, "디스플레이 " + dl, fontsize=5.4, ha="center", color=col)
    d.annotate("", (330, 250), (-330, 250), arrowprops=dict(arrowstyle="<|-|>", lw=0.8, color=GR, ls=(0, (3, 2))))
    d.text(0, 262, "서로의 얼굴은 두 반사판을 차례로 투과해 보임", fontsize=5.4, ha="center", color=INK2)
    d.text(0, -42, "검증 과제: 반사판 두 장 투과에 따른 밝기 저하 · 반대편 영상의 고스트 · 상하 반전 보정 · 설치 깊이 증가",
           fontsize=5.3, ha="center", va="top", color=CON,
           bbox=dict(fc="white", ec=CON, lw=0.6, ls=(0, (3, 1.6)), boxstyle="round,pad=0.35"))
    fig.text(0.01, 0.045, "(a)~(c): 기존 탁상형 HUD CAD(hardware/hud/cad/vovi_hud.scad, 패널 폭 300 mm)를 반사판 방식으로 바꾼 신규 설계 "
             "(doctorsign/cad/doctorsign_hud.scad).", fontsize=5.6, color=INK2)
    fig.text(0.01, 0.012, "전체가 제작 · 광학 검증 전의 Conceptual Design. 아바타는 개략도.", fontsize=5.6, color=CON,
             weight="bold")
    save(fig, "fig03_hardware_optics")


# ================================================================ FIGURE 04
def fig04():
    text = "어디가 아프세요?"
    toks = kiwi_tokens(text)
    g = grammar_of(text)
    gl = translate_ko(text)
    from vovi_hud.sign.grammar import TEMPLATES
    tpl = TEMPLATES[g.kind]
    fb_text = "검사실은 2층에 있어요."
    fb = translate_ko(fb_text)

    fig, ax, H = canvas(7.2, 3.75)
    xs = [1, 15.3, 29.6, 43.9, 58.2, 72.5, 86.8]
    w, top, hgt = 12.6, 33.5, 17.0
    heads = ["① 음성 입력", "② VAD · 음성 인식", "③ 형태소 · 문장 유형", "④ 글로스 변환", "⑤ 수어 클립 검색",
             "⑥ 비수지 표현", "⑦ 아바타 출력"]
    for i, (x, hd) in enumerate(zip(xs, heads)):
        ax.add_patch(FancyBboxPatch((x, top + hgt - 3.4), w, 3.4, boxstyle="round,pad=0,rounding_size=0.8", fc=PU,
                                    ec="none"))
        ax.text(x + w / 2, top + hgt - 1.7, hd, fontsize=5.8, weight="bold", color="white", ha="center", va="center")
        box(ax, x, top, w, hgt - 3.4, col=PU)
        if i < 6:
            arrow(ax, (x + w + 0.1, top + 6.8), (xs[i + 1] - 0.1, top + 6.8), PU, lw=1.0, ms=5)
    cx = lambda i: xs[i] + w / 2
    mic_icon(ax, cx(0), top + 8.6, 0.8, col=PU)
    ax.text(cx(0), top + 2.6, "의료진 발화\n(지향성 마이크)", fontsize=5.0, ha="center", va="center", linespacing=1.3)
    ax.text(cx(1), top + 10.0, f"“{text}”", fontsize=6.0, ha="center", va="center", weight="bold")
    ax.text(cx(1), top + 4.0, "에너지 VAD\n(침묵 700 ms에 종료)\nSenseVoice-Small", fontsize=4.8, ha="center", va="center",
            color=INK2, linespacing=1.3)
    ktxt = " ".join(f"{f}/{t}" for f, t in toks if t != "SF")
    ax.text(cx(2), top + 10.6, ktxt.replace(" 아프", "\n아프"), fontsize=4.9, ha="center", va="center", linespacing=1.4)
    ax.text(cx(2), top + 4.6, f"→ {g.label}\n단서: {', '.join(g.cues)}", fontsize=5.0, ha="center", va="center",
            color=PU, weight="bold", linespacing=1.35)
    for k, (lab, kind, src, n, fps) in enumerate(gl):
        yy = top + 10.2 - k * 4.6
        box(ax, xs[3] + 2.3, yy - 1.6, w - 4.6, 3.2, f"[{lab}]", col=PU, fc=PU_L, fs=6.2, weight="bold")
        ax.text(cx(4), yy + 0.4, f"[{lab}]  {n}프레임", fontsize=5.2, ha="center", va="center", weight="bold")
        ax.text(cx(4), yy - 1.3, f"출처: {src} ({fps:.0f} fps)", fontsize=4.6, ha="center", va="center", color=INK2)
    ax.text(cx(4), top + 1.3, "수어 사이 보간으로 연결", fontsize=4.8, ha="center", color=INK2)
    rows = [("눈썹 올림", max(tpl.get("browOuterUpLeft", 0), tpl.get("browInnerUp", 0))),
            ("눈 크게", tpl.get("eyeWideLeft", 0))]
    ax.text(cx(5), top + 11.6, f"{g.label} 템플릿", fontsize=5.0, ha="center", color=PU, weight="bold")
    for k, (lab, v) in enumerate(rows):
        yy = top + 8.4 - k * 3.2
        ax.text(xs[5] + 0.8, yy, lab, fontsize=5.0, va="center")
        ax.add_patch(Rectangle((xs[5] + 5.6, yy - 0.7), 6.0, 1.4, fc="#eeeeec", ec="none", zorder=4))
        ax.add_patch(Rectangle((xs[5] + 5.6, yy - 0.7), 6.0 * v, 1.4, fc=PU, ec="none", zorder=5))
        ax.text(xs[5] + 11.9, yy + 1.3, f"{v:.1f}", fontsize=4.4, ha="right", color=INK2)
    ax.text(cx(5), top + 1.8, "문장 전체에 겹쳐 적용\n(grammar.py)", fontsize=4.7, ha="center", va="center", color=INK2,
            linespacing=1.3)
    sketch_signer(ax, cx(6), top + 5.0, 2.0, col=BL, brow=1, eye=1.4, lw=1.0)
    ax.text(cx(6), top + 0.9, "환자측 HUD (개략도)", fontsize=4.6, ha="center", color=INK2)

    # fallback row
    ax.text(1, 27.5, f"DB에 없는 단어 처리 (구현된 동작) — 예: “{fb_text}”", fontsize=6.6, weight="bold", color=DK, va="center")
    x = 1
    for lab, kind, src, n, fps in fb:
        wd = 3.0 + 1.3 * len(lab)
        if kind == "sign":
            box(ax, x, 20.2, wd, 4.4, f"[{lab}]", col=PU, fc=PU_L, fs=6.2, weight="bold")
            ax.text(x + wd / 2, 18.6, "수어 클립", fontsize=5.0, ha="center", color=PU)
        else:
            box(ax, x, 20.2, wd, 4.4, lab, col=GR, fc="white", fs=6.2)
            ax.text(x + wd / 2, 18.6, "텍스트 카드", fontsize=5.0, ha="center", color=INK2)
        x += wd + 1.2
    ax.text(x + 1.5, 22.4, "← 수어가 없는 단어는 임의의 수어로 바꾸지 않고 원문 글자로 보여 줌 (정보 누락 방지)", fontsize=5.6,
            va="center", color=DK)
    box(ax, 1, 9.0, 98, 6.8, col=CON, concept=True)
    ax.text(3, 13.8, "닥터SIGN에서 추가할 부분", fontsize=6.2, weight="bold", color=CON, va="center")
    ax.text(3, 11.0, "의료 행정 어휘(접수 · 예약 · 검사 · 시설 안내) 수어 클립 추가  ·  병원 소음 환경 음성 인식 검증  ·  "
            "수어 표현의 농인 · 수어통역사 검토", fontsize=5.7, va="center", color=DK)
    ax.text(1, 5.0, "②의 문장은 예시 입력(STT 출력 형식). ③~⑥과 아래 처리 예는 이 문장을 VOVI 코드(kiwipiepy, sign/grammar.py, "
            "gloss.py, dictionary.py)에 넣은 실제 출력. ② 설정값은 vovi_hud/audio.py.", fontsize=5.3, color=INK2)
    ax.text(1, 2.2, "⑦ 아바타는 개략도 (VOVI 실제 렌더링: sign/player.py 보간 + sign/svgrender.py).", fontsize=5.3, color=INK2)
    save(fig, "fig04_speech_to_sign")


# ================================================================ FIGURE 05
def fig05():
    from vovi_recog.sentence import translate
    from vovi_recog.train import normalise
    med = recog_medical()
    ex = next(r for r in med if r["gloss"] == "아프다")
    bad = next(r for r in med if r["gloss"] == "의사")
    n_ok = sum(int(r["correct"]) for r in med)
    z = np.load(ROOT / "data/ksl_recog/clips/gongu" / ex["clip"])
    pose, lh, rh = (z[k].astype(np.float32) for k in ("pose", "lh", "rh"))
    T = len(pose)
    v = normalise(pose, lh, rh, np.full((T, 52), np.nan, np.float32), np.full((T, 3), np.nan, np.float32))
    sh = pose[:, [11, 12], :2]
    w_sh = np.nanmedian(np.linalg.norm(sh[:, 0] - sh[:, 1], axis=1))
    y0 = np.nanmean(sh[:, :, 1], 1)
    wy = []
    for h in (lh, rh):
        wy.append((h[:, 0, 1] - y0) / w_sh)
    wrist = np.nanmin(np.stack(wy), 0)                    # higher hand (smaller y)
    hand_frames = np.isfinite(wrist)
    fi = int(np.nanargmin(wrist))
    gl_in = ["배", "아프다", "어제"]
    sent = translate(gl_in)

    from matplotlib.gridspec import GridSpec
    fig = plt.figure(figsize=(7.2, 4.6))
    gsp = GridSpec(2, 4, figure=fig, height_ratios=[1, 0.9], hspace=0.55, wspace=0.35)

    def skel(a, pts_pose, l, r, title, xlab, norm):
        conn = [(11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (9, 10), (7, 2), (2, 0), (0, 5), (5, 8)]
        for i, j in conn:
            p, q = pts_pose[i], pts_pose[j]
            if np.all(np.isfinite([*p, *q])):
                a.plot([p[0], q[0]], [p[1], q[1]], color=GR, lw=1)
        a.scatter(pts_pose[[0, 2, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16], 0], pts_pose[[0, 2, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16], 1], s=5, color=DK, zorder=3)
        for hh, col in ((l, BL), (r, PU)):
            if np.isfinite(hh[0, 0]):
                a.scatter(hh[:, 0], hh[:, 1], s=3, color=col, zorder=4)
                for f0 in (1, 5, 9, 13, 17):
                    a.plot(hh[[0, f0, f0 + 1, f0 + 2, f0 + 3], 0], hh[[0, f0, f0 + 1, f0 + 2, f0 + 3], 1], color=col, lw=0.6)
        a.invert_yaxis()
        a.set_aspect("equal")
        a.set_title(title, fontsize=7, loc="left", weight="bold")
        a.tick_params(labelsize=5.5)
        a.set_xlabel(xlab, fontsize=6)
        if norm:
            a.axhline(0, color=OK, lw=0.6, ls="--")
            a.axvline(0, color=OK, lw=0.6, ls="--")

    a1 = fig.add_subplot(gsp[0, 0])
    skel(a1, pose[fi, :, :2], lh[fi], rh[fi], "①② 카메라 영상 → 키포인트", "영상 좌표 (0~1, MediaPipe Holistic)", False)
    a2 = fig.add_subplot(gsp[0, 1])
    body = np.full((33, 2), np.nan, np.float32)
    from vovi_recog.train import POSE
    body[POSE] = v["body"][fi]
    dom, non = v["dom"][fi, :, :2], v["non"][fi, :, :2]
    skel(a2, body, non, dom, "③ 어깨 기준 정규화", "어깨너비 단위 (원점 = 어깨 중점)", True)
    a3 = fig.add_subplot(gsp[0, 2:])
    t = np.arange(T) / 15.0
    a3.plot(t, wrist, color=BL, lw=1.4, marker="o", ms=2)
    a3.axhline(1.3, color=CON, lw=0.9, ls="--")
    a3.invert_yaxis()
    a3.text(t[0], 1.36, "휴식 기준 1.3 (이보다 아래 = 손 내림)", fontsize=5.6, ha="left", va="top", color=CON)
    up = wrist < 1.3
    if up.any():
        a3.axvspan(t[np.argmax(up)], t[len(up) - 1 - np.argmax(up[::-1])], color=BL_L, zorder=0)
    a3.set_xlabel("시간 (s, 15 fps)", fontsize=6)
    a3.set_ylabel("어깨선 아래 손목 거리\n(어깨너비 단위, 위 = 손 올림)", fontsize=6)
    a3.tick_params(labelsize=5.5)
    a3.grid(True, color="#eeeeec")
    a3.set_title("④ 수어 구간 분할 (손이 올라온 구간 = 음영)", fontsize=7, loc="left", weight="bold")

    # bottom: transformer, top-5, sentence
    b = fig.add_subplot(gsp[1, :])
    b.set_xlim(0, 100)
    b.set_ylim(0, 22)
    b.axis("off")
    ys = [16.5, 12.5, 8.5, 4.5]
    blocks = ["입력: 64프레임 × 특징", "Linear", "Transformer Encoder × 4 (d 256)", "평균 풀링",
              "softmax: 2,791 글로스"]
    b.text(0.5, 21.5, "⑤ 분류 모델 (ONNX, CPU)", fontsize=7, weight="bold", va="center")
    for i, t_ in enumerate(blocks):
        y = 18.0 - i * 3.9
        box(b, 1, y - 1.3, 19, 2.6, t_, col=BL, fc=BL_L if i == 2 else "white", fs=5.2)
        if i < 4:
            arrow(b, (10.5, y - 1.35), (10.5, y - 2.55), BL, lw=0.8, ms=4)
    b.text(23, 21.5, f"⑥ 출력 예: 공유마당 ‘{ex['gloss']}’", fontsize=7, weight="bold",
           va="center")
    top5 = [(s.split(":")[0], float(s.split(":")[1])) for s in ex["top5"].split("|")]
    for k, (gname, pval) in enumerate(top5):
        y = 18 - k * 3.2
        b.text(31, y, gname, fontsize=5.8, ha="right", va="center", weight="bold" if k == 0 else "normal")
        b.add_patch(Rectangle((32, y - 1.0), 18 * pval, 2.0, fc=BL if k == 0 else "#a9c9f1", ec="none"))
        b.text(max(32 + 18 * pval, 32 + 18 * 0.2) + 0.8, y, f"{pval:.3f}", fontsize=5.2, va="center", color=INK2)
    b.plot([32 + 18 * 0.2] * 2, [2.6, 19.8], color=CON, lw=0.8, ls="--")
    b.text(32 + 18 * 0.2 + 0.4, 1.6, "표시 기준 0.2", fontsize=5.0, color=CON)
    bad5 = bad["top5"].split("|")[0].split(":")
    mt = json.load(open(ROOT / "models/recog/ksl/metrics.json"))
    b.text(23, -1.2, f"주의: 공유마당 의료 관련 {len(med)}단어 중 top-1 정답 {n_ok}개 · 모델 전체 test top-1 "
           f"{100 * mt['test_top1']:.1f}% ({mt['videos']['test']}개). ‘{bad['gloss']}’ → ‘{bad5[0]}’({float(bad5[1]):.3f})처럼 "
           f"확률이 높아도 틀릴 수 있음",
           fontsize=5.4, color=CON, va="center")
    b.text(56, 21.5, "⑦ 규칙 기반 한국어 문장 구성 (sentence.py)", fontsize=7, weight="bold", va="center")
    x = 56
    for gname in gl_in:
        box(b, x, 13.6, 6.6, 3.6, f"[{gname}]", col=BL, fc=BL_L, fs=6.2, weight="bold")
        x += 7.6
    arrow(b, (67, 13.0), (67, 9.8), BL, lw=1.0, ms=6)
    box(b, 57, 5.0, 26, 4.4, sent, col=PU, fs=7.0, weight="bold")
    b.text(84.5, 15.4, "인식 순서 (수어 어순)", fontsize=5.2, va="center", color=INK2)
    b.text(84.5, 11.4, "시간어 앞으로 · 조사(가)\n과거 시제(어제) · 해요체", fontsize=5.2, va="center", color=INK2,
           linespacing=1.35)
    b.text(84.5, 7.2, "→ 의료진측 화면", fontsize=5.4, va="center", color=PU, weight="bold")
    fig.text(0.01, 0.01, "현재 구현: 고립 수어 인식(ISLR, 단어 하나씩) + 규칙 기반 문장 구성. 연속 수어 인식(CSLR) · 문장 번역 · "
             "얼굴 비수지 인식은 미구현.  ②~④: 공유마당 「일상생활 수어」(한국저작권위원회, CC BY) 영상의 MediaPipe 키포인트.",
             fontsize=5.3, color=INK2)
    save(fig, "fig05_sign_to_text")


# ================================================================ FIGURE 06
def fig06():
    from vovi_hud.sign.grammar import TEMPLATES
    fig, ax, H = canvas(7.2, 4.6)
    panel_title(ax, 1, H - 2, "(a) 수지 요소: 손 모양 · 손바닥 방향 · 위치 · 움직임 (개략도)")

    def hand_shape(cx, cy, kind, s=1.0, col=BL):
        if kind == "fist":
            ax.add_patch(FancyBboxPatch((cx - 2 * s, cy - 2 * s), 4 * s, 4 * s, boxstyle=f"round,pad=0,rounding_size={1.2 * s}",
                                        fc="white", ec=col, lw=1.2))
            ax.plot([cx - 2 * s, cx + 1.2 * s], [cy + 0.9 * s, cy + 0.9 * s], color=col, lw=0.8)
        else:
            ax.add_patch(FancyBboxPatch((cx - 2 * s, cy - 2.6 * s), 4 * s, 3.4 * s,
                                        boxstyle=f"round,pad=0,rounding_size={1.0 * s}", fc="white", ec=col, lw=1.2))
            fingers = range(4) if kind == "flat" else [0]
            for k in fingers:
                fx = cx - 1.5 * s + k * 1.0 * s if kind == "flat" else cx - 1.4 * s
                ax.add_patch(FancyBboxPatch((fx - 0.4 * s, cy + 0.6 * s), 0.8 * s, 3.4 * s,
                                            boxstyle=f"round,pad=0,rounding_size={0.4 * s}", fc="white", ec=col, lw=1.0))
        ax.plot([cx + 2 * s, cx + 3.0 * s], [cy - 0.3 * s, cy + 0.9 * s], color=col, lw=1.2, solid_capstyle="round")

    y = H - 13
    for k, (kind, lab) in enumerate((("fist", "주먹"), ("flat", "편 손"), ("index", "검지"))):
        hand_shape(4 + k * 7.5, y, kind, 0.85)
        ax.text(4 + k * 7.5, y - 5.0, lab, fontsize=5.6, ha="center")
    ax.text(11.5, y - 8.0, "손 모양 (Handshape)", fontsize=6, ha="center", weight="bold")
    for k, (ang, lab) in enumerate(((90, "위"), (0, "앞(상대 쪽)"), (-90, "아래"))):
        cx = 30 + k * 7.5
        ax.add_patch(FancyBboxPatch((cx - 2.2, y - 2.2), 4.4, 4.4, boxstyle="round,pad=0,rounding_size=1.2", fc=BL_L,
                                    ec=BL, lw=1))
        dx, dy = 3.2 * np.cos(np.radians(ang)), 3.2 * np.sin(np.radians(ang))
        arrow(ax, (cx, y), (cx + dx, y + dy), PU, lw=1.2, ms=6, z=4)
        ax.text(cx, y - 5.0, lab, fontsize=5.6, ha="center")
    ax.text(37.5, y - 8.0, "손바닥 방향 (Orientation)", fontsize=6, ha="center", weight="bold")
    # location: body outline with zones
    bx, by = 60, y - 2
    ax.add_patch(Circle((bx, by + 5.4), 2.4, fc="white", ec=GR, lw=1))
    ax.plot([bx - 5.5, bx + 5.5], [by + 1.8, by + 1.8], color=GR, lw=1)
    ax.plot([bx - 5.5, bx - 5.0, bx + 5.0, bx + 5.5], [by + 1.8, by - 4.6, by - 4.6, by + 1.8], color=GR, lw=1)
    for (zx, zy, lab) in ((bx, by + 5.4, "얼굴"), (bx, by - 1.2, "가슴"), (bx + 9.5, by - 0.5, "중립 공간")):
        ax.add_patch(Circle((zx, zy), 1.4, fc=BL, ec="none", alpha=0.35))
        ax.text(zx + 1.9, zy, lab, fontsize=5.4, va="center")
    ax.text(62, y - 8.0, "위치 (Location)", fontsize=6, ha="center", weight="bold")
    # movement
    mx = 80
    arrow(ax, (mx, y + 2.6), (mx + 7, y + 2.6), PU, lw=1.2, ms=6)
    ax.text(mx + 8, y + 2.6, "직선", fontsize=5.4, va="center")
    tt = np.linspace(0.2, 1.85 * np.pi, 40)
    ax.plot(mx + 3.5 + 2.0 * np.cos(tt), y - 1.0 + 1.3 * np.sin(tt), color=PU, lw=1.2)
    ax.annotate("", (mx + 3.5 + 2.0 * np.cos(tt[-1]), y - 1.0 + 1.3 * np.sin(tt[-1])),
                (mx + 3.5 + 2.0 * np.cos(tt[-3]), y - 1.0 + 1.3 * np.sin(tt[-3])),
                arrowprops=dict(arrowstyle="-|>", color=PU, lw=1.2, mutation_scale=6, shrinkA=0, shrinkB=0))
    ax.text(mx + 8, y - 1.0, "원", fontsize=5.4, va="center")
    ax.plot(mx + np.linspace(0, 7, 40), y - 4.6 + 0.8 * np.sin(np.linspace(0, 4 * np.pi, 40)), color=PU, lw=1.2)
    ax.text(mx + 8, y - 4.6, "반복", fontsize=5.4, va="center")
    ax.text(mx + 5, y - 8.0, "움직임 (Movement)", fontsize=6, ha="center", weight="bold")
    ax.text(99, H - 2, "VOVI 렌더러: 손가락 관절 · 손바닥 방향 · 이동 궤적을 키포인트로 그림", fontsize=5.3, ha="right",
            va="center", color=INK2)

    # (b) sentence types
    yb = H - 27.5
    panel_title(ax, 1, yb, "(b) 문장 유형별 비수지 표현 (grammar.py 규칙, 얼굴은 개략도)")
    cases = [("머리가 아파요.", "declarative", dict(brow=0, eye=1, mouth="flat"), "nod", "시선 맞춤\n+ 끝에 끄덕임"),
             ("어디가 아프세요?", "wh_question", dict(brow=1, eye=1.5, mouth="flat"), None, "눈썹 올림\n+ 눈 크게"),
             ("열이 있어요?", "yn_question", dict(brow=1, eye=1.5, mouth="flat"), "chin", "눈썹 올림 + 눈 크게\n+ 턱 당김"),
             ("아프지 않아요.", "negation", dict(brow=-1, eye=1, mouth="frown"), "shake", "고개 젓기 + 눈썹 내림\n+ 입꼬리 내림"),
             ("열이 나면 말씀해 주세요.", "conditional", dict(brow=0.8, eye=1.3, mouth="flat"), None,
              "조건절에 눈썹 올림\n→ 쉼 후 다음 절")]
    for k, (sent, key, face, head, desc) in enumerate(cases):
        cx = 10 + k * 20
        cy = yb - 12
        lab = grammar_of(sent).label
        sketch_face(ax, cx, cy, 5.2, col=BL, lw=1.3, **face)
        if head == "nod":
            arrow(ax, (cx + 7.0, cy + 2.2), (cx + 7.0, cy - 2.2), PU, lw=1.1, ms=6, rad=0.3)
        elif head == "shake":
            arrow(ax, (cx - 4.2, cy + 7.0), (cx + 4.2, cy + 7.0), PU, lw=1.1, ms=6, style="<|-|>")
        elif head == "chin":
            arrow(ax, (cx + 2.5, cy - 6.6), (cx - 0.5, cy - 6.6), PU, lw=1.1, ms=6)
        ax.text(cx, cy + 9.8, lab, fontsize=6.4, weight="bold", ha="center", color=DK)
        ax.text(cx, cy - 9.2, f"“{sent}”", fontsize=5.6, ha="center", color=DK)
        ax.text(cx, cy - 13.2, desc, fontsize=5.4, ha="center", va="center", color=PU, linespacing=1.35)
        tp = TEMPLATES[key if key in TEMPLATES else "wh_question"] if key != "declarative" else {}
        vals = ", ".join(f"{n}={v}" for n, v in (("browUp", tp.get("browOuterUpLeft")), ("browDown", tp.get("browDownLeft")),
                                                 ("eyeWide", tp.get("eyeWideLeft")), ("frown", tp.get("mouthFrownLeft")))
                         if v)
        ax.text(cx, cy - 17.0, vals if vals else "(얼굴 템플릿 없음,\n시선 · 끄덕임만)", fontsize=4.6, ha="center",
                va="center", color=INK2, linespacing=1.3)
    ax.text(1, 1.4, "분류 결과(굵은 글씨)는 각 예문을 grammar.classify()에 넣은 실제 출력이며, 숫자는 TEMPLATES의 강도(0~1). "
            "얼굴 · 손 그림은 설명용 개략도로 실제 아바타가 아님.", fontsize=5.3, color=INK2)
    save(fig, "fig06_avatar_expression")


# ================================================================ FIGURE 07
def fig07():
    stt = read("results/stt/pilot_norm/summary.csv")
    lat = []
    for f in ("logs/latency_20261117_233541.csv", "logs/latency_20261117_233848.csv"):
        lat += read(f)
    txt = [float(r["speech_end_to_text_s"]) for r in lat]
    sgn = [float(r["speech_end_to_sign_s"]) for r in lat if r["speech_end_to_sign_s"]]
    ksl = read("models/recog/summary_ksl.csv")

    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.75), gridspec_kw={"width_ratios": [1, 1.05, 1]})
    a = axes[0]
    snr_x = {"clean": 0, "10": 1, "0": 2}
    for e, lab, col in (("sensevoice", "SenseVoice-Small (채택)", C[0]), ("whisper-small", "Whisper small", C[1])):
        pts = sorted([(snr_x[r["snr"]], float(r["cer"]) * 100, float(r["cer_ci_low"]) * 100, float(r["cer_ci_high"]) * 100)
                      for r in stt if r["engine"] == e and r["noise"] in ("meeting", "-")])
        x, y, lo, hi = map(np.array, zip(*pts))
        a.errorbar(x, y, yerr=[y - lo, hi - y], color=col, lw=1.8, marker="o", ms=4, capsize=2.5, label=lab, mec="white")
        for xi, yi, hii in zip(x, y, hi):
            if e == "sensevoice":
                a.text(xi + 0.1, yi - 0.5, f"{yi:.1f}", fontsize=6, color=col, va="top")
            else:
                a.text(xi, hii + 1.5, f"{yi:.1f}", fontsize=6, color=col, ha="center", va="bottom")
    a.set_xticks([0, 1, 2], ["깨끗함", "10 dB", "0 dB"])
    a.set_ylim(0, 75)
    a.set_ylabel("문자 오류율 CER (%)")
    a.set_xlabel("회의실 소음 SNR")
    a.legend(fontsize=6, loc="upper left")
    a.set_title("(a) 한국어 음성 인식 오류율", fontsize=8, loc="left")

    b = axes[1]
    rng = np.random.default_rng(1)
    for i, (vals, lab, col) in enumerate(((txt, "발화 종료 → 자막", C[0]), (sgn, "발화 종료 → 수어 시작", C[5]))):
        yy = i + rng.uniform(-0.13, 0.13, len(vals))
        b.scatter(vals, yy, s=14, color=col, edgecolor="white", lw=0.5, zorder=3)
        m = statistics.median(vals)
        b.plot([m, m], [i - 0.3, i + 0.3], color=DK, lw=1.5)
        b.text(m, i + 0.38, f"중앙값 {m:.2f} s (n={len(vals)})", fontsize=6.2, ha="center")
    b.set_yticks([0, 1], ["자막", "수어 시작"])
    b.set_xscale("log")
    b.set_xticks([0.2, 0.5, 1, 2, 5, 10], ["0.2", "0.5", "1", "2", "5", "10"])
    b.set_xlabel("발화 종료 후 지연 (s, 로그 척도)")
    b.set_ylim(-0.5, 1.65)
    b.set_title("(b) 처리 지연시간 (실제 마이크 발화)", fontsize=8, loc="left")

    c = axes[2]
    for k, (signs, col) in enumerate(((300, C[0]), (880, C[2]), (2771, C[5]))):
        rr = sorted([r for r in ksl if int(r["signs"]) == signs], key=lambda r: int(r["signers"]))
        x = np.array([int(r["signers"]) for r in rr])
        n = json.load(open(ROOT / "models/recog" / f"ksl{signs}_s16" / "metrics.json"))["videos"]["test"]
        t1 = np.array([float(r["test_top1"]) for r in rr])
        ci = np.array([_wilson(p, n) for p in t1])
        xo = x * (1 + 0.04 * (k - 1))
        c.errorbar(xo, 100 * t1, yerr=[100 * (t1 - ci[:, 0]), 100 * (ci[:, 1] - t1)], fmt="o-", color=col, ms=3.5,
                   lw=1.3, capsize=2, label=f"{signs:,}단어 (n={n})")
    c.set_xscale("log")
    c.set_xticks([1, 4, 8, 16], ["1", "4", "8", "16"])
    c.minorticks_off()
    c.set_ylim(0, 60)
    c.set_xlabel("학습 수어자 수 (AI-Hub, 명)")
    c.set_ylabel("top-1 정확도 (%)")
    c.legend(fontsize=6, loc="lower right")
    c.set_title("(c) 한국수어 단어 인식 정확도", fontsize=8, loc="left")
    for a_ in axes:
        a_.grid(True, color="#e6e5e0", lw=0.6)
        a_.tick_params(labelsize=6.5)
        a_.xaxis.label.set_size(7)
        a_.yaxis.label.set_size(7)
    fig.tight_layout(w_pad=1.6, rect=(0, 0.15, 1, 1))
    fig.text(0.01, 0.045, va="bottom", linespacing=1.6, s= "(a) Zeroth-Korean test 20문장 · DEMAND 회의실 소음 · 95% 부트스트랩 구간 · Intel i7-7820HQ CPU (results/stt/pilot_norm).\n"
             "(b) SenseVoice, 실제 마이크 발화 26개 (logs/latency_20261117_*.csv), "
             "수어가 생성된 24개 (2.1 · 9.7 s는 앞 문장 수어 재생 대기).", fontsize=5.4, color=INK2)
    fig.text(0.01, 0.005, va="bottom", s="(c) 처음 보는 수어자 기준: 학습 AI-Hub(OpenPose), 시험 공유마당(MediaPipe, 학습에 없는 수어자) · "
             "오차 막대 95% Wilson 구간 (models/recog/summary_ksl.csv). 의료 현장 데이터 실험은 아직 없음.",
             fontsize=5.4, color=INK2)
    save(fig, "fig07_performance")


FIGS = {"01": fig01, "02": fig02, "03": fig03, "04": fig04, "05": fig05, "06": fig06, "07": fig07}

if __name__ == "__main__":
    only = set(sys.argv[1:])
    for k, fn in FIGS.items():
        if not only or k in only:
            fn()
