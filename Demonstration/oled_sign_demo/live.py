"""Live demo on the VOVI-1.0 board: speech at the board's INMP441 mics -> VoVi sign avatar on the OLEDs.

    board mics (4 ch) --USB serial--> mono mix --> AudioPipeline (VAD + SenseVoice/Whisper STT)
      -> language by script (Hangul -> Korean / KSL, Latin -> English / ASL; --lang to force one)
      -> GlossTranslator(En) -> SignPlayer -> SvgRenderer (same as the glasses LCD)
      --USB serial--> OLED1 avatar (word card when a word has no sign), OLED2 caption + L/R vibration bars
    board mics (4 ch) -> loud_haptics (VOVI-1.0 left/right estimator + loudness) -> motors on GPIO 13-16

Run from the repo root, board on its CP2102 (UART) USB port with vovi_oled_sign flashed:
    .venv/bin/python Demonstration/oled_sign_demo/live.py
    .venv/bin/python Demonstration/oled_sign_demo/live.py --mics 1 3 4 --stt-model base    # leave out a mic
    .venv/bin/python Demonstration/oled_sign_demo/live.py --say "Nice to meet you"        # ASL path
Stop with Ctrl+C; the board then goes back to its baked offline loop after 3 s.
"""
from __future__ import annotations

import argparse
import queue
import re
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt, sosfilt_zi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from board_link import BoardLink  # noqa: E402
from loud_haptics import LoudnessHaptics, send as send_motors  # noqa: E402
from make_frames import FONT, H, W, pages, to_oled  # noqa: E402
from vovi_hud import lang as LANG  # noqa: E402
from vovi_hud.audio import AudioPipeline  # noqa: E402
from vovi_hud.sign import intensity  # noqa: E402
from vovi_hud.sign.dictionary import SignDictionary  # noqa: E402
from vovi_hud.sign.player import SignPlayer  # noqa: E402
from vovi_hud.sign.svgrender import PRESETS, SvgRenderer  # noqa: E402

FPS = 15
CAPTION_S = 6.0          # how long a final caption stays
STT_DEFAULT = "sensevoice"   # vovi_hud.app STT_DEFAULT["ko"]


class BoardAudio(AudioPipeline):
    """AudioPipeline fed by the board's mic stream instead of a sounddevice input."""

    def __init__(self, link: BoardLink, mics=(1, 2, 3, 4), **kw):
        super().__init__(**kw)
        self.link = link
        self.mics = [m - 1 for m in mics]
        self.ready = False                                # the main loop feeds _feed() once the model is up
        # INMP441 + ESP32 I2S: slow DC drift (0-3 Hz) dominates the raw level -> 100 Hz high-pass
        self._sos = butter(4, 100, "hp", fs=16000, output="sos")
        self._zi = sosfilt_zi(self._sos) * 0.0

    def _feed(self, pcm: np.ndarray):
        mono = pcm[:, self.mics].mean(1)                  # board sends all 4 mics (n, 4)
        y, self._zi = sosfilt(self._sos, mono, zi=self._zi)
        self._raw.put(y.astype(np.float32))

    def run(self):
        try:
            self._load()
        except Exception as e:  # noqa: BLE001
            self.events.put(("error", f"STT load failed: {e}"))
            return
        self.ready = True
        print("[audio] board microphones started")
        self._loop()


def font(size: int, bold: bool = True):
    return ImageFont.truetype(FONT, size, index=6 if bold else 0)


def wrap(d: ImageDraw.ImageDraw, text: str, f, width: int, max_lines: int) -> list[str]:
    lines, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=f) <= width:
            cur += ch
            continue
        cut = cur.rfind(" ")
        if cut > 0 and ch != " ":
            lines.append(cur[:cut])
            cur = cur[cut + 1:] + ch
        else:
            lines.append(cur)
            cur = "" if ch == " " else ch
    if cur:
        lines.append(cur)
    return lines[-max_lines:]          # newest words stay visible


def caption_screen(text: str | None, gloss: str | None, amp, speaking: bool, status: str,
                   sign_lang: str = "", level: tuple[float, float] | None = None) -> Image.Image:
    """amp: 4 motor strengths -> L/R vibration bars; amp None -> the mic level bar from `level`
    (dBFS, VAD noise floor), as before the motors were added."""
    img = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(img)
    top = f"{sign_lang} [{gloss}]".strip() if gloss else status
    d.text((W // 2, 6), top, font=font(11, bool(gloss)), fill=1, anchor="mm")
    if text:
        f = font(15)
        lines = wrap(d, text, f, W - 4, 2)
        y0 = 33 - 9 * (len(lines) - 1)
        for i, ln in enumerate(lines):
            d.text((W // 2, y0 + 18 * i), ln, font=f, fill=1, anchor="mm")
    if amp is None:
        # mic level bar (bottom): -60..-10 dBFS, tick at the VAD threshold (floor + 10 dB)
        level_db, floor_db = level or (-90.0, -50.0)
        x = int(np.clip((level_db + 60) / 50, 0, 1) * 112)
        d.rectangle((4, 58, 123, 62), outline=1)
        if x > 0:
            d.rectangle((6, 60, 6 + x, 60), fill=1)
        th = int(np.clip((floor_db + 10 + 60) / 50, 0, 1) * 112) + 6
        d.line((th, 56, th, 57), fill=1)
    else:
        # vibration bars (bottom): left motors grow left from the centre, right motors grow right
        d.rectangle((2, 57, 125, 62), outline=1)
        d.line((63, 55, 63, 62), fill=1)
        left, right = max(amp[2], amp[3]), max(amp[0], amp[1])
        if left > 0.02:
            d.rectangle((62 - int(left * 58), 59, 62, 60), fill=1)
        if right > 0.02:
            d.rectangle((64, 59, 64 + int(right * 58), 60), fill=1)
    if speaking:
        d.ellipse((0, 0, 5, 5), fill=1)
    return img


def word_card(img: Image.Image, word: str) -> Image.Image:
    d = ImageDraw.Draw(img)
    f = font(16)
    lines = wrap(d, word, f, W - 10, 2)
    hgt = 18 * len(lines) + 4
    y0 = (H - hgt) // 2
    d.rounded_rectangle((2, y0, W - 3, y0 + hgt), radius=3, fill=0, outline=1)
    for i, ln in enumerate(lines):
        d.text((W // 2, y0 + 11 + 18 * i), ln, font=f, fill=1, anchor="mm")
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default=None)
    ap.add_argument("--mics", type=int, nargs="+", default=[1, 2, 3, 4], help="mics in the mono mix (drop one that reads 0 - loose jumper)")
    ap.add_argument("--shift", type=int, default=13, help="I2S 32-bit slot >> shift before mu-law (lower = louder)")
    ap.add_argument("--stt-model", default=None, help="default: VoVi's Korean default (sensevoice)")
    ap.add_argument("--stt-threads", type=int, default=3)
    ap.add_argument("--no-partials", dest="partials", action="store_false")
    ap.add_argument("--style", default="sketch", choices=list(PRESETS))
    ap.add_argument("--lang", choices=["auto", "ko", "en"], default="auto",
                    help="auto: Hangul -> Korean / KSL, Latin letters -> English / ASL, per sentence")
    ap.add_argument("--say", default=None, help="skip the mics: play this sentence (test the sign path)")
    ap.add_argument("--say-s", type=float, default=10.0, help="--say: seconds to run")
    ap.add_argument("--haptics", choices=["on", "off"], default="on", help="loudness -> left/right vibration")
    ap.add_argument("--cards", action="store_true",
                    help="also flash words that have no sign as text cards (default: sign clips only; "
                         "the whole sentence is still on OLED2)")
    ap.add_argument("--queue", action="store_true",
                    help="queue every sentence (old behaviour); default: one at a time - speech that ends "
                         "while a sentence is still being signed is dropped")
    ap.add_argument("--haptic-mics", choices=["1_3", "all", "2_4"], default="1_3",
                    help="mics for the left/right decision (VOVI-1.0 best: 1_3)")
    a = ap.parse_args()

    profiles = {}                                   # code -> (Profile, translator)
    for code in (("ko", "en") if a.lang == "auto" else (a.lang,)):
        P = LANG.get(code)
        dic = SignDictionary(P.sign_dir).load()
        profiles[code] = (P, P.make_translator(dic))
        print(f"[sign] {P.sign_language}: {len(dic.clips)} clips from {P.sign_dir.name}")
    L = profiles["ko" if "ko" in profiles else "en"][0]
    player = SignPlayer()
    player.lang = L.code
    sign_lang = {"ko": "KSL", "en": "ASL"}[L.code]

    def lang_of(text: str) -> str:
        if len(profiles) == 1:
            return next(iter(profiles))
        hangul = len(re.findall(r"[가-힣]", text))
        latin = len(re.findall(r"[A-Za-z]", text))
        return "en" if latin > 2 * hangul else "ko"
    renderer = SvgRenderer(360, 400, bare=True)
    style = PRESETS[a.style]

    link = BoardLink(a.port)
    link.set_gain(a.shift)
    hp = LoudnessHaptics(a.haptic_mics)
    audio = None
    if a.say is None:
        audio = BoardAudio(link, mics=a.mics, model_size=a.stt_model or STT_DEFAULT, cpu_threads=a.stt_threads,
                           partials=a.partials, language="en" if a.lang == "en" else "ko", hallucinations=tuple(h for P, _ in profiles.values() for h in P.hallucinations),
                           prosody=False, speaker_id=False)
        audio.start()

    def on_audio(pcm):
        hp.feed(pcm)
        if audio is not None and audio.ready:
            audio._feed(pcm)
    link.on_audio = on_audio

    caption: tuple[str, float] | None = None
    partial: str | None = None
    speaking = False
    level = (-90.0, -50.0)            # (dBFS, VAD noise floor) from the STT pipeline
    status = "STT 로딩 중" if audio else "테스트"
    sent = [b"", b""]
    last_send = [0.0, 0.0]
    seg = 0

    def busy() -> bool:
        """A sentence is still being signed (current item or anything queued)."""
        return player.cur is not None or bool(player.queue)

    def handle(text: str, seg_id: int):
        nonlocal caption, sign_lang
        code = lang_of(text)
        P, translator = profiles[code]
        tokens = translator.translate(text)
        tokens = intensity.apply(text, tokens, P.code, None, 1.0)
        if not a.cards:                       # no text cards / fingerspelled letters on the avatar screen
            tokens = [t for t in tokens if t.kind == "sign"]
        gram = P.classify(text)
        player.lang = P.code                  # mouthing language
        sign_lang = P.sign_language
        player.enqueue(tokens, seg_id, gram)
        caption = (text, time.monotonic() + CAPTION_S)
        seq = " ".join(f"[{t.label}]" if t.kind == "sign" else f"'{t.label}'" for t in tokens)
        print(f"[text] {text}\n[gloss {P.sign_language}] {seq}", flush=True)

    if a.say:
        handle(a.say, 1)

    next_t = t_start = time.monotonic()
    last_beat, last_packets = t_start, 0
    try:
        while True:
            while audio is not None:
                try:
                    ev = audio.events.get_nowait()
                except queue.Empty:
                    break
                k = ev[0]
                if k == "level":
                    level = (ev[1], ev[2])
                    status = "듣는 중"
                elif k == "vad_start":
                    speaking = True
                elif k == "vad_end":
                    speaking = False
                elif k == "partial":
                    if a.queue or not busy():
                        partial = ev[2]
                elif k == "final":
                    partial = None
                    if ev[2] and not a.queue and busy():
                        print(f"[skip] {ev[2]}  (still signing the previous sentence)", flush=True)
                    elif ev[2]:
                        seg += 1
                        handle(ev[2], ev[1])
                elif k == "error":
                    status = "오류"
                    print("[error]", ev[1], flush=True)
            amp = hp.amplitudes() if a.haptics != "off" else None
            if amp is not None:
                send_motors(link, amp)

            if time.monotonic() - last_beat >= 10:     # heartbeat: is audio still coming in?
                pk = link.packets
                print(f"[status] mic {level[0]:6.1f} dBFS (speech above {level[1] + 10:6.1f})  "
                      f"audio packets/s {(pk - last_packets) / (time.monotonic() - last_beat):4.0f}  "
                      f"queue {player.queued_seconds():.1f}s", flush=True)
                last_beat, last_packets = time.monotonic(), pk

            frame, token, _ = player.tick()
            img, _ = renderer.draw(frame, style)
            av = to_oled(img)
            if token is not None and token.clip is None:
                av = word_card(av, token.label)
            now = time.monotonic()
            text = partial + " …" if partial else (caption[0] if caption and caption[1] > now else None)
            gloss = token.label if token is not None and token.clip is not None else None
            cap = caption_screen(text, gloss, amp, speaking, status, sign_lang, level)

            for scr, im in ((0, av), (1, cap)):
                b = pages(im)
                if b != sent[scr] or now - last_send[scr] > 1.0:     # keep-alive: board goes offline after 3 s
                    link.send_frame(scr, b)
                    sent[scr], last_send[scr] = b, now
            next_t += 1 / FPS
            time.sleep(max(0.0, next_t - time.monotonic()))
            if a.say and now - t_start > a.say_s:
                break
    except KeyboardInterrupt:
        pass
    finally:
        if audio is not None:
            audio.stop()
        send_motors(link, np.zeros(4), 0)
        time.sleep(0.1)
        link.close()


if __name__ == "__main__":
    main()
