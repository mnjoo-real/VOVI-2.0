"""VoVi parametric SVG sign renderer (no MediaPipe dependency).

Input  : a VoVi frame  {pose, lh, rh, face?, nmm?, head?}  (see keypoints.py, nmm.py)
Output : an SVG string (resolution-independent; the same file works in a browser,
         a slide, or an iPad app) and, for the HUD, a rasterised BGR image (resvg).

Design: white round-capped line art on a dark card, blue accents for joints and
motion. The face is a *semantic* face: each non-manual channel moves one drawn
part, and parts that only matter when active (nose wrinkle, tongue, cheek marks,
lower eyelid) appear only then.

Neon mode (SvgRenderer.neon, for a see-through display where black = clear and the
real world is behind the lines): the avatar is drawn in fluorescent colours - face/body
neon green, hands neon cyan, motion/palm magenta - on pure black.
  "line"    : the usual lines, recoloured, plus a soft glow
  "outline" : the large strokes (head, shoulders, torso, arms) are traced as neon tubes -
              two edge lines with a black (see-through) core - so the figure covers less of
              the world behind it; the small parts that carry the sign (face features,
              hands) stay solid neon lines, because a traced brow or finger turns into
              a double-line blob
  ""        : off (white line art)

Style controls per channel (RQ1) and global exaggeration (nmm_gain); complexity
is reported as the number of SVG primitives and the ink ratio (RQ3).
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, replace

import cv2
import numpy as np

from . import keypoints as kp
from . import nmm as N
from . import nonmanual as geo

try:
    import resvg_py
except ImportError:  # pragma: no cover
    resvg_py = None


@dataclass(frozen=True)
class Style:
    hand: int = 2        # 0 hidden | 1 dot | 2 finger fan | 3 full skeleton
    body: int = 2        # 0 hidden | 1 shoulder arc + arms | 2 + torso
    face: int = 1        # 0 head only (manual-only control) | 1 semantic NMM face
    nmm_gain: float = 1.3
    motion: bool = True
    depth: bool = False
    impact: bool = False
    amplify: float = 1.0
    halo: bool = True    # dark band around the hand (readable in front of the face)
    palm: bool = True    # filled palm when the palm faces the viewer (orientation parameter)

    def label(self) -> str:
        fx = "".join(c for c, on in (("M", self.motion), ("D", self.depth), ("I", self.impact)) if on) or "-"
        return f"H{self.hand} B{self.body} F{self.face} nmm x{self.nmm_gain:.1f} fx:{fx} amp x{self.amplify:.1f}"


PRESETS: dict[str, Style] = {
    "sketch": Style(body=1),   # torso lines carry no linguistic information (MobileASL ROI studies)
    "full": Style(hand=3, nmm_gain=1.0, motion=False),
    "manual_only": Style(face=0),
    "nmm_plain": Style(nmm_gain=1.0, motion=False),
    "cartoon": Style(nmm_gain=1.8, depth=True, impact=True, amplify=1.3),
}

BG, CARD, EDGE = "#1e1e1e", "#262626", "#484848"
INK, ACCENT = "#f5f5f5", "#4a90e2"
# neon palette (see-through display): green is where the eye is most sensitive, so it carries
# the face and body; hands - the main carrier of the sign - get a different hue (cyan) so they
# separate from the face when they pass in front of it; motion cues and the palm are magenta.
NEON = {"ink": "#39ff14", "hand": "#00f0ff", "accent": "#ff2bd6"}
NEON_MODES = ("", "line", "outline")
HEAD_SCALE = 1.45
# puffed cheeks (head frame, unit = head radius, y down): the face widens from eye level down
# to the chin. Starting at the eyes lets the side bend out gently (starting below the nose left
# a crease above the cheek); forehead and temples stay on the circle. The contour is scaled
# outward (x * (1 + k w)) rather than pushed by a fixed amount, so the push fades toward the
# chin by itself and the lower face stays a round U instead of turning a corner under the
# cheek. Max curvature 3.5 / r (5.0 / r starting below the nose, 6.8 / r for a plain push).
# CHEEK_PUFF_R = outline shift at mouth height (y = 0.45): 0.155 r = 7.4 SVG units per side
# at full puff on the default 360 x 400 card (head radius ~48).
CHEEK_Y = (-0.02, 0.55, 1.0)     # start (eye level), weight peak, end (chin tip)
CHEEK_PUFF_R = 0.155
MOUTH_Y = 0.45


def _cheek_w(y: np.ndarray) -> np.ndarray:
    """0..1 raised-cosine weight over CHEEK_Y (zero slope at both ends)."""
    y0, ym, y1 = CHEEK_Y
    w = np.zeros_like(y, dtype=np.float64)
    up, lo = (y >= y0) & (y <= ym), (y > ym) & (y <= y1)
    w[up] = 0.5 - 0.5 * np.cos(np.pi * (y[up] - y0) / (ym - y0))
    w[lo] = 0.5 - 0.5 * np.cos(np.pi * (y1 - y[lo]) / (y1 - ym))
    return w


_CHEEK_K = CHEEK_PUFF_R / (math.sqrt(1 - MOUTH_Y ** 2) * float(_cheek_w(np.array([MOUTH_Y]))[0]))


def _f(x: float) -> str:
    return f"{x:.1f}"


def _pts(pts) -> str:
    return " ".join(f"{_f(x)},{_f(y)}" for x, y in pts)


class SvgRenderer:
    def __init__(self, width: int = 360, height: int = 400, mirror: bool = False, bare: bool = False):
        self.W, self.H = width, height
        # bare: pure black background, no card / border - for a transparent display (black = see-through)
        self.bare = bare
        self.neon = ""                          # "" | "line" | "outline" (see module doc)
        self.glow = True                        # neon: soft halo around the lines
        self.mirror = mirror
        self.scale = width * 0.34
        self.origin = np.array([width / 2, height * 0.56])
        self.sw = max(5.0, width / 52)          # main stroke width
        self.neutral = dict(geo.NEUTRAL)        # for the geometry fallback
        self._trail = {"lh": deque(maxlen=10), "rh": deque(maxlen=10)}
        self._speed = {"lh": 0.0, "rh": 0.0}
        self._impact = {"lh": 0, "rh": 0}
        self.last_channels: dict | None = None
        self.last_head = (0.0, 0.0, 0.0)
        self._n = 0
        self._el: list[str] = []
        self._tube: list[tuple[str, str]] = []  # neon outline: (outer, core) strokes, drawn first

    @property
    def black(self) -> bool:
        """Pure black background (transparent display, or any neon mode)."""
        return self.bare or bool(self.neon)

    @property
    def card(self) -> str:
        """Fill colour used to mask lines (mouth inside, hand halo): the panel background."""
        return "#000000" if self.black else CARD

    @property
    def ink(self) -> str:
        return NEON["ink"] if self.neon else INK

    @property
    def hand_ink(self) -> str:
        return NEON["hand"] if self.neon else INK

    @property
    def accent(self) -> str:
        return NEON["accent"] if self.neon else ACCENT

    def reset_motion(self):
        for k in self._trail:
            self._trail[k].clear()
            self._speed[k] = 0.0
            self._impact[k] = 0

    # ------------------------------------------------------------ primitives
    def _px(self, p) -> np.ndarray:
        q = np.asarray(p, np.float64)[..., :2].copy()
        if self.mirror:
            q[..., 0] = -q[..., 0]
        return q * self.scale + self.origin

    def _add(self, s: str):
        self._el.append(s)
        self._n += 1

    def _tube_or(self, el: str, color: str, w: float, tube: bool) -> str | None:
        """Neon outline: queue a big stroke as a tube (wide neon stroke + narrower black core).
        All tube outers are drawn before all cores, so tubes meeting at the shoulders merge
        into one outline instead of crossing. Returns el unchanged when not a tube."""
        if not (tube and self.neon == "outline"):
            return el
        sw = f'stroke-width="{_f(w)}"'
        outer = el.replace(sw, f'stroke-width="{_f(w * 2.1)}"')
        core = el.replace(sw, f'stroke-width="{_f(w * 0.85)}"').replace(f'stroke="{color}"', 'stroke="#000000"')
        self._tube.append((outer, core))
        self._n += 2
        return None

    def _path(self, d: str, color=None, w=None, fill="none", dash=None, tube=False):
        color = color or self.ink
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        el = (f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{_f(w or self.sw)}" '
              f'stroke-linecap="round" stroke-linejoin="round"{extra}/>')
        if self._tube_or(el, color, w or self.sw, tube):
            self._add(el)

    def _poly(self, pts, color=None, w=None, closed=False, fill="none", tube=False):
        color = color or self.ink
        tag = "polygon" if closed else "polyline"
        el = (f'<{tag} points="{_pts(pts)}" fill="{fill}" stroke="{color}" stroke-width="{_f(w or self.sw)}" '
              f'stroke-linecap="round" stroke-linejoin="round"/>')
        if self._tube_or(el, color, w or self.sw, tube):
            self._add(el)

    def _dot(self, c, r, color=None):
        color = color or self.accent
        self._add(f'<circle cx="{_f(c[0])}" cy="{_f(c[1])}" r="{_f(r)}" fill="{color}"/>')

    def _circle(self, c, r, color=None, w=None, fill="none"):
        color = color or self.ink
        self._add(f'<circle cx="{_f(c[0])}" cy="{_f(c[1])}" r="{_f(r)}" fill="{fill}" stroke="{color}" '
                  f'stroke-width="{_f(w or self.sw)}"/>')

    # ------------------------------------------------------------------ body
    def _body(self, pose, st):
        if st.body <= 0:
            return
        P = self._px(pose)
        ls, rs = P[kp.L_SH], P[kp.R_SH]
        c = (ls + rs) / 2 + np.array([0, -0.20 * self.scale])
        self._path(f"M{_f(rs[0])},{_f(rs[1])} Q{_f(c[0])},{_f(c[1])} {_f(ls[0])},{_f(ls[1])}", tube=True)
        if st.body >= 2:
            dn = 0.95 * self.scale
            for s in (ls, rs):
                self._path(f"M{_f(s[0])},{_f(s[1])} L{_f(s[0])},{_f(s[1] + dn)}", tube=True)
        for sh, el, wr in ((kp.L_SH, kp.L_EL, kp.L_WR), (kp.R_SH, kp.R_EL, kp.R_WR)):
            self._poly(P[[sh, el, wr]], tube=True)
        for j in (kp.L_SH, kp.R_SH):
            self._dot(P[j], self.sw * 0.95)

    # ------------------------------------------------------------------ head
    def _head_geom(self, pose, face):
        if face is not None:
            oval = self._px(face["oval"])
            c = oval.mean(0)
            r = 0.5 * max(oval[:, 1].max() - oval[:, 1].min(), 1.0) * 0.92
        else:
            c = self._px(pose[kp.NOSE]) + np.array([0, kp.HEAD_DY * self.scale])
            r = kp.HEAD_R * self.scale
        chin = c + np.array([0, r])
        r *= HEAD_SCALE
        return chin - np.array([0, r]), r

    def _channels(self, frame):
        if frame.get("nmm") is not None:
            return N.clean(frame["nmm"]), tuple(frame.get("head") or (0.0, 0.0, 0.0))
        if frame.get("face") is not None:
            return N.from_geometry(geo.features(frame), self.neutral)
        return N.empty(), (0.0, 0.0, 0.0)

    def _head_outline(self, c, r, puff: float, roll: float = 0.0):
        """Head contour as one closed <path>. With puffed cheeks the sides from below the
        nose down to the chin widen (horizontally, in the head frame); forehead, temples and
        the chin tip stay on the circle (see CHEEK_Y / CHEEK_PUFF_R).
        The path is a Catmull-Rom spline through the outline samples, so it passes exactly
        through them: the drawn contour at mouth height moves by CHEEK_PUFF_R * r * puff."""
        n = 96
        ph = np.linspace(0, 2 * np.pi, n, endpoint=False)
        x, y = np.cos(ph), np.sin(ph)                     # head frame, y down, unit radius
        if puff > 0:
            x = x * (1 + _CHEEK_K * puff * _cheek_w(y))
        R = np.array([[math.cos(roll), -math.sin(roll)], [math.sin(roll), math.cos(roll)]])
        P = c + r * (np.stack([x, y], 1) @ R.T)
        d = [f"M{_f(P[0, 0])},{_f(P[0, 1])}"]
        for i in range(n):                                # Catmull-Rom -> cubic Bezier, closed
            p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
            b1, b2 = p1 + (p2 - p0) / 6, p2 - (p3 - p1) / 6
            d.append(f"C{_f(b1[0])},{_f(b1[1])} {_f(b2[0])},{_f(b2[1])} {_f(p2[0])},{_f(p2[1])}")
        self._path(" ".join(d) + " Z", tube=True)

    def _face(self, frame, st):
        pose = frame["pose"]
        c, r = self._head_geom(pose, frame.get("face"))
        ch0, (_, _, roll0) = self._channels(frame) if st.face > 0 else (N.empty(), (0.0, 0.0, 0.0))
        puff0 = float(np.clip(ch0.get("cheekPuff", 0.0) * st.nmm_gain, 0, 1)) if st.face > 0 else 0.0
        self._head_outline(c, r, puff0, roll0 * min(st.nmm_gain, 1.5) * (-1.0 if self.mirror else 1.0))
        cue = frame.get("head_cue")
        if cue == "shake":            # dashed arcs on both sides: head shaking (negation)
            for s in (-1, 1):
                a, m, b = c + r * np.array([s * 1.22, -0.45]), c + r * np.array([s * 1.42, 0.0]), c + r * np.array([s * 1.22, 0.45])
                self._path(f"M{_f(a[0])},{_f(a[1])} Q{_f(m[0])},{_f(m[1])} {_f(b[0])},{_f(b[1])}",
                           color=self.accent, w=self.sw * 0.6, dash="6 6")
        elif cue == "nod":            # dashed arc over the head: nod
            a, m, b = c + r * np.array([-0.5, -1.22]), c + r * np.array([0.0, -1.45]), c + r * np.array([0.5, -1.22])
            self._path(f"M{_f(a[0])},{_f(a[1])} Q{_f(m[0])},{_f(m[1])} {_f(b[0])},{_f(b[1])}",
                       color=self.accent, w=self.sw * 0.6, dash="6 6")
        if st.face <= 0:
            return
        ch, (yaw, pitch, roll) = self._channels(frame)
        self.last_channels, self.last_head = ch, (yaw, pitch, roll)
        g = st.nmm_gain
        v = lambda k: float(np.clip(ch.get(k, 0.0) * g, 0, 1))
        mx = -1.0 if self.mirror else 1.0
        roll_d = roll * min(g, 1.5) * mx
        R = np.array([[math.cos(roll_d), -math.sin(roll_d)], [math.sin(roll_d), math.cos(roll_d)]])
        shift = np.array([math.sin(np.clip(yaw * g, -1.2, 1.2)) * 0.55 * mx,
                          math.sin(np.clip(pitch * g, -1.0, 1.0)) * 0.35])
        P = lambda x, y: c + r * (R @ (np.array([x, y]) + shift))
        w2 = self.sw * 0.8
        aperture = eye_aperture(ch, g)
        brows = brow_pose(ch, g)

        for side, sx in (("Left", 1.0), ("Right", -1.0)):
            sx *= mx                                         # signer's left = viewer's right
            # ---- eyes: aperture + gaze
            o = aperture[side]
            ex, ey, ew = 0.36 * sx, -0.02, 0.19
            h = 0.11 * o
            if h < 0.03:                                     # closed: flat lid
                a, b = P(ex - ew, ey), P(ex + ew, ey)
                self._path(f"M{_f(a[0])},{_f(a[1])} L{_f(b[0])},{_f(b[1])}", w=w2)
            else:
                # lid arc sits above the pupil with a visible gap, so gaze direction reads clearly
                base = ey - 0.10
                a, m, b = P(ex - ew, base), P(ex, base - 2 * h), P(ex + ew, base)
                self._path(f"M{_f(a[0])},{_f(a[1])} Q{_f(m[0])},{_f(m[1])} {_f(b[0])},{_f(b[1])}", w=w2)
                if o > 1.2:                                  # wide eyes: lower lid appears
                    l1, m2, l2 = P(ex - ew, ey + 0.04), P(ex, ey + 0.16), P(ex + ew, ey + 0.04)
                    self._path(f"M{_f(l1[0])},{_f(l1[1])} Q{_f(m2[0])},{_f(m2[1])} {_f(l2[0])},{_f(l2[1])}", w=w2)
                # an open eye always shows its pupil (it used to vanish below o 0.35 - read as a wink)
                gx = (v(f"eyeLookOut{side}") - v(f"eyeLookIn{side}")) * sx
                gy = v(f"eyeLookDown{side}") - v(f"eyeLookUp{side}")
                self._dot(P(ex + 0.13 * gx, ey + 0.01 + 0.07 * gy), max(3.0, 0.075 * r), self.ink)
            # ---- brows: inner/outer ends move separately (left and right together, see brow_pose)
            outer_up, inner_up, pull = brows[side]
            ox, oy = 0.56 * sx, -0.32 - outer_up
            ix, iy = (0.16 - pull) * sx, -0.32 - inner_up
            mid = P((ox + ix) / 2, (oy + iy) / 2 - 0.06)
            a, b = P(ox, oy), P(ix, iy)
            self._path(f"M{_f(a[0])},{_f(a[1])} Q{_f(mid[0])},{_f(mid[1])} {_f(b[0])},{_f(b[1])}")
            # ---- cheek squint: small arc under the eye (only when active)
            if v(f"cheekSquint{side}") > 0.35:
                a, m, b = P(ex - 0.12, ey + 0.17), P(ex, ey + 0.12), P(ex + 0.12, ey + 0.17)
                self._path(f"M{_f(a[0])},{_f(a[1])} Q{_f(m[0])},{_f(m[1])} {_f(b[0])},{_f(b[1])}", w=w2 * 0.8)

        # ---- nose wrinkle (sneer): only when active
        sneer = 0.5 * (v("noseSneerLeft") + v("noseSneerRight"))
        if sneer > 0.25:
            for k in range(2 if sneer < 0.6 else 3):
                yy = 0.06 + 0.07 * k
                a, m, b = P(-0.09, yy), P(0, yy - 0.04), P(0.09, yy)
                self._path(f"M{_f(a[0])},{_f(a[1])} Q{_f(m[0])},{_f(m[1])} {_f(b[0])},{_f(b[1])}", w=w2 * 0.7)

        # ---- mouth
        smile = {s: v(f"mouthSmile{s}") - v(f"mouthFrown{s}") for s in SIDES_}
        stretch = 0.5 * (v("mouthStretchLeft") + v("mouthStretchRight"))
        pucker, funnel = v("mouthPucker"), v("mouthFunnel")
        width = 0.30 * (1 + 0.25 * max(smile.values()) + 0.35 * stretch - 0.5 * pucker - 0.35 * funnel)
        width = max(width, 0.08)
        opening = 0.42 * v("jawOpen") * (1 - 0.8 * v("mouthClose")) + 0.10 * funnel
        cx = 0.12 * (v("mouthLeft") - v("mouthRight")) * mx + 0.06 * (v("jawLeft") - v("jawRight")) * mx
        my = 0.45 + 0.04 * v("mouthShrugLower")
        lc = (cx + width * mx, my - 0.16 * smile["Left"])    # signer's left corner
        rc = (cx - width * mx, my - 0.16 * smile["Right"])
        pressed = max(v("mouthRollLower"), v("mouthRollUpper"), 0.5 * (v("mouthPressLeft") + v("mouthPressRight")))
        if v("cheekPuff") > 0.2:            # air held in the cheeks: the plain closed lip line
            pressed = 0.0
        A, B = P(*rc), P(*lc)
        if max(funnel, pucker) > 0.45 and opening < 0.25:     # rounded "o"/"oo" mouth morpheme
            o_r = 0.05 + 0.10 * funnel
            cc = P(cx, my)
            self._add(f'<ellipse cx="{_f(cc[0])}" cy="{_f(cc[1])}" rx="{_f(o_r * r * 0.9)}" ry="{_f((o_r + 0.04) * r)}" '
                      f'fill="none" stroke="{self.ink}" stroke-width="{_f(w2)}"/>')
            mouth_bottom = my + o_r + 0.04
        elif opening > 0.05:                                  # open mouth: upper + lower lip
            mid_curve = 0.5 * (smile["Left"] + smile["Right"])
            up = P(cx, my - 0.10 * mid_curve - 0.30 * opening - 0.05 * v("mouthUpperUpLeft"))
            lo = P(cx, my - 0.10 * mid_curve + opening * 1.6)
            self._path(f"M{_f(A[0])},{_f(A[1])} Q{_f(up[0])},{_f(up[1])} {_f(B[0])},{_f(B[1])} "
                       f"Q{_f(lo[0])},{_f(lo[1])} {_f(A[0])},{_f(A[1])} Z", w=w2, fill=self.card)
            if v("teethShow") > 0.3:
                t1, t2 = P(cx - width * 0.55, my - 0.02), P(cx + width * 0.55, my - 0.02)
                self._path(f"M{_f(t1[0])},{_f(t1[1])} L{_f(t2[0])},{_f(t2[1])}", w=w2 * 0.6)
            mouth_bottom = my + opening * 0.8
        else:                                                 # closed mouth: one curve
            mid_curve = 0.5 * (smile["Left"] + smile["Right"])
            m = P(cx, my + 0.20 * mid_curve)
            self._path(f"M{_f(A[0])},{_f(A[1])} Q{_f(m[0])},{_f(m[1])} {_f(B[0])},{_f(B[1])}",
                       w=self.sw * (1.25 if pressed > 0.4 else 1.0))
            if pressed > 0.4:                                 # pressed / rolled lips: corner ticks
                for (x0, y0) in (rc, lc):
                    a, b = P(x0, y0 - 0.05), P(x0, y0 + 0.05)
                    self._path(f"M{_f(a[0])},{_f(a[1])} L{_f(b[0])},{_f(b[1])}", w=w2 * 0.7)
            mouth_bottom = my
        if v("lipBite") > 0.4:                                # upper teeth over the lower lip
            tl, tr = P(cx - 0.16, my - 0.02), P(cx + 0.16, my + 0.09)
            self._add(f'<rect x="{_f(min(tl[0], tr[0]))}" y="{_f(min(tl[1], tr[1]))}" width="{_f(abs(tr[0] - tl[0]))}" '
                      f'height="{_f(abs(tr[1] - tl[1]))}" rx="3" fill="{self.card}" stroke="{self.ink}" stroke-width="{_f(w2 * 0.7)}"/>')
        if v("tongueOut") > 0.3:                              # tongue protrudes below the mouth
            L = 0.10 + 0.16 * v("tongueOut")
            a, b = P(cx - 0.09, mouth_bottom - 0.02), P(cx + 0.09, mouth_bottom - 0.02)
            t1, t2 = P(cx - 0.11, mouth_bottom + L), P(cx + 0.11, mouth_bottom + L)
            self._path(f"M{_f(a[0])},{_f(a[1])} C{_f(t1[0])},{_f(t1[1])} {_f(t2[0])},{_f(t2[1])} {_f(b[0])},{_f(b[1])}",
                       w=w2, fill=self.card)
        # puffed cheeks are drawn by the head outline (_head_outline), not by marks on the face

    # ----------------------------------------------------------------- hands
    def _hand(self, pose, hand, side, st):
        wr = kp.L_WR if side == "lh" else kp.R_WR
        if hand is None:
            if st.hand > 0:
                self._dot(self._px(pose[wr]), self.sw * 0.95)
            return
        Hp = self._px(hand)
        s = 1.0
        if st.depth:
            s = 1.0 + 0.6 * float(np.clip(-pose[wr, 2] / 1.2, 0, 1))
            Hp = Hp[0] + (Hp - Hp[0]) * s
        center = Hp[kp.PALM].mean(0)
        trail, prev = self._trail[side], self._speed[side]
        speed = float(np.linalg.norm(center - trail[-1])) if trail else 0.0
        trail.append(center.copy())
        self._speed[side] = 0.6 * prev + 0.4 * speed
        if st.impact and prev > 9 and speed < 2.5:
            self._impact[side] = 5
        if st.motion and len(trail) >= 4:
            pts = np.array(trail)
            if np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() > 14:
                d = pts[-1] - pts[0]
                n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-6)
                if np.dot(n, pts.mean(0) - self.origin) < 0:
                    n = -n
                q = pts + n * 0.16 * self.scale
                self._add(f'<polyline points="{_pts(q)}" fill="none" stroke="{self.accent}" stroke-width="{_f(self.sw * 0.6)}" '
                          f'stroke-linecap="round" stroke-dasharray="7 7"/>')
        if self._impact[side] > 0:
            k = self._impact[side]
            for ang in np.linspace(0, 2 * np.pi, 8, endpoint=False):
                u = np.array([math.cos(ang), math.sin(ang)])
                a, b = center + u * (24 + (5 - k) * 4), center + u * (34 + (5 - k) * 6)
                self._path(f"M{_f(a[0])},{_f(a[1])} L{_f(b[0])},{_f(b[1])}", color=self.accent, w=3)
            self._impact[side] -= 1
        w = self.sw * 0.85 * s
        if st.hand == 1:
            self._dot(center, self.sw * 1.4, self.hand_ink)
            return self._dot(Hp[0], self.sw * 0.95)
        if st.hand == 2:
            lines = [Hp[[0, f[0], f[len(f) // 2], f[-1]]] for f in kp.FINGERS]
            lw = w
        else:
            lines = [Hp[[a, b]] for a, b in kp.HAND_EDGES]
            lw = w * 0.7
        # halo: a card-coloured band under the hand so it stays readable in front of the
        # face or body (where the hand is - chin, cheek, chest - is part of the sign)
        if st.halo:
            for ln in lines:
                self._poly(ln, color=self.card, w=lw + 2 * self.sw * 0.55)
        # palm orientation: filled palm = palm faces the viewer, empty = back of the hand
        # (2-D winding of wrist -> index base -> pinky base; edge-on hands stay empty)
        if st.palm:
            a, b = Hp[5] - Hp[0], Hp[17] - Hp[0]
            cross = float(a[0] * b[1] - a[1] * b[0])
            area = abs(cross) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-6)
            facing = (cross > 0) ^ (side == "lh") ^ self.mirror
            if facing and area > 0.25:
                # stroked with the same colour so it still shows under the finger lines
                self._add(f'<polygon points="{_pts(Hp[kp.PALM])}" fill="{self.accent}" stroke="{self.accent}" '
                          f'stroke-width="{_f(lw * 2.2)}" stroke-linejoin="round" opacity="0.75"/>')
        for ln in lines:
            self._poly(ln, color=self.hand_ink, w=lw)
        if st.hand >= 3:
            for p in Hp[[4, 8, 12, 16, 20]]:
                self._dot(p, 2.5 * s, self.hand_ink)
        if st.hand > 0:
            self._dot(Hp[0], self.sw * 0.95)

    # ------------------------------------------------------------------ API
    def to_svg(self, frame: dict | None, st: Style) -> str:
        self._el, self._n, self._tube = [], 0, []
        self.last_channels = None
        if frame is not None and frame.get("pose") is not None:
            pose = frame["pose"]
            self._body(pose, st)
            self._face(frame, st)
            for side in sorted(("lh", "rh"), key=lambda sd: -pose[kp.L_WR if sd == "lh" else kp.R_WR, 2]):
                if st.hand > 0:
                    self._hand(pose, frame.get(side), side, st)
        m = 10
        if self.black:
            head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.W}" height="{self.H}" '
                    f'viewBox="0 0 {self.W} {self.H}"><rect width="{self.W}" height="{self.H}" fill="#000000"/>')
        else:
            head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.W}" height="{self.H}" '
                    f'viewBox="0 0 {self.W} {self.H}"><rect width="{self.W}" height="{self.H}" fill="{BG}"/>'
                    f'<rect x="{m}" y="{m}" width="{self.W - 2 * m}" height="{self.H - 2 * m}" rx="18" '
                    f'fill="{CARD}" stroke="{EDGE}" stroke-width="2"/>')
        tubes = "".join(o for o, _ in self._tube) + "".join(c for _, c in self._tube)
        return head + tubes + "".join(self._el) + "</svg>"

    def draw(self, frame: dict | None, st: Style) -> tuple[np.ndarray, dict]:
        svg = self.to_svg(frame, st)
        n = self._n
        if resvg_py is None:
            raise RuntimeError("pip install resvg-py")
        png = resvg_py.svg_to_bytes(svg_string=svg)
        img = cv2.imdecode(np.frombuffer(bytes(png), np.uint8), cv2.IMREAD_COLOR)
        if self.neon and self.glow:
            img = neon_glow(img, self.sw)
        card = np.zeros(3, np.int16) if self.black else np.array([0x26, 0x26, 0x26], np.int16)
        inner = img[12:-12, 12:-12].astype(np.int16)
        ink = float((np.abs(inner - card).sum(2) > 30).mean())
        self.last_svg = svg
        return img, {"primitives": n, "ink": ink}


SIDES_ = N.SIDES

# Eye aperture. Face trackers (MediaPipe blendshapes, the source of the dictionary clips) read
# the upper lid following a downward gaze as eyeBlink / eyeSquint: a signer looking down at
# their hands gets blink ~0.4-0.7 on open eyes, slightly different per eye. Amplified by
# nmm_gain, one eye then dropped below the "closed" threshold before the other and the avatar
# appeared to wink (not a KSL marker). So: (1) the part explained by eyeLookDown is removed,
# rescaled so a full blink still closes the eye; (2) both eyes share one aperture unless they
# really differ (a deliberate one-eye closure).
LOOKDOWN_LID = 0.8      # share of eyeLookDown that shows up as blink / squint
WINK_DIFF = 0.6         # aperture difference above which the eyes are drawn separately


def eye_aperture(ch: dict, gain: float) -> dict[str, float]:
    """Drawn eye opening per side (0 closed .. 1 neutral .. 1.6 wide)."""
    v = lambda k: float(np.clip(ch.get(k, 0.0) * gain, 0, 1))
    o = {}
    for s in N.SIDES:
        d = LOOKDOWN_LID * float(np.clip(ch.get(f"eyeLookDown{s}", 0.0), 0, 0.95))
        lid = lambda k: float(np.clip((v(k) - d) / (1 - d), 0, 1))
        o[s] = float(np.clip(1 - 0.95 * lid(f"eyeBlink{s}") - 0.45 * lid(f"eyeSquint{s}")
                             + 0.6 * v(f"eyeWide{s}"), 0, 1.6))
    if abs(o["Left"] - o["Right"]) < WINK_DIFF:
        m = 0.5 * (o["Left"] + o["Right"])
        o = {s: m for s in o}
    return o


# Brows. Grammatical brow markers in KSL (raised: yes/no question, topic; lowered: wh-question,
# negation) use both brows together; the left/right differences in the dictionary clips are
# mostly tracking error (head turned, a hand over the face, slight face asymmetry), so both
# brows share one pose unless one is clearly raised or lowered alone (affect, role shift).
BROW_DIFF = 0.5         # channel difference (after gain) above which the brows move separately


def brow_pose(ch: dict, gain: float) -> dict[str, tuple[float, float, float]]:
    """(outer_up, inner_up, pull) per side, in head radii: how far each brow end rises and
    how far the inner end slides toward the nose."""
    v = lambda k: float(np.clip(ch.get(k, 0.0) * gain, 0, 1))
    up = {s: v(f"browOuterUp{s}") for s in N.SIDES}
    down = {s: v(f"browDown{s}") for s in N.SIDES}
    if abs(up["Left"] - up["Right"]) < BROW_DIFF and abs(down["Left"] - down["Right"]) < BROW_DIFF:
        up = {s: 0.5 * (up["Left"] + up["Right"]) for s in N.SIDES}
        down = {s: 0.5 * (down["Left"] + down["Right"]) for s in N.SIDES}
    inner = v("browInnerUp")
    return {s: (0.30 * up[s] - 0.05 * down[s], 0.30 * inner - 0.14 * down[s], 0.06 * down[s]) for s in N.SIDES}


def neon_glow(img: np.ndarray, sw: float, gain: float = 0.6) -> np.ndarray:
    """Soft halo around bright lines (additive, saturating)."""
    sig = max(1.5, sw * 0.7)
    blur = cv2.GaussianBlur(img, (0, 0), sig).astype(np.float32)
    return np.clip(img.astype(np.float32) + gain * blur, 0, 255).astype(np.uint8)


def cycle(style: Style, field: str) -> Style:
    limits = {"hand": 4, "body": 3, "face": 2}
    return replace(style, **{field: (getattr(style, field) + 1) % limits[field]})
