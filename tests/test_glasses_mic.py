"""4-mic direction estimate (vovi_hud/glasses_mic.py) on synthetic far-field signals.

    .venv/bin/python -m tests.test_glasses_mic      (or: pytest tests/)
"""
import numpy as np


def _signal(angle, fs=32000, n=16000, noise=0.3, seed=0):
    from vovi_hud.glasses_mic import arrival_delays, fractional_delay
    rng = np.random.default_rng(seed)
    src = rng.standard_normal(n + 64)
    spec = np.fft.rfft(src)
    fr = np.fft.rfftfreq(len(src), 1 / fs)
    spec[(fr < 200) | (fr > 6000)] = 0
    src = np.fft.irfft(spec, len(src))
    d = arrival_delays(angle) * fs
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
    from vovi_hud.glasses_mic import C_SOUND, arrival_delays
    d = arrival_delays(0.0)                       # ahead: front mics first, back mics 104 mm later
    assert d[0] < d[1] and abs((d[1] - d[0]) - 0.104 / C_SOUND) < 1e-9
    d = arrival_delays(90.0)                      # right: right temple first, 155 mm earlier
    assert d[2] < d[0] and abs((d[0] - d[2]) - 0.155 / C_SOUND) < 1e-9


if __name__ == "__main__":
    test_front_back_left_right()
    test_delays_geometry()
    print("ok")
