"""4-mic direction estimate (vovi_hud/glasses_mic.py) on synthetic far-field signals.

    .venv/bin/python -m tests.test_glasses_mic      (or: pytest tests/)
"""
import numpy as np


def _signal(angle, fs=32000, n=16000, noise=0.3, seed=0, ch=4):
    from vovi_hud.glasses_mic import arrival_delays, fractional_delay, mic_pos
    rng = np.random.default_rng(seed)
    src = rng.standard_normal(n + 64)
    spec = np.fft.rfft(src)
    fr = np.fft.rfftfreq(len(src), 1 / fs)
    spec[(fr < 200) | (fr > 6000)] = 0
    src = np.fft.irfft(spec, len(src))
    d = arrival_delays(angle, mic_pos(ch)) * fs
    sig = np.stack([fractional_delay(src, di)[32:32 + n] for di in d], -1)
    return sig + noise * sig.std() * rng.standard_normal(sig.shape)


def test_front_back_left_right():
    from vovi_hud.glasses_mic import direction
    for ang in (0, 30, 90, 150, 180, -45, -120):
        th, conf = direction(_signal(ang, seed=ang % 7), 32000)
        err = (th - ang + 180) % 360 - 180
        assert abs(err) <= 3, (ang, th)
        assert conf > 3


def test_delays_geometry():
    from vovi_hud.glasses_mic import C_SOUND, MIC_POS, arrival_delays
    d = arrival_delays(0.0)                       # ahead: hinge mics first, ear-bend mics 90 mm later
    assert d[0] < d[1] and abs((d[1] - d[0]) - (MIC_POS[0, 0] - MIC_POS[1, 0]) / C_SOUND) < 1e-9
    d = arrival_delays(90.0)                      # right: right hinge first, 150 mm before the left hinge
    assert d[2] < d[0] and abs((d[0] - d[2]) - (MIC_POS[0, 1] - MIC_POS[2, 1]) / C_SOUND) < 1e-9


def test_two_hinge_mics():
    """11/28 build: one mic per hinge -> left / right in -90..90; a source behind folds to its front mirror."""
    from vovi_hud.glasses_mic import direction
    for ang in (0, 20, 45, 70, -30, -60):
        th, conf = direction(_signal(ang, seed=abs(ang) % 5, ch=2), 32000)
        assert abs(th - ang) <= 4, (ang, th)
    th, _ = direction(_signal(150, ch=2), 32000)             # 150 deg (behind, right) looks like 30 deg
    assert abs(th - 30) <= 4, th


if __name__ == "__main__":
    test_two_hinge_mics()
    test_front_back_left_right()
    test_delays_geometry()
    print("ok")
