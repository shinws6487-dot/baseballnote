"""닉네임 규칙: 보이지 않는 글자 막기 + '같은 이름' 비교용 표준 모양.

같은 팀 안에서는 같은 닉네임을 못 쓰게 해요 (코치 이름 흉내 막기, community.nickname_taken).
그런데 눈으로는 똑같아 보여도 컴퓨터에게는 다른 글자일 수 있어요.
- 폭이 없는 글자: '김코치' 사이에 U+200B(보이지 않는 띄어쓰기)를 끼우면 화면에는 그대로 '김코치'
- 모양만 같은 다른 글자: 전각 'Ａ'와 반각 'A', 합쳐진 한글과 자모로 나뉜 한글
그래서 비교할 때는 유니코드 NFKC 정규화(같은 모양 글자를 한 가지로 맞추기) → 빈칸 없애기 →
대소문자 무시(casefold) 순서로 '표준 모양'을 만들어 비교해요.
"""
from __future__ import annotations

import unicodedata


def has_invisible(text: str) -> bool:
    """폭 없는 공백·방향 바꾸기 같은 '보이지 않는 서식 글자'(유니코드 분류 Cf)가 들어 있는지."""
    return any(unicodedata.category(ch) == "Cf" for ch in text)


def canonical_nickname(name: str) -> str:
    """닉네임 비교용 표준 모양 (저장은 사용자가 쓴 그대로 해요)."""
    text = unicodedata.normalize("NFKC", name)
    text = "".join(ch for ch in text if not ch.isspace() and unicodedata.category(ch) != "Cf")
    return text.casefold()
