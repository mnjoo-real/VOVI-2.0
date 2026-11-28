"""Vibration motor check: each motor alone, then left pair, right pair, all four.

Wiring (2026-11-28): GPIO13 left top, GPIO14 right top, GPIO15 left bottom, GPIO16 right bottom.
Motor order sent to the board (as vovi_hud.haptics / loud_haptics): R-top, R-bottom, L-top, L-bottom.

    .venv/bin/python Demonstration/oled_sign_demo/motor_test.py              # full sequence
    .venv/bin/python Demonstration/oled_sign_demo/motor_test.py --level 0.5  # weaker
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from board_link import BoardLink  # noqa: E402

STEPS = [
    ("오른쪽 위   (GPIO14)", [1, 0, 0, 0]),
    ("오른쪽 아래 (GPIO16)", [0, 1, 0, 0]),
    ("왼쪽 위     (GPIO13)", [0, 0, 1, 0]),
    ("왼쪽 아래   (GPIO15)", [0, 0, 0, 1]),
    ("오른쪽 둘", [1, 1, 0, 0]),
    ("왼쪽 둘", [0, 0, 1, 1]),
    ("네 개 모두", [1, 1, 1, 1]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", type=float, default=1.0, help="0..1 of the firmware's max duty (150/255)")
    ap.add_argument("--on", type=float, default=1.5, help="seconds each step buzzes")
    ap.add_argument("--off", type=float, default=1.0, help="pause between steps")
    a = ap.parse_args()
    link = BoardLink()
    time.sleep(0.5)
    try:
        for name, m in STEPS:
            print(f"진동: {name}", flush=True)
            t0 = time.time()
            while time.time() - t0 < a.on:                   # refresh before the 300 ms hold runs out
                link.send_motors([int(v * a.level * 255) for v in m], 300)
                time.sleep(0.1)
            link.send_motors([0, 0, 0, 0], 0)
            time.sleep(a.off)
        print("끝", flush=True)
    finally:
        link.send_motors([0, 0, 0, 0], 0)
        time.sleep(0.1)
        link.close()


if __name__ == "__main__":
    main()
