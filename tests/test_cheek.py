"""Puffed cheeks widen the drawn head outline below the nose; forehead, temples, chin tip stay.

    .venv/bin/python -m tests.test_cheek
"""
import re

import numpy as np

from vovi_hud.sign import intensity
from vovi_hud.sign.player import rest_frame
from vovi_hud.sign.svgrender import PRESETS, SvgRenderer


def outline(nmm):
    f = rest_frame()
    f["nmm"] = nmm
    s = SvgRenderer().to_svg(f, PRESETS["sketch"])
    d = re.search(r'<path d="(M[^"]*Z)"', s).group(1)
    n = list(map(float, re.findall(r"-?\d+\.?\d*", d)))
    p0, pts, k = np.array(n[:2]), [], 2
    while k + 6 <= len(n):                       # sample the drawn cubic Beziers
        b1, b2, p = np.array(n[k:k + 2]), np.array(n[k + 2:k + 4]), np.array(n[k + 4:k + 6])
        k += 6
        for t in np.linspace(0, 1, 40):
            pts.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * b1 + 3 * (1 - t) * t ** 2 * b2 + t ** 3 * p)
        p0 = p
    return s, np.array(pts)


def width_at(P, y):
    m = np.abs(P[:, 1] - y) < 0.6
    return P[m, 0].max(), P[m, 0].min()


def main():
    s0, A = outline({})
    s1, B = outline(intensity.face(1.35, 0.5, "ko"))
    cy, R = (A[:, 1].max() + A[:, 1].min()) / 2, (A[:, 1].max() - A[:, 1].min()) / 2
    assert abs(R - 48) < 1, R
    for fy, lo, hi in ((-0.8, 0, 0.1), (-0.3, 0, 0.1), (0.10, 0, 0.3), (0.45, 6, 8), (0.6, 6, 8), (0.85, 0, 3),
                       (0.97, 0, 0.3)):
        (ar, al), (br, bl) = width_at(A, cy + fy * R), width_at(B, cy + fy * R)
        for d in (br - ar, al - bl):
            assert lo - 0.15 <= d <= hi, (fy, d)
    assert abs(B[:, 1].min() - A[:, 1].min()) < 0.1 and abs(B[:, 1].max() - A[:, 1].max()) < 0.1
    assert s1.count("<path") == s0.count("<path")          # no bracket marks beside the mouth
    print("ok")


if __name__ == "__main__":
    main()
