"""Language profiles: everything that differs between the Korean/KSL and English/ASL HUD.

    python -m vovi_hud.app --lang ko     # Korean speech -> KSL (default)
    python -m vovi_hud.app --lang en     # English speech -> ASL (English-language demos)

The renderer, player, keypoint format and evaluation tools are shared; a profile only
picks the STT language, the text analysis (sentence type + gloss order), the sign
dictionary folder, mouthing rules, fingerspelling clips and the on-screen strings.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class Profile:
    code: str                     # STT / mouthing language
    sign_language: str
    sign_dir: Path
    classify: Callable
    make_translator: Callable
    test_sentences: list[str]
    stt_prompt: str
    hallucinations: tuple[str, ...]
    ui: dict = field(default_factory=dict)


def _ko() -> Profile:
    from .sign import grammar
    from .sign.gloss import GlossTranslator
    return Profile(
        code="ko", sign_language="KSL", sign_dir=ROOT / "data" / "signs",
        classify=grammar.classify, make_translator=GlossTranslator,
        test_sentences=[
            # worded with signs in the AI-Hub dictionary (no 회의 / 보고서 / 점심 / 준비 there)
            "안녕하세요 오늘 일을 시작하겠습니다",
            "일 다 끝났어요?",
            "회의실 어디에 있어요?",
            "오늘 회사 안 가요",
            "다음 월요일까지 계획을 확인해 주세요",
            "질문 있으면 말씀해 주세요",
            "같이 밥 먹으러 가자",
            "와 정말 대단하다!",
        ],
        stt_prompt="회의, 보고서, 발표, 일정, 프로젝트",
        hallucinations=("시청해주셔서", "구독과 좋아요", "MBC 뉴스", "자막 제공"),
        ui={"no_camera": "카메라를 열 수 없습니다. 시스템 설정 > 개인정보 보호 > 카메라에서 터미널 권한을 확인하세요.",
            "stt_loading": "STT 로딩 중…", "mic_off": "마이크 꺼짐 (SPACE: 테스트 문장)", "listening": "듣는 중",
            "waiting": "수어 대기 중", "stand": "몸이 보이게 서 주세요", "sign": "수어", "fs": "지문자",
            "no_sign": "수어 없음", "grammar_off": "문법표지 꺼짐", "mouthing_off": "입모양 꺼짐", "queue": "대기",
            "nmm": "비수지 채널", "no_face": "얼굴 인식 안 됨", "calib": "중립 표정 보정 중…",
            "no_frame": "카메라 프레임을 읽지 못했습니다."},
    )


def _en() -> Profile:
    from .sign import grammar_en
    from .sign.gloss_en import GlossTranslatorEn
    return Profile(
        code="en", sign_language="ASL", sign_dir=ROOT / "data" / "signs_asl",
        classify=grammar_en.classify, make_translator=GlossTranslatorEn,
        test_sentences=[
            # worded with signs that exist in ASL Citizen (no REPORT / QUESTION / PREPARE there)
            "Hello, let's start today's meeting.",
            "Did you finish the document?",
            "Where is the meeting?",
            "We are not meeting today.",
            "Please send the document next Monday.",
            "If you don't understand, please ask me.",
            "Let's go eat lunch together.",
            "Wow, that is amazing!",
        ],
        stt_prompt="meeting, report, presentation, schedule, project",
        hallucinations=("Thank you for watching", "Thanks for watching", "Subtitles by", "Please subscribe"),
        ui={"no_camera": "Cannot open the camera. Check System Settings > Privacy & Security > Camera.",
            "stt_loading": "Loading STT…", "mic_off": "Mic off (SPACE: test sentence)", "listening": "Listening",
            "waiting": "Waiting for speech", "stand": "Stand so your upper body is visible", "sign": "Sign",
            "fs": "Fingerspelling", "no_sign": "No sign", "grammar_off": "grammar markers off",
            "mouthing_off": "mouthing off", "queue": "queue", "nmm": "Non-manual channels",
            "no_face": "No face detected", "calib": "Calibrating neutral face…",
            "no_frame": "Could not read a camera frame."},
    )


PROFILES = {"ko": _ko, "en": _en}


def get(code: str) -> Profile:
    return PROFILES[code]()
