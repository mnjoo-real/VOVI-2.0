# OLED 수어 시연 (VOVI-1.0 보드)

**기본 시연 코드.** 보드 마이크로 들은 말을 실시간으로 수어 아바타로 바꿔 OLED 두 개에 보여 준다.

- 한국어 → KSL(한국수어)
- 영어 → ASL(미국수어)
- 소리가 나는 쪽(왼쪽·오른쪽)으로 진동 모터가 울린다.

```bash
Demonstration/oled_sign_demo/demo.sh
```

`Ctrl+C`로 끈다. Mac이 화면을 보내지 않은 지 3초가 지나면 보드는 혼자 '안녕하세요' 반복 화면으로 돌아간다. 배터리만 연결했을 때도 같은 화면이 나온다.

## 흐름

```
INMP441 x4 (I2S 클록 하나 공유) --USB 921600 baud, 4채널 mu-law--> Mac
  ├─ 마이크 4개 평균 → 음성 감지 + SenseVoice 음성인식 (vovi_hud.audio)
  │     → 문장마다 언어 판정: 한글이 있으면 KSL, 대부분 알파벳이면 ASL
  │     → 글로스 변환 → SignPlayer → SvgRenderer (안경 LCD와 같은 아바타)
  │     --USB--> OLED1 아바타, OLED2 자막
  └─ loud_haptics: VOVI-1.0 좌우 판정 → 진동 모터 4개
```

| 화면 / 출력 | 내용 |
|---|---|
| OLED1 (SDA17/SCL18) | 수어 아바타. 사전에 없는 단어는 글자 카드로 보여 준다 |
| OLED2 (SDA19/SCL20) | 맨 위: `KSL [단어]` / `ASL [WORD]` 또는 상태. 가운데: 인식한 문장. 맨 아래: 왼쪽·오른쪽 진동 막대 |
| 모터 GPIO13 / 14 / 15 / 16 | 왼쪽 위 / 오른쪽 위 / 왼쪽 아래 / 오른쪽 아래 (2026-11-28 배선). 위 = 앞, 아래 = 뒤로 쓴다. NPN 트랜지스터, 20 kHz PWM, 최대 150/255. `motor_test.py`로 하나씩 확인 |

반사판으로 보기 때문에 두 화면 모두 좌우를 뒤집어 출력한다. 반사판 없이 보려면 펌웨어에서 `#define MIRROR 0`으로 바꾼다.

## 수어 사전

| 언어 | 사전 | 클립 수 | 변환기 |
|---|---|---|---|
| 한국어 | `data/signs` (AI-Hub) | 6,159 | `GlossTranslator` |
| 영어 | `data/signs_asl` (ASL Citizen) | 2,710 | `GlossTranslatorEn` |

- 두 사전을 모두 불러 두고 문장마다 하나를 고른다.
- 한 언어만 쓰려면 `--lang ko` 또는 `--lang en`을 붙인다.
- 클립이 없는 내용어(명사·동사·형용사·부사)는 글자 카드로 나온다.
- 조사·어미·의존명사는 수어로 바꾸지 않고 뺀다.
- 정도 부사('제일', '너무' 등)는 따로 표시하지 않고, 다음 수어의 동작을 크게 만든다.

확인 결과 (2026-11-27):
- 보드 마이크로 직접 말한 한국어: "안녕하세요", "감사합니다", "기분이 너무 좋습니다" 등이 인식되어 KSL로 재생됐다.
- 고정 문장 테스트: "Nice to meet you" → ASL `[NICE] [MEETING] [YOU]`.
- 보드 마이크로 직접 말한 **영어는 아직 시험하지 않았다.**
- 그 전 버전은 KSL 사전만 있어서 영어 단어가 모두 글자 카드로 나왔다.

## 좌우 진동 (`loud_haptics.py`)

VOVI-1.0에서 검증한 좌우 판정을 그대로 쓴다(`hwsw_integration/CPU/pc/server.py` `DirectionEstimator`).

판정 순서:
1. 150 Hz 이하를 걸러 낸다.
2. 0.5초 평균 에너지를 구한다.
3. 마이크별 소음 에너지를 뺀다(원래 값의 10%는 남긴다).
4. 1·3번 마이크로 `D = 10·log10(왼쪽 / 오른쪽)`을 구한다.
5. 정면 기준 −0.19 dB에서 ±0.95 dB를 넘으면 왼쪽 또는 오른쪽, 아니면 정면이다.

이 값의 근거는 VOVI-1.0 `MIC/data/10sec_energy` 측정이다(0.5 m, macro-F1 0.86). 그때 1 m에서는 방향이 구분되지 않았으므로, 말하는 사람은 0.5 m 안에 있어야 한다.

진동:
- 왼쪽이면 왼쪽 모터 2개, 오른쪽이면 오른쪽 모터 2개, 정면이면 4개 모두(각 ×0.71) 울린다.
- 세기는 소리가 소음보다 얼마나 큰지로 정한다(+6 dB부터 시작, +30 dB에서 최대).
- 진동 중에는 측정을 멈춘다. 모터 진동이 안경테를 타고 마이크로 들어오기 때문이다.
- 순서: 듣기(0.2초 이상) → 진동 0.3초 → 모터 끄고 0.15초 대기 → 다시 듣기. 진동·대기 중의 소리는 방향 계산에도 소음 기준에도 넣지 않는다.

```bash
.venv/bin/python Demonstration/oled_sign_demo/loud_haptics.py           # 좌우 판정과 진동만 실시간 확인
.venv/bin/python Demonstration/oled_sign_demo/loud_haptics.py --calib   # 정면 0.5 m에서 10초 말하기 → 정면 기준 보정
```

- 아직 보드에서 실제 목소리로 시험하지 않았다.
- 정면 보정을 하지 않았으므로 지금은 VOVI-1.0 기준값을 쓴다.

## 자주 쓰는 옵션 (`demo.sh` 뒤에 붙인다)

| 옵션 | 뜻 |
|---|---|
| `--lang auto\|ko\|en` | 언어 자동 판정(기본) 또는 한 언어로 고정 |
| `--haptics off` | 진동 끄기 |
| `--haptic-mics all` | 좌우 판정에 마이크 4개 모두 사용(기본은 1·3번) |
| `--mics 1 3 4` | 음성인식 평균에서 마이크 하나 빼기. 2번은 한때 접촉 불량으로 0이 나왔다 |
| `--stt-model base` | Whisper base 사용(기본은 SenseVoice) |
| `--say "문장"` | 마이크 없이 이 문장으로 수어 경로만 시험 |

## 펌웨어 올리기

USB는 보드의 **UART(CP2102) 포트**에 꽂는다. 포트 이름은 `/dev/cu.usbserial-*`이다. GPIO19/20은 네이티브 USB 핀인데 OLED2가 쓰고 있어서, 네이티브 USB 포트로는 올릴 수 없다.

```bash
"/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli" compile --upload --fqbn esp32:esp32:esp32s3:CDCOnBoot=default -p /dev/cu.usbserial-0001 Demonstration/oled_sign_demo/vovi_oled_sign
```

- 오프라인 반복 화면을 바꾸려면 `make_frames.py --words 안녕하세요 감사합니다`로 `frames.h`를 다시 만들고 다시 올린다.
- 마이크 4개가 같은 클록을 쓰는 원리: I2S0이 마스터다. I2S0의 BCLK/WS를 GPIO 매트릭스로 3·4번 마이크의 SCK12/WS11에도 내보낸다. I2S1은 그 핀을 슬레이브로 읽는다. 배선은 바꾸지 않는다.

## 파일

| 파일 | 역할 |
|---|---|
| `demo.sh` | 기본 시연 실행 |
| `live.py` | 음성인식 → KSL/ASL 아바타 → OLED, 진동 |
| `board_link.py` | USB 시리얼 프로토콜. 직접 실행하면 마이크 4개 레벨 미터 |
| `loud_haptics.py` | 소리 크기 기반 좌우 진동 (VOVI-1.0 좌우 판정) |
| `motor_test.py` | 모터 4개를 하나씩, 좌우 쌍, 전체 순서로 진동시켜 배선 확인 |
| `direction.py` | 4마이크 SRP-PHAT 방향 추정 (**실험용, 아직 실측 정확도 미달**) |
| `make_frames.py` | 오프라인 반복 화면 굽기 → `vovi_oled_sign/frames.h` |
| `vovi_oled_sign/` | 보드 펌웨어 (프로토콜은 파일 맨 위 주석 참고) |
| `preview.gif` | 오프라인 반복 화면 미리보기 |

`direction.py`의 박수 회전 시험(2026-11-27)에서는 추정 각도가 실제 위치를 따라가지 않았다. 같은 클록을 쓰는 마이크 쌍에서도 마이크 간격보다 큰 지연이 나왔기 때문에, 실제 마이크 위치와 시험 방법을 먼저 확인해야 한다. 그래서 진동은 위의 소리 크기 방식을 쓴다.
