# 닥터SIGN 기술 설계서 그림 — 출처 · 코드 · 데이터 기록

모든 그림은 아래 명령 하나로 다시 만들 수 있다. 결과는 `doctorsign/figures/`에 **SVG**(벡터, 글자는 윤곽선으로 변환)와 **PNG**(300 dpi)로 저장된다.

```bash
.venv/bin/python -m doctorsign.make_figures          # 전체
.venv/bin/python -m doctorsign.make_figures 03 07    # 일부
```

## 공통 원칙

- **다이어그램만 사용한다.** 사람과 아바타는 모두 직접 그린 개략도이며, VOVI 렌더러(`vovi_hud/sign/svgrender.py`)의 출력이나 외부 이미지는 쓰지 않았다.
- **구현과 구상을 구분한다.**
  - 실선 상자: VOVI에서 구현된 기능.
  - 주황 점선 상자와 `설계 구상` 표시: 닥터SIGN의 신규 설계로, 아직 구현되지 않았다.
  - `일부 구현` 표시: 일반 어휘만 구현되어 있다.
- **예시 값은 실제 코드의 출력이다.** 그림 속 예시 문장의 형태소, 문장 유형, 글로스, 비수지 강도, 인식 결과, 한국어 문장은 모두 실제 코드에 넣어 얻은 값이며 손으로 적지 않았다.
- **수치는 저장소의 실험 결과에서만 읽는다.** 데이터가 없는 결과는 그리지 않았다. 의료 현장 실험, 병원 소음 실험, 투명 HUD 가독성 실험은 아직 없다.
- **색상 체계:**
  - 보라 `#6250d6`: 의료진에서 환자로 가는 방향(Speech-to-Sign), 의료진측 화면.
  - 파랑 `#2a78d6`: 환자에서 의료진으로 가는 방향(Sign-to-Text), 환자측 HUD.
  - 주황 `#eb6834`: 설계 구상.
  - 초록 `#1baf7a`: 구현.
  - 흰 배경.
- **글꼴:** Apple SD Gothic Neo(macOS 시스템 글꼴)이며, SVG와 PNG에는 글자가 윤곽선으로 들어간다.

## 그림별 기록

### FIGURE 01 — 제품 디자인 · 설치 구상도 (`fig01_product_design`)

| 항목 | 내용 |
|---|---|
| 성격 | 전체가 **설계 구상**이다. |
| 코드 | `fig01()` · 치수는 `P`(= `doctorsign/cad/doctorsign_hud.scad`)에서 가져왔다. |
| 기반 | `hardware/hud/HUD Design.jpg`와 `hardware/hud/cad/vovi_hud.scad`(패널 300 × 200 mm)의 화면 배치(카메라, 아바타, 자막)를 참고했다. |
| 화면 문구 | 의료진 문장 “어디가 아프세요?”는 예시다. 환자 문장 “어제 배가 아팠어요.”는 `vovi_recog/sentence.py`의 `translate(["배","아프다","어제"])` 출력이다. |
| (c) 치수 | 1 단위 = 40 mm인 실제 비율로 그렸다. 가정값은 책상 높이 720 mm, 책상 깊이 800 mm, 좌석 높이 450 mm, 앉은 눈높이 약 1,250 mm다. 300 × 200 mm 초기 설계를 책상에 바로 두면 시선보다 낮기 때문에 **높이 조절 받침(구상)**을 넣었다. |

### FIGURE 02 — 시스템 아키텍처 (`fig02_system_architecture`)

| 항목 | 내용 |
|---|---|
| 코드 | `fig02()` |
| 근거 | 각 상자는 다음 모듈을 근거로 했다. 상자 오른쪽 위 표시가 상태를 나타낸다. |

- **VAD:** `vovi_hud/audio.py`. 에너지 기반이며, 700 ms 침묵에서 구간을 끝낸다.
- **음성 인식:** SenseVoice-Small int8(sherpa-onnx).
- **형태소 · 문장 유형:** Kiwi, `vovi_hud/sign/grammar.py`.
- **한국어 → 글로스:** `vovi_hud/sign/gloss.py`.
- **수어 DB:** `vovi_hud/sign/dictionary.py`, `data/signs`에 6,174개 클립이 있다.
- **보간 · 비수지:** `vovi_hud/sign/player.py`, `grammar.py`.
- **Sign-to-Text:** `vovi_recog/live.py`, `train.py`, `sentence.py`.
- **확인 고리**(인식 결과를 환자 화면에도 표시): VOVI 논문 3장에 구현된 기능이다.
- **설계 구상:** 신뢰도 판정과 재입력 요청, 전문 수어통역 연계, 비식별 운영 통계와 도시 의료시설 정보 연계.

### FIGURE 03 — 하드웨어 · 광학 구조 (`fig03_hardware_optics`)

| 항목 | 내용 |
|---|---|
| 성격 | 전체가 **Conceptual Design**이다. 제작과 광학 검증은 아직 하지 않았다. |
| 코드 | `fig03()`, `hud_geometry()`, `_view()`(정사영 투시도) |
| CAD | `doctorsign/cad/doctorsign_hud.scad`(신규)를 그렸다. 기존 `hardware/hud/cad/vovi_hud.scad`(10° 기울인 투명 디스플레이 패널, 발표용 모델)에서 다음을 바꿨다. |

- 디스플레이를 베이스 위에 위를 향해 눕혔다.
- 45° 반투명 반사판을 두어 디스플레이 영상이 환자 쪽으로 반사되게 했다(텔레프롬프터 방식).
- 환자측 카메라 1대를 상단 바에 달았다.
- 차광 후드를 넣었다.
- 의료진측에 소형 디스플레이와 지향성 마이크를 두었다.
- 기존 모델의 뒷면 카메라와 양 모서리 마이크는 뺐다.
- 패널 폭 300 mm는 기존 모델에서 가져왔다.

(d)의 V형 이중 반사판은 양면 독립 출력의 개념 설계다. 밝기 저하, 고스트, 반전 보정 문제를 검증 과제로 그림에 함께 적었다.

### FIGURE 04 — Speech-to-Sign (`fig04_speech_to_sign`)

| 항목 | 내용 |
|---|---|
| 코드 | `fig04()` → `kiwi_tokens()`, `grammar_of()`, `translate_ko()` |
| 예시 입력 | “어디가 아프세요?”는 STT 출력 형식의 예시 문장이며, 음성 파일을 인식한 결과가 아니다. |
| 실제 출력 | Kiwi 형태소: `어디/NP 가/JKS 아프/VA 세요/EF` |
| | 문장 유형: 설명의문문(단서: `?`, 의문사) |
| | 글로스: `[어디]` `[아프다]` |
| | 클립: `[어디]` 30프레임, `[아프다]` 43프레임. 둘 다 AI-Hub 키포인트이며 30 fps다. |
| | 비수지 템플릿: `grammar.TEMPLATES["wh_question"]`(눈썹 올림 0.8, 눈 크게 0.5) |
| DB에 없는 단어 | “검사실은 2층에 있어요.”를 넣으면 `[검사실][2][층]`은 텍스트 카드로, `[있다]`는 수어 클립으로 나온다(`gloss.py`의 실제 동작). |
| 아바타 | 개략도. |

### FIGURE 05 — Sign-to-Text (`fig05_sign_to_text`)

| 항목 | 내용 |
|---|---|
| 코드 | `fig05()`, `recog_medical()` |
| ②~④ 입력 | 공유마당 `data/ksl_recog/clips/gongu/13307279.npz`(‘아프다’)의 MediaPipe Holistic 키포인트. 정규화에는 `vovi_recog/train.py`의 `normalise()`를 썼다. 구간 기준(어깨선 아래 1.3 어깨너비, 0.5 s)은 `vovi_recog/live.py`의 `REST_Y`와 `GAP_S`다. |
| ⑤ 모델 구조 | `vovi_recog/train.py`의 `Model`: 4층, d 256, 4 heads, 64프레임. 글로스 수(2,791)는 `models/recog/ksl/metrics.json`에서 읽었다. |
| ⑥ 인식 결과 | 런타임 모델 `models/recog/ksl`(ONNX)에 클립을 넣은 실제 top-5다. |
| 의료 관련 부분 평가 | 결과 파일: `figures/data/recog_medical_subset.csv`(그림을 만들 때 생성). `make_figures.py`의 `MED_WORDS` 목록에 있고 공유마당 클립이 존재하는 **22단어 중 9개**가 top-1 정답이었다. 단어 목록은 설계서용으로 직접 고른 것이므로 통계적 대표성은 없다. 모델 전체 test top-1은 37.9%(420개)다. |
| ⑦ 문장 구성 | `sentence.translate(["배","아프다","어제"])` → “어제 배가 아팠어요.” |
| 현재 범위 | 고립 수어 인식(ISLR)과 규칙 기반 문장 구성이다. 연속 수어 인식(CSLR), 문장 번역, 얼굴 비수지 인식은 미구현이며 그림에도 그렇게 적었다. |

### FIGURE 06 — 수지 · 비수지 표현 (`fig06_avatar_expression`)

| 항목 | 내용 |
|---|---|
| 코드 | `fig06()` |
| (a) 수지 요소 | 손 모양, 손바닥 방향, 위치, 움직임의 일반 개념을 그린 개략도다. 데이터는 쓰지 않았다. |
| (b) 비수지 표현 | 예문 5개를 `grammar.classify()`에 넣은 실제 분류 결과다(평서문 / 설명의문문 / 판정의문문 / 평서문 · 부정 / 명령문 · 조건). 강도는 `grammar.TEMPLATES`, 표현 설명은 `grammar.py` 모듈 설명(『한국수어 문법』 2021 근거)을 따랐다. 얼굴은 개략도다. |

### FIGURE 07 — 성능 평가 (`fig07_performance`)

| 패널 | 데이터 | 조건 |
|---|---|---|
| (a) 한국어 STT CER | `results/stt/pilot_norm/summary.csv` | Zeroth-Korean test 20문장, DEMAND 회의실 소음, 95% 부트스트랩 구간, Intel i7-7820HQ CPU. SenseVoice-Small: 1.9 / 4.5 / 22.4%. Whisper small: 11.3 / 15.5 / 47.9%. |
| (b) 지연시간 | `logs/latency_20261117_233541.csv`, `logs/latency_20261117_233848.csv` | 실제 마이크 발화 26개. 자막 중앙값 0.39 s, 수어 시작 중앙값 0.55 s(n = 24). 2.1 s와 9.7 s는 앞 문장의 수어가 재생 중이라 대기한 경우다. |
| (c) 한국수어 인식 | `models/recog/summary_ksl.csv`, `models/recog/ksl*_s16/metrics.json` | 학습은 AI-Hub, 시험은 공유마당(학습에 없는 수어자, 다른 추적기). 95% Wilson 구간. 2,771단어 기준 16명 학습 시 41.9%다. |

`paper/make_figures.py`의 `fig_stt`, `fig_latency`, `fig_ksl`과 같은 데이터와 계산을 썼다.

## 외부 데이터 · 이미지의 공개 · 재배포 조건

| 출처 | 쓰인 곳 | 조건 | 그림 공개 시 할 일 |
|---|---|---|---|
| 공유마당 「일상생활 수어」 「전문용어 수어」 (한국저작권위원회, 2022) | FIG 05의 키포인트와 인식 예시. 수어 DB 일부. | **CC BY**(`vovi_recog/ksl.py`) | 출처 표기가 필요하다. 그림 하단에 넣어 두었다. |
| AI-Hub 「수어 영상」 (NIA) | KSL 학습 데이터. FIG 04의 클립 출처 표기. FIG 07(c)의 학습 조건. | AI-Hub 이용약관에 따라 **원본 데이터 재배포 금지**(데이터와 모델은 비공개 보관) | 그림에는 프레임 수, 글로스 이름, 집계 정확도만 있고 원본 영상과 키포인트는 없다. 보고서에 “AI-Hub 수어 영상 데이터 활용” 출처를 적는다. |
| Zeroth-Korean (OpenSLR SLR40) | FIG 07(a) | CC BY 4.0 | 출처 표기 |
| DEMAND 소음 (OMEETING) | FIG 07(a) 소음 조건 | CC BY-SA 3.0 | 출처 표기. 그림에는 집계 수치만 있다. |
| Kiwi(kiwipiepy), MediaPipe, sherpa-onnx | 처리 도구 | 각 오픈소스 라이선스 | 도구만 사용했고 배포하지 않았다. |
| 사람 · 아바타 · 아이콘 | 전체 | 직접 그림 | 제약 없음 |

- **사용하지 않은 자료:** 대화에 첨부된 일본 구청 창구의 투명 디스플레이 사진(TOPPAN “UCDisplay”로 보이는 상용 제품)은 어떤 그림에도 쓰지 않았다. 설계서에 넣으려면 저작권자의 허락이 필요하다.
- **ASL Citizen 데이터:** 연구용 라이선스이며, 이번 그림에는 쓰지 않았다.
