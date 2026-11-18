"""Who is speaking: voice embeddings -> enrolled name, or Speaker A / B / ... for new voices.

    python -m vovi_hud.speaker --enroll 민주 --seconds 10      # record and save a voice
    python -m vovi_hud.speaker --enroll 민주 --wav my.wav
    python -m vovi_hud.speaker --list | --remove 민주

Each finished utterance (the same audio the STT reads) is turned into a speaker embedding
(sherpa-onnx SpeakerEmbeddingExtractor). Cosine similarity to
    1. enrolled voices (data/speakers/<name>.npy)         -> that name
    2. voices heard earlier in this session (centroids)   -> their Speaker letter
    3. otherwise                                          -> a new Speaker letter
Thresholds come from the Zeroth (Korean) / LibriSpeech test speakers, see
`python -m vovi_eval.speaker`. Unknown-voice centroids are updated with each utterance, so
a voice gets more reliable the longer it talks.

Voice embeddings are biometric data: they stay on this computer (data/speakers/ is
git-ignored) and an enrolled person can be removed with --remove.
"""
from __future__ import annotations

import argparse
import string
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models" / "speaker"
VOICES = ROOT / "data" / "speakers"
SR = 16000
MODEL = "3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx"
URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/" + MODEL
MIN_S = 0.8            # shorter utterances are too short to tell voices apart -> no label


def _model() -> Path:
    p = MODELS / MODEL
    if not p.exists():
        import urllib.request
        MODELS.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, p)
    return p


class SpeakerID:
    # CAM++ EER thresholds on 2 s utterances: 0.48 (Zeroth), 0.32 (LibriSpeech); results/speaker/spk_v1
    # session simulation (Zeroth, 10 voices, 3 enrolled, 1.5-4 s turns): 0.55 / 0.45 gave no
    # unknown voice labelled with an enrolled name and pure Speaker clusters (0.4 / 0.4: 61 % wrong names)
    def __init__(self, enrolled_thr: float = 0.55, session_thr: float = 0.45, threads: int = 2):
        import sherpa_onnx
        cfg = sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(_model()), num_threads=threads)
        self.ex = sherpa_onnx.SpeakerEmbeddingExtractor(cfg)
        self.enrolled_thr, self.session_thr = enrolled_thr, session_thr
        self.names: dict[str, np.ndarray] = {}
        for f in sorted(VOICES.glob("*.npy")) if VOICES.exists() else []:
            self.names[f.stem] = _unit(np.load(f))
        self.session: list[list] = []          # [label, centroid (unit), count]

    def embed(self, audio: np.ndarray) -> np.ndarray:
        s = self.ex.create_stream()
        s.accept_waveform(SR, audio.astype(np.float32))
        s.input_finished()
        return _unit(np.array(self.ex.compute(s), np.float32))

    def identify(self, audio: np.ndarray) -> tuple[str | None, float]:
        """(label, similarity). None when the utterance is too short to judge."""
        if len(audio) < MIN_S * SR:
            return None, 0.0
        e = self.embed(audio)
        if self.names:
            name, sim = max(((n, float(e @ v)) for n, v in self.names.items()), key=lambda x: x[1])
            if sim >= self.enrolled_thr:
                return name, sim
        if self.session:
            i, sim = max(((i, float(e @ c[1])) for i, c in enumerate(self.session)), key=lambda x: x[1])
            if sim >= self.session_thr:
                lab, c, n = self.session[i]
                c = _unit(c * n + e)                                # running centroid
                if self.names and lab.startswith("Speaker "):       # a known voice that started badly
                    name, s2 = max(((nm, float(c @ v)) for nm, v in self.names.items()), key=lambda x: x[1])
                    if s2 >= self.enrolled_thr and n + 1 >= 3:
                        lab = name
                self.session[i] = [lab, c, n + 1]
                return lab, sim
        lab = "Speaker " + _letter(len(self.session))
        self.session.append([lab, e, 1])
        return lab, 1.0

    def enroll(self, name: str, audio: np.ndarray) -> None:
        VOICES.mkdir(parents=True, exist_ok=True)
        # several 3 s windows averaged: steadier than one long embedding
        win = [audio[i:i + 3 * SR] for i in range(0, max(1, len(audio) - 3 * SR + 1), SR)] or [audio]
        e = _unit(np.mean([self.embed(w) for w in win if len(w) >= SR], axis=0))
        np.save(VOICES / f"{name}.npy", e)
        self.names[name] = e


def _unit(v: np.ndarray) -> np.ndarray:
    return v / (np.linalg.norm(v) + 1e-9)


def _letter(i: int) -> str:
    L = string.ascii_uppercase
    return L[i] if i < 26 else L[i // 26 - 1] + L[i % 26]


def _record(seconds: float) -> np.ndarray:
    import sounddevice as sd
    print(f"[speaker] recording {seconds:.0f} s - please talk normally ...")
    a = sd.rec(int(seconds * SR), samplerate=SR, channels=1, dtype="float32")
    sd.wait()
    return a[:, 0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--enroll", metavar="NAME")
    ap.add_argument("--wav", type=Path)
    ap.add_argument("--seconds", type=float, default=10)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--remove", metavar="NAME")
    a = ap.parse_args()
    if a.remove:
        (VOICES / f"{a.remove}.npy").unlink(missing_ok=True)
        print(f"[speaker] removed {a.remove}")
    if a.list:
        print(sorted(p.stem for p in VOICES.glob("*.npy")) if VOICES.exists() else [])
    if a.enroll:
        if a.wav:
            import soundfile as sf
            audio, sr = sf.read(a.wav, dtype="float32", always_2d=True)
            audio = audio[:, 0]
            if sr != SR:
                audio = np.interp(np.arange(0, len(audio), sr / SR), np.arange(len(audio)), audio).astype(np.float32)
        else:
            audio = _record(a.seconds)
        t = time.time()
        SpeakerID().enroll(a.enroll, audio)
        print(f"[speaker] enrolled {a.enroll} ({len(audio) / SR:.1f} s audio, {time.time() - t:.1f} s)")


if __name__ == "__main__":
    main()
