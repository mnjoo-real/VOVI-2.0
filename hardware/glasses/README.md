# VoVi 안경 디스플레이 모듈

한쪽 눈용, 접은 돋보기 + 하프 미러 방식 (참고 영상 "How To Make Smart Glasses DIY at Home" 구조).
노트북이 화면을 그려 Wi-Fi로 보내고, 안경의 ESP32-S3가 OLED에 띄운다 (KCF 시제품의 무선 구조 확장).

```
[OLED] ──a──▶ [45° 거울] ──b──▶ [볼록렌즈 f] ──c──▶ [45° 하프 미러] ──s──▶ 눈
 (안경다리를 따라)                                        ↑ 바깥 풍경은 그대로 통과
```

## 안경에 보이는 화면
`python -m vovi_hud.app --display glasses --glasses-res 128|240`: `hardware/hud/HUD Design.jpg`의 front view
(방향 화살표 · 화자 · 수어 아바타 · 자막)를 안경 해상도로 그린다 (노트북에서는 픽셀을 키워 미리보기).
`display_128_vs_240.png`: 같은 순간 비교 — 자막·화살표·화자·표정은 둘 다 읽히지만, **손 모양은
128×128에서 뭉개지고 240×240에서 손가락이 보인다** → 수어를 보여주려면 240급 해상도가 필요.

## 3D 프린팅 안경테 (`cad/glasses_frame.scad`)
눈썹 위를 지나는 막대(brow bar) + 코받침 + 다리 2개. 시선을 가로지르는 것이 없다 (하프 미러가 눈 앞 30 mm).
다리는 모듈 윗면의 케이블타이 다리에 묶이고, 모듈 뒤에서 귀 뒤로 내려간다. 다리–앞부분은 M2×6 접시머리 셀프태핑 나사 1개씩.
| 치수 (기본 = 성인 여성 평균 근사값) | 값 | 변수 |
|---|---|---|
| 동공 간 거리 | 61 mm | `ipd` |
| 코받침 위치의 코 폭 | 17 mm | `nose_w` |
| 귀 윗부분: 동공 뒤로 / 높이 | 95 mm / +3 mm | `ear_x`, `ear_z` |
| 귀 앞 머리 폭 (확인용) | 150 mm | `head_w` |
→ 실제 치수를 `glasses_frame.scad`에 넣고 `python hardware/glasses/cad/make_plates.py`로 판을 다시 만든다
(출력: `cad/stl/plates/C_frame.stl` — 앞부분은 뒤집어서, 다리는 옆으로 눕혀서, 모두 지지대 없이)

**내 얼굴에 맞추기**: 사진을 `hardware/glasses/face/`에 넣으면 (git에 올라가지 않음) 치수를 뽑아 맞춘다.
1. 정면 사진: 정면을 보고, **신용카드(85.6 mm)를 이마에 대고** (크기 기준), 카메라는 눈높이 1 m 거리
2. 옆모습 사진: 옆에서, 귀 옆에 **자나 카드를 같이** 대고, 눈과 귀가 다 보이게
3. (선택) 위에서 내려다본 사진: 머리 폭 확인용

## 한쪽 눈 / 양쪽 눈
| | 한쪽 눈 | 양쪽 눈 |
|---|---|---|
| 모듈 | 오른쪽 1개 | 왼쪽 + 오른쪽 (같은 설계의 거울상) |
| 실행 | `--glasses-eyes 1` | `--glasses-eyes 2 --ipd <내 IPD>` |
| 정렬 | 필요 없음 | 두 화면이 1.5 m에서 겹치도록 각 화면을 코 쪽으로 이동 (IPD 63 mm → 1.2°, 240 px 화면에서 17 px) + 눈별 보정 |

**양쪽 눈 보정** (`vovi_hud/glasses_eyes.py`): `python -m vovi_hud.app --display glasses --glasses-eyes 2 --glasses-calib`
→ 두 눈에 십자선이 뜬다. 안경을 쓰고 먼 곳을 보며, 한쪽 눈의 십자선을 `j/l`(좌우) `i/k`(상하, 0.5 px) `u/o`(회전)로
움직여 하나로 겹치게 → `s` 저장 (`data/glasses_calib.json`), `y` 종료. `tab`으로 눈 전환, `f`로 반사 방향(flip) 변경.
사람 눈은 좌우 어긋남은 어느 정도 맞춰 주지만 **상하 어긋남은 거의 못 맞추므로** 상하를 먼저 맞춘다.

## 안경 2개 동시 사용 (농인용 + 청인용)
노트북 1대가 두 안경을 함께 다룬다:
| 안경 | 받는 것 | 보내는 것 |
|---|---|---|
| 농인용 (`--glasses-host`) | 자막 · 수어 아바타 · 화자 · 화자 방향 + 위쪽에 작게 "내 수어 ▶ (인식 결과)" | – |
| 청인용 (`--hearing-glasses`) | 상대(농인)가 한 수어를 글자로: 최신 단어 크게, 이전 2개 작게, 수어 중이면 점 3개 | 카메라 영상 (포트 3334) → 수어 인식 |

```bash
python -m vovi_hud.app --display glasses --glasses-res 240 --glasses-host <농인용 IP> --hearing-glasses <청인용 IP>
```
- 인식 모델: `--lang ko`이면 `models/recog/ksl` (KSL)이 있으면 그것, 없으면 ASL 500 모델. `--recog-model`로 지정 가능.
- 노트북에 "VoVi hearing glasses" 창이 열려 청인용 카메라 영상과 청인용 화면을 함께 보여준다.
- **하드웨어 없이 시험** (터미널 3개):
  `python -m vovi_hud.glasses_link --emulate` (농인용 화면) ·
  `python -m vovi_hud.glasses_link --emulate --port 3335` (청인용 화면) ·
  `python -m vovi_hud.glasses_cam --emulate --video <수어 영상.mp4>` (청인용 카메라; `--video` 없으면 웹캠)
  → `python -m vovi_hud.app --display glasses --glasses-res 240 --glasses-host 127.0.0.1 --hearing-glasses 127.0.0.1:3335 --hearing-cam 127.0.0.1:3334`

## 면접·시연용: 농인용 안경 1개 + 노트북 (청인용 안경 없이)
XIAO가 1개뿐일 때. 농인용 안경은 실제 하드웨어, 청인용 안경은 노트북이 대신한다 (양방향 그대로):
| 방향 | 입력 | 출력 |
|---|---|---|
| 청인 → 농인 | 노트북 마이크 (청인의 말) | **농인용 안경**: 자막 · 수어 아바타 |
| 농인 → 청인 | **노트북 웹캠** (농인의 수어, 청인용 안경 카메라 대신) | 노트북 "VoVi hearing glasses" 창 (왼쪽: 카메라, 오른쪽: 청인용 안경에 보일 화면) |

```bash
python -m vovi_hud.app --lang ko --display glasses --glasses-res 240 --glasses-host <농인용 안경 IP> --hearing-local
```
- 웹캠 1개를 두 쪽이 함께 쓴다. 웹캠이 농인(수어하는 사람)을 보도록 노트북을 놓는다.
- 다른 카메라(예: iPhone 연속성 카메라를 머리 높이에)를 청인 쪽 카메라로: `--hearing-local 1` (카메라 번호).
- 안경 없이 미리 해 보기: `python -m vovi_hud.glasses_link --emulate` 를 먼저 켜고 `--glasses-host 127.0.0.1`.
- 인식 단어를 대화 단어로 좁히기: `--recog-vocab demo`.
- 청인 쪽 창의 카메라 화면에 **MediaPipe가 추적하는 몸(상체)·양손 뼈대**가 실시간으로 그려진다
  (파랑 = 몸, 초록 = 왼손, 주황 = 오른손, 아래에 "손 n개 · 수어 중/대기"). 끄기: `--no-skeleton`.
- **Sense 카메라 흉내 내기** `--sense-sim`: 웹캠 영상을 XIAO ESP32S3 Sense가 보낼 영상과 같게 바꾼 뒤 인식한다.
  | 항목 | 근거 | 시뮬레이션 |
  |---|---|---|
  | 센서 비율 | 데이터시트(`참고문헌/XIAO ESP32S3 Sense.pdf`): OV3660, 2048×1536 = 4:3 | 웹캠 16:9 → 가운데 4:3로 자르기 |
  | 해상도 | 펌웨어 `CAM_SIZE FRAMESIZE_VGA` | 640×480 (`--sense-size qvga` → 320×240) |
  | 압축 | 펌웨어 `CAM_QUALITY 14` ≈ VGA 한 장 25~40 KB | JPEG로 압축했다 풀기, 한 장 약 32 KB가 되게 품질 자동 조절 (`--sense-kb`) |
  | 프레임 수 | Wi-Fi, 한 번에 한 장 | 초당 15장 (`--sense-fps`, **추정값** — 실제 보드에서 측정 필요) |
  | 화각 | 데이터시트에 없음 | 기본은 자르지 않음. 알면 `--sense-hfov <도>` |
  창 위쪽 상태 줄에 `Sense sim 640x480 JPEG q.. .. KB`가 보인다.

## 폴더
| 경로 | 내용 |
|---|---|
| **`drawings/`** | **발표용 조립도** (`cad/render_drawings.py`가 `cad/glasses_assembled.scad`에서 생성): `glasses_assembly_sheet.png` (16:9 한 장), `glasses_assembled_3d.png` (입체), `glasses_top_lightpath.png` (빛의 경로), `glasses_side.png` (크기) |
| `optics/optics.py` | 광학 계산: 거리 a·b·c, 시야각, 필요한 렌즈 지름, 거울/하프 미러 크기, 초점 민감도. `--write`로 `cad/params.scad` 생성 |
| `cad/params.scad` | 계산 결과 (직접 고치지 말고 optics.py로 다시 생성) |
| `cad/vovi_glasses_module.scad` | 3D 프린팅 부품 (OpenSCAD, 파라메트릭): `PART` = assembly / housing / lid / carriage / bs_clamp, `SHOW_LID=false`로 내부 광로 보기 |
| **`cad/stl/plates/`** | **출력용 판 STL 4종** (X1 Carbon 256 mm 판, 출력 방향·배치·마우스 이어 포함) — `PRINT.md` |
| `cad/stl/parts/` | 부품별 STL (설계 방향). `cad/make_plates.py`가 모든 `.scad`에서 다시 생성 |
| `cad/pods.scad` | 전자부품 포드(XIAO + 배터리 + 스위치), 카메라 포드(청인용, XIAO Sense) |
| `cad/pod_preview.scad` | 전자 포드 안 모습 (미리보기만): 배터리 · 보드 · 스위치 (+ 청인용 LDO) — `cad/preview_pod_{xiao,supermini}_{open,exploded}.png` |
| `cad/near_eye.scad` | **근접 화면 버전** (투명 OLED / LCD / LCD + 렌즈를 눈 바로 앞에, 옆 광학 하우징 없음) — `FINAL_DESIGN.md` 7장 (초점 문제 주의) |
| `cad/haptic_parts.scad` · `cad/glasses_deaf_haptics.scad` | **진동 모터 클립·컵** (속 빈 다리에 끼워 미끄러짐) · 농인용 안경 + 모터 조립 — `FINAL_DESIGN.md` 4장 |
| `cad/cam_esp32.scad` · `cad/glasses_hearing.scad` | **ESP32-CAM 카메라 포드** (왼쪽 다리, Sense 대신) · 청인용 안경 전체 조립 — `FINAL_DESIGN.md` 6장 |
| `cad/preview_*.png` | 위·옆·정면 렌더링 (빨간 선 = 중심 광선) |
| `cad/bench_jig.scad` | **지금 출력할 것**: 벤치 테스트 지그 (눈금 레일 + 디스플레이·렌즈·하프 미러 받침) + 공차 테스트 판 |
| `firmware/` | ESP32-S3: Wi-Fi로 JPEG 화면을 받아 LCD/OLED에 표시 (`firmware/README.md`) |
| `PARTS.md` | 부품 사양·수량 |
| `PRINT.md` | **출력 가이드**: 판 목록·횟수·예상 시간·슬라이서 설정·조립 순서 |

```bash
.venv/bin/python hardware/glasses/optics/optics.py --f 75 100 --face 35       # 렌즈 비교
.venv/bin/python hardware/glasses/optics/optics.py --face 35 --write           # 선택한 값으로 CAD 갱신
```

## 현재 설계 (기본값)
| 항목 | 값 | 이유 |
|---|---|---|
| 디스플레이 | **1.69" IPS LCD 240×280 (ST7789)**, 화면 27.97×32.63 mm (구매품) | 손가락이 보이는 240급 해상도. LCD는 검은색에 빛이 약간 샘 (OLED는 비교 실험용) |
| 렌즈 | **v2 (2026-11-24, 소형화): 평볼록 Ø30, f 75 mm — 구매 필요**. (v1은 구매한 f 약 110·Ø50 유리 볼록렌즈) | 모듈 길이 140 → 78 mm. 볼록면은 눈(하프 미러) 쪽 |
| 상이 떠 보이는 거리 | 1.5 m | 대화 상대를 보면서 초점 이동 없이 읽기 |
| OLED→렌즈 경로 a+b | 102.5 mm (a 79.5 + b 23) | d = f·V/(f+V) |
| 시야각 | 15.5°, 15.4 px/° | 구글 글래스(약 15°) 수준 |
| 거울 | 아크릴 거울 1 mm, **v2: 43×36 mm** (최소 40.2×33.1; v1은 60×50), 45° 벽에 폼테이프 | 바닥에 세우고 귀 쪽 모서리에 밀어 넣으면 위치가 맞음 — 광선 묶음을 여유 있게 받음, 코 쪽 끝은 렌즈 앞에서 멈춤 |
| 하프 미러 | 아크릴 50:50, 3 mm, **v2: 30×24 mm** (최소 27.1×21.7 — 시야각이 22°로 넓어져 커짐; v1은 25×20), 눈 앞 30 mm | 안경알(눈 앞 약 12 mm)과 부딪히지 않게 |
| 하프 미러 고정 | 바깥쪽 세로 모서리만 잡는 팔 | 위·아래에 막대가 있으면 정면 시야를 가림 (렌더링에서 확인 후 변경) |

### 설계 중 찾은 제약 (중요)
1. **초점 민감도**: OLED가 렌즈 쪽으로 1 mm만 움직여도 상의 거리가 1.3 m ↔ 1.8 m로 바뀐다
   (f 75면 1.2 ↔ 2.1 m). → OLED 받침(carriage)이 ±10 mm 미끄러지고 M2 나사로 고정되게 설계.
   계산값에 고정해서 출력하면 거의 확실히 초점이 안 맞는다.
2. **얼굴 간섭**: 1.5" OLED 보드(약 40 mm)를 넣으면 하우징 폭이 약 48 mm. 하우징 안쪽 벽이
   얼굴 옆면 바깥에 있으려면 광축이 눈에서 약 61 mm 옆(`--face 35` 기준)에 와야 하고, 그만큼
   렌즈→눈 거리가 길어져 **f 75는 지름 32 mm 렌즈가 필요** (25 mm로는 화면 가장자리가 잘림).
   f 100 / 지름 30이 필요 25.5 mm로 들어맞는다. `--face`는 본인 얼굴을 재서 넣을 것
   (눈동자 → 눈꼬리 옆 피부까지 가로 거리).
3. **하프 미러 위치**: 45°로 세운 판은 폭의 0.7배만큼 앞뒤로 차지한다 → 눈 앞 30 mm.

## 구매 목록
**`PARTS.md`** — 부품별 필수 사양, 한쪽 눈 / 양쪽 눈 버전 수량, 사지 말 것, 받은 뒤 확인할 것.

## 순서
1. **벤치 테스트 (CAD 전에)**: 판 위에 자를 붙이고 OLED·거울·렌즈·하프 미러를 블루택으로 고정.
   먼 곳을 보며 글자가 선명해질 때까지 OLED를 움직여 a를 실측 → `optics.py`의 값과 비교.
   지금 가진 SSD1306(0.96")으로도 가능 (`--display 0.96`).
2. 실측값으로 `params.scad` 수정 또는 `optics.py` 옵션 조정 후 `--write`.
3. OpenSCAD에서 `PART = "assembly"`로 확인 (명령줄: `/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD -o stl/housing.stl -D 'PART="housing"' vovi_glasses_module.scad`) (빨간 선 = 중심 광선, 콘솔에 WARNING이 없어야 함),
   부품별로 STL 내보내기 → 검은 무광 PLA/PETG, 0.2 mm 층, 렌즈·거울 홈은 +0.2~0.3 mm 공차.
4. 화면 반전(거울 2번 반사)은 소프트웨어 `--flip`으로 맞춘다.

## 아직 확인하지 않은 것
- 부품은 OpenSCAD 2026.10.11로 렌더링·STL 내보내기까지 확인 (경고 없음). 실제 출력·조립은 아직.
- 광학 값은 1차(얇은 렌즈) 근사: 실제 렌즈 두께·수차, OLED 밝기(하프 미러를 거친 밝기)는 벤치 테스트로 확인.
- 하우징이 안경다리에 맞는지는 실제 안경의 다리 위치·굵기(`temple`, `temple_y`)를 재서 맞춰야 한다.

## v2 (소형화) — **2026-11-24 CAD에 적용** (`params.scad` = f 75·Ø30, `module_geom.scad` board 32.1×49×3.6 = 실측 LCD 31.1×48.0×3.1 + 여유·slide ±8)
| | v1 (f 110·Ø50) | **v2 (f 75·Ø30)** |
|---|---|---|
| 모듈 (하우징+뚜껑+클램프) | 140 × 90 × 60 mm | **76.6 × 74.4 × 63 mm** (실측 LCD 기준; 길이 −45%, 부피 약 −51%) |
| 디스플레이–렌즈 | 102.5 mm | 71.4 mm |
| 시야각 · 화소/° | 15.5° · 15.4 | 22.2° · 10.8 (화면이 더 크게 보이고 약간 덜 촘촘) |
| 초점 민감도 (LCD ±1 mm) | 1.31 ↔ 1.75 m | 1.16 ↔ 2.11 m → 받침 미끄럼 ±8 mm |
| 출력물 (판 A 1세트) | 약 86 g | 약 60 g |

- 높이 63 mm는 **LCD 기판 높이(실측 48 mm)**가 정한다 (추정 44 mm일 때 58 mm).
- v1로 돌아가기: `optics.py --display 1.69 --f 110 --lens-d 50 --write`, `module_geom.scad`에서 `board = [46, 46, 5]`, `slide = 15`.

### (이전 계획 기록)
v1 크기: 모듈 13.9 × 5.6 × 6.0 cm, 한쪽 눈 약 150 g, 양쪽 눈 폭 약 29 cm (렌즈 Ø50 f110 + 넉넉한 홈).
v2 시안 (2026-11-18 계산, 1.69" LCD 그대로):
| 항목 | 값 |
|---|---|
| 렌즈 | 평볼록 유리 **Ø30, f 75** (±5) — 검색 `평볼록렌즈 30mm 75mm` |
| 명령 | `optics.py --display 1.69 --board <실측 보드 폭> --f 75 --lens-d 30 --b 40 --write`, `module_geom.scad`: `board = [실측 폭+2, 실측 높이+2, 5]`, `slide = 8` |
| 결과 | 모듈 약 7.7 × 6.4 × 5.4 cm (보드 높이 40 추정), 출력물 약 45 g, 한쪽 눈 약 100 g, 양쪽 눈 폭 약 22 cm, 시야각 22° |
- 렌즈를 하프 미러 가까이(b 40, c 20.5) 두어 필요한 렌즈 지름을 줄였다 (D ≥ 2·e·tan(FOV/2) + 6).
- 240×240 1.3" LCD로 바꿔도 약 5 mm만 줄고 CS 핀 없는 모듈이 많아 양쪽 눈 버전이 막힘 → 1.69" 유지.
