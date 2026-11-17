"""Sign intensity: degree words modify the next sign; voice emphasis per word.

    .venv/bin/python -m tests.test_intensity
"""
import numpy as np

from vovi_hud import prosody as P
from vovi_hud.lang import PROFILES
from vovi_hud.sign import intensity as I
from vovi_hud.sign.dictionary import SignDictionary


def signs(code, text):
    p = PROFILES[code]()
    tr = p.make_translator(SignDictionary(p.sign_dir).load())
    return {t.label: round(t.intensity, 2) for t in I.apply(text, tr.translate(text), code)}


def main():
    assert signs("ko", "오늘 엄청 덥다") == {"오늘": 1.0, "덥다": 1.35}            # 엄청 not signed
    assert signs("ko", "오늘 조금 덥다")["덥다"] == 0.7
    assert signs("ko", "오늘 덥다")["덥다"] == 1.0                                 # 덥다 (VA-I) found
    assert signs("en", "It is very hot today.")["HOT"] == 1.35                    # TODAY moved first
    assert signs("en", "It is very hot today.")["TODAY"] == 1.0
    assert signs("en", "I am really really tired.")["TIRED"] == I.MAX_K
    assert "TOO" in signs("en", "Me too.")                                        # nothing to modify
    # voice: one word 4x louder than the others -> only that word emphasised
    rng = np.random.default_rng(0)
    t = np.arange(16000 * 3) / 16000
    a = (0.05 * np.sin(2 * np.pi * 150 * t) + 0.002 * rng.standard_normal(len(t))).astype(np.float32)
    words = [(i * 0.5, i * 0.5 + 0.4, w) for i, w in enumerate(["it", "is", "so", "hot", "today", "here"])]
    a[int(1.5 * 16000):int(1.9 * 16000)] *= 4
    k = P.word_emphasis(a, words)
    assert k[3] > 1.1 and all(x == 1.0 for i, x in enumerate(k) if i != 3), k
    # ASL face: CHA opens the mouth late in a big sign, OO purses the lips in a small one
    assert I.face(1.35, 0.78, "en")["jawOpen"] > 0.4 and I.face(1.35, 0.3, "en")["jawOpen"] == 0
    assert I.face(0.7, 0.5, "en")["mouthPucker"] > 0.5
    assert I.face(1.0, 0.5, "en") is None and I.face(1.35, 0.5, "ko") is None
    assert P.word_emphasis(a, words[:3]) == [1.0] * 3                             # too short to compare
    q = a.copy()
    q[int(2.5 * 16000):] *= 0.2                                                   # quiet last word
    assert min(P.word_emphasis(q, words)) == 1.0                                  # never shrinks
    print("ok")


if __name__ == "__main__":
    main()
