"""Vibration motor check: each motor alone, then left pair, right pair, all four.

Wiring (2026-11-28): GPIO13 left top, GPIO14 right top, GPIO15 left bottom, GPIO16 right bottom.
Motor order sent to the board (as vovi_hud.haptics / loud_haptics): R-top, R-bottom, L-top, L-bottom.

    .venv/bin/python Demonstration/oled_sign_demo/motor_test.py              # full sequence
    .venv/bin/python Demonstration/oled_sign_demo/motor_test.py --level 0.5  # weaker
    .venv/bin/python Demonstration/oled_sign_demo/motor_test.py --full       # pins fully on (3.3 V, no PWM)
It also checks that the board answered each command (VOK1) and that PWM attached on all 4 pins.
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
    ap.add_argument("--full", action="store_true", help="drive the pins fully on (no PWM): wiring test")
    a = ap.parse_args()
    link = BoardLink()
    time.sleep(0.5)
    try:
        for name, m in STEPS:
            print(f"진동: {name}" + ("  [핀 완전히 켬, PWM 없음]" if a.full else ""), flush=True)
            link.acks.clear()
            t0 = time.time()
            if a.full:
                # amp order R-top, R-bottom, L-top, L-bottom = motor index 0..3 in the firmware
                link.motors_dc(sum(1 << i for i, v in enumerate(m) if v))
                time.sleep(a.on)
                link.motors_dc(0)
            else:
                while time.time() - t0 < a.on:               # refresh before the 300 ms hold runs out
                    link.send_motors([int(v * a.level * 255) for v in m], 300)
                    time.sleep(0.1)
                link.send_motors([0, 0, 0, 0], 0)
            time.sleep(0.2)
            acks = list(link.acks)
            if not acks:
                print("   ! 보드 응답 없음 - 명령이 보드에 도착하지 않았어요", flush=True)
            else:
                pwm = acks[-1][1]
                print(f"   보드 응답 {len(acks)}개, PWM 연결 {'정상 (4/4)' if pwm == 15 else f'비트 {pwm:04b}'}", flush=True)
            time.sleep(max(0.0, a.off - 0.2))
        print("끝", flush=True)
    finally:
        link.motors_dc(0)
        link.send_motors([0, 0, 0, 0], 0)
        time.sleep(0.1)
        link.close()


if __name__ == "__main__":
    main()
