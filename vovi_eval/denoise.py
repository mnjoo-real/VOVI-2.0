"""Speech enhancement front-ends, applied before STT/SER.

    none        no processing (baseline)
    spectral    classic spectral gating (noisereduce, non-stationary mode) — DSP baseline, no model
    gtcrn       GTCRN, ultra-lightweight neural enhancer (~48 k params, 0.5 MB ONNX) via sherpa-onnx
    dpdfnet2    DPDFNet-2 (DeepFilterNet family, 10 MB ONNX) via sherpa-onnx
    dpdfnet8    DPDFNet-8 (larger variant, 14 MB ONNX)
    <name>@<a>  blend: a * denoised + (1 - a) * original noisy input, e.g. gtcrn@0.3
                (keeps part of the original signal so the recogniser sees fewer enhancement
                artefacts; denoiser outputs are time-aligned with the input, lag 0)

Every denoiser maps 16 kHz float32 mono -> 16 kHz float32 mono, so the runner can
compare them on exactly the same noisy input. Models download once into
models/enhancement/ from the official sherpa-onnx release page.
(RNNoise was planned but its Python wheel ships only an arm64 library, which
does not load on this Intel Mac.)
"""
from __future__ import annotations

import numpy as np

from .datasets import ROOT, SR, _download

ENH_DIR = ROOT / "models" / "enhancement"
SHERPA_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/speech-enhancement-models/{f}"


class Denoiser:
    name = "none"
    info: dict = {"method": "none"}

    def load(self) -> None: ...

    def __call__(self, audio: np.ndarray) -> np.ndarray:
        return audio


class Spectral(Denoiser):
    name = "spectral"
    info = {"method": "spectral gating", "package": "noisereduce", "stationary": False}

    def __call__(self, audio):
        import noisereduce as nr
        out = nr.reduce_noise(y=audio, sr=SR, stationary=False, prop_decrease=0.9)
        return out.astype(np.float32)


class Sherpa(Denoiser):
    FILES = {"gtcrn": "gtcrn_simple.onnx", "dpdfnet2": "dpdfnet2.onnx", "dpdfnet8": "dpdfnet8.onnx"}

    def __init__(self, kind: str, threads: int = 2):
        self.name, self.kind, self.threads = kind, kind, threads
        self.file = self.FILES[kind]
        self.info = {"method": kind, "engine": "sherpa-onnx OfflineSpeechDenoiser", "model": self.file}

    def load(self):
        import sherpa_onnx as so
        path = _download(SHERPA_URL.format(f=self.file), ENH_DIR / self.file)
        self.info["model_mb"] = round(path.stat().st_size / 1e6, 2)
        if self.kind == "gtcrn":
            mc = so.OfflineSpeechDenoiserModelConfig(
                gtcrn=so.OfflineSpeechDenoiserGtcrnModelConfig(model=str(path)), num_threads=self.threads)
        else:
            mc = so.OfflineSpeechDenoiserModelConfig(
                dpdfnet=so.OfflineSpeechDenoiserDpdfNetModelConfig(model=str(path)), num_threads=self.threads)
        self.d = so.OfflineSpeechDenoiser(so.OfflineSpeechDenoiserConfig(model=mc))

    def __call__(self, audio):
        res = self.d.run(audio, SR)
        out = np.asarray(res.samples, np.float32)
        if res.sample_rate != SR:  # resample back (some models run at 48 kHz)
            n = int(round(len(out) * SR / res.sample_rate))
            out = np.interp(np.linspace(0, len(out) - 1, n), np.arange(len(out)), out).astype(np.float32)
        if len(out) != len(audio):  # keep the length identical to the input
            out = np.pad(out, (0, max(0, len(audio) - len(out))))[: len(audio)]
        return out


class Blend(Denoiser):
    def __init__(self, base: Denoiser, alpha: float):
        self.base, self.alpha = base, alpha
        self.name = f"{base.name}@{alpha:g}"
        self.info = {"method": "blend", "base": base.info, "alpha": alpha}

    def load(self):
        self.base.load()

    def __call__(self, audio):
        return (self.alpha * self.base(audio) + (1 - self.alpha) * audio).astype(np.float32)


def make(spec: str) -> Denoiser:
    if "@" in spec:
        base, a = spec.split("@", 1)
        alpha = float(a)
        if not 0 <= alpha <= 1:
            raise SystemExit(f"blend weight must be in [0, 1]: {spec}")
        return Blend(make(base), alpha)
    if spec == "none":
        return Denoiser()
    if spec == "spectral":
        return Spectral()
    if spec in Sherpa.FILES:
        return Sherpa(spec)
    raise SystemExit(f"unknown denoiser '{spec}' (none, spectral, {', '.join(Sherpa.FILES)})")
