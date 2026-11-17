"""English sentence type -> ASL grammatical non-manual markers (rule-based baseline).

Detects from the STT text:
    wh-question   wh-word at the start (or anywhere with '?')
    yes/no Q      '?' or a leading auxiliary (do, is, can, ...)
    imperative    'please' or a leading base-form verb
    propositive   "let's" (ASL has no dedicated face for it; shown as a statement)
    exclamative   '!' or a leading interjection
    negation      not / n't / never / no / nothing / nobody / none / cannot
    conditional   a leading if / when / unless clause up to its comma
The ASL templates live in grammar.TEMPLATES_ASL; overlay() picks them for lang="en".
"""
from __future__ import annotations

import re

from .grammar import Grammar

WH = {"what", "where", "when", "who", "whom", "whose", "why", "how", "which"}
AUX = {"do", "does", "did", "is", "are", "am", "was", "were", "can", "could", "will", "would", "should",
       "shall", "have", "has", "had", "may", "might", "must", "isn't", "aren't", "don't", "doesn't",
       "didn't", "can't", "won't", "wouldn't", "shouldn't", "haven't", "hasn't", "wasn't", "weren't"}
NEG = {"not", "never", "no", "nothing", "nobody", "none", "cannot", "neither", "nor"}
IMPERATIVE_VERBS = {"go", "come", "sit", "stop", "wait", "send", "tell", "show", "give", "look", "make", "take",
                    "bring", "call", "check", "finish", "start", "open", "close", "read", "write", "ask",
                    "prepare", "remember", "listen", "watch", "turn", "put", "help", "try", "use", "be"}
INTERJ = {"wow", "oh", "whoa", "great", "amazing", "awesome", "oops", "yay", "ouch"}
COND = {"if", "unless", "when"}
LABELS = {"declarative": "statement", "wh_question": "wh-question", "yn_question": "yes/no question",
          "imperative": "command", "propositive": "suggestion", "exclamative": "exclamation"}

WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def classify(text: str) -> Grammar:
    g = Grammar(lang="en", label=LABELS["declarative"])
    t = text.strip()
    if not t:
        return g
    # "how's" / "what's" / "where're" -> how / what / where (contracted be / have / would)
    words = [(re.sub(r"['’](s|re|d|ll|ve)$", "", m.group(0).lower()), m.start()) for m in WORD.finditer(t)]
    if not words:
        return g
    first = words[0][0]
    qmark = t.endswith("?")
    has_wh = any(w in WH for w, _ in words[:3]) or (qmark and any(w in WH for w, _ in words))
    cond_clause = first in COND and "," in t
    lead = words[0][0] if not cond_clause else None
    if cond_clause:  # classify the main clause after the comma
        comma = t.index(",")
        g.cond_end = comma
        g.cues.append(f"conditional: {first}")
        rest = [(w, p) for w, p in words if p > comma]
        lead = rest[0][0] if rest else None
        has_wh = any(w in WH for w, _ in rest[:3]) or (qmark and any(w in WH for w, _ in rest))
    if first in COND and not cond_clause and first != "when":
        g.cond_end = len(t)
    if (qmark or (lead in WH and not cond_clause) or lead in AUX) and lead != "let's":
        if has_wh:
            g.kind = "wh_question"
            g.cues.append("wh-word")
        elif qmark or lead in AUX:
            g.kind = "yn_question"
            g.cues.append("?" if qmark else f"aux '{lead}'")
    elif t.endswith("!") or first in INTERJ:
        g.kind = "exclamative"
    elif lead == "let's" or (lead == "let" and len(words) > 1 and words[1][0] == "us"):
        g.kind = "propositive"
    elif lead == "please" or lead in IMPERATIVE_VERBS:
        g.kind = "imperative"
    neg = [w for w, _ in words if w in NEG or w.endswith("n't")]
    if neg:
        g.negation = True
        g.cues.append("negation: " + ", ".join(neg))
    g.label = LABELS[g.kind] + (" · negation" if g.negation else "") + (" · conditional" if g.cond_end is not None else "")
    return g
