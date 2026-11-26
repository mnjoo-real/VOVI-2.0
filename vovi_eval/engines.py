"""STT engine adapters with one interface: transcribe(16 kHz float32 mono) -> text.

    whisper-<size>     faster-whisper (CPU int8), e.g. whisper-small, whisper-large-v3-turbo
    sensevoice         SenseVoice-Small int8 via sherpa-onnx (offline, utterance-level)
    zipformer          Korean streaming zipformer transducer via sherpa-onnx (greedy, as released)
    zipformer-tuned    the same model, modified beam search + blank_penalty 2.0 (fewer dropped words)
    rtzr               ReturnZero cloud streaming API (needs RTZR_CLIENT_ID / RTZR_CLIENT_SECRET
                       in the environment; adapter not implemented yet - see VOVI-1.0 STT/returnzero)

sherpa-onnx models are downloaded once from the official k2-fsa release page into models/.
"""
from __future__ import annotations

import tarfile
import time
from pathlib import Path

import numpy as np

from .datasets import ROOT, SR, _download

MODELS = ROOT / "models"
SHERPA_RELEASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{name}.tar.bz2"


def _sherpa_model(name: str) -> Path:
    d = MODELS / name
    if not d.exists():
        arc = _download(SHERPA_RELEASE.format(name=name), MODELS / f"{name}.tar.bz2")
        with tarfile.open(arc) as t:
            t.extractall(MODELS, filter="data")
        arc.unlink()
    return d


class Engine:
    name = "base"
    info: dict = {}
    langs = ("ko", "en")    # languages the engine can transcribe
    lang = "ko"             # set by the runner per dataset

    def load(self) -> None: ...

    def transcribe(self, audio: np.ndarray) -> str:
        raise NotImplementedError


class Whisper(Engine):
    def __init__(self, size: str, beam: int = 1, threads: int = 4):
        self.size, self.beam, self.threads = size, beam, threads
        # beam 1 keeps the plain name (earlier results); other beams get a suffix: whisper-small-b5
        self.name = f"whisper-{size}" + (f"-b{beam}" if beam != 1 else "")
        if size.endswith(".en"):          # English-only checkpoints
            self.langs, self.lang = ("en",), "en"
        self.info = {"engine": "faster-whisper", "model": size, "compute_type": "int8", "beam": beam,
                     "device": "cpu"}

    def load(self):
        from faster_whisper import WhisperModel
        self.m = WhisperModel(self.size, device="cpu", compute_type="int8", cpu_threads=self.threads)

    def transcribe(self, audio):
        segs, _ = self.m.transcribe(audio, language=self.lang, beam_size=self.beam, vad_filter=False,
                                    condition_on_previous_text=False, without_timestamps=True)
        return " ".join(s.text.strip() for s in segs).strip()


class SenseVoice(Engine):
    name = "sensevoice"
    MODEL = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17"

    def __init__(self, threads: int = 4):
        self.threads = threads
        self.info = {"engine": "sherpa-onnx", "model": self.MODEL, "language": "set per dataset", "itn": True}
        self.r = {}

    def _rec(self, lang):
        if lang not in self.r:   # the language is fixed when the recogniser is built
            import sherpa_onnx
            d = _sherpa_model(self.MODEL)
            self.r[lang] = sherpa_onnx.OfflineRecognizer.from_sense_voice(
                model=str(d / "model.int8.onnx"), tokens=str(d / "tokens.txt"),
                num_threads=self.threads, language=lang, use_itn=True)
        return self.r[lang]

    def load(self):
        self._rec(self.lang)

    def transcribe(self, audio):
        r = self._rec(self.lang)
        s = r.create_stream()
        s.accept_waveform(SR, audio)
        r.decode_stream(s)
        return s.result.text.strip()


class Zipformer(Engine):
    name = "zipformer"
    MODEL = "sherpa-onnx-streaming-zipformer-korean-2024-06-16"

    def __init__(self, threads: int = 4, tuned: bool = False):
        """tuned: modified beam search (4 paths) + blank_penalty 2.0. On read news speech (Zeroth) the
        model, trained on conversational KsponSpeech, emits blank over whole unfamiliar words; the
        penalty makes the joiner less eager to skip them (tried 1/2/3 on 20 utterances: 2 is best)."""
        self.threads = threads
        self.tuned = tuned
        if tuned:
            self.name = "zipformer-tuned"
        self.method, self.blank_penalty = ("modified_beam_search", 2.0) if tuned else ("greedy_search", 0.0)
        self.info = {"engine": "sherpa-onnx", "model": self.MODEL, "mode": "streaming, fed whole utterance",
                     "decoding": self.method, "blank_penalty": self.blank_penalty}
        self.langs = ("ko",)

    def load(self):
        import sherpa_onnx
        d = _sherpa_model(self.MODEL)
        pick = lambda stem: str(sorted(d.glob(f"{stem}*.int8.onnx") or d.glob(f"{stem}*.onnx"))[0])
        self.r = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=str(d / "tokens.txt"), encoder=pick("encoder"), decoder=pick("decoder"),
            joiner=pick("joiner"), num_threads=self.threads, sample_rate=SR,
            decoding_method=self.method, max_active_paths=4, blank_penalty=self.blank_penalty)

    def transcribe(self, audio):
        s = self.r.create_stream()
        # head padding: without leading silence the streaming model drops the first word(s)
        s.accept_waveform(SR, np.zeros(int(0.3 * SR), np.float32))
        s.accept_waveform(SR, audio)
        s.accept_waveform(SR, np.zeros(int(0.66 * SR), np.float32))  # tail padding flushes the last tokens
        s.input_finished()
        while self.r.is_ready(s):
            self.r.decode_stream(s)
        res = self.r.get_result(s)
        return getattr(res, "text", res).strip()


def make(spec: str) -> Engine:
    if spec.startswith("whisper-"):
        parts = spec.split(":")
        beam = int(parts[1]) if len(parts) > 1 else 1
        return Whisper(parts[0][len("whisper-"):], beam=beam)
    if spec == "sensevoice":
        return SenseVoice()
    if spec == "zipformer":
        return Zipformer()
    if spec == "zipformer-tuned":
        return Zipformer(tuned=True)
    raise SystemExit(f"unknown engine '{spec}' (whisper-<size>[:beam], sensevoice, zipformer, zipformer-tuned)")


def timed(engine: Engine, audio: np.ndarray) -> tuple[str, float]:
    t = time.perf_counter()
    text = engine.transcribe(audio)
    return text, time.perf_counter() - t
