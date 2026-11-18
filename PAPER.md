# VoVi 연구 기록: KSEF 논문 작성용 자료집

## 0. KSEF 양식 요약 (붙임3 「KSEF National(국내분야) 논문양식」)

| 항목 | 규정 |
|---|---|
| 제목 | 국문(명조 14pt 진하게, 가운데) + 영문(명조 14pt 진하게) |
| 저자/소속 | 국문·영문, 돋움 10pt, 가운데. 교신저자는 * 표시 |
| 요약 | 명조 9pt, 양쪽 정렬, **8줄 또는 500자 이내** |
| Abstract | 명조 9pt, **8줄 또는 200단어 이내** |
| Key Words | 영문, **5개 이내, 알파벳 순** |
| 본문 | 자유 형식, **전체 10페이지 내외** |
| 참고문헌 | **본문에 인용된 순서대로**. 저자는 모든 저자를 이름-성 순으로 |
| 인용 형식 | 학술지: 저자, 표제, 학술지명, 권, 호, 쪽수, 발행연도 / 단행본: 저자, 서명, 쪽수, 발행소, 발행연도 / 웹사이트: 저자, 제목, 출판사, 출판연도, 주소, 인용연월 |

## 0-1. 좋은 논문의 구조 (조사 내용)

- **IMRaD 구조:** 서론, 방법, 결과, 논의 순서입니다. 과학적 방법의 흐름을 그대로 따르는 구조입니다([GMU Writing Center](https://writingcenter.gmu.edu/guides/writing-an-imrad-report), [CASRAI](https://casrai.org/wp/?p=1372)).
- **서론은 깔때기 형태입니다:** 문제(왜 중요한가) → 현재 연구 상황 → **빈틈(gap)** → 이 연구가 그 빈틈을 어떻게 채우는가(기여)([Roberts Lab 가이드](https://robertslab.github.io/resources/Writing/)). 서론을 문헌 리뷰로 만들지 마세요. 서론의 역할은 "왜 이 논문이 중요한가"를 보여 주는 것입니다.
- **쓰는 순서:** 방법 → 결과 → 논의 → 서론 → 초록. 초록은 **맨 마지막**에 씁니다([Editage](https://www.editage.com/insights/tips-for-writing-the-perfect-imrad-manuscript)).
- **초록:** IMRaD 각 부분을 1~2문장으로 압축합니다. 배경과 문제 → 방법 → 핵심 수치 결과 → 의미 순서입니다. 인용과 그림은 넣지 않습니다.
- **결과와 논의를 구분하세요:** 결과에는 수치만 쓰고, 해석은 논의에 씁니다. 모든 수치에는 조건(데이터, n, 장비)과 불확실성(95% 신뢰구간)을 함께 적습니다.
- **한계를 먼저 밝히세요:** 심사위원이 지적하기 전에 논의 섹션에서 스스로 밝히는 편이 신뢰를 줍니다(아래 5.2에 정리).

---

## 1. 제목·키워드 재료

**연구 한 줄 정의 (사실):** **농인과 청인이 서로 다른 기능의 안경을 쓰고 대화하는 양방향 소통 시스템.**
- **농인용 안경:** 청인의 말을 화자별 자막(화자 방향·이름) + 한국수어/미국수어 아바타로 보여 줍니다. 수어에는 문장 문법 비수지 표지와 말의 강도를 반영합니다. 농인 자신의 수어가 어떻게 인식됐는지도 작게 보여 줍니다.
- **청인용 안경:** 카메라(XIAO ESP32S3 Sense)로 농인의 수어를 찍어 노트북에 보내고, 인식된 글자를 받아 보여 줍니다.
- **노트북 1대**가 두 안경을 Wi-Fi로 함께 다룹니다. 안경(ESP32-S3 + 1.69" LCD + 하프 미러)은 표시와 촬영만 합니다.

**논문 제목 (초안에 넣은 것):** 농인과 청인이 서로 다른 안경을 쓰고 대화하는 양방향 소통 시스템: 음성→자막·수어 아바타, 수어→텍스트 / A Two-Way Glasses System for Conversation Between Deaf and Hearing People: Speech to Captions and a Sign Avatar, Signs to Text

**Key Words (초안에 넣은 5개, 알파벳 순):** Deaf and Hard of Hearing, Head-mounted Display, Sign Language Avatar, Sign Language Recognition, Two-way Communication
(다른 후보: Non-manual Markers, Real-time Captioning, Speaker Attribution, Speech Recognition)

---

## 2. 요약 / Abstract에 들어가야 할 내용 (체크리스트)

직접 쓰고, 아래 항목이 모두 들어갔는지 확인하세요.
- [ ] **문제:** 농인과 청인의 대화는 한쪽으로 기울어 있습니다. 자막 앱은 농인이 청인의 말을 읽게 돕지만(그마저도 여러 명이 동시에 말할 때, 화자를 구분할 때 약함), 청인은 농인의 수어를 이해하지 못합니다.
- [ ] **무엇을 만들었나:** 농인과 청인이 **서로 다른 기능의 안경**을 쓰는 양방향 시스템입니다. 농인용 안경은 STT, 화자별 자막(카메라 + 목소리), KSL/ASL 아바타(비수지 표지, 강도 표현)를 보여 줍니다. 청인용 안경은 카메라로 **수어 → 텍스트 인식**을 합니다. 노트북 1대가 두 안경을 다룹니다.
- [ ] **핵심 수치 2~3개:**
  - STT 비교(소음 0 dB에서 CER 22% 대 48%)
  - 지연(발화 종료부터 자막까지 중앙값 0.39 s, 수어 시작까지 0.55 s)
  - 사전 규모(ASL 2,731 / KSL 6,174 = AI-Hub 3,022 + 공유마당 3,152)
  - ASL 수어 인식: 처음 보는 수어자 기준 500단어 top-1 80.8%, 실시간 분할 시뮬레이션 79.0%
- [ ] **의미:** 노트북 CPU만으로 실시간 동작합니다. 수어 언어학 근거에 맞춘 비수지 표현을 넣었습니다. 농인 → 청인 방향도 지원하는 양방향 구조입니다.
- [ ] 500자 / 200단어 제한

---

## 3. 서론 재료 (깔때기 순서)

### 3.1 문제와 동기
- **국내 통계 (2026-11-19 검색, 논문 서론에 반영):**
  - 2024년 말 등록장애인 2,631,356명. 청각장애 16.8%로 지체장애(43.0%) 다음. 2024년 신규 등록장애인 중 청각장애 31.7%로 가장 많음 (R-MOHW2025, 보건복지부 보도자료 2025-04-17)
  - 15세 이상 장애인 고용률 34.5% (2024년 하반기 = 10월 기준, R-KEAD2025) vs 전체 인구 고용률 63.3% (2024년 10월, R-KOSTAT2024). ⚠ 장애 유형 전체 기준. 청각장애만의 고용률은 공개 보도자료에서 찾지 못함(보고서 부표에는 '시각 외 감각장애'로 청각·언어를 묶어 집계)
  - 2022년 말 시·도 수어통역센터 평균 청인 통역사 3~4명 + 농인 통역사 1명, 2022년 중증 청각장애인 88,668명 (R-Segye2023). ⚠ 같은 기사의 "통역사 1명당 100여명"은 기사 숫자로 재현되지 않아 쓰지 않음
  - 한국수화언어법 제1조: 한국수어는 "국어와 동등한 자격을 가진 농인의 고유한 언어" (R-KSLAct, 2016년 제정)
- **DHH 직장인 서면 인터뷰 3명** (`참고문헌/DHH 직장인의 업무상 의사소통 경험 조사 (Responses).xlsx`, 코드페어 공개 동의)
  - 3명 모두 **여러 사람이 동시에 말할 때 자막이 실패**한다고 답했습니다.
  - 2명은 **누가 말했는지 표시**되기를 원했습니다.
  - 1명: 목소리에 담긴 정보(팀장이 감기로 목이 잠긴 것)를 놓쳐 대인관계에서 아쉬웠다는 경험을 말했습니다.
  - 1명: **회의 결과(결정 사항, 내 할 일)**가 가장 중요하다고 했습니다. 이 응답자의 주 소통 수단은 수어입니다.
  - 1명: 한국어↔영어 혼합 회의 지원을 원했습니다.
  - ⚠ **ISEF는 사람 대상 조사에 사전 IRB 승인이 필요합니다.** 이 자료를 "연구 데이터"로 쓸지, "배경/동기"로만 언급할지 KSEF/ISEF SRC에 확인하세요.
- 수어가 제1언어인 사람에게 한국어 자막은 제2언어입니다. 그래서 자막과 수어를 함께 제공하는 데 의미가 있습니다. [출처 필요: 농인의 문해력이나 제1언어 관련 연구]

### 3.2 기존 연구와 빈틈 (관련 연구 섹션과 연결)
- 실시간 자막 앱(예: 응답자가 쓰는 '티로', Zoom/Teams 자막): 화자 구분과 겹치는 발화 처리가 약합니다. 인터뷰 근거입니다.
- 수어 아바타 연구: 얼굴 표정을 넣으면 이해도가 오른다는 결과가 있습니다[R-Kacorri2014, R-Huenerfauth2011]. 규칙 기반 아바타는 문장 안 강도나 속도 조절이 부족하다는 지적이 있습니다(JASigning 리뷰).
- 한국수어에서 비수지 표현만 분리해 농인 이해도를 측정한 연구는 찾지 못했습니다. README 조사 결과입니다.
- 강도(강조)를 수어 동작으로 표현하는 규칙은 ASL 언어학에서 측정되었습니다[R-Aonuki2019, R-Wilbur2012]. 실시간 아바타에 적용한 예는 찾지 못했습니다.

### 3.3 이 연구의 기여 (사실 목록, 문장은 직접). **중심은 1번 양방향 안경 시스템이고, 2~4번은 각 안경의 기능입니다.**
1. **양방향 안경 시스템:** 농인용 안경(표시)과 청인용 안경(카메라 + 표시)의 역할 분담, 노트북 1대가 두 안경을 다루는 구조, 최신 프레임만 보내는 Wi-Fi 화면·영상 전송, 접은 돋보기 + 하프 미러 광학 계산(상 거리 1.5 m = 대화 거리), 파라메트릭 3D 프린팅 부품
2. **농인용 안경 ① 음성 → 화자별 자막:** STT 엔진, 소음 제거, 겹침 분리, 목소리 화자 인식을 **같은 조건에서 비교한 벤치마크**로 설계를 결정 (한국어·영어, 소음 2종, SNR 4단계)
3. **농인용 안경 ② 수어 아바타:**
   - 공개 데이터로 구축한 **수어 사전** (ASL Citizen 2,731개, KSL 6,174개 = AI-Hub 3,022개 + 공유마당 3,152개)
   - 한국수어 문법서와 ASL 문법 근거에 맞춘 **문장 비수지 표지**(의문, 부정, 조건, 명령 등)와 표지가 적용되는 범위 규칙
   - 정도 부사와 목소리 운율에서 **강도를 추정**하고, 언어학 측정 결과(멈춤, 경로 크기, 입 모양)에 맞춰 수어 동작을 바꾸는 방법
4. **청인용 안경: 수어 → 텍스트 인식** (키포인트 Transformer, 처음 보는 수어자 기준 평가) 및 **청인 안경 카메라 시점 시뮬레이션** (저해상도, 거리, 머리 흔들림, 옆 각도). 시뮬레이션 결과가 카메라 설계(정면, 10° 아래, 프레임별 보정)의 근거가 됩니다.

---

## 4. 관련 연구 재료 (주제별, [R-x]는 아래 참고문헌 키)

| 주제 | 핵심 내용 | 출처 |
|---|---|---|
| 농인의 수어 시선 | 시선의 80% 이상이 얼굴에 머묾 | R-Emmorey2009, R-Muir2005 |
| 아바타 얼굴 표정 | 얼굴 표현을 넣으면 이해도가 유의하게 상승(p<10⁻⁶) | R-Kacorri2014 |
| 아바타 표정 부작용 | 의문 표정이 화난 얼굴처럼 보여 이해도 하락 | R-Huenerfauth2011 |
| 입모양(mouthing) | 없거나 어긋나면 가장 거슬림(N=317), 넣으면 이해도 상승 | R-Kipp2011, R-Lacerda2023 |
| 아바타 스타일 | 실사와 단순화 스타일 간 판독 차이 없음 | R-AdamoVillani2016 |
| 최소 시각 정보 | 손·얼굴 27개 점만으로 수어 소통 가능 | R-Tartter1981 |
| 화질 우선순위 | 얼굴 > 손 > 몸 | R-Cavender (MobileASL) |
| 수어 강도 | 시작·끝 멈춤 길어짐, 경로 커짐, 이동 속도는 빨라지지 않음 | R-Aonuki2019 |
| 수어 강도 | 늦은 출발, 미간 찌푸림, 고개 기울임, 입이 이동 시작과 함께 열림. VERY는 ASL 강조 표현이 아님 | R-Wilbur2012 |
| 수어 강도(고전) | 강조는 수어 동작의 변형 | R-Klima1979 |
| 수어 운율 | 문장 끝 수어는 손을 떼는 동작이 느려지고 끝 자세가 길어짐(+약 40%) | R-Tyrone2010 |
| 한국수어 운율·부사 | 수동의 속도·강세·반복이 부사적 의미를 냄(표 2-19), 크기·빠르기 변화와 비수지로 부사 의미 표현(p.211), {양쪽볼부풀림} | R-NIKL2021 |
| 한국수어 문법 개관 | 형용사 변용(강세, 반복) 등 선행 연구 정리 | R-NIKL2018 |
| ASL 문법 규칙 | SVO 기본, 시간어 앞, 의문사 끝, 부정 고갯짓이 미치는 범위 | R-Lifeprint |
| ASL 대명사 | he/she/her/him은 옆을 가리킴, this는 아래를 가리킴 | R-Gallaudet2005 |
| 말과 함께 나오는 제스처 | 박자 제스처는 음향 신호를 따름, 음성과 텍스트의 역할 분담 | R-Kucherenko2020, R-Windle2024 |
| Move-Hold 모델 | 수어는 멈춤-이동-멈춤 구조 | R-Liddell1989 |
| 고립 수어 인식 벤치마크 | ASL Citizen: 수어자가 겹치지 않는 공식 분할, 2,731단어 | R-Desai2023 |
| 시퀀스 모델 | Transformer 인코더 | R-Vaswani2017 |
| 키포인트 추적 | OpenPose(AI-Hub 제공) ↔ MediaPipe Holistic(실시간 카메라) | R-Cao2019, R-MediaPipe |
| 자막 안경 (연구) | AR HMD에서 화자 옆 말풍선 자막, 그룹 대화에서 DHH가 기존 자막보다 선호 | R-Peng2018 (SpeechBubbles) |
| 자막 안경 (연구) | 54 g 3D 프린팅 안경형 디스플레이, 최대 15시간 자막, 설문 501명 + DHH 24명 | R-Olwal2020 (Wearable Subtitles) |
| 자막 안경 (제품) | 스마트폰 연결 AR 안경(Nreal)에 대화 자막, 화자 구분 | R-XRAI (2022) |
| 자막 안경 (국내 제품) | 엑스퍼트아이엔씨, CES 2025, 공연 자막·번역, 청각장애인·외국인 대상 | R-ExpertAI |
| 수어 안경 (양방향 통역) | 농인이 AR 안경 + 스마트폰으로 911 상담원과 ASL↔영어 통역, 상담원 말은 3D 아바타 수어로. **안경은 농인만** | R-Guo2023 (Sign-to-911) |
| 수어 안경 (1인칭 인식) | 농인이 쓴 안경의 카메라 3개로 자기 손·얼굴을 찍어 ASL→영어, 흔들림 보정 모듈, 처음 보는 사용자 WER 16.98%, 농인 14명 평가. **안경은 농인만** | R-Cai2025 (SignGlass, `참고문헌/3746059.3747782.pdf`) |

- **VoVi의 차별점 (위 연구들과 비교):** 자막 안경은 모두 청인 → 농인 한 방향입니다. 수어 안경 연구는 농인 한 사람만 안경을 씁니다. VoVi는 **농인과 청인이 모두 안경을 쓰고 역할을 나눕니다**(농인용 = 표시, 청인용 = 상대를 찍는 카메라 + 표시). 그래서 수어를 **대화 상대의 머리에 달린 카메라 시점**에서 인식하며, 이 시점의 인식 성능을 잰 연구는 찾지 못했습니다(2026-11-19 검색 기준).

---

## 5. 방법 재료 (시스템 설계)

### 5.1 전체 파이프라인
```
[청인 → 농인]
마이크 → 에너지 VAD(음성 구간 검출) → STT → 텍스트 정규화
   ├─ 화자 판정: 카메라 FaceMesh 입 움직임 + 목소리 화자 인식(CAM++, 등록자 이름 / Speaker A·B)
   ├─ 문장 유형 판별 (형태소 분석) → 비수지 표지
   ├─ 글로스 변환 (사전 검색, 동의어, 지문자, 글자 카드)
   ├─ 강도 추정 (정도 부사 + 목소리 운율) → 동작 크기·멈춤·표정
   └─ 수어 플레이어 → SVG 아바타 렌더러 → HUD 화면
        (카메라 / 투명 / 패스스루 / 안경 모드) → [Wi-Fi JPEG] → 농인용 안경

[농인 → 청인]
청인용 안경 카메라(XIAO ESP32S3 Sense) 또는 노트북 카메라 → [Wi-Fi JPEG]
   → MediaPipe Holistic (15 fps) → 어깨 기준 정규화 → 손 든 구간으로 수어 분할
   → ONNX Transformer 분류 → 글로스 텍스트 → 청인용 안경 화면 (+ 농인 화면에 "내 수어 ▶ 인식 결과")
```
- **장비:** Intel Core i7-7820HQ (4코어), GPU 없음, macOS. 출처: `results/stt/*/metadata.json`. 수어 인식 학습만 Google Colab GPU에서 했습니다.
- **주요 소프트웨어:** Python 3.12, faster-whisper 1.2.1, sherpa-onnx 2.0.1, MediaPipe 0.10.21, kiwipiepy, PyTorch(학습), onnxruntime(실시간 추론), OpenSCAD 2026.10.11(CAD), Arduino ESP32 코어(펌웨어)

### 5.2 음성 인식
- **VAD:** 30 ms 프레임 에너지 기반이고, 소음 바닥값을 추적해 +10 dB 이상이면 음성으로 봅니다. 700 ms 침묵이면 구간 종료, 최대 15 s입니다. 코드: `vovi_hud/audio.py`
- **STT 기본값 (언어별):**
  - 한국어: SenseVoice-Small int8 (sherpa-onnx)
  - 영어: Whisper small.en (faster-whisper int8)
  - 근거는 7.1 STT 실험과 7.6 억양 테스트입니다.
- **한국어 후처리:** SenseVoice가 조사와 어미를 띄어 쓰는 문제("회의 는 시작 합니다")를 Kiwi 띄어쓰기 교정으로 바로잡습니다.
- **오인식 필터:**
  - 짧은 소음에서 자주 나오는 환각 문구 제거
  - 바이어스 프롬프트(회의 단어 목록)를 그대로 되풀이한 출력 제거(70% 이상이 프롬프트 단어)
  - 'The.', 'Um.' 같은 군말만 있는 출력 제거

### 5.3 수어 사전 (데이터셋별)
| 언어 | 출처 | 규모 | 처리 |
|---|---|---|---|
| ASL | ASL Citizen [R-Desai2023] (83,399개 영상, 2,731개 단어, 52명) | **2,731개 클립**. 추적 점수 0.3 미만 21개는 앱에서 제외해 **2,710개 사용** | 단어마다 후보 영상 최대 3개를 MediaPipe Holistic으로 추적하고, 점수(어깨·손·얼굴이 모두 보인 프레임 비율)가 가장 높은 영상을 선택. 손이 없는 앞뒤 프레임은 잘라냄. FaceLandmarker로 표정 블렌드셰이프 52개 추출 |
| KSL | AI-Hub 수어 영상 [R-AIHub] (단어 3,000개, 문장 2,000개, OpenPose 키포인트) | **3,022개** (단어 2,771개 + 문장에서 잘라낸 251개) | 형태소 라벨로 수어 구간을 잘라냄. 손이 잡힌 비율이 높은 수어자 선택 |
| KSL | 공유마당 「일상생활 수어」 3,701개, 「전문용어 수어」 2,162개 [R-Gongu2022], CC BY | **3,152개** (변환 완료, 2026-11-18). KSL 사전 합계 **6,174개** (`data/signs/_index.json`) | 1080p 정면 영상을 Holistic과 FaceLandmarker로 추적. 추적 점수는 대부분 0.45~0.72(`logs/gongu_conv_*.log`), 일부 0.2대. 모든 프레임에서 표정 추출 |

- **사전에 없는 단어 처리:**
  - 고유명사는 지문자로 표현합니다.
  - 그 밖의 단어는 글자 카드로 보여 줍니다.
  - 동의어 표를 씁니다. 예: 질문 → 묻다, glad → HAPPY.
  - ASL 대명사는 가리키기(IX)로 표현합니다[R-Gallaudet2005]. 형식상의 주어 it("It is hot")은 수어로 하지 않습니다.

### 5.4 문장 문법 비수지 표지
- **KSL** [R-NIKL2021, 4장·2장]:

  | 문장 유형 | 비수지 표지 |
  |---|---|
  | 평서 | 고개 끄덕임 |
  | 설명의문 | 눈썹 올림, 눈 크게 |
  | 판정의문 | + 턱 당김 |
  | 명령 | 동작 1.2배 |
  | 청유 | 고개 숙임 |
  | 감탄 | 눈 크게, 입 동그랗게 |
  | 부정 | 고개 젓기, 손보다 0.4 s 먼저 시작 |
  | 조건 | 눈썹 올림 + 0.35 s 휴지 |

- **ASL** [R-Lifeprint]: 시간어를 앞으로 보내고 의문사를 끝으로 보냅니다.
  - **고개 젓기 범위:** 부정어부터 그 절의 끝까지만 젓습니다. 예: "We are not meeting today" → TODAY WE (젓지 않음) / NOT MEETING (젓기)
  - **의문사 미간 찌푸림 범위:** 수어가 4개 이상인 긴 의문문에서는 마지막 두 수어에만 적용합니다.
  - 코드와 테스트: `vovi_hud/sign/grammar.py`, `player.py`, `tests/test_asl_scope.py`

### 5.5 강도(강조) 표현
- **강도 추정:**
  - **텍스트:** 정도 부사(엄청/너무/진짜, very/really 등)는 ×1.35, 약화어(조금/약간, a little 등)는 ×0.7을 바로 다음 수어에 적용합니다. 정도 부사 자체는 수어로 하지 않습니다. 근거: ASL에서 VERY는 강조 표현으로 쓰이지 않음[R-Wilbur2012]. 겹쳐 쓰면 곱하고, 범위는 0.6~1.7입니다.
  - **목소리:** 단어별 소리 크기(90번째 백분위수), 음높이(F0 중앙값, 반음 단위), 늘여 말한 정도(글자당 초)를 같은 문장 안에서 비교합니다(중앙값/MAD 기반 z점수).
    - 계산 전에 Theil–Sen 기울기[R-Sen1968]로 문장 전체가 시작에서 끝으로 내려가는 추세를 빼서, 첫 단어가 늘 강조로 잡히는 문제를 막습니다.
    - 문장 끝 단어가 길어지는 현상은 제외합니다.
    - 단어가 4개 이상일 때만 계산하고, 수어를 키우는 방향으로만 씁니다.
  - **문장 전체:** 직전 5문장 이상(1 s 이상인 발화만)의 중앙값보다 6 dB 이상 크게 말하면 문장 전체를 키웁니다.
- **수어 동작 변경** (`vovi_hud/sign/timing.py`):
  - **구간 찾기:** 손목 속도로 시작 멈춤과 끝 멈춤 프레임을 찾습니다. 손목 높이로 '손을 든 구간'을 정하고, 그 앞 40%와 뒤 40%에서 가장 느린 프레임을 고릅니다.
  - **ASL 강조:**
    - 시작·끝 멈춤 +0.22 s (최대 강도 기준, ⚠ **추정값**. 논문들이 효과 크기를 제시하지 않음)
    - 두 멈춤 사이의 경로 확대
    - 이동 구간 +30% (빨라지지 않음)
    - 근거: R-Aonuki2019
  - **ASL 표정:**
    - 강조: 입을 다물었다가 손이 출발할 때 엶, 미간 찌푸림, 눈 찡그림, 고개 기울임, 손 방향을 따라 머리 이동(R-Wilbur2012, R-Aonuki2019)
    - 약화: OO 입모양(Lifeprint)
  - **KSL 강조:** 동작 크기·길이 확대 + {양쪽볼부풀림}[R-NIKL2021]. ASL의 멈춤 결과는 적용하지 않습니다.
    - **볼 부풀림 그리기:** 얼굴 윤곽선을 코 아래부터 턱까지 바깥으로 늘립니다(입 높이에서 가장 넓고, 정점에서 한쪽 약 7.2~7.4 SVG 단위). 고정 거리로 밀어내지 않고 윤곽을 비율로 키워서 아래 얼굴이 둥근 U자로 유지됩니다. 볼 위에 주름이 생기지 않도록 최대 곡률을 3.5/r로 제한했습니다(처음 6.8/r → 5.0/r → 3.5/r). 코드와 비교: `vovi_hud/sign/svgrender.py`, `tests/test_cheek.py`, `results/svg/cheek_puff_compare.html`
  - **문장 마지막 수어:** 끝 멈춤 +0.30 s, 손을 떼는 동작 ×1.4[R-Tyrone2010]. 그 뒤 0.5 s 동안 고정된 기본 자세로 돌아갑니다.

### 5.6 화자 표시
- **카메라:** MediaPipe FaceMesh(최대 4명)로 입 열림의 표준편차가 가장 큰 얼굴에 자막을 붙입니다.
  - 빠르게 움직이면 박스가 두 개 생기던 문제를 고쳤습니다. 같은 프레임에 사라진 얼굴과 나타난 얼굴을 같은 사람으로 이어 붙입니다.
- **목소리 (HUD에 연동 완료, 2026-11-18):**
  - 화자 임베딩은 CAM++ [R-Wang2023CAMpp]를 씁니다. 7.7에서 WeSpeaker ResNet34 [R-Wang2023WeSpeaker]보다 좋았기 때문입니다. 등록된 사람은 이름, 등록되지 않은 사람은 Speaker A/B…로 표시합니다.
  - 임베딩은 STT와 동시에 계산합니다. 기준값은 등록 0.55 / 세션 0.45이고, 7.7의 벤치마크와 회의 시뮬레이션으로 정했습니다.
  - 목소리 등록 데이터는 git에 올리지 않습니다(개인정보).

### 5.7 렌더러
- 자체 SVG 선화 렌더러입니다. 얼굴을 1.45배 확대합니다(R-Emmorey2009 근거).
- 렌더링 시간은 8.6 ms/frame입니다(README 측정값).

### 5.8 HUD 표시 모드 (`vovi_hud/app.py`, `--display`)
| 모드 | 내용 | 용도 |
|---|---|---|
| camera (기본) | 카메라 영상 위, 실제 얼굴 옆에 화자별 자막 + 수어 패널 | 노트북 시연 |
| transparent (`w` 키) | 검은 배경(투명 디스플레이에서는 검은색 = 투명), 카메라 영상 없음. `hardware/hud/HUD Design.jpg` 배치: 위쪽 화자 방향 화살표, 왼쪽 아래 화자 이름, 오른쪽 수어 아바타, 아래 자막. `--flip`으로 하프 미러 반사를 보정 | 투명 디스플레이, 빔 스플리터 |
| passthrough | 뒷면 카메라 영상을 화면이 차지하는 시야각만큼 잘라 실제 크기로 배경에 깔고, 카메라 위치 차이를 보정합니다. 노트북이 투명해 보입니다. 앞 카메라로 머리 위치를 추적해 시차를 줍니다(선택). 화면 밖 화자는 화살표 + 아래 자막 | 노트북으로 안경 경험 흉내 |
| glasses | 같은 HUD Design 화면을 안경 해상도(128 또는 240 px)로 그려 Wi-Fi로 전송. 노트북에는 픽셀을 키운 미리보기 | 안경 모듈 (5.10) |

- **안경 해상도 비교** (`hardware/glasses/display_128_vs_240.png`): 자막, 화살표, 화자, 표정은 128×128과 240×240 모두에서 읽힙니다. **손 모양은 128에서 뭉개지고 240에서 손가락이 보입니다.** 그래서 240급 디스플레이를 골랐습니다(정성 비교).

### 5.9 수어 인식 (수어 → 텍스트, `vovi_recog/`)
- **과제:** 고립 수어(단어 하나씩) 인식입니다. 문장 단위 연속 수어 인식은 하지 않습니다.
- **ASL 데이터** [R-Desai2023]: ASL Citizen에서 단어 100 / 300 / 500개를 골랐습니다(작은 세트가 큰 세트에 포함). 모든 영상을 MediaPipe Holistic으로 추적해 키포인트로 저장했습니다(`data/aslc_recog/asl_kp_*.npz`).

  | 세트 | 영상 수 | 프레임 수 | train / val / test 영상 |
  |---|---|---|---|
  | 100 | 3,082 | 124,614 | 1,474 / 377 / 1,231 |
  | 300 | 9,169 | 376,448 | 4,382 / 1,133 / 3,654 |
  | 500 | 15,289 | 627,546 | 7,320 / 1,884 / 6,085 |

  - 분할은 ASL Citizen 공식 분할입니다. **test 수어자 11명(P6, P9, P15, P17, P18, P22, P35, P42, P47, P48, P49)은 학습에 나오지 않습니다.**
- **입력 (프레임당, 15 fps):**
  - 어깨 중점을 원점, 어깨 너비를 단위로 정규화합니다(영상 전체 중앙값).
  - 상체 포즈 점 19개(x, y)
  - 주로 쓰는 손과 다른 손: 위치(x, y, z), 손 모양(손목 기준 상대 좌표를 손 크기로 나눔), 손 검출 여부
  - 얼굴: 블렌드셰이프 52개 + 고개 yaw/pitch/roll. 비교 실험에서는 뺐습니다(`--no-face`).
  - 움직임: 몸과 손 위치의 프레임 간 변화
  - 왼손잡이 수어자는 좌우를 뒤집어 주로 쓰는 손이 항상 0번 채널이 되게 했습니다. 더 많은 프레임에서 검출된 손을 주로 쓰는 손으로 봅니다.
- **모델:** 선형 층 → Transformer 인코더 [R-Vaswani2017] 4층(d=256), 64프레임으로 다시 샘플링 → 마스크 평균 풀링 → 단어 분류. 80 에포크, 배치 128, lr 0.001입니다.
  - 증강: 회전, 크기, 이동, 속도(무작위 자르기 후 다시 샘플링), 손 지우기
  - val top-1이 가장 높은 체크포인트를 test에서 **한 번만** 평가했습니다.
  - 학습: Colab GPU(`notebooks/train_recog_colab.ipynb`), 세트당 2~10분. 추론: ONNX(onnxruntime), CPU에서 수어 하나당 6 ms
- **실시간 분할** (`vovi_recog/live.py`):
  - ASL Citizen 영상의 98%는 첫 프레임과 마지막 프레임에 손이 없습니다(화면 아래에 내려 둠). 수어 중간 프레임의 85%에서는 손이 잡힙니다.
  - 그래서 손이 보이고 손목이 어깨선 아래 1.3 어깨 너비보다 위에 있으면 수어 시작으로 봅니다. 0.5 s 동안 그런 손이 없으면 수어 끝으로 봅니다. 앞뒤로 빈 프레임 3개를 붙입니다(학습 클립과 같게).
  - 5프레임보다 짧거나 top-1 확률이 0.2보다 낮으면 표시하지 않습니다.
- **머리에 쓴 카메라 대응** (청인 안경 카메라용):
  - `--stabilize`: 어깨 중점, 어깨선 각도, 어깨 너비를 영상 전체가 아니라 **프레임마다** 맞춥니다. 머리 흔들림이 만드는 입력 오차가 0.047 → 0.015 어깨 너비로 줄었습니다.
  - `--jitter-aug`: 학습할 때 프레임마다 카메라 흔들림을 넣습니다.
  - 두 설정은 모델 메타데이터에 저장되고, 실시간 인식기가 같은 설정을 씁니다. 이 두 모델(t500_noface_jit, t500_noface_stab)은 Colab 2차 학습 대상이고, 결과는 아직 없습니다.
- **KSL 데이터** (`vovi_recog/ksl.py`, 진행 중):
  - 단어 목록: AI-Hub 단어 중 공유마당에도 있는 **882개**
  - **train = AI-Hub** 「수어 영상」 단어 키포인트입니다. REAL 수어자, 카메라 5방향(정면, 위, 아래, 왼쪽, 오른쪽), OpenPose BODY_25 + 손 + 얼굴 [R-Cao2019]. OpenPose 점을 MediaPipe 포즈 번호로 옮겼습니다(코, 눈, 귀, 입꼬리, 어깨, 팔꿈치, 손목. 새끼·검지·엄지 점은 손 키포인트에서 가져옴). OpenPose는 2D라 z는 모두 0으로 두었고, 실시간 인식기도 z를 0으로 맞춥니다.
  - **val / test = 공유마당** 영상(879개)입니다. 다른 수어자이고, 실시간 카메라와 같은 MediaPipe로 추적합니다. 단어를 고정 해시로 반씩 나눴습니다. 그래서 **학습에 없던 수어자와 추적기**에서 정확도를 잽니다.
  - 얼굴 채널은 없습니다(`--no-face`).
  - AI-Hub 수어자를 1명, 2명, … 늘려 가며 **학습 수어자 수에 따른 정확도**를 봅니다. 파일 이름은 `ksl_kp_<단어 수>_s<수어자 수>.npz`이고, 노트북은 `notebooks/train_ksl_colab.ipynb`입니다. 수어자 REAL01은 5,020개 클립으로 변환했고, REAL02부터는 AI-Hub API로 내려받으면서 변환합니다(약 5.4 GB/명).

### 5.10 안경 디스플레이 모듈 (`hardware/glasses/`)
- **광학 구조:** 한쪽 눈용입니다. 접은 돋보기 + 하프 미러 방식입니다.
  ```
  [LCD] ──a──▶ [45° 거울] ──b──▶ [볼록렌즈 f] ──c──▶ [45° 하프 미러] ──▶ 눈 (바깥 풍경은 그대로 통과)
  ```
- **설계값** (`optics/optics.py`, 얇은 렌즈 근사):

  | 항목 | 값 | 이유 |
  |---|---|---|
  | 디스플레이 | 1.69" IPS LCD 240×280 (ST7789), 화면 27.97×32.63 mm | 손가락이 보이는 240급 해상도(5.8) |
  | 렌즈 | 유리 양볼록 Ø50 mm, f 약 110 mm (구매품) | 얼굴과 부딪히지 않는 광축 위치에서 필요한 지름 확보 |
  | 상이 떠 보이는 거리 | 1.5 m | 대화 상대를 보면서 초점을 옮기지 않고 읽기 |
  | 디스플레이 → 렌즈 거리 | 102.5 mm (a 79.5 + b 23) | d = f·V/(f+V) |
  | 시야각 | 15.4~15.5°, 15.4 px/° | 구글 글래스(약 15°) 수준 |
  | 거울 / 하프 미러 | 아크릴 1 mm 42×35 mm / 아크릴 50:50 3 mm 25×20 mm, 눈 앞 30 mm | 광선 묶음을 모두 받는 최소 크기 + 여유 |

- **설계 중 찾은 제약:**
  - **초점 민감도:** 디스플레이가 렌즈 쪽으로 1 mm만 움직여도 상의 거리가 1.3 m ↔ 1.8 m로 바뀝니다. 그래서 디스플레이 받침이 미끄러지고 나사로 고정되게 했습니다.
  - **얼굴 간섭:** 하우징 안쪽 벽이 얼굴 바깥에 있으려면 광축이 눈에서 옆으로 멀어집니다. 그러면 렌즈 → 눈 거리가 길어져 더 큰 렌즈가 필요합니다.
  - **하프 미러 고정:** 위아래를 막대로 잡으면 정면 시야를 가립니다(렌더링에서 확인). 그래서 바깥쪽 세로 모서리만 잡게 바꿨습니다.
- **양쪽 눈:** 두 화면이 1.5 m에서 겹치도록 각 화면을 코 쪽으로 옮깁니다(IPD 63 mm → 1.2°, 240 px에서 17 px). 십자선 보정 모드로 눈마다 좌우, 상하, 회전을 맞춥니다. 사람 눈은 상하 어긋남을 거의 맞추지 못해서 상하를 먼저 맞춥니다.
- **안경 2개 동시 운용:** 노트북 1대가 두 안경을 함께 다룹니다.
  - 농인용: 자막, 수어 아바타, 화자, 화자 방향 + "내 수어 ▶ 인식 결과"
  - 청인용(XIAO ESP32S3 Sense 카메라): 카메라 영상을 노트북으로 보내고, 상대(농인)가 한 수어를 글자로 받습니다. 최신 단어는 크게, 이전 2개는 작게 보여 줍니다.
- **무선 전송:** TCP로 JPEG 한 장 + 응답(ack)을 주고받습니다. 응답을 받은 뒤 가장 최신 프레임만 보내므로, 링크가 느려도 지연이 쌓이지 않고 프레임 수만 줄어듭니다. 카메라도 "최신 프레임 잡기" 모드로 같은 방식입니다.
- **하드웨어:** XIAO ESP32S3(농인용) / XIAO ESP32S3 Sense(청인용), 3.7 V 500 mAh LiPo(602535, 보호회로 포함), 슬라이드 스위치 SS-12F15(0.5 A), M2×6 접시머리 셀프태핑 나사. 두 디스플레이는 SPI 버스 하나를 CS 핀만 나눠 씁니다.
- **3D 프린팅:** OpenSCAD 파라메트릭 부품입니다(하우징, 뚜껑, 디스플레이 받침, 하프 미러 클램프, 전자부품 포드, 카메라 포드, 안경테, 벤치 테스트 지그, 공차 시험판). 지지대 없이 출력되게 설계했습니다. Bambu Lab X1 Carbon 기준 판 8장, 약 12~16 h, 약 420 g(추정)입니다.
- **현재 상태:** 부품은 모두 주문했습니다(2026-11-18). 펌웨어는 XIAO ESP32S3용으로 컴파일까지 확인했고, 하드웨어에서는 아직 시험하지 않았습니다. 출력·조립·착용 시험도 아직입니다.

---

## 6. 실험 설계 재료 (실험마다: 목적 / 데이터 / 조건 / 지표)

| # | 목적 | 데이터 | 조건 | 지표 |
|---|---|---|---|---|
| E1 | 어떤 STT가 소음에 강한가 | Zeroth(ko) 457개 중 20~40개, FLEURS ko/en 40개, LibriSpeech test-clean 40개 | 엔진 × 소음(DEMAND 회의실 OMEETING / 카페 PCAFETER) × SNR(깨끗함, 20, 10, 5, 0 dB), 음량 −20 dBFS로 맞춤 | CER/WER (95% 부트스트랩 신뢰구간), RTF |
| E2 | 소음 제거기를 앞에 붙이면 도움이 되나 | Zeroth, FLEURS 40개 | none / spectral / GTCRN / DPDFNet2 / 원음 혼합(α 0.3, 0.6) | CER, RTF |
| E3 | 두 사람이 겹쳐 말할 때 화자별 자막 정확도 | Zeroth(다른 화자 짝), FLEURS 40쌍 | 겹침 0/25/50/100%, SIR 0 dB; 시스템 none / vad / Conv-TasNet / gated(겹침 감지 시만 분리) / oracle | cpCER(화자별), bagCER, 겹침 감지 P/R/F1 |
| E4 | 실시간인가 | 실제 마이크 발화 (한국어, 2026-11-17) | SenseVoice | 발화 종료 → 자막 / 수어 시작 시간 |
| E5 | 사전으로 얼마나 표현되나 | 테스트 문장 KSL 8개, ASL 8개 | — | 수어로 나온 토큰 / 전체 토큰 |
| E6 | 한국어 억양 영어 | macOS TTS Samantha(en_US) vs Yuna(ko_KR) | SenseVoice vs Whisper small.en | 정성 비교 |
| E7 | 화자 인식 | Zeroth, LibriSpeech (화자당 8개 발화) | CAM++ vs WeSpeaker, 2 s / 4 s / 전체 길이 | EER, 닫힌 집합 top-1, 열린 집합 정확도 |
| E8 | 수어 단어 인식 (ASL) | ASL Citizen 100/300/500개 단어 (서로 포함 관계) | 수어자가 겹치지 않는 공식 분할, 얼굴 채널 있음 / 없음 | test top-1/top-5 (95% Wilson 신뢰구간) |
| E9 | 실시간 인식처럼 쓰면 어떤가 | E8 test 영상 600개 (처음 보는 수어자) | 프레임 단위로 넣고 사이에 쉬는 구간, 실시간 분할 + 표시 기준값(확률 0.2/0.35, 최소 5/8프레임) | 정답률, 표시한 결과 중 정답 비율, 결과 없음, 결과 2개 이상 |
| E10 | 청인 안경 카메라 시점에서도 인식되나 (시뮬레이션) | E8 test 영상 600개, 모델 t500_noface | 원본 / 320 px + JPEG 품질 40 / 0.6배 거리 / 둘 다 / 머리 흔들림 / 옆 15°·30° / 최악 조합 | top-1/top-5 (Wilson 신뢰구간), 손 검출 프레임 비율 |
| E11 | (진행 중) KSL 인식, 학습 수어자 수에 따른 정확도 | train AI-Hub 수어자 1명, 2명, … / val·test 공유마당 (다른 수어자, 다른 추적기) | 단어 100 / 300 / 880개 | top-1/top-5 |

- 재현 명령: README의 `vovi_eval` 절. 원자료는 `per_utt.csv`, 설정과 장비 정보는 `metadata.json`에 있습니다.

---

## 7. 결과 재료 (수치만, 해석은 8장)

### 7.1 E1 STT 비교 (`results/stt/pilot_norm`, `en_pilot`, `denoise_v1`)
**한국어 (Zeroth, CER, n=20):**
| 엔진 | 깨끗함 | 회의 0 dB | 카페 0 dB | RTF |
|---|---|---|---|---|
| SenseVoice | **1.9%** [0.9, 3.1] | **22.4%** [17.5, 28.8] | **27.8%** [20.0, 37.1] | 0.064 |
| Whisper small | 11.3% [6.9, 16.9] | 47.9% [40.2, 56.7] | 58.4% [47.9, 70.8] | 0.40~0.87 |
| Zipformer(스트리밍) | 81.7% | 87.8% | 95.8% | 0.20 |

**한국어 SenseVoice (n=40, `denoise_v1`, 소음 제거 없음):**
| 데이터 | 깨끗함 | 회의 5 dB | 회의 0 dB | 카페 5 dB | 카페 0 dB |
|---|---|---|---|---|---|
| Zeroth | 1.9% | 8.6% | 23.4% | 9.2% | 26.7% |
| FLEURS | 8.1% | 11.1% | 18.1% | 11.4% | 22.0% |

**영어 (n=40, 회의 소음, WER):**
| 데이터 | 엔진 | 깨끗함 | 5 dB | 0 dB | RTF |
|---|---|---|---|---|---|
| FLEURS-en | SenseVoice | 9.0% | **15.9%** | **29.3%** | 0.07 |
| | Whisper small | 9.5% | 16.7% | 49.3% | 0.24 |
| | Whisper small.en | **5.9%** | 17.8% | 43.5% | 0.30 |
| LibriSpeech | SenseVoice | 3.5% | 7.3% | **15.7%** | 0.08 |
| | Whisper small | 4.3% | 9.1% | 24.7% | 0.42 |
| | Whisper small.en | 3.4% | 7.7% | 25.6% | 0.48 |

### 7.2 E2 소음 제거 (`results/stt/denoise_v1`, `blend_v1`, SenseVoice)
- **GTCRN은 오히려 나빴습니다:**
  - Zeroth 회의 0 dB: 23.4% → **48.0%**
  - 카페 0 dB: 26.7% → **48.3%**
  - FLEURS 회의 0 dB: 18.1% → 30.8%
- 깨끗한 음성에서는 차이가 없었습니다(1.9 → 2.0%).
- 원음 혼합(α)과 DPDFNet2의 세부 수치는 `blend_v1/summary.csv`에 있습니다(직접 표로 옮기세요).

### 7.3 E3 겹치는 발화 (`results/overlap/ovl_v1/summary.csv`, SenseVoice, cpCER)
| 데이터 | 시스템 | 겹침 0% | 25% | 50% | 100% |
|---|---|---|---|---|---|
| Zeroth | none (한 줄) | 85.6% | 81.2% | 74.9% | 59.2% |
| | vad (턴 분할) | (summary 참고) | | | |
| | Conv-TasNet (항상 분리) | 29.4% | 26.6% | 28.4% | 22.8% |
| | **gated** (겹칠 때만 분리) | **7.0%** | 23.4% | 24.0% | 26.8% |
| FLEURS | none | 86.2% | 81.7% | 74.6% | 62.2% |
| | Conv-TasNet | 29.2% | 26.2% | 22.4% | 23.4% |
| | gated | 18.9% | 22.8% | 21.2% | 21.7% |
| | vad | 18.5% | 39.0% | 48.8% | 60.6% |
| | oracle (따로 녹음) | 9.9% | | | |

- **겹침 감지**(pyannote segmentation-3.0, P≥0.3): FLEURS 50% 겹침에서 F1 0.82, 잘못 감지한 시간은 분당 2.7 s입니다.
- **분리 속도:** Conv-TasNet RTF 약 0.5, gated 약 0.02~0.4 (겹침 비율에 따라 다름)
- ⚠ vad/gated의 턴→화자 배정은 정답 라벨을 썼습니다. HUD에서는 카메라로 배정한다는 가정입니다. 이 한계를 반드시 밝혀야 합니다.

### 7.4 E4 지연 (`logs/latency_20261117_233541.csv`, `_233848.csv`, n=26, SenseVoice, 한국어+영어 실제 발화)
- 발화 종료 → 자막: **중앙값 0.39 s** (STT RTF 중앙값 0.17)
- 발화 종료 → 수어 시작: **중앙값 0.55 s** (n=24)
- 같은 날 Whisper small.en은 발화 종료 → 자막이 7~10 s였습니다.
  - 단, 당시 수어 인식용 추출이 CPU 3코어를 쓰고 있어서 공정한 비교가 아닙니다.
  - 추출이 끝난 뒤 다시 측정해야 합니다.

### 7.5 E5 사전 커버리지
- **KSL 테스트 문장 8개:**
  - 동의어 처리와 문장 표현 조정 후 **26/26 토큰**이 수어로 나옵니다(조정 전 5/19).
  - '회의, 보고서, 점심, 준비, 같이, 정말'은 AI-Hub에 없었습니다. 공유마당 추가 후 회의·보고서·준비·정말·같이·공부·그녀·여러가 확보됩니다. '날씨'는 두 데이터 모두에 없습니다.
- **ASL 테스트 문장 8개: 32/32**

### 7.6 E6 억양 (정성)
| 음성 | SenseVoice | Whisper small.en |
|---|---|---|
| 미국 영어 TTS | 정확 | 정확 |
| 한국어 억양 TTS | '.' (인식 실패) | 거의 정확 |
| 실제 발표자 목소리 (한국어 화자) | 대체로 정확, 지연 0.2~0.55 s | 정확 |

### 7.7 E7 화자 인식 (`results/speaker/spk_v1/summary.csv`, `session_sim.md`)
**검증과 식별 (화자당 8개 발화, 등록은 전체 길이 발화 1개, 질의는 2 s / 4 s / 전체):**
| 모델 | 데이터 (화자 수) | EER 2 s | EER 4 s | EER 전체 | top-1 2 s | top-1 전체 | 열린 집합 2 s |
|---|---|---|---|---|---|---|---|
| CAM++ | Zeroth (10) | 1.4% | 0.0% | 0.0% | 100% | 100% | 97.1% |
| CAM++ | LibriSpeech (40) | 1.4% | 1.1% | 0.4% | 98.9% | 99.6% | 85.7% |
| WeSpeaker ResNet34 | Zeroth (10) | 11.4% | 3.0% | 1.4% | 81.4% | 98.6% | 68.6% |
| WeSpeaker ResNet34 | LibriSpeech (40) | 8.6% | 6.1% | 5.7% | 80.4% | 91.1% | 59.3% |

- EER 지점의 기준값(CAM++)은 0.32~0.71로 데이터셋과 발화 길이에 따라 달랐습니다.
- 계산 시간은 발화 하나당 약 0.3 s였습니다(CPU 경합 상태). HUD에서는 STT와 동시에 계산합니다.

**회의 상황 시뮬레이션 (CAM++, Zeroth 10명 중 3명 등록, 1.5~4 s 발화 70개):**
| 등록 / 세션 기준값 | 등록자 정확도 | 미등록자를 다른 사람 이름으로 | 미등록 묶음 순도 | 묶음 수 (실제 7) |
|---|---|---|---|---|
| 0.40 / 0.40 | 0.90 | 0.61 | 0.84 | 6 |
| 0.50 / 0.45 | 0.90 | 0.12 | 0.90 | 9 |
| **0.55 / 0.45 (채택)** | 0.90 | 0.00 | 1.00 | 8 |
| 0.60 / 0.50 | 0.90 | 0.00 | 1.00 | 9 |

- 한계: Zeroth는 화자가 10명뿐입니다. 낭독 음성이고, 겹치는 발화는 없습니다.

### 7.8 강도 기능 동작 확인 (단위 테스트, `tests/test_intensity.py`)
- '오늘 덥다'를 기준으로 비교했습니다.

  | 입력 | 수어 길이 | 손목 이동 범위 |
  |---|---|---|
  | 오늘 조금 덥다 | 1.19 s | 1.05 |
  | 오늘 덥다 | 1.40 s | 1.49 |
  | 오늘 엄청 덥다 | 1.65 s | 2.02 |

  이 수치는 멈춤 규칙을 바꾸기 전 측정값이라 다시 재야 합니다.
- **목소리:** 한 단어만 4배 크게 한 합성 음성에서 그 단어만 강조로 잡혔고, 나머지는 1.0이었습니다. 2 dB씩 내려가는 문장(하강 추세만 있음)에서는 모두 1.0이었습니다.

### 7.9 E8 ASL 수어 인식 (`models/recog/summary.csv`, `models/recog/*/metrics.json`, test = 처음 보는 수어자 11명)
| 단어 수 | 얼굴 채널 | test top-1 [95% CI] | test top-5 | val top-1 | test 영상 수 | 학습 시간 |
|---|---|---|---|---|---|---|
| 100 | 없음 | **84.2%** [82.0, 86.1] | 95.9% | 91.3% | 1,231 | 1.9분 |
| 100 | 있음 | 78.7% [76.3, 80.9] | 93.9% | 91.3% | 1,231 | 2.2분 |
| 300 | 없음 | **82.4%** [81.1, 83.6] | 94.4% | 90.9% | 3,654 | 5.5분 |
| 300 | 있음 | 77.6% [76.2, 78.9] | 92.5% | 89.8% | 3,654 | 5.8분 |
| 500 | 없음 | **80.8%** [79.8, 81.8] | 94.0% | 87.9% | 6,085 | 9.2분 |
| 500 | 있음 | 74.2% [73.1, 75.3] | 91.1% | 87.5% | 6,085 | 9.8분 |

- 모든 단어 수에서 얼굴 채널을 **뺀** 모델이 test에서 4.8~6.6%p 높았습니다. val에서는 차이가 0.0~1.1%p였습니다.
- 그래서 HUD 기본 모델은 t500_noface입니다.
- ⚠ 신뢰구간은 영상을 독립으로 보고 계산했습니다. 실제로는 test 수어자가 11명뿐이라 수어자 간 변동이 더 클 수 있습니다.
- 그림: `models/recog/accuracy_vs_vocab.png`

### 7.10 E9 실시간 분할 시뮬레이션 (`vovi_recog/live.py` 문서 주석, test 영상 600개)
| 조건 | 정답 | 표시한 결과 중 정답 | 결과 없음 | 결과 2개 이상 |
|---|---|---|---|---|
| 영상 전체를 한 번에 분류 (기준) | 78.8% | — | — | — |
| 실시간 분할, 확률 ≥0.2, ≥5프레임 **(채택)** | **79.0%** | **84.5%** | 6.5% | 2.3% |
| 실시간 분할, 확률 ≥0.35, ≥8프레임 | 74.2% | 87.8% | 19% | — |

- 분류 시간은 수어 하나당 6 ms(CPU)였습니다.

### 7.11 E10 청인 안경 카메라 시점 시뮬레이션 (`results/recog_viewpoint/summary.csv`, 2026-11-18, t500_noface, 영상 600개)
| 조건 | top-1 [95% CI] | top-5 | 손 검출 프레임 | 원본 대비 |
|---|---|---|---|---|
| 원본 | **82.3%** [79.1, 85.2] | 92.8% | 44.7% | — |
| 320 px + JPEG | 80.2% [76.8, 83.2] | 93.0% | 44.7% | −2.2%p |
| 0.6배 거리 (약 1.5 m) | 80.2% [76.8, 83.2] | 92.5% | 44.6% | −2.2%p |
| 320 px + 0.6배 거리 | 75.3% [71.7, 78.6] | 89.7% | 42.4% | −7.0%p |
| 머리 흔들림 | 67.5% [63.7, 71.1] | 84.3% | 44.7% | −14.8%p |
| 옆 15° | 50.0% [46.0, 54.0] | 72.2% | 44.7% | −32.3%p |
| 옆 30° | 13.2% [10.7, 16.1] | 29.2% | 44.7% | −69.2%p |
| 320 px + 거리 + 흔들림 (현실적 최악) | 42.2% [38.3, 46.2] | 61.7% | 42.4% | −40.2%p |

- 조건 정의:
  - 저해상도·거리: 영상을 직접 바꾼 뒤 같은 Holistic 설정으로 다시 추적했습니다.
  - 흔들림: 키포인트에 프레임마다 느린 회전(sd 2°), 이동(화면의 sd 2%), 확대(sd 3%)를 넣었습니다. 머리 움직임처럼 저역 통과 필터를 걸었습니다.
  - 옆 각도: 3D 키포인트를 몸의 세로축으로 돌렸습니다.
- 원본 82.3%가 E8의 80.8%와 다른 이유: 600개 표본만 썼고, 시뮬레이션은 영상을 다시 내려받아 추적했습니다.
- 흔들림 대응(`--stabilize`, `--jitter-aug`, 5.9)을 적용한 모델의 같은 평가는 아직 없습니다.

### 7.12 E11 KSL 인식 (진행 중)
- 데이터: 단어 882개. AI-Hub REAL01 클립 5,020개, 공유마당 879개
- 학습 묶음: `ksl_kp_100_s01`, `ksl_kp_300_s01`, `ksl_kp_880_s01`
- 300단어·수어자 1명 묶음(train / val / test 영상 1,750 / 137 / 157)을 CPU에서 학습하고 있습니다(`logs/ksl_train300.log`). 에포크 43에서 공유마당 val top-1은 28.5%, top-5는 43.8%입니다. **중간값이므로 결과로 쓰지 마세요.**
- 수어자 REAL02는 내려받는 중입니다.

---

## 8. 논의 재료

### 8.1 해석 포인트 (직접 문장으로)
- SenseVoice가 한국어에서 정확도와 속도 모두 가장 좋았습니다. 그래서 착용형 기기처럼 저전력 환경에 유리합니다.
- 소음 제거기가 오히려 STT를 나쁘게 만든 이유를 추론해 볼 수 있습니다. 소음 제거 과정에서 음성 왜곡(artifact)이 생기고, 최신 STT는 이미 소음에 어느 정도 강합니다. 이것은 가설이므로 '추정'으로 써야 합니다.
- 항상 분리(Conv-TasNet)하면 겹침이 없을 때 오히려 손해를 봅니다(Zeroth 0%: 29.4% vs gated 7.0%). 그래서 **겹칠 때만 분리하는 gated 방식**이 실용적입니다.
- 영어 STT는 정확도뿐 아니라 **화자의 억양**까지 고려해 골라야 합니다. 원어민 벤치마크만으로는 부족합니다.
- 인터뷰의 요구(화자 구분, 겹침)와 E3·E7을 연결하세요.
- **얼굴 채널을 빼면 처음 보는 수어자에서 더 정확했습니다**(E8, 4.8~6.6%p). val 차이는 거의 없어서, 얼굴 블렌드셰이프가 학습 수어자 개인의 표정 습관을 외우게 만들었을 가능성이 있습니다. 이것은 가설이므로 '추정'으로 써야 합니다. 비수지 표현이 수어에서 중요하다는 4장 연구들과 반대처럼 보이므로, 고립 단어 인식에 한정된 결과라고 밝히세요.
- 단어를 100개에서 500개로 5배 늘려도 top-1은 3.4%p만 떨어졌습니다(84.2 → 80.8%).
- **청인 안경 카메라에서 가장 큰 문제는 해상도가 아니라 각도와 흔들림이었습니다**(E10). 320 px 저해상도는 −2.2%p, 옆 15°는 −32.3%p, 흔들림은 −14.8%p였습니다. 그래서 다음 두 가지가 설계 방향입니다:
  - 카메라를 상대 정면으로 향하게 합니다(카메라 포드를 10° 아래로 기울임).
  - 흔들림 보정(프레임마다 어깨 기준 정규화)을 넣습니다.
- 손 검출 프레임 비율은 조건이 바뀌어도 거의 같았습니다(42~45%). 그래서 정확도가 떨어진 원인은 손을 못 찾아서가 아니라 좌표가 바뀌어서라고 볼 수 있습니다.
- 안경 해상도 결정(240급)은 '수어 손 모양이 보여야 한다'는 요구에서 나왔습니다. 자막만 보여 주는 안경과 다른 점입니다.

### 8.2 한계 (반드시 밝힐 것)
1. **농인 사용자 평가 없음:** 아바타 이해도, 비수지 표현, 강도 표현의 효과는 아직 검증 전입니다. 사람 대상 평가에는 IRB가 필요합니다.
2. **문법 규칙 검토 필요:** 문법 규칙은 문헌 기반이고 농인 모어 화자의 검토를 받지 않았습니다. 특히 KSL 강도 표현의 근거는 문법서의 짧은 서술뿐입니다.
3. **멈춤 길이는 추정값:** 강도 멈춤 길이(0.22 s)와 이동 증가율(30%)은 추정값입니다. 논문들이 통계적 유의성만 제시했습니다. 측정 근거가 된 연구(Aonuki 2019)도 수어자 1명입니다.
4. **표본 크기:** STT 표본은 조건당 20~40개라 신뢰구간이 넓습니다. 억양 비교는 TTS 기반 정성 결과입니다.
5. **겹침 실험의 가정:** 겹침 실험의 화자 배정은 정답 라벨을 썼습니다. 실제로는 카메라·목소리 화자 인식의 오류가 더해집니다.
6. **지연 측정 조건:** 지연 측정 일부가 다른 CPU 작업과 동시에 이루어졌습니다.
7. **수어자 혼합:** 사전이 여러 출처의 수어자를 섞어 씁니다(AI-Hub, 공유마당, ASL Citizen). 수어자마다 스타일이 다릅니다.
8. **데이터 라이선스:**
   - ASL Citizen: 연구용, 재배포 금지 (인식 모델도 공개하지 않음)
   - AI-Hub: 승인 조건 내 사용, 재배포 금지 (KSL 키포인트·모델은 로컬에만 보관)
   - 공유마당: CC BY
9. **수어 인식은 고립 단어만:** 문장 속 연속 수어, 손가락 철자, 비수지 문법은 인식하지 않습니다. 실시간 분할은 손을 내렸다 올리는 동작을 가정합니다.
10. **시점 실험은 시뮬레이션:** 실제 안경 카메라로 찍은 영상이 아닙니다. 특히 옆 각도는 MediaPipe의 거친 깊이값으로 키포인트를 돌린 것이라 가려짐 변화가 반영되지 않습니다. 그래서 실제보다 낙관적인 추정입니다.
11. **KSL 인식 평가 규모:** test는 공유마당 수어자 1명뿐이고, 학습 수어자도 아직 1명입니다.
12. **안경 하드웨어 미검증:** 광학 값은 얇은 렌즈 근사입니다. 출력, 조립, 펌웨어 하드웨어 시험, 착용 시험(밝기, 무게, 초점)은 아직 하지 않았습니다. v1 무게는 한쪽 눈 약 120~150 g(추정)으로 일반 안경(약 25 g)보다 무겁습니다.

### 8.3 향후 연구 (인터뷰 근거와 연결)
- 착용자 본인 목소리 제외
- 소리 이벤트와 감정 아이콘(SenseVoice 출력. 켜고 끌 수 있게)
- 회의 결정 사항 요약
- 한↔영 자동 전환
- KSL 인식: 학습 수어자 수를 늘리고 결과 정리, 연속 수어 인식으로 확장
- 흔들림 보정 모델(E10 재평가), 실제 안경 카메라 영상으로 평가
- 안경 출력·조립 → 벤치 테스트로 초점 거리 실측 → v2 소형화(Ø30 f75 렌즈, 모듈 약 7.7×6.4×5.4 cm, 한쪽 눈 약 100 g, 시야각 22° 계산값)
- IRB 승인 후 농인 사용자 평가 (아바타 이해도, 수어 인식, 안경 착용감)

---

## 9. 그림·표 후보 (이미 있는 파일)
| 그림 | 파일 |
|---|---|
| 소음별 CER (엔진 비교) | `results/stt/pilot_norm/cer_vs_snr_zeroth_none.png`, `en_pilot/cer_vs_snr_*_none.png` |
| 정확도 대 속도 | `results/stt/*/accuracy_vs_speed_*.png` |
| 소음 제거 효과 | `results/stt/denoise_v1/denoise_*_sensevoice.png` |
| 겹침 발화 | `results/overlap/ovl_v1/overlap_*_sir0.png` |
| 비수지 표현 예시 | `results/svg/nmm_*.svg` |
| 시스템 구성도 | (직접 그리기: 5.1 파이프라인, 양방향) · 초안 `paper/figures/fig1_pipeline.png` |
| 강도 표현 비교 (HOT, 보통/very/a little) | 앱에서 `v` 키로 SVG 저장해 만들기 · 초안 `paper/figures/fig4_intensity.png` |
| 논문 초안 그림 (11/18 01시 기준) | `paper/figures/fig1~fig9` (파이프라인, 비수지 채널, 문장 예시, 강도, STT 한/영, 소음 제거, 겹침, 지연) |
| 볼 부풀림 비교 | `results/svg/cheek_puff_compare.html`, `results/svg/nmm_gallery.html` |
| 수어 인식: 단어 수별 정확도 | `models/recog/accuracy_vs_vocab.png` |
| 시점 시뮬레이션 | (직접 그리기: 7.11 표 → 막대그래프) |
| HUD 디자인 / 투명 모드 | `hardware/hud/HUD Design.jpg` |
| 안경 해상도 128 vs 240 | `hardware/glasses/display_128_vs_240.png` |
| 안경 CAD | `hardware/glasses/cad/preview_iso.png`, `preview_top.png`, `preview_wear_binocular.png`, `preview_pods.png`, `preview_plates/all_plates.png` |

---

## 10. 참고문헌 목록 (실제 사용한 자료 · 원문 확인 후 KSEF 형식으로, **본문 인용 순서대로** 재정렬)

**수어 언어학**
- R-Aonuki2019: Yurika Aonuki, "Adjective Intensification in American Sign Language," Proceedings of the 2019 Annual Conference of the Canadian Linguistic Association, 2019. (`참고문헌/Aonuki-CLA-2019.pdf`)
- R-Wilbur2012: Ronnie B. Wilbur, Evie Malaia, Robin A. Shay, "Degree Modification and Intensification in American Sign Language Adjectives," Logic, Language and Meaning (Amsterdam Colloquium 2011), LNCS 7218, pp. 92–101, Springer, 2012. (`참고문헌/WilburMalaiaShayAMS.pdf`)
- R-Tyrone2010: Martha E. Tyrone, Hosung Nam, Elliot Saltzman, Gaurav Mathur, Louis Goldstein, "Prosody and Movement in American Sign Language: A Task-Dynamics Approach," Speech Prosody 2010, Chicago. (`참고문헌/tyrone10_speechprosody.pdf`)
- R-Klima1979: Edward S. Klima, Ursula Bellugi, *The Signs of Language*, Harvard University Press, 1979. (Aonuki 2019 재인용. 원문 미확인 → 재인용 표기 권장)
- R-Liddell1989: Scott K. Liddell, Robert E. Johnson, "American Sign Language: The Phonological Base," Sign Language Studies 64, pp. 195–277, 1989. (Aonuki 2019 재인용)
- R-Gallaudet2005: Clayton Valli (ed.), *The Gallaudet Dictionary of American Sign Language*, Gallaudet University Press, 2005. (p.212 he/she, p.475 this/those) ⚠ 연도·판 확인
- R-NIKL2021: 국립국어원, 『한국수어 문법』, 국립국어원, 2021 (발간등록번호 국립국어원 2021-01-15, 2021.7.30 발행). (p.55 표 2-19, p.124, p.207, p.211)
- R-NIKL2018: 원성옥 외, 『한국수어 문법 기초 연구』, 국립국어원, 2018 (발간등록번호 11-1371028-000726-01).
- R-Lifeprint: Bill Vicars, "ASL Grammar," Lifeprint ASL University, <https://www.lifeprint.com/asl101/pages-layout/grammar.htm> (인용연월 기입)

**수어 아바타·HCI** (README의 설계 근거 표. ⚠ 전부 원문 확인 필요)
- R-Emmorey2009 (Emmorey et al., 2009, 수어 시선 추적), R-Muir2005 (Muir & Richardson, 2005)
- R-Kacorri2014 (Kacorri & Huenerfauth, 2014), R-Huenerfauth2011 (Huenerfauth et al., 2011)
- R-Kipp2011 (Kipp et al., 2011, N=317), R-Lacerda2023 (Lacerda et al., 2023)
- R-AdamoVillani2016 (Adamo-Villani et al., 2016), R-Tartter1981 (Tartter & Knowlton, 1981, Nature)
- R-Cavender (Cavender et al., MobileASL)
- R-Kucherenko2020: Taras Kucherenko et al., "Gesticulator: A framework for semantically-aware speech-driven gesture generation," ICMI 2020. arXiv:2001.09326
- R-Windle2024: Windle et al., Computer Graphics Forum, 2024 (LLM 특징 기반 제스처 생성) ⚠

**데이터셋**
- R-Desai2023: Aashaka Desai et al., "ASL Citizen: A Community-Sourced Dataset for Advancing Isolated Sign Language Recognition," NeurIPS 2023 Datasets and Benchmarks. (Microsoft Research 라이선스: 연구용, 재배포 금지)
- R-AIHub: 한국지능정보사회진흥원(NIA), 「수어 영상」 데이터, AI-Hub, <https://aihub.or.kr> ⚠ 데이터셋 정확한 명칭·구축연도 확인
- R-Gongu2022: 한국저작권위원회, 「일상생활 수어」·「전문용어 수어」 영상, 공유마당, 2022, CC BY, <https://gongu.copyright.or.kr>
- R-Zeroth: Zeroth-Korean (OpenSLR SLR40), CC BY 4.0, <https://www.openslr.org/40/> ⚠ 저자 표기
- R-FLEURS: Alexis Conneau et al., "FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech," IEEE SLT 2022. CC BY 4.0
- R-LibriSpeech: Vassil Panayotov, Guoguo Chen, Daniel Povey, Sanjeev Khudanpur, "LibriSpeech: an ASR corpus based on public domain audio books," ICASSP 2015.
- R-DEMAND: Joachim Thiemann, Nobutaka Ito, Emmanuel Vincent, "The Diverse Environments Multi-channel Acoustic Noise Database (DEMAND)," Proceedings of Meetings on Acoustics 19, 2013. CC BY-SA 3.0
- R-LibriMix: Joris Cosentino et al., "LibriMix: An Open-Source Dataset for Generalizable Speech Separation," arXiv:2005.11262, 2020. (Conv-TasNet 학습 데이터)

**모델·도구**
- R-SenseVoice: FunAudioLLM Team (Keyu An et al.), "FunAudioLLM: Voice Understanding and Generation Foundation Models for Natural Interaction Between Humans and LLMs," arXiv:2407.04051, 2024.
- R-Whisper: Alec Radford et al., "Robust Speech Recognition via Large-Scale Weak Supervision," ICML 2023 (arXiv:2212.04356).
- R-fasterwhisper: SYSTRAN, faster-whisper, <https://github.com/SYSTRAN/faster-whisper>
- R-sherpa: k2-fsa, sherpa-onnx, <https://github.com/k2-fsa/sherpa-onnx>
- R-ConvTasNet: Yi Luo, Nima Mesgarani, "Conv-TasNet: Surpassing Ideal Time–Frequency Magnitude Masking for Speech Separation," IEEE/ACM TASLP 27(8), pp. 1256–1266, 2019.
- R-Asteroid: Manuel Pariente et al., "Asteroid: the PyTorch-based audio source separation toolkit for researchers," Interspeech 2020.
- R-pyannote: Alexis Plaquet, Hervé Bredin, "Powerset multi-class cross entropy loss for neural speaker diarization," Interspeech 2023 (segmentation-3.0).
- R-GTCRN: Xiaobin Rong et al., "GTCRN: A Speech Enhancement Model Requiring Ultralow Computational Resources," ICASSP 2024. ⚠
- R-DPDFNet: DPDFNet (sherpa-onnx 배포 모델) ⚠ 원 논문 확인
- R-Wang2023CAMpp: Hui Wang et al., "CAM++: A Fast and Efficient Network for Speaker Verification Using Context-Aware Masking," Interspeech 2023. ⚠
- R-Wang2023WeSpeaker: Hongji Wang et al., "WeSpeaker: A Research and Production Oriented Speaker Embedding Learning Toolkit," ICASSP 2023. ⚠
- R-MediaPipe: Camillo Lugaresi et al., "MediaPipe: A Framework for Building Perception Pipelines," arXiv:1906.08172, 2019; Holistic, FaceLandmarker(블렌드셰이프 52개) 문서 ⚠
- R-Kiwi: 이민철, Kiwi(kiwipiepy) 한국어 형태소 분석기, <https://github.com/bab2min/kiwipiepy> ⚠ 논문 서지 확인
- R-Sen1968: Pranab Kumar Sen, "Estimates of the Regression Coefficient Based on Kendall's Tau," Journal of the American Statistical Association 63(324), pp. 1379–1389, 1968. (Theil–Sen 기울기)
- R-Vaswani2017: Ashish Vaswani et al., "Attention Is All You Need," NeurIPS 2017. (Transformer)
- R-Cao2019: Zhe Cao, Gines Hidalgo, Tomas Simon, Shih-En Wei, Yaser Sheikh, "OpenPose: Realtime Multi-Person 2D Pose Estimation Using Part Affinity Fields," IEEE TPAMI 43(1), pp. 172–186, 2021 (arXiv 2018). ⚠ 연도 표기 확인 (AI-Hub 키포인트 형식)
- R-Wilson1927: Edwin B. Wilson, "Probable Inference, the Law of Succession, and Statistical Inference," Journal of the American Statistical Association 22(158), pp. 209–212, 1927. (Wilson 신뢰구간)
- R-ONNXRuntime: Microsoft, ONNX Runtime, <https://onnxruntime.ai> (실시간 추론)

**하드웨어 자료 (본문 인용은 필요할 때만)**
- R-XIAO: Seeed Studio, "XIAO ESP32S3 (Sense) Getting Started," Seeed Studio Wiki, <https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/> (인용연월 기입)
- R-ST7789: Sitronix, ST7789V 데이터시트 (3.3 V, SPI ≤ 62.5 MHz, 240×320 RAM) ⚠ 판 확인
- R-OpenSCAD: OpenSCAD, <https://openscad.org> (파라메트릭 CAD)
- (참고 영상) "How To Make Smart Glasses DIY at Home" — 광학 구조 참고. ⚠ 제작자·URL 확인 후 웹사이트 형식으로

**자막 안경·수어 안경 (2026-11-19 검색, 서지는 Crossref/Semantic Scholar로 확인)**
- R-Peng2018: Yi-Hao Peng, Ming-Wei Hsi, Paul Taele, Ting-Yu Lin, Po-En Lai, Leon Hsu, Tzu-chuan Chen, Te-Yen Wu, Yu-An Chen, Hsien-Hui Tang, Mike Y. Chen, "SpeechBubbles: Enhancing Captioning Experiences for Deaf and Hard-of-Hearing People in Group Conversations," CHI 2018, pp. 1–10. doi:10.1145/3173574.3173867
- R-Olwal2020: Alex Olwal, Kevin Balke, Dmitrii Votintcev, Thad Starner, Paula Conn, Bonnie Chinh, Benoit Corda, "Wearable Subtitles: Augmenting Spoken Communication with Lightweight Eyewear for All-day Captioning," UIST 2020, pp. 1108–1120. doi:10.1145/3379337.3415817
- R-Guo2023: Yunqi Guo, Jinghao Zhao, Boyan Ding, Congkai Tan, Weichong Ling, Zhaowei Tan, Jennifer Miyaki, Hongzhe Du, Songwu Lu, "Sign-to-911: Emergency Call Service for Sign Language Users with Assistive AR Glasses," MobiCom 2023, pp. 1–15. doi:10.1145/3570361.3613260 ⚠ 원문(ACM)은 열지 못함. 아바타 표시는 저자 학위논문 소개 문구 기준
- R-Cai2025: Yongxiang Cai, Taiting Lu, Zhenghao Li, Hao Zhou, Kenneth DeHaan, Xuhai Xu, Mahanth Gowda, Yincheng Jin, "SignGlass: First-Person View Comprehensive and Generalizable ASL Translation Using Wearable Glass," UIST 2025, pp. 1–17. doi:10.1145/3746059.3747782 (`참고문헌/3746059.3747782.pdf`)
- R-XRAI: Speech Technology, "XRAI Glass Provides Captions for Conversations," 2022-08-02, <https://www.speechtechmag.com/Articles/News/Speech-Technology-News/XRAI-Glass-Provides-Captions-for-Conversations-154208.aspx>
- R-ExpertAI: 김성휘, 「뮤지컬 보며 썼더니 실시간 자막이…CES에 뜬 '착한 스마트 안경'」, 머니투데이 유니콘팩토리, 2025-01-10, <https://www.unicornfactory.co.kr/article/2025011009403162220>

**국내 통계·법령 (2026-11-19 검색)**
- R-MOHW2025: 보건복지부 장애인정책과, 「2024년 등록장애인 263만 1천 명, 전체 인구 대비 5.1%」(보도자료), 2025-04-17, <https://www.mohw.go.kr/board.es?mid=a10503010100&bid=0027&act=view&list_no=1485363>
- R-KEAD2025: 한국장애인고용공단, 「2024년 하반기 장애인경제활동실태조사 결과 발표」(보도자료), 2025-04-18, <https://www.kead.or.kr/bbs/bodo/bbsView.do?bbsCnId=206203&menuId=MENU0893>
- R-KOSTAT2024: 통계청 「2024년 10월 고용동향」 (뉴시스 임소현·용윤신 보도, 2024-11-13, <https://www.newsis.com/view/NISX20241113_0002956764>). ⚠ 가능하면 통계청 원 보도자료로 바꿀 것
- R-Segye2023: 김나현·윤준호, 「한 달 800건 넘게 수어 통역도… 격무에 이직 빈번 농인만 속앓이」, 세계일보, 2023-05-31, <https://www.segye.com/newsView/20230530514742>
- R-KSLAct: 한국수화언어법 (법률 제13978호, 2016년 제정), 국가법령정보센터 <https://www.law.go.kr/법령/한국수화언어법>

**규정·작성 방법 (논문 본문 인용용이 아니라 참고용)**
- Society for Science, Generative AI Use Table (ISEF 2026)
- KSEF National(국내분야) 대회요강, 논문양식 (붙임1, 붙임3)

---

## 11. 진행 중이라 결과를 기다리는 항목
- [x] E7 화자 인식 → 7.7, HUD 연동 완료 (5.6)
- [x] 공유마당 KSL 변환 최종 개수 → 3,152개, KSL 합계 6,174개 (5.3)
- [x] ASL 단어 인식 키포인트 추출 → Colab 학습 → top-1/top-5 (7.9), 실시간 시뮬레이션 (7.10), 시점 시뮬레이션 (7.11)
- [ ] 흔들림 대응 모델(t500_noface_jit, t500_noface_stab) Colab 2차 학습 → E10 재평가
- [ ] KSL 인식: 300단어·수어자 1명 학습 완료, REAL02 이후 수어자 추가 → 학습 수어자 수별 정확도 (`notebooks/train_ksl_colab.ipynb`)
- [ ] CPU 경합이 없는 상태에서 지연 다시 측정 (SenseVoice / Whisper). 수어 인식 추출과 KSL 변환이 끝난 뒤에 측정
- [ ] 강도 기능 수치 다시 측정 (멈춤 규칙 반영 후)
- [ ] 안경: 벤치 지그 출력 → 초점 거리 실측 → 모듈 출력·조립 → 펌웨어 하드웨어 시험 → 화면 전송 지연·프레임 수 측정
- [x] `paper/VoVi_KSEF_논문.docx` 초안에 화자 인식, 수어 인식, 안경 설계 반영 (2026-11-19)
- [x] 논문 방향을 "양방향 안경 시스템"으로 재구성 (2026-11-19): 제목, 요약, 서론, 2.4 관련 연구, 3장(시스템 개요 → 안경 하드웨어 → 농인용 안경 ①~④ → 청인용 안경), 실험·결과를 두 안경 기준으로 묶음, 논의·한계·결론. 그림 1 = 처리 흐름, 표 1 = 두 안경의 역할, 그림 2 = 안경 설계
- [x] 논문 2.4절 자막 안경·수어 안경 사례 추가 (SpeechBubbles, Wearable Subtitles, XRAI Glass, 엑스퍼트아이엔씨, Sign-to-911, SignGlass), 서론 통역 비용 문장에 SignGlass 인용 (2026-11-19, 16쪽)
- [ ] 안경 에뮬레이터로 두 안경 동시 흐름(청인용 카메라 → 인식 → 청인용 화면 + 농인용 화면)을 실제로 돌려 보고 논문 3.2절 서술 확인
- [x] 서론 국내 통계 추가 (등록장애인·청각장애 비율, 장애인 고용률, 수어통역센터 인력, 한국수화언어법), 노란 [출처 필요] 표시 모두 해소 (2026-11-19, 17쪽)
- [ ] 논문 분량 10쪽 내외로 줄이기 (맨 마지막에, 현재 17쪽)
