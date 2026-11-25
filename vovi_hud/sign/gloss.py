"""Korean sentence -> sequence of sign tokens.

Baseline (dictionary-based) translator:
  1. phrase triggers (e.g. "안녕하세요") are matched on the raw text first;
  2. the rest is analysed morphologically (kiwipiepy, if installed) and each
     content lemma is looked up in the sign dictionary;
  3. (off by default: fingerspell=True) nouns with no sign (proper, common, foreign) are
     fingerspelled (지문자) when short (FS_MAX_SYLLABLES): KSL spells names and new words, and a
     long misheard word would become seconds of meaningless handshapes;
  4. other content words (and long unknown nouns) with no sign become a short text card, so information
     is never silently dropped (hybrid sign + caption output).

KSL grammar (word order, classifiers, spatial reference) is NOT modelled here;
this module is the baseline that a learned text->gloss model will replace.
"""
from __future__ import annotations

from dataclasses import dataclass

from .dictionary import SignClip, SignDictionary

try:
    from kiwipiepy import Kiwi  # type: ignore
except ImportError:  # pragma: no cover
    Kiwi = None

CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
JONG = ["", "ㄱ", "ㄲ", "ㄱㅅ", "ㄴ", "ㄴㅈ", "ㄴㅎ", "ㄷ", "ㄹ", "ㄹㄱ", "ㄹㅁ", "ㄹㅂ", "ㄹㅅ",
        "ㄹㅌ", "ㄹㅍ", "ㄹㅎ", "ㅁ", "ㅂ", "ㅂㅅ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]
# compound vowels spelled as a sequence of two handshapes
VOWEL_SPLIT = {"ㅘ": "ㅗㅏ", "ㅙ": "ㅗㅐ", "ㅝ": "ㅜㅓ", "ㅞ": "ㅜㅔ"}

CONTENT_TAGS = {"NNG", "NNP", "NP", "NR", "VV", "VA", "MAG", "IC", "XR", "SL", "SN", "MM"}
FINGERSPELL_TAGS = {"NNP", "SL"}
# every jamo to_jamo() can output for Hangul = the 지문자 clips to record (record_sign --fingerspelling):
# 14 basic + 5 double consonants (final clusters are split), 17 vowels (ㅘ ㅙ ㅝ ㅞ are split)
FS_JAMO = list("ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ" "ㄲㄸㅃㅆㅉ" "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅚㅛㅜㅟㅠㅡㅢㅣ")
FS_MAX_SYLLABLES = 3        # longer unknown nouns get a text card instead (Hangul syllables)
FS_MAX_LETTERS = 4          # ... or Latin letters / digits (USB, KTX)
# Words with no clip of their own that KSL signs with another dictionary sign (same hand
# movement, the Korean mouthing tells them apart). Only tried when the word itself is missing,
# so a recorded clip always wins. Keep this to real shared signs, not loose synonyms.
SYNONYMS = {
    "끝나다": "끝", "끝내다": "끝", "마치다": "끝",
    "질문": "묻다", "질문하다": "묻다", "물어보다": "묻다",
    "말씀": "말하다", "말씀하다": "말하다", "이야기하다": "말하다",
    "얘기": "이야기", "얘기하다": "말하다",
    "식사": "밥",
}


# endings that have a clip of their own (-ㅂ니다/-습니다) but are not signed after every verb
NO_PHRASE = {"습니다", "ㅂ니다"}
# words the morphological analyser splits wrongly (수어 -> 수/NNB + 어/NNG)
USER_NOUNS = ["수어", "수화", "지문자"]

# auxiliary verbs that carry meaning and have a sign (먹고 싶다 -> [먹다] [싶다]); other VX (주다 in
# -어 주세요, 보다 in -어 보다) are grammar here and stay unsigned
AUX_SIGNED = {"싶"}

# no text card for these when they have no sign: politeness 좀 ("좀 도와주세요"), not content
NO_CARD = {"좀", "제발"}


def fs_short(word: str) -> bool:
    """Short enough to fingerspell: <= FS_MAX_SYLLABLES Hangul syllables, <= FS_MAX_LETTERS others."""
    hangul = sum(1 for ch in word if 0xAC00 <= ord(ch) < 0xAC00 + 11172)
    other = sum(1 for ch in word if ch.isalnum()) - hangul
    return 0 < hangul + other and hangul <= FS_MAX_SYLLABLES and other <= FS_MAX_LETTERS


def to_jamo(text: str) -> list[str]:
    out: list[str] = []
    for ch in text:
        code = ord(ch) - 0xAC00
        if 0 <= code < 11172:
            cho, rest = divmod(code, 21 * 28)
            jung, jong = divmod(rest, 28)
            out.append(CHO[cho])
            out.extend(VOWEL_SPLIT.get(JUNG[jung], JUNG[jung]))
            out.extend(JONG[jong])
        elif "ㄱ" <= ch <= "ㅣ":
            out.append(ch)
        elif ch.isalnum():
            out.append(ch.upper())
    return out


@dataclass
class GlossToken:
    kind: str          # "sign" | "fs" (fingerspelled letter) | "text" (no sign, show caption card)
    label: str         # gloss / jamo / word
    clip: SignClip | None = None
    source: str = ""   # surface text this token came from
    pos: int = 0       # character offset in the sentence (for clause-level grammar)
    intensity: float = 1.0   # movement size / hold (intensity.py: degree words + voice emphasis)


class GlossTranslator:
    def __init__(self, dictionary: SignDictionary, fingerspell: bool = False):
        self.dic = dictionary
        self.fs = fingerspell          # False: every word with no sign is a text card (no 지문자 clips yet)
        self.kiwi = Kiwi() if Kiwi is not None else None
        if self.kiwi is not None:
            for w in USER_NOUNS:
                self.kiwi.add_user_word(w, "NNG")
        self._pos = 0

    # ---------------------------------------------------------------- helpers
    def _fingerspell(self, word: str) -> list[GlossToken]:
        toks = []
        for j in to_jamo(word):
            clip = self.dic.clips.get(f"지문자:{j}")
            toks.append(GlossToken("fs", j, clip, word, self._pos))
        return toks

    def _phrase_spans(self, text: str) -> list[tuple[int, int, str]]:
        """Multi-syllable triggers matched on raw text (longest first, no overlap)."""
        spans: list[tuple[int, int, str]] = []
        taken = [False] * len(text)
        key = (id(self.dic.word_index), len(self.dic.word_index))      # re-sort only when words are added
        if getattr(self, "_phrases_key", None) != key:
            self._phrases = sorted((w for w in self.dic.word_index if len(w) >= 3 and w not in NO_PHRASE),
                                   key=len, reverse=True)
            self._phrases_key = key
        for w in self._phrases:
            start = text.find(w)
            while start != -1:
                end = start + len(w)
                if not any(taken[start:end]):
                    spans.append((start, end, w))
                    for i in range(start, end):
                        taken[i] = True
                start = text.find(w, end)
        return sorted(spans)

    # ------------------------------------------------------------------- main
    def translate(self, text: str) -> list[GlossToken]:
        text = text.strip()
        if not text:
            return []
        spans = self._phrase_spans(text)
        items: list[tuple[int, GlossToken | list[GlossToken]]] = []
        for s, e, w in spans:
            g = self.dic.word_index[w]
            items.append((s, GlossToken("sign", g, self.dic.clips[g], w, s)))

        def covered(pos: int) -> bool:
            return any(s <= pos < e for s, e, _ in spans)

        if self.kiwi is not None:
            toks = self.kiwi.tokenize(text)
            for i, t in enumerate(toks):
                tag = t.tag.split("-")[0]          # VA-I / VV-R: irregular 덥다, 돕다, 묻다 -> VA / VV
                if tag == "VX" and t.form in AUX_SIGNED:
                    tag = "VV"
                if covered(t.start) or tag not in CONTENT_TAGS:
                    continue
                lemma = t.form + "다" if tag in ("VV", "VA") else t.form
                # noun / root + 하다 (말하다, 대단하다): the verb's own sign wins over the noun's (말 = language)
                nxt = toks[i + 1] if i + 1 < len(toks) else None
                if nxt is not None and nxt.tag in ("XSV", "XSA") and nxt.form == "하" and tag in ("NNG", "XR") \
                        and self.dic.lookup_word(t.form + "하다") is not None:
                    lemma = t.form + "하다"
                clip = (self.dic.lookup_word(lemma) or (self.dic.lookup_word(t.form) if lemma != t.form + "하다" else None)
                        or self.dic.lookup_word(SYNONYMS.get(lemma, SYNONYMS.get(t.form, ""))))
                if clip is not None:   # label with the word said when the clip lists it ([정말], not [사실])
                    label = lemma if lemma in clip.words else t.form if t.form in clip.words else clip.gloss
                    items.append((t.start, GlossToken("sign", label, clip, t.form, t.start)))
                elif self.fs and tag in FINGERSPELL_TAGS | {"NNG"} and fs_short(t.form):
                    self._pos = t.start
                    items.append((t.start, self._fingerspell(t.form)))
                elif tag in ("NNG", "NNP", "SL", "NR", "SN", "XR", "NP", "VV", "VA", "MAG", "MM") and t.form not in NO_CARD:
                    # no sign: a text card, so the word is never silently dropped (verbs as lemma: 치우다)
                    items.append((t.start, GlossToken("text", lemma, None, t.form, t.start)))
        else:  # fallback: longest dictionary prefix of each eojeol
            pos = 0
            for word in text.split():
                start = text.find(word, pos)
                pos = start + len(word)
                if covered(start):
                    continue
                for n in range(len(word), 0, -1):
                    clip = self.dic.lookup_word(word[:n])
                    if clip is not None:
                        items.append((start, GlossToken("sign", clip.gloss, clip, word, start)))
                        break
                else:
                    items.append((start, GlossToken("text", word, None, word, start)))

        out: list[GlossToken] = []
        for _, tok in sorted(items, key=lambda x: x[0]):
            out.extend(tok if isinstance(tok, list) else [tok])
        return out
