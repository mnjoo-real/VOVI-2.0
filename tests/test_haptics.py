"""Direction -> motor strengths (vovi_hud/haptics.py), 2-motor and 4-motor layouts.

    .venv/bin/python -m tests.test_haptics      (or: pytest tests/)
"""
import math

import numpy as np


def test_two_motor_ratio():
    from vovi_hud.haptics import weights2
    for th in range(-180, 181, 15):
        w = weights2(th)
        assert abs(float((w ** 2).sum()) - 1.0) < 1e-9          # equal total strength
        assert w[1] == 0 and w[3] == 0                          # only slots 0 (R) and 2 (L)
    assert np.allclose(weights2(0), [math.sqrt(0.5), 0, math.sqrt(0.5), 0])
    assert np.allclose(weights2(90), [1, 0, 0, 0])
    assert np.allclose(weights2(-90), [0, 0, 1, 0], atol=1e-9)
    r30 = weights2(30)
    assert r30[0] > r30[2] and abs(r30[0] - math.sqrt(0.75)) < 1e-9
    assert np.allclose(weights2(150), weights2(30))             # front / back mirror (why behind = double tap)


def test_double_tap_behind():
    from vovi_hud.haptics import ONSET_A, TAP2, Haptics
    h = Haptics(2)
    h.onset(170, now=0.0)
    on1 = h.frame(0.02)
    gap = h.frame(TAP2[0] + 0.02)
    on2 = h.frame(TAP2[0] + TAP2[1] + 0.02)
    end = h.frame(sum(TAP2) + 0.01)
    assert on1.max() > 0 and gap.max() == 0 and on2.max() > 0 and end.max() == 0
    assert on1[0] > on1[2]                                      # 10 deg right of behind: right a bit stronger
    h3 = Haptics(2)
    h3.onset(180, now=0.0)                                      # straight behind: both sides equal
    b0 = h3.frame(0.02)
    assert abs(b0[0] - b0[2]) < 1e-6 and abs(b0[0] - ONSET_A * math.sqrt(0.5)) < 1e-6
    h2 = Haptics(2)
    h2.onset(20, now=0.0)                                       # in front: one 150 ms tap, right stronger
    a = h2.frame(TAP2[0] + 0.02)
    assert a.max() > 0 and a[0] > a[2]


def test_four_motor_unchanged():
    from vovi_hud.haptics import Haptics, weights
    assert np.allclose(Haptics(4).weights(90), weights(90))
    assert np.allclose(weights(90), [math.sqrt(0.5), math.sqrt(0.5), 0, 0])


if __name__ == "__main__":
    test_two_motor_ratio()
    test_double_tap_behind()
    test_four_motor_unchanged()
    print("ok")
