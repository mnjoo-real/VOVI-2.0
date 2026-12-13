# VOVI 2.0: Two-way Multimodal Live Sign Language Translator Glasses

This repository contains the software, evaluation code, and hardware design files for VOVI 2.0, a research prototype in which a deaf signer and a hearing speaker each wear a pair of glasses with a different role. The deaf user's glasses show the hearing speaker's speech as a sign language avatar with captions; the hearing user's glasses capture the signer and show recognized signs as text. A single laptop does all computation. Korean speech is paired with Korean Sign Language (KSL) and English speech with American Sign Language (ASL).

The English research summary below is written for readers outside the project. The original Korean development and run guide follows it unchanged, starting at [VoVi HUD — 노트북 프로토타입](#vovi-hud--노트북-프로토타입). The full Korean research write-up, including experiment protocols, references, and a status label for every component, is [PAPER.md](PAPER.md).

Authors (as listed in [PAPER.md](PAPER.md)): Minjoo Lee (이민주, first author), Jaewon Lee (이재원, second author).

> **Status at a glance.** The laptop software for both directions is implemented and has been evaluated offline on public datasets. A breadboard demonstration on VOVI-1.0 hardware (ESP32-S3, four microphones, two OLED displays, vibration motors) ran Korean speech to a KSL avatar on 2026-11-27. The two glasses are designed and their firmware compiles, but tests on the assembled glasses have not been reported. No study with deaf or hearing participants has been carried out; sign comprehension, usability, and real-world conversational performance are therefore not claimed.

## Contents

1. [Research Motivation](#1-research-motivation)
2. [Key Technical Contributions](#2-key-technical-contributions)
3. [Bidirectional Multimodal Sign Language Translation](#3-bidirectional-multimodal-sign-language-translation)
4. [System Architecture](#4-system-architecture)
5. [KSL and ASL Processing](#5-ksl-and-asl-processing)
6. [Sign Language Recognition](#6-sign-language-recognition)
7. [Parametric SVG Avatar Rendering](#7-parametric-svg-avatar-rendering)
8. [Manual and Non-Manual Linguistic Markers](#8-manual-and-non-manual-linguistic-markers)
9. [Speaker Identification](#9-speaker-identification)
10. [Overlapping Speech Processing](#10-overlapping-speech-processing)
11. [Speech Recognition Benchmarking](#11-speech-recognition-benchmarking)
12. [Noise Robustness and Latency](#12-noise-robustness-and-latency)
13. [Experimental Results](#13-experimental-results)
14. [Current Prototype Status and Limitations](#14-current-prototype-status-and-limitations)

## 1. Research Motivation

Captioning and sign language translation tools are usually designed for one side of a conversation: the deaf user receives text, and the hearing partner is expected to read a phone screen or wait. In a face-to-face exchange, both people need to see the other's language at the moment it is produced, without looking away from each other's faces. VOVI 2.0 studies a role-split design in which both participants wear glasses with different functions:

- **Deaf user's glasses (display):** speech from the hearing partner is shown as a sign avatar and caption, and the direction of the current speaker is conveyed through two vibration motors in the temples.
- **Hearing user's glasses (camera and display):** a camera captures the deaf partner's signing, and the recognized signs are shown as text.

![Two-way glasses concept: the hearing user's speech is shown to the deaf user as a sign avatar, and the deaf user's signing is shown to the hearing user as text](results/presentation_figures/01_two_way/figure_01_two_way.png)

The project builds on VOVI-1.0, which visualized speech style (pitch, loudness, pauses) and sound direction for deaf users with captions alone. VOVI 2.0 adds sign language output, sign recognition in the opposite direction, and speaker-level information (who is speaking and where).

## 2. Key Technical Contributions

1. **A role-split two-way glasses system** in which one laptop serves both glasses: speech to sign avatar for the deaf user, and isolated sign recognition to text for the hearing user. Verified on the laptop and with a device emulator; not yet on the assembled glasses.
2. **Retrieval-based sign production with rule-based overlays** for KSL and ASL. Glosses are matched to a keypoint dictionary built from public datasets (KSL 6,174 clips; ASL 2,710 clips), clips are joined with transition interpolation, and sentence-type non-manual markers, intensity, and mouthing are added by rules. This is not a generative sign model.
3. **A parametric SVG avatar renderer** that draws each channel (body, hands, face) at a selectable level of detail and reports a visual complexity measure (number of primitives and ink coverage) for each level, intended for small near-eye displays.
4. **Benchmarks for the speech front end** under conditions relevant to a wearable: Korean and English STT engines in meeting and cafe noise, speech enhancement front ends, gated speech separation for overlapping talkers, and voice-based speaker identification.
5. **An isolated sign recognition model** (MediaPipe Holistic keypoints and a Transformer encoder) evaluated on unseen signers for ASL, with a simulation of the hearing user's head-mounted viewpoint and a small-data KSL experiment.

## 3. Bidirectional Multimodal Sign Language Translation

The term "translation" in this project is used in a restricted sense, summarized below. The distinction follows the facts table in [PAPER.md](PAPER.md) section 0-1.

| Direction | What the system does | What it does not do |
|---|---|---|
| Speech to sign (hearing to deaf) | Streaming STT, then morphological analysis (Korean) or rules (English) to a gloss sequence, then retrieval of dictionary clips with rule-based grammar markers, intensity and mouthing, rendered as an SVG avatar with captions | Generate novel signs, or model sign language grammar beyond the listed rules |
| Sign to text (deaf to hearing) | Isolated sign recognition (ISLR): signs are segmented from the live keypoint stream and each segment is classified into one gloss | Continuous sign language translation (SLT) into full sentences |
| Multimodal cues for the deaf user | Speaker label (camera mouth movement and voice embedding), speaker direction (face position in the camera, or SRP-PHAT from four microphones), haptic direction cue | Emotion recognition (no speech emotion model is used in VOVI 2.0) |

## 4. System Architecture

```mermaid
flowchart LR
    subgraph Hearing["Hearing user's glasses"]
        CAM[Camera, ESP32-CAM or laptop webcam]
        HD[Text display]
    end
    subgraph Laptop["Laptop (all computation, CPU only)"]
        VAD[Energy VAD] --> STT[STT: SenseVoice ko / Whisper small.en en]
        STT --> GL[Gloss conversion]
        GL --> SP[Sign player: dictionary retrieval, NMM, intensity, mouthing]
        SP --> RD[SVG avatar renderer]
        STT --> SPK[Speaker ID: CAM++ and mouth movement]
        MP[MediaPipe Holistic 15 fps] --> SEG[Sign segmentation] --> CLS[ONNX Transformer classifier]
    end
    subgraph Deaf["Deaf user's glasses"]
        MIC[Microphone or 4-mic array]
        DD[LCD: avatar and caption]
        HAP[Two vibration motors]
    end
    MIC --> VAD
    RD --> DD
    SPK --> DD
    SPK --> HAP
    CAM --> MP
    CLS --> HD
```

| Layer | Implementation | Code |
|---|---|---|
| Laptop application | Camera and microphone capture, HUD composition, display modes (laptop, transparent, passthrough, glasses preview) | [vovi_hud/app.py](vovi_hud/app.py) |
| Speech to sign | STT, gloss conversion, grammar markers, sign player, renderer | [vovi_hud/](vovi_hud/), [vovi_hud/sign/](vovi_hud/sign/) |
| Sign recognition | Keypoint extraction, training, live segmentation | [vovi_recog/](vovi_recog/) |
| Evaluation | STT, denoising, overlap, speaker ID, latency, viewpoint benchmarks | [vovi_eval/](vovi_eval/), [results/](results/) |
| Hardware | Glasses CAD, wiring, firmware (ESP32-S3 Super Mini roles 0/1, ESP32-CAM) | [hardware/glasses/README.md](hardware/glasses/README.md) |
| Breadboard demonstration | Speech to sign avatar on the VOVI-1.0 dual-OLED board | [Demonstration/oled_sign_demo/README.md](Demonstration/oled_sign_demo/README.md) |

The original pipeline figure from the paper draft (Korean labels):

![Pipeline of both directions (paper figure 1, Korean labels)](paper/figures/fig1_pipeline.png)

## 5. KSL and ASL Processing

**Speech recognition.** Korean uses SenseVoice-Small (int8, sherpa-onnx); English uses faster-whisper `small.en` with beam size 5. SenseVoice was chosen for Korean because it was the most accurate and fastest engine on the Korean benchmarks (Section 11). For English, SenseVoice was more noise-robust on native speech, but it failed on Korean-accented English synthesized with a macOS voice, which Whisper `small.en` transcribed almost correctly; Whisper `small.en` is therefore the English default. SenseVoice's Korean output splits particles and endings from their stems, so the text is re-spaced with the Kiwi morphological analyzer. An energy VAD closes an utterance after 700 ms of silence.

**Gloss conversion.** Korean text is analyzed into morphemes with `kiwipiepy` and mapped to KSL glosses with rules (for example, `-습니다` produces no sign, and noun or root + `하다` uses the verb's sign). English uses rules: time words move to the front and wh-words to the end, pronouns become pointing (IX), and dummy subjects such as "it" in "It is hot" are not signed. Synonym tables map words without a dictionary entry to existing glosses; short out-of-vocabulary nouns can be fingerspelled.

**Sign dictionaries.** All dictionaries consist of keypoint clips extracted from public video datasets:

| Language | Source | Clips used | Selection |
|---|---|---|---|
| ASL | ASL Citizen (83,399 videos, 2,731 glosses, 52 signers) | 2,710 of 2,731 (21 excluded with tracking score below 0.3) | Up to three candidate videos per gloss tracked with MediaPipe Holistic; the video with the highest share of frames showing shoulders, hands and face is kept |
| KSL | AI-Hub sign language video dataset (OpenPose keypoints) | 3,022 (2,771 words + 251 segments cut from sentences) | Sign intervals cut using morpheme labels; signers with high hand-detection rates preferred |
| KSL | 공유마당 "일상생활 수어" and "전문용어 수어" (CC BY) | 3,152 | 1080p frontal videos tracked with Holistic and FaceLandmarker |

KSL total: 6,174 clips. Licenses and data acquisition steps are documented in the Korean guide below and in [PAPER.md](PAPER.md).

## 6. Sign Language Recognition

The sign-to-text direction is isolated sign recognition (ISLR), implemented in [vovi_recog/](vovi_recog/).

- **Input:** MediaPipe Holistic keypoints at 15 fps (body, both hands; the face can be added), normalized relative to the shoulders.
- **Model:** linear projection, a 4-layer Transformer encoder (d = 256), masked mean pooling, and a softmax over glosses. Each sign is resampled to 64 frames. Training: 80 epochs, batch size 128, learning rate 0.001.
- **Inference:** ONNX Runtime on CPU, about 6 ms per sign.
- **Live segmentation:** a sign is segmented while the hands are raised; a label is shown when its probability is at least 0.2 and the segment is at least 5 frames long.
- **Evaluation protocol:** ASL Citizen official split, in which the 11 test signers do not appear in training. Vocabulary subsets of 100, 300, 500 and 800 glosses (each nested in the next) and the full 2,731 glosses.

Results are in [Section 13.4](#134-sign-recognition).

## 7. Parametric SVG Avatar Rendering

The avatar is drawn as SVG from the keypoints at every frame ([vovi_hud/sign/svgrender.py](vovi_hud/sign/svgrender.py)). A `Style` object sets the level of detail separately for the hands, the body and the face, and presets (`sketch`, `full`, `manual_only`, `nmm_plain`, `cartoon`) combine them. For each level the renderer reports two complexity measures: the number of drawn primitives and the ink coverage (fraction of non-background pixels). A neon color mode is used for transparent displays, where black renders as transparent.

![Channel simplification levels with primitive counts and ink coverage (top row), sentence-type facial markers (bottom left) and motion augmentation (bottom right); Korean labels](paper/figures/fig14_renderer.png)

In the top row of the figure, the full skeleton uses 114 primitives (8.1% ink), the default `sketch` style 38 (7.0%), the hands-only condition without a face channel 31 (6.8%), and hands drawn as points 19 (6.6%). These are measures of drawing complexity only; whether simpler levels are easier to understand has not been tested with signers.

## 8. Manual and Non-Manual Linguistic Markers

**Manual channel.** Signs are retrieved dictionary clips joined by interpolated transitions. Motion augmentation scales trajectory, depth and impact (for example ×1.3) to express emphasis.

**Sentence-type non-manual markers (rule-based, [vovi_hud/sign/grammar.py](vovi_hud/sign/grammar.py)).** For KSL, eight sentence types are classified from the Korean sentence ending and mapped to markers following the National Institute of Korean Language KSL grammar:

| KSL sentence type | Non-manual marker |
|---|---|
| Declarative | Head nod |
| Wh-question | Raised eyebrows, widened eyes |
| Yes/no question | Raised eyebrows, widened eyes, chin tuck |
| Imperative | Movement scaled ×1.2 |
| Propositive | Head bow |
| Exclamative | Widened eyes, rounded mouth |
| Negation | Head shake starting 0.4 s before the hands |
| Conditional | Raised eyebrows and a 0.35 s pause |

For ASL, the head shake of negation spans only from the negator to the end of its clause, and the furrowed brows of a wh-question cover only the last two signs when the question has four or more signs (tested in `tests/test_asl_scope.py`).

**Intensity.** Degree adverbs (for example 엄청, 너무, "very", "really") multiply the intensity of the next sign by 1.35, and downtoners (조금, "a little") by 0.7. From the audio, pitch and loudness are converted to per-word z-scores after removing the sentence-level declination trend with a Theil–Sen slope, so that the first word is not always marked as emphasized.

**Mouthing.** Korean syllables (English vowel letters) are mapped to four mouth shapes: open, rounded, spread and closed.

## 9. Speaker Identification

Two cues identify who is speaking ([vovi_hud/speaker.py](vovi_hud/speaker.py)):

- **Voice:** a CAM++ speaker embedding is computed in parallel with STT and compared by cosine similarity to enrolled speakers (threshold 0.55) and to speakers already seen in the session (threshold 0.45). Unknown voices are labeled Speaker A, B, and so on.
- **Camera:** mouth movement from FaceMesh indicates which visible face is talking. The position of that face in the image (within the camera's ±39° horizontal field of view) is the speaker direction used by the running system.

CAM++ was chosen over WeSpeaker ResNet34 based on the benchmark in [Section 13.3](#133-speaker-identification-public-data-simulated-session), and the two thresholds were set with a simulated meeting session.

## 10. Overlapping Speech Processing

When two people talk at once, STT on the mixture fails. VOVI 2.0 evaluates gated separation: an overlap detector (pyannote `segmentation-3.0`, overlap probability ≥ 0.3) decides when to run Conv-TasNet separation, and non-overlapping speech is passed through unchanged. It is compared with no processing, VAD-based turn splitting, separating everything, and an oracle that uses the clean sources ([vovi_eval/overlap.py](vovi_eval/overlap.py)). This pipeline is evaluated offline only; it is not part of the live application.

## 11. Speech Recognition Benchmarking

The STT benchmark ([vovi_eval/](vovi_eval/)) compares engines on read and spontaneous Korean and English speech, with additive noise at fixed SNR. All runs use the same laptop CPU (Intel i7-7820HQ, no GPU).

| Item | Setting |
|---|---|
| Korean datasets | Zeroth-Korean (read, CC BY 4.0), FLEURS ko (read, CC BY 4.0), Pansori-TEDxKR (spontaneous talks, CC BY-NC-ND 4.0) |
| English datasets | LibriSpeech test-clean (read), FLEURS en (read), AMI headset (spontaneous meetings, CC BY 4.0) |
| Noise | DEMAND OMEETING (meeting) and a cafe recording, mixed at clean, 5 dB and 0 dB SNR; speech level normalized to −20 dBFS |
| Sample size | 40 utterances per dataset and condition (`multi_v1`); 20 in the earlier pilot |
| Engines | SenseVoice-Small int8; Whisper `small` (beam 5); Whisper `small.en` (English); a Korean streaming Zipformer |
| Metrics | CER for Korean, WER for English, real-time factor (RTF = processing time / audio duration) |

Front-end speech enhancement (GTCRN, DPDFNet2, spectral subtraction) was evaluated in front of SenseVoice in `denoise_v1`.

## 12. Noise Robustness and Latency

Noise robustness is measured with the synthetic mixtures above (Section 13.1). Latency was measured per pipeline stage by replaying 30 Zeroth test utterances through the live code path on the same CPU (`results/latency/latency_stages.json`), and separately from live microphone sessions recorded in the application's logs (reported in [PAPER.md](PAPER.md) section 7.4; the logs are not part of the repository). The two measurements start their clocks at different points and are reported separately in Section 13.5.

## 13. Experimental Results

Each result is labeled by evaluation type:

- **Public data:** public recordings, unmodified.
- **Synthetic:** public recordings with added noise, artificial overlap, or simulated camera perturbations.
- **Oracle-assisted:** part of the pipeline uses ground-truth information.
- **End-to-end:** the full live code path, timed.

No result below involves human participants.

### 13.1 Speech recognition (public data and synthetic noise)

Source: [results/stt/multi_v1/summary.csv](results/stt/multi_v1/summary.csv). Error rate in percent (CER for Korean, WER for English) at clean / meeting noise 5 dB / meeting noise 0 dB; n = 40 per cell.

| Dataset | SenseVoice | Whisper small (b5) | Whisper small.en (b5) | Zipformer |
|---|---|---|---|---|
| Zeroth (ko, read) | **1.86** / **8.65** / **23.44** | 10.82 / 24.40 / 51.38 | – | 60.22 / 67.79 / 85.04 |
| FLEURS (ko, read) | 8.10 / **11.08** / **18.11** | **6.66** / 12.31 / 30.05 | – | 21.74 / 34.52 / 53.86 |
| Pansori (ko, spontaneous) | **4.19** / **13.49** / **31.47** | 4.65 / 16.74 / 43.57 | – | 20.31 / 36.12 / 61.24 |
| LibriSpeech (en, read) | 3.52 / **7.27** / **15.68** | 4.09 / 8.18 / 23.41 | **3.07** / 7.50 / 25.80 | – |
| FLEURS (en, read) | 8.98 / **15.92** / **29.29** | 9.08 / **15.92** / 46.12 | **5.82** / 18.57 / 43.06 | – |
| AMI (en, spontaneous) | 23.69 / **46.18** / **70.28** | 26.51 / 56.22 / 78.92 | **23.09** / 52.61 / 75.90 | – |

SenseVoice ran at RTF ≈ 0.06 on Zeroth, against about 0.49 for Whisper small. On Korean, SenseVoice had the lowest error in 8 of 9 cells; in clean English, Whisper `small.en` was lowest. Spontaneous speech in 0 dB meeting noise remains difficult for every engine (31–79% error).

![Korean STT error by noise condition (paper figure 5, Korean labels)](paper/figures/fig5_stt_ko.png)

**Speech enhancement front end (synthetic).** Source: [results/stt/denoise_v1/summary.csv](results/stt/denoise_v1/summary.csv), SenseVoice, n = 40. Enhancement increased the error rate at 0 dB rather than reducing it, so the live system uses no denoiser.

| Front end | Zeroth meeting 0 dB | Zeroth cafe 0 dB | FLEURS meeting 0 dB |
|---|---|---|---|
| None | **23.44** | **26.68** | **18.11** |
| GTCRN | 48.02 | 48.26 | 30.85 |
| DPDFNet2 | 44.29 | 46.33 | – |
| Spectral subtraction | – | – | 24.67 |

### 13.2 Overlapping speech (synthetic mixtures, partly oracle-assisted)

Source: [results/overlap/ovl_v1/summary.csv](results/overlap/ovl_v1/summary.csv). Two utterances mixed at 0 dB signal-to-interference ratio with 0–100% temporal overlap; n = 40 pairs; SenseVoice STT; concatenated minimum-permutation CER (cpCER, %). For the VAD and gated methods, assigning each output turn to a speaker used the ground-truth labels, so those rows are oracle-assisted in that step. The oracle row transcribes the clean sources.

| Method | Zeroth 0% | 25% | 50% | 100% | FLEURS 0% | 25% | 50% | 100% |
|---|---|---|---|---|---|---|---|---|
| No processing | 85.6 | 81.2 | 74.9 | 59.2 | 86.2 | 81.7 | 74.6 | 62.2 |
| VAD turn split | **6.0** | 52.0 | 55.1 | 58.4 | **18.5** | 39.0 | 48.8 | 60.6 |
| Conv-TasNet on everything | 29.4 | 26.6 | 28.4 | **22.8** | 29.2 | 26.2 | 22.4 | 23.4 |
| Gated (detect, then separate) | 7.0 | **23.4** | **24.0** | 26.8 | 18.9 | **22.8** | **21.2** | **21.7** |
| Oracle clean sources | 3.0 | | | | 9.9 | | | |

Overlap detection on FLEURS at 50% overlap: precision 0.762, recall 0.89, F1 0.821, 2.74 s of false alarms per minute.

![Overlapping speech results (paper figure 8, Korean labels)](paper/figures/fig8_overlap.png)

### 13.3 Speaker identification (public data, simulated session)

Source: [results/speaker/spk_v1/summary.csv](results/speaker/spk_v1/summary.csv). Values at test-segment lengths of 1 s / 2 s / 3 s where three values are given.

| Dataset (speakers) | Model | EER (%) | Closed-set top-1 (%) | Open-set accuracy (%) |
|---|---|---|---|---|
| Zeroth (10) | CAM++ | 1.43 / 0 / 0 | 100 | 97.1 (2 s) |
| Zeroth (10) | WeSpeaker ResNet34 | 11.43 / 3.02 / 1.43 | 81.4 / 94.3 / 98.6 | – |
| LibriSpeech (40) | CAM++ | 1.35 / 1.07 / 0.36 | 98.9 / 99.6 / 99.6 | 85.7 / 90.0 / 96.1 |
| LibriSpeech (40) | WeSpeaker ResNet34 | 8.6 / 6.1 / 5.7 | 80.4–91.1 | – |

In a simulated meeting session built from the same recordings, the chosen thresholds (enrolled 0.55, session 0.45) labeled enrolled speakers with 0.90 accuracy, mislabeled no unenrolled speaker as an enrolled one, and produced 8 session clusters for 7 true speakers, with unknown-speaker cluster purity 1.00 ([results/speaker/spk_v1/session_sim.md](results/speaker/spk_v1/session_sim.md)).

### 13.4 Sign recognition

**ASL, unseen signers (public data).** ASL Citizen official split, 11 test signers not seen in training; keypoints without the face unless noted. Source: [PAPER.md](PAPER.md) section 7.9 (the model summary files are kept locally and are not in the repository).

| Vocabulary | Test videos | Top-1 (%) | Top-5 (%) |
|---|---|---|---|
| 100 | 1,231 | 84.16 | 95.94 |
| 300 | 3,654 | 82.40 | 94.42 |
| 500 | 6,085 | 80.82 | 94.00 |
| 800 | 9,719 | 76.08 | 92.10 |
| 2,731 (full) | 32,941 | 68.90 | 88.84 |

Adding face keypoints lowered top-1 accuracy (100 glosses: 78.72%; 500: 74.23%). Training with simulated camera shake and per-frame shoulder stabilization, intended for the head-mounted camera, kept accuracy at the original viewpoint (500 glosses: 81.12% with shake augmentation, 81.48% with shake augmentation and stabilization). In a simulation of live segmentation on 600 test videos ([PAPER.md](PAPER.md) section 7.10), 79.0% of videos produced the correct label (78.8% for whole-clip classification), 84.5% of displayed labels were correct, 6.5% produced no label and 2.3% produced more than one.

![ASL accuracy by vocabulary size and under simulated viewpoint changes (paper figure 10, Korean labels)](paper/figures/fig10_recog.png)

**Head-mounted viewpoint (synthetic perturbations).** Source: [results/recog_viewpoint/summary.csv](results/recog_viewpoint/summary.csv). The 500-gloss model on 600 unseen-signer test videos, with the hearing user's camera simulated by perturbing the keypoints.

| Condition | Top-1 (%) |
|---|---|
| Original | 82.33 (95% CI 79.1–85.2) |
| 320 px resolution | 80.17 |
| Far distance | 80.17 |
| 320 px and far | 75.33 |
| Head-motion jitter | 67.50 |
| 15° side view | 50.00 |
| 30° side view | 13.17 |
| 320 px, far and jitter | 42.17 |

Side views and camera shake, not resolution or distance, were the main sources of error. These are simulated perturbations; frames from the actual ESP32-CAM have not been evaluated, and the shake-robust models were not re-evaluated under these perturbations.

**KSL, small-data setting (public data).** Trained on AI-Hub signers and tested on one unseen 공유마당 signer with one video per gloss. Source: [PAPER.md](PAPER.md) section 7.12.

| Vocabulary (test videos) | 1 training signer | 4 | 8 | 16 |
|---|---|---|---|---|
| 300 (157) | 30.57 | 36.94 | 42.68 | 43.31 |
| 880 (419) | 34.37 | 40.10 | 41.05 | 44.15 |
| 2,771 (420) | 25.71 | 35.24 | 37.62 | 41.90 |

Top-1 accuracy in percent; top-5 with 16 signers was 57.3 / 54.4 / 52.9. KSL recognition is far below ASL, which is consistent with the much smaller number of signers per gloss.

![KSL accuracy by number of training signers (paper figure 12, Korean labels)](paper/figures/fig12_ksl.png)

### 13.5 Latency (end-to-end, CPU only)

Source: [results/latency/latency_stages.json](results/latency/latency_stages.json). Intel i7-7820HQ without GPU; 30 Zeroth test utterances replayed through the live code path; medians unless noted.

| Stage | Time |
|---|---|
| VAD end-of-speech wait (fixed) | 700 ms |
| STT (SenseVoice, RTF 0.064) | 697 ms |
| Speaker embedding (parallel with STT, no added wait) | 166 ms |
| Prosody features | 102 ms |
| Gloss conversion / reordering / first avatar frame | 26 / 30 / 32 ms |
| Speech end to caption | 1,516 ms (p95 1,908) |
| Speech end to first sign frame | 1,605 ms (p95 1,997) |
| Per-frame HUD rendering / glasses neon frame | 25 / 28 ms |

Sign-to-text direction (13 AI-Hub frontal clips, 2,791-gloss KSL model): keypoint tracking 43.8 ms per frame, end-of-sign wait 533 ms, classification 8.6 ms, sign end to text 586 ms (median).

In live microphone sessions measured from the end of VAD instead of from the end of speech (n = 26, [PAPER.md](PAPER.md) section 7.4), the median time to caption was 0.39 s and to the first sign 0.55 s. A latency figure of 45.06 s to 1.48 s that appears in earlier project materials belongs to VOVI-1.0 and is not supported by data in this repository.

![Latency by stage (paper figure 9, Korean labels)](paper/figures/fig9_latency.png)

## 14. Current Prototype Status and Limitations

Status labels follow the table in [PAPER.md](PAPER.md) section 0.

| Component | Status |
|---|---|
| Laptop application, speech to KSL/ASL avatar with captions | Built; latency measured |
| Isolated sign recognition (ASL, KSL) and live segmentation | Built; measured offline on public data |
| Speaker ID (CAM++, camera mouth movement) | Built; measured on public data and a simulated session |
| Gated overlap separation | Built and measured offline; not in the live application |
| Breadboard demonstration on the VOVI-1.0 board (ESP32-S3, four INMP441 microphones over USB, two OLEDs, four motors) | Korean speech to KSL avatar confirmed on 2026-11-27; all four motors confirmed working on 2026-11-28; English from the board microphone not tested |
| Two glasses (3M 1611 safety-glasses frame, 1.69-inch LCD 12 cm in front of the right eye, ESP32-S3 Super Mini; ESP32-CAM for the hearing user) | Designed; firmware compiles; laptop side verified with an emulator; tests on the assembled glasses not reported |
| Four-microphone SRP-PHAT direction (360°) | Implemented; checked only with a synthetic-noise emulator |
| See-through optical module (virtual image at 1.5 m) | Designed only |
| Studies with deaf and hearing participants (avatar comprehension, haptic perception, conversation) | Planned; require IRB approval, being designed with a university HCI laboratory |

Limitations:

- **No human evaluation.** Comprehension of the avatar and its non-manual markers, usefulness of the haptic cue, and conversational usability have not been measured. Renderer complexity numbers are drawing measures, not comprehension measures.
- **Isolated signs only.** The sign-to-text direction classifies one sign at a time and does not translate continuous signing. KSL accuracy on an unseen signer is 26–44% top-1.
- **Retrieval-based production.** Signs outside the dictionary fall back to text cards or fingerspelling, and grammar beyond the rule set in Section 8 is not modelled. The KSL and ASL rules have not been reviewed by native signers in a recorded study.
- **Synthetic conditions.** Noise, overlap and viewpoint experiments use artificial mixtures or keypoint perturbations; speaker assignment in the overlap experiment uses ground-truth labels.
- **Hardware.** The current near-eye LCD is opaque and covers about 13° of the right eye's field of view. Weight, battery life and wireless latency of the glasses have not been measured. Speaker direction in the running system comes from the camera image; the microphone-array estimate has not been tested on hardware.

AI assistance: most commits in this repository were made with the Claude Code assistant and carry a `Co-Authored-By` trailer; the video materials have a separate disclosure in [video/movenow/DISCLOSURE.md](video/movenow/DISCLOSURE.md).

---

# VoVi HUD — 노트북 프로토타입

> 연구: **VOVI: Two-way Multimodal Live Sign Language Translator Glasses**

카메라에 비친 발화자 옆에 자막을 띄우고, 같은 내용을 **최소 시각 표현 수어**로 보여주는 프로토타입.
(로드맵: ① 노트북 프로토타입 → ② 태블릿 앱 → ③ 안경형 웨어러블)

## 설치 (Intel Mac, Python 3.12)

```bash
python3.12 -m venv .venv
.venv/bin/pip install --only-binary :all: "mediapipe==0.10.21" "numpy<2" "faster-whisper==1.2.1" sounddevice pillow
.venv/bin/pip install --only-binary kiwipiepy,numpy "numpy<2" kiwipiepy
```
`--only-binary`가 없으면 pip가 sentencepiece 등을 소스에서 빌드하려다 실패함. kiwipiepy의 모델 패키지는 소스 배포만 있어서 두 번째 줄을 따로 실행. (`requirements.txt`는 목록 참고용)

## 실행

```bash
cd VOVI-2.0   # repository root
.venv/bin/python -m vovi_hud.app                # 카메라 + 마이크 (STT: 한국어 SenseVoice, 영어 Whisper small.en)
.venv/bin/python -m vovi_hud.app --no-mic       # 카메라만, SPACE로 테스트 문장 입력
.venv/bin/python -m vovi_hud.app --partials                     # 말하는 중 중간 자막 (SenseVoice라 부담 적음)
```
### 언어 전환: 한국어→KSL / 영어→ASL (`--lang`)

```bash
.venv/bin/python -m vovi_hud.app --lang en                 # 영어 음성 → ASL (영어 시연용)
.venv/bin/python -m vovi_hud.app --lang en --stt-model sensevoice # 원어민 영어는 더 빠름 (한국어 억양 영어는 인식 실패 - 아래)
.venv/bin/python -m vovi_hud.app --lang ko                 # 기본값: 한국어 → KSL
.venv/bin/python -m vovi_hud.app --lang en --recog         # + 사용자의 ASL 수어 인식 → 텍스트 (500단어, models/recog/)
.venv/bin/python -m vovi_hud.app --recog --recog-camera 1  # 수어 인식은 사용자 쪽 두 번째 카메라로
.venv/bin/python -m vovi_hud.app --display transparent --no-mirror --fullscreen   # 투명 디스플레이용 (검은 배경 = 투명, hardware/hud/HUD Design.jpg 배치, w 키로 전환)
.venv/bin/python -m vovi_hud.app --display transparent --no-mirror --flip v      # 빔 스플리터(45° 하프 미러): 반사되는 방향에 맞춰 h / v / hv
.venv/bin/python -m vovi_hud.app --display passthrough --camera 1 --front-camera 0 --cam-hfov 78 --fullscreen   # 노트북이 투명해 보이게: 뒷면 카메라(1) 영상을 화면 각도만큼 잘라 배경으로, 내장 카메라(0)로 머리 위치 추적 (c: 정면 보정)
.venv/bin/python -m vovi_hud.app --display glasses --glasses-res 240 --flip h   # 안경 디스플레이 화면 미리보기 (HUD Design front view를 안경 해상도로, 실제 픽셀 확대)
```

**STT 기본값 근거** (`results/stt/`): 한국어는 SenseVoice가 깨끗한 음성(Zeroth CER 1.9% vs Whisper small 11%)과 회의 소음 0 dB(22% vs 48%) 모두에서 가장 정확하고 약 5배 빠르다. 영어는 원어민 음성(FLEURS/LibriSpeech)에서 SenseVoice가 소음에 더 강했지만, 한국어 억양 영어(macOS Yuna 음성으로 읽은 영어)에서는 아무것도 인식하지 못했고 Whisper small.en은 거의 정확했다. 발표자가 한국어 화자이므로 영어 기본값은 Whisper small.en이다. SenseVoice 한국어 출력은 조사·어미가 띄어져 나와("회의 는 3 시에 시작 합니다") Kiwi로 띄어쓰기를 다시 한다.

렌더러·플레이어·키포인트 형식은 공통이고, 언어별로 바뀌는 것은 `vovi_hud/lang.py` 한 곳에 모여 있다.

ASL 규칙 근거 (Vicars, *Lifeprint ASL University* 문법 페이지): 기본 어순은 SVO이고 'STORE I GO'식 OSV가 기본이라는 것은 잘못 알려진 것이라 주제화는 하지 않는다. 시간어는 문장 앞(문장 끝은 권장하지 않음), 관사·be동사·-ed/-ing 생략, 의문사는 중간 이상 길이 문장에서 끝, 의문사를 앞뒤로 반복하지 않음, 예/아니오 의문문은 눈썹 올림 + 고개 앞으로, 고개 젓기는 부정되는 부분에 얹힌다(`ME NOT HS (젓기), ME COLLEGE (끄덕)`). 과거는 FINISH를 넣지 않고 시간어·문맥으로 나타낸다.

| | 한국어 → KSL | 영어 → ASL |
|---|---|---|
| 문장 분석 | kiwipiepy 형태소 (`grammar.py`, `gloss.py`) | 규칙 기반, 모델 다운로드 없음 (`grammar_en.py`, `gloss_en.py`) |
| 어순 | 한국어 어순 그대로 | 시간어 앞으로, 의문사 문장 끝으로, 관사·be동사·조동사 do 생략 (절 단위) |
| wh-의문문 | 눈썹 **올림** + 눈 크게 | 눈썹 **내림** + 고개 앞으로 (화난 표정으로 안 보이게 약하게). 수어 4개 이상이면 의문사가 있는 **마지막 두 수어에만** |
| 예/아니오 의문문 | 눈썹 올림 + 턱 당김 | 눈썹 올림 + 고개 앞으로 |
| 부정 | 고개 젓기 + 눈썹·입꼬리 내림 (수어보다 먼저 시작) | 고개 젓기 + 약한 눈썹 내림, **부정어(NOT·NEVER…)부터 그 절 끝까지만** |
| 조건 | 눈썹 올림 → 휴지 | 눈썹 올림 + 고개 뒤로 → 휴지 |
| 입모양 | 한글 음절 → 열림/둥긂/펴짐/닫힘 | 영어 철자 모음 → 같은 4종 |
| 지문자 | 한글 자모 (`지문자:ㄱ`) | A–Z (`fs:A`) |
| 수어 사전 | `data/signs/` (AI-Hub) | `data/signs_asl/` (ASL Citizen 등, 별도로 받아야 함) |

#### ASL 사전 만들기: Microsoft ASL Citizen (`sign/aslcitizen.py`)

```bash
.venv/bin/python -m vovi_hud.sign.aslcitizen --list MEETING DOCUMENT      # 있는 수어인지 확인
.venv/bin/python -m vovi_hud.sign.aslcitizen --words-file data/asl_vocab_demo.txt
```
- 데이터: ASL Citizen (Desai et al., NeurIPS 2023) — 수어 2,731개, 영상 83,399개, 농인 포함 수어자 52명. **Microsoft 공식 배포본**을 라이선스 동의 후 사용(연구용, 재배포 금지).
- 42.8 GB zip을 받지 않고, 공식 URL에서 **필요한 영상만 HTTP range 요청으로** 꺼낸다(영상당 약 0.6 MB). 로컬 zip도 `--src`로 지정 가능.
- 단어마다 수어자 3명의 영상을 MediaPipe로 추적해 가장 잘 잡힌 것을 고르고, 몸·손(Holistic) + 얼굴 블렌드셰이프(FaceLandmarker)를 저장.
- 영상, 분할 CSV, 추출한 키포인트(`data/aslcitizen/`, `data/signs_asl/`)는 git에서 제외.
- ASL Citizen에 REPORT·QUESTION·PREPARE가 없어서, 영어 테스트 문장은 있는 수어(DOCUMENT, ASK, SEND)로 표현했다. 다른 수어로 바꿔치기하지 않는다.

처음 실행하면 macOS가 터미널의 카메라·마이크 권한을 물어봄 → 허용 후 다시 실행.
뒷면 카메라(상대방을 향한 외장 카메라)를 쓸 때는 `--camera 1 --no-mirror`.

| 키 | 기능 |
|---|---|
| `q` | 종료 |
| `m` | HUD ↔ MIRROR (내 몸짓을 최소 표현 렌더러로 실시간 확인) |
| `SPACE` | 테스트 문장 입력 |
| `1`–`5` | 표현 프리셋: sketch / full / manual_only / nmm_plain / cartoon |
| `h` `b` `f` | 손 / 몸 / 얼굴 상세도 단계 변경 |
| `t` `d` `i` | 움직임 궤적 / 깊이감 / 임팩트 효과 켜고 끄기 |
| `[` `]` | 동작 크기 과장 배율 − / + |
| `,` `.` | 비수지 과장 배율 − / + |
| `g` | 문장 문법 비수지 표지 켜고 끄기 |
| `o` | 입모양(mouthing) 켜고 끄기 |
| `n` | 무표정 보정 (MIRROR) |
| `v` | 현재 패널을 SVG로 저장 |
| `x` | 수어 대기열 비우기 |

## 수어 사전 만들기 (녹화)

```bash
.venv/bin/python -m vovi_hud.record_sign 회의 --words 회의 미팅
.venv/bin/python -m vovi_hud.record_sign 안녕하세요
.venv/bin/python -m vovi_hud.record_sign 지문자:ㄱ
```
SPACE 녹화 시작(3초 카운트다운)/정지 → `p` 미리보기 → `s` 저장 / `r` 다시.
저장 위치: `data/signs/<gloss>.json` (어깨 중심·어깨너비 기준으로 정규화된 키포인트).
정확한 동작은 국립국어원 한국수어사전 영상을 참고.

## 수지 표현: AI-Hub 수어 데이터 가져오기 (`sign/aihub.py`)

AI-Hub 「수어 영상」 데이터셋의 **키포인트(OpenPose JSON)와 형태소 라벨**을 VoVi 수어 사전 형식으로 변환한다.
영상은 필요 없고 정면(F) 뷰만 쓰며, `.zip` 파일을 풀지 않고 그대로 읽는다.

```bash
# 1) 무엇이 들어 있는지 확인만 (파일 안 씀)
.venv/bin/python -m vovi_hud.sign.aihub path/to/수어영상 --words-file data/aihub_vocab_demo.txt --dry-run
# 2) 시연용 어휘 변환 → data/signs/*.json
.venv/bin/python -m vovi_hud.sign.aihub path/to/수어영상 --words-file data/aihub_vocab_demo.txt
# 전체 단어 / 문장 영상에서도 형태소 단위로 잘라오기
.venv/bin/python -m vovi_hud.sign.aihub path/to/수어영상 --include-sentences
```

| 단계 | 처리 |
|---|---|
| 몸 | OpenPose BODY_25 → MediaPipe 33점 배치, 클립 전체의 어깨 중앙값으로 한 번만 정규화(흔들림 없음) |
| 손 | 21점 구조가 동일. 신뢰도 낮은 관절은 버리고 0.3초 이하 공백은 보간, 3프레임 평활 |
| 얼굴 | dlib 68점 → 렌더러의 눈썹·눈·입술 그룹으로 매핑, 얼굴 윤곽은 턱선 + 콧등으로 맞춤 |
| 비수지 | 수어 시작 전 프레임 = 그 수어자의 무표정 → 거기서의 **변화량**만 채널로 저장 |
| 구간 | 형태소 라벨 [시작−0.15초, 끝+0.15초]. 단어 영상 우선, 문장 영상은 단어 영상이 없을 때만 |
| 수어자 | `--signer REAL01`로 지정, 아니면 손 추적 신뢰도가 가장 높은 수어자 |

동형이의어 번호는 떼서 등록한다(`생각1` → 사전 단어 `생각`). 직접 녹화한 클립은 덮어쓰지 않는다.
테스트(데이터 없이 합성 샘플로): `.venv/bin/python -m tests.test_aihub`

**손 그리기** (`svgrender.py`, 연구 변수로 끄고 켤 수 있음)
- `halo`: 손 둘레의 어두운 띠. 손이 얼굴·몸 앞에 있어도 위치(턱·뺨·가슴 = 수어의 '위치' 요소)가 읽힌다.
- `palm`: 손바닥이 보는 사람을 향하면 손바닥을 파랗게 채움, 손등이면 비움 (수어의 '손바닥 방향' 요소).

## 구조

```
vovi_hud/
  app.py            메인 HUD (카메라, 화자별 자막, 수어 패널, 지연 로그)
  audio.py          마이크 → 에너지 VAD → faster-whisper (CPU int8)
  vision.py         FaceMesh 얼굴 추적 + 입 움직임 기반 화자 판정 / Holistic 키포인트
  record_sign.py    수어 클립 녹화 도구
  textdraw.py       한글 자막 렌더링
  sign/
    keypoints.py    정규화 키포인트 포맷, 보간, 동작 크기 과장
    dictionary.py   글로스 ↔ 클립 사전
    gloss.py        한국어 → 글로스 (형태소 분석 + 사전, 고유명사는 지문자, 미등록 단어는 텍스트 카드)
    player.py       수어 재생 대기열 (전환 보간, 최대 지연 초과 시 오래된 문장 생략)
    render.py       최소 시각 표현 렌더러 (채널별 단순화 단계 + 카툰 효과 + 복잡도 측정)
logs/latency_*.csv  발화 종료 → 자막 / 수어 시작까지 지연 기록
```

## 측정값 (이 맥북: Intel i7-7820HQ, GPU 없음)

| 항목 | 값 |
|---|---|
| STT whisper base (int8) | 6.0 s 음성 → 0.95 s (RTF 0.16) |
| STT whisper small (int8) | 6.0 s 음성 → 2.8 s (RTF 0.46) |
| 수어 렌더링 (cartoon 프리셋) | 8.6 ms / frame |

(테스트 음성: macOS TTS로 만든 한국어 문장 — 실제 회의 음성 성능은 따로 측정해야 함)

## 연구 설계와의 연결 (최소 시각 표현)

- **RQ1 채널별 단순화**: `Style(hand, body, face)` 단계를 하나씩 바꿔 자극을 만든다.
- **RQ3 선택적 vs 균일 단순화**: 렌더러가 매 프레임 `primitives`(그린 도형 수)와 `ink`(잉크 비율)를 계산 → 같은 복잡도에서 두 방식을 비교할 수 있다.
- **카툰 효과**: 깊이(가까운 손 크게 + 그림자), 궤적, 속도선, 임팩트, 동작 크기 과장.
- 감정(SER)은 테두리 색으로만 표시하고, 얼굴의 비수지 신호는 데이터에서 그대로 가져와 **언어 정보와 감정 정보를 분리**함.

## STT 평가 도구 (`vovi_eval`)

심사 피드백(소음 처리, STT 엔진 비교)에 수치로 답하기 위한 공통 벤치마크.
같은 문장 · 같은 소음 구간 · 같은 SNR을 모든 엔진/소음제거 방식에 똑같이 적용한다.

```bash
# 1) 데이터 준비 (한 번만)
.venv/bin/python -m vovi_eval.datasets zeroth fleurs          # 한국어 테스트셋 (CC BY 4.0)
.venv/bin/python -m vovi_eval.noise meeting office cafe traffic   # DEMAND 소음 (CC BY-SA 3.0)

# 2) 벤치마크
.venv/bin/python -m vovi_eval.run --dataset zeroth fleurs \
    --engines whisper-small sensevoice zipformer \
    --noise meeting cafe --snr clean 20 10 5 0 --limit 100 --name stt_v1

# 3) 결과 다시 집계/그래프
.venv/bin/python -m vovi_eval.report results/stt/stt_v1
```

| 구성 | 내용 |
|---|---|
| 테스트셋 | Zeroth-Korean test 457문장(1.19 h), FLEURS ko_kr test 382문장(1.34 h) |
| 소음 | DEMAND meeting / office / cafe / traffic (각 5분, 16 kHz). 직접 녹음한 소음은 `data/eval/noise/<이름>.wav`로 넣으면 사용 가능 |
| 섞는 방법 | 음성 활성 구간 RMS 기준 SNR, 발화 ID로 소음 구간을 고정(재현 가능) |
| 엔진 | `whisper-<size>[:beam]`, `sensevoice`, `zipformer` (sherpa 모델은 `models/`에 자동 다운로드) |
| 지표 | CER(띄어쓰기·문장부호 제거, 말뭉치 단위, 95% 부트스트랩 CI), 숫자 포함 문장 제외 CER, WER, RTF, 지연 p50/p95 |
| 출력 | `results/stt/<name>/` — per_utt.csv, summary.csv, metadata.json(기기·버전·데이터 출처 해시), 그래프 PNG |

- `--limit N`은 고정 seed로 같은 부분집합을 뽑는다. 중단돼도 같은 이름으로 다시 실행하면 이어서 진행.
- 숫자 표기 차이(“2011년” vs “이천십일 년”)는 오류로 잡히므로 `cer_no_digit`도 함께 본다.
- 소음 제거(`--denoise`)는 현재 `none`만 있고 다음 단계에서 RNNoise / DeepFilterNet을 추가한다.

### 겹침 발화 평가 (`vovi_eval.overlap`)

두 사람이 동시에 말할 때 각자의 자막이 얼마나 정확한지 측정한다.

```bash
# 추가 설치 (torch 2.2.2 = Intel Mac 마지막 wheel)
.venv/bin/pip install --only-binary :all: "torch==2.2.2" "torchaudio==2.2.2" "numpy<2" asteroid-filterbanks rapidfuzz
.venv/bin/pip install --no-deps asteroid
# 실행
.venv/bin/python -m vovi_eval.overlap --dataset zeroth fleurs --sep none vad convtasnet gated \
    --overlap 0 0.25 0.5 1.0 --sir 0 --limit 40 --name ovl_v1
```

| 구성 | 내용 |
|---|---|
| 섞기 | 발화 A + 다른 화자의 발화 B, 음성 구간만 남기고 겹침 비율 0/25/50/100 %(짧은 발화 기준), 같은 크기(SIR 0 dB) |
| 시스템 | `none` 자막 1줄 · `vad` 쉼 기준 턴 분할 · `convtasnet` 항상 2화자 분리 · `gated` 겹침 감지된 턴만 분리 · `oracle` 따로 녹음된 원본 |
| 겹침 감지 | pyannote segmentation-3.0 (ONNX int8, 1.5 MB), P(겹침) ≥ 0.3 이면 분리 |
| 지표 | cpCER(화자별 자막, 최소 순열), bagCER(내용 전체), 감지 프레임 P/R/F1, RTF |

`vad`·`gated`의 턴→화자 배정은 정답 라벨을 쓴다(HUD에서는 카메라 입 움직임으로 배정한다는 가정). 결과: `results/overlap/ovl_v1/`.

## 수어 렌더러 (자체 SVG) · 비수지 표현

`vovi_hud/sign/svgrender.py` — MediaPipe와 무관한 파라미터식 SVG 렌더러. 같은 SVG를 HUD(resvg로 래스터화), 웹, 발표 자료, 향후 iPad 앱에서 그대로 쓴다.

```
[트래커: 웹캠 MediaPipe / iPhone ARKit / 수작업] → VoVi 프레임 {pose, lh, rh, nmm, head} → SvgRenderer → SVG
```

- **비수지 채널** (`sign/nmm.py`): ARKit 블렌드셰이프 52개 이름 + `lipBite`, `teethShow`. 각 채널의 수어 기능(의문문, 부정, 강도, 시선 참조 등)을 파일 상단에 정리.
- **의미가 있을 때만 그린다**: 콧등 주름, 혀, 볼 표시, 아래 눈꺼풀은 해당 채널이 활성일 때만 나타남.
- 표현 프리셋 `1`–`5`: sketch / full / manual_only(비수지 없음 — 대조군) / nmm_plain(과장 없음) / cartoon.
- HUD에서 `,` `.`로 비수지 과장 배율, `v`로 현재 패널을 `results/svg/`에 SVG 저장.
- 예시 SVG: `results/svg/nmm_*.svg`

| 입력원 | 얻는 채널 | 한계 |
|---|---|---|
| 웹캠 MediaPipe FaceLandmarker (MIRROR·녹화 시 자동) | 눈썹, 눈, 시선, 코 찡그림, 볼, 입 모양, 고개 회전 | **혀 채널 없음**, 입술 깨물기·이 보임 인식 약함 |
| iPhone Face ID (ARKit, Live Link Face 앱) | 52개 전부 (**tongueOut 포함**) + 고개 회전 | 아이폰 필요, 손/몸은 웹캠으로 따로 |
| 수작업 | lipBite, teethShow | — |

### iPhone으로 비수지 표현 녹화

1. 노트북: `.venv/bin/python -m vovi_hud.record_sign 회의 --words 회의` (몸·손)
2. 동시에 iPhone: **Live Link Face** 앱 → *Live Link (ARKit)* 모드 → 녹화. 노트북 카메라 바로 아래에 세워 얼굴 정면을 향하게. **시작할 때 눈을 세게 두 번 깜빡이기**(자동 시간 맞춤용).
3. 테이크의 CSV를 맥으로 옮긴 뒤:
   ```bash
   .venv/bin/python -m vovi_hud.sign.livelink 회의 path/to/take.csv
   ```
   눈 깜빡임 신호의 상호상관으로 시간차를 자동 계산해 클립 프레임마다 `nmm`, `head`를 붙인다(수동: `--offset 0.4`). 고개 좌우가 반대로 나오면 `--flip-yaw`.

## 비수지 표현 설계 근거 (HCI·수어 인지 연구)

| 근거 | VoVi에 반영한 것 |
|---|---|
| 농인은 수어를 볼 때 시선의 80% 이상을 **얼굴**에 둔다 (Emmorey et al. 2009; Muir & Richardson 2005) | 얼굴을 1.45배 확대(HEAD_SCALE), 손은 주변시로도 읽히게 halo |
| 얼굴 표현을 넣으면 아바타 수어 이해도가 유의하게 오른다 (Kacorri & Huenerfauth 2014, p<10⁻⁶; Huenerfauth et al. 2011) | 문장 유형·부정·조건 문법 표지 (`grammar.py`) 유지 |
| 의문 표정이 **화난 얼굴**처럼 보여 이해도가 오히려 떨어짐 (Huenerfauth et al. 2011) | 부정 표지의 눈썹 내림·입꼬리 내림을 약하게, 고개 젓기(+움직임 표시)가 부정을 전달 |
| 표정은 의식적으로 잘 알아채지 못함, "눈썹이 충분히 안 올라간다"는 지적 반복 | 문법 채널 과장 배율(`nmm_gain`, 기본 1.3) |
| 입모양(mouthing)이 없거나 어긋나면 가장 거슬린다 (Kipp et al. 2011, N=317), 넣으면 이해도·자연스러움 상승 (Lacerda et al. 2023) | **입모양 추가** (`sign/mouthing.py`): 음절별 열림/둥긂/펴짐/닫힘 4종 |
| 스타일(실사 vs 단순화)은 수어 판독에 영향 없음, 호감도만 차이 (Adamo-Villani et al. 2016) | 선화(line-art) 렌더러 유지 |
| 손·얼굴 27개 점만으로도 수어 소통 가능 (Tartter & Knowlton 1981) | 최소 표현 연구의 근거 |
| 화질은 얼굴 > 손 > 몸 순으로 판독에 중요 (MobileASL, Cavender et al.) | 기본 프리셋에서 몸통 선 제거 |
| 한국수어에서 비수지 표현만 분리해 농인 이해도를 측정한 연구는 찾지 못함 | VoVi 연구 질문(RQ)의 빈틈 |

덜어낸 것: AI-Hub 얼굴(dlib 68점)에서 나온 입꼬리·볼·한쪽 눈 채널 — 점이 거칠어 수어자가 하지 않은 표정을 만들었음.
눈썹·양쪽 눈 크기·턱·고개만 남기고(5프레임 중앙값, 문턱 0.3), 입은 mouthing이 담당.
근거 없이 남아 있는 것(실험 조건으로만): 움직임 궤적, 임팩트, 깊이 효과 — 효과는 사용자 테스트로 검증할 가설.

## 문장 단위 문법 비수지 표지 (`sign/grammar.py`)

사전의 수어 클립은 단어 기본형이라 문장 문법이 빠진다. STT 문장의 유형을 형태소 분석으로 판별해 문장 전체에 비수지 표지를 덧씌운다. 근거: 『한국수어 문법』(2021) 4장 문장종결·부정법, 2장 비수지요소.

| 유형 | 판별 단서 | 표지 |
|---|---|---|
| 평서문 | 기본 | 끝에서 고개 살짝 끄덕임(머리 위 점선 호) |
| 설명의문문 | `?`·의문형 어미 + 의문사(누구/어디/왜…), 의문사 + `-요` | 눈썹 올림 + 눈 크게 |
| 판정의문문 | `?`·`-나요/-니/-까` 등, 의문사 없음 | 위 + 턱 당김 |
| 명령문 | `-세요/-십시오/-어라` | 눈 치켜뜸 + 입 다묾, 손동작 1.2배 |
| 청유문 | `-자/-ㅂ시다` | 고개 숙임 |
| 감탄문 | `!`, `와/우와`, `-구나/-네요` | 눈 크게 + 입 동그랗게 |
| 부정(겹침 가능) | 안/못/않/말/없/아니/모르 | 고개 흔들기(양옆 점선 호) + 눈썹 내림 + 입꼬리 내림, **손보다 0.4초 먼저 시작** |
| 조건(겹침 가능) | 연결어미 `-면/-거든` | 조건절에 눈썹 올림, 이어서 0.35초 휴지 |

- HUD: `g` 키로 켜고 끔(비교 실험용). 패널 아래에 판별 결과 표시. SPACE 테스트 문장이 유형별로 들어 있음.
- 수어 단어가 하나도 없는 문장도 문법 표지만 1.2초 보여 준다.
- 규칙 기반 기준선이며, 농인 모어 화자의 검토가 필요하다.
