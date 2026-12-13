# VOVI 2.0
### Two-Way Multimodal Live Sign Language Translation Glasses

**[Presentation slides (PowerPoint)](presentation/VOVI_ISEF_Interview_Presentation.pptx)** · **[VOVI 1.0 (previous stage)](https://github.com/mnjoo-real/VOVI-1.0)**

VOVI 2.0 is a pair of role-specific glasses for face-to-face conversation between a Deaf signer and a hearing speaker. **Each person wears glasses that do a different job:**

- **The Deaf user's glasses** turn the hearing person's speech into captions, a signing avatar, speaker identity and directional vibration.
- **The hearing user's glasses** capture the Deaf person's signing with a camera and show the recognized signs as text.

Most accessibility tools only deliver captions to the Deaf user. VOVI gives both partners information in their own language, so they can keep looking at each other while they talk.

![Two-way communication with role-specific glasses](figures/two_way.png)

| | |
| --- | --- |
| **Development period** | 2026 – present |
| **Research areas** | Human-centered AI · Human-computer interaction · Computer vision · Speech and language processing · Embedded systems |
| **Languages** | Korean / Korean Sign Language (KSL) and English / American Sign Language (ASL) |

## Recognition

- Selected for the Korean national delegation to the 2027 Regeneron International Science and Engineering Fair (ISEF)
- Bronze Award, Korea Code Fair 2026
- President's Award, Korean Institute of Information Scientists and Engineers (KIISE)

Development continues toward Regeneron ISEF 2027.

## Research Motivation

When a Deaf signer and a hearing speaker talk, one or both of them usually has to switch to an unfamiliar way of communicating.

Existing assistive tools solve part of the problem, but gaps remain:

- Captions carry the spoken words, but not who is speaking or from where.
- Reading text on a phone or screen pulls the eyes away from the other person.
- Most sign recognition systems handle isolated signs, not natural conversation.
- Speech recognition degrades in noise and when several people talk at once.
- Signing avatars often drop facial expressions and other non-manual markers that carry grammar.

VOVI studies how a wearable, two-way, multimodal system can address these gaps.

## Research Questions

1. How can spoken-language and sign-language processing be combined into one two-way communication system?
2. How can a lightweight signing avatar keep the manual and non-manual information that matters linguistically?
3. How can speech recognition, speaker identification and overlapping-speech handling support conversations with several people?
4. How does sign recognition accuracy change under the constraints of a head-mounted camera?
5. Can the whole system run with practical latency on an ordinary laptop CPU?

## System Overview

![VOVI processing pipeline](figures/fig1_pipeline.png)

### Hearing → Deaf (the Deaf user's glasses)

The hearing person's speech is shown to the Deaf user as:

- A signing avatar (KSL or ASL)
- Text captions
- Speaker identification
- Sound direction
- Directional haptic feedback

### Deaf → Hearing (the hearing user's glasses)

A camera on the hearing user's glasses captures the Deaf person's signing. The system then:

- Extracts body, hand and face landmarks
- Segments the motion into individual signs
- Classifies each sign with a Transformer encoder
- Shows the recognized signs as text

The current sign-to-text path recognizes **isolated signs**. It is not unrestricted continuous sign language translation.

## System Architecture

```mermaid
flowchart TD
    A[Hearing Participant] --> B[Speech Input]
    B --> C[Voice Activity Detection]
    C --> D[Automatic Speech Recognition]
    C --> E[Speaker Identification]
    D --> F[Gloss Conversion]
    F --> G[Sign Dictionary Retrieval]
    G --> H[Manual and Non-Manual Markers]
    H --> I[Parametric SVG Avatar]
    I --> J[Deaf User's Glasses]
    E --> J

    K[Deaf Participant] --> L[Camera Input]
    L --> M[MediaPipe Landmark Extraction]
    M --> N[Temporal Sign Segmentation]
    N --> O[Transformer Encoder]
    O --> P[Recognized Sign Output]
    P --> Q[Hearing User's Glasses]

    R[Microphone Array] --> S[Sound Direction Estimation]
    S --> T[Directional Haptic Feedback]
    T --> J
```

## Core Technical Contributions

### 1. Transformer-Based Sign Language Recognition

Instead of classifying raw RGB video, the recognizer extracts anatomical landmarks and models how they move over time.

- MediaPipe Holistic landmark extraction
- Spatial landmark normalization
- Temporal resampling
- Geometric data augmentation
- Motion stabilization
- Four-layer Transformer encoder with positional embeddings and multi-head self-attention
- Masked mean pooling
- ONNX inference on CPU

The experiments vary vocabulary size, number of training signers, landmark selection and simulated head-mounted camera conditions.

KSL and ASL use separate language-specific data and models.

### 2. Speech-to-Sign Production

The speech-to-sign pipeline turns recognized speech into an animated sign sequence:

1. Automatic speech recognition
2. Language-specific linguistic preprocessing
3. Gloss conversion and rule-based reordering
4. Retrieval of sign motion clips from a dictionary
5. Transition interpolation
6. Non-manual marker overlays
7. Parametric avatar rendering

Sign production is **retrieval-based**. It does not use a generative translation model.

### 3. Parametric SVG Signing Avatar

VOVI uses a lightweight, adjustable 2D signing avatar designed for small near-eye displays.

Body, hands and face are separate, independently controlled parts:

- Parametric body and hand geometry
- Finger articulation
- Facial expressions
- Adjustable level of visual detail
- Motion interpolation
- Sentence-level grammatical markers
- Mouthing and prosodic overlays

This makes it possible to reduce visual complexity step by step while checking what information remains.

![Avatar detail levels and grammatical faces](figures/fig14_renderer.png)

*(a) Four detail levels of the same frame, with the number of drawn primitives and ink coverage. (b) Wh-question faces in KSL and ASL. (c) Basic vs. motion-enhanced rendering.*

Whether these simplified avatars keep enough linguistic information for native signers still needs to be tested with human participants.

### 4. Manual and Non-Manual Linguistic Information

Sign languages carry grammar in more than the hands. VOVI adds rule-based non-manual markers:

- Eyebrow movement
- Eye and eyelid states
- Head movement and orientation
- Mouth shapes
- Facial expression
- Sentence-level grammatical markers (questions, negation, intensity)

These markers are driven by the sentence grammar inside the animation pipeline. They are not decorative expressions added afterwards.

![Non-manual marker channels](figures/fig2_nmm_channels.png)

### 5. Speaker Identification and Spatial Awareness

VOVI combines acoustic and visual cues to tell the Deaf user who is speaking and where to look:

- Speaker identification from voice embeddings
- Session-based speaker clustering
- Handling of unknown speakers
- Camera-based mouth-movement analysis
- Sound direction estimation from a microphone array
- Directional haptic feedback

### 6. Overlapping Speech Processing

When people talk over each other, ordinary speech recognition breaks down.

VOVI evaluates **gated separation**: speech source separation is applied only when overlap is detected. The experiment compares:

- Unprocessed mixed speech
- Segmentation by voice activity detection (VAD)
- Continuous source separation
- Overlap detection followed by selective separation

This tests the trade-off between recognition accuracy and unnecessary changes to clean speech.

The overlapping-speech module has been evaluated offline. It is not yet part of the live application.

## Experimental Evaluation

### American Sign Language Recognition

ASL models were evaluated on the official ASL Citizen split, whose 11 test signers never appear in training.

| Vocabulary size | Test videos | Top-1 accuracy | Top-5 accuracy |
| ---: | ---: | ---: | ---: |
| 100 | 1,231 | 84.16% | 95.94% |
| 300 | 3,654 | 82.40% | 94.42% |
| 500 | 6,085 | 80.82% | 94.00% |
| 800 | 9,719 | 76.08% | 92.10% |
| 2,731 | 32,941 | 68.90% | 88.84% |

![ASL recognition results](figures/fig10_recog.png)

### Korean Sign Language Recognition

The KSL experiments measure how accuracy changes with the number of different signers in the training data.

| Vocabulary size | 1 signer | 4 signers | 8 signers | 16 signers |
| ---: | ---: | ---: | ---: | ---: |
| 300 | 30.57% | 36.94% | 42.68% | 43.31% |
| 880 | 34.37% | 40.10% | 41.05% | 44.15% |
| 2,771 | 25.71% | 35.24% | 37.62% | 41.90% |

The models were tested on one unseen signer from a separate data source. With only one test signer, these results say little about generalization to signers in general.

![KSL recognition results](figures/fig12_ksl.png)

### Speech Recognition and Noise Robustness

Several speech recognition models were evaluated on clean speech and on speech synthetically mixed with meeting-room and cafe noise.

Selected Korean results for SenseVoice (character error rate, CER):

| Dataset | Clean | Meeting noise, 5 dB | Meeting noise, 0 dB |
| --- | ---: | ---: | ---: |
| Zeroth | 1.86% | 8.65% | 23.44% |
| FLEURS | 8.10% | 11.08% | 18.11% |
| Pansori | 4.19% | 13.49% | 31.47% |

The test sets include both read and spontaneous speech.

![Speech recognition benchmark](figures/fig5_stt_ko.png)

### Overlapping Speech Recognition

Concatenated minimum-permutation character error rate (cpCER) on synthetic two-speaker mixtures of Zeroth speech:

| Method | 25% overlap | 50% overlap | 100% overlap |
| --- | ---: | ---: | ---: |
| No processing | 81.2% | 74.9% | 59.2% |
| VAD-based segmentation | 52.0% | 55.1% | 58.4% |
| Continuous separation | 26.6% | 28.4% | 22.8% |
| Gated separation | 23.4% | 24.0% | 26.8% |

Some conditions use ground-truth speaker assignment, so they are partly oracle-assisted.

![Overlapping speech evaluation](figures/fig8_overlap.png)

### Head-Mounted Camera Robustness

The 500-sign ASL model was tested on simulated changes in camera resolution, distance, head motion and viewing angle.

| Condition | Top-1 accuracy |
| --- | ---: |
| Original | 82.33% |
| Reduced resolution | 80.17% |
| Increased distance | 80.17% |
| Head-motion jitter | 67.50% |
| 15° side view | 50.00% |
| 30° side view | 13.17% |

Camera motion and off-axis viewing angles are the main technical challenges for sign recognition from glasses.

These perturbations are simulated. They are not measurements made with the assembled glasses.

### End-to-End Latency

The full software pipeline was measured on an Intel i7-7820HQ laptop CPU with no GPU.

| Pipeline | Median latency |
| --- | ---: |
| Speech end → caption | 1,516 ms |
| Speech end → first sign frame | 1,605 ms |
| Sign end → recognized text | 586 ms |
| Avatar rendering (HUD) | 25 ms/frame |
| Avatar rendering (glasses preview) | 28 ms/frame |

Speech latency was measured on 30 replayed Korean utterances. Sign-to-text latency was measured on 13 front-view KSL clips. About 700 ms of the speech latency is the deliberate wait that decides the speaker has finished.

![Latency breakdown](figures/fig9_latency.png)

## Hardware and Wearable Interface

The two pairs of glasses have different hardware because they do different jobs.

| Component | Function |
| --- | --- |
| ESP32-S3 | Embedded device control |
| ESP32-CAM | Camera input for sign recognition (hearing user's glasses) |
| LCD / transparent OLED display | Avatar, caption and recognized-text output |
| Microphone array (4 × INMP441) | Audio input and direction estimation (Deaf user's glasses) |
| Vibration motors | Directional haptic cues (Deaf user's glasses) |
| Laptop | Multimodal processing and AI inference |

AI inference runs on the laptop, separate from the wearable input and output. This lets each module be developed and evaluated on its own.

![Glasses prototype and haptic design](figures/fig13_proto.png)

*(a) Prototype display mount. (b) Microphone and motor placement on the Deaf user's glasses. (c) How the speaker's direction is mapped to the two vibration motors.*

A breadboard demonstration on the VOVI 1.0 hardware ran the full Korean speech → KSL avatar pipeline end to end.

The dedicated glasses hardware has been designed and its firmware compiles. Validation of the fully assembled glasses is in progress.

Wiring diagrams: [Deaf user's glasses](hardware/glasses/drawings/wiring_deaf_xiao.png) · [hearing user's glasses](hardware/glasses/drawings/wiring_hearing.png) · [breadboard demo](hardware/glasses/drawings/wiring_bench.png)

## Repository Structure

| Path | Contents |
| --- | --- |
| [`vovi_hud/`](vovi_hud/) | Real-time communication interface and multimodal integration |
| [`vovi_recog/`](vovi_recog/) | Sign recognition: landmark extraction, training, live inference |
| [`vovi_eval/`](vovi_eval/) | Evaluation and benchmarking scripts |
| [`figures/`](figures/) | Research figures in this README and the script that generates them |
| [`results/`](results/) | Quantitative evaluation results (CSV / JSON) |
| [`hardware/`](hardware/) | Glasses CAD, wiring diagrams and embedded firmware |
| [`Demonstration/`](Demonstration/) | Breadboard prototype demo (OLED signing avatar + haptics) |
| [`notebooks/`](notebooks/) | Model training notebooks (Colab) |
| [`models/`](models/) | Trained sign-recognition models (ONNX) |
| [`data/`](data/) | Vocabulary and label lists (no raw video) |
| [`presentation/`](presentation/) | Presentation slides |
| [`tests/`](tests/) | Unit tests |

## Technology Stack

| Component | Technologies |
| --- | --- |
| Machine learning | PyTorch, ONNX Runtime |
| Computer vision | MediaPipe, OpenCV |
| Speech processing | SenseVoice, Whisper, sherpa-onnx |
| Signal processing | Python, NumPy, SciPy |
| Avatar rendering | Parametric SVG |
| Embedded systems | ESP32, C/C++ (Arduino) |
| Analysis | Python, pandas, matplotlib, Jupyter |

## Reproducibility

- [Sign recognition](vovi_recog/)
- [Communication interface](vovi_hud/)
- [Evaluation framework](vovi_eval/)
- [Experimental results](results/)
- [Figures and figure script](figures/make_figures.py): `python -m figures.make_figures`
- [Glasses hardware](hardware/glasses/README.md) (Korean)
- [Physical prototype demo](Demonstration/oled_sign_demo/README.md) (Korean)

Some module-level notes were written during development and are in Korean.

The sign-language video datasets (AI-Hub, ASL Citizen) are licensed and are not redistributed here. Only label lists, trained models and derived results are included.

## Development Status

- [x] Speech recognition pipeline
- [x] Dictionary-based KSL and ASL sign production
- [x] Parametric signing avatar
- [x] Rule-based non-manual marker rendering
- [x] Transformer-based isolated sign recognition
- [x] Signer-independent ASL evaluation
- [x] Speaker identification experiments
- [x] Offline overlapping-speech experiments
- [x] CPU latency benchmarking
- [x] Breadboard hardware demonstration
- [x] Role-specific glasses hardware design
- [ ] Validation of the fully assembled glasses
- [ ] Live integration of overlapping-speech separation
- [ ] Formal sign comprehension evaluation
- [ ] Usability study with human participants
- [ ] Real-world conversation validation

## Limitations and Responsible AI

VOVI is a research prototype. It is not meant to replace professional sign language interpreters.

Current limitations:

- Sign recognition covers isolated signs within the supported vocabularies only.
- Retrieval-based sign production cannot translate arbitrary grammar.
- KSL recognition is much less accurate than ASL recognition in the conditions tested.
- Sign comprehension and conversational usability have not yet been tested in formal studies with people.
- Several robustness experiments use synthetic noise, overlap and viewpoint changes.
- The performance of the fully assembled glasses has not been validated yet.

Any future study with human participants will go through the appropriate ethical review and approval first.

## Project Evolution

### VOVI 1.0: Multimodal Speech Visualization

The first stage showed speech style, emotion and sound direction to DHH users on a wearable prototype with embedded displays.

[Explore VOVI 1.0](https://github.com/mnjoo-real/VOVI-1.0)

### VOVI 2.0: Two-Way Multimodal Communication

The current stage makes communication two-way. It adds sign recognition, sign production, speaker-aware processing and a different pair of glasses for each conversation partner.

The broader goal is to study how multimodal AI can make communication accessible while keeping the linguistic and social context of a face-to-face conversation.

## Research Team

**Minjoo Lee**: First author · Research and engineering lead

**Jaewon Lee**: Second author · Research and development

## Contact

Minjoo Lee

- [GitHub](https://github.com/mnjoo-real)
- [Research and Engineering Portfolio](https://mnjoo-real-portfolio.vercel.app/)
