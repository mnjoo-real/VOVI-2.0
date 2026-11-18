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

**연구 한 줄 정의 (사실):** 회의에서 들리는 말을 실시간으로 받아 **자막 + 한국수어/미국수어 아바타**로 보여 주는 착용형 HUD 프로토타입. 화자 위치에 자막을 띄우고, 수어에는 문장 문법 비수지 표지와 말의 강도를 반영한다.

**Key Words 후보 (5개 이내로 골라 알파벳 순으로):**
Accessibility, Deaf and Hard of Hearing, Non-manual Markers, Real-time Captioning, Sign Language Avatar, Speaker Attribution, Speech Recognition

---

## 2. 요약 / Abstract에 들어가야 할 내용 (체크리스트)

직접 쓰고, 아래 항목이 모두 들어갔는지 확인하세요.
- [ ] **문제:** DHH 직장인은 여러 사람이 참여하는 회의를 따라가기 어렵습니다. 기존 자막 앱의 한계는 여러 명이 동시에 말할 때, 화자를 구분할 때, 비언어 정보를 전달할 때 나타납니다.
- [ ] **무엇을 만들었나:** 노트북에서 동작하는 HUD입니다. STT, 화자별 자막, KSL/ASL 아바타, 문장 문법 비수지 표지, 강도 표현으로 구성됩니다.
- [ ] **핵심 수치 2~3개:**
  - STT 비교(소음 0 dB에서 CER 22% 대 48%)
  - 지연(발화 종료부터 자막까지 중앙값 0.39 s, 수어 시작까지 0.55 s)
  - 사전 규모(ASL 2,731 / KSL 3,022 + 공유마당 추가분)
- [ ] **의미:** 노트북 CPU만으로 실시간 동작합니다. 수어 언어학 근거에 맞춘 비수지 표현을 넣었습니다.
- [ ] 500자 / 200단어 제한

---

## 3. 서론 재료 (깔때기 순서)

### 3.1 문제와 동기
- **[출처 필요]** 국내 청각장애인 수와 취업률 같은 통계는 공식 자료에서 직접 찾아 인용하세요. 예: 보건복지부 「장애인 실태조사」, 한국장애인고용공단 통계. 이 문서에는 수치를 넣지 않았습니다.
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

### 3.3 이 연구의 기여 (사실 목록, 문장은 직접)
1. CPU 노트북에서 동작하는 **음성 → 화자별 자막 + KSL/ASL 아바타** 실시간 파이프라인
2. STT 엔진, 소음 제거, 겹침 분리를 **같은 조건에서 비교한 벤치마크** (한국어·영어, 소음 2종, SNR 4단계)
3. 공개 데이터로 구축한 **수어 사전** (ASL Citizen 2,731개, AI-Hub 3,022개, 공유마당 약 2,500개 추가)
4. 한국수어 문법서와 ASL 문법 근거에 맞춘 **문장 비수지 표지**(의문, 부정, 조건, 명령 등) 및 표지가 적용되는 범위 규칙
5. 정도 부사와 목소리 운율에서 **강도를 추정**하고, 언어학 측정 결과(멈춤, 경로 크기, 입 모양)에 맞춰 수어 동작을 바꾸는 방법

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

---

## 5. 방법 재료 (시스템 설계)

### 5.1 전체 파이프라인
```
마이크 → 에너지 VAD(음성 구간 검출) → STT → 텍스트 정규화
   ├─ 화자 판정: 카메라 FaceMesh 입 움직임 (+ 목소리 화자 인식, 진행 중)
   ├─ 문장 유형 판별 (형태소 분석) → 비수지 표지
   ├─ 글로스 변환 (사전 검색, 동의어, 지문자, 글자 카드)
   ├─ 강도 추정 (정도 부사 + 목소리 운율) → 동작 크기·멈춤·표정
   └─ 수어 플레이어 → SVG 아바타 렌더러 → HUD (카메라 영상 위 화자별 자막 + 수어 패널)
```
- **장비:** Intel Core i7-7820HQ (4코어), GPU 없음, macOS. 출처: `results/stt/*/metadata.json`
- **주요 소프트웨어:** Python 3.12, faster-whisper 1.2.1, sherpa-onnx 2.0.1, MediaPipe 0.10.21, kiwipiepy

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
| KSL | 공유마당 「일상생활 수어」 3,701개, 「전문용어 수어」 2,162개 [R-Gongu2022], CC BY | **변환 진행 중** (새 단어 약 2,502개) | 1080p 정면 영상을 Holistic과 FaceLandmarker로 추적. 샘플 3개의 추적 점수 0.60~0.63, 모든 프레임에서 표정 추출 |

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
  - **문장 마지막 수어:** 끝 멈춤 +0.30 s, 손을 떼는 동작 ×1.4[R-Tyrone2010]. 그 뒤 0.5 s 동안 고정된 기본 자세로 돌아갑니다.

### 5.6 화자 표시
- **카메라:** MediaPipe FaceMesh(최대 4명)로 입 열림의 표준편차가 가장 큰 얼굴에 자막을 붙입니다.
  - 빠르게 움직이면 박스가 두 개 생기던 문제를 고쳤습니다. 같은 프레임에 사라진 얼굴과 나타난 얼굴을 같은 사람으로 이어 붙입니다.
- **목소리 (진행 중):**
  - 화자 임베딩(CAM++ [R-Wang2023CAMpp] / WeSpeaker ResNet34 [R-Wang2023WeSpeaker])으로 등록된 사람은 이름, 등록되지 않은 사람은 Speaker A/B…로 표시합니다.
  - 판정 기준값은 7.7 실험으로 정합니다.

### 5.7 렌더러
- 자체 SVG 선화 렌더러입니다. 얼굴을 1.45배 확대합니다(R-Emmorey2009 근거).
- 렌더링 시간은 8.6 ms/frame입니다(README 측정값).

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
| E8 | (진행 중) 수어 단어 인식 | ASL Citizen 100/300/500개 단어 (서로 포함 관계) | 수어자가 겹치지 않는 공식 분할 | top-1/top-5 (예정) |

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

---

## 8. 논의 재료

### 8.1 해석 포인트 (직접 문장으로)
- SenseVoice가 한국어에서 정확도와 속도 모두 가장 좋았습니다. 그래서 착용형 기기처럼 저전력 환경에 유리합니다.
- 소음 제거기가 오히려 STT를 나쁘게 만든 이유를 추론해 볼 수 있습니다. 소음 제거 과정에서 음성 왜곡(artifact)이 생기고, 최신 STT는 이미 소음에 어느 정도 강합니다. 이것은 가설이므로 '추정'으로 써야 합니다.
- 항상 분리(Conv-TasNet)하면 겹침이 없을 때 오히려 손해를 봅니다(Zeroth 0%: 29.4% vs gated 7.0%). 그래서 **겹칠 때만 분리하는 gated 방식**이 실용적입니다.
- 영어 STT는 정확도뿐 아니라 **화자의 억양**까지 고려해 골라야 합니다. 원어민 벤치마크만으로는 부족합니다.
- 인터뷰의 요구(화자 구분, 겹침)와 E3·E7을 연결하세요.

### 8.2 한계 (반드시 밝힐 것)
1. **농인 사용자 평가 없음:** 아바타 이해도, 비수지 표현, 강도 표현의 효과는 아직 검증 전입니다. 사람 대상 평가에는 IRB가 필요합니다.
2. **문법 규칙 검토 필요:** 문법 규칙은 문헌 기반이고 농인 모어 화자의 검토를 받지 않았습니다. 특히 KSL 강도 표현의 근거는 문법서의 짧은 서술뿐입니다.
3. **멈춤 길이는 추정값:** 강도 멈춤 길이(0.22 s)와 이동 증가율(30%)은 추정값입니다. 논문들이 통계적 유의성만 제시했습니다. 측정 근거가 된 연구(Aonuki 2019)도 수어자 1명입니다.
4. **표본 크기:** STT 표본은 조건당 20~40개라 신뢰구간이 넓습니다. 억양 비교는 TTS 기반 정성 결과입니다.
5. **겹침 실험의 가정:** 겹침 실험의 화자 배정은 정답 라벨을 썼습니다. 실제로는 카메라·목소리 화자 인식의 오류가 더해집니다.
6. **지연 측정 조건:** 지연 측정 일부가 다른 CPU 작업과 동시에 이루어졌습니다.
7. **수어자 혼합:** 사전이 여러 출처의 수어자를 섞어 씁니다(AI-Hub, 공유마당, ASL Citizen). 수어자마다 스타일이 다릅니다.
8. **데이터 라이선스:**
   - ASL Citizen: 연구용, 재배포 금지
   - AI-Hub: 승인 조건 내 사용
   - 공유마당: CC BY

### 8.3 향후 연구 (인터뷰 근거와 연결)
- 목소리 화자 인식 HUD 연동(이름 / Speaker A·B)
- 착용자 본인 목소리 제외
- 소리 이벤트와 감정 아이콘(SenseVoice 출력. 켜고 끌 수 있게)
- 회의 결정 사항 요약
- 한↔영 자동 전환
- 수어 → 텍스트 역방향 인식(E8)
- IRB 승인 후 농인 사용자 평가

---

## 9. 그림·표 후보 (이미 있는 파일)
| 그림 | 파일 |
|---|---|
| 소음별 CER (엔진 비교) | `results/stt/pilot_norm/cer_vs_snr_zeroth_none.png`, `en_pilot/cer_vs_snr_*_none.png` |
| 정확도 대 속도 | `results/stt/*/accuracy_vs_speed_*.png` |
| 소음 제거 효과 | `results/stt/denoise_v1/denoise_*_sensevoice.png` |
| 겹침 발화 | `results/overlap/ovl_v1/overlap_*_sir0.png` |
| 비수지 표현 예시 | `results/svg/nmm_*.svg` |
| 시스템 구성도 | (직접 그리기: 5.1 파이프라인) |
| 강도 표현 비교 (HOT, 보통/very/a little) | 앱에서 `v` 키로 SVG 저장해 만들기 |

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

**규정·작성 방법 (논문 본문 인용용이 아니라 참고용)**
- Society for Science, Generative AI Use Table (ISEF 2026)
- KSEF National(국내분야) 대회요강, 논문양식 (붙임1, 붙임3)

---

## 11. 진행 중이라 결과를 기다리는 항목
- [ ] E7 화자 인식 (`results/speaker/spk_v1/summary.csv`)
- [ ] 공유마당 KSL 변환 최종 개수 (`logs/gongu_conv_*.log`)
- [ ] ASL 단어 인식 키포인트 추출 (500개 단어, `logs/recog.log`) → Colab 학습 → top-1/top-5
- [ ] CPU 경합이 없는 상태에서 지연 다시 측정 (SenseVoice / Whisper)
- [ ] 강도 기능 수치 다시 측정 (멈춤 규칙 반영 후)
