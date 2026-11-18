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
| BL / BLK (LCD만) | D0 | 1 |

양쪽 눈 버전: 두 디스플레이의 VCC·GND·SCK·MOSI·DC·RST·BL은 같은 핀에 병렬로, **CS만 따로**(D1 오른쪽, D4 왼쪽).
왼쪽 디스플레이 배선은 안경 브리지를 따라 넘긴다. 노트북이 눈별 정렬·반전을 적용한 두 JPEG를 보내고(`"VB"`), 안경은 각각 그린다.

배터리: XIAO 뒷면 BAT+/BAT- 패드에 3.7 V LiPo (충전은 USB-C로). **USB-C에 가까운 패드가 BAT−** (Seeed 위키).
배터리로 켜면 5V 핀은 0 V — 디스플레이 VCC는 반드시 **3V3** (최대 700 mA, 디스플레이 2개 충분).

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
- 컴파일 확인 (2026-11-19, ESP32 Arduino core 3.3.11, GFX Library for Arduino 1.6.7, JPEGDEC 1.8.4, XIAO_ESP32S3 + OPI PSRAM): 농인용 양쪽 눈 978 KB (29 %), 청인용 1,039 KB (31 %). **실기 테스트는 부품 도착 후.**
