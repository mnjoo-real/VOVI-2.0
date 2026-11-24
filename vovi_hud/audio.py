"""Microphone -> voice activity detection -> streaming Korean STT.

Runs in a background thread and emits events on `events` (a queue.Queue):
    ("vad_start", seg_id, t)
    ("partial",   seg_id, text)
    ("vad_end",   seg_id, t)                    # end of speech detected
    ("final",     seg_id, text, info)           # info: timing for latency logging
    ("level",     dbfs)                         # input level, ~10x per second
    ("error",     message)
"""
from __future__ import annotations

import queue
import re
import threading
import time
from collections import deque
from dataclasses import dataclass

import numpy as np

SR = 16000
FRAME = 480  # 30 ms

# Phrases Whisper tends to hallucinate on silence/noise in Korean
HALLUCINATIONS = ("시청해주셔서", "구독과 좋아요", "MBC 뉴스", "자막 제공")


@dataclass
class VadConfig:
    margin_db: float = 10.0     # speech if level > noise floor + margin
    start_frames: int = 3       # 90 ms above threshold to open a segment
    end_ms: int = 700           # silence that closes a segment
    preroll_ms: int = 300
    max_seg_s: float = 15.0
    min_seg_s: float = 0.35
    partial_every_s: float = 1.8


class AudioPipeline(threading.Thread):
    def __init__(self, model_size: str = "small", device_index=None, cpu_threads: int = 3,
                 partials: bool = True, vad: VadConfig | None = None, initial_prompt: str | None = None,
                 language: str = "ko", hallucinations: tuple[str, ...] = HALLUCINATIONS,
                 prosody: bool = True, speaker_id: bool = True):
        super().__init__(daemon=True)
        self.events: queue.Queue = queue.Queue()
        self.model_size = model_size
        self.device_index = device_index
        self.cpu_threads = cpu_threads
        self.partials = partials
        self.vad = vad or VadConfig()
        self.initial_prompt = initial_prompt
        self.language = language
        self.hallucinations = hallucinations
        self.prosody = prosody          # word timestamps + voice emphasis for sign intensity
        self.speaker_id = speaker_id    # voice -> enrolled name / Speaker A, B ... (speaker.py)
        self.spk = None
        self._raw: queue.Queue = queue.Queue()
        self._stop = threading.Event()
        self.model = None
        from .prosody import LevelTracker
        self._level = LevelTracker()

    # ------------------------------------------------------------------ STT
    def _load(self):
        t = time.time()
        if self.model_size == "sensevoice":
            import sherpa_onnx
            from vovi_eval.engines import SenseVoice, _sherpa_model
            d = _sherpa_model(SenseVoice.MODEL)              # downloaded once into models/
            self.model = sherpa_onnx.OfflineRecognizer.from_sense_voice(
                model=str(d / "model.int8.onnx"), tokens=str(d / "tokens.txt"),
                num_threads=self.cpu_threads, language=self.language, use_itn=True)
            if self.initial_prompt:
                print("[stt] SenseVoice has no prompt biasing; --prompt is ignored")
            if self.language == "ko":
                from kiwipiepy import Kiwi
                self._kiwi = Kiwi()
            self._sensevoice(np.zeros(SR // 2, np.float32), [])     # warm-up: first call is slow
            if self.language == "ko":
                self._kiwi.space("회의 는 시작 합니다", reset_whitespace=True)
        else:
            from faster_whisper import WhisperModel
            self.model = WhisperModel(self.model_size, device="cpu", compute_type="int8",
                                      cpu_threads=self.cpu_threads)
        print(f"[stt] loaded {self.model_size} in {time.time() - t:.1f}s")

    def _sensevoice(self, audio: np.ndarray, words: list | None) -> str:
        """SenseVoice-Small (sherpa-onnx). Tokens starting with a space begin a new word; a
        word runs from its first token's time to the next word's start (token timestamps).
        Korean output is re-spaced with Kiwi: SenseVoice splits particles and endings off
        ("회의 는 3 시에 시작 합니다" -> "회의는 3시에 시작합니다")."""
        s = self.model.create_stream()
        s.accept_waveform(SR, audio)
        self.model.decode_stream(s)
        r = s.result
        text = r.text.strip()
        if words is not None and r.tokens:
            groups: list[list] = []
            for tok, ts in zip(r.tokens, r.timestamps):
                if tok.startswith(" ") or not groups:
                    groups.append([tok.strip(), ts])
                else:
                    groups[-1][0] += tok
            end = len(audio) / SR
            for i, (w, ts) in enumerate(groups):
                nxt = groups[i + 1][1] if i + 1 < len(groups) else end
                if w.strip(" .,!?"):          # cap: a pause after the word is not part of it
                    words.append((ts, min(nxt, ts + 0.15 + 0.09 * len(w)), w))
        if self.language == "ko" and text:
            text = self._kiwi.space(text, reset_whitespace=True)
        return text

    def transcribe(self, audio: np.ndarray, beam: int = 1, words: list | None = None) -> str:
        """Text of `audio`. If `words` is a list, it is filled with (start s, end s, word)
        from the word / token timestamps (used for prosody / sign intensity)."""
        if self.model_size == "sensevoice":
            text = self._sensevoice(audio, words)
            if any(h.lower() in text.lower() for h in self.hallucinations) and len(audio) < SR * 2.5:
                return ""
            return "" if self._echoes_prompt(text) or self._filler_only(text) else text
        segs, _ = self.model.transcribe(
            audio, language=self.language, beam_size=beam, vad_filter=False,
            condition_on_previous_text=False, without_timestamps=words is None,
            word_timestamps=words is not None, initial_prompt=self.initial_prompt,
        )
        parts = []
        for s in segs:
            if s.no_speech_prob > 0.6 and s.avg_logprob < -0.8:
                continue
            parts.append(s.text.strip())
            if words is not None:
                words += [(w.start, w.end, w.word.strip()) for w in (s.words or []) if w.word.strip()]
        text = " ".join(p for p in parts if p)
        if any(h.lower() in text.lower() for h in self.hallucinations) and len(audio) < SR * 2.5:
            return ""
        if self._echoes_prompt(text) or self._filler_only(text):
            return ""
        return text

    def emphasis(self, audio: np.ndarray, text: str, words: list) -> dict:
        """Prosody for sign intensity: per-word factors as char spans of `text` + utterance level."""
        from . import prosody
        ks = prosody.word_emphasis(audio, words)
        spans, pos = [], 0
        for (a, b, w), k in zip(words, ks):
            i = text.find(w, pos)
            if i < 0:
                continue
            spans.append((i, i + len(w), k))
            pos = i + len(w)
        return {"words": spans, "level": self._level(audio)}

    FILLERS = {"the", "a", "an", "uh", "um", "oh", "and", "so", "yeah", "hmm", "mm", "음", "어", "아", "그"}
    # Korean hesitation syllables; a word made only of these ('음음', '어어', '으음') is a filler.
    # '응' is here because SenseVoice writes a hummed '음' as '응' - a spoken '응' (yes) alone is
    # dropped too (it has no sign; in a sentence such as '응 알았어' it is kept).
    FILLER_SYLLABLES = set("음어아그응으흠엄")

    def _filler_only(self, text: str) -> bool:
        """'The.' / 'Um.' from a cough or a breath, or no word at all ('.', '?', an emoji: SenseVoice
        on background noise): nothing to caption or sign."""
        words = re.findall(r"\w+", text.lower())
        return all(w in self.FILLERS or set(w) <= self.FILLER_SYLLABLES for w in words)   # True when no word

    def _echoes_prompt(self, text: str) -> bool:
        """Whisper sometimes 'hears' the bias prompt itself in noise or a short sound
        ("meeting, report, presentation, schedule, ..."): drop text that is mostly prompt words."""
        if not self.initial_prompt:
            return False
        vocab = {w.strip().lower() for w in self.initial_prompt.split(",") if w.strip()}
        words = [w for w in re.split(r"[\s,.!?]+", text.lower()) if w]
        return len(words) >= 2 and sum(w in vocab for w in words) / len(words) >= 0.7

    # ------------------------------------------------------------- audio io
    def _callback(self, indata, frames, t, status):
        self._raw.put(indata[:, 0].copy())

    def stop(self):
        self._stop.set()

    def run(self):
        from concurrent.futures import ThreadPoolExecutor
        self._pool = ThreadPoolExecutor(1)
        if self.speaker_id:
            try:
                from .speaker import SpeakerID
                self.spk = SpeakerID()
                print(f"[speaker] voices enrolled: {sorted(self.spk.names) or 'none'}")
            except Exception as e:  # noqa: BLE001  model missing / offline: captions still work
                print(f"[speaker] off ({e})")
        try:
            self._load()
        except Exception as e:  # model download / load failure
            self.events.put(("error", f"STT 모델 로드 실패: {e}"))
            return
        try:
            import sounddevice as sd
            stream = sd.InputStream(samplerate=SR, channels=1, dtype="float32", blocksize=FRAME,
                                    device=self.device_index, callback=self._callback)
            stream.start()
        except Exception as e:
            self.events.put(("error", f"마이크 열기 실패: {e}"))
            return
        print("[audio] microphone started")
        try:
            self._loop()
        finally:
            stream.stop()
            stream.close()

    def _loop(self):
        cfg = self.vad
        floor = -50.0
        pre = deque(maxlen=cfg.preroll_ms // 30)
        buf: list[np.ndarray] = []
        above = 0
        silence_ms = 0
        active = False
        seg_id = 0
        seg_start = 0.0
        last_partial = 0.0
        last_level = 0.0
        pending = np.zeros(0, np.float32)

        while not self._stop.is_set():
            try:
                chunk = self._raw.get(timeout=0.2)
            except queue.Empty:
                continue
            pending = np.concatenate([pending, chunk])
            while len(pending) >= FRAME:
                fr, pending = pending[:FRAME], pending[FRAME:]
                db = 20 * np.log10(np.sqrt(np.mean(fr ** 2)) + 1e-9)
                now = time.monotonic()
                if now - last_level > 0.1:
                    self.events.put(("level", db, floor))
                    last_level = now
                is_speech = db > floor + cfg.margin_db
                if not active:
                    # noise floor follows the quiet level (fast down, slow up)
                    floor = min(db, floor) * 0.3 + floor * 0.7 if db < floor else floor * 0.995 + db * 0.005
                    pre.append(fr)
                    above = above + 1 if is_speech else 0
                    if above >= cfg.start_frames:
                        active, buf, silence_ms = True, list(pre), 0
                        seg_id += 1
                        seg_start = now
                        last_partial = now
                        self.events.put(("vad_start", seg_id, now))
                    continue

                buf.append(fr)
                silence_ms = 0 if is_speech else silence_ms + 30
                dur = len(buf) * FRAME / SR
                if silence_ms >= cfg.end_ms or dur >= cfg.max_seg_s:
                    active, above = False, 0
                    t_end = now
                    self.events.put(("vad_end", seg_id, t_end))
                    if dur >= cfg.min_seg_s:
                        audio = np.concatenate(buf)
                        t0 = time.monotonic()
                        spk_job = self._pool.submit(self.spk.identify, audio) if self.spk else None   # alongside STT
                        words: list | None = [] if self.prosody else None
                        text = self.transcribe(audio, beam=2, words=words)
                        t1 = time.monotonic()
                        speaker, spk_sim = spk_job.result() if spk_job else (None, 0.0)
                        pro = self.emphasis(audio, text, words) if text and words is not None else None
                        self.events.put(("final", seg_id, text, {
                            "seg_start": seg_start, "vad_end": t_end, "stt_start": t0, "stt_end": t1,
                            "audio_s": dur, "rtf": (t1 - t0) / max(dur, 1e-3),
                            "prosody_s": time.monotonic() - t1, "prosody": pro,
                            "speaker": speaker, "speaker_sim": spk_sim}))
                    buf = []
                    pre.clear()
                elif self.partials and now - last_partial >= cfg.partial_every_s and dur > 1.0:
                    text = self.transcribe(np.concatenate(buf), beam=1)
                    last_partial = time.monotonic()
                    if text:
                        self.events.put(("partial", seg_id, text))
