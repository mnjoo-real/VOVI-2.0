# VOVI — MoveNow Social Innovation Challenge video

68.5-second pitch video (1920×1080, 30 fps, H.264) for the 2026 MoveNow Social Innovation Challenge,
category *Closing the Health Gap*. It is rendered offline, frame by frame, from the real VOVI code:
the avatar is `vovi_hud/sign/svgrender.py`, the signing comes from `vovi_hud/sign/player.py`, the
speech → sign path is the HUD's own translator + grammar, and the recognition numbers are the KSL model's output.
Nothing in the research or app code was changed; this folder only imports it.

| File | What it is |
|---|---|
| `output/VOVI_MoveNow_Pitch.mp4` | the video (git-ignored; regenerate with `render.py`) |
| `storyboard.md` | scene-by-scene plan, durations, what is real vs. concept |
| `timeline.json` | **edit this**: durations, beats (timings inside a scene), captions, sentences, positions, images, achievement / plan texts |
| `subtitles.srt` | English subtitles (generated from `timeline.json` by every `render.py` run) |
| `narration.txt` | optional voice-over script for the team to record (no AI voice is used) |
| `render.py` | renderer: SVG per frame → resvg → PNG → PyAV/libx264 |
| `scenes/s1_…s7_*.py` | one module per scene: `render(ctx, t, scene_cfg) -> SVG` |
| `scenes/common.py` | shared context (sign sequences, recognition results) and set pieces (desk, waiting room, HUD lens, pipeline strip, neon panel) |
| `avatar.py` | role-coloured VOVI characters (subclass of `SvgRenderer` that only changes colours and fixes the head size) + shirt / badge / glasses overlays, idle breathing, blinks, Korean mouthing |
| `signs.py` | builds the CC BY dictionary, runs `SignPlayer` on a virtual clock (offline, exact 30 fps), runs the recogniser |
| `draw.py` | SVG helpers + palette (`presentation/deck/project/deck.css`) |
| `assets/signs_ccby/` | the only sign clips the video uses (공유마당, CC BY) |
| `assets/recognition.json` | the recogniser's actual output shown in Scene 5 |
| `DISCLOSURE.md` | AI-assistance disclosure, licences, conceptual elements, limitations, things to verify |

## Regenerate

```bash
cd video/movenow
../../.venv/bin/python render.py
```
About 5–10 minutes on the Intel Mac (all cores). Uses the repo's `.venv` (resvg-py, PyAV with libx264, kiwipiepy,
onnxruntime, numpy, opencv). macOS system fonts Avenir Next + Apple SD Gothic Neo are used for text.

Faster checks while editing:

```bash
../../.venv/bin/python render.py --still s4_speech_to_sign 5.0
```

```bash
../../.venv/bin/python render.py --contact
```

```bash
../../.venv/bin/python render.py --scene s5_sign_to_text
```

`--still` writes one PNG, `--contact` a 4-frames-per-scene sheet (`output/contact.png`), `--scene` one scene as its own MP4,
`--srt` only the subtitle file.

## Common edits

- **Change a caption**: `timeline.json → scenes[i].captions` = `[start_s, end_s, "text"]` (scene-local seconds). The SRT follows.
- **Make a scene shorter / longer**: change `duration` and the scene's `beats` (all scene timings are read from there).
- **Change the receptionist's sentence**: `story.reception_question_ko` (+ `_en`). It goes through the real translator; every
  gloss must exist in `assets/signs_ccby/` - add the CC BY clip name to `story.ccby_glosses` (the builder refuses
  non-CC BY clips). Words without a clip become text cards, exactly as in the HUD.
- **Change the patient's signs**: `story.patient_signs` (gloss, English, `recog_wrtSn` = 공유마당 clip used for recognition,
  `display` = the avatar clip). Delete `assets/recognition.json` so the recogniser runs again.
- **Swap images in Scene 7** (e.g. real photos of the prototypes): `scenes[6].proto_images`.
- **Achievements / grant plans**: `scenes[6].achievements`, `scenes[6].grant_plans`.

## Adding real footage
There is no photo or video of the built glasses in the repo, so Scene 7 shows the 3D designs. If you have phone
footage/photos of the 11/28 demo, put them in `assets/` and point `proto_images` at them (PNG/JPG). Real footage of the
glasses in use would strengthen the "Built so far" part more than anything else.
