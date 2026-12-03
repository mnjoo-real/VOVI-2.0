"""VOVI avatar characters for the video: the HUD's own SvgRenderer (vovi_hud/sign/svgrender.py)
with per-role colours, plus thin overlays drawn here (shirt, badge, VOVI glasses).

The renderer itself is not modified: RoleRenderer only overrides its colour properties, and the
character's SVG elements are taken from the renderer's own element lists after to_svg().
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

import signs  # noqa: F401  (puts the repo root on sys.path)
from draw import C, f, group, path, rect, circle, line
from vovi_hud.sign import keypoints as kp
from vovi_hud.sign import mouthing as M
from vovi_hud.sign.player import REST
from vovi_hud.sign.svgrender import HEAD_SCALE, PRESETS, SvgRenderer

HEAD_R_FIXED = 0.29

ROLES = {
    # ink = face / body lines, hand = hands (sign carrier), accent = joints / palm, shirt = clothing tint
    "patient": dict(ink="#F4F6F8", hand=C["mint"], accent=C["mint"], shirt=C["mint"]),
    "reception": dict(ink="#F4F6F8", hand="#F4F6F8", accent=C["blue"], shirt=C["blue"]),
    "nurse": dict(ink="#F4F6F8", hand="#F4F6F8", accent=C["nurse"], shirt=C["nurse"]),
    "extra": dict(ink="#5A6472", hand="#5A6472", accent="#5A6472", shirt="#2A3340"),
    "neon": dict(ink=C["neon_ink"], hand=C["neon_hand"], accent=C["neon_acc"], shirt=None),
}


class RoleRenderer(SvgRenderer):
    def __init__(self, w, h, role: str, card: str):
        super().__init__(w, h)
        self.role = ROLES[role]
        self._card = card

    @property
    def card(self):
        return self._card

    def _head_geom(self, pose, face):
        """Same as SvgRenderer._head_geom, but one fixed head size: clips with face tracking
        (공유마당 avatar clips) and without (recognition clips, rest pose) otherwise differ by ~20 %
        and the head would pop between signs. 0.29 = median face-derived radius of the clips used."""
        if face is not None:
            c = self._px(face["oval"]).mean(0)
        else:
            c = self._px(pose[kp.NOSE]) + np.array([0, kp.HEAD_DY * self.scale])
        r = HEAD_R_FIXED * self.scale
        chin = c + np.array([0, r])
        r *= HEAD_SCALE
        return chin - np.array([0, r]), r

    @property
    def ink(self):
        return self.role["ink"]

    @property
    def hand_ink(self):
        return self.role["hand"]

    @property
    def accent(self):
        return self.role["accent"]


class Character:
    """One on-screen person. svg() returns a <g> placed with its box's top-left at (x, y)."""

    def __init__(self, role: str, w: int = 600, h: int = 660, card: str = C["bg"], body: int = 2):
        self.role = role
        self.w, self.h = w, h
        self.r = RoleRenderer(w, h, role, card)
        self.st = replace(PRESETS["sketch"], body=body, motion=False)

    # ------------------------------------------------------------ geometry
    def head(self, frame):
        """Head centre / radius / yaw-pitch offset in box pixels (svgrender._face geometry)."""
        c, r = self.r._head_geom(frame["pose"], frame.get("face"))
        yaw, pitch, roll = self.r.last_head
        g = self.st.nmm_gain
        shift = np.array([math.sin(np.clip(yaw * g, -1.2, 1.2)) * 0.55, math.sin(np.clip(pitch * g, -1.0, 1.0)) * 0.35])
        return c, r, shift

    # ------------------------------------------------------------ overlays
    def _shirt(self, frame, op=1.0, y_bot=None):
        col = ROLES[self.role]["shirt"]
        if not col:
            return ""
        s = self.r.scale
        P = self.r._px(frame["pose"])
        ls, rs = P[kp.L_SH], P[kp.R_SH]          # signer's left = viewer's right
        mid = (ls + rs) / 2
        y_bot = self.h + 400 if y_bot is None else y_bot
        d = (f"M{f(rs[0] - 0.10 * s)},{f(rs[1] + 0.02 * s)} "
             f"Q{f(mid[0])},{f(mid[1] - 0.22 * s)} {f(ls[0] + 0.10 * s)},{f(ls[1] + 0.02 * s)} "
             f"Q{f(ls[0] + 0.26 * s)},{f(ls[1] + 0.15 * s)} {f(ls[0] + 0.22 * s)},{f(y_bot)} "
             f"L{f(rs[0] - 0.22 * s)},{f(y_bot)} Q{f(rs[0] - 0.26 * s)},{f(rs[1] + 0.15 * s)} "
             f"{f(rs[0] - 0.10 * s)},{f(rs[1] + 0.02 * s)} Z")
        out = path(d, "none", 0, fill=col, op=0.16 * op)
        # collar (V)
        nk = mid + np.array([0, -0.08 * s])
        out += path(f"M{f(nk[0] - 0.16 * s)},{f(nk[1])} L{f(nk[0])},{f(nk[1] + 0.26 * s)} L{f(nk[0] + 0.16 * s)},{f(nk[1])}",
                    col, max(3, s * 0.018), op=0.55 * op)
        if self.role in ("reception", "nurse"):       # staff ID badge on the chest
            bx, by = mid[0] - 0.36 * s, mid[1] + 0.34 * s
            bw, bh = 0.22 * s, 0.28 * s
            out += line(bx + bw / 2, mid[1] + 0.02 * s, bx + bw / 2, by, col, 2, op=0.7 * op)
            out += rect(bx, by, bw, bh, rx=6, fill=C["bg2"], stroke=col, sw=2.5, op=op)
            cx, cy, k = bx + bw / 2, by + bh * 0.42, bw * 0.16           # medical cross
            out += rect(cx - k / 2.6, cy - k, k / 1.3, 2 * k, fill=col, op=op) + rect(cx - k, cy - k / 2.6, 2 * k, k / 1.3, fill=col, op=op)
            out += rect(bx + bw * 0.2, by + bh * 0.78, bw * 0.6, 3, fill=col, op=0.6 * op)
        return out

    def _glasses(self, frame, kind: str, op=1.0, glow=0.0):
        """VOVI glasses on the face. kind: 'deaf' (display module + motors) | 'hearing' (camera + see-through OLED)."""
        if not kind or op <= 0.001:
            return ""
        c, r, shift = self.head(frame)
        P = lambda x, y: c + r * (np.array([x, y]) + shift)
        col = C["mint"] if kind == "deaf" else C["lblue"]
        sw = max(3.0, r * 0.06)
        out = ""
        for sx in (-1, 1):
            p = P(0.36 * sx, -0.03)
            w, h = 0.46 * r, 0.32 * r
            fill = "#53E4C5" if kind == "deaf" else "#8DB4EC"
            out += rect(p[0] - w / 2, p[1] - h / 2, w, h, rx=h * 0.35, fill=fill, stroke=col, sw=sw,
                        extra='fill-opacity="0.10"')
        a, b = P(-0.13, -0.05), P(0.13, -0.05)
        out += path(f"M{f(a[0])},{f(a[1])} Q{f(c[0] + r * shift[0])},{f(a[1] - 0.06 * r)} {f(b[0])},{f(b[1])}", col, sw)
        for sx in (-1, 1):                                   # temples to the head outline
            e1 = P(0.59 * sx, -0.07)
            e2 = c + r * np.array([0.98 * sx, -0.10])
            out += line(e1[0], e1[1], e2[0], e2[1], col, sw)
        if kind == "deaf":                                  # display module over the signer's right eye (viewer's left)
            p = P(-0.36, -0.03)
            dw, dh = 0.24 * r, 0.16 * r
            out += rect(p[0] - dw / 2 - 0.05 * r, p[1] - 0.30 * r, dw, dh, rx=3, fill=C["mint"], op=0.85)
            if glow > 0:
                out += circle(p[0] - 0.05 * r, p[1] - 0.22 * r, 0.25 * r, fill=C["mint"], op=0.35 * glow,
                              ).replace("/>", ' filter="url(#softglow)"/>')
        else:                                               # camera at the bridge, facing the signer
            p = P(0.0, -0.20)
            out += circle(p[0], p[1], 0.075 * r, fill=C["bg"], stroke=C["lblue"], sw=sw * 0.9)
            out += circle(p[0], p[1], 0.03 * r, fill=C["lblue"])
            if glow > 0:
                out += circle(p[0], p[1], 0.16 * r, fill=C["lblue"], op=0.4 * glow).replace("/>", ' filter="url(#softglow)"/>')
        return group(out, op)

    # ------------------------------------------------------------ main
    def svg(self, frame, x, y, s=1.0, op=1.0, glasses: str | None = None, glasses_op=1.0, glow=0.0,
            shirt=True, extra_inside: str = "", shirt_bot=None) -> str:
        if op <= 0.001:
            return ""
        frame = frame or REST
        self.r.to_svg(frame, self.st)
        body = ("".join(o for o, _ in self.r._tube) + "".join(c for _, c in self.r._tube) + "".join(self.r._el))
        under = self._shirt(frame, y_bot=shirt_bot) if shirt else ""
        over = self._glasses(frame, glasses, glasses_op, glow) if glasses else ""
        return group(under + body + over + extra_inside, op, x, y, s)

    def eyes_px(self, frame=None, x=0, y=0, s=1.0):
        """Point between the eyes in scene pixels (where the glasses sit)."""
        self.r.to_svg(frame or REST, self.st)
        c, r, shift = self.head(frame or REST)
        m = c + r * (np.array([0.0, -0.03]) + shift)
        return x + m[0] * s, y + m[1] * s

    def mouth_px(self, frame, x=0, y=0, s=1.0):
        """Mouth position in scene pixels (for speech waves)."""
        self.r.to_svg(frame or REST, self.st)
        c, r, shift = self.head(frame or REST)
        m = c + r * (np.array([0.0, 0.45]) + shift)
        return x + m[0] * s, y + m[1] * s, r * s


# ------------------------------------------------------------ idle motion
def idle(t: float, base: dict | None = None, seed: float = 0.0, blink=True, look=(0.0, 0.0)) -> dict:
    """Rest pose with breathing, small sway and blinks (so a still character looks alive)."""
    b = dict(base or REST)
    pose = b["pose"].copy()
    br = 0.012 * math.sin(2 * math.pi * (t * 0.25 + seed))
    pose[:, 1] += br
    pose[[kp.L_EL, kp.L_WR], 0] += 0.01 * math.sin(2 * math.pi * (t * 0.2 + seed))
    pose[[kp.R_EL, kp.R_WR], 0] -= 0.01 * math.sin(2 * math.pi * (t * 0.2 + seed + 0.3))
    b["pose"] = pose
    for side in ("lh", "rh"):
        if b.get(side) is not None:
            h = b[side].copy()
            h[:, 1] += br
            b[side] = h
    nmm = dict(b.get("nmm") or {})
    if blink:
        ph = (t + seed * 3.7) % 3.9
        if ph < 0.16:
            v = math.sin(math.pi * ph / 0.16)
            nmm["eyeBlinkLeft"] = nmm["eyeBlinkRight"] = v
    b["nmm"] = nmm
    y0, p0, r0 = b.get("head") or (0.0, 0.0, 0.0)
    b["head"] = (y0 + look[0], p0 + look[1], r0)
    return b


def speaking(t: float, text: str, t0: float, dur: float, base: dict | None = None, seed=0.0, look=(0.0, 0.0)) -> dict:
    """Idle + Korean mouthing (vovi_hud.sign.mouthing) while saying `text` from t0 for dur seconds."""
    fr = idle(t, base, seed, look=look)
    u = (t - t0) / dur
    if 0 <= u < 1:
        word = "".join(ch for ch in text if "가" <= ch <= "힣")
        ch = M.channels(word, u * M.SPAN * 0.999, "ko") if hasattr(M, "SPAN") else M.channels(word, u, "ko")
        if ch:
            nmm = dict(fr["nmm"])
            nmm.update(ch)
            fr["nmm"] = nmm
    return fr


def blend_idle(frame: dict, t: float, seed=0.0) -> dict:
    """A signing frame + blinks only (signing clips carry their own face)."""
    return frame
