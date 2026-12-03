"""Shared context and set pieces (reception desk, waiting room, HUD frame, pipeline strip)."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

import signs as S
from avatar import Character, idle, speaking
from draw import (C, FONT, FONT_KO, W, H, arrow, bubble, caption_bar, check, chip, circle, clamp, cross, ease, ease_out, f, fade,
                  group, line, path, rect, seg, sound_waves, tag, text, text_width)
from vovi_hud.sign.gloss import GlossToken

HERE = Path(__file__).resolve().parents[1]
FPS = 30


class Ctx:
    """Everything the scenes need, computed once per process (deterministic)."""

    def __init__(self, cfg: dict):
        self.cfg = cfg
        st = cfg["story"]
        self.story = st
        self.pos = cfg["positions"]
        dic = S.build_ccby_dict(st["ccby_glosses"])
        # hearing receptionist's question -> real speech-to-sign path (translator + grammar + player)
        self.q = S.speech_to_sign(dic, st["reception_question_ko"], seconds=7.0, lead=0.0)
        # the patient's signs: CC BY clips (one with face tracking, one from the recognition test clip)
        toks = []
        for s in st["patient_signs"]:
            clip = S.npz_clip(s["recog_wrtSn"], s["gloss"]) if s["display"] == "npz" else dic.clips[s["display"]]
            toks.append(GlossToken("sign", s["gloss"], clip, s["gloss"]))
        self.ps = S.signed(toks, seconds=6.0, lead=0.0)
        self.ps_spans = spans(self.ps["labels"])
        rp = HERE / "assets" / "recognition.json"
        self.recog = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else []
        self.patient = Character("patient")
        self.reception = Character("reception")
        self.nurse = Character("nurse")
        self.extra = Character("extra")
        self.neon = Character("neon", 360, 400, card="#000000", body=1)
        self.small = {}

    # signing frame at local time t after start (rest before / after)
    def patient_sign(self, t: float, look=(0.0, 0.0)):
        n = int(t * FPS)
        if n < 0 or n >= len(self.ps["frames"]):
            return idle(t, seed=0.1, look=look)
        return self.ps["frames"][n]

    def question_sign(self, t: float):
        n = int(t * FPS)
        if n < 0:
            return self.q["frames"][0]
        return self.q["frames"][min(n, len(self.q["frames"]) - 1)]

    def question_label(self, t: float):
        n = int(t * FPS)
        if n < 0 or n >= len(self.q["labels"]):
            return None
        return self.q["labels"][n]


def spans(labels):
    """[(label, start_s, end_s)] of consecutive token labels."""
    out, cur, t0 = [], None, 0
    for i, l in enumerate(labels + [None]):
        if l != cur:
            if cur is not None:
                out.append((cur, t0 / FPS, i / FPS))
            cur, t0 = l, i
    return out


# ------------------------------------------------------------------ set pieces
def wall(op=1.0):
    """Hospital interior backdrop: wall, floor line, soft lights."""
    return group(
        rect(0, 0, W, H, fill=C["bg"])
        + rect(0, 860, W, 220, fill="url(#floor)")
        + line(0, 860, W, 860, "#222B38", 3)
        + "".join(rect(160 + i * 600, 0, 220, 14, rx=7, fill="#2A3442") for i in range(3)), op)


def reception_sign(op=1.0, x=1560, y=70):
    return group(rect(x, y, 300, 84, rx=14, fill=C["bg2"], stroke="#2E3A4A", sw=3)
                 + rect(x + 22, y + 22, 40, 40, rx=8, fill=C["blue"])
                 + rect(x + 37, y + 28, 10, 28, fill=C["bg2"]) + rect(x + 28, y + 37, 28, 10, fill=C["bg2"])
                 + text(x + 82, y + 40, "접수", 30, C["text"], 700, family="Apple SD Gothic Neo")
                 + text(x + 82, y + 68, "RECEPTION", 18, C["text2"], 600, ls=2), op)


def counter(op=1.0, y=790):
    return group(rect(1000, y, 920, H - y + 20, rx=0, fill="#161E2A")
                 + line(1000, y, 1920, y, "#3A4A5E", 6)
                 + rect(1000, y + 6, 920, 14, fill="#1C2533")
                 + rect(1080, y + 60, 300, 8, rx=4, fill="#222C3A") + rect(1440, y + 60, 300, 8, rx=4, fill="#222C3A"), op)


def desk_scene(ctx: Ctx, t: float, pat_frame=None, rec_frame=None, glasses=False, glasses_op=1.0, glow=0.0,
               extra_over: str = "", op=1.0):
    """The reception desk: patient (left) and receptionist (right, behind the counter)."""
    px, py, ps = ctx.pos["patient"]
    rx, ry, rs = ctx.pos["reception"]
    body = wall() + reception_sign()
    body += ctx.reception.svg(rec_frame or idle(t, seed=0.5, look=(-0.25, 0)), rx, ry, rs,
                              glasses="hearing" if glasses else None, glasses_op=glasses_op, glow=glow)
    body += counter(y=ctx.pos["counter_y"])
    body += ctx.patient.svg(pat_frame or idle(t, seed=0.1, look=(0.25, 0)), px, py, ps,
                            glasses="deaf" if glasses else None, glasses_op=glasses_op, glow=glow)
    return group(body + extra_over, op)


def chair_row(x0, y, n, gap=300, op=1.0):
    out = ""
    for i in range(n):
        x = x0 + i * gap
        out += rect(x, y, 230, 26, rx=10, fill="#1C2533", stroke="#2E3A4A", sw=2)
        out += rect(x + 10, y - 150, 210, 140, rx=18, fill="#141B25", stroke="#2E3A4A", sw=2)
        out += line(x + 30, y + 26, x + 30, y + 110, "#2E3A4A", 6) + line(x + 200, y + 26, x + 200, y + 110, "#2E3A4A", 6)
    return group(out, op)


def door(x=1500, y=170, op=1.0, label="진료실 3", sub="ROOM 3"):
    return group(rect(x, y, 300, 690, rx=8, fill="#131A24", stroke="#2E3A4A", sw=4)
                 + rect(x + 40, y - 80, 220, 60, rx=10, fill=C["bg2"], stroke="#2E3A4A", sw=2)
                 + text(x + 150, y - 50, label, 26, C["text"], 700, "middle", family="Apple SD Gothic Neo")
                 + text(x + 150, y - 27, sub, 15, C["text2"], 600, "middle", ls=2)
                 + circle(x + 260, y + 360, 10, fill="#2E3A4A"), op)


def waiting_scene(ctx: Ctx, t: float, pat_frame=None, nurse_frame=None, op=1.0, pat_glasses=False, glow=0.0,
                  extra_over: str = ""):
    """Waiting area: two other patients, our patient (centre), a nurse calling from a door."""
    body = wall() + door()
    # seated people (upper body behind the chair backs): bench first, then people, then chair backs
    seats = [(40, 0.62, ctx.extra, idle(t, seed=0.7, look=(0.1, 0.15))),
             (420, 0.62, ctx.patient, pat_frame or idle(t, seed=0.1, look=(-0.05, 0.25))),
             (800, 0.62, ctx.extra, idle(t, seed=0.3, look=(-0.1, 0.1)))]
    for x, s, ch, fr in seats:
        body += ch.svg(fr, x, 300, s, glasses="deaf" if (ch is ctx.patient and pat_glasses) else None, glow=glow,
                       shirt_bot=(780 - 300) / s)
    body += chair_row(60, 760, 4, 380)
    body += ctx.nurse.svg(nurse_frame or idle(t, seed=0.9, look=(-0.2, 0)), 1360, 300, 0.85)
    return group(body + extra_over, op)


def audio_bars(x, y, t, color, n=9, w=10, gap=8, hmax=46, op=1.0, active=True):
    out = ""
    for i in range(n):
        a = 0.25 + 0.75 * abs(np.sin(t * 9.0 + i * 1.7) * np.sin(t * 3.1 + i * 0.6)) if active else 0.15
        h = hmax * a
        out += rect(x + i * (w + gap), y - h / 2, w, h, rx=w / 2, fill=color)
    return group(out, op)


def speech_bubble(x, y, t, color, active, op=1.0, tail="right", w=300, h=96, label=None):
    """Bubble with an animated waveform (speech as sound, not as text)."""
    body = bubble(x, y, w, h, color, tail, 1.0)
    body += audio_bars(x + (w - (11 * 18 - 8)) / 2, y + h / 2, t, color, n=11, op=1.0, active=active)
    if label:
        body += text(x + w / 2, y - 14, label, 22, color, 600, "middle", ls=1.5)
    return group(body, op)


# ------------------------------------------------------------------ HUD
def lens_frame(op=1.0, label="", color=None):
    """First-person view through the glasses: darkened edge + rim + small mode label."""
    color = color or C["mint"]
    m = 26
    mask = (f'<path d="M0,0 H{W} V{H} H0 Z M{m + 70},{m} H{W - m - 70} Q{W - m},{m} {W - m},{m + 70} V{H - m - 70} '
            f'Q{W - m},{H - m} {W - m - 70},{H - m} H{m + 70} Q{m},{H - m} {m},{H - m - 70} V{m + 70} Q{m},{m} {m + 70},{m} Z" '
            f'fill="#05070A" fill-rule="evenodd"/>')
    rim = rect(m, m, W - 2 * m, H - 2 * m, rx=70, stroke="#2B3545", sw=8)
    vig = rect(m, m, W - 2 * m, H - 2 * m, rx=70, fill="url(#vignette)")
    lab = ""
    if label:
        lab = (circle(m + 70, m + 58, 9, fill=color) + text(m + 92, m + 67, label, 24, color, 700, ls=2))
    return group(vig + mask + rim + lab, op)


def pipeline(x, y, steps, active: float, colors, op=1.0, size=30):
    """Speech -> AI Translation -> Sign Language strip. active = index (fractional = transition)."""
    out = ""
    xs = []
    gapw = 70
    widths = [text_width(s, size) + 50 for s in steps]
    total = sum(widths) + gapw * (len(steps) - 1)
    cx = x - total / 2
    for i, (s, w) in enumerate(zip(steps, widths)):
        on = clamp(active - i + 1)
        col = colors[i]
        hh = size * 1.7
        out += rect(cx, y - hh / 2, w, hh, rx=hh / 2, fill=col if on > 0.5 else C["bg"], stroke=col, sw=2.5,
                    op=0.45 + 0.55 * max(on, 0.0))
        out += text(cx + w / 2, y + size * 0.35, s, size, C["bg"] if on > 0.5 else col, 700, "middle")
        xs.append((cx, w))
        if i < len(steps) - 1:
            ax = cx + w + 12
            out += arrow(ax, y, ax + gapw - 24, y, C["text2"], 4, op=0.5 + 0.5 * clamp(active - i - 0.2), head=12)
        cx += w + gapw
    return group(out, op)


def neon_panel(ctx: Ctx, frame, x, y, s=1.0, op=1.0):
    """The HUD's sign-language panel: the real renderer in neon mode on the see-through (black) area."""
    w, h = 360, 400
    body = rect(0, 0, w, h, rx=26, fill="#000000", stroke=C["neon_hand"], sw=2.5, op=1.0)
    body += rect(0, 0, w, h, rx=26, fill="none", stroke=C["neon_hand"], sw=8, op=0.25)
    av = ctx.neon.svg(frame, 0, 0, 1.0, shirt=False)
    body += f'<g filter="url(#glow)">{av}</g>'
    return group(body, op, x, y, s)


def wordmark(x, y, s=1.0, op=1.0):
    """VOVI wordmark (presentation/logo/vovi_logo_dark_wordmark.svg, background removed)."""
    src = (HERE.parents[1] / "presentation" / "logo" / "vovi_logo_dark_wordmark.svg").read_text()
    inner = re.sub(r"^<svg[^>]*>", "", src).replace("</svg>", "")
    inner = re.sub(r'<rect x="-40" y="10" width="804" height="280" fill="#000000"/>', "", inner)
    return group(f'<g transform="translate(40,-10)">{inner}</g>', op, x, y, s)


def zoom(body, t_prog, px, py, k_end, op=1.0):
    """Push the camera into (px, py) by up to k_end (eased)."""
    k = 1 + (k_end - 1) * ease(t_prog)
    return group(f'<g transform="translate({f(px)},{f(py)}) scale({k:.4f}) translate({f(-px)},{f(-py)})">{body}</g>', op)
