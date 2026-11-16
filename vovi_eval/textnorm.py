"""Text normalisation and error rates for Korean STT.

CER is the primary metric: Korean word spacing is inconsistent across engines
(zipformer outputs no spaces, SenseVoice inserts extra ones), so spaces are
removed before computing CER. WER on spaced text is reported for reference only.

Known limitation: numbers. References may spell numbers in Hangul ("이천 년")
while an engine writes digits ("2000년"), which counts as errors. Utterances whose
reference or hypothesis contain digits are flagged (`has_digit`) so results can be
reported with and without them.
"""
from __future__ import annotations

import re
import unicodedata

import jiwer

_PUNCT = re.compile(r"[^\w\s]|_", re.UNICODE)
_SPACE = re.compile(r"\s+")
_DIGIT = re.compile(r"\d")


def normalize(text: str) -> str:
    """NFC, lowercase, drop punctuation/symbols, collapse whitespace."""
    t = unicodedata.normalize("NFC", text or "").lower()
    t = _PUNCT.sub(" ", t)
    return _SPACE.sub(" ", t).strip()


def no_space(text: str) -> str:
    return normalize(text).replace(" ", "")


def has_digit(*texts: str) -> bool:
    return any(_DIGIT.search(t or "") for t in texts)


def char_errors(ref: str, hyp: str) -> tuple[int, int]:
    """(edit distance in characters, reference length) after removing spaces."""
    r, h = no_space(ref), no_space(hyp)
    if not r:
        return len(h), 0
    out = jiwer.process_characters(r, h)
    return out.substitutions + out.deletions + out.insertions, len(r)


def word_errors(ref: str, hyp: str) -> tuple[int, int]:
    r, h = normalize(ref), normalize(hyp)
    if not r:
        return len(h.split()), 0
    out = jiwer.process_words(r, h if h else "")
    return out.substitutions + out.deletions + out.insertions, len(r.split())
