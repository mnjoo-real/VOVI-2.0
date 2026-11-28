"""Practice sheet for the 11/28 sign-recognition demo: one looping avatar GIF per demo sign
(the dictionary clip the HUD avatar plays) + index.html showing them all.

    .venv/bin/python Demonstration/sign_practice/make_practice.py
    open Demonstration/sign_practice/index.html

The avatar faces you (as a signer standing in front of you): its right hand is on your left.
"""
from __future__ import annotations

import html
from pathlib import Path

import numpy as np
from PIL import Image

from vovi_hud.lang import PROFILES
from vovi_hud.sign.dictionary import read_clip, safe_name
from vovi_hud.sign.svgrender import PRESETS, SvgRenderer

OUT = Path(__file__).resolve().parent
SETS = {
    "en": ["HELLO", "YES", "NO", "SORRY", "WORK", "FINISH", "WHERE", "UNDERSTAND", "ASK", "TOMORROW",
           "YESTERDAY", "MEETING", "WEEK", "MONDAY", "NOT", "OFFICE", "HOW1"],
    "ko": ["안녕하세요", "감사합니다", "미안합니다", "오늘", "시간", "있다", "없다", "회사", "어디", "가다",
           "일", "시작", "잠깐", "기다리다", "천천히", "말하다", "다시", "알다", "모르다", "괜찮다", "좋다"],
}
FPS = 25


def gif(lang: str, gloss: str) -> Path | None:
    clip = read_clip(PROFILES[lang]().sign_dir / f"{safe_name(gloss)}.json", cache=False)
    if clip is None or not clip.frames:
        return None
    r = SvgRenderer(240, 270)
    r.neon = "line"
    st = PRESETS["sketch"]
    n = len(clip.frames)
    idx = np.linspace(0, n - 1, max(2, int(round(clip.duration * FPS)))).round().astype(int)
    frames = [clip.frames[0]] * 6 + [clip.frames[i] for i in idx] + [clip.frames[-1]] * 10
    imgs = [Image.fromarray(r.draw(f, st)[0][..., ::-1]) for f in frames]
    p = OUT / lang / f"{safe_name(gloss)}.gif"
    p.parent.mkdir(parents=True, exist_ok=True)
    imgs[0].save(p, save_all=True, append_images=imgs[1:], duration=int(1000 / FPS), loop=0)
    return p


def main():
    cards = {}
    for lang, words in SETS.items():
        cards[lang] = []
        for w in words:
            p = gif(lang, w)
            print(lang, w, "ok" if p else "no clip")
            if p:
                cards[lang].append((w.rstrip("0123456789"), p.relative_to(OUT).as_posix()))
    title = {"en": "English (ASL)", "ko": "한국어 (KSL)"}
    body = "".join(
        f"<h2>{title[l]}</h2><div class=g>" + "".join(
            f'<figure><img src="{html.escape(src)}"><figcaption>{html.escape(w)}</figcaption></figure>'
            for w, src in cs) + "</div>" for l, cs in cards.items())
    (OUT / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>VoVi sign practice</title><style>"
        "body{background:#111;color:#eee;font-family:-apple-system,'Apple SD Gothic Neo',sans-serif;margin:24px}"
        ".g{display:flex;flex-wrap:wrap;gap:14px}figure{margin:0;text-align:center}"
        "img{width:240px;border-radius:10px}figcaption{font-size:20px;margin-top:4px}</style>"
        "<p>아바타는 마주 본 모습이에요 (아바타의 오른손 = 화면 왼쪽).</p>" + body, encoding="utf-8")
    print(OUT / "index.html")


if __name__ == "__main__":
    main()
