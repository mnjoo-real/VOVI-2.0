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


def test_four_motor_ring():
    from vovi_hud.haptics import Haptics, weights
    assert Haptics().motors == 4                                          # default since 2026-11-25
    assert np.allclose(Haptics(4).weights(90), weights(90))
    assert np.allclose(weights(90), [math.sqrt(0.5), math.sqrt(0.5), 0, 0])   # middle of the right temple
    assert np.allclose(weights(0), [math.sqrt(0.5), 0, math.sqrt(0.5), 0])    # ahead: both fronts
    assert np.allclose(weights(180), [0, math.sqrt(0.5), 0, math.sqrt(0.5)])  # behind: both backs
    assert np.allclose(weights(45), [1, 0, 0, 0]) and np.allclose(weights(-135), [0, 0, 0, 1])
    prev = weights(-180)
    for th in np.arange(-179.5, 180.5, 0.5):                              # continuous, equal energy all round
        w = weights(th)
        assert abs(float((w ** 2).sum()) - 1.0) < 1e-9
        assert np.abs(w - prev).max() < 0.08, th
        prev = w
    assert not np.allclose(weights(30), weights(150))                     # front / back differ: no double tap
    h = Haptics(4)
    h.onset(170, now=0.0)
    assert h.cues[-1].double is False


def _on_times(cue, step=0.005):
    """Lengths (s) of the 'on' stretches of a cue's envelope."""
    runs, cur, t = [], 0.0, 0.0
    while t < cue.dur + step:
        if cue.envelope(t) > 0:
            cur += step
        elif cur:
            runs.append(cur)
            cur = 0.0
        t += step
    return runs + ([cur] if cur else [])


def test_emotion_rhythm_not_tied_to_arousal():
    """Arousal -> strength + length; the pulse rate stays the valence's own (Yoo 2015, Seifi 2013)."""
    from vovi_hud.haptics import RHYTHM, Cue
    calm, excited = Cue(0, 0, "emotion", 0.4), Cue(0, 0, "emotion", 1.0)
    assert excited.envelope(0.01) > calm.envelope(0.01)                  # stronger
    assert excited.dur > calm.dur                                        # longer
    on = RHYTHM["plain"][0]
    for c in (calm, excited):                                            # same pulse length at both arousals
        assert all(abs(r - on) < 0.011 for r in _on_times(c))
    pos, neg = Cue(0, 0, "emotion", 0.9, 0.8), Cue(0, 0, "emotion", 0.9, -0.8)
    assert min(_on_times(pos)) > 0.25 and max(_on_times(neg)) < 0.07     # long on vs short bursts
    for c in (calm, excited, pos, neg):                                  # ends on a whole pulse
        assert c.envelope(c.dur - 0.001) > 0


def test_gain_keeps_direction_ratio():
    from vovi_hud.haptics import Haptics
    full, half = Haptics(2), Haptics(2, gain=0.5)
    for h in (full, half):
        h.onset(30, now=0.0)
    a, b = full.frame(0.02), half.frame(0.02)
    assert np.allclose(b, 0.5 * a) and abs(a[0] / a[2] - b[0] / b[2]) < 1e-9


if __name__ == "__main__":
    test_two_motor_ratio()
    test_double_tap_behind()
    test_four_motor_ring()
    test_emotion_rhythm_not_tied_to_arousal()
    test_gain_keeps_direction_ratio()
    print("ok")
