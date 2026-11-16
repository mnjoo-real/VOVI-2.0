"""Background noise for robustness tests, and SNR-controlled mixing.

Noise sources (DEMAND, CC BY-SA 3.0, 16 kHz, channel 1 of the 16-ch array):
    meeting  OMEETING  meeting room, several people talking quietly
    office   OOFFICE   small office, keyboard / ventilation
    cafe     PCAFETER  cafeteria babble + dishes
    traffic  STRAFFIC  street traffic
Your own recordings: put 16 kHz mono WAVs in data/eval/noise/ (e.g. own_lab.wav)
and use them by file stem.

    python -m vovi_eval.noise meeting office cafe traffic
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import zipfile

import numpy as np
import soundfile as sf

from .datasets import DATA, SR, _download, _sha256

NOISE_DIR = DATA / "noise"
DEMAND = {
    "meeting": "OMEETING",
    "office": "OOFFICE",
    "cafe": "PCAFETER",
    "traffic": "STRAFFIC",
    "station": "PSTATION",
    "kitchen": "DKITCHEN",
}
DEMAND_URL = "https://zenodo.org/records/1227121/files/{env}_16k.zip?download=1"


def prepare(name: str) -> None:
    env = DEMAND[name]
    z = _download(DEMAND_URL.format(env=env), DATA / "_raw" / f"{env}_16k.zip")
    with zipfile.ZipFile(z) as zf:
        ch1 = sorted(n for n in zf.namelist() if n.lower().endswith("ch01.wav"))[0]
        audio, sr = sf.read(io.BytesIO(zf.read(ch1)), dtype="float32")
    assert sr == SR, sr
    NOISE_DIR.mkdir(parents=True, exist_ok=True)
    sf.write(NOISE_DIR / f"{name}.wav", audio, SR, subtype="PCM_16")
    info = {"name": name, "source": f"DEMAND {env} (ch01)", "license": "CC BY-SA 3.0",
            "seconds": round(len(audio) / SR, 1), "zip_sha256": _sha256(z)}
    (NOISE_DIR / f"{name}.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"[ok] noise '{name}': {info['seconds']} s")


_cache: dict[str, np.ndarray] = {}


def load_noise(name: str) -> np.ndarray:
    if name not in _cache:
        path = NOISE_DIR / f"{name}.wav"
        if not path.exists():
            raise SystemExit(f"noise '{name}' missing. Run: python -m vovi_eval.noise {name}")
        audio, sr = sf.read(path, dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(1)
        assert sr == SR, f"{path} must be 16 kHz"
        _cache[name] = audio
    return _cache[name]


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x.astype(np.float64) ** 2)) + 1e-12)


def active_rms(x: np.ndarray, frame: int = 320) -> float:
    """RMS over speech-active frames only (top 50% energy), so leading/trailing
    silence does not make the effective SNR higher than requested."""
    n = len(x) // frame
    if n < 4:
        return _rms(x)
    e = (x[: n * frame].reshape(n, frame).astype(np.float64) ** 2).mean(1)
    keep = e >= np.median(e)
    return float(np.sqrt(e[keep].mean()) + 1e-12)


def mix(clean: np.ndarray, noise_name: str, snr_db: float, key: str) -> np.ndarray:
    """Add noise at `snr_db`. The noise segment is chosen deterministically from `key`
    (utterance id), so every engine / denoiser sees exactly the same noisy audio."""
    noise = load_noise(noise_name)
    seed = int.from_bytes(hashlib.sha256(f"{key}|{noise_name}".encode()).digest()[:8], "little")
    rng = np.random.default_rng(seed)
    if len(noise) <= len(clean):
        noise = np.tile(noise, len(clean) // len(noise) + 1)
    start = int(rng.integers(0, len(noise) - len(clean)))
    seg = noise[start:start + len(clean)].astype(np.float32)
    gain = active_rms(clean) / (_rms(seg) * 10 ** (snr_db / 20))
    out = clean + gain * seg
    peak = float(np.abs(out).max())
    if peak > 0.99:  # avoid clipping; scaling keeps the SNR unchanged
        out *= 0.99 / peak
    return out.astype(np.float32)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+", choices=list(DEMAND))
    for n in ap.parse_args().names:
        prepare(n)
