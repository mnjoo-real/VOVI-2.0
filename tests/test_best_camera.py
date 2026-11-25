"""Two hearing-glasses cameras -> the better view (vovi_hud/glasses_cam.py BestOfCameras).

    .venv/bin/python -m tests.test_best_camera      (or: pytest tests/)
"""
import numpy as np


class FakeCam:
    def __init__(self, tag):
        self.img, self.n, self.age, self.tag = np.zeros((48, 64, 3), np.uint8) + tag, 0, 0.0, tag
        self.closed = False

    def latest(self):
        return self.img, self.n, self.age

    def status(self):
        return "ok"

    def close(self):
        self.closed = True


def _best(scores):
    from vovi_hud.glasses_cam import BestOfCameras
    a, b = FakeCam(1), FakeCam(2)
    bc = BestOfCameras([a, b], ["left", "right"], every=0.0)
    bc.score = lambda img: scores[int(img[0, 0, 0])]           # tag 1 / 2 -> its score
    return bc, a, b


def test_switches_to_the_better_view_with_hysteresis():
    scores = {1: 0.02, 2: 0.0}
    bc, a, b = _best(scores)
    img, n1, _ = bc.latest()
    assert img[0, 0, 0] == 1                                   # left sees the face
    scores[2] = 0.024                                          # right slightly better: not enough (x1.3)
    assert bc.latest()[0][0, 0, 0] == 1
    scores[2] = 0.05                                           # clearly better: switch
    img, n2, _ = bc.latest()
    assert img[0, 0, 0] == 2 and n2 > n1                       # a switch counts as a new frame
    a.age = 5.0; scores[1] = 0.9                               # stale camera never wins
    assert bc.latest()[0][0, 0, 0] == 2
    b.age = 5.0; a.age = 0.0                                   # the one in use goes quiet: move off it
    assert bc.latest()[0][0, 0, 0] == 1
    bc.close()
    assert a.closed and b.closed


def test_frame_number_moves_only_on_new_frames():
    bc, a, b = _best({1: 0.1, 2: 0.0})
    _, n1, _ = bc.latest()
    _, n2, _ = bc.latest()
    a.n += 1
    _, n3, _ = bc.latest()
    assert n1 == n2 and n3 == n2 + 1


if __name__ == "__main__":
    test_switches_to_the_better_view_with_hysteresis()
    test_frame_number_moves_only_on_new_frames()
    print("ok")
