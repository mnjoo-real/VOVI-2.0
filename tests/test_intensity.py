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
    # mouth closed during the initial hold, open from the movement onset on (Wilbur et al. 2012)
    assert I.face(1.35, 0.2, "en", onset=0.3)["jawOpen"] == 0
    assert I.face(1.35, 0.6, "en", onset=0.3)["jawOpen"] > 0.4
    assert I.head(1.35, 0.5, "en", 0.3, 0.7)[2] > 0.1                             # head tilt
    # timing: longer holds and a larger path between them for an intensified sign
    from vovi_hud.sign import timing as T
    p = PROFILES["en"]()
    clip = p.make_translator(SignDictionary(p.sign_dir).load()).translate("hot")[0].clip
    base, big = T.shape(clip.frames, clip.fps, 1.0), T.shape(clip.frames, clip.fps, 1.35)
    assert len(big.frames) > len(base.frames) and big.stretch > 1.0
    seg = T.segments(clip.frames)
    path = lambda sh, a, b: np.ptp(np.stack([f["pose"][seg.hand, :2] for f in sh.frames[a:b]]), 0).max()  # noqa: E731
    nb = int(round(T.HOLD_S * clip.fps))
    assert path(big, seg.h0 + nb, seg.h1 + nb) > path(base, seg.h0, seg.h1)
    assert I.face(0.7, 0.5, "en")["mouthPucker"] > 0.5
    assert I.face(1.0, 0.5, "en") is None and I.face(0.7, 0.5, "ko") is None
    assert I.face(1.35, 0.5, "ko")["cheekPuff"] > 0.5                             # 양쪽볼부풀림
    assert P.word_emphasis(a, words[:3]) == [1.0] * 3                             # too short to compare
    q = a.copy()
    q[int(2.5 * 16000):] *= 0.2                                                   # quiet last word
    assert min(P.word_emphasis(q, words)) == 1.0                                  # never shrinks
    dec = (0.05 * np.sin(2 * np.pi * 150 * t)).astype(np.float32)                 # declination only:
    for i in range(len(words)):                                                   # each word 2 dB quieter
        dec[int(i * 0.5 * 16000):int((i * 0.5 + 0.5) * 16000)] *= 10 ** (-2 * i / 20)
    assert P.word_emphasis(dec, words) == [1.0] * len(words)                      # first word not "stressed"
    lt = P.LevelTracker()                                 # utterance level vs the speaker's recent ones
    base = (0.03 * np.sin(2 * np.pi * 150 * t)).astype(np.float32)
    assert lt(base[:8000]) == 1.0 and not lt.hist         # < 1 s ("The.") does not set the baseline
    for _ in range(5):
        lt(base)
    assert lt(base * 1.4) == 1.0                          # +3 dB: ordinary variation
    assert lt(base * 3.0) > 1.1                           # +9.5 dB: raised voice
    print("ok")


if __name__ == "__main__":
    main()
