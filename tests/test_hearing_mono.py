"""Hearing glasses' transparent OLED frame (128x64, one colour): vovi_hud/app.py render_hearing_mono.

    .venv/bin/python -m tests.test_hearing_mono      (or: pytest tests/)
"""
import time
from collections import deque
from types import SimpleNamespace

import numpy as np


def _app(texts, lang="ko"):
    from vovi_hud.app import App
    a = object.__new__(App)
    a.args = SimpleNamespace(lang=lang)
    a.recog, a.hcam = None, None
    now = time.monotonic()
    a.recog_hist = deque([(t, 0.9, now) for t in texts], maxlen=3)
    return a


def test_mono_frame():
    for texts in ([], ["안녕하세요"], ["만나서 반갑습니다 고맙습니다"], ["HELLO"]):
        img = _app(texts).render_hearing_mono(128, 64)
        assert img.shape == (64, 128, 3)
        assert set(np.unique(img)) <= {0, 255}                 # every pixel fully on or off
        assert img.any()                                       # something is drawn (status or sign)
    lit = (_app(["안녕하세요"]).render_hearing_mono()[..., 0] > 0)
    ys, xs = np.nonzero(lit)
    assert xs.min() > 0 and xs.max() < 127                     # the word fits, not cut at the edges
    assert ys.max() - ys.min() > 15                            # and is big (> 15 px tall)


if __name__ == "__main__":
    test_mono_frame()
    print("ok")
