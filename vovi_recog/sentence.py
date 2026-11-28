"""Recognised signs -> a spoken-language sentence (SLT: Rearranging Sentence -> Text).

    sb = SentenceBuilder("KSL")
    text = sb.add("나", t)            # every recognised sign; returns the sentence so far
    text = sb.add("회사", t)          # "저 회사"
    text = sb.add("가다", t)          # "저는 회사에 가요."
    done = sb.poll(now)              # the finished sentence once no sign came for END_S

The recogniser (live.py) reads one isolated sign at a time, so a signed sentence arrives as a
gloss sequence in KSL order. Each new sign rebuilds the whole sentence (a few ms), so the text
on the hearing person's display is never more than one sign behind; a pause of END_S closes the
sentence and the next sign starts a new one.

KSL -> Korean, rule-based (『한국수어 문법』 2021, the same rules grammar.py uses the other way):
  order     time words first; greetings / 네 / 아니요 in front of the rest
            negation after the predicate (가다 안 / 가다 아니다)  -> 안 가요
            wh-sign at the end after a predicate (가다 언제)     -> 언제 가요?
            완료 / 끝 after a predicate (먹다 끝)                 -> past: 먹었어요
  surface   polite 해요체 for the last predicate (Kiwi joins stem + ending), -고 for earlier ones;
            particles from the predicate: place + 가다/오다 -> 에, noun before a transitive
            verb -> 을/를, before an intransitive one / 있다 / 없다 -> 이/가, the first of
            several nouns -> 은/는; no predicate -> copula (이름 무엇 -> 이름이 뭐예요?)
            나 -> 저 (polite speech).
Yes/no questions are marked on the face in KSL, which the recogniser does not read, so they
come out as statements. ASL -> English: wh-sign moved to the front, words joined (a baseline).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

END_S = 2.0          # no new sign for this long closes the sentence

GREETINGS = ["안녕하세요", "안녕", "감사합니다", "미안합니다", "네", "아니요"]
TIME = {"오늘", "내일", "어제", "지금", "다음", "주", "월요일", "화요일", "수요일", "목요일", "금요일", "토요일",
        "일요일", "아침", "저녁", "오전", "오후", "나중", "다음 주", "이번", "작년", "내년"}
NEG = {"안", "못"}
NEG_PRED = {"아니다"}            # after a verb it negates the verb (가다 아니다 = 안 가요)
PAST = {"끝", "완료"}             # after a predicate: completed action
WH = {"어디", "언제", "무엇", "뭐", "왜", "누구", "어떻게", "얼마", "몇"}
WH_ADV = {"언제", "왜", "어떻게", "얼마"}   # never take a particle
HADA = {"준비", "시작", "이해", "질문", "말씀", "공부", "운동", "연락", "확인", "결정", "발표", "보고",
        "부탁", "사랑", "생각", "걱정", "약속", "출발", "도착"}  # noun + 하다 when it is the predicate
PRONOUN = {"나", "너", "저", "우리", "당신", "그", "그녀"}   # subject: always the topic (은/는)
WH_SUBJ = {"무엇", "뭐", "누구"}   # 이름이 뭐예요? / 저 사람이 누구예요?  (어디 / 언제: 회의는 어디예요?)
WH_ALONE = {"왜": "왜요?", "어떻게": "어떻게요?", "언제": "언제요?", "어디": "어디요?", "무엇": "뭐예요?",
            "뭐": "뭐예요?", "누구": "누구예요?", "얼마": "얼마예요?", "몇": "몇 개예요?"}
MOTION = {"가다", "오다", "다니다", "돌아가다", "출발하다", "도착하다"}
TRANSITIVE = {"먹다", "하다", "알다", "모르다", "기다리다", "도와주다", "보다", "말하다", "만나다", "주다", "받다",
              "사다", "마시다", "읽다", "쓰다", "배우다", "가르치다", "찾다", "좋아하다", "싫어하다", "끝내다",
              "준비하다", "시작하다", "이해하다", "확인하다", "공부하다", "부탁하다", "사랑하다", "질문하다"}
POLITE = {"나": "저", "내": "제", "너": "당신"}
POSSESSIVE = {"나": "제", "너": "당신", "우리": "우리"}   # pronoun right before a noun


def _batchim(word: str) -> bool:
    c = word[-1]
    return "가" <= c <= "힣" and (ord(c) - 0xAC00) % 28 != 0


def _p(word: str, with_b: str, without: str) -> str:
    return word + (with_b if _batchim(word) else without)


_kiwi = None


def _k():
    global _kiwi
    if _kiwi is None:
        from kiwipiepy import Kiwi
        _kiwi = Kiwi()
    return _kiwi


@dataclass
class Tok:
    word: str
    kind: str            # greet | time | neg | wh | pred | noun | adv
    neg: bool = False
    past: bool = False
    neg_word: str = "안"      # 안 (will not) / 못 (cannot)


def _kind(g: str) -> str:
    if g in GREETINGS:
        return "greet"
    if g in NEG:
        return "neg"
    if g in WH:
        return "wh"
    if g in TIME:
        return "time"
    if g.endswith("다") and len(g) >= 2:
        toks = _k().tokenize(g)
        if toks and toks[0].tag.split("-")[0] in ("VV", "VA", "VX", "VCN", "XR") or (
                len(toks) > 1 and toks[-2].tag in ("XSV", "XSA")):
            return "pred"
    toks = _k().tokenize(g)
    if len(toks) == 1 and toks[0].tag in ("MAG", "MAJ"):
        return "adv"
    return "noun"


# ------------------------------------------------------------------ Korean
def rearrange_ksl(glosses: list[str]) -> list[Tok]:
    """KSL gloss order -> Korean word order (still lemmas, no endings)."""
    gs = [g for n, g in enumerate(glosses) if n == 0 or g != glosses[n - 1]]   # a sign read twice
    toks = [Tok(g, _kind(g)) for g in gs]
    out: list[Tok] = []
    toks = [t for t in toks if t.word.strip("?")]
    for t in toks:
        last = out[-1] if out else None
        if last is not None and last.kind == "noun" and last.word in HADA and (
                t.kind == "neg" or t.word in NEG_PRED or t.word in PAST or t.kind == "wh"):
            last.word, last.kind = last.word + "하다", "pred"                    # 준비 안 -> 준비 안 하다
        prev = next((o for o in reversed(out) if o.kind == "pred"), None)
        if t.kind == "neg" and last is not None and last.kind == "pred":          # 가다 안 -> 안 가다
            last.neg, last.neg_word = True, t.word
            continue
        if t.word in NEG_PRED and last is not None and last.kind == "pred":       # 가다 아니다 -> 안 가다
            last.neg = True
            continue
        if t.word in PAST and prev is not None and last is prev:                  # 먹다 끝 -> 먹었다
            prev.past = True
            continue
        if t.kind == "neg":                                                       # 안 가다 (Korean order already)
            out.append(t)
            continue
        out.append(t)
    # a preceding 안 / 못 (Korean order) attaches to the next predicate
    res: list[Tok] = []
    pend_neg = None
    for t in out:
        if t.kind == "neg":
            pend_neg = t.word
            continue
        if pend_neg and t.kind == "pred":
            t.neg, t.neg_word, pend_neg = True, pend_neg, None
        res.append(t)
    # wh-sign at the end after a predicate -> before the predicate
    if len(res) >= 2 and res[-1].kind == "wh" and res[-2].kind == "pred":
        res.insert(len(res) - 2, res.pop())
    greet = [t for t in res if t.kind == "greet"]
    tm = [t for t in res if t.kind == "time"]
    rest = [t for t in res if t.kind not in ("greet", "time")]
    return greet + tm + rest


def _conj(lemma: str, ending: str, past: bool) -> str:
    """Kiwi joins stem + ending with the right vowel harmony / contraction (가+어요 -> 가요)."""
    toks = _k().tokenize(lemma)
    if not toks:
        return lemma
    if toks[-1].tag.startswith("E") and toks[-1].form == "다":
        toks = toks[:-1]
    morphs = [(t.form, t.tag.split("-")[0]) for t in toks]
    if past:
        morphs.append(("었", "EP"))
    morphs.append((ending, "EF" if ending in ("어요",) else "EC"))
    try:
        return _k().join(morphs)
    except Exception:  # noqa: BLE001  unknown tag combination: plain lemma
        return lemma


def _pred_lemma(t: Tok) -> str:
    return t.word + "하다" if t.kind == "noun" and t.word in HADA else t.word


def to_korean(toks: list[Tok], question: bool | None = None, final: bool = True) -> str:
    if not toks:
        return ""
    greet = [t.word for t in toks if t.kind == "greet"]
    body = [t for t in toks if t.kind != "greet"]
    q = question if question is not None else any(t.kind == "wh" for t in body)
    parts = []
    if greet:
        parts.append(". ".join(greet) + ("." if body else ""))
    if not body:
        return (" ".join(parts) + ("" if parts and parts[-1].endswith(".") else ".")).strip()
    # the predicate: last pred, else a 하다-noun at the very end, else none (copula)
    pi = max((n for n, t in enumerate(body) if t.kind == "pred"), default=None)
    if pi is None and body[-1].kind == "noun" and body[-1].word in HADA and len(body) > 1:
        body[-1] = Tok(body[-1].word + "하다", "pred", body[-1].neg, body[-1].past)
        pi = len(body) - 1
    past = any(t.past for t in body) or any(t.word == "어제" for t in body)
    words: list[str] = []
    if pi is None and not final and body[-1].kind != "wh":   # still signing, no predicate yet: words so far
        ws = [POLITE.get(t.word, t.word) if t.kind == "noun" else t.word for t in body]
        return " ".join(parts + [" ".join(ws) + " …"])
    if pi is None:                                        # no predicate: A (은/는) B (이에요/예요)
        ns = [POLITE.get(t.word, t.word) if t.kind not in ("time", "adv") else t.word for t in body]
        last = body[-1]
        pred = "뭐" if last.word == "무엇" else ns[-1]
        cop = (pred + ("이었어요" if _batchim(pred) else "였어요")) if past else _p(pred, "이에요", "예요")
        if last.neg:
            cop = _p(pred, "이", "가") + " 아니에요"
        front = body[:-1]
        if not front and last.kind == "wh":
            return " ".join(parts + [WH_ALONE.get(last.word, last.word + "?")])
        nouns = [n for n, t in enumerate(front) if t.kind == "noun"]
        words = list(ns[:-1])
        for n in nouns:
            t = front[n]
            if n + 1 < len(front) and t.word in POSSESSIVE and front[n + 1].kind == "noun":
                words[n] = POSSESSIVE[t.word]                                     # 너 이름 -> 당신 이름
        if nouns:
            k = nouns[-1]
            if last.kind == "wh" and last.word in WH_SUBJ:                       # 이름이 뭐예요?
                words[k] = _p(words[k], "이", "가")
            elif not (k > 0 and words[k - 1] in POSSESSIVE.values() and front[k - 1].word in POSSESSIVE):
                words[k] = _p(words[k], "은", "는")                              # 회의는 어디예요? / 저는 이민주예요
            else:
                words[k] = _p(words[k], "은", "는")
        words.append(cop)
        return " ".join(parts + [" ".join(words) + ("?" if q else ".")])
    pred = body[pi]
    lemma = _pred_lemma(pred)
    before, after = body[:pi], body[pi + 1:]
    # particles for the nouns before the predicate
    marks: dict[int, str] = {}
    first_pron = next((n for n, t in enumerate(before) if t.word in PRONOUN), None)
    if first_pron is not None:                       # the first pronoun is the subject / topic
        marks[first_pron] = "topic"
    cand = [n for n, t in enumerate(before) if t.kind in ("noun", "wh") and t.word not in WH_ADV
            and n != first_pron]
    if cand:
        k = cand[-1]
        w = before[k].word
        if lemma in MOTION:
            if before[k].kind == "noun" or w in ("어디",):
                marks[k] = "에"
        elif lemma in TRANSITIVE:
            marks[k] = "obj"
        else:
            marks[k] = "subj"
        if cand[0] != k and not any(m == "topic" for m in marks.values()):
            marks[cand[0]] = "topic"
    for n, t in enumerate(before):
        if t.kind == "pred":                                       # an earlier predicate: -고
            w = (t.neg_word + " " if t.neg else "") + _conj(_pred_lemma(t), "고", False)
        else:
            w = POLITE.get(t.word, t.word) if t.kind == "noun" else t.word
            if w == "무엇" and marks.get(n) == "obj":
                w = "뭘"
            else:
                m = marks.get(n)
                if m == "에":
                    w += "에"
                elif m == "obj":
                    w = _p(w, "을", "를")
                elif m == "subj":
                    w = _p(w, "이", "가")
                elif m == "topic":
                    w = _p(w, "은", "는")
        words.append(w)
    v = _conj(lemma, "어요", past)
    if pred.neg:
        if lemma.endswith("하다") and lemma[:-2] in HADA:            # 준비 안 해요
            v = lemma[:-2] + f" {pred.neg_word} " + _conj("하다", "어요", past)
        else:
            v = pred.neg_word + " " + v
    words.append(v)
    words += [t.word for t in after]
    return " ".join(parts + [" ".join(words) + ("?" if q else ".")])


# ------------------------------------------------------------------ English
WH_EN = {"WHAT", "WHERE", "WHEN", "WHY", "WHO", "HOW", "WHICH"}


EN_WORD = {"THANKYOU": "thank you"}


def to_english(glosses: list[str]) -> str:
    # ASL Citizen variant numbers (LUNCH1, WHAT1, HOW1) are not words
    glosses = [g.split("|")[0].strip().rstrip("0123456789") or g for g in glosses]
    glosses = [EN_WORD.get(g.upper(), g) for g in glosses]
    gs = [g for n, g in enumerate(glosses) if n == 0 or g != glosses[n - 1]]
    if not gs:
        return ""
    words = [g.split("|")[0].strip().lower().replace("_", " ") for g in gs]
    q = gs[-1].upper() in WH_EN or any(g.upper() in WH_EN for g in gs)
    if gs[-1].upper() in WH_EN and len(gs) > 1:                    # ASL wh-final -> English wh-first
        words.insert(0, words.pop())
    words = ["I" if w in ("i", "me") else w for w in words]
    s = " ".join(words)
    return s[0].upper() + s[1:] + ("?" if q else ".")


def translate(glosses: list[str], lang: str = "KSL", final: bool = True) -> str:
    """final=False: the signer may still go on (no predicate yet -> the words so far + ' …')."""
    if lang.upper().startswith("KSL") or lang.lower() == "ko":
        return to_korean(rearrange_ksl(glosses), final=final)
    return to_english(glosses)


@dataclass
class SentenceBuilder:
    lang: str = "KSL"
    end_s: float = END_S
    glosses: list[str] = field(default_factory=list)
    t_last: float = -1e9
    text: str = ""
    ms: float = 0.0                  # time the last rebuild took

    def add(self, gloss: str, t: float | None = None) -> str:
        t = time.monotonic() if t is None else t
        if self.glosses and t - self.t_last >= self.end_s:
            self.glosses = []
        self.glosses.append(gloss.rstrip("?"))
        self.t_last = t
        a = time.perf_counter()
        self.text = translate(self.glosses, self.lang, final=False)
        self.ms = 1000 * (time.perf_counter() - a)
        return self.text

    def poll(self, now: float | None = None) -> str | None:
        """The finished sentence once (when END_S passed since the last sign), else None."""
        now = time.monotonic() if now is None else now
        if self.glosses and now - self.t_last >= self.end_s:
            done, self.glosses = translate(self.glosses, self.lang, final=True), []
            self.text = done
            return done
        return None

    @property
    def open(self) -> bool:
        return bool(self.glosses)
