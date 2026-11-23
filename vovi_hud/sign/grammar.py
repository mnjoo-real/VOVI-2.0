"""Sentence-level grammatical non-manual markers (문장 단위 비수지 문법 표지).

Dictionary clips are citation forms of single signs, so a word-by-word sequence
loses the grammar that KSL puts on the face and head. This module detects the
Korean sentence type from the STT text and returns NMM templates that the
player overlays on the whole signed sentence.

Templates follow 『한국수어 문법』 (2021) ch.4 (문장종결, 부정법) and ch.2-3 (비수지요소):
    declarative   gaze at addressee + slight nod at the end
    wh-question   brows raised + eyes wide            (wh-sign is sentence-final in KSL)
    yes/no Q      brows raised + eyes wide + chin pulled slightly toward the body
    imperative    eyes "치켜뜨기" + forceful manual movement
    propositive   gaze + head and upper body bowed
    exclamative   eyes wide + mouth opened round
    negation      head shake + brows down + mouth corners down (+ lips stretched);
                  the negative marker starts BEFORE the manual signs (lead-in)
    conditional   eye contact / raised brows on the 'if' clause, then a pause

Rule-based on kiwipiepy morphemes; it is a baseline to be checked by Deaf
signers, not a full KSL grammar.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

try:
    from kiwipiepy import Kiwi  # type: ignore
except ImportError:  # pragma: no cover
    Kiwi = None

WH = {"누구", "누가", "무엇", "뭐", "무슨", "언제", "어디", "왜", "어떻게", "얼마", "몇", "어느", "어떤", "어때", "어떻"}   # 어떻: 어때요 = 어떻(VA-I) + 어요
NEG_FORMS = {("안", "MAG"), ("못", "MAG"), ("않", "VX"), ("못하", "VX"), ("말", "VX"), ("없", "VA"),
             ("아니", "VCN"), ("모르", "VV"), ("싫", "VA")}
IMPERATIVE_EF = ("세요", "십시오", "어라", "아라", "라", "거라")
PROPOSITIVE_EF = ("자", "ᆸ시다", "읍시다", "자고요", "ᆸ시다요")
EXCLAMATIVE_EF = ("구나", "군요", "네요", "구먼")
QUESTION_EF = ("니", "냐", "나요", "까", "ᆯ까", "을까", "ᆸ니까", "습니까", "가요", "는가")
EXCLAIM_IC = {"와", "우와", "어머", "세상에", "대박", "아이고"}
COND_EC = ("면", "으면", "다면", "라면", "거든", "으면은")


@dataclass
class Grammar:
    kind: str = "declarative"           # declarative | wh_question | yn_question | imperative | propositive | exclamative
    negation: bool = False
    cond_end: int | None = None         # char index where the conditional clause ends
    label: str = "평서문"
    cues: list[str] = field(default_factory=list)
    lang: str = "ko"                    # ko -> KSL templates, en -> ASL templates (grammar_en.py)


LABELS = {"declarative": "평서문", "wh_question": "설명의문문", "yn_question": "판정의문문",
          "imperative": "명령문", "propositive": "청유문", "exclamative": "감탄문"}

_kiwi = None


GREETINGS = ("안녕하세요", "안녕하십니까", "안녕히 가세요", "안녕히 계세요", "어서 오세요", "수고하세요")


def is_greeting(t: str) -> bool:
    """-세요 greetings end like a request but are said as statements (no imperative face)."""
    return t.rstrip(" .!~").replace("  ", " ").endswith(GREETINGS)


def classify(text: str) -> Grammar:
    global _kiwi
    g = Grammar()
    t = text.strip()
    if not t:
        return g
    if Kiwi is None:  # punctuation-only fallback
        g.kind = "yn_question" if t.endswith("?") else "exclamative" if t.endswith("!") else "declarative"
        g.label = LABELS[g.kind]
        return g
    _kiwi = _kiwi or Kiwi()
    toks = _kiwi.tokenize(t)
    ef = [x for x in toks if x.tag == "EF"]
    last_ef = ef[-1].form if ef else (toks[-1].form if toks and toks[-1].tag.startswith("E") else "")
    qmark = t.rstrip().endswith("?")
    has_wh = any(x.form in WH and x.tag.split("-")[0] in ("NP", "MAG", "MM", "NR", "VA", "IC") for x in toks)

    # spoken questions often arrive without '?': a wh-word + an open polite/plain ending -> wh-question
    open_end = last_ef in ("어요", "아요", "요", "어", "아", "에요", "예요") and not t.endswith(".")
    if qmark or last_ef.endswith(QUESTION_EF) or (has_wh and open_end):
        g.kind = "wh_question" if has_wh else "yn_question"
        g.cues.append("?" if qmark else f"-{last_ef}")
        if has_wh:
            g.cues.append("의문사")
    elif t.endswith("!") or (toks and toks[0].tag == "IC" and toks[0].form in EXCLAIM_IC) or last_ef.endswith(EXCLAMATIVE_EF):
        g.kind = "exclamative"
    elif last_ef.endswith(PROPOSITIVE_EF):
        g.kind = "propositive"
    elif last_ef.endswith(IMPERATIVE_EF) and not qmark and not is_greeting(t):
        g.kind = "imperative"
    neg = [x for x in toks if (x.form, x.tag) in NEG_FORMS]
    if neg:
        g.negation = True
        g.cues.append("부정:" + ",".join(x.form for x in neg))
    for x in toks:
        if x.tag == "EC" and x.form in COND_EC:
            g.cond_end = x.start + x.len
            g.cues.append("조건:-" + x.form)
            break
    g.label = LABELS[g.kind] + (" · 부정" if g.negation else "") + (" · 조건" if g.cond_end is not None else "")
    return g


# --------------------------------------------------------------------- templates
def _env(u: float, attack: float = 0.15, release: float = 0.15) -> float:
    """0..1 envelope over a sentence (u = 0..1)."""
    if u < 0 or u > 1:
        return 0.0
    a = min(1.0, u / attack) if attack > 0 else 1.0
    r = min(1.0, (1 - u) / release) if release > 0 else 1.0
    return max(0.0, min(a, r))


TEMPLATES = {
    "wh_question": {"browInnerUp": 0.7, "browOuterUpLeft": 0.8, "browOuterUpRight": 0.8,
                    "eyeWideLeft": 0.5, "eyeWideRight": 0.5},
    "yn_question": {"browInnerUp": 0.7, "browOuterUpLeft": 0.8, "browOuterUpRight": 0.8,
                    "eyeWideLeft": 0.5, "eyeWideRight": 0.5},
    "imperative": {"eyeWideLeft": 0.45, "eyeWideRight": 0.45, "browDownLeft": 0.35, "browDownRight": 0.35,
                   "mouthPressLeft": 0.4, "mouthPressRight": 0.4},
    "propositive": {"browInnerUp": 0.2},
    "exclamative": {"eyeWideLeft": 0.8, "eyeWideRight": 0.8, "browInnerUp": 0.6, "browOuterUpLeft": 0.6, "browOuterUpRight": 0.6,
                    "jawOpen": 0.3, "mouthFunnel": 0.55},
    # brows / mouth kept moderate: a strong lowered-brow + frown face reads as anger and
    # lowered comprehension in avatar tests (Huenerfauth et al. 2011); the head shake
    # (+ its motion cue) carries the negation
    "negation": {"browDownLeft": 0.45, "browDownRight": 0.45, "mouthFrownLeft": 0.4, "mouthFrownRight": 0.4,
                 "mouthStretchLeft": 0.3, "mouthStretchRight": 0.3},
    "conditional": {"browInnerUp": 0.5, "browOuterUpLeft": 0.55, "browOuterUpRight": 0.55,
                    "eyeWideLeft": 0.3, "eyeWideRight": 0.3},
}
# ASL (Kacorri & Huenerfauth 2014; Huenerfauth et al. 2011; Weast 2008; Liddell 1980):
#   wh-question  brows LOWERED + head tilted forward      (KSL raises the brows instead)
#   yes/no Q     brows raised + eyes wide + head forward
#   negation     head shake + mild brow furrow
#   conditional  brows raised + head tilt on the 'if' clause, then a pause
# The wh-furrow is kept moderate and paired with the forward head tilt: a strong
# lowered-brow face was read as anger in avatar tests (Huenerfauth et al. 2011).
# Scope (ASL only; Vicars, Lifeprint grammar pages; Neidle et al. 2000):
#   negation     the head shake starts on the negator (NOT, NEVER, ...) and runs to the end
#                of its clause - not over a fronted time sign or an earlier clause
#                ("COLLEGE ME (nod), NOT HS (shake)"); KSL keeps the lead-in before the signs.
#   wh-question  the furrow sits on the end of medium/long questions, where the wh-sign is
#                ("brows at the end", wh at the end of medium or longer sentences); a short
#                question keeps it throughout. Also limits the anger reading above.
TEMPLATES_ASL = {
    "wh_question": {"browDownLeft": 0.55, "browDownRight": 0.55, "eyeSquintLeft": 0.3, "eyeSquintRight": 0.3},
    "yn_question": {"browInnerUp": 0.7, "browOuterUpLeft": 0.8, "browOuterUpRight": 0.8,
                    "eyeWideLeft": 0.5, "eyeWideRight": 0.5},
    "imperative": {"eyeWideLeft": 0.3, "eyeWideRight": 0.3},
    "propositive": {},
    "exclamative": TEMPLATES["exclamative"],
    "negation": {"browDownLeft": 0.4, "browDownRight": 0.4, "mouthFrownLeft": 0.3, "mouthFrownRight": 0.3},
    "conditional": {"browInnerUp": 0.55, "browOuterUpLeft": 0.6, "browOuterUpRight": 0.6,
                    "eyeWideLeft": 0.3, "eyeWideRight": 0.3},
}
NEG_LEAD_S = 0.4        # negative marker starts before the manual signs
COND_PAUSE_S = 0.35     # pause (휴지) after the conditional clause
AMPLIFY = {"imperative": 1.2}


def _env_from(u: float, start: float) -> float:
    """Envelope over the stretch [start, 1] of a part (start = scope onset, 0..1)."""
    if start <= 0:
        return _env(u)
    if u < start:
        return 0.0
    return _env((u - start) / max(1.0 - start, 1e-3), attack=0.25)


def overlay(kind_or_g, u: float, t_abs: float, part: str = "main", kind_from: float = 0.0,
            neg_from: float | None = 0.0) -> tuple[dict, tuple[float, float, float], str | None]:
    """NMM channels, head offset (yaw, pitch, roll) and head-motion cue at sentence progress u.

    part: "lead" (negation lead-in), "cond" (conditional clause), "main".
    kind_from / neg_from: where in the part the sentence-type / negation markers begin
    (0 = whole part, None = no negation in this part); set per item by the player.
    """
    g: Grammar = kind_or_g
    ch: dict = {}
    yaw = pitch = roll = 0.0
    cue = None

    def add(tpl, w):
        for k, v in tpl.items():
            ch[k] = max(ch.get(k, 0.0), v * w)

    asl = getattr(g, "lang", "ko") == "en"
    T = TEMPLATES_ASL if asl else TEMPLATES
    if part == "cond":
        add(T["conditional"], _env(u))
        pitch = -0.12 * _env(u) if asl else 0.0                          # ASL: head tilted back
        if asl and g.negation and neg_from is not None:                  # "if you DON'T ..."
            en = _env_from(u, neg_from)
            add(T["negation"], en)
            yaw += 0.28 * en * math.sin(2 * math.pi * 2.6 * t_abs)
            cue = "shake" if en > 0 else None
        return ch, (yaw, pitch, roll), cue
    e = 1.0 if part == "lead" else _env_from(u, kind_from)
    if part != "lead":
        if g.kind in T:
            add(T[g.kind], e)
        if g.kind == "yn_question":
            pitch += 0.20 * e                       # KSL chin toward the body / ASL head forward
        elif g.kind == "wh_question" and asl:
            pitch += 0.12 * e                       # ASL head tilted forward
        elif g.kind == "propositive" and not asl:
            pitch += 0.30 * e                       # KSL head bowed
        elif g.kind == "declarative" and u > 0.82:
            v = (u - 0.82) / 0.18                   # one small nod at the end
            pitch += 0.22 * math.sin(math.pi * v)
            cue = "nod"
    if g.negation and neg_from is not None:
        en = 1.0 if part == "lead" else _env_from(u, neg_from)
        add(T["negation"], en)
        yaw += 0.28 * en * math.sin(2 * math.pi * 2.6 * t_abs)  # head shake ~2.6 Hz
        if en > 0:
            cue = "shake"
    return ch, (yaw, pitch, roll), cue
