"""VoVi HUD — laptop prototype.

Camera view of the speaker with speaker-anchored captions and a minimal
sign-language panel generated from the transcript.

    python -m vovi_hud.app                 # camera + mic
    python -m vovi_hud.app --no-mic        # camera only; SPACE injects test sentences
    python -m vovi_hud.app --stt-model base
    python -m vovi_hud.app --lang en       # English speech -> ASL (see lang.py)

Keys
    q / ESC   quit
    m         mode: HUD  <->  MIRROR (your own body through the minimal renderer)
    SPACE     inject next test sentence (no speaking needed)
    1-5       style preset: sketch / full / manual_only / nmm_plain / cartoon
    h b f     cycle hand / body / face detail level
    t d i     toggle motion arcs / depth / impact marks
    [ ]       movement amplification - / +
    , .       non-manual exaggeration (nmm gain) - / +
    n         (MIRROR) calibrate your neutral face: relax and look at the camera for ~1 s
    g         sentence-level grammatical NMM on/off (question, negation, ...)
    o         mouthing on/off
    e         avatar colours: white -> neon line -> neon outline (for see-through displays, --neon)
    a         (--display glasses) avatar only, centred and full-screen <-> full HUD layout (--avatar-only)
    v         save the current sign panel as SVG (results/svg/)
    x         clear sign queue
"""
from __future__ import annotations

import argparse
import csv
import queue
import time
from collections import deque
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np

from . import lang as LANG

# default STT per language (see --stt-model help and README)
STT_DEFAULT = {"ko": "sensevoice", "en": "small.en"}
from . import textdraw as td
from .sign.dictionary import SignDictionary
from .sign.player import SignPlayer
from .sign import intensity
from .sign import nonmanual as nm
from .sign.svgrender import NEON_MODES, PRESETS, SvgRenderer, cycle
from .vision import FaceTracker, HolisticTracker

ROOT = Path(__file__).resolve().parents[1]
CAPTION_TTL = 7.0
PANEL_W, PANEL_H = 360, 400


class LatencyLog:
    def __init__(self):
        (ROOT / "logs").mkdir(exist_ok=True)
        self.path = ROOT / "logs" / f"latency_{time.strftime('%Y%m%d_%H%M%S')}.csv"
        self.rows: dict[int, dict] = {}
        self._f = open(self.path, "w", newline="", encoding="utf-8")
        self._w = csv.writer(self._f)
        self._w.writerow(["seg_id", "audio_s", "stt_s", "rtf", "speech_end_to_text_s",
                          "speech_end_to_sign_s", "n_tokens", "text"])

    def final(self, seg_id, text, info, n_tokens):
        self.rows[seg_id] = dict(info, text=text, n=n_tokens)
        if n_tokens == 0:
            self._write(seg_id, None)

    def sign_started(self, seg_id, t):
        if seg_id in self.rows:
            self._write(seg_id, t)

    def _write(self, seg_id, t_sign):
        r = self.rows.pop(seg_id)
        if "vad_end" not in r:  # injected test sentence
            return
        self._w.writerow([seg_id, f"{r['audio_s']:.2f}", f"{r['stt_end'] - r['stt_start']:.3f}",
                          f"{r['rtf']:.3f}", f"{r['stt_end'] - r['vad_end']:.3f}",
                          "" if t_sign is None else f"{t_sign - r['vad_end']:.3f}", r["n"], r["text"]])
        self._f.flush()

    def close(self):
        self._f.close()


class App:
    def __init__(self, args):
        self.args = args
        self.cap = cv2.VideoCapture(args.camera, cv2.CAP_AVFOUNDATION)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
        self.L = LANG.get(args.lang)
        self.ui = self.L.ui
        if not self.cap.isOpened():
            raise SystemExit(self.ui["no_camera"])
        self.faces = FaceTracker()
        self.holistic: HolisticTracker | None = None
        self.dic = SignDictionary(self.L.sign_dir).load()
        self.translator = self.L.make_translator(self.dic)
        self.player = SignPlayer(max_lag=args.max_lag)
        self.player.lang = self.L.code
        self.renderer = SvgRenderer(PANEL_W, PANEL_H)
        self.style = PRESETS[args.style]
        self.calib: list[dict] | None = None   # collecting neutral-face samples when not None
        self.mode = "HUD"
        self.log = LatencyLog()
        self.player.on_start = self.log.sign_started

        self.captions: dict[int | None, tuple[str, float]] = {}
        self.last_who: tuple[str | None, int | None, float] | None = None   # (speaker label, face id, until)
        self.display = args.display
        self.renderer.bare = self.display in ("transparent", "glasses")
        self._head_t = 0.0
        self.glasses_img = None                  # last S x S frame for the glasses (flipped as sent)
        self.glasses_renderer = SvgRenderer(PANEL_W, PANEL_H, bare=True)   # own motion state
        self.set_neon("" if args.neon == "off" else args.neon)
        self.avatar_only = args.avatar_only      # glasses view: only the avatar, on the laptop window too
        from .glasses_eyes import EyeCalib
        self.eye_cal = EyeCalib(args.glasses_res, args.ipd, flip_right=args.flip)
        self.calib_mode = args.glasses_calib
        self.calib_eye = "right"
        self.link = None
        if args.glasses_host:
            from .glasses_link import PORT, GlassesLink
            host, _, port = args.glasses_host.partition(":")
            self.link = GlassesLink(host, int(port or PORT))
        # hearing person's glasses (display + camera): --hearing-glasses. The camera sees the deaf
        # signer; the recogniser's text goes to this display (the deaf user's glasses keep captions)
        self.hlink = self.hcam = None
        self._hcam_n = -1
        self.recog_hist: deque[tuple[str, float, float]] = deque(maxlen=3)     # (text, prob, time)
        if args.hearing_glasses:
            from .glasses_cam import PORT as CPORT, GlassesCamera
            from .glasses_link import PORT, GlassesLink
            host, _, port = args.hearing_glasses.partition(":")
            # transparent OLED (128x64 mono): crisp edges matter more than bytes -> high JPEG quality
            self.hlink = GlassesLink(host, int(port or PORT), quality=95 if args.hearing_res else 80)
            if args.hearing_cam and args.hearing_cam.split(":")[0] == "local":
                # no camera on the hearing glasses yet: a laptop camera stands in (local = this webcam,
                # shared with the deaf side; local:N = camera N) - the display is still the real glasses
                from .glasses_cam import LocalCamera
                _, _, li = args.hearing_cam.partition(":")
                idx = int(li) if li else -1
                self.hcam = LocalCamera(None if idx < 0 or idx == args.camera else idx, args.width, args.height, None)
            else:
                from .glasses_cam import make_camera
                addrs = (args.hearing_cam or host).split(",")
                # "a,b" = one ESP32-CAM per side (11/28): use the better view; "serial" = ESP32-CAM-MB over USB
                cams = [make_camera(a, args.hearing_cam_rotate) for a in addrs]
                if len(cams) == 1:
                    self.hcam = cams[0]
                else:
                    from .glasses_cam import BestOfCameras
                    self.hcam = BestOfCameras(cams, [a.split(".")[0].split(":")[0] for a in addrs])
            args.recog = True
        elif args.hearing_local is not None:            # no second board: hearing side on the laptop
            from .glasses_cam import LocalCamera, LocalDisplay, SenseCamera
            idx = args.hearing_local
            sense = SenseCamera(args.sense_size, args.sense_kb, args.sense_fps, args.sense_hfov,
                                args.cam_hfov) if args.sense_sim else None
            if args.hearing_cam and args.hearing_cam.split(":")[0] != "local":
                # ESP32-CAM over Wi-Fi feeds the recogniser, the laptop window stands in for the hearing
                # glasses' display (11/28 demo: --hearing-local --hearing-cam vovi-cam-right.local)
                from .glasses_cam import make_camera
                addrs = args.hearing_cam.split(",")
                cams = [make_camera(a, args.hearing_cam_rotate) for a in addrs]
                if len(cams) == 1:
                    self.hcam = cams[0]
                else:
                    from .glasses_cam import BestOfCameras
                    self.hcam = BestOfCameras(cams, [a.split(".")[0].split(":")[0] for a in addrs])
            else:
                self.hcam = LocalCamera(None if idx < 0 or idx == args.camera else idx, args.width, args.height, sense)
            self.hlink = LocalDisplay()
            args.recog = True
        # VoVi Watch (hardware/watch): one 280x240 landscape LCD on the wrist, role deaf (captions + avatar)
        # or hearing (sign recognition text). Camera and mic stay on the laptop. Without --watch-host the
        # "VoVi watch" window shows what the watch would.
        self.wlink = None
        if args.watch:
            if args.watch == "deaf" and (args.glasses_host or args.display == "glasses"):
                raise SystemExit("--watch deaf replaces the deaf user's glasses: drop --glasses-host / --display glasses")
            if args.watch == "hearing" and (args.hearing_glasses or args.hearing_local is not None):
                raise SystemExit("--watch hearing replaces the hearing side: drop --hearing-glasses / --hearing-local")
            if args.watch == "hearing":
                args.recog = True                       # the laptop camera sees the signer
            if args.watch_host:
                from .glasses_link import PORT, GlassesLink
                host, _, port = args.watch_host.partition(":")
                self.wlink = GlassesLink(host, int(port or PORT))
            else:
                from .glasses_cam import LocalDisplay
                self.wlink = LocalDisplay()
        # vibration motors on the temples (hardware/haptics): speaker direction + emotion, --haptics
        self.haptics = None
        self._onset_due = None                  # (time, segment start) for the new-speaker tap
        self._cue_face: tuple[int | None, float] = (None, 0.0)
        self._frame_w = args.width
        if args.haptics:
            from .haptics import Haptics
            self.haptics = Haptics(args.haptics_motors, args.haptics_gain)
        self.history: deque[str] = deque(maxlen=3)
        self.partial: tuple[int, str] | None = None
        self.seg_speaker: dict[int, int | None] = {}
        self.speaking = False
        self.level = (-90.0, -50.0)
        self.status = self.ui["stt_loading"] if not args.no_mic else self.ui["mic_off"]
        self.test_i = 0
        self.test_seg = 100000
        self.last_metric = {}
        self.fps = 0.0

        self.audio = None
        if not args.no_mic:
            from .audio import AudioPipeline
            prompt = self.L.stt_prompt if args.prompt else None
            self.audio = AudioPipeline(args.stt_model, cpu_threads=args.stt_threads,
                                       partials=args.partials, initial_prompt=prompt,
                                       language=self.L.code, hallucinations=self.L.hallucinations,
                                       prosody=args.prosody, speaker_id=args.speaker_id)
            self.audio.start()
        print(f"[sign] {self.L.sign_language} dictionary: {len(self.dic.clips)} clips from {self.dic.root}")

        # sign recognition (ASL or KSL by the model, the user's own signing -> text): --recog
        self.recog = None
        # front camera (cam 1, facing the user: sign recognition + head tracking for passthrough)
        self.front_cap = None
        self.front_frame = None
        if args.front_camera is not None and args.front_camera != args.camera:
            self.front_cap = cv2.VideoCapture(args.front_camera, cv2.CAP_AVFOUNDATION)
            if not self.front_cap.isOpened():
                raise SystemExit(f"front camera {args.front_camera} not found")
        from .passthrough import PassthroughView
        self.view = PassthroughView(args.screen_cm, args.eye_cm, args.cam_hfov, args.cam_offset_cm,
                                    args.scene_m, args.front_hfov)
        self.head_faces = FaceTracker(max_faces=1) if self.front_cap is not None and args.parallax else None
        self.recog_shown: tuple[str, float] | None = None      # (text, until)
        self._recog_t = 0.0
        self.sentence = None                                    # recognised signs -> sentence (--no-sentence: words)
        if args.recog:
            from vovi_recog.live import SignRecognizer
            if args.recog_model is None:                  # KSL model for Korean, ASL otherwise
                ksl = ROOT / "models" / "recog" / "ksl"
                args.recog_model = str(ksl if args.lang == "ko" and (ksl / "model.onnx").exists()
                                       else ROOT / "models" / "recog" / "t500_noface")
            vocab = None
            if args.recog_vocab:
                from vovi_recog.live import read_vocab
                vf = {"demo": ROOT / "data" / ("asl_vocab_demo.txt" if args.lang == "en" else "aihub_vocab_demo.txt")}
                vocab = read_vocab(vf.get(args.recog_vocab, args.recog_vocab))
            self.recog = SignRecognizer(args.recog_model, vocab=vocab)
            if self.recog.allowed is not None:
                print(f"[recog] vocabulary limited to {int(self.recog.allowed.sum())} signs ({args.recog_vocab})")
            self.recog_holistic = HolisticTracker(complexity=1, blendshapes=False)   # as in training
            if args.sentence:
                from vovi_recog.sentence import SentenceBuilder
                self.sentence = SentenceBuilder(self.recog.lang, end_s=args.sentence_pause)
                self.sentence.add("워밍업")                               # load Kiwi now, not at the first sign
                self.sentence.glosses = []
            print(f"[recog] {self.recog.lang} sign recognition: {len(self.recog.glosses)} signs ({self.recog.name}), "
                  f"camera {(('ESP32-CAM ' + (self.args.hearing_cam or 'hearing glasses')) if hasattr(self.hcam, 'addr') or not hasattr(self.hcam, 'index') else 'laptop (hearing side)') if self.hcam else (args.front_camera if self.front_cap else args.camera)}")

    # ------------------------------------------------------------- events
    def handle_text(self, seg_id: int, text: str, info: dict | None, face_id):
        tokens = self.translator.translate(text)
        pro = (info or {}).get("prosody") or {}
        tokens = intensity.apply(text, tokens, self.L.code, pro.get("words"), pro.get("level", 1.0))
        gram = self.L.classify(text)
        who = (info or {}).get("speaker")
        self.captions[face_id] = ((f"{who}: " if who else "") + text, time.monotonic() + CAPTION_TTL)
        self.last_who = (who, face_id, time.monotonic() + CAPTION_TTL)
        self.history.append(text)
        self.player.amplify = self.style.amplify
        self.player.enqueue(tokens, seg_id, gram)
        self.log.final(seg_id, text, info or {}, len(tokens))
        if self.haptics is not None:
            from .haptics import arousal_from
            th = self.face_theta(face_id)
            if th is not None:
                self.haptics.emotion(th, arousal_from(text, pro))
        seq = " ".join((f"[{t.label}]" if t.kind == "sign" else (t.label if t.kind == "fs" else f"'{t.label}'"))
                       + (f"x{t.intensity:.2f}" if abs(t.intensity - 1) > 0.01 else "") for t in tokens)
        print(f"[text] {(info or {}).get('speaker') or ''}{': ' if (info or {}).get('speaker') else ''}{text}\n[gloss] {seq}\n[grammar] {gram.label}  {' '.join(gram.cues)}")

    def poll_audio(self):
        if self.audio is None:
            return
        while True:
            try:
                ev = self.audio.events.get_nowait()
            except queue.Empty:
                return
            kind = ev[0]
            if kind == "level":
                self.level = (ev[1], ev[2])
                if self.status == self.ui["stt_loading"]:
                    self.status = f"{self.ui['listening']} · {self.args.stt_model}"
            elif kind == "vad_start":
                self.speaking = True
                self.faces.reset_talk()
                self._onset_due = time.monotonic() + 0.5      # by then the talking face is known
            elif kind == "vad_end":
                self.speaking = False
                sp = self.faces.speaker()
                self.seg_speaker[ev[1]] = sp.id if sp else None
            elif kind == "partial":
                self.partial = (ev[1], ev[2])
            elif kind == "final":
                _, seg_id, text, info = ev
                if self.partial and self.partial[0] == seg_id:
                    self.partial = None
                if text:
                    self.handle_text(seg_id, text, info, self.seg_speaker.get(seg_id))
                    print(f"[latency] speech end -> text {info['stt_end'] - info['vad_end']:.2f}s "
                          f"(audio {info['audio_s']:.1f}s, RTF {info['rtf']:.2f})")
            elif kind == "error":
                self.status = ev[1]
                print("[error]", ev[1])

    # ------------------------------------------------------------ vibration
    def face_theta(self, face_id) -> float | None:
        """Direction of a face (deg, + = the wearer's right) from its place in the camera image.
        The camera looks the way the wearer looks (glasses camera); --haptics-flip if it faces them."""
        f = dict(self.faces.faces).get(face_id) if face_id is not None else None
        if f is None:
            return None
        x = float(f.center[0]) / max(1, self._frame_w)
        if self.args.mirror and self.display != "passthrough":
            x = 1.0 - x                                       # faces are found in the mirrored image
        th = (x - 0.5) * self.args.cam_hfov
        return -th if self.args.haptics_flip else th

    def step_haptics(self):
        if self.haptics is None:
            return
        now = time.monotonic()
        if self._onset_due is not None and now >= self._onset_due:
            self._onset_due = None
            sp = self.faces.speaker() if self.speaking else None
            last_id, last_t = self._cue_face
            if sp is not None and (sp.id != last_id or now - last_t > 10.0):   # a new speaker only
                th = self.face_theta(sp.id)
                if th is not None:
                    self.haptics.onset(th, now)
                    self._cue_face = (sp.id, now)
                    print(f"[haptics] new speaker at {th:+.0f} deg")
        amps = self.haptics.frame(now)
        if self.link is not None:
            self.link.haptic(amps)
        if self.args.haptics_sim and now - getattr(self, "_hsim_t", 0.0) > 0.04:
            self._hsim_t = now
            cv2.imshow("VoVi haptics (simulator)", self.haptics.draw())

    # ------------------------------------------------------------ drawing
    def draw_captions(self, frame, faces):
        now = time.monotonic()
        H, W = frame.shape[:2]
        by_id = dict(self.faces.faces)        # incl. faces lost for a moment: caption stays put
        for fid, (text, until) in list(self.captions.items()):
            if now > until:
                del self.captions[fid]
                continue
            face = by_id.get(fid)
            if face is None:
                box = td.text_box(text, 30, 760, max_lines=3)
                td.blend(frame, box, (W - box.shape[1]) // 2, H - box.shape[0] - 24)
                continue
            box = td.text_box(text, 28, 460, tail="left", max_lines=4)
            x0, y0, x1, y1 = face.bbox
            x = x1 + 12
            if x + box.shape[1] > W - PANEL_W - 30:  # no room on the right: place above the face
                box = td.text_box(text, 28, 460, tail="down", max_lines=4)
                x = int(face.center[0] - box.shape[1] / 2)
                td.blend(frame, box, max(8, x), max(8, y0 - box.shape[0] - 8))
            else:
                td.blend(frame, box, x, max(8, int(face.center[1] - box.shape[0] / 2)))
        if self.partial:
            sp = max(faces, key=lambda f: f.motion) if faces else None
            box = td.text_box(self.partial[1] + " …", 24, 460, bg=(60, 60, 70, 170), max_lines=2)
            if sp:
                x0, y0, x1, y1 = sp.bbox
                td.blend(frame, box, max(8, int(sp.center[0] - box.shape[1] / 2)), min(H - box.shape[0] - 8, y1 + 10))
            else:
                td.blend(frame, box, 24, H - box.shape[0] - 24)

    # ------------------------------------------------- transparent display
    def set_neon(self, mode: str):
        """Avatar colours (svgrender NEON_MODES): white line art, neon lines, or neon tubes."""
        self.neon = mode
        self.renderer.neon = self.glasses_renderer.neon = mode
        print(f"[avatar] neon: {mode or 'off'}")

    def speaker_side(self, frame_w: int) -> int:
        """-1 left / 0 centre / +1 right / None, from the talking face's position in the
        camera image (back camera facing the others: use --no-mirror)."""
        fid = None
        if self.speaking:
            sp = self.faces.speaker()
            fid = sp.id if sp else None
        elif self.last_who and time.monotonic() < self.last_who[2]:
            fid = self.last_who[1]
        face = dict(self.faces.faces).get(fid) if fid is not None else None
        if face is None:
            return None
        u = face.center[0] / frame_w
        return -1 if u < 0.4 else (1 if u > 0.6 else 0)

    def render_transparent(self, frame, faces):
        """Layout of hardware/hud/HUD Design.jpg on black (black = see-through on a transparent OLED or
        a beam-splitter HUD): speaker-direction arrows at the top, the speaker's name bottom left,
        the sign avatar on the right, the caption at the bottom. No camera image: the real people
        are seen through the display."""
        H, W = frame.shape[:2]
        out = np.zeros_like(frame)
        now = time.monotonic()
        clear = (0, 0, 0, 0)
        # speaker direction arrows
        side = self.speaker_side(W)
        ay, ah, aw = int(0.18 * H), int(0.07 * H), int(0.09 * W)
        for d, x0 in ((-1, int(0.04 * W)), (1, int(0.96 * W) - aw)):
            on = side == d
            col = (245, 245, 245) if on else (55, 55, 55)
            head = aw // 3
            if d < 0:
                pts = [(x0, ay), (x0 + head, ay - ah // 2), (x0 + head, ay - ah // 4), (x0 + aw, ay - ah // 4),
                       (x0 + aw, ay + ah // 4), (x0 + head, ay + ah // 4), (x0 + head, ay + ah // 2)]
            else:
                pts = [(x0 + aw, ay), (x0 + aw - head, ay - ah // 2), (x0 + aw - head, ay - ah // 4), (x0, ay - ah // 4),
                       (x0, ay + ah // 4), (x0 + aw - head, ay + ah // 4), (x0 + aw - head, ay + ah // 2)]
            pts = np.array(pts, np.int32)
            if on:
                cv2.fillPoly(out, [pts], col, cv2.LINE_AA)
            else:
                cv2.polylines(out, [pts], True, col, 2, cv2.LINE_AA)
        # sign avatar, right
        kp_frame, token, _ = self.player.tick()
        img, self.last_metric = self.renderer.draw(kp_frame, self.style)
        if token is not None and token.clip is None:
            size = 120 if token.kind == "fs" else 44
            card = td.text_box(token.label, size, PANEL_W - 40, bg=(60, 60, 60, 255), max_lines=2)
            td.blend(img, card, (PANEL_W - card.shape[1]) // 2, int(PANEL_H * 0.86) - card.shape[0])
        px, py = W - PANEL_W - int(0.03 * W), int(0.36 * H)
        py = min(py, H - PANEL_H - 70)
        out[py:py + PANEL_H, px:px + PANEL_W] = img
        if token is not None and token.kind == "sign":
            td.put_text(out, token.label, px + 8, py + PANEL_H + 4, 22, fg=(200, 200, 200, 255), bg=clear)
        # caption, bottom (left of the avatar)
        area = px - int(0.03 * W)
        live = [(u, t) for t, u in self.captions.values() if u > now]
        text = max(live)[1] if live else None
        who = self.last_who[0] if self.last_who else None
        if text and who and text.startswith(f"{who}: "):      # the name is in the speaker box
            text = text[len(who) + 2:]
        if self.partial:
            text = self.partial[1] + " …"
        y_cap = H - 24
        if text:
            box = td.text_box(text, 32, min(900, area - 20), bg=clear, max_lines=2)
            y_cap = H - box.shape[0] - 18
            td.blend(out, box, max(8, (area - box.shape[1]) // 2), y_cap)
        # recognised sign of the user (text for the user to check)
        if self.recog is not None:
            if self.recog.active:
                rt = f"{self.recog.lang} ▶ …"
            elif self.recog_shown and now < self.recog_shown[1]:
                rt = self.recog_shown[0]
            else:
                rt = None
            if rt:
                box = td.text_box(rt, 24, area - 20, fg=(255, 200, 120, 255), bg=clear, max_lines=1)
                td.blend(out, box, max(8, (area - box.shape[1]) // 2), y_cap - box.shape[0] - 6)
        # speaker, bottom left
        if self.last_who and now < self.last_who[2] and self.last_who[0]:
            box = td.text_box(self.last_who[0], 26, 300, bg=clear, max_lines=1)
            bx, by = int(0.03 * W), int(0.66 * H)
            td.blend(out, box, bx, by)
            cv2.rectangle(out, (bx - 4, by - 4), (bx + box.shape[1] + 4, by + box.shape[0] + 4), (200, 200, 200), 2,
                          cv2.LINE_AA)
        # dim status (reads as a faint line on the glass)
        mic = "●" if self.speaking else "○"
        td.put_text(out, f"VoVi {mic} {self.fps:.0f} fps", 8, 6, 14, fg=(90, 90, 90, 255), bg=clear)
        return out

    # ------------------------------------------------------- glasses
    # avatar region of the 360 x 400 sign panel used for the avatar-only LCD frame: fixed (not
    # fitted per frame, which would make the figure jump), head + raised hands + chest
    LCD_CROP = (20, 55, 340, 385)                       # x0, y0, x1, y1

    def glasses_avatar(self):
        """One player tick + one draw of the glasses avatar: (panel image, token). Shared by the
        laptop layout and the LCD frame so the sign plays at normal speed."""
        kp_frame, token, _ = self.player.tick()
        img, _ = self.glasses_renderer.draw(kp_frame, self.style)
        return img, token

    def render_lcd_avatar(self, S: int, av=None, H: int | None = None) -> np.ndarray:
        """The glasses LCD frame: only the sign avatar, centred and as large as the screen allows
        (no arrows / name / caption). A word without a sign is shown as a centred text card."""
        H = H or S
        img, token = av or self.glasses_avatar()
        x0, y0, x1, y1 = self.LCD_CROP
        img = img[y0:y1, x0:x1]
        sc = min(S / img.shape[1], H / img.shape[0])
        if self.neon != "outline" and sc < 0.5:           # keep lines >= ~3 px on a 128 px screen
            img = cv2.dilate(img, np.ones((3, 3), np.uint8))
        av_img = cv2.resize(img, (max(1, int(img.shape[1] * sc)), max(1, int(img.shape[0] * sc))),
                            interpolation=cv2.INTER_AREA)
        out = np.zeros((H, S, 3), np.uint8)
        ox, oy = (S - av_img.shape[1]) // 2, (H - av_img.shape[0]) // 2
        out[oy:oy + av_img.shape[0], ox:ox + av_img.shape[1]] = av_img
        if token is not None and token.clip is None:      # no sign: the word as a card
            k = min(S, H) / 128
            card = td.text_box(token.label, int(round(18 * k)), S - 4, bg=(60, 60, 60, 255), pad=2, radius=3,
                               max_lines=2)
            td.blend(out, card, (S - card.shape[1]) // 2, (H - card.shape[0]) // 2)
        return out

    def render_glasses(self, S: int, frame_w: int | None = None, H: int | None = None, av=None) -> np.ndarray:
        """The front view of hardware/hud/HUD Design.jpg as seen through the glasses display
        (one small OLED behind a beam splitter, black = see-through): S x S pixels, laid out
        like the design - speaker-direction arrows in the top corners, the speaker's name on
        the left, the sign avatar on the right, the caption across the bottom. Sizes scale with S
        (128: 2 caption lines of ~10 Korean characters; 240: 3 lines). H: a non-square frame
        (the watch: S=280 wide x H=240) - S is then the width."""
        H = H or S
        k = min(S, H) / 128
        out = np.zeros((H, S, 3), np.uint8)
        now = time.monotonic()
        clear = (0, 0, 0, 0)
        # caption (bottom, full width)
        live = [(u, t) for t, u in self.captions.values() if u > now]
        text = max(live)[1] if live else None
        who = self.last_who[0] if self.last_who and now < self.last_who[2] else None
        if text and who and text.startswith(f"{who}: "):
            text = text[len(who) + 2:]
        if self.partial:
            text = self.partial[1] + " …"
        cap_top = H
        if text:
            box = td.text_box(text, int(round(15 * k)), S, bg=clear, pad=1, max_lines=2 if min(S, H) < 200 else 3)
            cap_top = H - box.shape[0]
            td.blend(out, box, (S - box.shape[1]) // 2, cap_top)
        # direction arrows (top corners): filled = the speaker is on that side
        side = self.speaker_side(frame_w) if frame_w else None
        a = int(round(12 * k))
        for d, x0 in ((-1, 1), (1, S - 2 - a)):
            tip = (x0, a // 2 + 1) if d < 0 else (x0 + a, a // 2 + 1)
            base = x0 + a if d < 0 else x0
            pts = np.array([tip, (base, 1), (base, a + 1)], np.int32)
            if side == d:
                cv2.fillPoly(out, [pts], (245, 245, 245), cv2.LINE_AA)
            else:
                cv2.polylines(out, [pts], True, (60, 60, 60), 1, cv2.LINE_AA)
        top = a + int(3 * k)
        if self.recog is not None and self.recog_shown and now < self.recog_shown[1]:   # "my sign was read as ..."
            mb = td.text_box(self.recog_shown[0].split("  (")[0], int(round(10 * k)), S - 2 * a - 6,
                             fg=(255, 200, 120, 255), bg=clear, pad=1, max_lines=1)
            td.blend(out, mb, (S - mb.shape[1]) // 2, 1)
        # sign avatar (right half of the middle band)
        img, token = av or self.glasses_avatar()
        img = img[30:PANEL_H - 10]                                   # drop empty margins above the head
        if self.neon != "outline":   # thicken lines for the small screen (would fill the outline tubes' core)
            img = cv2.dilate(img, np.ones((3, 3), np.uint8), iterations=max(0, int(round(3 / k)) - 1))
        mh = max(8, cap_top - top - 2)
        aw = int(S * 0.55)
        sc = min(aw / img.shape[1], mh / img.shape[0])
        av = cv2.resize(img, (max(1, int(img.shape[1] * sc)), max(1, int(img.shape[0] * sc))), interpolation=cv2.INTER_AREA)
        ax0 = S - av.shape[1] - 1
        out[top:top + av.shape[0], ax0:ax0 + av.shape[1]] = np.maximum(out[top:top + av.shape[0], ax0:ax0 + av.shape[1]], av)
        if token is not None and token.clip is None:                 # no sign: the word as a card
            card = td.text_box(token.label, int(round(14 * k)), aw, bg=(60, 60, 60, 255), pad=2, radius=3, max_lines=1)
            td.blend(out, card, ax0 + max(0, (av.shape[1] - card.shape[1]) // 2), top + max(0, (av.shape[0] - card.shape[0]) // 2))
        # speaker (left of the avatar)
        if who:
            box = td.text_box(who, int(round(12 * k)), ax0 - 4, bg=clear, pad=2, max_lines=2)
            y = top + max(0, (mh - box.shape[0]) // 2)
            td.blend(out, box, 2, y)
            cv2.rectangle(out, (1, y), (2 + box.shape[1], y + box.shape[0]), (200, 200, 200), 1)
        return out

    def eye_views(self, frame_w: int, lcd: bool = False, av=None) -> dict:
        """What each eye should see (view space, before per-eye alignment and optical flip).
        lcd: the avatar-only frame for the glasses LCD instead of the full HUD layout."""
        from .glasses_eyes import pattern
        S = self.args.glasses_res
        eyes = ["left", "right"] if self.args.glasses_eyes == 2 else [self.args.glasses_eye]
        if self.calib_mode:
            return {e: pattern(S, e, e == self.calib_eye) for e in eyes}
        m = 0
        if self.args.glasses_eyes == 2:                       # leave room for the inward shift
            m = int(np.ceil(self.eye_cal.converge_px() + max(abs(self.eye_cal.eyes[e]["dx"]) for e in eyes)))
            m = min(m, S // 4)
        g = self.render_lcd_avatar(S - 2 * m, av) if lcd else self.render_glasses(S - 2 * m, frame_w, av=av)
        if m:
            g = cv2.copyMakeBorder(g, m, m, m, m, cv2.BORDER_CONSTANT, value=(0, 0, 0))
        return {e: g for e in eyes}

    def update_glasses(self, frame_w: int) -> dict:
        """Draw, align per eye (convergence + calibration), flip for the optics and send."""
        two = self.args.glasses_eyes == 2
        av = None if self.calib_mode else self.glasses_avatar()
        views = self.eye_views(frame_w, lcd=self.avatar_only, av=av)   # laptop: full HUD unless --avatar-only
        out = {e: self.eye_cal.apply(v, e, two) for e, v in views.items()}
        self.glasses_img = out
        if self.link is not None:
            sent = out
            if self.args.lcd_layout == "avatar" and not self.avatar_only and not self.calib_mode:   # LCD: avatar alone
                sent = {e: self.eye_cal.apply(v, e, two) for e, v in self.eye_views(frame_w, lcd=True, av=av).items()}
            self.lcd_img = sent
            self.link.send((sent["left"], sent["right"]) if two else next(iter(sent.values())))
        return out

    def render_hearing(self, S: int, H: int | None = None) -> np.ndarray:
        """The hearing person's glasses: what the deaf person in front of them signed, as text
        (newest large in the middle, the two before it small above), black = see-through.
        H: a non-square frame (the watch: S=280 wide x H=240) - S is then the width."""
        H = H or S
        k = min(S, H) / 128
        out = np.zeros((H, S, 3), np.uint8)
        now = time.monotonic()
        clear = (0, 0, 0, 0)
        cam_ok = (self.hcam is not None and self.hcam.latest()[2] < 1.0) or (
            self.hcam is None and self.recog is not None)          # watch: the laptop camera
        lang = self.recog.lang if self.recog else "SIGN"
        head = f"{lang} → {'글' if self.args.lang == 'ko' else 'text'}" if cam_ok else (
            "카메라 연결 중…" if self.args.lang == "ko" else "camera…")
        hb = td.text_box(head, int(round(10 * k)), S, fg=(140, 140, 140, 255), bg=clear, pad=1, max_lines=1)
        td.blend(out, hb, (S - hb.shape[1]) // 2, 1)
        if self.recog is not None and self.recog.active:          # signing now: three dots
            for i in range(3):
                on = int(now * 3) % 3 == i
                cv2.circle(out, (S // 2 + int((i - 1) * 9 * k), H - int(8 * k)), max(1, int(2 * k)),
                           (230, 230, 230) if on else (90, 90, 90), -1, cv2.LINE_AA)
        hist = [h for h in self.recog_hist if now - h[2] < 30]
        if not hist:
            return out
        *old, (text, prob, t) = hist
        y = hb.shape[0] + int(2 * k)
        for o in old[-2:]:                                         # earlier signs, small and dim
            b = td.text_box(o[0], int(round(12 * k)), S - 4, fg=(150, 150, 150, 255), bg=clear, pad=1, max_lines=1)
            td.blend(out, b, (S - b.shape[1]) // 2, y)
            y += b.shape[0]
        fade = 255 if now - t < 8 else 150
        big = td.text_box(text, int(round(26 * k)), S - 4, fg=(fade, fade, fade, 255), bg=clear, pad=1, max_lines=2)
        y_big = max(y + int(2 * k), (H - big.shape[0]) // 2 + int(6 * k))
        td.blend(out, big, (S - big.shape[1]) // 2, min(y_big, H - big.shape[0] - int(14 * k)))
        return out

    def render_hearing_mono(self, W: int = 128, H: int = 64) -> np.ndarray:
        """The hearing glasses' transparent OLED (128x64, one colour): only the newest sign, as big as fits
        (2 lines), every pixel fully on or off (the firmware lights a pixel at >= half brightness);
        no sign yet -> a small status line. Black = see-through."""
        out = np.zeros((H, W, 3), np.uint8)
        now = time.monotonic()
        clear = (0, 0, 0, 0)
        hist = [h for h in self.recog_hist if now - h[2] < 30]
        if hist:
            text = hist[-1][0]
            for size in (30, 26, 22, 18, 16):                      # biggest font that shows the whole sign
                b = td.text_box(text, size, W, fg=(255, 255, 255, 255), bg=clear, pad=0, max_lines=4)
                if b.shape[0] <= H - 6 and b.shape[1] <= W:
                    break
            else:                                                  # too long even small: keep its newest end
                b = td.text_box(text, 16, W, fg=(255, 255, 255, 255), bg=clear, pad=0, max_lines=2)
            b = b[:H, :W]
            td.blend(out, b, (W - b.shape[1]) // 2, max(0, (H - 6 - b.shape[0]) // 2))
        else:
            cam_ok = self.hcam is not None and self.hcam.latest()[2] < 1.0
            ko = self.args.lang == "ko"
            msg = ("수어를 보여 주세요" if ko else "sign to me") if cam_ok else ("카메라 연결 중" if ko else "camera...")
            b = td.text_box(msg, 16, W, fg=(255, 255, 255, 255), bg=clear, pad=0, max_lines=2)[:H, :W]
            td.blend(out, b, (W - b.shape[1]) // 2, (H - b.shape[0]) // 2)
        if self.recog is not None and self.recog.active:          # signing now: a moving dot along the bottom
            i = int(now * 3) % 3
            cv2.rectangle(out, (W // 2 - 10 + 8 * i, H - 4), (W // 2 - 8 + 8 * i, H - 2), (255, 255, 255), -1)
        return np.where(out >= 128, 255, 0).astype(np.uint8)

    def update_hearing(self) -> np.ndarray | None:
        """Draw the hearing glasses' frame, flip it like the (same, right-eye) module and send it."""
        if self.hlink is None:
            return None
        from .glasses_eyes import FLIP_CODE
        if self.args.hearing_res:                               # transparent OLED: its own size and layout
            w, _, h = self.args.hearing_res.partition("x")
            img = self.render_hearing_mono(int(w), int(h))
        else:
            img = self.render_hearing(self.args.glasses_res)
        fl = self.args.flip
        if fl != "none" and self.args.hearing_local is None:      # laptop window: not through a mirror
            img = cv2.flip(img, FLIP_CODE[fl])
        self.hlink.send(img)
        return img

    WATCH_W, WATCH_H = 280, 240                         # 1.69" 240x280 LCD turned landscape (firmware ROTATION 1)

    def update_watch(self, frame_w: int) -> np.ndarray:
        """Draw the watch frame for its role and send it (rotated 180 if the board is mounted the other way)."""
        W, H = self.WATCH_W, self.WATCH_H
        img = (self.render_glasses(W, frame_w, H) if self.args.watch == "deaf"
               else self.render_hearing(W, H))
        sent = cv2.rotate(img, cv2.ROTATE_180) if self.args.watch_rotate == 180 else img
        self.wlink.send(sent)
        return img

    def show_watch(self, img: np.ndarray):
        """Laptop window: the watch screen at 2x with visible pixels (+ the camera for the hearing role)."""
        now = time.monotonic()
        if now - getattr(self, "_wshow_t", 0.0) < 0.1:
            return
        self._wshow_t = now
        disp = cv2.resize(img, (img.shape[1] * 2, img.shape[0] * 2), interpolation=cv2.INTER_NEAREST)
        disp = cv2.copyMakeBorder(disp, 36, 8, 8, 8, cv2.BORDER_CONSTANT, value=(40, 40, 40))
        role = "농인용" if self.args.watch == "deaf" else "청인용"
        td.put_text(disp, f"VoVi Watch {role} {self.WATCH_W}x{self.WATCH_H} · {self.wlink.status()}", 8, 6, 15)
        cv2.imshow("VoVi watch", disp)

    def show_hearing(self, sent: np.ndarray | None):
        """Laptop window for the hearing glasses: its camera (with the recogniser's state) + its display."""
        now = time.monotonic()
        if sent is None or now - getattr(self, "_hshow_t", 0.0) < 0.1:
            return
        self._hshow_t = now
        cam, _, age = self.hcam.latest()
        if cam is not None and age < 2:
            cam = cam.copy()
            if not self.args.no_skeleton:
                self.draw_skeleton(cam)
            cam = cv2.resize(cam, (480, 360))
        else:
            cam = np.zeros((360, 480, 3), np.uint8)
        disp = cv2.resize(sent, (360, 360), interpolation=cv2.INTER_NEAREST)
        out = np.hstack([cam, np.full((360, 8, 3), 40, np.uint8), disp])
        td.put_text(out, f"{self.hcam.status()} · {self.hlink.status()}", 6, 6, 13, bg=(0, 0, 0, 160))
        cv2.imshow("VoVi hearing glasses", out)

    def draw_skeleton(self, img):
        """What the recogniser sees: MediaPipe Holistic body (upper) + both hands on the camera image."""
        res, t = getattr(self, "recog_res", (None, 0.0))
        if res is None or time.monotonic() - t > 0.5:
            return
        import mediapipe as mp
        H = mp.solutions.holistic
        h, w = img.shape[:2]

        def draw(lm, conns, keep, col, r):
            pts = {i: (int(p.x * w), int(p.y * h)) for i, p in enumerate(lm.landmark)
                   if i in keep and getattr(p, "visibility", 1.0) > 0.3}
            for a, b in conns:
                if a in pts and b in pts:
                    cv2.line(img, pts[a], pts[b], col, 2, cv2.LINE_AA)
            for q in pts.values():
                cv2.circle(img, q, r, col, -1, cv2.LINE_AA)
        if res.pose_landmarks:                                          # upper body only (no legs)
            draw(res.pose_landmarks, H.POSE_CONNECTIONS, set(range(23)), (80, 200, 255), 3)
        for lm, col in ((res.left_hand_landmarks, (90, 230, 90)), (res.right_hand_landmarks, (255, 140, 60))):
            if lm:
                draw(lm, H.HAND_CONNECTIONS, set(range(21)), col, 3)
        hands = sum(x is not None for x in (res.left_hand_landmarks, res.right_hand_landmarks))
        state = "수어 중" if self.recog is not None and self.recog.active else "대기"
        td.put_text(img, f"MediaPipe Holistic · 손 {hands}개 · {state}", 8, img.shape[0] - 34, 18,
                    bg=(0, 0, 0, 160))

    def show_glasses(self, frame) -> np.ndarray:
        """Laptop preview of the glasses display: the S x S image scaled up with visible pixels."""
        S = self.args.glasses_res
        imgs = self.update_glasses(frame.shape[1])            # as sent to the displays (flipped)
        H, W = frame.shape[:2]
        n = len(imgs)
        z = max(1, min((H - 80) // S, (W - 40 * n) // (S * n)))
        out = np.zeros_like(frame)
        gap = 30
        x = (W - n * S * z - (n - 1) * gap) // 2
        y0 = (H - S * z) // 2
        for e in ("left", "right"):
            if e not in imgs:
                continue
            big = cv2.resize(imgs[e], (S * z, S * z), interpolation=cv2.INTER_NEAREST)
            out[y0:y0 + S * z, x:x + S * z] = big
            cv2.rectangle(out, (x - 1, y0 - 1), (x + S * z, y0 + S * z),
                          (80, 200, 255) if self.calib_mode and e == self.calib_eye else (70, 70, 70), 1)
            c = self.eye_cal.eyes[e]
            td.put_text(out, f"{e}  dx {c['dx']:+.1f} dy {c['dy']:+.1f} rot {c['rot']:+.1f}°  flip {c['flip']}",
                        x, y0 + S * z + 6, 14, fg=(150, 150, 150, 255), bg=(0, 0, 0, 0))
            x += S * z + gap
        link = f" · {self.link.status()}" if self.link else ""
        conv = f" · converge {self.eye_cal.converge_px():.1f} px/eye" if n == 2 else ""
        td.put_text(out, f"glasses {S}x{S} x{n} (as sent: flipped for the optics) · black = see-through{conv}{link}",
                    8, 6, 14, fg=(150, 150, 150, 255), bg=(0, 0, 0, 0))
        if self.calib_mode:
            td.put_text(out, "CALIBRATE: tab = other eye · j/l left/right · i/k up/down (0.5 px) · u/o rotate · "
                             "f flip · s save · y done", 8, H - 30, 15, fg=(80, 200, 255, 255), bg=(0, 0, 0, 0))
        return out

    def calib_key(self, k) -> bool:
        """Keys while calibrating the eyes; True if the key was used."""
        e = self.eye_cal.eyes[self.calib_eye]
        step = 0.5
        if k == 9:                                            # tab
            self.calib_eye = "left" if self.calib_eye == "right" else "right"
        elif k == ord("j"):
            e["dx"] -= step
        elif k == ord("l"):
            e["dx"] += step
        elif k == ord("i"):
            e["dy"] -= step
        elif k == ord("k"):
            e["dy"] += step
        elif k == ord("u"):
            e["rot"] -= 0.2
        elif k == ord("o"):
            e["rot"] += 0.2
        elif k == ord("f"):
            order = ["none", "h", "v", "hv"]
            e["flip"] = order[(order.index(e["flip"]) + 1) % 4]
        elif k == ord("s"):
            print(f"[glasses] calibration saved: {self.eye_cal.save()}")
        elif k == ord("y"):
            self.calib_mode = False
        else:
            return False
        return True

    # ------------------------------------------------------- passthrough
    def render_passthrough(self, frame, faces):
        """Back-camera view cropped to the screen's angle (the screen looks like a window, see
        passthrough.py) + the HUD on top: captions next to the real faces, an arrow when the
        speaker is outside the screen, the sign avatar on the right."""
        H, W = frame.shape[:2]
        out = self.view.render(frame, W, H)
        now = time.monotonic()
        by_id = dict(self.faces.faces)

        def vbox(face):
            x0, y0 = self.view.to_view(face.bbox[0], face.bbox[1])
            x1, y1 = self.view.to_view(face.bbox[2], face.bbox[3])
            return int(x0), int(y0), int(x1), int(y1)

        for f in faces:                                          # face corners, green = talking
            x0, y0, x1, y1 = vbox(f)
            if x1 < 0 or x0 > W:
                continue
            col = (80, 220, 120) if self.speaking and f.motion > 0.004 else (200, 200, 200)
            L = int(0.18 * (x1 - x0))
            for (cx, cy, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                cv2.line(out, (cx, cy), (cx + dx * L, cy), col, 2, cv2.LINE_AA)
                cv2.line(out, (cx, cy), (cx, cy + dy * L), col, 2, cv2.LINE_AA)
        # avatar panel (normal dark card: readable over video)
        kp_frame, token, _ = self.player.tick()
        img, self.last_metric = self.renderer.draw(kp_frame, self.style)
        if token is not None and token.clip is None:
            size = 120 if token.kind == "fs" else 44
            card = td.text_box(token.label, size, PANEL_W - 40, bg=(70, 60, 50, 230), max_lines=2)
            td.blend(img, card, (PANEL_W - card.shape[1]) // 2, int(PANEL_H * 0.86) - card.shape[0])
        px, py = W - PANEL_W - 20, min(int(0.36 * H), H - PANEL_H - 70)
        out[py:py + PANEL_H, px:px + PANEL_W] = img
        if token is not None and token.kind == "sign":
            td.put_text(out, token.label, px + 8, py + PANEL_H + 4, 22)
        # captions: on the real face when it is on screen, else at the bottom + direction arrow
        area = px - 20
        bottom = None
        off_side = None
        for fid, (text, until) in list(self.captions.items()):
            if now > until:
                continue
            face = by_id.get(fid)
            if face is not None:
                x0, y0, x1, y1 = vbox(face)
                cx = (x0 + x1) / 2
                if 0 <= cx <= area:
                    box = td.text_box(text, 28, 440, tail="left", max_lines=4)
                    x = min(x1 + 12, area - box.shape[1])
                    td.blend(out, box, max(8, x), int(np.clip((y0 + y1) / 2 - box.shape[0] / 2, 8, H - box.shape[0] - 8)))
                    continue
                off_side = -1 if cx < 0 else 1
            if bottom is None or until > bottom[1]:
                bottom = (text, until)
        if self.speaking:                                        # live: arrow toward an off-screen talker
            sp = self.faces.speaker()
            if sp is not None:
                cx = (vbox(sp)[0] + vbox(sp)[2]) / 2
                off_side = -1 if cx < 0 else (1 if cx > W else None)
        if off_side:
            ay, ah, aw = int(0.18 * H), int(0.08 * H), int(0.09 * W)
            x0 = int(0.03 * W) if off_side < 0 else int(0.97 * W) - aw
            tip, base = (x0, x0 + aw // 3) if off_side < 0 else (x0 + aw, x0 + aw - aw // 3)
            tail = x0 + aw if off_side < 0 else x0
            pts = np.array([(tip, ay), (base, ay - ah // 2), (base, ay - ah // 4), (tail, ay - ah // 4),
                            (tail, ay + ah // 4), (base, ay + ah // 4), (base, ay + ah // 2)], np.int32)
            cv2.fillPoly(out, [pts], (245, 245, 245), cv2.LINE_AA)
            cv2.polylines(out, [pts], True, (40, 40, 40), 2, cv2.LINE_AA)
        if self.partial:
            bottom = (self.partial[1] + " …", now + 1)
        y_cap = H - 24
        if bottom:
            box = td.text_box(bottom[0], 30, min(900, area - 20), max_lines=2)
            y_cap = H - box.shape[0] - 18
            td.blend(out, box, max(8, (area - box.shape[1]) // 2), y_cap)
        if self.recog is not None:
            rt = f"{self.recog.lang} ▶ …" if self.recog.active else (
                self.recog_shown[0] if self.recog_shown and now < self.recog_shown[1] else None)
            if rt:
                box = td.text_box(rt, 24, area - 20, fg=(255, 200, 120, 255), bg=(0, 0, 0, 170), max_lines=1)
                td.blend(out, box, max(8, (area - box.shape[1]) // 2), y_cap - box.shape[0] - 6)
        mic = "●" if self.speaking else "○"
        par = "head" if self.head_faces is not None else "fixed"
        td.put_text(out, f"VoVi passthrough · {self.view.crop_fraction() * 100:.0f}% crop · {par} · {mic} {self.fps:.0f} fps",
                    8, 6, 14, bg=(0, 0, 0, 120))
        return out

    def step_front(self):
        """Read the front camera once per loop; head tracking for the passthrough window."""
        if self.front_cap is None:
            return
        ok, img = self.front_cap.read()
        self.front_frame = img if ok else None
        if not ok or self.head_faces is None or self.display != "passthrough":
            return
        now = time.monotonic()
        if now - self._head_t < 1 / 15:
            return
        self._head_t = now
        fs = self.head_faces.process(img)
        if fs:
            f = max(fs, key=lambda f: f.bbox[2] - f.bbox[0])
            self.view.update_head(f.center, img.shape[1], img.shape[0])

    def draw_faces(self, frame, faces):
        for f in faces:
            x0, y0, x1, y1 = f.bbox
            talking = self.speaking and f.motion > 0.004
            col = (80, 220, 120) if talking else (160, 160, 160)
            L = int(0.18 * (x1 - x0))
            for (cx, cy, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                cv2.line(frame, (cx, cy), (cx + dx * L, cy), col, 3, cv2.LINE_AA)
                cv2.line(frame, (cx, cy), (cx, cy + dy * L), col, 3, cv2.LINE_AA)

    def sign_panel(self, frame, live_kp=None):
        if live_kp is not None or self.mode == "MIRROR":
            kp_frame, token = live_kp, None
        else:
            kp_frame, token, _ = self.player.tick()
        self.renderer.mirror = self.mode == "MIRROR" and self.args.mirror  # selfie view in MIRROR
        img, metric = self.renderer.draw(kp_frame, self.style)
        self.last_metric = metric
        feat = nm.features(kp_frame) if kp_frame is not None else None
        if self.calib is not None and feat is not None:
            self.calib.append(feat)
            if len(self.calib) >= 30:
                self.renderer.neutral = nm.calibrate(self.calib)
                self.calib = None
                print("[nmm] neutral face calibrated:",
                      {k: round(v, 3) for k, v in self.renderer.neutral.items()})
        if token is not None and token.clip is None:  # no sign clip: letter / word card
            size = 120 if token.kind == "fs" else 44
            card = td.text_box(token.label, size, PANEL_W - 40, bg=(70, 60, 50, 230), max_lines=2)
            td.blend(img, card, (PANEL_W - card.shape[1]) // 2, int(PANEL_H * 0.86) - card.shape[0])  # keep the face visible
        if kp_frame is None and token is None:
            hint = self.ui["waiting"] if self.mode == "HUD" else self.ui["stand"]
            td.put_text(img, hint, 12, PANEL_H // 2 - 14, 22, bg=(0, 0, 0, 0))
        label = ""
        if token is not None:
            label = {"sign": f"{self.ui['sign']} [{token.label}]", "fs": f"{self.ui['fs']} {token.label}",
                     "text": f"{self.ui['no_sign']} · {token.label}"}[token.kind]
        H, W = frame.shape[:2]
        x, y = W - PANEL_W - 20, H - PANEL_H - 70
        cv2.rectangle(frame, (x - 3, y - 3), (x + PANEL_W + 2, y + PANEL_H + 2), (90, 90, 90), 2)
        frame[y:y + PANEL_H, x:x + PANEL_W] = img
        lag = self.player.queued_seconds()
        gram = self.player.current_grammar
        gtxt = f"  · {gram.label}" if gram and self.mode == "HUD" else ""
        if not self.player.grammar_on:
            gtxt = f"  · {self.ui['grammar_off']}"
        if not self.player.mouthing_on:
            gtxt += f"  · {self.ui['mouthing_off']}"
        td.put_text(frame, f"{label}{gtxt}   {self.ui['queue']} {lag:.1f}s", x, y + PANEL_H + 8, 20)
        td.put_text(frame, f"{self.style.label()}  ink {metric['ink'] * 100:.1f}%  prim {metric['primitives']}",
                    x, y - 34, 16, bg=(0, 0, 0, 120))
        if self.mode == "MIRROR":  # live non-manual measures (deviation from neutral)
            ch = self.renderer.last_channels
            yaw, pitch, roll = (np.degrees(x) for x in self.renderer.last_head)
            src = "MediaPipe blendshape" if kp_frame is not None and kp_frame.get("nmm") else "geometry"
            lines = [f"{self.ui['nmm']} ({src})", f"head yaw {yaw:+.0f}° pitch {pitch:+.0f}° roll {roll:+.0f}°"]
            if ch:
                top = sorted(((v, k) for k, v in ch.items() if v > 0.15), reverse=True)[:10]
                lines += [f"{k:18s} {'█' * int(v * 10):10s} {v:.2f}" for v, k in top]
            else:
                lines.append(self.ui["no_face"])
            if self.calib is not None:
                lines.insert(0, f"{self.ui['calib']} {len(self.calib)}/30")
            td.put_text(frame, "\n".join(lines), x - 330, y, 15, bg=(0, 0, 0, 150), max_w=320)

    def step_recog(self, raw):
        """Run the recogniser on ~15 fps of the signer camera (unmirrored image)."""
        if self.recog is None:
            return
        now = time.monotonic()
        if self.sentence is not None and (done := self.sentence.poll(now)):   # pause: sentence finished
            self.history.append(f"[{self.recog.lang} → {self.args.lang}] {done}")
            if self.recog_hist:                         # '저 회사 …' -> '저는 회사예요.' on the display
                _, p, t = self.recog_hist[-1]
                self.recog_hist[-1] = (done, p, t)
            print(f"[sentence] {done}")
        if now - self._recog_t < 1 / 15 - 0.005:
            return
        self._recog_t = now
        if self.hcam is not None:                       # the hearing person's glasses camera
            img, n, age = self.hcam.latest()
            if img is None or n == self._hcam_n or age > 1.0:
                return
            self._hcam_n = n
        else:
            img = self.front_frame if self.front_cap is not None else raw
        if img is None:
            return
        _, res = self.recog_holistic.process(img)
        self.recog_res = (res, now)                     # for the skeleton overlay (show_hearing)
        r = self.recog.feed_holistic(res, now)
        if r is not None:
            text = r.gloss if r.prob >= 0.5 else f"{r.gloss}?"
            self.recog_shown = (f"{self.recog.lang} ▶ {text}  ({r.prob * 100:.0f}%)", now + 4.0)
            self.history.append(f"[{self.recog.lang}] {text}")
            alts = ", ".join(f"{g} {p * 100:.0f}%" for g, p in r.top[1:])
            print(f"[recog] {r.gloss} {r.prob:.2f} ({r.frames} frames, {1000 * (r.t_done - r.t_end):.0f} ms) | {alts}")
            if self.sentence is not None:               # signs so far -> one sentence (vovi_recog.sentence)
                same = self.sentence.open
                sent = self.sentence.add(r.gloss, now)
                if same and self.recog_hist:            # the hearing display shows the growing sentence
                    self.recog_hist[-1] = (sent, r.prob, now)
                else:
                    self.recog_hist.append((sent, r.prob, now))
                print(f"[sentence] {' '.join(self.sentence.glosses)} -> {sent} ({self.sentence.ms:.1f} ms)")
            else:
                self.recog_hist.append((text, r.prob, now))

    def draw_recog(self, frame):
        if self.recog is None:
            return
        H = frame.shape[0]
        now = time.monotonic()
        if self.recog.active:
            td.put_text(frame, f"{self.recog.lang} ▶ …", 16, H - 64, 26, bg=(40, 40, 40, 170))
        elif self.recog_shown and now < self.recog_shown[1]:
            td.put_text(frame, self.recog_shown[0], 16, H - 64, 30, bg=(120, 70, 20, 210))

    def draw_status(self, frame):
        db, floor = self.level
        mic = "●" if self.speaking else "○"
        td.put_text(frame, f"VoVi HUD · {self.L.sign_language} · {self.mode} · {self.status} · {mic} · {self.fps:.0f} fps", 16, 14, 20)
        if self.audio is not None:
            w = int(np.clip((db + 70) / 60, 0, 1) * 200)
            cv2.rectangle(frame, (16, 50), (216, 58), (60, 60, 60), -1)
            cv2.rectangle(frame, (16, 50), (16 + w, 58), (80, 220, 120) if self.speaking else (180, 180, 180), -1)
            fx = int(np.clip((floor + self.audio.vad.margin_db + 70) / 60, 0, 1) * 200)
            cv2.line(frame, (16 + fx, 46), (16 + fx, 62), (0, 200, 255), 2)
        for i, line in enumerate(self.history):
            td.put_text(frame, line, 16, 76 + i * 34, 18, bg=(0, 0, 0, 110), max_w=700)

    # --------------------------------------------------------------- keys
    def on_key(self, k):
        if k in (ord("q"), 27):
            return False
        if self.calib_mode and self.calib_key(k):
            return True
        if k == ord("y"):                                    # eye calibration for the glasses
            self.calib_mode = True
            return True
        if k == ord("m"):
            self.mode = "MIRROR" if self.mode == "HUD" else "HUD"
            if self.mode == "MIRROR" and self.holistic is None:
                self.holistic = HolisticTracker()
            self.renderer.reset_motion()
        elif k == ord(" "):
            text = self.L.test_sentences[self.test_i % len(self.L.test_sentences)]
            self.test_i += 1
            self.test_seg += 1
            sp = self.faces.speaker()
            self.handle_text(self.test_seg, text, None, sp.id if sp else None)
        elif ord("1") <= k <= ord("5"):
            self.style = PRESETS[list(PRESETS)[k - ord("1")]]
        elif k in (ord("h"), ord("b"), ord("f")):
            self.style = cycle(self.style, {"h": "hand", "b": "body", "f": "face"}[chr(k)])
        elif k in (ord("d"), ord("t"), ord("i")):
            name = {"d": "depth", "t": "motion", "i": "impact"}[chr(k)]
            self.style = replace(self.style, **{name: not getattr(self.style, name)})
        elif k in (ord("["), ord("]")):
            a = self.style.amplify + (0.1 if k == ord("]") else -0.1)
            self.style = replace(self.style, amplify=float(np.clip(a, 0.5, 2.0)))
        elif k in (ord(","), ord(".")):
            g = self.style.nmm_gain + (0.25 if k == ord(".") else -0.25)
            self.style = replace(self.style, nmm_gain=float(np.clip(g, 0.0, 4.0)))
        elif k == ord("n"):
            if self.mode != "MIRROR":
                self.on_key(ord("m"))
            self.calib = []
        elif k == ord("v") and getattr(self.renderer, "last_svg", None):
            d = ROOT / "results" / "svg"
            d.mkdir(parents=True, exist_ok=True)
            p = d / f"panel_{time.strftime('%Y%m%d_%H%M%S')}.svg"
            p.write_text(self.renderer.last_svg, encoding="utf-8")
            print(f"[svg] saved {p}")
        elif k == ord("g"):
            self.player.grammar_on = not self.player.grammar_on
        elif k == ord("o"):
            self.player.mouthing_on = not self.player.mouthing_on
        elif k == ord("x"):
            self.player.clear()
        elif k == ord("a"):                              # glasses view: avatar only <-> full layout
            self.avatar_only = not self.avatar_only
            print(f"[avatar] avatar only: {'on' if self.avatar_only else 'off'}")
        elif k == ord("e"):                              # white -> neon line -> neon outline
            self.set_neon(NEON_MODES[(NEON_MODES.index(self.neon) + 1) % len(NEON_MODES)])
        elif k == ord("w"):                              # camera HUD -> transparent -> passthrough
            order = ["camera", "transparent", "passthrough", "glasses"]
            self.display = order[(order.index(self.display) + 1) % len(order)]
            self.renderer.bare = self.display in ("transparent", "glasses")
        elif k == ord("c"):                              # passthrough: head is now centred
            self.view.calibrate()
        return True

    # --------------------------------------------------------------- loop
    def run(self):
        cv2.namedWindow("VoVi HUD", cv2.WINDOW_NORMAL)
        if self.args.fullscreen:
            cv2.setWindowProperty("VoVi HUD", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        t_prev = time.monotonic()
        try:
            while True:
                ok, raw = self.cap.read()
                if not ok:
                    print(self.ui["no_frame"])
                    break
                if self.hcam is not None and getattr(self.hcam, "index", 0) is None:
                    self.hcam.push(raw)                  # --hearing-local: one webcam for both sides
                # passthrough: the back camera image as is (it looks the same way as the user)
                mirror = self.args.mirror and self.display != "passthrough"
                frame = cv2.flip(raw, 1) if mirror else raw.copy()
                self.step_front()
                self.poll_audio()
                self._frame_w = frame.shape[1]
                self.step_haptics()
                live_kp = None
                if self.mode == "HUD":
                    faces = self.faces.process(frame)
                    if self.speaking:
                        self.faces.accumulate_talk()
                    if self.display == "camera":
                        self.draw_faces(frame, faces)
                        self.draw_captions(frame, faces)
                else:
                    faces = []
                    live_kp, _ = self.holistic.process(raw)  # un-flipped: true left/right
                self.step_recog(raw)
                if self.display == "transparent" and self.mode == "HUD":
                    show = self.render_transparent(frame, faces)
                elif self.display == "passthrough" and self.mode == "HUD":
                    show = self.render_passthrough(frame, faces)
                elif self.display == "glasses" and self.mode == "HUD":
                    show = self.show_glasses(frame)
                else:
                    self.sign_panel(frame, live_kp)
                    self.draw_status(frame)
                    self.draw_recog(frame)
                    show = frame
                if self.link is not None and self.display != "glasses":     # glasses get their own frame
                    self.update_glasses(frame.shape[1])
                if self.hlink is not None:                                  # hearing person's glasses
                    self.show_hearing(self.update_hearing())
                if self.wlink is not None:                                  # VoVi Watch
                    self.show_watch(self.update_watch(frame.shape[1]))
                if self.args.flip != "none" and self.display != "glasses":   # beam splitter: the glass mirrors the screen
                    show = cv2.flip(show, {"h": 1, "v": 0, "hv": -1}[self.args.flip])
                now = time.monotonic()
                self.fps = 0.9 * self.fps + 0.1 / max(now - t_prev, 1e-3)
                t_prev = now
                cv2.imshow("VoVi HUD", show)
                if not self.on_key(cv2.waitKey(1) & 0xFF):
                    break
        finally:
            if self.audio:
                self.audio.stop()
            self.cap.release()
            if self.front_cap is not None:
                self.front_cap.release()
            if self.link is not None:
                print(f"[glasses] {self.link.status()}, {self.link.bytes / max(1, self.link.sent):.0f} B/frame")
                self.link.close()
            if self.hlink is not None:
                print(f"[hearing] {self.hlink.status()} · {self.hcam.status()}")
                self.hlink.close()
                self.hcam.close()
            if self.wlink is not None:
                print(f"[watch] {self.wlink.status()}")
                self.wlink.close()
            if self.recog is not None:
                self.recog_holistic.close()
            self.faces.close()
            self.log.close()
            cv2.destroyAllWindows()
            print(f"[log] latency log: {self.log.path}")


def main():
    ap = argparse.ArgumentParser(description="VoVi HUD laptop prototype")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--no-mirror", dest="mirror", action="store_false",
                    help="do not flip the image (use for a rear/external camera facing others)")
    ap.add_argument("--no-mic", action="store_true")
    ap.add_argument("--no-speaker-id", dest="speaker_id", action="store_false",
                    help="no voice speaker labels (enroll voices: python -m vovi_hud.speaker --enroll NAME)")
    ap.add_argument("--no-prosody", dest="prosody", action="store_false",
                    help="no voice emphasis (skips Whisper word timestamps, slightly faster STT)")
    ap.add_argument("--stt-model", default=None,
                    help="default per language: ko -> sensevoice (lowest CER in clean and noisy Korean, "
                         "~5x faster, results/stt/), en -> small.en (Whisper; SenseVoice returned nothing "
                         "on Korean-accented English). Or any faster-whisper model: tiny/base/small/medium")
    ap.add_argument("--stt-threads", type=int, default=3)
    ap.add_argument("--partials", action="store_true",
                    help="show interim captions while speaking (extra CPU; best with --stt-model base)")
    ap.add_argument("--prompt", action="store_true", help="bias STT with meeting vocabulary")
    ap.add_argument("--style", default="sketch", choices=list(PRESETS))
    ap.add_argument("--lang", default="ko", choices=list(LANG.PROFILES),
                    help="ko: Korean speech -> KSL, en: English speech -> ASL")
    ap.add_argument("--max-lag", type=float, default=8.0, help="max seconds of queued signing")
    ap.add_argument("--display", default="camera", choices=["camera", "transparent", "passthrough", "glasses"],
                    help="transparent: black background, no camera image, layout of hardware/hud/HUD Design.jpg "
                         "(transparent OLED / beam-splitter HUD). passthrough: the screen looks transparent - "
                         "the back camera (--camera) cropped to the screen's angle, HUD on top. Key w switches")
    ap.add_argument("--neon", default="off", choices=["off", "line", "outline"],
                    help="avatar in fluorescent colours for a see-through display (black = clear): "
                         "line = neon lines + glow, outline = head/body/arms as neon tubes with a clear core "
                         "(face and hands stay solid lines). Key e cycles it.")
    ap.add_argument("--avatar-only", action="store_true",
                    help="--display glasses: show only the sign avatar, centred and filling the frame, on the "
                         "laptop window as well as the LCD (no arrows / speaker / caption). Key a toggles it.")
    ap.add_argument("--lcd-layout", default="avatar", choices=["avatar", "full"],
                    help="what the glasses LCD (--glasses-host) shows: avatar = only the sign avatar, centred "
                         "and large; full = the same HUD layout as the laptop window. The laptop window always "
                         "shows the full layout.")
    ap.add_argument("--glasses-res", type=int, default=128, choices=[128, 240],
                    help="glasses display: 128 (1.5-inch RGB OLED) or 240 (240x240 LCD); --display glasses previews it")
    ap.add_argument("--glasses-eyes", type=int, default=1, choices=[1, 2],
                    help="1: one display module (monocular), 2: one per eye (binocular, converged at 1.5 m)")
    ap.add_argument("--glasses-eye", default="right", choices=["left", "right"], help="monocular: which eye")
    ap.add_argument("--ipd", type=float, default=63.0, help="interpupillary distance, mm (binocular convergence)")
    ap.add_argument("--glasses-calib", action="store_true",
                    help="start in eye calibration (crosshairs; key y toggles it any time)")
    ap.add_argument("--glasses-host", default=None, metavar="IP[:PORT]",
                    help="send the glasses frame over Wi-Fi to the glasses (ESP32-S3, port 3333); "
                         "test with: python -m vovi_hud.glasses_link --emulate")
    ap.add_argument("--front-camera", type=int, default=None,
                    help="camera facing the user (built-in webcam): sign recognition + head tracking")
    ap.add_argument("--screen-cm", type=float, default=31.0, help="passthrough: screen width (14-inch: 31)")
    ap.add_argument("--eye-cm", type=float, default=55.0, help="passthrough: eyes to screen distance")
    ap.add_argument("--cam-hfov", type=float, default=78.0, help="passthrough: back camera horizontal FOV (deg)")
    ap.add_argument("--front-hfov", type=float, default=78.0, help="front camera horizontal FOV (deg)")
    ap.add_argument("--cam-offset-cm", type=float, default=10.0,
                    help="passthrough: back camera height above the screen centre (cm; top edge of a 14-inch lid: ~10)")
    ap.add_argument("--scene-m", type=float, default=1.5, help="passthrough: typical distance of the others (m)")
    ap.add_argument("--no-parallax", dest="parallax", action="store_false",
                    help="passthrough: fixed window (no head tracking with the front camera)")
    ap.add_argument("--flip", default="none", choices=["none", "h", "v", "hv"],
                    help="flip the output for a beam splitter (the 45-degree glass mirrors the screen)")
    ap.add_argument("--fullscreen", action="store_true")
    ap.add_argument("--recog", action="store_true",
                    help="recognise the user's signs (isolated signs) and show them as text: ASL "
                         "(500-sign ASL Citizen model, default) or KSL (--recog-model models/recog/ksl...)")
    ap.add_argument("--no-sentence", dest="sentence", action="store_false",
                    help="show each recognised sign on its own instead of joining the signs into a sentence "
                         "(KSL order -> Korean with particles / endings, vovi_recog/sentence.py)")
    ap.add_argument("--sentence-pause", type=float, default=2.0,
                    help="seconds without a new sign that end the sentence (the next sign starts a new one)")
    ap.add_argument("--recog-model", default=None,
                    help="model folder from vovi_recog.train (model.onnx + model_meta.npz); default: "
                         "models/recog/ksl for --lang ko if it exists, else models/recog/t500_noface (ASL)")
    ap.add_argument("--recog-vocab", default=None, metavar="FILE|demo",
                    help="only recognise these signs (one gloss per line); 'demo' = the conversation word list "
                         "(data/asl_vocab_demo.txt for --lang en). Fewer choices -> fewer rare-sign mistakes")
    ap.add_argument("--hearing-glasses", default=None, metavar="IP[:PORT]",
                    help="the hearing person's glasses (XIAO ESP32S3 Sense, firmware HAS_CAMERA 1): its camera "
                         "feeds the sign recogniser, its display shows the recognised signs as text. Works "
                         "together with --glasses-host (the deaf user's glasses). Test: "
                         "python -m vovi_hud.glasses_cam --emulate + python -m vovi_hud.glasses_link --emulate --port 3335")
    ap.add_argument("--hearing-cam", default=None, metavar="IP[:PORT]",
                    help="camera address if not the hearing glasses' IP:3334 (emulator: 127.0.0.1:3334); two or more "
                         "comma-separated (vovi-cam-left.local,vovi-cam-right.local) = use whichever sees the signer best; "
                         "'local' = this laptop's webcam (or local:N) while the hearing glasses have no camera; "
                         "'serial' = ESP32-CAM on the ESP32-CAM-MB over USB, no Wi-Fi (serial:/dev/cu.usbserial-XXXX; "
                         "append @vga for 640x480, default 320x240)")
    ap.add_argument("--hearing-res", default=None, metavar="WxH",
                    help="hearing glasses' display size if not the square LCD: 128x64 = the transparent OLED "
                         "(firmware ROLE 1 -> TOLED 1): newest sign only, big, one colour")
    ap.add_argument("--hearing-cam-rotate", type=int, default=0, choices=[0, 90, 180, 270])
    ap.add_argument("--sense-sim", action="store_true",
                    help="with --hearing-local: process the webcam like the XIAO ESP32S3 Sense camera "
                         "(OV3660 4:3, firmware VGA JPEG ~32 KB, Wi-Fi frame rate) before recognition")
    ap.add_argument("--sense-size", default="vga", choices=["vga", "qvga"], help="firmware CAM_SIZE")
    ap.add_argument("--sense-kb", type=float, default=32.0, help="JPEG size per VGA frame (firmware: 25-40 KB)")
    ap.add_argument("--sense-fps", type=float, default=15.0, help="frames per second over Wi-Fi (estimate)")
    ap.add_argument("--sense-hfov", type=float, default=None,
                    help="Sense lens horizontal field of view in degrees, if narrower than --cam-hfov (crop)")
    ap.add_argument("--haptics", action="store_true",
                    help="vibration motors on the glasses temples (hardware/haptics): a tap from a new speaker's "
                         "direction, an emotion pattern for strong utterances; sent to --glasses-host")
    ap.add_argument("--haptics-motors", type=int, choices=(2, 4), default=4,
                    help="4 = front + back on each temple, the direction slides round a ring of 4 (default, firmware "
                         "MOTORS 4); 2 = one motor per temple, left/right ratio + double tap from behind")
    ap.add_argument("--haptics-gain", type=float, default=1.0,
                    help="overall vibration strength 0..1 for this wearer (people feel vibration differently); "
                         "the left / right ratio is kept")
    ap.add_argument("--no-haptics-sim", dest="haptics_sim", action="store_false",
                    help="with --haptics: no simulator window (the motors on a head, top view)")
    ap.add_argument("--haptics-flip", action="store_true",
                    help="swap left / right (the camera faces the wearer instead of looking where they look)")
    ap.add_argument("--no-skeleton", action="store_true",
                    help="hearing window: do not draw the tracked body / hands over the camera image")
    ap.add_argument("--hearing-local", type=int, nargs="?", const=-1, default=None, metavar="CAMERA",
                    help="no hearing glasses: the hearing side runs on the laptop - a camera (default: the "
                         "laptop webcam, shared; or another index, e.g. an iPhone) feeds the sign recogniser "
                         "and the 'VoVi hearing glasses' window shows what its display would")
    ap.add_argument("--watch", default=None, choices=["deaf", "hearing"],
                    help="VoVi Watch (hardware/watch): 280x240 landscape wrist display for the deaf user (captions + "
                         "sign avatar) or the hearing person (sign recognition from the laptop camera)")
    ap.add_argument("--watch-host", default=None, metavar="IP[:PORT]",
                    help="the watch's address (shown on its screen at boot, or vovi-watch.local); "
                         "without it only the 'VoVi watch' window. Test: python -m vovi_hud.glasses_link --emulate")
    ap.add_argument("--watch-rotate", type=int, default=0, choices=[0, 180], help="180 if the watch shows it upside down")
    ap.add_argument("--recog-camera", type=int, default=None, help="same as --front-camera")
    args = ap.parse_args()
    if args.recog_camera is not None and args.front_camera is None:
        args.front_camera = args.recog_camera
    if args.stt_model is None:
        args.stt_model = STT_DEFAULT.get(args.lang, "small")
    App(args).run()


if __name__ == "__main__":
    main()
