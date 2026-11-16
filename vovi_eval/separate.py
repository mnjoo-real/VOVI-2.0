"""Overlapped-speech front-ends: an overlap detector and two-speaker separators.

Detector
    OverlapDetector   pyannote segmentation-3.0 (1.5 M params, ONNX export from sherpa-onnx).
                      Per 16.9 ms frame it outputs a powerset distribution over
                      {silence, spk1, spk2, spk3, spk1+2, spk1+3, spk2+3}; P(overlap) is the
                      sum of the three two-speaker classes. 10 s windows, 50 % hop, averaged.

Separators (16 kHz float32 mono -> list of 16 kHz float32 mono streams)
    none          the mixture as a single stream (what VoVi 1.0 did)
    convtasnet    Conv-TasNet trained on Libri2Mix sep_clean 16 kHz (5.1 M params,
                  JorisCos/ConvTasNet_Libri2Mix_sepclean_16k via asteroid)
"""
from __future__ import annotations

import numpy as np

from .datasets import ROOT, SR, _download

SEG_DIR = ROOT / "models" / "segmentation"
SEG_URL = ("https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-segmentation-models/"
           "sherpa-onnx-pyannote-segmentation-3-0.tar.bz2")


class OverlapDetector:
    name = "pyannote-seg-3.0"
    WIN = 160000          # 10 s
    SHIFT = 270           # samples per output frame
    FIELD = 991           # receptive field (samples)

    def __init__(self, int8: bool = True, threads: int = 2):
        self.int8, self.threads = int8, threads
        self.info = {"model": "pyannote/segmentation-3.0", "export": "sherpa-onnx", "int8": int8,
                     "frame_s": self.SHIFT / SR, "window_s": self.WIN / SR}

    def load(self):
        import tarfile
        import onnxruntime as ort
        d = SEG_DIR / "sherpa-onnx-pyannote-segmentation-3-0"
        if not d.exists():
            arc = _download(SEG_URL, SEG_DIR / "seg.tar.bz2")
            with tarfile.open(arc) as t:
                t.extractall(SEG_DIR, filter="data")
            arc.unlink()
        so = ort.SessionOptions()
        so.intra_op_num_threads = self.threads
        self.s = ort.InferenceSession(str(d / ("model.int8.onnx" if self.int8 else "model.onnx")), so)

    def frame_times(self, n_frames: int) -> np.ndarray:
        """Centre time (s) of each output frame."""
        return (np.arange(n_frames) * self.SHIFT + self.FIELD / 2) / SR

    def probs(self, audio: np.ndarray) -> np.ndarray:
        """(n_frames, 7) powerset probabilities over the whole signal (frame hop SHIFT)."""
        n = len(audio)
        hop = self.WIN // 2
        starts = list(range(0, max(n - self.WIN, 0) + 1, hop))
        if starts[-1] + self.WIN < n:
            starts.append(n - self.WIN if n > self.WIN else 0)
        total = int(np.ceil(n / self.SHIFT)) + 1
        acc = np.zeros((total, 7), np.float64)
        cnt = np.zeros(total)
        for s in starts:
            chunk = audio[s:s + self.WIN]
            if len(chunk) < self.WIN:
                chunk = np.pad(chunk, (0, self.WIN - len(chunk)))
            y = self.s.run(None, {"x": chunk[None, None, :].astype(np.float32)})[0][0]
            p = np.exp(y)
            f0 = s // self.SHIFT
            m = min(len(p), total - f0)
            acc[f0:f0 + m] += p[:m]
            cnt[f0:f0 + m] += 1
        keep = cnt > 0
        acc[keep] /= cnt[keep, None]
        n_out = int((n - self.FIELD) // self.SHIFT) + 1 if n > self.FIELD else 1
        return acc[:n_out].astype(np.float32)

    def overlap_prob(self, audio: np.ndarray) -> np.ndarray:
        return self.probs(audio)[:, 4:7].sum(1)


class Separator:
    name = "none"
    info: dict = {"method": "none (mixture as one stream)"}

    def load(self) -> None: ...

    def __call__(self, audio: np.ndarray) -> list[np.ndarray]:
        return [audio]


class ConvTasNet(Separator):
    name = "convtasnet"
    REPO = "JorisCos/ConvTasNet_Libri2Mix_sepclean_16k"

    def __init__(self, threads: int = 4):
        self.threads = threads
        self.info = {"method": "Conv-TasNet", "weights": self.REPO, "package": "asteroid",
                     "train_data": "Libri2Mix sep_clean (English read speech, 16 kHz)"}

    def load(self):
        import os
        import torch
        from asteroid.models import ConvTasNet as M
        os.environ.setdefault("HF_HUB_CACHE", str(ROOT / "models" / "hf"))
        torch.set_num_threads(self.threads)
        self.torch = torch
        self.m = M.from_pretrained(self.REPO).eval()
        self.info["params_m"] = round(sum(p.numel() for p in self.m.parameters()) / 1e6, 2)

    def __call__(self, audio):
        with self.torch.inference_mode():
            y = self.m(self.torch.from_numpy(audio.astype(np.float32))[None])[0].numpy()
        return [s.astype(np.float32) for s in y]


def make(spec: str) -> Separator:
    if spec == "none":
        return Separator()
    if spec == "convtasnet":
        return ConvTasNet()
    raise SystemExit(f"unknown separator '{spec}' (none, convtasnet)")
