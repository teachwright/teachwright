"""세특 낱말 잇기: 코드가 없는 세특 문장을 성취기준 문장의 핵심 낱말로 잇는다 (추정, 보고서의 △).

흔한 말(방법·과정·문제 등)과 성취기준에 늘 붙는 동사(이해·설명·탐구 등)는 빼고, 조사·활용 어미를 떼어
"분류할" → "분류", "부력을" → "부력" 처럼 줄기만 견준다. 두 글자 낱말("온도", "진로")은 끝 글자를 떼지 않는다.
"""

from __future__ import annotations

import re

# 핵심 낱말이 한 문장에 이만큼 함께 나와야 이어졌다고 본다
MIN_SHARED_WORDS = 2
MAX_SHOWN_WORDS = 4
MIN_WORD = 2
PARTICLES = ("으로", "에서", "에게", "과", "와", "을", "를", "이", "가", "은", "는", "의", "에", "로", "도", "만")
VERB_ENDINGS = ("한다", "하는", "하고", "하며", "하여", "하게", "하기", "하다", "된다", "되는", "되어", "할", "함", "한")
# 이 말로 시작하면 뺀다 (성취기준 동사·연결 말)
STOP_PREFIXES = ("이해", "설명", "탐구", "조사", "분석", "비교", "이용", "활용", "사용", "나타", "표현", "수행", "적용",
                 "파악", "제시", "구분", "인식", "이루", "알고", "알아", "알며", "있", "통해", "위해", "위한", "대한", "대해",
                 "관련", "다양", "여러", "가지", "자신", "바탕", "따라", "따른", "이러", "이를", "그것")
# 이 말과 같으면 뺀다 (어느 성취기준·세특에나 나오는 흔한 말)
STOP_WORDS = frozenset(["방법", "과정", "문제", "관계", "특징", "내용", "경우", "사례", "의미", "상황", "활동", "중요성",
                        "역할", "태도", "자세", "일상생활", "생활", "일상", "방안", "결과", "원리", "개념", "요소", "종류",
                        "다른", "모습", "정도", "주변", "실생활", "능력", "자료", "주제", "참여", "해결"])


def _strip(token: str, endings: tuple[str, ...]) -> str:
    for ending in endings:
        if token.endswith(ending) and len(token) - len(ending) >= MIN_WORD:
            return token[: -len(ending)]
    return token


def statement_words(statement: str) -> list[str]:
    """성취기준 문장의 핵심 낱말 (조사·어미를 떼고 흔한 말을 뺀 것). 문장 차례대로."""
    words: list[str] = []
    for token in re.findall(r"[가-힣]{2,}", statement):
        word = _strip(_strip(token, PARTICLES), VERB_ENDINGS)
        if word in STOP_WORDS or word.startswith(STOP_PREFIXES) or word in words:
            continue
        words.append(word)
    return words


def sentences(lines: list[str]) -> list[str]:
    return [part for line in lines for part in re.split(r"(?<=[.!?。])\s+", line) if part.strip()]


def linked_words(statements: list[str], record_sentences: list[str]) -> list[str]:
    """한 문장에 함께 나온 핵심 낱말이 가장 많은 문장의 낱말 (MIN_SHARED_WORDS 보다 적으면 빈 목록).

    같은 코드를 두 과목이 쓰면 문장이 둘이라 낱말을 합쳐 견준다.
    """
    words = list(dict.fromkeys(word for statement in statements for word in statement_words(statement)))
    best: list[str] = []
    for sentence in record_sentences:
        shared = [word for word in words if word in sentence]
        if len(shared) > len(best):
            best = shared
    return best[:MAX_SHOWN_WORDS] if len(best) >= MIN_SHARED_WORDS else []
