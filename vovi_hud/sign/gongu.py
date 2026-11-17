"""KSL dictionary from the 공유마당 sign videos (한국저작권위원회, 2022, CC BY).

    python -m vovi_hud.sign.gongu --scan 13306600 13313600   # list: wrtSn -> file name (resumable)
    python -m vovi_hud.sign.gongu --convert --new-only        # download + track words not in data/signs/
    python -m vovi_hud.sign.gongu --convert --words 회의 준비 공부

「일상생활 수어」 (3,701 videos) and 「전문용어 수어」 (2,162: law, traffic, medicine), one
word per video: "일상생활_수어_<category>_<word>,<synonym>,...". 1920x1080, 30 fps, front
view, upper body, plain background - tracked with the same MediaPipe Holistic +
FaceLandmarker as the ASL Citizen clips (aslcitizen.track / trim), so KSL clips get real
face blendshapes too.

Licence: CC BY - credit "한국저작권위원회, 일상생활 수어 / 전문용어 수어 (2022), 공유마당".
Videos are kept only until their keypoints are extracted (data/gongu_raw/ is git-ignored).
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import ssl
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .dictionary import SignClip, SignDictionary, reindex, safe_name

ROOT = Path(__file__).resolve().parents[2]
LIST = ROOT / "data" / "gongu" / "files.jsonl"
RAW = ROOT / "data" / "gongu_raw"
OUT = ROOT / "data" / "signs"
SITE = "https://gongu.copyright.or.kr"
CREDIT = "한국저작권위원회 「일상생활 수어」/「전문용어 수어」 (2022), 공유마당, CC BY"
PREFIX = ("일상생활_수어_", "전문용어_수어_")
GOOD = 0.5


def _get(url: str) -> bytes:
    import certifi
    ctx = ssl.create_default_context(cafile=certifi.where())
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (VoVi research)",
                                               "Accept-Encoding": "identity"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=60) as r:
                b = r.read()
            return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
        except Exception:  # noqa: BLE001
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"failed: {url}")


def files_of(sn: int) -> list[tuple[str, int]]:
    """File names of one work, from its download popup."""
    h = _get(f"{SITE}/gongu/wrt/wrt/wrtDownPopup.do?viewType=BODY&wrtSn={sn}").decode("utf-8", "ignore")
    return [(n, int(s)) for n, s in re.findall(r"AddUploadedFile\(n, \"([^\"]+)\", '', '(\d+)'", h)]


def scan(lo: int, hi: int, workers: int = 4) -> None:
    LIST.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["sn"] for l in LIST.read_text(encoding="utf-8").splitlines()} if LIST.exists() else set()
    todo = [sn for sn in range(lo, hi) if sn not in done]
    print(f"[gongu] scanning {len(todo)} ids", flush=True)
    with LIST.open("a", encoding="utf-8") as f, ThreadPoolExecutor(workers) as ex:
        for k, (sn, fl) in enumerate(ex.map(_safe_files, todo)):
            vid = [(n, s) for n, s in fl if n.startswith(PREFIX) and n.lower().endswith((".mkv", ".mp4"))]
            f.write(json.dumps({"sn": sn, "file": vid[0][0] if vid else None,
                                "size": vid[0][1] if vid else 0}, ensure_ascii=False) + "\n")
            if k % 200 == 0:
                f.flush()
                print(f"[gongu] {k}/{len(todo)}", flush=True)


def _safe_files(sn):
    try:
        return sn, files_of(sn)
    except Exception:  # noqa: BLE001
        return sn, []


def entries() -> list[dict]:
    """Sign videos in the scanned list: {sn, file, kind, category, words}."""
    out = []
    for line in LIST.read_text(encoding="utf-8").splitlines():
        e = json.loads(line)
        if not e.get("file"):
            continue
        stem = Path(e["file"]).stem
        kind = "일상생활" if stem.startswith(PREFIX[0]) else "전문용어"
        _, _, cat, name = stem.split("_", 3) if stem.count("_") >= 3 else (*stem.split("_"), "")[:4]
        out.append(dict(e, kind=kind, category=cat, words=words_of(name)))
    return out


def words_of(name: str) -> list[str]:
    """'준비,장만,채비' -> [준비, 장만, 채비]; '(눈을)감다' -> [감다]; '금고 (禁錮)' -> [금고];
    '이집트 2' (second variant) -> [이집트]; '힘께.같이,동반' (typo in the source) -> [같이, 동반]."""
    name = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", name)          # (context) and [漢字] / (漢字)
    name = re.sub(r"[¹²³⁴]", "", name.replace(".", ","))
    out = []
    for w in name.split(","):
        w = re.sub(r"\s+\d+$", "", w.strip()).strip(" -~")
        if w and w not in out and w != "힘께":
            out.append(w)
    return out


def convert(only: set[str] | None = None, new_only: bool = True, kinds=("일상생활",),
            limit: int | None = None, shard: tuple[int, int] = (0, 1)) -> None:
    from .aslcitizen import score, track, trim
    dic = SignDictionary(OUT).load()
    have = set(dic.word_index) | set(json.loads((OUT / "_index.json").read_text(encoding="utf-8")))
    RAW.mkdir(parents=True, exist_ok=True)
    todo = []
    for e in entries():
        if e["kind"] not in kinds or not e["words"]:
            continue
        if only and not (set(e["words"]) & only):
            continue
        if new_only:      # keep only the words the dictionary lacks ("사실,정말,맞다": 맞다 exists -> 사실, 정말)
            missing = [w for w in e["words"] if w not in have]
            if not missing:
                continue
            e = dict(e, words=missing)
        todo.append(e)
    seen_gloss = set()
    todo = [e for e in todo if not (e["words"][0] in seen_gloss or seen_gloss.add(e["words"][0]))]  # first variant
    todo = todo[shard[0]::shard[1]]
    if limit:
        todo = todo[:limit]
    print(f"[gongu] {len(todo)} words to convert", flush=True)
    for k, e in enumerate(todo):
        gloss = e["words"][0]
        if (OUT / f"{safe_name(gloss)}.json").exists():
            continue
        vp = RAW / f"{e['sn']}{Path(e['file']).suffix}"
        try:
            if not vp.exists():
                vp.write_bytes(_get(f"{SITE}/gongu/wrt/cmmn/wrtFileDownload.do?wrtSn={e['sn']}&fileSn=1"))
            frames, fps = track(vp)
        except Exception as ex:  # noqa: BLE001
            print(f"[gongu] {gloss}: failed ({ex})", flush=True)
            continue
        s = score(frames)
        clip_frames = trim(frames, fps)
        vp.unlink(missing_ok=True)                    # keep keypoints only
        if len(clip_frames) < 5:
            print(f"[gongu] {gloss}: no usable tracking ({s:.2f})", flush=True)
            continue
        dic.save(SignClip(gloss=gloss, words=e["words"], fps=fps, frames=clip_frames,
                          source=f"{CREDIT}: {e['file']} (wrtSn {e['sn']}), tracked {s:.2f}"))
        dic.clips.pop(gloss, None)
        print(f"[gongu] {k + 1}/{len(todo)} {gloss:10s} {len(clip_frames):3d} frames tracked {s:.2f}", flush=True)
    reindex(OUT)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scan", type=int, nargs=2, metavar=("LO", "HI"))
    ap.add_argument("--convert", action="store_true")
    ap.add_argument("--words", nargs="*")
    ap.add_argument("--all", action="store_true", help="also words already in the dictionary")
    ap.add_argument("--special", action="store_true", help="also 전문용어 (law / traffic / medicine)")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--shard", default="0/1", help="i/n: every n-th word from i (run shards in parallel)")
    a = ap.parse_args()
    if a.scan:
        scan(*a.scan)
    if a.stats:
        es = entries()
        from collections import Counter
        print(Counter(e["kind"] for e in es), Counter(e["category"] for e in es).most_common())
    if a.convert:
        convert(set(a.words) if a.words else None, new_only=not a.all,
                kinds=("일상생활", "전문용어") if a.special else ("일상생활",), limit=a.limit,
                shard=tuple(int(x) for x in a.shard.split("/")))


if __name__ == "__main__":
    main()
