# 윈도우 노트북에서 ASL 단어 추출 나눠 하기 (801 ~ 2,731번째 단어)

Mac은 **1~800번째 단어**(500 + 대화 단어 300)를, 윈도우는 **801~2,731번째 단어**(1,931개, 영상 약 55,000개)를 맡는다.
영상은 Microsoft ASL Citizen 서버에서 바로 읽으므로 따로 내려받을 필요가 없다. 결과(`.npz` 파일들)만 Mac으로 옮기면
Mac에서 2,731단어 학습 파일을 만든다.

> ASL Citizen 라이선스: 연구용, 재배포 금지. 추출 결과는 본인 PC·본인 클라우드에만 둔다.

---

## 0. 윈도우의 Claude Code에게 맡기는 경우
`VOVI-2.0` 폴더에서 Claude Code를 열고 이렇게 요청하면 된다:

> `vovi_recog/WINDOWS_EXTRACT.md` 를 읽고 그대로 진행해 줘. Python 3.12 가상환경을 만들고 패키지를 설치한 뒤,
> CPU 코어 수에 맞춰 `--workers` 를 정해서 801~2,731번째 단어 추출을 백그라운드로 실행해 줘.
> 진행 상황(videos/min, ETA)을 알려 주고, 끊기면 같은 명령으로 다시 이어서 실행해 줘.
> `data/asl_recog_vocab.txt` 와 Mac 쪽 범위(1~800)는 바꾸지 말 것.

Claude가 지켜야 할 것:
- **추출 범위는 `--tier 2731 --skip-first 800` 고정** (Mac이 1~800을 하고 있음).
- 결과 `.npz` 파일(`data/aslc_recog/`)은 **git에 올리지 않는다** (ASL Citizen 라이선스, `.gitignore`에 이미 제외).
- 추출이 끝나면 3장의 방법으로 결과 폴더를 압축해 Mac으로 옮기도록 안내한다.

## 1. 준비 (처음 한 번)

1. **Python 3.12** 설치: <https://www.python.org/downloads/> 에서 3.12.x Windows installer (64-bit).
   설치 첫 화면에서 **"Add python.exe to PATH"** 체크.
2. **Git** 설치: <https://git-scm.com/download/win> (기본 옵션 그대로).
3. **명령 프롬프트(cmd)** 를 열고:
   ```bat
   cd %USERPROFILE%\Desktop
   git clone https://github.com/mnjoo-real/VOVI-2.0.git
   cd VOVI-2.0
   py -3.12 -m venv .venv
   .venv\Scripts\python -m pip install --upgrade pip
   .venv\Scripts\pip install "mediapipe==0.10.21" "numpy<2" opencv-python certifi
   ```
   비공개 저장소라 `git clone` 때 GitHub 로그인 창이 뜨면 로그인한다.
4. **단어 순서 파일 확인**: `data\asl_recog_vocab.txt` 는 저장소에 들어 있다 (git clone으로 함께 받아짐).
   **이 파일이 Mac과 똑같아야** 두 컴퓨터가 같은 단어를 겹치지 않게 나눈다 (Mac: 1~800, 윈도우: 801~).
   - 확인: `# 501..800: conversation words` 줄이 있고, 주석을 뺀 단어 줄이 2,731개면 맞다. 이 파일은 고치지 말 것.
5. 절전 끄기: *설정 → 시스템 → 전원* 에서 전원 연결 시 **화면 끄기·절전 = 안 함**. 노트북은 충전기에 꽂아 둔다.

## 2. 실행

```bat
cd %USERPROFILE%\Desktop\VOVI-2.0
.venv\Scripts\python -m vovi_recog.extract --tier 2731 --skip-first 800 --workers 4
```
- `--workers` = 동시에 처리할 영상 수. **CPU 코어 수 정도** (4코어 → 4, 6코어 → 5~6). 작업 관리자 → 성능 → CPU에서 "코어" 수를 본다.
  너무 크면 오히려 느려지거나 메모리가 부족해진다.
- 처음 실행할 때 단어 분할 정보(csv)와 얼굴 모델(`models\face_landmarker.task`)을 자동으로 내려받는다.
- 화면에 `[recog] tier 2731 (glosses 801..2731): 1931 glosses, 5xxxx videos to do` 가 나오면 시작된 것.
  100개마다 속도(videos/min)와 남은 시간(ETA)이 나온다.
- **중간에 꺼도 된다.** 같은 명령을 다시 실행하면 이미 끝난 영상은 건너뛴다 (인터넷이 끊겨도 마찬가지).
- 끝까지 가면 `[recog] 5xxxx/5xxxx` 가 마지막 줄. 그 뒤 한 번 더 실행해서 `0 videos to do` 가 나오면 완료.

## 3. 결과를 Mac으로 옮기기

결과는 `data\aslc_recog\videos\` 아래 `train`, `val`, `test` 폴더에 영상마다 `.npz` 하나씩 생긴다 (약 1 GB 예상).

1. 윈도우에서 `data\aslc_recog\videos` 폴더를 압축 (마우스 오른쪽 → 압축) → Google Drive 등으로 Mac에 옮긴다.
2. Mac에서 압축을 풀어 `~/Desktop/ISEF/VOVI-2.0/data/aslc_recog/videos/` 에 **합친다** (같은 이름은 덮어써도 된다).
3. Mac에서 2,731단어 학습 파일을 만든다:
   ```bash
   cd ~/Desktop/ISEF/VOVI-2.0 && .venv/bin/python -m vovi_recog.extract --pack 2731
   ```
   마지막 줄에 `(N videos not extracted yet)` 가 없으면 전부 모인 것. 결과 `data/aslc_recog/asl_kp_2731.npz` 를
   Drive `MyDrive/VoVi/` 에 올리고 `notebooks/train_recog_colab.ipynb` 를 실행한다 (`t2731_noface`).

## 문제 해결
| 증상 | 해결 |
|---|---|
| `py` 명령이 없다 | Python 설치 때 PATH 체크를 안 한 것: 다시 설치하며 체크, 또는 `python` 으로 바꿔 실행 |
| `pip install mediapipe` 실패 | Python이 3.12 64-bit인지 확인 (`py -3.12 --version`). 3.13은 mediapipe 0.10.21이 지원하지 않는다 |
| `download failed` 가 반복 | 인터넷 확인 후 같은 명령 다시 실행 (끝난 영상은 건너뜀) |
| `track failed` 가 가끔 | 손상된 영상 몇 개는 정상. Mac에서 pack할 때 빠진 개수로 표시된다 |
| 매우 느림 (분당 5개 미만) | `--workers` 를 줄이거나, 다른 프로그램을 닫는다 |
