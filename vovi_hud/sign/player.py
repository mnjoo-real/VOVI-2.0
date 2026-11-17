"""Plays a queue of sign tokens frame by frame with smooth transitions and
sentence-level grammatical non-manual markers (grammar.py).

Real-time constraint: signing is slower than speech, so the queue would grow
without bound in a meeting. When queued signing exceeds `max_lag` seconds the
player drops the oldest *sentences* and jumps to the newest one (the caption
still shows the full text), keeping the sign output close to "now".

Grammar timing:
    negation     -> a lead-in item (face/head only) before the first manual sign
    conditional  -> conditional-clause NMM on its signs, then a short pause (휴지)
    sentence type -> envelope over the main clause (question brows, final nod, ...)
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass

import numpy as np

from . import grammar as G
from . import intensity
from . import timing
from .grammar_en import NEG as _NEG_EN

NEG_WORDS = _NEG_EN | {"not"}
from . import keypoints as kp
from . import mouthing as M
from . import nmm as N
from . import nonmanual as geo
from .gloss import GlossToken

TRANSITION_FRAMES = 5
FS_HOLD_S = 0.45        # fingerspelled letter without a clip: show a card this long
TEXT_CARD_S = 0.9       # word without a sign: show a text card this long
REST_S = 0.5            # after the last sign: ease back to the rest pose over this long


def rest_frame() -> dict:
    """The one rest pose: arms down, hands at the sides, neutral face, head straight.
    Shown at start-up and returned to after every sentence, so the idle avatar is always
    the same (not the last frame of whichever clip happened to end the sentence)."""
    pose = np.zeros((33, 3), np.float32)
    pose[kp.L_SH], pose[kp.R_SH] = [0.5, 0, 0], [-0.5, 0, 0]
    pose[kp.L_EL], pose[kp.R_EL] = [0.78, 0.52, 0], [-0.78, 0.52, 0]
    pose[kp.L_WR], pose[kp.R_WR] = [0.82, 1.0, 0], [-0.82, 1.0, 0]
    pose[kp.NOSE] = [0, kp.REST_NOSE_Y, 0]
    return {"pose": pose, "lh": None, "rh": None, "face": None, "nmm": None, "head": None}


REST = rest_frame()


def toward_rest(a: dict, t: float) -> dict:
    """Frame between `a` and the rest pose (t=0 -> a, t=1 -> rest). Hands and face ride
    along with their wrist / nose instead of snapping away half-way, the face relaxes to
    neutral, and they are dropped only at the end."""
    t = float(np.clip(t, 0.0, 1.0))
    if t >= 1.0:
        return REST
    e = t * t * (3 - 2 * t)                                  # smoothstep
    pose = a["pose"] + (REST["pose"] - a["pose"]) * e
    out = {"pose": pose, "face": None}
    for side, wr in (("lh", kp.L_WR), ("rh", kp.R_WR)):
        h = a.get(side)
        out[side] = None if h is None else h + (pose[wr] - a["pose"][wr])
    if a.get("face") is not None:     # shrink/move the face onto the rest head (no size pop at the end)
        oval = a["face"]["oval"][:, :2]
        c0 = oval.mean(0)
        r0 = max(0.5 * (oval[:, 1].max() - oval[:, 1].min()) * 0.92, 1e-3)
        c1, r1 = pose[kp.NOSE, :2] + np.array([0.0, kp.HEAD_DY]), kp.HEAD_R   # svgrender head without a face
        c, r = c0 + (c1 - c0) * e, r0 + (r1 - r0) * e
        def move(v):
            v = v.copy()
            v[:, :2] = c + (v[:, :2] - c0) * (r / r0)
            return v
        out["face"] = {g: move(v) for g, v in a["face"].items()}
    base = a.get("nmm")
    if base is None and a.get("face") is not None:
        base, _ = N.from_geometry(geo.features(a), geo.NEUTRAL)
    out["nmm"] = None if base is None else {k: v * (1 - e) for k, v in N.clean(base).items()}
    out["head"] = tuple(v * (1 - e) for v in (a.get("head") or (0.0, 0.0, 0.0)))
    return out


@dataclass
class _Item:
    token: GlossToken | None      # None = grammar-only item (negation lead-in, pause)
    frames: list[dict]
    duration: float
    sentence_id: int
    grammar: G.Grammar | None = None
    part: str = "main"            # lead | cond | pause | main
    offset: float = 0.0           # start of this item inside its part
    part_total: float = 1.0       # duration of the whole part
    kind_from: float = 0.0        # sentence-type marker onset inside the part (0..1)
    neg_from: float | None = 0.0  # head-shake onset inside the part (None: no negation here)
    stretch: float = 1.0          # playback time scale (intensity: >1 slower / held)
    onset: float = 0.0            # movement onset inside the sign (0..1, after the initial hold)
    move_end: float = 1.0         # start of the final hold (0..1)
    hand: int = 16                # dominant wrist index (keypoints)
    hand_mean: object = None      # its mean position over the sign (head mirroring)


class SignPlayer:
    def __init__(self, fps: float = 25.0, max_lag: float = 8.0, speed: float = 1.0):
        self.fps = fps
        self.max_lag = max_lag
        self.speed = speed
        self.amplify = 1.0
        self.grammar_on = True
        self.mouthing_on = True       # Korean word mouth shapes over sign / text-card items
        self.lang = "ko"              # mouthing language (ko | en)
        self.queue: deque[_Item] = deque()
        self.cur: _Item | None = None
        self.t0 = 0.0
        self.last_frame: dict = REST
        self._trans_from: dict | None = None
        self._rest_from: dict | None = None    # frame the return to rest started from
        self._rest_t0 = 0.0
        self.dropped = 0
        self.on_start = None  # callback(sentence_id, wall_time) when a sentence starts
        self.current_grammar: G.Grammar | None = None

    def queued_seconds(self) -> float:
        rest = sum(i.duration for i in self.queue)
        if self.cur is not None:
            rest += max(0.0, self.cur.duration - (time.monotonic() - self.t0))
        return rest / self.speed

    def enqueue(self, tokens: list[GlossToken], sentence_id: int, grammar: G.Grammar | None = None) -> None:
        g = grammar if self.grammar_on else None
        items: list[_Item] = []
        k = self.amplify * (G.AMPLIFY.get(g.kind, 1.0) if g else 1.0)
        last = max((n for n, t in enumerate(tokens) if t.clip is not None), default=-1)
        for n, tok in enumerate(tokens):
            ki = getattr(tok, "intensity", 1.0)
            if tok.clip is not None:          # holds / path / phrase-final release: timing.py
                sh = timing.shape(kp.amplify(tok.clip.frames, k), tok.clip.fps, ki, final=n == last,
                                  holds=self.lang == "en")
                frames, stretch = sh.frames, sh.stretch
                dur = len(frames) / tok.clip.fps * stretch
                W = np.stack([f["pose"][sh.hand, :2] for f in frames])
                extra = dict(onset=sh.onset, move_end=sh.move_end, hand=sh.hand, hand_mean=W.mean(0))
            else:
                frames, dur, stretch, extra = [], (FS_HOLD_S if tok.kind == "fs" else TEXT_CARD_S), 1.0, {}
            part = "cond" if (g and g.cond_end is not None and tok.pos < g.cond_end) else "main"
            items.append(_Item(tok, frames, dur, sentence_id, g, part, stretch=stretch, **extra))
        if g and not items and (g.kind != "declarative" or g.negation):
            items.append(_Item(None, [], 1.2, sentence_id, g, "main"))   # no sign found: show the grammar alone
        if g and g.cond_end is not None and any(i.part == "cond" for i in items):
            last = max(n for n, i in enumerate(items) if i.part == "cond")
            items.insert(last + 1, _Item(None, [], G.COND_PAUSE_S, sentence_id, g, "pause"))
        asl = g is not None and g.lang == "en"
        if g and g.negation and not asl:     # KSL: negative face/head starts before the hands
            items.insert(0, _Item(None, [], G.NEG_LEAD_S, sentence_id, g, "lead"))
        for part in ("lead", "cond", "pause", "main"):  # offsets for the per-part envelope
            sel = [i for i in items if i.part == part]
            total = sum(i.duration for i in sel) or 1.0
            acc = 0.0
            for i in sel:
                i.offset, i.part_total = acc, total
                acc += i.duration
            if asl and sel:
                self._asl_scope(g, part, sel, total)
        self.queue.extend(items)
        while self.queued_seconds() > self.max_lag and self.queue:   # latency control
            oldest, newest = self.queue[0].sentence_id, self.queue[-1].sentence_id
            if oldest == newest:
                break
            while self.queue and self.queue[0].sentence_id == oldest:
                self.queue.popleft()
                self.dropped += 1

    @staticmethod
    def _asl_scope(g: G.Grammar, part: str, sel: list[_Item], total: float) -> None:
        """ASL marker scope: head shake from the negator to the end of its clause; wh-furrow
        on the last two signs of a question longer than three signs (see grammar.py)."""
        neg_i = next((n for n, i in enumerate(sel) if i.token is not None
                      and (i.token.source or "").lower() in NEG_WORDS), None)
        if g.negation:
            if neg_i is not None:
                neg_from = sel[neg_i].offset / total
            else:   # negation detected but no negator token in this part
                neg_from = 0.0 if part == "main" and not any(
                    i.part == "cond" for i in sel) and g.cond_end is None else None
        else:
            neg_from = None
        kind_from = 0.0
        if part == "main" and g.kind == "wh_question" and len(sel) > 3:
            kind_from = sel[-2].offset / total
        for i in sel:
            i.neg_from, i.kind_from = neg_from, kind_from

    def clear(self) -> None:
        self.queue.clear()
        self.cur = None

    def _next(self, now: float) -> None:
        prev = self.cur
        self.cur = self.queue.popleft() if self.queue else None
        self.t0 = now
        self._trans_from = self.last_frame
        if self.cur is not None:
            self.current_grammar = self.cur.grammar
        if self.cur and self.on_start and (prev is None or prev.sentence_id != self.cur.sentence_id):
            self.on_start(self.cur.sentence_id, now)

    def _mouth(self, item: _Item, t_in: float) -> dict | None:
        tok = item.token
        if not self.mouthing_on or tok is None or tok.kind not in ("sign", "text"):
            return None
        return M.channels(tok.source or tok.label, t_in / max(item.duration, 1e-3), self.lang)

    def _apply_grammar(self, frame: dict, item: _Item, t_in: float, now: float) -> dict:
        """clip face -> mouthing replaces the mouth -> sentence grammar markers on top."""
        g = item.grammar
        mouth = self._mouth(item, t_in)
        tok = item.token
        u_sign = t_in / max(item.duration, 1e-3)
        fx = (intensity.face(tok.intensity, u_sign, self.lang, item.onset)
              if tok is not None and tok.kind == "sign" else None)
        hx = (0.0, 0.0, 0.0)
        if fx is not None and item.hand_mean is not None:
            off = frame["pose"][item.hand, :2] - item.hand_mean
            hx = intensity.head(tok.intensity, u_sign, self.lang, item.onset, item.move_end,
                                (float(off[0]), float(off[1])))
        if (g is None or item.part == "pause") and mouth is None and fx is None:
            return frame
        base = frame.get("nmm")
        head = frame.get("head")
        if base is None and frame.get("face") is not None:   # keep the clip's own face (geometry)
            base, head = N.from_geometry(geo.features(frame), geo.NEUTRAL)
        merged = N.clean(base)
        if mouth is not None:
            for k2 in M.MOUTH_KEYS:
                merged[k2] = mouth.get(k2, 0.0)
        if fx is not None:          # degree mouth morpheme replaces mouthing; eyes/brows add on
            for k2, v in fx.items():
                merged[k2] = v if k2 in M.MOUTH_KEYS else max(merged.get(k2, 0.0), v)
        if g is None or item.part == "pause":
            y, p, r = head or (0.0, 0.0, 0.0)
            out = dict(frame)
            out["nmm"], out["head"] = merged, (y + hx[0], p + hx[1], r + hx[2])
            return out
        u = (item.offset + t_in) / max(item.part_total, 1e-3)
        ch, (dy, dp, dr), cue = G.overlay(g, u, now, item.part, item.kind_from, item.neg_from)
        for k2, v in ch.items():
            merged[k2] = max(merged.get(k2, 0.0), v)
        y, p, r = head or (0.0, 0.0, 0.0)
        out = dict(frame)
        out["nmm"], out["head"], out["head_cue"] = merged, (y + dy + hx[0], p + dp + hx[1], r + dr + hx[2]), cue
        return out

    def tick(self) -> tuple[dict | None, GlossToken | None, bool]:
        """Returns (frame to draw, current token, is_new_token)."""
        now = time.monotonic()
        new = False
        if self.cur is None or (now - self.t0) * self.speed >= self.cur.duration:
            self._next(now)
            new = self.cur is not None and self.cur.token is not None
        if self.cur is None:                  # idle: ease back to the rest pose, then hold it
            self.current_grammar = None
            if self.last_frame is not REST:
                if self._rest_from is None:
                    self._rest_from, self._rest_t0 = self.last_frame, now
                self.last_frame = toward_rest(self._rest_from, (now - self._rest_t0) / REST_S)
            if self.last_frame is REST:
                self._rest_from = None
            return self.last_frame, None, False
        self._rest_from = None
        t_in = (now - self.t0) * self.speed
        if not self.cur.frames:  # card / grammar-only item: hold the previous pose
            return self._apply_grammar(self.last_frame, self.cur, t_in, now), self.cur.token, new
        fps = (self.cur.token.clip.fps if self.cur.token and self.cur.token.clip else self.fps) / self.cur.stretch
        i = min(int(t_in * fps), len(self.cur.frames) - 1)
        frame = self.cur.frames[i]
        if self._trans_from is not None and i < TRANSITION_FRAMES:
            frame = kp.lerp(self._trans_from, frame, (i + 1) / (TRANSITION_FRAMES + 1))
        self.last_frame = frame
        return self._apply_grammar(frame, self.cur, t_in, now), self.cur.token, new
