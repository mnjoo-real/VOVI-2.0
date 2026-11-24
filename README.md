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
cd /Users/minjoolee/Desktop/ISEF/VOVI-2.0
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
.venv/bin/python -m vovi_hud.sign.aihub ~/Downloads/수어영상 --words-file data/aihub_vocab_demo.txt --dry-run
# 2) 시연용 어휘 변환 → data/signs/*.json
.venv/bin/python -m vovi_hud.sign.aihub ~/Downloads/수어영상 --words-file data/aihub_vocab_demo.txt
# 전체 단어 / 문장 영상에서도 형태소 단위로 잘라오기
.venv/bin/python -m vovi_hud.sign.aihub ~/Downloads/수어영상 --include-sentences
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
   .venv/bin/python -m vovi_hud.sign.livelink 회의 ~/Downloads/take.csv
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
