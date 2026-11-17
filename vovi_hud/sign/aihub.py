"""Import AI-Hub 「수어 영상」 keypoints (OpenPose JSON) into the VoVi sign dictionary.

    python -m vovi_hud.sign.aihub <AI-Hub folder> [--words 회의 안녕하세요 ...] [--view F]
                                  [--signer REAL01] [--include-sentences] [--limit 200] [--dry-run]

<AI-Hub folder> is searched recursively. It may contain the extracted folders or the
original .zip archives (read in place, no need to unzip ~100 GB):
    NIA_SL_WORD0001_REAL01_F/NIA_SL_WORD0001_REAL01_F_000000000000_keypoints.json  (one per frame)
    NIA_SL_WORD0001_REAL01_F_morpheme.json   {"metaData": {...}, "data": [{"start", "end",
                                               "attributes": [{"name": "<gloss>"}]}]}
Only the views/signers you ask for are read.

Per video
    1. OpenPose BODY_25 / hand 21 / face 70 -> VoVi frame (keypoints.py): MediaPipe-33 pose,
       hands (same 21-point topology), face groups (dlib-68 points mapped onto the FaceMesh
       groups the renderer uses; the face oval is fitted from jaw + brows).
       Low-confidence joints are dropped, gaps <= 0.3 s interpolated, then 3-frame smoothing.
    2. Normalised once per clip (median shoulder midpoint / width), so the body does not jitter.
    3. Face channels: the frames before the sign starts are this signer's neutral face, so the
       non-manual channels are measured as deviations from *their* resting face.
    4. Each morpheme segment [start - 0.15 s, end + 0.15 s] becomes one clip; WORD videos give
       one clip per word. Sentence videos (SEN) add vocabulary only with --include-sentences,
       and never replace a word-video clip.
Signer choice: --signer, otherwise the signer whose hands were tracked best.
"""
from __future__ import annotations

import argparse
import json
import re
import warnings
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np

from . import keypoints as kp
from . import nmm as N
from . import nonmanual as geo
from .dictionary import SignClip, SignDictionary, reindex, safe_name

FPS = 30.0
CONF = 0.1            # joint confidence below this = not detected
HAND_CONF = 0.25      # mean hand confidence below this = hand not detected
MAX_GAP_S = 0.3
PAD_S = 0.15
DEADZONE = 0.3        # face channels below this are noise for dlib-68 points
ROBUST = ("browInnerUp", "browOuterUpLeft", "browOuterUpRight", "browDownLeft", "browDownRight",
          "eyeWideLeft", "eyeWideRight", "eyeSquintLeft", "eyeSquintRight", "jawOpen")

# OpenPose BODY_25 -> MediaPipe Pose 33
BODY25 = {"nose": 0, "neck": 1, "r_sh": 2, "r_el": 3, "r_wr": 4, "l_sh": 5, "l_el": 6, "l_wr": 7,
          "mid_hip": 8, "r_hip": 9, "l_hip": 12, "r_eye": 15, "l_eye": 16, "r_ear": 17, "l_ear": 18}
POSE_MAP = {0: "nose", 2: "l_eye", 1: "l_eye", 3: "l_eye", 5: "r_eye", 4: "r_eye", 6: "r_eye",
            7: "l_ear", 8: "r_ear", 11: "l_sh", 12: "r_sh", 13: "l_el", 14: "r_el", 15: "l_wr", 16: "r_wr",
            23: "l_hip", 24: "r_hip", 25: "l_hip", 27: "l_hip", 29: "l_hip", 31: "l_hip",
            26: "r_hip", 28: "r_hip", 30: "r_hip", 32: "r_hip"}
# MediaPipe hand-related pose points (17-22) and mouth (9, 10) come from the hand / face keypoints
POSE_FROM_HAND = {17: ("lh", 17), 19: ("lh", 5), 21: ("lh", 2), 18: ("rh", 17), 20: ("rh", 5), 22: ("rh", 2)}

# dlib-68 (OpenPose face) -> VoVi FaceMesh groups (same point order as keypoints.FACE_GROUPS).
# OpenPose / dlib "right" = the person's right, like FaceMesh 33 = the signer's right eye.
FACE_MAP = {
    "brow_l": [22, 23, 24, 25, 26],
    "brow_r": [17, 18, 19, 20, 21],
    "eye_l": [42, 43, 44, 45, 46, 47],
    "eye_r": [36, 37, 38, 39, 40, 41],
    "lips_out": [48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59],
    "lips_in": [60, 61, 62, 63, 64, 65, 66, 67],
    "nose": [30],
}

NAME_RE = re.compile(r"(NIA_SL_(WORD|SEN|FS)\d+_(REAL\d+|SYN\d+)_([FUDLR]))")
FRAME_RE = re.compile(r"_(\d{12})_keypoints\.json$")


# ------------------------------------------------------------------ file access
class Source:
    """Files in a folder tree, including members of .zip archives found in it."""

    def __init__(self, root: Path):
        self.root = root
        self.zips: dict[Path, zipfile.ZipFile] = {}

    def walk(self):
        for p in sorted(self.root.rglob("*")):
            if p.suffix.lower() == ".zip":
                z = self.zips.setdefault(p, zipfile.ZipFile(p))
                for name in z.namelist():
                    if name.endswith(".json"):
                        yield (p, name), name
            elif p.suffix == ".json":
                yield (None, p), str(p)

    def read(self, ref) -> dict:
        z, name = ref
        raw = self.zips[z].read(name) if z is not None else Path(name).read_bytes()
        for enc in ("utf-8-sig", "cp949"):
            try:
                return json.loads(raw.decode(enc))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
        raise ValueError(f"cannot decode {name}")


def index(src: Source, view: str):
    """video name -> sorted frame refs, and video name -> morpheme ref."""
    frames: dict[str, list] = defaultdict(list)
    morph: dict[str, object] = {}
    for ref, name in src.walk():
        m = NAME_RE.search(Path(name).name) or NAME_RE.search(name)
        if not m or m.group(4) != view:
            continue
        vid = m.group(1)
        if name.endswith("_morpheme.json"):
            morph[vid] = ref
        else:
            f = FRAME_RE.search(name)
            if f:
                frames[vid].append((int(f.group(1)), ref))
    return {v: [r for _, r in sorted(fr)] for v, fr in frames.items()}, morph


def morphemes(d: dict) -> list[tuple[float, float, str]]:
    out = []
    for seg in d.get("data", []):
        names = [a.get("name", "") for a in seg.get("attributes", []) if a.get("name")]
        if names and seg.get("end", 0) > seg.get("start", 0):
            out.append((float(seg["start"]), float(seg["end"]), names[0].strip()))
    return out


# ------------------------------------------------------------------ conversion
def _pts(person: dict, key: str, n: int) -> np.ndarray | None:
    """(n, 3) array of x, y, confidence; None if absent."""
    v = None
    for k, val in person.items():
        if k.endswith(key):
            v = val
            break
    if not v:
        return None
    a = np.asarray(v, np.float32)
    if len(a) == n * 3:
        return a.reshape(n, 3)
    if len(a) == n * 4:   # 3-D variant: x, y, z, c -> drop z
        a = a.reshape(n, 4)
        return a[:, [0, 1, 3]]
    return None


def _person(d: dict) -> dict | None:
    p = d.get("people")
    if isinstance(p, list):
        p = p[0] if p else None
    return p if isinstance(p, dict) else None


def raw_frame(d: dict) -> dict | None:
    """One OpenPose frame -> pixel-space arrays with NaN for undetected points."""
    p = _person(d)
    if p is None:
        return None
    body = _pts(p, "pose_keypoints_2d", 25)
    if body is None:
        return None
    out = {}

    def clean(a, conf=CONF):
        b = a[:, :2].copy()
        b[a[:, 2] < conf] = np.nan
        b[(a[:, 0] == 0) & (a[:, 1] == 0)] = np.nan   # some exports mark misses as (0, 0) with conf 1
        return b
    out["body"] = clean(body)
    for side, key in (("lh", "hand_left_keypoints_2d"), ("rh", "hand_right_keypoints_2d")):
        h = _pts(p, key, 21)
        out[side] = clean(h) if h is not None and float(h[:, 2].mean()) >= HAND_CONF else None
        out[side + "_conf"] = float(h[:, 2].mean()) if h is not None else 0.0
    f = _pts(p, "face_keypoints_2d", 70)
    out["face"] = clean(f) if f is not None and float(f[:68, 2].mean()) >= 0.3 else None
    return out


def _fill(series: list[np.ndarray | None], shape, max_gap: int) -> list[np.ndarray | None]:
    """Linear interpolation over gaps (whole-array None or per-point NaN) up to max_gap frames."""
    n = len(series)
    arr = np.full((n,) + shape, np.nan, np.float32)
    for i, s in enumerate(series):
        if s is not None:
            arr[i] = s
    flat = arr.reshape(n, -1)
    t = np.arange(n)
    for j in range(flat.shape[1]):
        col = flat[:, j]
        ok = ~np.isnan(col)
        if ok.sum() < 2:
            continue
        interp = np.interp(t, t[ok], col[ok])
        # only fill gaps that are short and inside the detected range
        idx = np.flatnonzero(ok)
        for a, b in zip(idx[:-1], idx[1:]):
            if 1 < b - a <= max_gap + 1:
                col[a + 1:b] = interp[a + 1:b]
    # light temporal smoothing (3-frame centred mean, NaN-aware)
    sm = flat.copy()
    for i in range(n):
        win = flat[max(0, i - 1):i + 2]
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            m = np.nanmean(win, 0)
        keep = ~np.isnan(flat[i])
        sm[i, keep] = m[keep]
    arr = sm.reshape(arr.shape)
    out = []
    for i in range(n):
        out.append(None if np.isnan(arr[i]).all() else arr[i])
    return out


def _oval(face: np.ndarray) -> np.ndarray:
    """36-point face outline in FaceMesh 'oval' order (0 = forehead top, 8 = signer's left,
    18 = chin, 28 = signer's right), fitted to the dlib jaw line and brows."""
    chin = face[8]
    jaw_r, jaw_l = face[0], face[16]                     # person's right / left jaw end
    nasion = face[27]                                    # top of the nose bridge: does not move with
    up = nasion - chin                                   # the brows, so brow raises cannot change the
    h_lower = np.linalg.norm(up) + 1e-6                  # face height every channel is divided by
    u = up / h_lower
    top = chin + u * 1.55 * h_lower                      # hairline ~ 1.55 x chin-to-nasion
    c = (top + chin) / 2
    b = np.linalg.norm(top - chin) / 2
    a = np.linalg.norm(jaw_l - jaw_r) / 2
    r = np.array([-u[1], u[0]])                          # perpendicular
    if np.dot(r, jaw_l - jaw_r) < 0:
        r = -r                                           # r points to the person's left
    th = np.arange(36) * 2 * np.pi / 36
    return (c[None] + np.outer(np.cos(th) * b, u) + np.outer(np.sin(th) * a, r)).astype(np.float32)


def to_frames(raws: list[dict | None]) -> list[dict]:
    """Pixel-space raw frames of one video -> normalised VoVi frames."""
    n = len(raws)
    gap = int(MAX_GAP_S * FPS)
    body = _fill([r["body"] if r else None for r in raws], (25, 2), gap)
    lh = _fill([r["lh"] if r else None for r in raws], (21, 2), gap)
    rh = _fill([r["rh"] if r else None for r in raws], (21, 2), gap)
    face = _fill([r["face"] if r else None for r in raws], (70, 2), gap)
    shl = np.array([b[BODY25["l_sh"]] if b is not None else [np.nan] * 2 for b in body])
    shr = np.array([b[BODY25["r_sh"]] if b is not None else [np.nan] * 2 for b in body])
    mid = np.nanmedian((shl + shr) / 2, 0)
    width = float(np.nanmedian(np.linalg.norm(shl - shr, axis=1)))
    if not np.isfinite(width) or width < 1:
        return []

    def norm(a):
        out = np.zeros((len(a), 3), np.float32)
        out[:, :2] = (a - mid) / width
        return out

    frames = []
    for i in range(n):
        b = body[i]
        if b is None or np.isnan(b[[BODY25["l_sh"], BODY25["r_sh"]]]).any():
            frames.append(None)
            continue
        hands = {"lh": None if lh[i] is None or np.isnan(lh[i]).any() else norm(lh[i]),
                 "rh": None if rh[i] is None or np.isnan(rh[i]).any() else norm(rh[i])}
        nb = norm(b)
        pose = np.zeros((33, 3), np.float32)
        for mp, name in POSE_MAP.items():
            pose[mp] = nb[BODY25[name]]
        for mp, (side, hi) in POSE_FROM_HAND.items():
            pose[mp] = hands[side][hi] if hands[side] is not None else pose[kp.L_WR if side == "lh" else kp.R_WR]
        for mp, name in ((kp.L_EL, "l_el"), (kp.R_EL, "r_el"), (kp.L_WR, "l_wr"), (kp.R_WR, "r_wr")):
            if np.isnan(pose[mp]).any():   # arm joint lost: fall back to the hand / shoulder
                pose[mp] = hands["lh" if mp in (kp.L_EL, kp.L_WR) else "rh"][0] \
                    if hands["lh" if mp in (kp.L_EL, kp.L_WR) else "rh"] is not None \
                    else pose[kp.L_SH if mp in (kp.L_EL, kp.L_WR) else kp.R_SH] + [0, 0.8, 0]
        # the hand model's wrist is more precise than the body model's: use it for the arm
        if hands["lh"] is not None:
            pose[kp.L_WR] = hands["lh"][0]
        if hands["rh"] is not None:
            pose[kp.R_WR] = hands["rh"][0]
        fr = {"pose": np.nan_to_num(pose), "lh": hands["lh"], "rh": hands["rh"], "face": None,
              "nmm": None, "head": None}
        f = face[i]
        if f is not None and not np.isnan(f[:68]).any():
            nf = norm(f[:68])
            groups = {g: nf[idx] for g, idx in FACE_MAP.items()}
            groups["oval"] = norm(_oval(f[:68]))
            groups["cheeks"] = norm(np.stack([0.4 * f[31] + 0.6 * f[2], 0.4 * f[35] + 0.6 * f[14]]))
            fr["face"] = groups
            pose[kp.NOSE] = groups["nose"][0]
            pose[9], pose[10] = groups["lips_out"][0], groups["lips_out"][6]
            fr["pose"] = np.nan_to_num(pose)
        frames.append(fr)
    # carry the previous frame over frames where the body was lost
    last = None
    for i, fr in enumerate(frames):
        if fr is None:
            frames[i] = last
        else:
            last = fr
    first = next((f for f in frames if f is not None), None)
    return [f if f is not None else first for f in frames] if first else []


def add_face_channels(frames: list[dict], neutral_until: int) -> None:
    """Non-manual channels relative to this signer's own resting face (frames before the sign)."""
    feats = [geo.features(f) for f in frames]
    rest = [x for x in feats[:max(neutral_until, 5)] if x is not None]
    if len(rest) < 3:
        rest = [x for x in feats if x is not None]
    neutral = geo.calibrate(rest) if rest else dict(geo.NEUTRAL)
    chans, heads = [], []
    for x in feats:
        if x is None:
            chans.append(None); heads.append(None)
            continue
        # jawOpen is absolute in from_geometry (MediaPipe lips meet at rest); dlib inner-lip
        # points of a resting mouth do not, so measure the opening from this signer's rest
        x = dict(x, mouth_open=max(0.0, x["mouth_open"] - neutral["mouth_open"]))
        c, h = N.from_geometry(x, neutral)
        chans.append(c); heads.append(h)
    # dlib-68 points are too coarse for mouth corners, cheeks and one-sided eye changes
    # (they produced frowns / smiles the signer never made), and break when a hand covers
    # the face. Keep only what survives that: brows, symmetric eye aperture, jaw, head.
    # Mouth shapes come from mouthing.py instead.
    n = len(frames)
    for i, f in enumerate(frames):
        win = [c for c in chans[max(0, i - 2):i + 3] if c is not None]       # 5-frame median
        hw = [h for h in heads[max(0, i - 2):i + 3] if h is not None]
        if not win:
            continue
        med = lambda k: float(np.median([c.get(k, 0.0) for c in win]))
        out = {}
        for k in ROBUST:
            v = med(k)
            if k.startswith("eye"):          # one-sided eye change = tracking noise
                other = k.replace("Left", "Right") if "Left" in k else k.replace("Right", "Left")
                v = min(v, med(other))
            out[k] = 0.0 if v < DEADZONE else (v - DEADZONE) / (1 - DEADZONE)
        f["nmm"] = {k: round(v, 3) for k, v in out.items() if v > 0}
        f["head"] = tuple(float(np.median([h[j] for h in hw])) for j in range(3))


def hand_quality(raws: list[dict | None], s: int, e: int) -> float:
    seg = [r for r in raws[s:e] if r]
    if not seg:
        return 0.0
    return float(np.mean([max(r["lh_conf"], r["rh_conf"]) for r in seg]))


def auto_span(raws: list[dict | None], rise: float = 0.3) -> tuple[float, float] | None:
    """Sign span without a morpheme label: frames where either wrist is raised more than
    `rise` shoulder widths above its resting height (median of the first 0.3 s)."""
    sh, wr = [], {"l": [], "r": []}
    for r in raws:
        b = r["body"] if r else None
        if b is None:
            sh.append(np.nan); wr["l"].append(np.nan); wr["r"].append(np.nan)
            continue
        sh.append(np.linalg.norm(b[BODY25["l_sh"]] - b[BODY25["r_sh"]]))
        wr["l"].append(b[BODY25["l_wr"], 1]); wr["r"].append(b[BODY25["r_wr"], 1])
    width = np.nanmedian(sh)
    if not np.isfinite(width):
        return None
    n0 = max(3, int(0.3 * FPS))
    active = np.zeros(len(raws), bool)
    for k in ("l", "r"):
        y = np.asarray(wr[k], float)
        rest = np.nanmedian(y[:n0])
        with np.errstate(invalid="ignore"):
            active |= (rest - y) / width > rise
    idx = np.flatnonzero(active)
    if len(idx) == 0:
        return None
    return idx[0] / FPS, idx[-1] / FPS


def read_labels(path: Path | None) -> dict[str, str]:
    """CSV/TSV lines 'WORD1501,안녕하세요' (or the full video id). Blank gloss = not labelled."""
    out = {}
    if path is None or not path.exists():
        return out
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        parts = [x.strip() for x in re.split(r"[,\t]", line, maxsplit=1)]
        if len(parts) == 2 and parts[1] and not line.startswith("#"):
            m = re.search(r"(WORD|SEN)\d+", parts[0])
            out[m.group(0) if m else parts[0]] = parts[1]
    return out


# ------------------------------------------------------------------ main
def lemma(name: str) -> str:
    """'가다1' -> '가다', '회의(모임)' -> '회의'"""
    name = re.sub(r"\(.*?\)", "", name).strip()
    return re.sub(r"\d+$", "", name).strip() or name      # a number gloss ("1", "119") stays itself


def convert(root: Path, view="F", signer=None, words=None, include_sentences=False, limit=None,
            dry_run=False, out_dir: Path | None = None, labels: Path | None = None,
            new_only=False) -> list[Path]:
    src = Source(root)
    print(f"[aihub] indexing {root} (view {view}) ...")
    frames_idx, morph_idx = index(src, view)
    print(f"[aihub] {len(frames_idx)} videos with keypoints, {len(morph_idx)} morpheme files")
    want = set(words) if words else None
    # candidates: gloss -> [(priority, quality, video, start, end)]
    cands: dict[str, list] = defaultdict(list)
    cache: dict[str, list] = {}
    names = read_labels(labels)
    for vid in sorted(frames_idx):
        kind = NAME_RE.search(vid).group(2)
        if kind == "SEN" and not include_sentences:
            continue
        if signer and NAME_RE.search(vid).group(3) != signer:
            continue
        word_id = re.search(r"(WORD|SEN|FS)\d+", vid).group(0)
        segs = morphemes(src.read(morph_idx[vid])) if vid in morph_idx else []
        if kind == "WORD" and segs:   # word video: the whole labelled span is the sign
            segs = [(min(s for s, _, _ in segs), max(e for _, e, _ in segs), segs[0][2])]
        elif kind == "WORD":          # no morpheme file (e.g. the light sample): label file or id,
            segs = [(None, None, names.get(word_id, word_id))]   # span found from the wrists
        elif not segs:
            continue
        for s, e, g in segs:
            if want and g not in want and lemma(g) not in want:
                continue
            cands[g].append([0 if kind == "WORD" else 1, None, vid, s, e])
    dic = SignDictionary(out_dir) if out_dir else SignDictionary()
    if new_only:   # keep every existing clip; only add words the dictionary cannot sign yet
        have = set()
        idx = dic.root / "_index.json"
        if idx.exists():
            for g, e in json.loads(idx.read_text(encoding="utf-8")).items():
                have |= {g, lemma(g), *e.get("words", [])}
        cands = {g: v for g, v in cands.items() if g not in have and lemma(g) not in have}
    print(f"[aihub] {len(cands)} glosses match")
    written = []
    for k, (g, lst) in enumerate(sorted(cands.items())):
        if limit and k >= limit:
            break
        best_pri = min(c[0] for c in lst)
        lst = [c for c in lst if c[0] == best_pri][:6]       # at most 6 signers scored per gloss
        cache.clear()                                         # only this gloss's videos in memory
        for c in lst:
            if c[2] not in cache:
                cache[c[2]] = [raw_frame(src.read(r)) for r in frames_idx[c[2]]]
            raws = cache[c[2]]
            if c[3] is None:
                span = auto_span(raws)
                if span is None:
                    c[1] = -1.0
                    continue
                c[3], c[4] = span
            c[1] = hand_quality(raws, int(c[3] * FPS), int(c[4] * FPS) + 1)
        pri, q, vid, s, e = max(lst, key=lambda c: c[1])
        if q < 0:
            print(f"[aihub] skip {g}: no hand movement found")
            continue
        raws = cache[vid]
        a, b = max(0, int((s - PAD_S) * FPS)), min(len(raws), int((e + PAD_S) * FPS) + 1)
        allf = to_frames(raws)
        if not allf or b - a < 3:
            print(f"[aihub] skip {g}: no usable body keypoints")
            continue
        add_face_channels(allf, int(s * FPS))
        clip = SignClip(gloss=g, words=sorted({g, lemma(g)}), fps=FPS, frames=allf[a:b],
                        source=f"AI-Hub 수어 영상 {vid} [{s:.2f}-{e:.2f}s] hand_conf={q:.2f}")
        if dry_run:
            print(f"  {g:12s} {vid}  {len(clip.frames)} frames  hands {q:.2f}")
            continue
        old = dic.root / f"{safe_name(g)}.json"
        if old.exists() and "AI-Hub" not in json.loads(old.read_text(encoding="utf-8")).get("source", "AI-Hub"):
            print(f"  keep self-recorded clip for {g}")
            continue
        written.append(dic.save(clip))
        dic.clips.pop(g, None)     # keep memory flat over thousands of words
        print(f"\r[aihub] {k + 1}/{len(cands)} {g}            ", end="", flush=True)
    print(f"\n[aihub] wrote {len(written)} clips to {dic.root}")
    if written:
        reindex(dic.root)          # lazy loading for large dictionaries (3,000 words)
    return written


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path)
    ap.add_argument("--view", default="F", help="camera view: F front (default), U, D, L, R")
    ap.add_argument("--signer", default=None, help="e.g. REAL01 (default: best-tracked signer per word)")
    ap.add_argument("--words", nargs="*", help="only these glosses / lemmas")
    ap.add_argument("--words-file", type=Path, help="text file, one gloss per line")
    ap.add_argument("--include-sentences", action="store_true", help="also cut signs out of sentence videos")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--out", type=Path, help="dictionary folder (default data/signs)")
    ap.add_argument("--labels", type=Path, default=Path(__file__).resolve().parents[2] / "data" / "aihub_labels.csv",
                    help="CSV 'WORD1501,gloss' used when a video has no morpheme file")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--new-only", action="store_true", help="skip glosses the dictionary already has")
    a = ap.parse_args()
    words = list(a.words or [])
    if a.words_file:
        words += [w.strip() for w in a.words_file.read_text(encoding="utf-8").splitlines() if w.strip()]
    convert(a.root, a.view, a.signer, words or None, a.include_sentences, a.limit, a.dry_run, a.out, a.labels,
            a.new_only)


if __name__ == "__main__":
    main()
