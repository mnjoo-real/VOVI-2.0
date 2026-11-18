"""English sentence -> ASL gloss tokens (rule-based baseline, no model download).

Steps
  1. contractions expanded (don't -> do not, I'm -> I am, ...);
  2. words ASL does not sign are dropped: articles, copula / auxiliary do-be, infinitive 'to',
     'of' (Liddell 2003; Valli & Lucas 2000: ASL has no articles or copula);
  3. light lemmatisation (plural, -ing, -ed, a table of irregular verbs);
  4. ASL order adjustments that are safe without a parser:
       time words first      (time - topic - comment: "TOMORROW MEETING ...")
       wh-sign last          (sentence-final wh is the most common ASL position)
  5. dictionary lookup; capitalised words with no sign are fingerspelled (A-Z clips
     "fs:A" ...), other words become a text card, so nothing is silently dropped.
Tokens keep the character offset of their source word, so the conditional clause
(grammar_en.classify -> cond_end) still lines up.
"""
from __future__ import annotations

import re

from .dictionary import SignDictionary
from .gloss import GlossToken
from .grammar_en import WH

CONTRACTIONS = {"n't": " not", "'re": " are", "'m": " am", "'ll": " will", "'ve": " have", "'d": " would"}
# "let's": ASL marks a suggestion without a LET sign, so it is dropped (grammar_en still sees it)
SPECIAL = {"can't": "can not", "won't": "will not", "cannot": "can not", "let's": ""}
DROP = {"a", "an", "the", "is", "am", "are", "was", "were", "be", "been", "being", "to", "of",
        "do", "does", "did", "'s", "s"}
TIME = {"today", "tomorrow", "yesterday", "now", "later", "tonight", "morning", "afternoon", "evening",
        "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "next", "last",
        "week", "month", "year"}
IRREGULAR = {"going": "go", "went": "go", "gone": "go", "ate": "eat", "eaten": "eat", "had": "have", "has": "have",
             "saw": "see", "seen": "see", "said": "say", "made": "make", "took": "take", "taken": "take",
             "came": "come", "began": "begin", "begun": "begin", "got": "get", "gotten": "get", "gave": "give",
             "given": "give", "knew": "know", "known": "know", "thought": "think", "told": "tell",
             "found": "find", "left": "leave", "felt": "feel", "met": "meet", "sent": "send", "brought": "bring",
             "bought": "buy", "wrote": "write", "written": "write", "read": "read", "people": "person",
             "children": "child", "men": "man", "women": "woman", "us": "we", "me": "i", "him": "he",
             "her": "she", "them": "they", "my": "my", "your": "your"}
# words whose -y is not an adjective suffix (every -> ever, early -> earl, ...)
Y_KEEP = {"every", "early", "only", "very", "body", "story", "party", "carry", "worry", "hurry", "marry",
          "study", "city", "pretty", "really", "ready", "money", "country", "family", "energy", "army"}
SYNONYMS = {"those": "these", "everyone": "all", "everybody": "all", "glad": "happy", "pleased": "happy", "hi": "hello", "hey": "hello", "okay": "ok",
            "wonderful": "great", "awesome": "great", "fantastic": "great", "excellent": "great"}
MONTHS = {"january", "february", "march", "april", "may", "june", "july", "august", "september",
          "october", "november", "december"}
NOT_NAMES = TIME | MONTHS | {"i"}            # capitalised but not fingerspelled as names
TOKEN = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|\d+")


def lemmas(word: str) -> list[str]:
    """Candidate dictionary forms, most specific first."""
    w = word.lower()
    out = [w]
    if w in IRREGULAR:
        out.append(IRREGULAR[w])
    for suf, rep in (("ies", "y"), ("es", ""), ("s", ""), ("ing", ""), ("ing", "e"), ("ed", ""), ("ed", "e"),
                     ("ied", "y")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            stem = w[: -len(suf)] + rep
            out.append(stem)
            if len(stem) > 3 and stem[-1] == stem[-2] and suf in ("ing", "ed"):   # stopped -> stop
                out.append(stem[:-1])
    if w.endswith("y") and w not in Y_KEEP:          # rainy -> rain, sunny -> sun (adjective -y)
        stem = w[:-1]
        if len(stem) > 3 and stem[-1] == stem[-2]:
            out.append(stem[:-1])
        elif len(stem) >= 4:
            out.append(stem)
    if w in SYNONYMS:                                # no ASL Citizen sign: closest sign that exists
        out.append(SYNONYMS[w])
    return list(dict.fromkeys(out))


def display(gloss: str) -> str:
    """'WHAT1' -> 'WHAT': the number only tells ASL Citizen variants apart."""
    return re.sub(r"(?<=[A-Z])\d+$", "", gloss)


def letters(word: str) -> list[str]:
    return [c.upper() for c in word if c.isalpha()]


class GlossTranslatorEn:
    FS_PREFIX = "fs:"

    def __init__(self, dictionary: SignDictionary):
        self.dic = dictionary
        self._point: dict[str, object] | None = None

    def _pointing(self) -> dict:
        """he / she / him / her / it -> IX, this -> IX-HERE (pointing.py), built once from YOU."""
        if self._point is None:
            from .pointing import build
            you = self.dic.lookup_word("you")
            self._point = {w: c for c in (build(you) if you is not None else []) for w in c.words}
        return self._point

    def _words(self, text: str) -> list[tuple[str, int, bool]]:
        """(word, char offset, capitalised mid-sentence) after expanding contractions."""
        out = []
        for i, m in enumerate(TOKEN.finditer(text)):
            raw, pos = m.group(0), m.start()
            low = raw.lower()
            proper = raw[0].isupper() and i > 0 and low not in NOT_NAMES
            if low in SPECIAL:
                parts = SPECIAL[low].split()
            else:
                parts = [low]
                for c, rep in CONTRACTIONS.items():
                    if low.endswith(c) and len(low) > len(c):
                        parts = [low[: -len(c)]] + rep.split()
                        break
                if low.endswith("'s"):
                    parts = [low[:-2]]
            out += [(p, pos, proper) for p in parts]
        return out

    def _sign(self, word: str):
        if word in self._pointing():                  # ASL pronouns are pointing, not words
            return self._point[word]
        for lem in lemmas(word):
            clip = self.dic.lookup_word(lem)
            if clip is not None:
                return clip
        return None

    @staticmethod
    def _dummy_it(text: str, words: list[tuple[str, int, bool]]) -> set[int]:
        """Positions of the 'dummy' it ("It is hot", "It's late", "it seems ..."): clause-initial
        it before a be / seem verb has no referent, and ASL does not sign it."""
        out = set()
        for i, (w, pos, _) in enumerate(words):
            if w != "it":
                continue
            first = i == 0 or text[:pos].rstrip().endswith((",", ".", "!", "?"))
            nxt = words[i + 1][0] if i + 1 < len(words) else ""
            contracted = text[pos:pos + 4].lower() in ("it's", "it’s")
            if first and (contracted or nxt in ("is", "was", "will", "seems", "looks", "be")):
                out.add(pos)
        return out

    def translate(self, text: str) -> list[GlossToken]:
        text = text.strip()
        if not text:
            return []
        words = self._words(text)
        is_q = text.endswith("?") or (words and words[0][0] in WH)
        commas = [m.start() for m in re.finditer(",", text)]
        dummy = self._dummy_it(text, words)
        # reorder inside each comma-separated clause, so an 'if' clause stays in front
        clauses: dict[int, tuple[list, list, list]] = {}
        for w, pos, proper in words:
            if w in DROP or (w == "it" and pos in dummy):
                continue
            time_toks, main, wh_toks = clauses.setdefault(sum(c < pos for c in commas), ([], [], []))
            if w == "not":
                toks = [GlossToken("sign", "NOT", self._sign("not"), w, pos)]
                if toks[0].clip is None:
                    toks = [GlossToken("text", "NOT", None, w, pos)]
            else:
                clip = self._sign(w)
                if clip is not None:
                    toks = [GlossToken("sign", display(clip.gloss), clip, w, pos)]
                elif proper:
                    toks = [GlossToken("fs", c, self.dic.clips.get(self.FS_PREFIX + c), w, pos) for c in letters(w)]
                else:
                    toks = [GlossToken("text", w.upper(), None, w, pos)]
            if w in TIME:
                time_toks += toks
            elif w in WH and is_q:
                wh_toks += toks
            else:
                main += toks
        out: list[GlossToken] = []
        for k in sorted(clauses):
            t_, m_, w_ = clauses[k]
            out += t_ + m_ + w_
        return out
