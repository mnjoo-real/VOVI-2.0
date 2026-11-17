"""Per-sign intensity: how big (and how slow/held) each sign is played.

In sign languages degree is shown by modulating the sign itself: HOT made large and
tense = very hot, made small = a little hot. An intensifier word is usually not signed
separately; its meaning moves into the movement of the sign it modifies. Two cues:

text    degree words modify the next sign and are dropped from the sign sequence
        (엄청 덥다 -> HOT x1.35, 조금 덥다 -> HOT x0.7; very / a little / slightly ...)
voice   prosody of each spoken word relative to the rest of the utterance
        (louder, higher, stretched = emphasised; see audio.prosody), plus the loudness
        of the whole utterance relative to the speaker's recent utterances

Final intensity = text x word prosody x utterance level, clipped to [MIN_K, MAX_K];
the player scales movement size by it (keypoints.amplify) and the duration by
1 + STRETCH * (k - 1) (emphasised signs are held a little longer).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .gloss import GlossToken

BIG, SMALL = 1.35, 0.7
MIN_K, MAX_K = 0.6, 1.7
STRETCH = 0.5

# "좀" is left out on purpose: usually politeness ("좀 도와주세요"), not degree
KO_BIG = ["너무너무", "엄청나게", "굉장히", "엄청", "너무", "진짜", "정말", "매우", "아주", "완전", "몹시", "무척",
          "되게", "대단히", "제일", "가장"]
KO_SMALL = ["조금", "약간", "살짝", "다소", "조금씩"]
EN_BIG = ["extremely", "incredibly", "really", "very", "super", "totally", "so", "too", "most"]
EN_SMALL = ["a little bit", "a little", "a bit", "slightly", "kind of", "kinda", "somewhat", "sort of"]


@dataclass
class Cue:
    start: int      # char span of the degree word in the sentence
    end: int
    k: float


def degree_words(text: str, lang: str) -> list[Cue]:
    """Degree words with their char spans (longest match first, no overlaps)."""
    pairs = [(w, BIG) for w in (KO_BIG if lang == "ko" else EN_BIG)] + \
            [(w, SMALL) for w in (KO_SMALL if lang == "ko" else EN_SMALL)]
    low = text.lower()
    taken = [False] * len(text)
    out = []
    for w, k in sorted(pairs, key=lambda p: -len(p[0])):
        pat = re.escape(w) if lang == "ko" else r"\b" + re.escape(w) + r"\b"
        for m in re.finditer(pat, low):
            s, e = m.span()
            if any(taken[s:e]):
                continue
            if lang == "en" and w == "so" and (s == 0 or low[:s].rstrip().endswith(",")):
                continue                     # "So, ..." / ", so we ..." = conjunction
            for i in range(s, e):
                taken[i] = True
            out.append(Cue(s, e, k))
    return sorted(out, key=lambda c: c.start)


def apply(text: str, tokens: list[GlossToken], lang: str,
          word_emph: list[tuple[int, int, float]] | None = None, level_k: float = 1.0) -> list[GlossToken]:
    """Set tok.intensity on every token; drop the degree words' own tokens when they modify
    a following sign. word_emph: (char start, char end, intensity) per spoken word."""
    toks = list(tokens)
    for t in toks:
        t.intensity = 1.0
    cues = degree_words(text, lang)
    in_cue = {id(t) for t in toks for c in cues if c.start <= t.pos < c.end}
    drop: set[int] = set()
    for c in cues:
        own = {id(t) for t in toks if c.start <= t.pos < c.end}
        # the nearest following sign in the *sentence* (tokens may already be reordered,
        # e.g. ASL time-first), skipping other degree words: "really really tired" -> TIRED x2
        after = [t for t in toks if t.pos >= c.end and id(t) not in in_cue and t.kind != "fs"]
        target = min(after, key=lambda t: t.pos) if after else None
        if target is None:                   # "me too", "정말?" - nothing to modify: keep as is
            continue
        target.intensity *= c.k
        drop |= own
    toks = [t for t in toks if id(t) not in drop]
    for t in toks:
        if word_emph:
            k = next((k for s, e, k in word_emph if s <= t.pos < e), 1.0)
            t.intensity *= k
        t.intensity = min(MAX_K, max(MIN_K, t.intensity * level_k))
    return toks


# ------------------------------------------------------------------ face (ASL)
def face(k: float, u: float, lang: str) -> dict[str, float] | None:
    """Intensity face for a sign of intensity k at position u (0..1) inside the sign.

    ASL mouth morphemes for size/degree (Lifeprint, "mouth morphemes"):
        CHA  large / very      - mouth closed, then opens sharply toward the end; tense,
                                 slightly squinted eyes
        OO   small / a little  - rounded, pursed lips through the sign; slight squint
    The morpheme replaces English mouthing on that sign (keys in mouthing.MOUTH_KEYS).
    KSL: no documented equivalent was available here, so KSL keeps movement size only.
    """
    if lang != "en" or abs(k - 1.0) < 0.15:
        return None
    a = min(1.0, abs(k - 1.0) / 0.35)                         # 0..1 strength (x1.35 / x0.65 = full)
    env = min(1.0, u / 0.15, (1.0 - u) / 0.1) if 0 < u < 1 else 0.0   # fade in / out on the sign
    env = max(0.0, env)
    sq = 0.45 * a * env
    out = {"eyeSquintLeft": sq, "eyeSquintRight": sq}
    if k > 1.0:                                              # CHA
        burst = max(0.0, 1.0 - abs(u - 0.78) / 0.2)            # opens at ~60-95 % of the sign
        out.update({"jawOpen": 0.55 * a * burst, "mouthClose": 0.0, "mouthFunnel": 0.0, "mouthPucker": 0.0,
                    "mouthPressLeft": 0.5 * a * env * (1 - burst), "mouthPressRight": 0.5 * a * env * (1 - burst),
                    "mouthStretchLeft": 0.3 * a * burst, "mouthStretchRight": 0.3 * a * burst,
                    "browDownLeft": 0.25 * a * env, "browDownRight": 0.25 * a * env})
    else:                                                    # OO
        out.update({"jawOpen": 0.05 * a * env, "mouthClose": 0.0, "mouthFunnel": 0.6 * a * env,
                    "mouthPucker": 0.8 * a * env, "mouthPressLeft": 0.0, "mouthPressRight": 0.0,
                    "mouthStretchLeft": 0.0, "mouthStretchRight": 0.0})
    return out
