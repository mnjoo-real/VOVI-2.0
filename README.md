
# VOVI 2.0
### Bidirectional Multimodal Live Sign Language Translation Glasses

**Making face-to-face communication more accessible across spoken and signed languages.**

VOVI 2.0 is a human-centered AI research project developing a wearable, bidirectional communication interface for Deaf and hearing individuals.

The system integrates automatic speech recognition, computer vision, sign language recognition, retrieval-based sign production, parametric avatar animation, speaker identification, and haptic feedback into a unified multimodal communication architecture.

Unlike conventional accessibility tools that primarily deliver captions to Deaf users, VOVI investigates how both communication partners can receive information through their respective communication modalities while maintaining face-to-face interaction.

![VOVI Bidirectional Communication](results/presentation_figures/01_two_way/figure_01_two_way.png)

**Development Period:** 2026–Present  
**Research Areas:** Human-Centered AI, Human-Computer Interaction, Computer Vision, Natural Language Processing, Embedded Systems

## Recognition

- Selected for the Korean National Delegation, 2027 Regeneron International Science and Engineering Fair (ISEF)
- Bronze Award — Korea Code Fair 2026
- President's Award, Korean Institute of Information Scientists and Engineers (KIISE)

The project is currently under continued development in preparation for Regeneron ISEF 2027.

## Research Motivation

Communication between Deaf signers and hearing speakers frequently requires one or both participants to adapt to an unfamiliar communication modality.

Existing assistive technologies address parts of this challenge, but limitations remain:

- Conventional captions primarily convey spoken linguistic content.
- Text-based communication may require participants to look away from each other.
- Sign language recognition systems frequently operate on isolated signs rather than natural conversations.
- Speech recognition performance deteriorates in noisy and multi-speaker environments.
- Visual interfaces may omit linguistically meaningful facial expressions and other non-manual markers.

VOVI investigates how these challenges can be addressed through a wearable, bidirectional, multimodal communication system.

## Research Questions

1. How can spoken and signed language processing be integrated into a unified bidirectional communication architecture?

2. How can linguistically relevant manual and non-manual information be represented through a computationally efficient signing avatar?

3. How can speech recognition, speaker identification, and overlapping speech processing support communication in multi-speaker environments?

4. How does sign recognition performance change under the visual constraints of a head-mounted camera?

5. How can multimodal communication systems achieve practical inference latency on accessible computing hardware?

## System Overview

VOVI consists of two role-specific wearable interfaces connected to a shared computational system.

### Hearing-to-Deaf Communication

The hearing participant's speech is processed and presented to the Deaf participant through:

- Sign language avatar animation
- Text captions
- Speaker identification
- Sound direction information
- Directional haptic feedback

### Deaf-to-Hearing Communication

The Deaf participant's signing is captured through a camera and processed through:

- Body, hand, and facial landmark extraction
- Temporal sign segmentation
- Transformer-based sign classification
- Text representation of recognized signs

The current sign-to-text implementation performs isolated sign recognition rather than unrestricted continuous sign language translation.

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
    I --> J[Deaf User Interface]
    E --> J

    K[Deaf Participant] --> L[Camera Input]
    L --> M[MediaPipe Landmark Extraction]
    M --> N[Temporal Sign Segmentation]
    N --> O[Transformer Encoder]
    O --> P[Recognized Sign Output]
    P --> Q[Hearing User Interface]

    R[Microphone Array] --> S[Sound Direction Estimation]
    S --> T[Directional Haptic Feedback]
    T --> J
```

![VOVI Processing Pipeline](paper/figures/fig1_pipeline.png)

## Core Technical Contributions

### 1. Transformer-Based Sign Language Recognition

The sign recognition system investigates temporal patterns in human motion through landmark-based representations.

Instead of directly classifying RGB video frames, the pipeline extracts structured anatomical landmarks and models their temporal relationships.

The recognition architecture incorporates:

- MediaPipe Holistic landmark extraction
- Spatial landmark normalization
- Temporal resampling
- Geometric data augmentation
- Motion stabilization
- Four-layer Transformer encoders
- Positional embeddings
- Multi-head self-attention
- Masked mean pooling
- ONNX-based CPU inference

Experiments investigate the effects of vocabulary size, signer diversity, landmark selection, and simulated head-mounted camera conditions.

Both Korean Sign Language (KSL) and American Sign Language (ASL) are investigated using separate language-specific data and recognition configurations.

### 2. Speech-to-Sign Production

The speech-to-sign pipeline converts recognized speech into animated sign sequences.

The process includes:

1. Automatic speech recognition
2. Language-specific linguistic preprocessing
3. Gloss conversion and rule-based reordering
4. Retrieval of sign motion sequences
5. Transition interpolation
6. Non-manual marker overlays
7. Parametric avatar rendering

The current implementation uses retrieval-based sign production rather than a generative sign language translation model.

### 3. Parametric SVG Signing Avatar

VOVI implements a lightweight, customizable two-dimensional signing avatar designed for compact near-eye displays.

The rendering system represents the body, hands, and face through independently controllable visual components.

Key capabilities include:

- Parametric body and hand geometry
- Finger articulation
- Facial expression rendering
- Adjustable visual detail
- Motion interpolation
- Sentence-level grammatical markers
- Mouthing and prosodic overlays

The architecture enables systematic investigation of how visual complexity can be adjusted while retaining information relevant to sign language communication.

Whether these visual representations preserve sufficient linguistic information for native signers remains a subject for human evaluation.

### 4. Manual and Non-Manual Linguistic Information

Sign languages communicate linguistic information through more than hand movements alone.

VOVI incorporates rule-based representations of non-manual information, including:

- Eyebrow movement
- Eye and eyelid states
- Head movement and orientation
- Mouth configurations
- Facial expression
- Sentence-level grammatical markers

These components are integrated into the avatar animation pipeline rather than rendered as independent decorative expressions.

### 5. Speaker Identification and Spatial Awareness

VOVI investigates speaker-aware communication through a combination of acoustic and visual information.

The system includes:

- Voice embedding-based speaker identification
- Session-based speaker clustering
- Unknown-speaker handling
- Camera-based mouth movement analysis
- Microphone-array direction estimation
- Directional haptic feedback

These modules are intended to help users identify who is speaking and where to direct their attention.

### 6. Overlapping Speech Processing

Multi-speaker conversations frequently contain overlapping utterances, which degrade conventional automatic speech recognition.

VOVI evaluates a gated speech separation architecture that applies source separation selectively when overlapping speech is detected.

The experimental framework compares:

- Unprocessed mixed speech
- Voice activity detection-based segmentation
- Continuous source separation
- Overlap detection followed by selective separation

This design investigates the trade-off between recognition accuracy and unnecessary signal modification.

The overlapping speech module has been evaluated offline and is not yet integrated into the live wearable application.

## Experimental Evaluation

### American Sign Language Recognition

The ASL recognition models were evaluated using the official ASL Citizen split, including 11 test signers unseen during training.

| Vocabulary Size | Test Videos | Top-1 Accuracy | Top-5 Accuracy |
| ---: | ---: | ---: | ---: |
| 100 | 1,231 | 84.16% | 95.94% |
| 300 | 3,654 | 82.40% | 94.42% |
| 500 | 6,085 | 80.82% | 94.00% |
| 800 | 9,719 | 76.08% | 92.10% |
| 2,731 | 32,941 | 68.90% | 88.84% |

![ASL Recognition Results](paper/figures/fig10_recog.png)

### Korean Sign Language Recognition

KSL experiments investigate the relationship between training-signer diversity and recognition performance.

| Vocabulary Size | 1 Signer | 4 Signers | 8 Signers | 16 Signers |
| ---: | ---: | ---: | ---: | ---: |
| 300 | 30.57% | 36.94% | 42.68% | 43.31% |
| 880 | 34.37% | 40.10% | 41.05% | 44.15% |
| 2,771 | 25.71% | 35.24% | 37.62% | 41.90% |

The models were evaluated on a single unseen signer from a separate data source. The limited evaluation population constrains conclusions about broader signer-independent generalization.

![KSL Recognition Results](paper/figures/fig12_ksl.png)

### Speech Recognition and Noise Robustness

Multiple automatic speech recognition models were evaluated under clean and synthetically mixed meeting-noise conditions.

Selected Korean SenseVoice results:

| Dataset | Clean CER | Meeting Noise, 5 dB | Meeting Noise, 0 dB |
| --- | ---: | ---: | ---: |
| Zeroth | 1.86% | 8.65% | 23.44% |
| FLEURS | 8.10% | 11.08% | 18.11% |
| Pansori | 4.19% | 13.49% | 31.47% |

The evaluation includes both read and spontaneous speech.

![Speech Recognition Benchmark](paper/figures/fig5_stt_ko.png)

### Overlapping Speech Recognition

Concatenated minimum-permutation character error rate (cpCER) on synthetic Zeroth speech mixtures:

| Method | 25% Overlap | 50% Overlap | 100% Overlap |
| --- | ---: | ---: | ---: |
| No processing | 81.2% | 74.9% | 59.2% |
| VAD-based segmentation | 52.0% | 55.1% | 58.4% |
| Continuous separation | 26.6% | 28.4% | 22.8% |
| Gated separation | 23.4% | 24.0% | 26.8% |

Some experimental conditions use ground-truth speaker assignment and are therefore partially oracle-assisted.

![Overlapping Speech Evaluation](paper/figures/fig8_overlap.png)

### Head-Mounted Camera Robustness

The 500-class ASL model was evaluated under simulated changes in camera resolution, distance, motion, and viewpoint.

| Condition | Top-1 Accuracy |
| --- | ---: |
| Original | 82.33% |
| Reduced resolution | 80.17% |
| Increased distance | 80.17% |
| Head-motion jitter | 67.50% |
| 15-degree side view | 50.00% |
| 30-degree side view | 13.17% |

These experiments identify camera motion and off-axis viewpoints as major technical challenges for wearable sign recognition.

The reported perturbations are simulated and do not constitute evaluation using the assembled glasses.

### End-to-End Latency

The software pipeline was evaluated on an Intel i7-7820HQ CPU without GPU acceleration.

| Pipeline | Median Latency |
| --- | ---: |
| Speech end to caption | 1,516 ms |
| Speech end to first sign frame | 1,605 ms |
| Sign end to recognized text | 586 ms |
| HUD rendering | 25 ms/frame |
| Glasses-preview rendering | 28 ms/frame |

Speech-to-output latency was measured on 30 replayed Korean utterances. Sign-to-text latency was measured using 13 frontal KSL clips.

![Latency Evaluation](paper/figures/fig9_latency.png)

## Hardware and Wearable Interface

VOVI's wearable architecture consists of two role-specific glasses designs.

| Component | Function |
| --- | --- |
| ESP32-S3 | Embedded device control |
| ESP32-CAM | Visual input for sign recognition |
| LCD display | Avatar and caption output |
| Microphone array | Acoustic input and direction estimation |
| Vibration motors | Directional haptic information |
| Connected computer | Multimodal processing and AI inference |

The software architecture separates computational inference from wearable input and output, allowing individual modules to be developed and evaluated independently.

A breadboard demonstration using the VOVI 1.0 hardware successfully executed the Korean speech-to-KSL-avatar pipeline.

The dedicated glasses hardware has been designed, and its firmware compiles. Full assembled-device validation remains ongoing.

## Repository Structure

| Directory | Description |
| --- | --- |
| `vovi_hud/` | Real-time communication interface and multimodal integration |
| `vovi_recog/` | Sign recognition, training, and inference |
| `vovi_eval/` | Experimental evaluation and benchmarking |
| `hardware/` | Wearable design and embedded firmware |
| `Demonstration/` | Physical prototype demonstrations |
| `notebooks/` | Research and model training notebooks |
| `models/` | Model-related resources |
| `data/` | Data-related resources |
| `results/` | Quantitative evaluation results |
| `paper/` | Research figures and documentation |
| `tests/` | Software validation |
| `presentation/` | Research presentation materials |
| `video/` | Demonstration video resources |

## Technology Stack

| Research Component | Technologies |
| --- | --- |
| Machine Learning | PyTorch, ONNX |
| Computer Vision | MediaPipe, OpenCV |
| Speech Processing | SenseVoice, Whisper, sherpa-onnx |
| Signal Processing | Python, NumPy, SciPy |
| Avatar Rendering | Parametric SVG |
| Embedded Systems | ESP32, C/C++ |
| Experimental Analysis | Python, pandas, Jupyter |

## Research Documentation and Reproducibility

The repository provides experimental scripts, implementation documentation, model configurations, evaluation outputs, and research figures.

- [Research Manuscript](PAPER.md)
- [Sign Recognition](vovi_recog/)
- [Multimodal Communication Interface](vovi_hud/)
- [Evaluation Framework](vovi_eval/)
- [Experimental Results](results/)
- [Glasses Hardware Documentation](hardware/glasses/README.md)
- [Physical Prototype Demonstration](Demonstration/oled_sign_demo/README.md)

The research manuscript describes experimental protocols, model architectures, evaluation methodologies, technical limitations, and references.

Some datasets and locally stored model artifacts are not redistributed in this repository.

## Development Status

- [x] Speech recognition pipeline
- [x] KSL and ASL sign dictionary-based production
- [x] Parametric signing avatar
- [x] Rule-based non-manual marker rendering
- [x] Transformer-based isolated sign recognition
- [x] Signer-independent ASL evaluation
- [x] Speaker identification experiments
- [x] Offline overlapping speech experiments
- [x] CPU latency benchmarking
- [x] Breadboard hardware demonstration
- [x] Role-specific glasses hardware design
- [ ] Full assembled-device validation
- [ ] Live integration of overlapping speech separation
- [ ] Formal sign comprehension evaluation
- [ ] Human-participant usability evaluation
- [ ] Real-world conversational validation

## Limitations and Responsible AI

VOVI is an ongoing research prototype and is not intended to replace professional sign language interpreters.

The current system has several important limitations:

- Sign recognition is restricted to isolated signs within the supported vocabularies.
- Retrieval-based sign production does not provide unrestricted grammatical translation.
- KSL recognition remains substantially less accurate than ASL recognition under the evaluated conditions.
- Sign comprehension and conversational usability have not yet been established through formal human-participant studies.
- Several robustness experiments rely on synthetic noise, overlap, and viewpoint perturbations.
- Full wearable hardware performance has not yet been independently validated.

Future human-participant evaluations will be conducted subject to appropriate ethical review and approval.

## Project Evolution

### VOVI 1.0 — Multimodal Speech Visualization

The initial project investigated visual representations of speech style, emotional information, and sound direction through an embedded wearable prototype.

[Explore VOVI 1.0](https://github.com/mnjoo-real/VOVI-1.0)

### VOVI 2.0 — Bidirectional Multimodal Communication

The current project extends speech visualization toward bidirectional communication through sign recognition, sign production, speaker-aware processing, and role-specific wearable interfaces.

The broader research objective is to investigate how multimodal AI can support accessible communication while preserving the linguistic and social context of human interaction.

## Research Team

**Minjoo Lee (이민주)**  
First Author · Research and Engineering Lead

**Jaewon Lee (이재원)**  
Second Author · Research and Development

## Contact

Minjoo Lee

- [GitHub](https://github.com/mnjoo-real)
- [Research and Engineering Portfolio](https://mnjoo-real-portfolio.vercel.app/)
