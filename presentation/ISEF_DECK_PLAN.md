# VOVI — ISEF 선발전 발표 자료 설계서 (실제 구현 기준)

2026-11-24 작성. 기획서(20장 구성)를 **지금 저장소의 코드·데이터·측정 결과**에 맞춰 고친 버전.
**발표 제한 10분 → 최종 발표 구성과 스크립트는 4장 (13장).** 3장의 20장 설계는 상세 자료.
팀명 VoVi. 두 안경 실물은 아직 없음 → 사진 자리는 CAD 렌더·노트북 화면 녹화로 대체.

각 슬라이드: 화면에 넣을 글 / 시각 자료(있는 파일 경로 또는 PLACEHOLDER) / 상태 태그 / 발표 스크립트.

상태 태그 (슬라이드 오른쪽 아래 작은 칩으로 표시 권장, 심사위원이 구현 범위를 바로 알게)

| 태그 | 뜻 |
|---|---|
| `BUILT · MEASURED` | 코드가 있고 정량 결과가 있다 |
| `BUILT` | 코드가 있고 동작은 확인했지만 정량 평가는 없다 |
| `BUILT · NOT ON HARDWARE` | 코드·펌웨어는 있지만 실제 부품으로는 아직 안 돌려 봤다 (에뮬레이터·컴파일까지만) |
| `DESIGNED` | CAD·설계 문서만 있다 |
| `PLANNED` | 계획만 있다 |
| `HYPOTHESIS` | 사용자 실험으로 검증해야 하는 주장 |

---

## 0. 기획서에서 반드시 고쳐야 할 사실 (발표 전 필독)

| # | 기획서 표현 | 실제 구현 | 슬라이드에서 쓸 표현 |
|---|---|---|---|
| 1 | Sign Language **Translation (SLT)**, Sign → Text 번역 모델 | **고립 수어 단어 인식 (ISLR)**. 수어 한 단어씩 분할해 분류 (`vovi_recog/train.py`, `live.py`). 문장 번역·연속 수어 인식(CSLR) 없음 | "Sign → Text: isolated sign recognition (word level)". 청인용 안경에 **인식된 단어열**이 뜬다 |
| 2 | SLP = Motion **Generation** | **사전 기반 검색·연결**: 한국어 형태소 분석/영어 규칙 → 글로스 → 수어 클립(키포인트) 검색 → 전환 보간 재생 + 규칙 기반 문법 비수지 표지·강도·입모양 덧씌움 (`sign/gloss.py`, `grammar.py`, `player.py`, `intensity.py`, `mouthing.py`). 생성형 모델 아님 | "Retrieval-based sign production with rule-based grammatical overlays" |
| 3 | 수어 아바타가 **농인 안경에서 투명하게** 상대 위에 겹쳐 보임 | 11/28 시연은 **렌즈 없는 1.69" LCD를 눈 앞 12 cm** (불투명, 오른쪽 눈 시야 약 13°를 가림). 투명 표시(`--display transparent`, 검정 = 투명)는 소프트웨어만 있고, 1.5 m 가상 화면을 만드는 광학 모듈(하프 미러 + f75 렌즈)은 **설계만**, 렌즈 미구매 | "현재 시제품: near-eye LCD (12 cm). 다음 단계: see-through optical module (designed)" |
| 4 | **Phantom sensation**으로 360° 방향, 선형 보간 공식 | 실제 하드웨어 결정은 **모터 2개 (다리마다 1개)**. 코드는 **에너지 모델** (√ 법칙, Israr & Poupyrev 2011)로 좌·우 세기 비율을 연속으로 바꾼다. 머리 양옆(약 15 cm, 다른 부위) 사이에서 팬텀은 기대하기 어렵다고 설계서 스스로 적어 둠. 앞/뒤는 같은 비율이라 **뒤쪽은 두 번 톡톡**으로 구분. 4모터(다리마다 2개, 다리 위 팬텀) 방식은 코드 옵션(`--haptics-motors 4`)으로만 존재. **실제 모터·사람 실험 0건** | 선형 공식 대신 실제 공식 사용 (슬라이드 09). "phantom along the temple = hypothesis to test (E1)" |
| 5 | 마이크 배열 **TDOA / GCC-PHAT** 방향 추정 | **SRP-PHAT** (6개 마이크 쌍의 GCC-PHAT를 1° 간격 후보 방향마다 합산, `glasses_mic.py`) 코드 있음. **에뮬레이터(합성 잡음)로만 확인**, 마이크 4개 하드웨어 미조립. 실제로 동작하는 방향 입력은 **카메라 속 말하는 얼굴의 위치** (FaceMesh 입 움직임, `vision.py`) → 카메라 화각 안(±39°)만 | 둘을 구분해서 표시 |
| 6 | Latency 45.06 s → 1.48 s, RTF 0.033 | 이 저장소에 원자료 없음 (이전 코드페어 VOVI 1.0 측정). 이 저장소의 측정: **E4 실제 마이크 26발화** 자막 지연 중앙값 0.39 s, 수어 시작 0.55 s | 이전 값은 "VOVI 1.0 (previous system)"으로만 표기 |
| 7 | 감정 인식 (Emotion / SER) | 감정 분류 모델 **없음**. 구현된 것은 **운율(소리 크기·음높이·늘임) → 단어별 강조 → 수어 크기·속도** (`prosody.py`, `intensity.py`) 와 임시 각성도 규칙 → 진동 패턴 (`haptics.arousal_from`) | "Prosody → sign intensity" (감정 아님) |
| 8 | 지문자 Fallback | 코드 구현됨, **기본값 꺼짐** (`gloss.py fingerspell=False`), 자모 클립 녹화 2개뿐 → 지금은 사전에 없는 단어 = **글자 카드** | `BUILT, DISABLED` |
| 9 | 청인용 안경 카메라 = XIAO Sense (논문 그림 1) | 11/28: **ESP32-CAM (OV2640)**, 준비 안 되면 **노트북 웹캠** (`--hearing-cam local`) | 시연 당일 실제 구성으로 |
| 10 | 안경에서 처리 | **모든 AI 연산은 GPU 없는 노트북 1대 (Intel i7-7820HQ, 오프라인)**. 안경 ESP32-S3는 JPEG 표시·카메라 전송·모터 PWM·마이크 전송만 | 슬라이드 10·18에 명시 |
| 11 | "VOVI가 처음" | 논문 2.6절의 비교표(표 1)는 "확인한 문헌·제품에서 찾지 못함" 수준 | "To our knowledge, among the systems we reviewed…" |

---

## 1. 구현 상태 한눈에 (근거 파일)

| 영역 | 기능 | 상태 | 근거 |
|---|---|---|---|
| 청인 → 농인 | STT 한국어 SenseVoice / 영어 Whisper small.en (CPU int8) | BUILT · MEASURED | `vovi_hud/audio.py`, `results/stt/`, 논문 E1·E2 |
| | 겹친 발화: 겹칠 때만 분리 (pyannote 감지 + Conv-TasNet) | BUILT · MEASURED (오프라인 벤치마크) | `vovi_eval/overlap.py`, `results/overlap/ovl_v1` |
| | 목소리 화자 인식 CAM++ | BUILT · MEASURED | `vovi_hud/speaker.py`, `results/speaker/spk_v1` |
| | 한국어 → KSL 글로스 (kiwipiepy), 영어 → ASL (규칙: 시간어 앞, 의문사 끝, 관사·be 생략) | BUILT | `sign/gloss.py`, `gloss_en.py`, `grammar*.py` |
| | 수어 사전: KSL 6,174 클립 (AI-Hub 3,022 + 공유마당 3,152), ASL 2,710 클립 (ASL Citizen) | BUILT | 논문 표 3, `data/signs/`, `data/signs_asl/` |
| | 문장 문법 비수지 표지 (KSL 8유형, ASL 6유형) | BUILT (농인 검토 없음) | `sign/grammar.py`, `grammar_en.py`, `results/svg/nmm_gallery.html` (22상태) |
| | 강도: 정도 부사 + 목소리 운율 → 수어 크기·길이 | BUILT · 단위 테스트 | `sign/intensity.py`, `prosody.py`, 논문 그림 5 |
| | 입모양 4종 (열림/둥긂/펴짐/닫힘) | BUILT | `sign/mouthing.py` |
| | 자체 SVG 렌더러, 채널별 단순화 단계, 복잡도 측정(primitives, ink) | BUILT | `sign/svgrender.py` (`Style`, `PRESETS`) |
| | 동작 증강: 궤적 점선 / 깊이(손 확대) / 임팩트 / 동작 과장 | BUILT (효과 검증 없음) | `svgrender.py` 398–430행 |
| | 네온 색 모드 (투명 디스플레이용) | 작업 중 (커밋 안 됨) | `svgrender.py` 작업 트리 변경분 |
| 농인 → 청인 | ASL ISLR 500단어 Transformer (live 기본값) | BUILT · MEASURED | `models/recog/summary.csv`, 논문 E8–E10 |
| | KSL ISLR 2,771단어 (AI-Hub 16명 학습, 공유마당 수어자 test) | BUILT · MEASURED | `models/recog/summary_ksl.csv`, `models/recog/ksl/metrics.json` |
| | 실시간 분할 (손 올림 → 0.5 s 멈추면 끝) | BUILT · MEASURED (시뮬레이션) | `vovi_recog/live.py` |
| 공간·사회 정보 | 카메라 화자 방향 (FaceMesh 입 움직임 + 화면 속 위치) | BUILT | `vovi_hud/vision.py`, `app.py` 화살표 |
| | 마이크 4개 SRP-PHAT 360° 방향 | BUILT · NOT ON HARDWARE | `vovi_hud/glasses_mic.py` (에뮬레이터) |
| | 방향 → 진동 2모터 (에너지 모델, 뒤쪽 두 번 톡톡) | BUILT · NOT ON HARDWARE | `vovi_hud/haptics.py`, `tests/test_haptics.py`, 펌웨어 컴파일 |
| | 각성도 → 진동 패턴 | BUILT (임시 규칙) | `haptics.arousal_from` |
| 하드웨어 | 두 안경 (3M 1611 + 1.69" LCD 12 cm + ESP32-S3 Super Mini, ROLE 0/1) | DESIGNED → 11/25–27 조립 | `hardware/glasses/FINAL_DESIGN.md` 9장, 판 K/M2 |
| | ESP32-CAM 카메라 포드 | DESIGNED | `cad/cam_esp32.scad`, 판 F |
| | 노트북 ↔ 안경 Wi-Fi (JPEG 화면, 최신 프레임만, 응답 후 다음 프레임) | BUILT (에뮬레이터 2대 동시 확인) | `vovi_hud/glasses_link.py` |
| | 광학 모듈 (하프 미러, 1.5 m 가상 화면) | DESIGNED (렌즈 미구매) | `cad/preview_*`, `drawings/glasses_top_lightpath.png` |
| 평가 | 사용자 이해도·사용성·진동 인지 실험 | PLANNED (IRB 필요) | `hardware/haptics/README.md` 8장 E1–E4 |
| | 지문자 fallback | BUILT, 꺼짐 | `sign/FINGERSPELLING.md` |

---

## 2. 디자인 시스템

### 2.1 색 (기획서 팔레트 유지 + 의미 고정)
| 역할 | HEX | 쓰는 곳 |
|---|---|---|
| 배경 | `#10141C` / 카드 `#111820` | 전체 |
| 본문 | `#FFFFFF` / 보조 `#B0BCCA` | |
| **VOVI 제안·수어 출력** | `#53E4C5` (mint) | 제안 방법, 아바타 테두리, 현재 파트 |
| 데이터·음성·모델·공간 | `#5089D6` (blue) | STT, 모델 블록, 마이크 |
| 동작 궤적 | `#62A3FF` | 궤적 점선 |
| 한계·문제 | `#D97757` (orange) | 단절, 한계, 실패 조건 |
| 기존 기술·비교군 | `#434B55` (gray) | 비교 대상, 경계선 |
| **상태 칩** | BUILT·MEASURED = mint 채움 / BUILT = mint 테두리 / NOT ON HARDWARE·DESIGNED = blue 테두리 / PLANNED·HYPOTHESIS = orange 점선 테두리 | 모든 기술 슬라이드 |

**주의: 아바타 색이 두 가지로 갈린다.** 렌더러의 실제 색은 흰 선 + 파란 강조 `#4a90e2` (기존 그림), 작업 중인 네온 모드는 초록 `#39ff14`·청록 `#00f0ff`·자홍 `#ff2bd6`.
기획서의 `#53FFD2` / `#458FFF`는 코드에 없다. → **발표에서는 렌더러가 실제로 출력한 색 그대로** 쓰고(실물과 같아야 함), 슬라이드 장식 색만 기획서 팔레트를 쓴다.
네온 모드 색을 기획서 색으로 바꾸고 싶으면 `svgrender.py`의 `NEON` 한 줄만 바꾸면 된다 (밝은 배경 가독성 시험 후).

### 2.2 글꼴 · 크기
영문 Inter, 국문 Pretendard. Cover 88 pt / Section 64 pt / Headline 36 pt / Body 22 pt / Label 16 pt / Caption 12 pt.

### 2.3 레이아웃 그리드
16:9 (1920×1080). 여백 좌우 120 px, 상단 내비게이션 바 높이 56 px, 12열 그리드(열 간격 24 px).
상단 바: `TWO-WAY / MULTIMODAL / LIVE / SIGN LANGUAGE TRANSLATOR / GLASSES` 14 pt, 현재 파트만 mint, 나머지 `#434B55`. 오른쪽 끝에 슬라이드 번호.
하단 왼쪽: 출처·캡션 12 pt. 하단 오른쪽: 상태 칩.

### 2.4 기존 그림 재사용 규칙
`paper/figures/*.png`는 **흰 배경**이다. 다크 슬라이드에 그대로 붙이지 말고
(a) 모서리 둥근 흰 카드(`#F4F6F8`) 안에 넣어 "실험 결과 패널"로 쓰거나 (기획서: 결과 슬라이드는 가독성 우선),
(b) `paper/make_figures.py`에 다크 테마 옵션을 추가해 다시 그린다 (발표 전 작업 P3).
아바타 그림(`fig3_sentences.png`, `results/svg/*.svg`)은 이미 어두운 카드라 그대로 맞는다.

---

## 3. 슬라이드별 설계 (20장)

표기: **[ON SLIDE]** = 슬라이드에 들어갈 글 그대로 / **[VISUAL]** / **[STATUS]** / **[SCRIPT]** = 발표자가 말할 것 / **[NOTE]** = 발표자만 아는 주의점.

---

### PART 1 · INTRO

#### SLIDE 01 — Cover
**[ON SLIDE]**
- `VOVI` (96 pt)
- `Two-way Multimodal Live Sign Language Translator Glasses`
- `Beyond captions. Toward conversation.` (mint)
- 하단 12 pt: `Team VoVi · Korea Code Fair → ISEF Selection`

**[VISUAL]**
- 오른쪽 60%: [PLACEHOLDER: 두 안경(농인용 ROLE 0 / 청인용 ROLE 1) 실물 사진, 어두운 배경, LCD 켜진 상태 — 11/27 조립 후 촬영]
- 사진이 없을 때 대체: `hardware/glasses/cad/preview_demo1128_deaf.png` + `preview_demo1128_hearing.png` (CAD 렌더, 캡션 "CAD render")
- LCD 화면 안: 에뮬레이터 화면 캡처 (`--display glasses --glasses-res 240`) — 실제 안경에 가는 그 이미지
- [PLACEHOLDER: VOVI 워드마크]

**[SCRIPT]** (15초)
안녕하십니까. 저희는 농인과 청인이 각자의 언어로 대화할 수 있게 돕는 안경, VOVI를 소개하겠습니다. 발표는 제목의 단어 하나하나 — Two-way, Multimodal, Live, Sign Language Translator, Glasses — 가 왜 필요한지 순서대로 설명하겠습니다.

**[NOTE]** 실물 사진과 CAD 렌더를 섞으면 반드시 "CAD render" 캡션.

---

#### SLIDE 02 — Problem Definition
**[ON SLIDE]**
- Headline: `Hearing the words ≠ Understanding the message`
- 다이어그램: `Speech` → `STT / Captions` → ┆(orange 점선 벽)┆ → `Deaf Signer`
- 아래 3줄 (20 pt)
  - `Captions turn speech into written Korean / English.`
  - `KSL and ASL are independent languages with their own grammar.`
  - `For sign-first Deaf users, captions are a second language.`
- 하단 강조 (mint, 40 pt): `Transcription ≠ Translation`

**[VISUAL]**
- 왼쪽: 음성 파형 아이콘 (새로 그림, blue)
- 가운데: [PLACEHOLDER: 실제 자막 화면 — 우리 HUD 자막 캡처 사용 가능: `--no-mic` 모드 SPACE 테스트 문장 화면]
- 근거 칩 (12 pt): `한국수화언어법 (2016) §3: 한국수어는 농인의 고유한 언어` [6], `국립국어원 『한국수어 문법』 (2021)` [15]

**[SCRIPT]** (40초)
자막 안경과 음성 인식은 이미 많이 나와 있습니다. 하지만 자막은 음성을 **글로 옮긴 것**이지 **수어로 번역한 것**이 아닙니다. 한국수어는 한국어를 손으로 옮긴 것이 아니라 고유한 어휘와 문법을 가진 언어이고, 2016년 한국수화언어법도 이를 농인의 고유 언어로 규정합니다. 그래서 수어를 제1언어로 쓰는 농인에게 한국어 자막은 제2언어로 읽는 정보가 됩니다.

**[NOTE]** "모든 농인이 글을 못 읽는다"고 말하지 않는다. 수치(문해율 등)를 쓰려면 [PLACEHOLDER: 출처 있는 통계]. 없으면 수치 없이.

---

#### SLIDE 03 — Communication Asymmetry
**[ON SLIDE]**
- Headline: `Communication should not be one-sided.`
- 왼쪽 청인 아이콘, 오른쪽 농인 아이콘
  - 위 화살표 (blue 실선, →): `Speech → Captions` 라벨 `exists today`
  - 아래 화살표 (orange 점선, ←, 가운데 ✕): `Sign → ? ` 라벨 `missing reverse channel`
- 하단: `Understanding others is only half of communication.`

**[VISUAL]** 새로 그림 (SVG). 기존 자막 안경은 "청인 → 농인" 한 방향만 다룬다는 근거로 논문 표 1의 첫 열 요약 (자막 안경 [23, 25]: 농인 → 청인 "–").

**[SCRIPT]** (30초)
더 근본적인 문제는 방향입니다. 자막 안경은 농인이 **듣게** 해 주지만, 농인이 수어로 답했을 때 청인은 그것을 이해할 수 없습니다. 저희가 조사한 자막 안경 제품들은 이 반대 방향을 다루지 않았습니다. 그래서 저희는 두 사람이 각자의 언어를 그대로 쓰면서 대화하는 시스템을 목표로 했습니다.

---

### PART 2 · TWO-WAY?

#### SLIDE 04 — Bidirectional System Overview
**[ON SLIDE]**
- Headline: `Two users. Two languages. One conversation.`
- 위 파이프라인 (blue, 왼→오): `Hearing speaker's voice → STT (SenseVoice / Whisper) → Gloss conversion (rules + Kiwi) → Sign retrieval + grammar overlay → Deaf user's glasses`
- 아래 파이프라인 (mint, 오→왼): `Deaf user's signing → Hearing glasses camera → MediaPipe Holistic → Isolated sign recognition (Transformer) → Words on hearing user's glasses`
- 가운데 상자 (gray): `Laptop (CPU only, offline) — all AI runs here`

**[VISUAL]**
- 양 끝: [PLACEHOLDER: 두 안경 실물 사진] / 대체 `preview_demo1128_deaf.png`, `preview_demo1128_hearing.png`
- 다시 그릴 기준: `paper/figures/fig1_pipeline.png` (단, 청인용 카메라를 "XIAO Sense" → "ESP32-CAM / laptop webcam"으로 고쳐서)

**[STATUS]** BUILT (두 방향 모두 노트북 + 에뮬레이터로 동작 확인) · 실제 두 안경 연결은 [PLACEHOLDER: 11/27 리허설 결과]

**[SCRIPT]** (45초)
청인과 농인이 각자 VOVI 안경을 씁니다. 청인의 말은 음성 인식 후 수어 글로스로 바뀌고, 수어 사전에서 동작을 찾아 문장 문법에 맞는 표정을 덧입혀 농인의 안경에 아바타로 보여 줍니다. 반대로 농인의 수어는 청인 안경의 카메라가 찍고, 인식된 단어가 청인의 안경에 글자로 뜹니다. 안경은 화면과 카메라 역할만 하고, 모든 계산은 GPU 없는 노트북 한 대가 인터넷 없이 처리합니다.

**[NOTE]** "번역"이라는 단어를 쓸 때 아래 방향은 "단어 인식"이라고 정확히 말한다 (Q&A 대비).

---

#### SLIDE 05 — Bidirectional Demonstration
**[ON SLIDE]**
- Headline: `A conversation without a shared language`
- 50:50 분할, 위 라벨 `Hearing user's view` / `Deaf user's view`
- 하단 가운데 대화 자막 바: 예) `청인: "회의실 어디에 있어요?"` ↔ `농인: [수어] 회의실 / 2층`

**[VISUAL]**
- [PLACEHOLDER: 청인용 안경 LCD 화면 녹화 — 상대의 수어 → 인식 단어]
- [PLACEHOLDER: 농인용 안경 LCD 화면 녹화 — 청인의 말 → 자막 + 수어 아바타]
- [PLACEHOLDER: 두 사람이 안경을 쓰고 대화하는 10–15초 영상 (3인칭 시점)]
- 지금 바로 만들 수 있는 대체 자료: 노트북 앱 화면 녹화 (`--display glasses --glasses-res 240` 창 + 청인용 창 `app.py` 614행 "Laptop window for the hearing glasses") — 화면 녹화로 두 창을 나란히

**[SCRIPT]** (20초 + 영상)
실제 대화에서 두 안경이 어떻게 동작하는지 보시겠습니다. (영상) 청인의 질문이 농인의 안경에 수어로, 농인의 수어 답이 청인의 안경에 글자로 나타납니다.

**[NOTE]** 영상 속 수어 단어는 **인식 어휘 안**의 단어로 대본을 짠다 (KSL 2,771 / ASL 500). 대본 선정 시 `models/recog/ksl/confusion.npy`에서 정확도가 높은 단어 우선. 영상이 실패하면 라이브 시연 대신 녹화본.

---

### PART 3 · MULTIMODAL?

#### SLIDE 06 — Beyond Linguistic Information
**[ON SLIDE]**
- Headline: `A conversation is more than words.`
- 2×2 그리드 (각 칸: 질문 / VOVI가 쓰는 신호 / 채널 / 상태 칩)

| | 질문 | VOVI 구현 | 채널 | 상태 |
|---|---|---|---|---|
| Linguistic | What is said? | 자막 + 수어 아바타 + 문법 비수지 표지 | Visual | BUILT · MEASURED |
| Prosody | How is it said? | 목소리 운율 → 단어별 강조 → 수어 크기·길이 · 정도 부사 | Visual (+ Haptic 세기, 임시 규칙) | BUILT |
| Spatial | Where from? | 카메라 속 화자 위치 → 화살표 · 진동 / 마이크 SRP-PHAT | Visual + Haptic | BUILT · NOT ON HARDWARE |
| Social | Who is speaking? | 얼굴 입 움직임 + 목소리 화자 인식(CAM++) · 겹친 발화 분리 | Visual (이름·화자별 자막) | BUILT · MEASURED |

- 하단 한 줄: `Visual channel = language. Haptic channel = space & arousal — so the eyes stay on the signer.`

**[VISUAL]**
- Linguistic: `paper/figures/fig3_sentences.png` 한 줄 크롭
- Prosody: `paper/figures/fig4_intensity.png` (HOT 약화/보통/강조)
- Spatial: 슬라이드 07 다이어그램 축소판
- Social: [PLACEHOLDER: HUD 화면 — 화자 이름 + 방향 화살표 캡처 (`app.py` 464–490행 렌더)]

**[SCRIPT]** (45초)
실제 대화에는 말의 내용뿐 아니라 어떻게 말했는지, 어디서 누가 말하는지가 함께 있습니다. VOVI는 이 정보를 성격에 따라 나눴습니다. 언어 정보는 눈으로 — 자막과 수어 아바타, 문장 문법 표정. 목소리의 강조는 수어 동작의 크기와 길이로 바꿉니다. 수어에서 정도는 별도 단어보다 동작의 크기로 표현되기 때문입니다. 그리고 말하는 사람의 방향은 피부로, 진동으로 전달해 좁은 안경 화면을 언어 정보에 집중시키도록 설계했습니다.

**[NOTE]** "감정 인식"이라고 하지 않는다 (감정 분류 모델 없음). 운율 → 강도만 구현.

---

#### SLIDE 07 — Speaker Localization
**[ON SLIDE]**
- Headline: `Who is speaking — and where?`
- 가운데: 위에서 본 머리 (top-view), 0° 앞 / +90° 오른쪽 / ±180° 뒤 / −90° 왼쪽 (**코드 규약**: 0 = 정면, + = 오른쪽, ±180 = 뒤)
- 화자 3명, 현재 화자만 mint + 음파 점선
- 오른쪽 두 칸 비교

| | Camera (now) | 4-mic array (next) |
|---|---|---|
| 방법 | FaceMesh 입 움직임 → 말하는 얼굴, 화면 속 x 위치 → θ = (x/W − ½)·HFOV | SRP-PHAT: 6쌍 GCC-PHAT를 1° 후보마다 합산 |
| 범위 | 화각 안 (HFOV 78° → ±39°) | 360° (옆·뒤) |
| 배치 | 노트북 카메라 / 안경 카메라 | 다리 앞·귀 꺾임, 앞↔뒤 104 mm, 좌↔우 155 mm, 한 클럭 |
| 상태 | BUILT | BUILT · NOT ON HARDWARE |

**[VISUAL]**
- 마이크 배치: `hardware/glasses/drawings/mic_motor_layout.png` ✅ 있음
- [PLACEHOLDER: 마이크 4개 장착 실물 사진]
- [PLACEHOLDER: 각도별 방향 추정 오차 그래프 — 실제 마이크로 측정 후. 측정 전에는 넣지 않는다]
- 지금 만들 수 있는 것: 에뮬레이터 데모 `python -m vovi_hud.glasses_mic --emulate --angle 60` 출력 (합성 잡음, "simulation" 캡션 필수)

**[SCRIPT]** (45초)
여러 사람이 대화할 때는 지금 누가 말하는지 알아야 대화에 낄 수 있습니다. 현재 VOVI는 카메라로 입이 움직이는 얼굴을 찾고, 그 얼굴이 화면의 어디에 있는지로 방향을 계산합니다. 하지만 카메라는 앞쪽만 봅니다. 옆이나 뒤에서 부르는 사람을 알리기 위해 안경 다리에 마이크 네 개를 두고, 소리가 도착하는 시간 차로 360도 방향을 찾는 SRP-PHAT 알고리즘을 구현했습니다. 이 부분은 아직 시뮬레이션으로만 확인했고, 실제 마이크로 정확도를 측정하는 것이 다음 단계입니다.
그리고 이 방향을 어떻게 전달할지가 다음 문제입니다. 360도를 모두 모터로 표시하려면 모터가 많이 필요합니다.

---

#### SLIDE 08 — Phantom Sensation
**[ON SLIDE]**
- Headline: `Creating a virtual actuator`
- 피부 표면 단순 그림, Motor A (blue 채운 원) — Motor B, 가운데 지각 위치 (mint 점선 원)
- 3케이스: A 강·B 약 → A 쪽 / 같음 → 가운데 / A 약·B 강 → B 쪽
- 하단 근거 (12 pt): `Alles (1970) phantom sensation; Israr & Poupyrev (2011) Tactile Brush energy model`
- 오른쪽 아래 orange 박스: `Depends on spacing, body site and intensity. Not yet shown on the temple → our experiment E1.`

**[VISUAL]** 새로 그림 (SVG). [PLACEHOLDER: 실제 모터 2개를 피부(팔뚝)에 대고 세기 비율을 바꾸는 시험 장면 — 본인 대상 예비 확인만, 데이터로 쓰지 않음]

**[STATUS]** HYPOTHESIS (안경 다리 위)

**[SCRIPT]** (40초)
팬텀 센세이션은 가까운 두 진동을 동시에 주면, 두 모터 사이의 한 점이 진동하는 것처럼 느끼는 현상입니다. 두 세기의 비율을 바꾸면 그 점이 움직입니다. 그래서 모터 두 개로 그 사이의 위치를 연속적으로 표현할 수 있습니다. 다만 이 현상은 모터 간격과 몸의 부위에 따라 달라지고, 저희가 찾은 범위에서는 안경 다리 위치에서 확인한 연구가 없었습니다. 그래서 이것은 저희가 직접 실험해야 할 질문입니다.

**[NOTE]** "안경 다리에서 팬텀 연구가 없다"는 `hardware/haptics/README.md` 1장 기준 — "저희가 찾은 범위에서"를 꼭 붙인다. 이마(HMD)와 뺨 연구는 있다.

---

#### SLIDE 09 — Haptic Direction Encoding
**[ON SLIDE]**
- Headline: `More directions. Fewer actuators.`
- 왼쪽 (gray): `Conventional: one actuator per direction` — 머리 둘레 8개 모터 (예: HapticHead류 [PLACEHOLDER: 검증한 인용])
- 오른쪽 (mint): `VOVI: 2 actuators + intensity panning`
  - 머리 top-view, 왼쪽·오른쪽 다리 모터 (blue 채운 원), 그 사이 지각 방향 (mint 점선)
- 하단 수식 (**코드 그대로**, `vovi_hud/haptics.py weights2`)
  ```
  θ : speaker direction (0° front, +90° right, ±180° back)
  b = (1 + sin θ) / 2
  A_R = A_max · √b        A_L = A_max · √(1 − b)        (A_R² + A_L² = A_max²)
  |θ| > 90° (behind) → double tap (60 ms on · 50 ms off · 60 ms on); front → single 150 ms
  ```
- 예시 표: `0° → R 0.71 / L 0.71` · `30° → R 0.87 / L 0.50` · `90° → R 1.00 / L 0` · `150° → R 0.87 / L 0.50 + double tap`
- 오른쪽 아래 박스 (gray, 작게): `Option (code only): 4 motors, phantom along each temple, β = |θ| / 180°, A_front = A√(1−β), A_back = A√β`
- 하드웨어 줄: `ERM coin motor Ø10 × 2.7 mm · NPN + flyback diode · PWM 20 kHz · duty ≤ 70 % (3 V rated on 4.2 V cell) · auto-off if no command`

**[VISUAL]**
- `hardware/glasses/drawings/mic_motor_layout.png` (모터 위치) ✅
- `hardware/glasses/cad/preview_deaf_haptics.png` ✅
- 시뮬레이터 창 캡처: `python -m vovi_hud.haptics` (위에서 본 머리 + 모터 세기 막대) — 지금 만들 수 있음
- 새 그래프 (만들 수 있음, 측정값 아님 = 설계값): θ −180…180°에 대한 A_R, A_L 곡선 (`weights2` 그대로 그림). 캡션 "commanded intensity (design), not perception"
- [PLACEHOLDER: 방향 인지 정확도·평균 각도 오차 (E2), IRB 후]
- [PLACEHOLDER: 모터 전류 실측 (제품마다 50–90 mA), 2모터 동시 소비 전력]

**[STATUS]** BUILT · NOT ON HARDWARE (단위 테스트 `tests/test_haptics.py` ✅, 펌웨어 컴파일 ✅, 실제 모터 ✗, 사람 실험 ✗)

**[SCRIPT]** (60초)
VOVI의 현재 하드웨어는 양쪽 안경 다리에 진동 모터를 하나씩, 총 두 개만 씁니다. 화자 방향 세타를 사인값으로 좌우 비율로 바꾸고, 두 세기의 제곱 합이 일정하도록 루트를 씌웁니다. 이것이 촉각 연구에서 쓰는 에너지 모델이고, 방향이 바뀌어도 전체 세기는 같게 느껴지도록 하기 위한 것입니다. 정면이면 양쪽이 같은 세기, 오른쪽 30도면 오른쪽이 더 세게, 오른쪽 90도면 오른쪽만 울립니다.
모터가 두 개라 앞과 뒤는 같은 비율이 됩니다. 그래서 뒤에서 새 사람이 말하면 두 번 톡톡 치는 리듬으로 구분합니다. 모터 네 개로 각 다리 위에서 팬텀 위치를 만드는 방식도 코드로 구현해 두었고, 어떤 방식이 실제로 더 정확한지는 사람 실험으로 비교할 계획입니다.

**[NOTE]**
- 기획서의 선형 공식(A_i = A_max(1−r))은 쓰지 않는다 — 코드와 다르다.
- "360도를 정확히 전달한다"고 말하지 않는다. 2모터는 좌우 연속 + 앞/뒤 2구분.
- 머리 양옆 사이 "팬텀"이 생긴다고 말하지 않는다 (설계서: 기대하기 어려움). "좌우 세기 비율로 읽히는지 실험으로 확인".
- 기여 문장: "팬텀/에너지 모델 자체는 기존 연구. 기여는 화자 방향 추정 결과와 결합해, 모터 수·핀 수 제약이 있는 안경에 맞게 인코딩한 설계."

---

### PART 4 · LIVE?

#### SLIDE 10 — Real-Time Processing Architecture
**[ON SLIDE]**
- Headline: `Translation at the speed of conversation.`
- 세 열 (장치별) × 두 줄 (파이프라인)

| | Deaf glasses (ESP32-S3) | Laptop (i7-7820HQ CPU, offline) | Hearing glasses (ESP32-S3 + ESP32-CAM) |
|---|---|---|---|
| **A. Speech → Sign** | ← JPEG frame (Wi-Fi TCP) 표시 · ← `VH` 진동 명령 → PWM · → 마이크 4ch 스트림 (`VA`) | mic 16 kHz → energy VAD (30 ms, 700 ms 침묵에서 끝) → STT → gloss → sign clips + NMM → SVG render (resvg) → JPEG | – |
| **B. Sign → Text** | – | MediaPipe Holistic 15 fps → segment (hand raised, 0.5 s rest ends) → Transformer (ONNX) → word | → camera JPEG stream · ← text frame |

- 아래 띠: `streamed`: 오디오·카메라 프레임·화면 / `after segment end`: STT (발화 끝), 수어 인식 (수어 끝)
- 오른쪽 작은 박스: `Backpressure: next frame only after ACK, always the latest frame → delay never accumulates; only fps drops.`

**[VISUAL]** 새로 그림 (위 표를 블록 다이어그램으로). 근거: 논문 3.2절, `glasses_link.py`, `audio.py`, `live.py`.
[PLACEHOLDER: 노트북 시뮬레이터 화면 녹화 — 음성·수어가 동시에 처리되는 모습]

**[STATUS]** BUILT

**[SCRIPT]** (50초)
실시간 대화를 위해 무거운 계산은 노트북에서, 안경은 화면 표시와 카메라·마이크 전송만 하도록 나눴습니다. 노트북은 GPU 없이 인터넷 없이 동작합니다. 말은 침묵이 0.7초 이어지면 한 발화가 끝난 것으로 보고 인식하고, 수어는 손을 내린 뒤 0.5초가 지나면 한 단어가 끝난 것으로 보고 분류합니다. 무선 전송은 안경이 받았다는 응답을 보내야 다음 프레임을 보내고 항상 가장 최신 프레임을 고르기 때문에, 무선이 느려져도 지연이 쌓이지 않고 화면 프레임 수만 줄어듭니다.

**[NOTE]** "스트리밍 번역"이라고 하지 않는다 — STT와 인식은 구간 단위. 말하는 중 중간 자막(`--partials`)은 옵션.

---

#### SLIDE 11 — Latency Evaluation
**[ON SLIDE]**
- Headline: `Measuring real-time performance`
- 큰 숫자 4개 (mint, 이 저장소에서 측정한 것만)

| 숫자 | 뜻 | 조건 |
|---|---|---|
| **0.39 s** | speech end → caption (median, range 0.19–0.77) | E4, 실제 마이크 26발화, SenseVoice, i7-7820HQ |
| **0.55 s** | speech end → first sign (median, n = 24) | 같음 (대기열 대기 2건 2.10 s · 9.74 s 별도 표기) |
| **6 ms** | sign classification per sign | ASL 500단어 ONNX, CPU |
| **8.6 ms** | sign rendering per frame (cartoon preset) | README 측정 |

- 회색 작은 박스: `VOVI 1.0 (previous system, Code Fair): 45.06 s audio → 1.48 s backend (RTF 0.033)` + `different pipeline, not comparable`
- orange 점선 박스 `Not yet measured`: `Wi-Fi frame latency (laptop → glasses LCD) · sign → text end-to-end on glasses camera · glasses fps · direction update latency`

**[VISUAL]** `paper/figures/fig9_latency.png` ✅ (흰 카드에 넣어 사용)
[PLACEHOLDER: 단계별 stacked bar — VAD 끝 대기 / STT / gloss / 렌더·전송 / 표시. 현재 로그(`logs/latency_*.csv`)에는 `stt_s`, `speech_end_to_text_s`, `speech_end_to_sign_s`만 있음 → 단계별 타이머 추가 필요 (P2)]
[PLACEHOLDER: 두 안경 실측 end-to-end (11/27 리허설), 평균·중앙값·P95, 반복 횟수, 하드웨어 사양]

**[SCRIPT]** (45초)
실제 마이크로 말한 26개 발화에서, 말이 끝난 뒤 자막이 뜨기까지 중앙값 0.39초, 수어 아바타가 시작하기까지 0.55초였습니다. 수어 단어 하나를 분류하는 데는 6밀리초가 걸립니다. 다만 안경까지의 무선 전송 지연과 수어에서 글자까지의 전체 지연은 아직 측정하지 않았고, 두 안경을 연결한 상태에서 측정할 예정입니다.

**[NOTE]**
- 11/24 노트북 로그(`logs/latency_20261124_133344.csv`, 약 22분 실제 대화 197발화)는 중앙값 자막 0.83 s (P95 2.11), 수어 시작 1.86 s (P95 4.46), RTF 0.13. **STT 엔진·조건이 로그에 기록되지 않았고 같은 시각의 두 번째 로그(133415)가 겹쳐 있어** 발표 수치로 쓰기 전에 조건을 확인할 것. 쓰려면 "field log, uncontrolled" 캡션.
- 수어 시작이 자막보다 늦은 이유 (이전 문장 수어 재생 대기열)는 Q&A에서 설명.

---

### PART 5 · SIGN LANGUAGE TRANSLATOR?

#### SLIDE 12 — Two Complementary Pipelines
**[ON SLIDE]**
- Headline: `Two complementary pipelines — recognition and production`
- 위 (mint, ← 방향): `Sign Recognition (ISLR)`: `Sign video → MediaPipe Holistic (body 19 pts + 2 hands) → shoulder-normalised features → 4-layer Transformer encoder (d=256, 64 frames) → masked mean pool → gloss`
- 아래 (blue, → 방향): `Sign Production (retrieval-based)`: `Text → morpheme / rule analysis → gloss + sentence type → dictionary clip retrieval → transition interpolation → grammatical NMM + intensity + mouthing overlay → SVG avatar`
- 정의 각주 (12 pt): `ISLR = isolated (word-level) recognition. CSLR (continuous) and SLT (sentence translation) are future work.`

**[VISUAL]** 새로 그림 (두 줄 블록). 모델 상세: `vovi_recog/train.py` 1–30행 docstring 그대로 근거.

**[STATUS]** BUILT · MEASURED (ISLR) / BUILT (SLP)

**[SCRIPT]** (45초)
양방향을 위해 서로 반대 방향의 두 시스템을 만들었습니다. 수어 → 글자 쪽은 수어 영상에서 몸과 양손의 키포인트를 뽑아 어깨 기준으로 정규화하고, 트랜스포머로 수어 단어를 분류하는 고립 수어 인식입니다. 문장 단위 번역은 아직 아닙니다. 글자 → 수어 쪽은 생성 모델이 아니라, 문장을 분석해 수어 단어 순서로 바꾸고, 사전에서 실제 수어자의 동작을 찾아 이어 붙인 뒤, 문장의 문법에 맞는 표정을 덧입히는 방식입니다. 실제 사람의 동작을 쓰기 때문에 손 모양이 틀어질 위험이 적다는 장점이 있습니다.

---

#### SLIDE 13 — Dataset & Feature Extraction
**[ON SLIDE]**
- Headline: `From human motion to structured data`
- 위 가로 흐름: `Original sign video → MediaPipe / OpenPose keypoints → shoulder-normalised motion sequence (+ face blendshape deltas) → VOVI avatar`
- 아래 표

| Dataset | Language | Source size | Used by VOVI | Purpose | License |
|---|---|---|---|---|---|
| ASL Citizen (Desai et al., NeurIPS 2023 D&B) | ASL | 83,399 videos · 2,731 signs · 52 signers | dictionary 2,710 clips · recognition 100–2,731 signs (official signer-independent split) | production + recognition | research only, no redistribution |
| AI-Hub 수어 영상 (NIA) | KSL | 3,000 words · 2,000 sentences · 5 views | dictionary 3,022 clips (word 2,771 + sentence 251) · recognition train 16 signers, 238,181 clips (all views, augmented packs) | production + recognition | AI-Hub terms |
| 공유마당 일상생활·전문용어 수어 (한국저작권위원회 2022) | KSL | 3,701 + 2,162 videos | dictionary 3,152 clips (words not in AI-Hub) · recognition val 409 / test 420 (unseen signer & tracker) | production + recognition test | CC BY |
| 국립국어원 『한국수어 문법』 (2021), Lifeprint ASL grammar, Gallaudet Dictionary | KSL / ASL | – | sentence-type NMM rules | grammar templates | citation |

**[VISUAL]**
- 왼쪽: [PLACEHOLDER: 공유마당 원본 프레임 1장 (CC BY, 출처 표기)] — ASL Citizen·AI-Hub 원본 영상 프레임은 **재배포 금지 조건** 확인 전에는 쓰지 않는다
- 가운데: MediaPipe 중첩 이미지 — `app.py` 633행 "What the recogniser sees" 화면 캡처 (본인 수어로 촬영) ← 지금 만들 수 있음
- 오른쪽: 같은 단어의 VOVI 아바타 (`results/svg/` 또는 `v` 키 SVG 저장)

**[SCRIPT]** (45초)
세 가지 공개 데이터를 썼습니다. 미국수어는 마이크로소프트의 ASL Citizen, 한국수어는 AI-Hub 수어 영상과 공유마당의 수어 영상입니다. 영상에서 몸·손·얼굴 키포인트를 뽑아 어깨 중심과 어깨너비로 정규화해 저장하고, 이것을 아바타 사전과 인식 모델 학습에 함께 씁니다. 한국수어 인식은 AI-Hub 수어자로 학습하고, 모델이 한 번도 보지 못한 공유마당 수어자로 시험했습니다. 한국수어와 미국수어는 다른 언어이므로 어순 규칙, 문법 표정, 입모양 규칙을 언어별로 따로 둡니다.

**[NOTE]** "AI-Hub 238,181 클립"은 증강·다중 시점 포함 학습 팩 크기 (`models/recog/ksl/metrics.json`). 원 데이터 규모와 혼동하지 말 것.

---

#### SLIDE 14 — Minimal Sign Representation
**[ON SLIDE]**
- Headline: `How much visual information does sign language need?`
- Core: `Preserve linguistic information, not visual realism.`
- 3분할: `Human signer` | `Conventional 3D avatar` | `VOVI minimal (mint 테두리)`
- 아래 보존 요소 줄: `Handshape · Movement · Location · Palm orientation · Non-manual markers`
  - 각 요소 밑에 VOVI 구현 한 줄 (12 pt): `finger fan (hand level 2)` · `dashed trail` · `halo → readable in front of face` · `filled palm = palm toward viewer` · `semantic face, head ×1.45`
- 하단 RQ (orange 테두리, HYPOTHESIS 칩): `At equal visual complexity, does linguistically-selective simplification preserve comprehension better than uniform simplification?`
- 측정 가능한 것 (mint 작은 글씨): `Renderer logs complexity per frame: primitives drawn, ink ratio → conditions can be matched in complexity.`

**[VISUAL]**
- 왼쪽: [PLACEHOLDER: 같은 수어를 하는 실제 수어자 프레임 — 공유마당(CC BY)에서 같은 단어 선택]
- 가운데: [PLACEHOLDER: 기존 3D 아바타의 같은 단어 — 모델명 명시. 후보: 공개 데모 영상의 프레임 사용 시 출처·허락 확인. 구할 수 없으면 이 칸을 빼고 2분할 + "3D avatar comparison: planned"]
- 오른쪽: VOVI 같은 단어 SVG (지금 만들 수 있음)
- 보조: 채널 단계 비교 그림 — `Style(hand 0–3, body 0–2, face 0–1)` 조합을 같은 프레임으로 렌더 (P4, 지금 만들 수 있음)

**[STATUS]** BUILT (렌더러·복잡도 측정) / HYPOTHESIS (이해도)

**[SCRIPT]** (60초)
안경처럼 작고 좁은 화면에 사실적인 3D 아바타가 꼭 최선은 아니라고 봤습니다. 선행 연구에서 농인은 수어를 볼 때 시선의 80% 이상을 얼굴에 두고, 27개의 움직이는 점만으로도 수어 소통이 가능했으며, 실사냐 단순화냐는 판독에 영향이 없었다는 결과가 있습니다. 그래서 저희는 수어의 의미를 만드는 요소 — 손 모양, 움직임, 위치, 손바닥 방향, 비수지 표현 — 만 남기고 나머지를 덜어낸 선화 아바타를 만들었습니다. 예를 들어 손바닥이 보는 사람을 향하면 손을 채우고, 손이 얼굴 앞을 지나도 위치가 읽히도록 손 둘레에 어두운 띠를 둡니다. 렌더러는 매 프레임 그린 도형 수와 잉크 비율을 기록하기 때문에, 같은 복잡도에서 '언어적으로 골라서 줄인 표현'과 '균일하게 줄인 표현'을 비교하는 실험을 설계할 수 있습니다. 이해도는 아직 사용자 실험 전이라 가설입니다.

**[NOTE]** 근거 문헌: Emmorey et al. 2009 [11], Muir & Richardson 2005 [12], Tartter & Knowlton 1981 [14], Adamo-Villani et al. 2016 (README 표; 논문 참고문헌에 아직 없음 → [PLACEHOLDER: 정확한 서지 확인]).

---

#### SLIDE 15 — Non-Manual Markers
**[ON SLIDE]**
- Headline: `Sign language is not only about hands.`
- Core: `Non-manual markers carry grammar.`
- 2×4 그리드 (gallery에서 선택, 각 칸 아래 영어 라벨 + 언어 칩)
  1. `Neutral` (공통) 2. `KSL WH-question — brows up, eyes wide` 3. `KSL yes/no — + chin tuck` 4. `KSL negation — head shake, before the hands by 0.4 s`
  5. `ASL WH-question — brows down, head forward` 6. `ASL negation — head shake from NOT to clause end` 7. `KSL conditional — brows up → 0.35 s pause` 8. `Intensity: puffed cheeks (KSL) / CHA (ASL)`
- 하단 한 줄 (mint): `Same hands, different face → different sentence.`
- 우측 세로 띠: `Rule-based from KSL grammar (NIKL 2021) & ASL grammar (Lifeprint) · not yet reviewed by native Deaf signers`

**[VISUAL]**
- `results/svg/nmm_gallery.html` 22상태 ✅ (KSL 문법 9 + KSL 강도 1 + ASL 문법 6 + ASL 강도 2 + 입모양 4) → 8개 선택해 PNG로 내보내기
- 같은 손 동작 비교: `paper/figures/fig3_sentences.png` (b) ASL 부정문 — NOT 이후 고개 젓기 ✅
- [PLACEHOLDER: 같은 손 동작 + 평서/의문/부정 3가지 표정 나란히 (예: KSL "회의 있다" 평서 vs 판정의문 vs 부정) — `g` 키 켜고 끄며 SVG 저장, 지금 만들 수 있음]
- 표정 설계 근거 그림: `paper/figures/fig2_nmm_channels.png` ✅

**[STATUS]** BUILT (규칙 기반) / 문법 정확성은 농인 검토 필요

**[SCRIPT]** (55초)
수어는 손만의 언어가 아닙니다. 눈썹, 고개, 입 같은 비수지 표현이 의문문, 부정문, 조건문을 표시합니다. 그런데 수어 사전의 동작은 단어의 기본형이라 문장의 문법이 빠져 있습니다. 그래서 VOVI는 들어온 문장의 유형을 형태소 분석으로 판별해, 한국수어 문법서에 따른 표정을 문장 전체에 덧입힙니다. 예를 들어 한국수어의 의문사 의문문은 눈썹을 올리지만, 미국수어는 눈썹을 내립니다. 같은 '의문문'이라도 언어마다 다르게 만듭니다. 또 선행 연구에서 아바타의 의문 표정이 화난 얼굴로 오해된 사례가 있어, 눈썹 내림은 약하게 하고 고개 움직임이 의미를 맡도록 조정했습니다. 이 규칙들은 아직 농인 모어 화자의 검토가 필요합니다.

**[NOTE]** 비수지표현을 구현한 선행 SLP 연구 있음 (Kacorri & Huenerfauth 2014 [7], Huenerfauth et al. 2011 [8]). "최초"라고 하지 않는다. 기여 = 작은 화면에서 구분되도록 과장 배율(`nmm_gain` 1.3) + 언어별 템플릿 + 즉석 음성 문장에 자동 적용.

---

#### SLIDE 16 — Motion-Augmented Sign Rendering
**[ON SLIDE]**
- Headline: `Making invisible motion visible.`
- 왼쪽 문제 4줄 (orange): `No depth` · `Ambiguous path` · `Direction hard to read` · `Single still frame = no motion`
- 가운데 좌우 비교: `Standard 2D` | `Motion-augmented` (같은 동작, 같은 크기·시점)
- 오른쪽 방법 (mint) — **코드 그대로**
  - `Trail`: last 10 palm-centre positions, drawn as a dashed line offset outward, only when the path > 14 px
  - `Depth`: hand scaled up to 1.6× as the wrist comes toward the viewer (pose z)
  - `Impact`: radial burst when a fast hand stops (contact / end of movement)
  - `Amplify`: movement size ×1.3 (cartoon preset)

**[VISUAL]**
- `paper/figures/fig3_sentences.png` (c) KSL 패널에 궤적 점선이 이미 보임 ✅
- [PLACEHOLDER: 같은 수어를 `nmm_plain`(motion off) vs `cartoon`(trail+depth+impact) 프리셋으로 렌더한 반복 GIF 2개 — `t` `d` `i` 키, 지금 만들 수 있음. 깊이 방향 움직임이 중요한 단어(예: ASL GIVE류 / KSL '주다') 선택]
- [PLACEHOLDER: 궤적 유무에 따른 이동 방향 판별 정확도 (사용자 실험, IRB 후)]

**[STATUS]** BUILT / HYPOTHESIS (효과)

**[SCRIPT]** (50초)
평면 화면에서는 손이 앞뒤로 움직이는 것과 손이 지나간 경로가 잘 보이지 않습니다. 정지 화면 한 장에서는 움직임 자체가 사라지기도 합니다. 저희는 만화의 표현 방식에서 착안해, 손바닥 중심의 최근 이동 경로를 점선으로 그리고, 손이 보는 사람 쪽으로 오면 손을 크게 그리고, 빠르게 움직이던 손이 멈추면 짧은 충격 표시를 넣었습니다. 지금은 이 효과가 움직임의 크기를 기준으로 적용되며, 2차원에서 의미가 모호해지는 동작에만 골라서 적용하는 선택적 증강은 다음 단계입니다. 이 효과가 실제로 이해를 돕는지는 사용자 실험으로 검증해야 할 가설입니다.

**[NOTE]** README: "근거 없이 남아 있는 것(실험 조건으로만): 움직임 궤적, 임팩트, 깊이 효과". 기본 `Style`은 trail만 켜져 있고 depth·impact는 `cartoon` 프리셋에서만.

---

### PART 6 · GLASSES?

#### SLIDE 17 — Why Glasses?
**[ON SLIDE]**
- Headline: `Keeping the conversation in sight.`
- 왼쪽 `External display` (gray): 상대 ↔ 휴대폰 사이 시선 이동 점선 여러 개 / `hands busy` / `misses face & hands`
- 오른쪽 `Head-worn display` (mint): 상대와 화면이 같은 방향 / `hands free for signing` / `direction by touch`
- 하단 정직한 줄 (orange 작은 박스): `Current prototype: opaque LCD 12 cm from the right eye (~13° of view). See-through optical module: designed, not built.`
- RQ 칩 (HYPOTHESIS): `Fewer gaze shifts & lower workload — to be tested.`

**[VISUAL]**
- [PLACEHOLDER: 휴대폰 번역 앱을 보느라 상대에게서 시선을 돌린 사진 (연출)]
- [PLACEHOLDER: VOVI 안경을 쓰고 상대를 보는 사진 (11/27)]
- 설계 근거 그림: `hardware/glasses/drawings/glasses_top_lightpath.png` (광학 모듈 광로) ✅, `cad/preview_3m_rail_side_100mm.png` (거리 시험 받침) ✅

**[SCRIPT]** (50초)
수어는 눈으로 하는 언어입니다. 번역을 보려고 휴대폰으로 시선을 돌리면 상대의 표정과 손을 놓치고, 손에 기기를 들면 수어를 하기 어렵습니다. 그래서 상대를 보면서 번역을 볼 수 있는 안경을 택했고, 방향 정보는 진동으로 보내 눈의 부담을 줄였습니다. 솔직히 말씀드리면, 오늘 시제품은 렌즈 없이 LCD를 눈 앞 12센티미터에 둔 형태라 오른쪽 눈의 일부를 가립니다. 화면을 1.5미터 앞에 투명하게 띄우는 광학 모듈은 설계까지 마쳤고, 다음 단계에서 제작합니다. 안경이 실제로 시선 이동과 인지 부담을 줄이는지는 사용자 실험으로 확인할 계획입니다.

---

#### SLIDE 18 — Hardware Architecture
**[ON SLIDE]**
- Headline: `Designed for natural interaction`
- 가운데 큰 사진 + 콜아웃 (11/28 실제 구성 기준)

| 부품 | 농인용 (ROLE 0) | 청인용 (ROLE 1) |
|---|---|---|
| Frame | 3M 1611 safety glasses | 같음 |
| Display | 1.69" LCD (240×280), 12 cm from right eye, one-piece holder (plate M2) | 같음 |
| Controller | ESP32-S3 Super Mini | ESP32-S3 Super Mini |
| Camera | – | ESP32-CAM (OV2640) / fallback: laptop webcam |
| Haptics | 2 ERM coin motors (temples) — if assembled | – |
| Microphones | 4 × INMP441 (temples) — if assembled, else `MICS 0` | – |
| Compute | Laptop (CPU only, offline) for both glasses | ← |

- 아래 블록: `Camera / mics → Wi-Fi → Laptop (STT · gloss · render · recognition · localisation) → Wi-Fi → ESP32-S3 → LCD / motors`

**[VISUAL]**
- [PLACEHOLDER: 두 안경 정면·측면·위 실물 사진]
- 배선: `hardware/glasses/drawings/wiring_deaf.png`, `wiring_hearing.png` ✅
- CAD: `cad/preview_tie_deaf.png`, `preview_tie_hearing.png`, `preview_onepiece_120_iso.png` ✅
- [PLACEHOLDER: 무게 (g), 배터리 사용 시간, 부품비 — 실측. 논문 추정 부품비 3.3–4.5만 원/안경은 이전 구성(XIAO) 기준이라 재계산 필요]

**[STATUS]** DESIGNED → [PLACEHOLDER: 11/27 조립 상태로 갱신]

**[SCRIPT]** (45초)
선발전 시제품은 두 개입니다. 둘 다 시중 보안경 위에 3D 프린팅한 받침으로 1.69인치 LCD를 눈 앞 12센티미터에 고정하고, ESP32-S3 보드가 노트북과 와이파이로 연결됩니다. 청인용에는 상대의 수어를 찍는 카메라가 있고, 농인용에는 방향을 알리는 진동 모터와 마이크 자리가 있습니다. 모든 인공지능 계산은 노트북이 하고, 안경은 보여 주고 찍는 역할만 합니다. 덕분에 안경이 가볍고 싸지만, 노트북이 필요하다는 한계가 있습니다.

**[NOTE]** 모터·마이크가 시연 당일 조립되지 않았으면 표에서 "(next)"로 바꾼다. 안경에서 AI를 돌린다고 말하지 않는다.

---

### PART 7 · EVALUATION & CONCLUSION

#### SLIDE 19 — Evaluation and Human-Centered Validation
**[ON SLIDE]**
- Headline: `Does simpler mean more accessible?`
- 왼쪽 `Completed (technical)` — mint

| 항목 | 결과 | 조건 |
|---|---|---|
| ASL ISLR top-1 | **80.8 %** (500 signs) · 84.2 % (100) · 68.9 % (2,731) | unseen signers (11), ASL Citizen test |
| ASL live segmentation | 79.0 % correct · 84.5 % of shown results correct | 600 test clips fed frame by frame |
| Glasses-camera viewpoint | 82.3 % → yaw 15° 50.0 % · yaw 30° 13.2 % · shake 67.5 % | simulated, 600 clips |
| KSL ISLR top-1 | **41.9 %** (2,771 signs; top-5 52.9 %) | train 16 AI-Hub signers → test unseen 공유마당 signer & tracker (n = 420) |
| KSL STT CER | 1.9 % clean · 22.4 % meeting noise 0 dB (SenseVoice) | Zeroth n = 20 |
| Overlapped speech cpCER | 7.0 % (no overlap) · 23–27 % (overlap) with gated separation, vs 59–86 % single caption | 40 pairs × 2 sets |
| Voice speaker ID | EER 1.4 % (2 s, Zeroth) | CAM++ |
| Latency | caption 0.39 s · sign 0.55 s (median) | 26 live utterances |

- 오른쪽 `Planned (human-centred)` — orange 점선 (**숫자·막대 없음**)
  - Comparative study (5 conditions): A conventional SLP avatar · B VOVI basic (no NMM, no motion) · C + NMM · D + motion · E full
    → B vs C = NMM effect, B vs D = motion effect, E = interaction (2×2 + external baseline)
  - Measures: sign recognition accuracy · sentence comprehension · grammatical meaning (question / negation) identification · response time · NASA-TLX · usefulness
  - Haptics: E1 phantom on temple (spacing × β) · E2 8-direction accuracy, angular error · E3 arousal pattern discrimination · E4 conversation: display vs display + haptics, time to find speaker
  - Participants: Deaf signers — recruitment plan in design with the collaborating lab (N 미정, 숫자 넣지 않음)
- 하단 띠: `In progress with Korea University HCI Lab: participant recruitment plan · IRB protocol & questionnaire · evaluation metrics. No human-subject data collected before approval.`

**[VISUAL]** `paper/figures/fig10_recog.png` ✅, `asl_accuracy_vs_vocab_2731.png` ✅, `ksl_accuracy_vs_signers.png` ✅ (KSL 수어자 수 1→16명에 따른 정확도 상승: 300단어 30.6→43.3 %) — 흰 카드.
조건 A–E 렌더 이미지: B·C·D·E는 프리셋으로 지금 만들 수 있음 (`manual_only`/`nmm_plain`/motion on·off 조합), A는 [PLACEHOLDER].

**[SCRIPT]** (70초)
지금까지 완료한 평가는 기술 평가입니다. 미국수어 500단어 인식은 처음 보는 수어자에게서 80.8%, 실제처럼 프레임 단위로 넣었을 때도 79%였습니다. 반면 상대의 안경 카메라 시점을 재현했더니 옆으로 30도만 틀어져도 13%로 떨어졌습니다. 이것이 청인용 안경 카메라 각도를 정면 10도 아래로 정한 이유입니다. 한국수어는 2,771단어에서, 학습에 없던 수어자와 다른 추적기 조건으로 41.9%입니다. 학습 수어자를 1명에서 16명으로 늘리며 정확도가 올라가는 것을 확인했고, 데이터가 가장 큰 과제입니다.
하지만 저희 질문의 핵심인 '단순한 표현이 실제로 더 잘 이해되는가'는 수어 사용자만이 답할 수 있습니다. 그래서 비수지 표현과 동작 증강을 각각 켜고 끈 다섯 조건 비교 실험을 설계했습니다. 현재 고려대학교 HCI 연구실과 함께 참가자 모집 방법, IRB 문항, 평가 지표를 설계하고 있으며, 승인 후 실제 수어 사용자와 실험하겠습니다.

**[NOTE]**
- KSL 41.9 %를 "낮다"고 숨기지 말고, 조건(처음 보는 수어자 + 다른 키포인트 추적기 OpenPose→MediaPipe)을 같이 말한다.
- 청인용 안경 실제 카메라 영상에서의 정확도는 [PLACEHOLDER: ESP32-CAM으로 측정].
- 오른쪽 영역에 가상의 막대·숫자를 절대 넣지 않는다.

---

#### SLIDE 20 — Conclusion
**[ON SLIDE]**
- `VOVI` (72 pt)
- 왼쪽 5줄 (단어 mint + 설명 white)
  - `Two-way` — Understand and be understood.
  - `Multimodal` — Language by sight, space by touch.
  - `Live` — Captions in 0.4 s, signs in 0.6 s, on one CPU laptop.
  - `Sign Language Translator` — Grammar on the face, not just words on the hands.
  - `Glasses` — Eyes on the person, hands free to sign.
- 마지막에 남는 한 줄: `Different languages. Equal participation.`

**[VISUAL]** [PLACEHOLDER: 두 사람이 VOVI를 쓰고 대화하는 사진] / 대체: 표지와 같은 안경 사진.

**[SCRIPT]** (35초)
VOVI는 음성을 글자로 바꾸는 데서 멈추지 않고, 농인과 청인이 서로를 이해하고 서로에게 이해받도록 하는 양방향 시스템입니다. 언어 정보는 눈으로, 공간 정보는 피부로 나누어 전달하고, 수어의 문법을 얼굴까지 담으려 했습니다. 아직 사람을 대상으로 한 검증이 남아 있고, 그것이 저희의 다음 단계입니다. 사용자에게 새로운 언어를 배우라고 요구하는 대신, 기술이 두 언어 사이를 잇도록 하겠습니다. Different languages. Equal participation. 감사합니다.

---

## 4. 시간에 맞춘 통합안

**확정: 발표 제한 시간 10분 → 아래 13장 구성이 최종본.** 3장의 20장 설계는 각 장의 상세 자료(화면 구성·시각 자료·NOTE)로 쓰고, 실제 발표는 이 표와 4.2의 줄인 스크립트로 한다.
말하기 속도 약 300자/분 기준. 합계 585초 + 여유 15초. 리허설에서 스톱워치로 장마다 확인하고, 넘치면 ✂ 표시 문장부터 뺀다.

### 4.1 10분 구성 (13장)

| # | 시간 | 원래 장 | Part | Headline | 핵심 시각 자료 (두 안경 실물 없음 → 대체) |
|---|---|---|---|---|---|
| 1 | 0:15 | 01 | INTRO | VOVI — Two-way Multimodal Live Sign Language Translator Glasses | CAD 렌더 `preview_demo1128_deaf.png` + `preview_demo1128_hearing.png` ("CAD render" 캡션) |
| 2 | 0:45 | 02+03 | INTRO | Transcription ≠ Translation — and it only goes one way | 위: Speech → Captions ┆ Deaf signer / 아래: Sign → ? (orange 점선) |
| 3 | 0:40 | 04 | TWO-WAY | Two users. Two languages. One conversation. | 양방향 파이프라인 (fig1 수정본), 가운데 "Laptop, CPU only, offline" |
| 4 | 0:40 | 05 | TWO-WAY | A conversation without a shared language | **노트북 화면 녹화** (농인용 안경 화면 창 + 청인용 창 나란히, 약 20초) |
| 5 | 0:40 | 06 | MULTIMODAL | A conversation is more than words. | 2×2 (Linguistic / Prosody / Spatial / Social) + 상태 칩 |
| 6 | 1:10 | 07+08+09 | MULTIMODAL | Where is the speaker? More directions, fewer actuators. | 왼쪽: top-view + 카메라/마이크 비교 / 오른쪽: 2모터 에너지 모델 공식 + 세기 곡선(설계값) + 시뮬레이터 캡처 |
| 7 | 0:50 | 10+11 | LIVE | Translation at the speed of conversation. | 장치 3열 구조 (위) + 큰 숫자 4개 0.39 s / 0.55 s / 6 ms / 8.6 ms (아래) |
| 8 | 0:50 | 12+13 | SIGN LANGUAGE TRANSLATOR | Recognition and production: two complementary pipelines | ISLR / 검색 기반 SLP 두 줄 + 데이터셋 3개 작은 표 |
| 9 | 0:55 | 14 | SIGN LANGUAGE TRANSLATOR | How much visual information does sign language need? | 실제 수어자(공유마당) │ VOVI 아바타 + 보존 요소 5개 + RQ (HYPOTHESIS) |
| 10 | 1:00 | 15+16 | SIGN LANGUAGE TRANSLATOR | Grammar on the face. Motion made visible. | 왼쪽: NMM 4칸 (Neutral / KSL WH / KSL 부정 / ASL WH) / 오른쪽: 궤적 off vs on GIF |
| 11 | 0:40 | 17+18 | GLASSES | Keeping the conversation in sight. | 휴대폰 vs 안경 시선 그림 + CAD `preview_tie_deaf.png` + 부품 표 + "opaque LCD 12 cm, optical module designed" |
| 12 | 0:55 | 19 | EVALUATION | Does simpler mean more accessible? | 왼쪽 Completed 표 (숫자 6줄로 축소) / 오른쪽 Planned (A–E 조건, 고려대 HCI 협력) |
| 13 | 0:25 | 20 | CONCLUSION | Different languages. Equal participation. | 5단어 요약 |

3가지 기여는 6번(촉각 방향 인코딩), 9번(최소 표현), 10번(비수지 + 동작 증강)에 대응한다.
19번 Completed 표 6줄: ASL 500단어 80.8 % · live 79.0 % · 카메라 옆 30° 13.2 % · KSL 2,771단어 41.9 % · 겹친 발화 cpCER 7.0 / 23–27 % · 지연 0.39 / 0.55 s.

**두 안경 실물이 생기면 바꿀 곳**: 1·3·11번의 CAD 렌더 → 실물 사진, 4번 화면 녹화 → 두 사람 착용 영상(10–15초), 13번 배경 사진.
11/27까지 실물이 안 되면 CAD 렌더 + 노트북 녹화로 발표하고, 11번에서 "조립 중"이라고 말한다 (아래 스크립트 대체 문장).

### 4.2 10분용 스크립트

**1. Cover (15초)**
안녕하십니까, 팀 VoVi입니다. 농인과 청인이 각자의 언어로 대화하도록 돕는 안경, VOVI를 소개합니다. 제목의 단어 하나하나가 왜 필요한지 순서대로 설명하겠습니다.

**2. Problem (45초)**
자막 안경은 이미 많습니다. 하지만 자막은 음성을 글로 옮긴 것이지 수어로 번역한 것이 아닙니다. 한국수어는 고유한 어휘와 문법을 가진 언어이고, 수어가 제1언어인 농인에게 한국어 자막은 제2언어입니다. 더 큰 문제는 방향입니다. 농인이 수어로 답하면 청인은 그것을 이해할 수 없습니다. 저희가 조사한 자막 안경들은 이 반대 방향을 다루지 않았습니다.

**3. Two-way (40초)**
VOVI는 두 사람이 모두 안경을 씁니다. 청인의 말은 음성 인식 후 수어 단어 순서로 바뀌고, 실제 수어자의 동작에 문장 문법에 맞는 표정을 덧입혀 농인의 안경에 보여 줍니다. 농인의 수어는 청인 안경의 카메라가 찍어, 인식된 단어를 청인의 안경에 글자로 띄웁니다. 계산은 GPU 없는 노트북 한 대가 인터넷 없이 합니다.

**4. Demo (40초, 말 15초 + 영상 약 25초)**
실제 동작을 보시겠습니다. (영상) 왼쪽이 농인의 안경 화면, 오른쪽이 청인의 안경 화면입니다. 청인의 질문이 수어로, 농인의 수어가 글자로 바뀝니다.

**5. Multimodal (40초)**
대화에는 말의 내용뿐 아니라 어떻게, 어디서, 누가 말하는지가 함께 있습니다. VOVI는 언어 정보는 눈으로 — 자막, 수어, 문법 표정 — 전달하고, 목소리의 강조는 수어 동작의 크기로 바꿉니다. 그리고 말하는 사람의 방향은 진동으로 보내, 좁은 안경 화면을 언어에 집중시켰습니다.

**6. Speaker direction & haptics (70초)**
지금은 카메라에서 입이 움직이는 얼굴의 위치로 화자 방향을 찾습니다. 카메라가 못 보는 옆과 뒤를 위해, 안경 다리의 마이크 네 개로 360도 방향을 찾는 SRP-PHAT 알고리즘을 구현했고, 아직은 시뮬레이션으로만 확인했습니다.
방향을 모터로 표시하려면 보통 방향마다 모터가 필요합니다. VOVI는 양쪽 다리에 모터 두 개만 씁니다. 방향을 좌우 세기 비율로 바꾸고, 두 세기의 제곱 합이 일정한 에너지 모델로 전체 세기를 유지합니다. 앞뒤는 같은 비율이 되므로 뒤쪽 화자는 두 번 톡톡으로 구분합니다. ✂ 다리 위에서 두 모터 사이에 가상의 진동점을 만드는 팬텀 센세이션 방식도 구현해 두었습니다. 사람이 실제로 방향을 얼마나 정확히 느끼는지는 실험으로 확인할 부분입니다.

**7. Live (50초)**
안경은 화면 표시와 카메라·마이크 전송만 하고, 계산은 노트북이 합니다. 무선 전송은 항상 최신 프레임만 보내서, 무선이 느려도 지연이 쌓이지 않습니다. 실제 마이크로 말한 26개 발화에서, 말이 끝난 뒤 자막까지 중앙값 0.39초, 수어 아바타 시작까지 0.55초였습니다. 수어 한 단어 분류는 6밀리초입니다. 안경까지의 무선 지연은 두 안경을 연결해 측정할 예정입니다.

**8. Two pipelines (50초)**
수어 → 글자 쪽은 몸과 양손의 키포인트를 어깨 기준으로 정규화해 트랜스포머로 수어 단어를 분류하는 고립 수어 인식입니다. 문장 번역은 다음 단계입니다. 글자 → 수어 쪽은 생성 모델이 아니라, 사전에서 실제 수어자의 동작을 찾아 잇고 문법 표정을 덧입히는 방식이라 손 모양이 틀어질 위험이 적습니다. 데이터는 미국수어 ASL Citizen, 한국수어 AI-Hub와 공유마당을 썼고, 한국수어 사전은 6,174개입니다.

**9. Minimal representation (55초)**
작은 안경 화면에 사실적인 3D 아바타가 꼭 최선은 아니라고 봤습니다. 농인은 수어를 볼 때 시선 대부분을 얼굴에 두고, 움직이는 점 27개만으로도 수어가 전달된다는 연구가 있습니다. 그래서 손 모양, 움직임, 위치, 손바닥 방향, 비수지 표현만 남긴 선화 아바타를 만들었습니다. 손바닥이 보는 쪽을 향하면 채우고, 얼굴 앞의 손도 읽히게 테두리를 둡니다. 렌더러가 매 프레임의 시각적 복잡도를 기록하므로, 같은 복잡도에서 '언어적으로 골라 줄인 표현'이 더 잘 이해되는지 실험할 수 있습니다. 이것이 저희의 연구 가설입니다.

**10. NMM + motion (60초)**
수어의 문법은 얼굴에도 있습니다. VOVI는 문장 유형을 분석해 의문, 부정, 조건 표정을 문장 전체에 덧입힙니다. 같은 의문사 의문문이라도 한국수어는 눈썹을 올리고, 미국수어는 내립니다. 의문 표정이 화난 얼굴로 오해된 선행 연구가 있어 눈썹 내림은 약하게 조정했습니다.
또 평면 화면에서는 손의 경로와 앞뒤 움직임이 잘 안 보여서, 만화에서 착안해 손의 이동 경로를 점선으로, 다가오는 손은 크게 그립니다. ✂ 2차원에서 모호한 동작에만 골라 적용하는 것은 다음 단계입니다. 표정 규칙은 농인 모어 화자의 검토가 필요합니다.

**11. Glasses (40초)**
수어는 눈으로 하는 언어라, 휴대폰을 보느라 시선을 돌리면 상대의 표정과 손을 놓칩니다. 그래서 상대를 보며 번역을 보는 안경을 택했습니다. 선발전 시제품은 보안경에 1.69인치 LCD를 눈 앞 12센티미터에 고정한 형태로, 오른쪽 눈 일부를 가린다는 한계가 있습니다. 화면을 1.5미터 앞에 투명하게 띄우는 광학 모듈은 설계를 마쳤습니다.
(실물이 없을 때) 지금 보시는 것은 설계 렌더이고, 두 안경은 조립 중입니다.

**12. Evaluation (55초)**
기술 평가 결과입니다. 미국수어 500단어는 처음 보는 수어자에게서 80.8%, 실시간 입력에서 79%였습니다. 상대의 안경 카메라 시점을 재현하면 옆으로 30도만 틀어져도 13%로 떨어져, 카메라 각도를 정면으로 정했습니다. 한국수어 2,771단어는 학습에 없던 수어자 조건에서 41.9%로, 데이터 확장이 과제입니다.
하지만 '단순한 표현이 더 잘 이해되는가'는 수어 사용자만 답할 수 있습니다. 비수지 표현과 동작 증강을 켜고 끈 다섯 조건 실험을 설계했고, 고려대학교 HCI 연구실과 함께 참가자 모집 방법, IRB 문항, 평가 지표를 설계하고 있습니다.

**13. Conclusion (25초)**
VOVI는 농인과 청인이 서로를 이해하고, 서로에게 이해받도록 돕는 안경입니다. 사용자에게 새 언어를 배우라고 하는 대신, 기술이 두 언어 사이를 잇도록 하겠습니다. Different languages. Equal participation. 감사합니다.

### 4.3 시간 초과 시 자르는 순서
1. ✂ 표시 문장 (6번, 10번) → 약 15초
2. 8번 데이터셋 문장 → 약 10초
3. 5번을 6번 앞 10초 요약으로 합침 → 약 30초

7분 버전 (참고): 1 · 2 · 3+4 · 5+6 · 7 · 9+10 · 12 · 13.

**10분 슬라이드 (13장, 2026-11-25)**: Claude Slides 아티팩트 https://claude.ai/artifact/97ATAkfKSCvGxrSYMEp6p9 (비공개 — 공유는 페이지의 Share 메뉴). 각 장 발표자 노트 = 4.2 스크립트. 슬라이드 원본 사본: `presentation/deck/project/`.

### 4.4 만들어 둔 발표용 이미지 (`presentation/assets/`, 2026-11-25)

모두 `.venv/bin/python -m presentation.make_assets` 로 다시 만들 수 있다 (프로젝트 코드에서 직접 계산, 측정값 아님은 그림에 표시).

| 파일 | 넣을 장 (10분안) | 내용 · 주의 |
|---|---|---|
| `haptics_intensity_curve.png` | 6 | θ에 따른 좌·우 모터 세기 (`haptics.weights2`), 뒤쪽 = 두 번 톡톡 구간. **설계값, 지각 아님** |
| `haptics_topview_examples.png` | 6 | 0° / +30° / +90° / +150° 위에서 본 머리, 모터 원 크기 = 세기 |
| `srp_phat_simulation.png` | 6 | SRP-PHAT 방향별 출력 (4개 음원, 모두 정답 방향에서 최대). **합성 신호 시뮬레이션** (자유 음장, 머리 그림자·반향 없음) — 오차 수치는 실제와 너무 달라 일부러 넣지 않음 |
| `channel_levels.png` | 9 | 같은 프레임을 채널 단계 4가지로 + 렌더러가 기록한 복잡도 (primitives 114 → 38 → 31 → 19, ink 8.1 → 6.6 %) |
| `nmm_same_hands_ksl.png` | 10 | 같은 손 (KSL 회의실·있다) + 평서 / 판정의문 / 부정 표정 |
| `nmm_wh_ksl_vs_asl.png` | 10 | 의문사 의문문: KSL 눈썹 올림 vs ASL 눈썹 내림 |
| `motion_off_on_ksl.gif` · `.png` | 10 | 같은 동작, 동작 증강 off / on (궤적·깊이·임팩트·×1.3만 다르고 표정 설정 같음) |
| `motion_off_on_asl.gif` · `.png` | 10 (백업) | 같은 비교, ASL "We are not meeting today." |

아직 못 만든 것 (사람·장비 필요): 두 안경 실물 사진, 시연 영상, MediaPipe 중첩 이미지 (본인 수어 촬영), 실제 수어자 프레임 (공유마당에서 골라야 함), 단계별 지연 막대 (타이머 추가 + 재측정).

---

## 5. 시각 자료 목록 (있는 것 / 만들 수 있는 것 / 찍어야 하는 것)

| 슬라이드 | 자료 | 상태 | 경로 / 방법 |
|---|---|---|---|
| 01, 04, 18, 20 | 두 안경 실물 사진 | 📷 촬영 필요 (11/27) | 어두운 배경, LCD 켠 상태 |
| 01, 04, 18 | 안경 CAD 렌더 | ✅ | `hardware/glasses/cad/preview_demo1128_{deaf,hearing,side}.png`, `preview_tie_*.png`, `preview_onepiece_120_iso.png` |
| 04, 12 | 파이프라인 | ✅ (수정 필요) | `paper/figures/fig1_pipeline.png` — 카메라 보드 표기 수정 |
| 05 | 양방향 시연 영상 | 📷 촬영 필요 | 노트북 화면 녹화로 대체 가능 (지금) |
| 06, 15, 16 | 문장별 아바타 | ✅ | `paper/figures/fig3_sentences.png` |
| 06 | 강도 비교 | ✅ | `paper/figures/fig4_intensity.png` |
| 07, 09 | 마이크·모터 배치 | ✅ | `hardware/glasses/drawings/mic_motor_layout.png` |
| 07 | 방향 추정 시뮬레이션 | 🛠 지금 생성 가능 | `python -m vovi_hud.glasses_mic --emulate --angle 60` |
| 09 | 진동 세기 곡선 (설계값) | 🛠 지금 생성 가능 | `haptics.weights2` 를 −180…180°로 그림 |
| 09 | 진동 시뮬레이터 캡처 | 🛠 지금 생성 가능 | `python -m vovi_hud.haptics` |
| 09 | 진동 모터 착용 사진 | 📷 조립 후 | |
| 11 | 지연 그래프 | ✅ | `paper/figures/fig9_latency.png` |
| 11 | 단계별 stacked bar | ❌ 로그에 단계별 시간 없음 | 타이머 추가 후 재측정 (P2) |
| 13 | MediaPipe 중첩 이미지 | 🛠 지금 생성 가능 | `--recog` 실행 시 청인용 창 (`app.py` 633행) 캡처 |
| 13, 14 | 원본 수어자 프레임 | 🛠 공유마당(CC BY)만 사용 | 출처 표기 |
| 14 | 채널 단계 비교 | 🛠 지금 생성 가능 | `Style(hand, body, face)` 조합 렌더 |
| 14 | 기존 3D 아바타 | ❓ 확보 불확실 | 확보 못 하면 칸 제거 |
| 15 | NMM 22상태 | ✅ | `results/svg/nmm_gallery.html`, `results/svg/nmm_*.svg` |
| 15 | NMM 설계 근거 | ✅ | `paper/figures/fig2_nmm_channels.png` |
| 15 | 같은 손 + 다른 표정 | 🛠 지금 생성 가능 | `g` 키 on/off + `v` 키 SVG 저장 |
| 16 | 궤적 on/off GIF | 🛠 지금 생성 가능 | 프리셋 `nmm_plain` vs `cartoon` |
| 17 | 광로·거리 받침 | ✅ | `drawings/glasses_top_lightpath.png`, `cad/preview_3m_rail_side_100mm.png` |
| 18 | 배선도 | ✅ | `drawings/wiring_deaf.png`, `wiring_hearing.png` |
| 19 | 인식 결과 | ✅ | `paper/figures/fig10_recog.png`, `asl_accuracy_vs_vocab_2731.png`, `ksl_accuracy_vs_signers.png` |
| 19 | STT · 겹침 결과 | ✅ | `paper/figures/fig5_stt_ko.png`, `fig8_overlap.png` (백업 슬라이드용) |
| – | 투명 HUD 전후 비교 | 🛠 네온 모드 커밋 후 | `--neon line / outline` vs 흰 선 |

---

## 6. 발표 전 작업 우선순위 (11/28까지 4일 기준)

| 순위 | 작업 | 왜 | 소요 (추정) | 완료 기준 |
|---|---|---|---|---|
| **P1** | 두 안경 조립 + 양방향 리허설 + 시연 영상 녹화 | 슬라이드 01·04·05·18·20의 핵심 PLACEHOLDER. 라이브 실패 대비 녹화본 필수 | 11/25–27 | 청인 말 → 농인 안경 아바타, 농인 수어 → 청인 안경 글자, 10–15초 영상 2개 |
| **P2** | 리허설 중 지연 측정: 단계별 타이머 (VAD 끝 / STT / gloss / render / JPEG 송신 / 안경 ACK) + 수어 → 글자 end-to-end | 슬라이드 11의 "Not yet measured" 줄이기 | 반나절 | `logs/latency_*.csv`에 단계 열 추가, ≥ 30회, 중앙값·P95 |
| **P3** | 발표용 그림 생성 (위 표의 🛠 항목) + 논문 그림 다크 테마 버전 | 대부분 코드 한 줄로 가능 | 반나절 | `presentation/assets/` |
| **P4** | 진동 모터 2개 납땜·장착 → 실제 탭 동작 확인 (본인만, 데이터 아님) | 슬라이드 09를 "NOT ON HARDWARE" → "BUILT" | 반나절 (부품 도착 시) | 시연에서 방향 탭 |
| **P5** | 시연 대본 단어 선정 (인식 혼동행렬에서 잘 맞는 단어) | 라이브 인식 실패 위험 감소 | 1시간 | 대본 + 단어별 test 정확도 |
| **P6** | ~~IRB·협력 상태 확인~~ → 확정 (2026-11-24): 고려대 HCI 연구실과 모집 방법·IRB 문항·지표 설계 중. 슬라이드 19 반영 완료 | 사실관계 | – | ✅ |
| **P7** | 마이크 4개 장착 + 실제 SRP-PHAT 각도 오차 측정 (8방향, 스피커 재생) | 슬라이드 07의 "simulation only" 제거. 사람 실험 아님 → IRB 불필요 | 1일 (선발전 이후 가능) | 각도별 MAE |
| P8 | 네온 모드 마무리 + 밝은/어두운 배경 가독성 시험 | 투명 HUD 비교 이미지 | 선발전 이후 | |
| P9 | 지문자 자모 클립 녹화 → `fingerspell=True` | 고유명사 처리 | 자모 약 40개 녹화 | |
| P10 | 선택적 동작 증강 (2D에서 모호한 동작만) | 기여 2를 "구현"으로 | 선발전 이후 | |
| P11 | 사용자 실험 (A–E 조건, E1–E4) | 핵심 가설 검증 | IRB 후 | |

선발전 이후 ISEF 본선 전까지: P7 → P11이 연구의 무게중심.

---

## 7. 참고문헌 정리

### 7.1 발표에 쓰는 것 (논문 참고문헌 번호, 확인됨)
- [6] 한국수화언어법 (2016)
- [7] Kacorri & Huenerfauth, ASSETS 2014 — 표정 애니메이션 제어와 이해도
- [8] Huenerfauth, Lu & Rosenberg, ASSETS 2011 — ASL 애니메이션에서 표정의 중요성
- [11] Emmorey, Thompson & Colvin, JDSDE 2009 — 수어 이해 중 시선
- [12] Muir & Richardson, JDSDE 2005 — 수어 지각과 시각 통신
- [13] Kipp et al., ASSETS 2011 — 농인 관점의 수어 아바타 평가
- [14] Tartter & Knowlton, Nature 1981 — 27개 점으로 수어 지각
- [15] 국립국어원, 『한국수어 문법』 2021 · [16] 원성옥 외, 『한국수어 문법 기초 연구』 2018
- [1] SignGlass (UIST) · [23] Olwal et al., Wearable Subtitles, UIST 2020 · [28] Berke et al., Chat in the Hat, ASSETS 2020 · [35] Sign-to-911 (MobiCom)
- [38] Desai et al., ASL Citizen, NeurIPS 2023 Datasets & Benchmarks
- [47] Lugaresi et al., MediaPipe (2019) · [56] Vaswani et al., Transformer (NeurIPS 2017)
- [18] FunAudioLLM / SenseVoice (arXiv 2407.04051) · [17] Radford et al., Whisper (ICML 2023)
- [65] Luo & Mesgarani, Conv-TasNet (TASLP 2019) · [67] Plaquet & Bredin, pyannote powerset (Interspeech 2023)
- [50] 공유마당 수어 영상 (CC BY)

### 7.2 논문 목록에 `<mark>`(서지 확인 필요) 표시된 것 — 발표 인용 전 확인
[20], [29], [30], [32]–[34], [36], [39], [41] (AI-Hub 표기), [42]–[44], [48], [49] (CAM++), [51], [57], [61]–[63]

### 7.3 발표에 새로 필요한 것 (논문 목록에 없음 → 서지 확인 후 추가)
| 주제 | 후보 문헌 | 확인 상태 |
|---|---|---|
| 팬텀 센세이션 원 연구 | J. D. Alles, "Information transmission by phantom sensations," *IEEE Trans. Man-Machine Systems*, 11(1), 1970 | 서지 세부(쪽) 확인 필요 |
| 에너지 모델 | A. Israr & I. Poupyrev, "Tactile Brush: Drawing on skin with a tactile grid display," CHI 2011 | `hardware/haptics/README.md`에 링크 있음 |
| 에너지 모델 변형 비교 | Tang & McMahan, Frontiers in ICT 2019 | 링크 있음, 제목 확인 필요 |
| 머리 착용 진동 방향 안내 (비교군) | O. B. Kaul & M. Rohs, "HapticHead," CHI 2017 | 서지 확인 필요 |
| 이마/뺨 팬텀·방향 | Leeds Eurohaptics 논문, Frontiers in Computer Science 2022 | README 링크, 저자·제목 확인 필요 |
| 방향 추정 | C. H. Knapp & G. C. Carter, "The generalized correlation method for estimation of time delay," IEEE TASSP 1976 (GCC-PHAT) · J. H. DiBiase, H. F. Silverman, M. S. Brandstein, "Robust localization in reverberant rooms," in *Microphone Arrays*, Springer 2001 (SRP-PHAT) | 서지 확인 필요 |
| 스타일과 판독 | Adamo-Villani et al. 2016 (README 근거 표) | 정확한 제목·학회 확인 필요 |
| 입모양 | Lacerda et al. 2023 (README) — 논문 [24]와 같은 것인지 확인 | 확인 필요 |
| MobileASL ROI | Cavender et al. (README) | 연도·제목 확인 필요 |
| SLT/CSLR 구분 | N. C. Camgoz et al., "Neural Sign Language Translation," CVPR 2018 | 서지 확인 필요 |
| SLP 비교 기준 (슬라이드 14·19 조건 A) | B. Saunders, N. C. Camgoz, R. Bowden, "Progressive Transformers for End-to-End Sign Language Production," ECCV 2020 · 또는 실제 서비스 3D 아바타 | 무엇을 조건 A로 쓸지 결정 필요 |

---

## 8. 예상 질문 대비 (짧게)

| 질문 | 답의 골자 (근거) |
|---|---|
| 문장 번역이 아니라 단어 인식 아닌가? | 맞다. ISLR. 연속 수어 → 문장은 다음 단계. 대신 실시간 분할로 단어를 연속 표시 (E9: 79 %) |
| 생성 모델이 아닌데 SLP라고 할 수 있나? | 검색·연결 방식 SLP. 실제 수어자 동작이라 손 모양 오류가 적음. 문장 문법은 규칙으로 덧입힘 |
| KSL 41.9 %는 실용적인가? | 처음 보는 수어자 + 다른 추적기 조건의 하한. 수어자 1→16명에서 상승 추세 (`ksl_accuracy_vs_signers.png`), 데이터 확장이 과제 |
| 진동으로 360°가 되나? | 지금 2모터 = 좌우 연속 + 앞/뒤 리듬. 4모터 팬텀은 옵션 구현, 어느 쪽이 나은지는 E1·E2로 검증 |
| 왜 노트북이 필요한가? | 안경 무게·발열·가격. 오프라인·CPU만으로 동작하도록 엔진 선택 (SenseVoice RTF 0.06) |
| 농인 의견을 받았나? | [PLACEHOLDER: 사실대로 — 설문 `참고문헌/DHH 직장인의 업무상 의사소통 경험 조사 (Responses).xlsx` 결과가 있다면 요약. 문법 규칙은 농인 모어 화자 검토 전] |
| 안경 화면이 눈을 가리지 않나? | 현재 시제품은 가림 (12 cm LCD). 광학 모듈 설계 완료, 1.5 m 가상 화면 |
