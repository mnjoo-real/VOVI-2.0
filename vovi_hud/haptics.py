"""Vibration on the glasses temples: the speaker's direction and emotion by phantom sensation.

FOUR motors (default since 2026-11-25, motors=4): front and back on each temple of the deaf user's glasses,

    index 0 R-front   1 R-back   2 L-front   3 L-back

Direction theta (deg, 0 = ahead, + = right, -180/180 = behind) -> the motors sit on a ring round the head
(MOTOR_AZ: fronts at +-45, backs at +-135); the sound's direction falls between two neighbours, which share it
with the energy model (Israr & Poupyrev 2011, Tactile Brush; Alles 1970):
    f = how far theta is from motor a to motor b (0..1),   A_a = A * sqrt(1 - f),   A_b = A * sqrt(f)
  ahead -> both fronts 0.71 · 45 right -> R-front only · 90 right -> R-front + R-back 0.71 each (a phantom point
  in the middle of the right temple) · 135 right -> R-back only · behind -> both backs.
  Continuous all the way round (no jump), and front / back is told by WHERE on the temple it buzzes, so no
  double tap is needed. Along one temple (front <-> back, ~5-7 cm apart) is where a phantom point is expected;
  across the head (ahead / behind) it is a left-right balance. Mount each motor on soft foam so the stiff temple
  does not carry the buzz to the other motor.

Two motors (motors=2, 11/24 plan): one per temple, left / right ratio across the head:
    s = sin(theta),  b = (1 + s) / 2,   A_right = A * sqrt(b),   A_left = A * sqrt(1 - b)
  Ahead and behind give the same ratio, so a new speaker BEHIND gets a double tap. Sent as R in slot 0,
  L in slot 2 (the firmware with MOTORS 2 merges each side's pair).

Emotion -> how it buzzes, at that place (place = direction, rhythm / strength = emotion):
  arousal 0..1   strength and length only        (Yoo et al. WHC 2015, Wilson & Brewster CHI 2017:
                 amplitude and duration raise arousal). The pulse RATE is not tied to arousal: a faster
                 pulse (higher envelope frequency) lowers valence and has no clear effect on arousal
                 (Yoo 2015), and many very short pulses feel the most alarming and unpleasant
                 (Seifi & MacLean WHC 2013) - an excited but happy voice would otherwise buzz "negative".
  valence        rhythm (RHYTHM, on / off seconds; hypothesis, to be tested in E3):
                 > 0.3   long on, short off      (Seifi 2013: long vibration with a short pause = most pleasant)
                 < -0.3  short fast bursts       (Seifi 2013: many very short ones = rough, alarming)
                 None    a plain medium pulse    (the app passes no valence yet)
  Patterns end on a whole pulse. Arousal comes from the voice relative to the speaker's own recent
  level (prosody.LevelTracker), i.e. contrast, not loudness alone (Fuzzy Feelings: a steady strong
  vibration was read as neutral). Low-arousal emotions get no pattern (AROUSAL_MIN): calm vs sad is
  not separable by vibration (Yoo 2015, Schmitz et al. 2020) - the avatar carries those.
  gain 0..1      the wearer's own overall strength (Seifi 2013: affective ratings vary a lot between
                 people). Scales every motor alike, so the left / right ratio (direction) is kept.

Cues (not a constant buzz, which numbs and tires):
  onset(theta)                    a new speaker starts: one 150 ms tap from their direction
  emotion(theta, arousal, val)    a strong utterance: a 1-2 s pattern from their direction

Haptics.frame(now) -> 4 amplitudes 0..1 (2-motor mode: [R, 0, L, 0]). The app sends them to the glasses (GlassesLink.haptic)
and/or draws the simulator (draw()).

    python -m vovi_hud.haptics            # simulator: arrows / mouse = direction, 1-4 = emotion, space = tap
    python -m vovi_hud.haptics --motors 2 # the 2-motor layout
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

import cv2
import numpy as np

NAMES = ("R-front", "R-back", "L-front", "L-back")
MOTOR_AZ = (45.0, 135.0, -45.0, -135.0)   # where each motor "points" on the ring round the head (deg, + = right)
A_MAX = 1.0
ONSET_S, ONSET_A = 0.15, 0.8
TAP2 = (0.06, 0.05, 0.06)    # 2 motors, speaker behind: on, off, on (s)
AROUSAL_MIN = 0.35           # weaker utterances get no emotion pattern
RHYTHM = {                   # valence -> (on s, off s); fixed, not scaled by arousal
    "positive": (0.30, 0.10),
    "negative": (0.05, 0.05),
    "plain": (0.20, 0.20),
}


def rhythm_of(valence: float | None) -> str:
    if valence is not None and valence > 0.3:
        return "positive"
    if valence is not None and valence < -0.3:
        return "negative"
    return "plain"


def weights(theta: float) -> np.ndarray:
    """4 motors: direction -> amplitude share (energy model between the two neighbouring motors on the ring;
    squares sum to 1)."""
    t = (theta + 180.0) % 360.0 - 180.0
    ring = sorted(range(4), key=lambda i: MOTOR_AZ[i])           # L-back, L-front, R-front, R-back
    az = [MOTOR_AZ[i] for i in ring]
    w = np.zeros(4)
    for k in range(4):
        a0, a1 = az[k], az[(k + 1) % 4] + (360.0 if k == 3 else 0.0)
        tt = t + 360.0 if (k == 3 and t < a0) else t
        if a0 <= tt <= a1:
            f = (tt - a0) / (a1 - a0)
            w[ring[k]], w[ring[(k + 1) % 4]] = math.sqrt(1.0 - f), math.sqrt(f)
            return w
    return w


def weights2(theta: float) -> np.ndarray:
    """2 motors: direction -> [right, 0, left, 0] amplitude share (energy model across the head)."""
    b = (1.0 + math.sin(math.radians(theta))) / 2.0
    return np.array([math.sqrt(b), 0.0, math.sqrt(1.0 - b), 0.0])


def behind(theta: float) -> bool:
    return abs((theta + 180.0) % 360.0 - 180.0) > 90.0


def arousal_from(text: str, prosody: dict | None) -> float:
    """0..1 from the voice (prosody.py: utterance level 1.0-1.3 when the voice is raised, word
    emphasis 1.0-1.4) and '!' in the text. A heuristic until it is checked against people's ratings."""
    pro = prosody or {}
    lvl = (float(pro.get("level", 1.0)) - 1.0) / 0.3
    words = pro.get("words") or [1.0]
    emph = (max(float(x) for x in words) - 1.0) / 0.4
    a = 0.6 * lvl + 0.4 * emph + (0.25 if "!" in text else 0.0)
    return float(np.clip(a, 0.0, 1.0))


@dataclass
class Cue:
    t0: float
    theta: float
    kind: str                 # "onset" | "emotion"
    arousal: float = 0.0
    valence: float | None = None
    double: bool = False      # onset as a double tap (2 motors, speaker behind)

    @property
    def dur(self) -> float:
        if self.kind == "onset":
            return sum(TAP2) if self.double else ONSET_S
        on, off = RHYTHM[rhythm_of(self.valence)]
        n = max(1, round((1.0 + 1.0 * self.arousal) / (on + off)))   # 1-2 s: longer = more arousing
        return n * (on + off) - off                                  # ends on a whole pulse

    def envelope(self, t: float) -> float:
        """Strength 0..1 at t seconds after the start."""
        if not 0 <= t < self.dur:
            return 0.0
        if self.kind == "onset":
            if self.double:
                return ONSET_A if t < TAP2[0] or t >= TAP2[0] + TAP2[1] else 0.0
            return ONSET_A
        a = 0.45 + 0.55 * self.arousal                   # strength (arousal)
        on, off = RHYTHM[rhythm_of(self.valence)]        # rhythm (valence)
        return a if (t % (on + off)) < on else 0.0


class Haptics:
    def __init__(self, motors: int = 4, gain: float = 1.0):
        if motors not in (2, 4):
            raise ValueError("motors must be 2 or 4")
        self.motors = motors
        self.gain = float(np.clip(gain, 0.0, 1.0))       # the wearer's overall strength
        self.cues: list[Cue] = []
        self.last = np.zeros(4)
        self.theta: float | None = None                  # last cue's direction (for the simulator)
        self.label = ""

    def onset(self, theta: float, now: float | None = None):
        now = time.monotonic() if now is None else now
        dbl = self.motors == 2 and behind(theta)
        self.cues.append(Cue(now, theta, "onset", double=dbl))
        self.theta, self.label = theta, f"new speaker {theta:+.0f} deg" + (" (behind: double tap)" if dbl else "")

    def emotion(self, theta: float, arousal: float, valence: float | None = None, now: float | None = None):
        if arousal < AROUSAL_MIN:
            return
        now = time.monotonic() if now is None else now
        self.cues.append(Cue(now, theta, "emotion", arousal, valence))
        self.theta, self.label = theta, f"emotion {theta:+.0f} deg, arousal {arousal:.2f}, {rhythm_of(valence)}"

    def weights(self, theta: float) -> np.ndarray:
        return weights2(theta) if self.motors == 2 else weights(theta)

    def frame(self, now: float | None = None) -> np.ndarray:
        """Amplitudes for the 4 VH slots now (0..1; 2 motors use slots 0 = R and 2 = L).
        Overlapping cues: the stronger wins per motor."""
        now = time.monotonic() if now is None else now
        self.cues = [c for c in self.cues if now - c.t0 < c.dur]
        out = np.zeros(4)
        for c in self.cues:
            out = np.maximum(out, A_MAX * self.gain * c.envelope(now - c.t0) * self.weights(c.theta))
        self.last = out
        return out

    # ------------------------------------------------------------------ simulator
    def draw(self, size: int = 420) -> np.ndarray:
        """Top view of the head: the 4 motors glow with their amplitude, the arrow = last direction."""
        img = np.full((size, size, 3), 245, np.uint8)
        c = np.array([size / 2, size / 2 + 10])
        r = size * 0.27
        cv2.ellipse(img, tuple(c.astype(int)), (int(r * 0.85), int(r)), 0, 0, 360, (215, 205, 195), -1, cv2.LINE_AA)
        cv2.ellipse(img, (int(c[0]), int(c[1] - r)), (14, 10), 0, 180, 360, (215, 205, 195), -1, cv2.LINE_AA)  # nose
        # motors: temples at the sides; front near the eyes, back near the ears (y up = ahead)
        if self.motors == 2:
            pos = {0: (r * 0.95, 0.0), 2: (-r * 0.95, 0.0)}
        else:
            pos = {0: (r * 0.95, -r * 0.45), 1: (r * 0.95, r * 0.35), 2: (-r * 0.95, -r * 0.45), 3: (-r * 0.95, r * 0.35)}
        names = {0: "R", 2: "L"} if self.motors == 2 else dict(enumerate(NAMES))
        for s in (1, -1):                                                          # temples
            cv2.line(img, (int(c[0] + s * r * 0.95), int(c[1] - r * 0.75)),
                     (int(c[0] + s * r * 0.95), int(c[1] + r * 0.6)), (60, 60, 65), 6, cv2.LINE_AA)
        for i, (dx, dy) in pos.items():
            a = float(self.last[i])
            p = (int(c[0] + dx), int(c[1] + dy))
            if a > 0.01:
                cv2.circle(img, p, int(14 + 30 * a), (60, 140, 255), -1, cv2.LINE_AA)
            cv2.circle(img, p, 12, (20, 90, 230) if a > 0.01 else (150, 150, 150), -1, cv2.LINE_AA)
            cv2.putText(img, f"{names[i]} {a:.2f}", (p[0] - 48 if dx > 0 else p[0] - 50, p[1] + (34 if dy >= 0 else -24)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (40, 40, 40), 1, cv2.LINE_AA)
        if self.theta is not None:                                                 # direction arrow
            t = math.radians(self.theta)
            tip = c + np.array([math.sin(t), -math.cos(t)]) * size * 0.46
            cv2.arrowedLine(img, tuple(c.astype(int)), tuple(tip.astype(int)), (40, 160, 60), 3, cv2.LINE_AA, tipLength=0.08)
        cv2.putText(img, "ahead", (int(c[0] - 22), 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (90, 90, 90), 1, cv2.LINE_AA)
        cv2.putText(img, self.label, (10, size - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (30, 30, 30), 1, cv2.LINE_AA)
        return img


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--glasses-host", default=None, help="also send to the glasses (or the emulator, 127.0.0.1)")
    ap.add_argument("--motors", type=int, choices=(2, 4), default=4, help="4 = front + back on each temple (default), 2 = one per temple")
    ap.add_argument("--gain", type=float, default=1.0, help="overall strength 0..1 (keys - / = change it)")
    a = ap.parse_args()
    link = None
    if a.glasses_host:
        from .glasses_link import PORT, GlassesLink
        host, _, port = a.glasses_host.partition(":")
        link = GlassesLink(host, int(port or PORT))
    h = Haptics(a.motors, a.gain)
    theta = 0.0
    win = "VoVi haptics (simulator)"

    def on_mouse(ev, x, y, *_):
        nonlocal theta
        if ev == cv2.EVENT_LBUTTONDOWN:
            theta = math.degrees(math.atan2(x - 210, -(y - 220)))
            h.onset(theta)
    cv2.namedWindow(win)
    cv2.setMouseCallback(win, on_mouse)
    print("click = tap from that direction, left/right arrows = turn, space = tap, "
          "1 calm  2 excited  3 excited+positive  4 excited+negative, - / = strength, q = quit")
    emo = {ord("1"): (0.4, None), ord("2"): (0.9, None), ord("3"): (0.9, 0.8), ord("4"): (0.9, -0.8)}
    while True:
        amps = h.frame()
        if link is not None:
            link.haptic(amps)
        img = h.draw()
        cv2.putText(img, f"direction {theta:+.0f} deg", (10, 44), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (30, 30, 30), 1)
        cv2.imshow(win, img)
        k = cv2.waitKeyEx(20)
        if k in (ord("q"), 27):
            break
        if k in (2, 63234, 65361):                       # left arrow (mac / linux)
            theta = (theta - 22.5 + 180) % 360 - 180
            h.onset(theta)
        elif k in (3, 63235, 65363):                     # right arrow
            theta = (theta + 22.5 + 180) % 360 - 180
            h.onset(theta)
        elif k == ord(" "):
            h.onset(theta)
        elif k & 0xFF in (ord("-"), ord("=")):
            h.gain = float(np.clip(h.gain + (0.1 if k & 0xFF == ord("=") else -0.1), 0.0, 1.0))
            print(f"strength {h.gain:.1f}")
        elif k & 0xFF in emo:
            h.emotion(theta, *emo[k & 0xFF])
    if link is not None:
        link.haptic(np.zeros(4))
        time.sleep(0.2)
        link.close()


if __name__ == "__main__":
    main()
