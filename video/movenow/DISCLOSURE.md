# Disclosure, licences, limitations

## AI assistance (for the competition disclosure)
- The video production code in this folder (`render.py`, `scenes/`, `avatar.py`, `signs.py`, `draw.py`), the storyboard,
  the on-screen English text, the subtitle file and the narration draft were written with **Claude Code (Anthropic, model
  Claude Opus 5.5)**, directed and reviewed by the VOVI team, on 2026-12-03.
- The VOVI system shown in the video (avatar renderer, sign player, KSL grammar markers, speech → gloss translation,
  KSL sign-recognition model, glasses hardware design) is the team's existing project code; the video only calls it.
- No AI-generated images, voices, music or human likenesses are used. All visuals are vector drawings rendered from code
  and the project's own CAD previews and logo. Any narration is to be recorded by the team.

## What is real vs. concept
| Shown | Status | How it is labelled |
|---|---|---|
| Speech → KSL avatar (Scene 4, Scene 7 tile) | **Real pipeline output**: Kiwi morphological analysis → glosses → KSL sentence-type markers (`grammar.classify` → wh_question) → `SignPlayer` → `SvgRenderer` (neon). Only the HUD layout is enlarged for the viewer. | DEAF SIGNER'S VIEW |
| Sign → text (Scene 5) | **Real model output** of `models/recog/ksl` (2,791 KSL glosses) on two 공유마당 clips the model never trained on: 머리 → 머리 0.99, 아프다 → 아프다 0.946 (`assets/recognition.json`). Isolated signs, one at a time — not continuous sentence translation. | *Real model output · isolated signs · 2,791-sign KSL vocabulary · unseen signer* |
| Glasses hardware | Prototype 3D designs (`hardware/glasses/cad/preview_3m_measured_deaf.png`, `preview_final_hearing.png`); the cartoon glasses in Scenes 3–6 are simplified drawings of them | *Glasses: prototypes built*; *Prototype (3D design)* |
| Speaker direction + vibration (Scene 6) | 4 mics + motors are part of the prototype; using them for name calls in a waiting room is a concept | *DIRECTION CUE: PROTOTYPE · HOSPITAL USE: CONCEPT* |
| Phone app linking the glasses | **Concept** (not built) | dashed orange, CONCEPT |
| Hospital lending glasses at reception | **Concept** | *CONCEPT · DEVICES LENT AT RECEPTION* |
| Hospital scenes, patient, staff | **Simulated scenario**; no hospital partnership, deployment, user study or testimonial exists or is implied | SIMULATED SCENARIO; end card: *Scenes are simulated; the app and hospital deployment are concepts.* |
| MoveNow plans (Scene 7) | Planned work | dashed orange, *Next steps (planned)* |

## Licences of what appears in the video
- **KSL motion data**: 한국저작권위원회 「일상생활 수어」 (2022), 공유마당, **CC BY** — credited on the end card.
  Clips used: 어느(=어디) 13308741, 편찮다/아프다 13307279, 잠시 13308804, 이따가(=기다리다) 13307602, 고맙다 13308979
  (`assets/signs_ccby/`), and the recognition-test keypoints of 머리 13306841 and 아프다 13307279. `signs.build_ccby_dict`
  refuses any clip whose source is not 공유마당.
- **Not used**: AI-Hub 수어 영상 and Microsoft ASL Citizen clips (their terms forbid redistribution). The recognition model
  was *trained* on AI-Hub keypoints; only its output text/probabilities appear, no AI-Hub data.
- Logo: the team's own (`presentation/logo/`). Fonts: macOS system fonts Avenir Next and Apple SD Gothic Neo (text rendered
  into the video). No music.

## Technical limitations to be honest about (if asked)
- The recognition model's overall accuracy on the unseen 공유마당 signer is **37.9 % top-1 / 50.2 % top-5** over 2,791 signs
  (`models/recog/ksl/metrics.json`). The two signs in the video were chosen because they are relevant to the scenario and
  are recognised correctly; they are not representative of average accuracy.
- The 머리 sign is drawn from recognition keypoints that have no face tracking, so the avatar's face is neutral during it.
- The HUD views are enlarged illustrations of what the displays show; the real LCD / see-through OLED are small and lower
  resolution.
- The name caption in Scene 6 assumes speech recognition of a Korean name; not tested on names.
- The avatar's mouthing is generated automatically from Korean syllables (`mouthing.py`).

## Please verify before submitting
1. **Survey wording**: 83.0 % and 40.0 % statements are copied from the brief - check them (and the published year, 2024)
   against the National Institute of Korean Language 2023 Korean Sign Language Usage Survey report.
2. **Award name**: on screen it says "2026 Korea Code Fair — Award". Replace with the exact award title (e.g. the prize level).
3. **ISEF wording**: "Selected for Team Korea · Regeneron ISEF 2027" - confirm this is how the selection should be described.
4. **KSL review**: ask a Deaf KSL signer to check 어디 + 편찮다 with the wh-question face (and 머리 + 아프다 for "my head hurts").
   The 어디 sign is the 공유마당 clip titled 어느,무엇,어떤,무슨,뭐,아무,어디 (one sign for these meanings).
5. **Hardware labels**: Scene 3 / 7 say display, 4 mics, 4 vibration motors (Deaf pair) and camera + see-through display
   (hearing pair), from the 11/28 demo design. Adjust if the built pair differs.
6. If you have real photos or video of the prototypes, swap them into Scene 7 (`timeline.json → proto_images`).
