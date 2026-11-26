"""How much of what people say can the avatar actually sign?  (gloss & grammar mapping coverage)

    python -m vovi_eval.gloss_coverage            # -> results/gloss_coverage/

The SLP pipeline turns each sentence into tokens (vovi_hud/sign/gloss.py, gloss_en.py), exactly as
the app does (same dictionaries, same translator settings):
    sign   a dictionary clip (incl. synonyms that share a sign, ASL pointing for he/she/it)
    fs     fingerspelled letters (English proper names; Korean 지문자 is off in the app)
    text   no sign: the word is shown as a caption card instead
Words the sign language does not sign (particles, endings, articles, copula) are not counted.

Metrics per sentence set
    token_cov     sign tokens / content tokens (= what the avatar signs rather than captions)
    signable_cov  (sign + fs) / content tokens
    type_cov      the same over distinct words
    full_sent     share of sentences with no caption card at all
Sets
    conv_ko / conv_en   60 everyday sentences in 6 scenarios (vovi_eval/sentences/, written for this eval)
    zeroth, fleurs, fleurs_en, librispeech   the STT eval transcripts (read news / audiobook speech: hard case)
"""
from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "gloss_coverage"
SENT = Path(__file__).resolve().parent / "sentences"


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    z, p = 1.96, k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def load_tsv(path: Path) -> list[tuple[str, str]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            scen, text = line.split("\t", 1)
            rows.append((scen, text))
    return rows


def load_manifest(name: str, lower: bool = False) -> list[tuple[str, str]]:
    p = ROOT / "data" / "eval" / name / "manifest.jsonl"
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        t = json.loads(line)["text"]
        out.append((name, t.lower() if lower else t))   # LibriSpeech is ALL CAPS: would all be "names"
    return out


def translators():
    from vovi_hud.lang import get
    tr = {}
    for code in ("ko", "en"):
        L = get(code)
        from vovi_hud.sign.dictionary import SignDictionary
        dic = SignDictionary(L.sign_dir).load()
        tr[code] = (L.make_translator(dic), dic)
    return tr


def evaluate(name, lang, rows, tr):
    t, dic = tr[lang]
    kinds = Counter()
    per_scen = defaultdict(Counter)
    words = {}            # surface word -> covered?
    missing = Counter()
    full = 0
    n_sign_per_sent = []
    for scen, text in rows:
        toks = t.translate(text)
        # one count per source word (a fingerspelled word = several fs tokens)
        seen = {}
        for tok in toks:
            key = (tok.pos, tok.source)
            seen.setdefault(key, tok.kind)
        c = Counter(seen.values())
        kinds.update(c)
        per_scen[scen].update(c)
        if c["text"] == 0:
            full += 1
        n_sign_per_sent.append(c["sign"])
        for (pos, src), k in seen.items():
            w = src.lower()
            words[w] = words.get(w, False) or k == "sign"
            if k == "text":
                missing[w] += 1
    n = sum(kinds.values())
    lo, hi = wilson(kinds["sign"], n)
    row = {
        "set": name, "lang": lang, "dict_signs": len(dic.clips), "sentences": len(rows), "content_tokens": n,
        "token_cov": round(kinds["sign"] / n, 4) if n else 0, "token_cov_ci95": f"{lo:.3f}-{hi:.3f}",
        "fs_share": round(kinds["fs"] / n, 4) if n else 0,
        "text_share": round(kinds["text"] / n, 4) if n else 0,
        "signable_cov": round((kinds["sign"] + kinds["fs"]) / n, 4) if n else 0,
        "type_cov": round(sum(words.values()) / len(words), 4) if words else 0, "types": len(words),
        "full_sent": round(full / len(rows), 4) if rows else 0,
        "signs_per_sent": round(sum(n_sign_per_sent) / len(rows), 2) if rows else 0,
    }
    scen_rows = [{"set": name, "scenario": s, "content_tokens": sum(c.values()),
                  "token_cov": round(c["sign"] / sum(c.values()), 4)} for s, c in per_scen.items()]
    return row, scen_rows, missing


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tr = translators()
    sets = [
        ("conv_ko", "ko", load_tsv(SENT / "conv_ko.tsv")),
        ("conv_en", "en", load_tsv(SENT / "conv_en.tsv")),
        ("zeroth", "ko", load_manifest("zeroth")),
        ("fleurs", "ko", load_manifest("fleurs")),
        ("fleurs_en", "en", load_manifest("fleurs_en")),
        ("librispeech", "en", load_manifest("librispeech", lower=True)),
    ]
    summary, scen_all = [], []
    for name, lang, rows in sets:
        if not rows:
            print(f"[skip] {name}: no sentences")
            continue
        row, scen_rows, missing = evaluate(name, lang, rows, tr)
        summary.append(row)
        if name.startswith("conv"):
            scen_all += scen_rows
        with open(OUT / f"missing_{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["word", "count"])
            w.writerows(missing.most_common(200))
        print(row)
    for fname, rows in (("summary.csv", summary), ("by_scenario.csv", scen_all)):
        with open(OUT / fname, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
