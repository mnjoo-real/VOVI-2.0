# 안경 펌웨어 (ESP32-S3: Wi-Fi로 화면 받아 표시)

노트북(`vovi_hud.glasses_link`)이 안경 화면을 JPEG로 보내면, 안경은 디코딩해서 보여주기만 한다.
프로토콜: `"VG"` + 길이(4바이트) + JPEG → 그린 뒤 `'A'` 응답. 노트북은 응답을 받고 다음(가장 최신) 프레임을 보내므로
안경이 느려도 지연이 쌓이지 않는다.

## 준비
1. Arduino IDE → 보드 매니저에서 **esp32 (Espressif)** 설치 → 보드 **XIAO_ESP32S3**, Tools > PSRAM: **OPI PSRAM**
2. 라이브러리 매니저: **GFX Library for Arduino** (moononournation), **JPEGDEC** (bitbank2)
3. `vovi_glasses_display/secrets.example.h`를 `secrets.h`로 복사하고 Wi-Fi 이름·비밀번호 입력
   (git에 올라가지 않음). 노트북과 같은 네트워크 — 휴대폰 핫스팟도 가능.
4. `.ino`에서 `EYES` (1 = 한쪽 눈, 2 = 양쪽 눈)와 디스플레이 선택: `DISPLAY_ST7789_240` (1.54" LCD) 또는 `DISPLAY_SSD1351_128` (1.5" OLED)
5. 업로드 → 화면에 IP 주소가 뜬다

## 배선 (XIAO ESP32S3)
| 디스플레이 핀 | XIAO 핀 | GPIO |
|---|---|---|
| VCC | 3V3 | |
| GND | GND | |
| SCL / SCK | D8 | 7 |
| SDA / MOSI / DIN | D10 | 9 |
| CS (오른쪽 / 유일한 디스플레이) | D1 | 2 |
| CS (왼쪽, 양쪽 눈 버전만) | D4 | 5 |
| DC | D2 | 3 |
| RES / RST | D3 | 4 |
| BL / BLK (LCD만) | D0 — **마이크 4개일 때(`MICS 4`, 기본)는 3V3에 바로** | 1 |

### 농인용 (기본 설정: `EYES 1`, `MICS 4`, `HAPTICS 1`) — 그림 `../drawings/wiring_deaf.png`
| 부품 | XIAO 핀 | GPIO |
|---|---|---|
| 진동 모터 오른쪽 / 왼쪽 (NPN 베이스, 1 kΩ) | D5 / D9 | 6 / 8 |
| 마이크 SCK (4개 공통) | D6 | 43 |
| 마이크 WS (4개 공통) | D7 | 44 |
| 마이크 SD: 오른쪽 쌍 (마이크 3·4) | D4 | 5 |
| 마이크 SD: 왼쪽 쌍 (마이크 1·2) | D0 | 1 |
| 마이크 L/R | 앞 마이크 → GND, 뒤 마이크 → 3V3 | |
| 마이크 VDD / GND | 3V3 / GND | |

- 마이크 4개 = I2S 2개(오른쪽 쌍 = 마스터, 왼쪽 쌍 = 슬레이브가 같은 SCK·WS를 받음) → **4개가 같은 순간에 녹음**된다.
  두 I2S가 핀 2개를 함께 쓰는 설정은 컴파일만 확인 — **실제 보드에서 확인 필요** (안 되면 `MICS 2`: 오른쪽 쌍만).
- D6·D7은 USB 시리얼(UART0) 기본 핀이라 **Tools > USB CDC On Boot: Enabled** (기본값) 필요 — 아니면 컴파일 오류로 알려 준다.
- 노트북 확인: `python -m vovi_hud.glasses_mic vovi-glasses.local` → 0.5초마다 마이크 4개 소리 크기(dBFS)와 방향.
  `--seconds 10 --out mics.wav`로 녹음. 하드웨어 없이: `python -m vovi_hud.glasses_mic --emulate --angle 60` + `python -m vovi_hud.glasses_mic`.
- 양쪽 눈(`EYES 2`)은 D4가 왼쪽 화면 CS라 마이크와 함께 못 쓴다 (`MICS 0`).

양쪽 눈 버전: 두 디스플레이의 VCC·GND·SCK·MOSI·DC·RST·BL은 같은 핀에 병렬로, **CS만 따로**(D1 오른쪽, D4 왼쪽).
왼쪽 디스플레이 배선은 안경 브리지를 따라 넘긴다. 노트북이 눈별 정렬·반전을 적용한 두 JPEG를 보내고(`"VB"`), 안경은 각각 그린다.

배터리: XIAO 뒷면 BAT+/BAT- 패드에 3.7 V LiPo (충전은 USB-C로). **USB-C에 가까운 패드가 BAT−** (Seeed 위키).
배터리로 켜면 5V 핀은 0 V — 디스플레이 VCC는 반드시 **3V3** (최대 700 mA, 디스플레이 2개 충분).

### 2026-11-24: 두 안경 모두 ESP32-S3 Super Mini — `#define BOARD 1` + `#define ROLE 0` (농인용) / `1` (청인용)
| Super Mini GPIO | 농인용 (ROLE 0) | 청인용 (ROLE 1) |
|---|---|---|
| 1 / 2 / 4 / 5 / 6 / 7 | LCD CS / BLK / SCL / SDA / DC / RES | 같음 |
| 8 / 9 | 진동 모터 오른쪽 / 왼쪽 (NPN 베이스, 1 kΩ) | – |
| 10 / 11 | 마이크 SCK / WS (4개 공통) | – |
| 12 / 13 | 마이크 SD 오른쪽 쌍 / 왼쪽 쌍 | – |
| B+ / B− (뒷면) | 배터리 (스위치 뒤) | 같음 |
그림: `../drawings/wiring_deaf.png` (농인용), `../drawings/wiring_hearing.png` (청인용). XIAO 배선은 `wiring_deaf_xiao.png` (`BOARD 0`).
마이크를 아직 안 달았으면 `MICS 0` (화면·모터는 그대로 동작).

### 브레드보드 시연 (2026-11-28, 안경과 별개): ESP32-S3 DevKitC-1 2개 — 그림 `../drawings/wiring_bench.png`
노트북 마이크 → 자막·수어 아바타 → **보드 A의 LCD**, 노트북 카메라 → 수어 인식 텍스트 → **보드 B의 투명 OLED**.
보드 A에는 INMP441 4개(소리 방향)와 진동 모터 4개도 연결.
| 보드 | `vovi_glasses_display` 설정 | mDNS |
|---|---|---|
| A: DevKitC-1 + 1.69" LCD + 마이크 4 + 모터 4 | `BOARD 2`, `ROLE 0`, **`BENCH 1`** | `vovi-bench-lcd.local` |
| B: DevKitC-1 + 투명 OLED 드라이버 | `BOARD 2`, `ROLE 1`, **`BENCH 1`** | `vovi-bench-toled.local` |

- `BOARD 2` (DevKitC-1): LCD·마이크 핀은 Super Mini와 같고, 모터만 **15 / 16 / 17 / 18** (오른쪽 앞 / 오른쪽 뒤 / 왼쪽 앞 / 왼쪽 뒤).
  DevKitC-1의 GPIO 44는 보드의 USB-UART 칩에 연결돼 있어 쓰지 않는다.
- `BENCH 1`: 안경과 이름이 겹치지 않음 → 안경을 켜 둬도 된다. OLED 바로 세움(FPC 아래), 모터는 USB 5V로 돌아서 `MOTOR_MAX_DUTY` 150 (평균 약 3 V).
- 배선: LCD CS 1 · BLK 2 · SCL 4 · SDA 5 · DC 6 · RES 7 · 마이크 SCK 10 · WS 11 · SD 오른쪽 12 / 왼쪽 13 (L/R: 앞 → GND, 뒤 → 3V3) ·
  모터 GPIO → 1 kΩ → NPN 베이스, 모터 + → 5V 핀, − → 컬렉터, 이미터 → GND, 1N4148 (띠 → 5V).
- PSRAM 없는 모델(N8)도 된다: "PSRAM Disabled"로 올리면 화면 버퍼를 내부 RAM에서 잡는다. R8 모델은 "OPI PSRAM".
- **ESP32 보드 패키지는 3.3.11** (4.0.0에서는 GFX Library 1.6.9 안에서 컴파일 오류 → 2026-11-27 3.3.11로 되돌림).
  컴파일 확인 (3.3.11, GFX 1.6.9, `BOARD 2`, `BENCH 1`): 보드 A (`ROLE 0`) 1,018 KB (PSRAM 없음) / 1,023 KB (OPI) ·
  보드 B (`ROLE 1`) 987 KB / 993 KB. Tools: 보드 "ESP32S3 Dev Module", USB CDC On Boot "Enabled". 실기 테스트는 아직.
```bash
.venv/bin/python -m vovi_hud.app --lang ko --display glasses --glasses-res 240 --glasses-host vovi-bench-lcd.local --hearing-glasses vovi-bench-toled.local --hearing-res 128x64 --hearing-cam local --haptics
.venv/bin/python -m vovi_hud.glasses_mic vovi-bench-lcd.local    # 마이크 4개 소리 크기·방향 (다른 터미널)
```
- 진동 방향은 앱이 카메라의 얼굴 위치로 정한다 (마이크 4개 방향은 `glasses_mic`에서 따로 보여 줌). 자막은 노트북 마이크.
- `.local`이 안 잡히면 화면에 뜬 IP를 넣는다. OLED가 거꾸로면 `OLED_FLIP` 1.

### 청인용 (2026-11-24): 화면 = ESP32-S3 Super Mini, 카메라 = ESP32-CAM — 그림 `../drawings/wiring_hearing.png`
| 보드 | 스케치 | Arduino 설정 |
|---|---|---|
| ESP32-S3 Super Mini (화면) | `vovi_glasses_display` 에서 **`#define BOARD 1`, `#define ROLE 1`** | 보드 "ESP32S3 Dev Module", PSRAM "QSPI PSRAM", Flash Size "4MB", USB CDC On Boot "Enabled" |
| **ESP32-S3 DevKitC-1 (화면, 2026-11-27~)** — 청인용 Super Mini 충전부 고장으로 교체 | 같은 스케치·같은 GPIO (`BOARD 1`, `ROLE 1`) | 보드 "ESP32S3 Dev Module", PSRAM: N8R8 등 R8 모델은 "OPI PSRAM", 모르면 "Disabled" · 전원: 배터리 + → **5V 핀**, − → GND (왼쪽 줄 아래), 드라이버 GND·CS는 오른쪽 줄 (GND 아래에서 2번째, GPIO1) · 카메라 전원은 **DevKitC-1 #2** (XIAO 없음, 아래) · 충전은 배터리 커넥터를 빼서 농인용 Super Mini에 꽂아서 · 배터리 꽂힌 채 DevKitC-1 USB 금지 |
| ESP32-CAM AI-Thinker (카메라) | **`vovi_esp32cam`** (새로, `secrets.h` 따로) | 보드 "AI Thinker ESP32-CAM" · 업로드는 ESP32-CAM-MB |

| LCD 핀 | Super Mini GPIO |
|---|---|
| CS / BLK / SCL / SDA / DC / RES | 1 / 2 / 4 / 5 / 6 / 7 (한쪽 긴 변에 나란히, 부팅 핀 0·3·45·46과 USB 19·20은 피함) |
| VCC / GND | 3V3 / GND |

- 이름: 화면 `vovi-hearing.local` (포트 3333), 카메라 `vovi-hearing-cam.local` (포트 3334, 프로토콜은 Sense 카메라와 같음 → 노트북 코드 그대로).
- 노트북: `python -m vovi_hud.app ... --hearing-glasses vovi-hearing.local --hearing-cam vovi-hearing-cam.local:3334`
- ESP32-CAM 전원은 **3.3 V → 3.3V 핀** (5V 핀에 배터리 직접 연결 금지). **2026-11-27 최종 (XIAO 없음): 카메라 1개 (`CAM_SIDE 'R'`), 전원은 DevKitC-1 #2** — 배터리 +/− 이음판 → #2의 5V / GND (왼쪽 줄 아래 2개), #2 3V3 (왼쪽 줄 맨 위) → ESP32-CAM 3.3V, #2 GND (오른쪽 줄 맨 위) → ESP32-CAM GND, #2에는 `vovi_cam_power_sleep`. (그 전 안: XIAO ESP32S3 1개 — 배터리 → +/− 이음판 → XIAO 뒷면 BAT+/BAT−, XIAO 3V3 → ESP32-CAM 3.3V, GND끼리.) 스위치 없음 (배터리 커넥터를 꽂으면 켜짐). (이전안: DevKitC-1 — 5V 핀 입력) DevKitC-1에는 `vovi_cam_power_sleep` (바로 deep sleep, 3V3 출력은 그대로; 다시 올릴 땐 BOOT 누른 채 RESET). 배터리가 연결된 채 DevKitC-1에 USB를 꽂지 말 것. Super Mini 3V3(200 mA)·ESP32 DevKit V1(AMS1117)은 카메라 전원으로 안 됨. 흰색 LED(GPIO4)는 꺼 둠.
- Super Mini는 핀 헤더가 납땜되어 오므로, 포드에 넣으려면 헤더를 떼거나 바짝 잘라 선을 직접 납땜.

## 실행
```bash
# 안경 없이 시험: 이 컴퓨터에서 가짜 안경 창 띄우기
.venv/bin/python -m vovi_hud.glasses_link --emulate
.venv/bin/python -m vovi_hud.app --display glasses --glasses-res 240 --glasses-host 127.0.0.1

# 실제 안경 (화면에 뜬 IP, 또는 vovi-glasses.local)
.venv/bin/python -m vovi_hud.app --display glasses --glasses-res 240 --glasses-host 192.168.x.x --flip h
# 양쪽 눈 + 보정
.venv/bin/python -m vovi_hud.app --display glasses --glasses-res 240 --glasses-eyes 2 --ipd 63 --glasses-host 192.168.x.x --flip h --glasses-calib
```
`--flip`은 광학(거울 + 하프 미러) 반사 방향에 맞춰 h / v / hv 중에서 고른다.

## 확인된 것 / 안 된 것
- 노트북 쪽 송신은 가짜 수신기로 확인: JPEG 128×128 약 4 KB, 240×240 약 8.4 KB / 프레임 (양쪽 눈 약 12 KB).
  양쪽 눈: 십자선이 각 눈에서 코 쪽으로 17 px 이동해 도착하는 것 확인.
  수신기가 프레임당 40 ms 걸린다고 가정하면 약 9~10 fps, 지연은 쌓이지 않음(오래된 프레임은 버림).
- **펌웨어는 아직 컴파일·실기 테스트를 하지 않았다** (부품 도착 후). ESP32-S3의 JPEG 디코딩 + SPI 전송
  시간이 실제 fps를 정한다.

## 청인용 안경 (카메라) — XIAO ESP32S3 Sense
같은 스케치에서 맨 위 설정만 바꾼다:
```cpp
#define EYES 1          // 청인용은 오른쪽 모듈 1개
#define HAS_CAMERA 1    // Sense 카메라 보드 사용
```
- 보드: Tools > Board > **XIAO_ESP32S3**, PSRAM > **OPI PSRAM** (카메라 프레임 버퍼가 PSRAM에 들어감).
- 카메라 핀은 Sense 카메라 커넥터 전용(GPIO 10·11·12·13·14·15·16·17·18·38·39·40·47·48)이라 디스플레이 핀(D0~D4, D8, D10)과 겹치지 않는다. **SD 카드는 꽂지 않는다** (SPI 공유).
- 카메라는 포트 **3334**로 JPEG(VGA 640×480, 약 25~40 KB)를 보내고, 노트북이 프레임마다 'A'로 응답 → 항상 최신 프레임만 (지연이 쌓이지 않음).
- 그림이 거꾸로/좌우 반대로 나오면 `CAM_VFLIP` / `CAM_HMIRROR`를 1로 (또는 노트북에서 `--hearing-cam-rotate 180`).
- Wi-Fi가 약하면 `CAM_SIZE FRAMESIZE_QVGA` (320×240: 인식 정확도 약 2 %p 감소).
- mDNS 이름: 농인용 `vovi-glasses.local`, 청인용 `vovi-hearing.local`.
- 컴파일 확인 (2026-11-19, ESP32 Arduino core 3.3.11, GFX Library for Arduino 1.6.7, JPEGDEC 1.8.4, XIAO_ESP32S3 + OPI PSRAM): 농인용 양쪽 눈 978 KB (29 %), 청인용 1,039 KB (31 %). 2026-11-24 농인용 기본값 (한쪽 눈 + 모터 2 + 마이크 4): XIAO 1,004 KB (30 %) · Super Mini ROLE 0 1,021 KB (77 %) · Super Mini ROLE 1 997 KB (76 %). **실기 테스트는 부품 도착 후.**
