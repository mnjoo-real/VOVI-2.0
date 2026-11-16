"""Mouthing (입모양): the Korean word's mouth shape played over its sign.

Why: Deaf users name missing or unsynchronised mouthing as one of the most disturbing
avatar faults (Kipp et al., ASSETS 2011, N=317), and adding mouthing raised avatar
comprehension and naturalness (Lacerda et al., 2023). KSL signers mouth the Korean
word with many signs, and mouthing separates signs that share the same hands.

Model: one viseme per syllable, from the vowel (jaw opening / rounding / spreading);
a bilabial initial (ㅁ ㅂ ㅃ ㅍ) closes the lips at the start of the syllable, a
bilabial final (ㅁ ㅂ) at its end. The syllables are spread over the first 80 % of
the sign (mouthing usually ends before the hands do). This is a deliberately small
inventory: only the contrasts that stay visible at HUD size (open / round / spread /
closed).
"""
from __future__ import annotations

import math
import re

CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
JONG = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ",
        "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]
BILABIAL_ONSET = set("ㅁㅂㅃㅍ")
BILABIAL_CODA = {"ㅁ", "ㅂ", "ㅄ", "ㄻ", "ㄼ", "ㄿ"}

OPEN = {"jawOpen": 0.55}
MID = {"jawOpen": 0.35, "mouthFunnel": 0.2}
ROUND = {"mouthFunnel": 0.7, "jawOpen": 0.15}
NARROW = {"mouthPucker": 0.8}
SPREAD = {"mouthStretchLeft": 0.55, "mouthStretchRight": 0.55}
FRONT = {"jawOpen": 0.3, "mouthStretchLeft": 0.35, "mouthStretchRight": 0.35}

VOWEL = {
    "ㅏ": OPEN, "ㅑ": OPEN, "ㅘ": OPEN,
    "ㅓ": MID, "ㅕ": MID, "ㅝ": MID,
    "ㅗ": ROUND, "ㅛ": ROUND,
    "ㅜ": NARROW, "ㅠ": NARROW,
    "ㅡ": SPREAD, "ㅣ": SPREAD, "ㅟ": SPREAD, "ㅢ": SPREAD,
    "ㅐ": FRONT, "ㅔ": FRONT, "ㅒ": FRONT, "ㅖ": FRONT, "ㅙ": FRONT, "ㅞ": FRONT, "ㅚ": FRONT,
}
# every mouth channel mouthing may set; while mouthing they replace the clip's own values
MOUTH_KEYS = ("jawOpen", "mouthFunnel", "mouthPucker", "mouthStretchLeft", "mouthStretchRight",
              "mouthClose", "mouthPressLeft", "mouthPressRight")
SPAN = 0.8


def syllables(word: str) -> list[tuple[bool, dict, bool]]:
    """[(closed onset, vowel shape, closed coda)] for each Hangul syllable."""
    out = []
    for ch in word:
        code = ord(ch) - 0xAC00
        if not 0 <= code < 11172:
            continue
        cho, rest = divmod(code, 21 * 28)
        jung, jong = divmod(rest, 28)
        out.append((CHO[cho] in BILABIAL_ONSET, VOWEL[JUNG[jung]], JONG[jong] in BILABIAL_CODA))
    return out


# English (ASL mouthing of the English word): spelling-based vowel groups. ASL uses
# English mouthing mostly with nouns and fingerspelled loans; the same four visible
# contrasts are kept.
EN_VOWEL = [("oo", NARROW), ("ew", NARROW), ("ue", NARROW), ("ou", ROUND), ("ow", ROUND), ("oa", ROUND),
            ("aw", ROUND), ("au", ROUND), ("oi", ROUND), ("oy", ROUND), ("ee", SPREAD), ("ea", SPREAD),
            ("ie", SPREAD), ("ei", SPREAD), ("ey", SPREAD), ("ai", FRONT), ("ay", FRONT),
            ("a", OPEN), ("e", FRONT), ("i", SPREAD), ("y", SPREAD), ("o", ROUND), ("u", MID)]


def syllables_en(word: str) -> list[tuple[bool, dict, bool]]:
    w = re.sub(r"[^a-z]", "", word.lower())
    if len(w) > 3 and w.endswith("e") and w[-2] not in "aeiouy":   # silent final e: "make", "time"
        w = w[:-1]
    parts = re.findall(r"[^aeiouy]*[aeiouy]+(?:[^aeiouy]+$)?", w)
    out = []
    for p in parts:
        m = re.match(r"([^aeiouy]*)([aeiouy]+)([^aeiouy]*)", p)
        onset, vow, coda = m.groups()
        shape = next((sh for k, sh in EN_VOWEL if vow.startswith(k)), MID)
        out.append((bool(onset) and onset[-1] in "mbp", shape, bool(coda) and coda[0] in "mbp"))
    return out


def channels(word: str, u: float, lang: str = "ko") -> dict | None:
    """Mouth channels at progress u (0..1) through the sign; None = no mouthing now."""
    syl = syllables_en(word) if lang == "en" else syllables(word)
    if not syl or u >= SPAN or u < 0:
        return None
    x = u / SPAN * len(syl)
    i = min(int(x), len(syl) - 1)
    p = x - i                                   # progress inside this syllable
    onset, shape, coda = syl[i]
    closed = {"mouthPressLeft": 0.5, "mouthPressRight": 0.5}
    if (onset and p < 0.3) or (coda and p > 0.75):
        return closed
    a = 0.3 if onset else 0.0
    b = 0.75 if coda else 1.0
    w = math.sin(math.pi * min(max((p - a) / (b - a), 0.0), 1.0)) ** 0.5   # quick rise, hold, release
    return {k: v * w for k, v in shape.items()}
