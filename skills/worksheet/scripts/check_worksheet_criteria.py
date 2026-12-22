"""교사용 정답이 채점 기준(point)·해설(explain)과 맞는지 견준다.

2026-12-15 재평가에서 정답은 a=3, b=2인데 채점 기준에는 "a=2, b=3을 구하면 만점"이라고 적힌 학습지가 나왔다.
보는 것 (같은 문항·도전 과제·활동 안에서만):
  - 문자 값: 정답에 나온 "x=3" 꼴의 값. 채점 기준·해설의 같은 문자 값이 하나도 겹치지 않으면 알린다.
  - 선택형 번호와 O·X: "정답은 ③", "정답은 X"라고 쓴 글이 answer와 다르면 알린다.
답이 맞는지 다시 푸는 것은 아니다. 풀어 보는 검산은 references/answer-review.md 대로 따로 한다.
쓰는 법: criteria_conflicts(doc) -> 알림 목록. 명령으로는 check_worksheet_answers.py 가 함께 본다.
"""

from __future__ import annotations

import re
from fractions import Fraction

FIELDS = (("point", "채점 기준"), ("explain", "해설"))
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩"
MARKS = {"O": "O", "○": "O", "X": "X", "×": "X"}
# 계수·식의 일부(3x=, +y=, )x=)가 아닌 홀로 선 문자 = 값
ASSIGN = re.compile(r"(?<![0-9A-Za-z)\]+\-*/^_])(?=([A-Za-z])=([^,;→가-힣\n]+))")
NUMBER = re.compile(r"(-?\d+(?:\.\d+)?(?:/\d+)?)\s*(?:mm|cm|km|m|kg|g|s|mL|L|%|°|℃|N|J|V|A|W|Ω)?")
# "오답 ①", "정답은 ①이 아니라", "답이 2번 모두 같다"(횟수)는 정답을 말한 것이 아니다
STATED = re.compile(rf"(?<!오)답(?:은|이|:)?\s*(?:([{CIRCLED}])|(\d{{1,2}})\s*번(?=이[다고며므]|입니다|임|\s*[.,)]|\s*$)|([OX○×])(?![A-Za-z]))"
                    r"(?!\s*번?[이가]?\s*아니)")
WRONG = re.compile(r"오답|틀[리린렸]|잘못|실수|않|아니|거짓")
RIGHT = re.compile(r"정답|만점|바른|구하면|맞")


def _normal(text: str) -> str:
    """수식 표지와 빈칸을 걷고 빼기·분수·천 단위 쉼표를 한 꼴로 만든다."""
    text = re.sub(r"\{\[[^\]\n]*\]\}|\*\*|[{}]|\[\[|\]\]", "", text)
    text = re.sub(r"[−–－]", "-", text)
    text = re.sub(r"\s*\bover\b\s*", "/", text)
    text = re.sub(r"(\d),(?=\d{3}(?!\d))", r"\1", text)
    return re.sub(r"[ \t]*([=+\-*/×÷])[ \t]*", r"\1", text)


def _value(right: str) -> Fraction | None:
    """'3×2-2=4. 검산' -> 4. 수로 끝나지 않는 식(2y-1 따위)은 None."""
    right = re.split(r"\.(?!\d)|[ \t]+(?=[A-Za-z]=)|(?<=.)\(", right, maxsplit=1)[0]
    for piece in reversed(right.split("=")):
        found = NUMBER.fullmatch(piece.strip(" \t)'\"”’"))
        if found:
            number = found.group(1)
            return None if number.endswith("/0") else Fraction(number) if "." not in number or "/" not in number else None
    return None


def _values(text: str) -> dict[str, set[Fraction]]:
    """글에 나온 문자 값을 {문자: 값들}로 모은다."""
    found: dict[str, set[Fraction]] = {}
    text = _normal(text)
    for match in ASSIGN.finditer(text):
        if re.search(r"/\d+[ \t]*$", text[:match.start()]):     # (1/2) x=3 의 계수
            continue
        value = _value(match.group(2))
        if value is not None:
            found.setdefault(match.group(1), set()).add(value)
    return found


def _claims(text: str) -> str:
    """틀린 답의 예만 말하는 문장('x=4로 쓰면 오답')을 뺀다."""
    sentences = re.split(r"(?<=[.!?])\s+|\n", text)
    return "\n".join(s for s in sentences if RIGHT.search(s) or not WRONG.search(s))


def _join(value) -> str:
    if isinstance(value, list):
        return "\n".join(_join(item) for item in value)
    return value if isinstance(value, str) else ""


def _option(item: dict) -> str:
    """선택형이면 정답 보기의 글."""
    answer, options = item.get("answer"), item.get("options")
    if isinstance(answer, int) and not isinstance(answer, bool) and isinstance(options, list) \
            and 1 <= answer <= len(options):
        return _join(options[answer - 1])
    return ""


def _shown(values: set[Fraction], letter: str) -> str:
    return "·".join(f"{letter}={value}" for value in sorted(values))


def _stated_conflict(item: dict, text: str) -> str | None:
    """'정답은 ③', '정답은 X' 라고 적은 글이 answer 와 다르면 (적힌 답). 같은 답을 말한 곳이 하나라도 있으면 None."""
    answer, wrong = item.get("answer"), []
    for circled, number, mark in STATED.findall(text):
        if mark and isinstance(answer, str) and answer.strip() in MARKS:
            wrong.append(mark if MARKS[mark] != MARKS[answer.strip()] else None)
        elif not mark and _option(item):
            wrong.append((circled or f"{number}번") if (CIRCLED.index(circled) + 1 if circled else int(number)) != answer else None)
    return wrong[0] if wrong and None not in wrong else None


def _item_conflicts(item: dict, path: str) -> list[str]:
    known = _values("\n".join((_join(item.get("answer")), _option(item), _join(item.get("model")),
                               _join(item.get("accept")))))
    messages = []
    for key, label in FIELDS:
        text = _join(item.get(key))
        for letter, values in _values(_claims(text)).items():
            if letter in known and not values & known[letter]:
                messages.append(f"정답과 {label}의 값이 다름: {path} 정답 {_shown(known[letter], letter)}, "
                                f"{label} {_shown(values, letter)}. 문제를 다시 풀어 맞는 쪽으로 고친다")
        stated = _stated_conflict(item, text)
        if stated:
            messages.append(f"정답과 {label}의 값이 다름: {path} 정답 {item['answer']}, {label} {stated}. "
                            "문제를 다시 풀어 맞는 쪽으로 고친다")
    return messages


def criteria_conflicts(doc, path: str = "") -> list[str]:
    """입력 JSON 전체에서 정답과 채점 기준·해설이 어긋난 자리. 없으면 빈 목록."""
    messages: list[str] = []
    if isinstance(doc, dict):
        if any(key in doc for key, _ in FIELDS):
            messages += _item_conflicts(doc, path or "입력")
        for key, value in doc.items():
            messages += criteria_conflicts(value, f"{path}.{key}" if path else key)
    elif isinstance(doc, list):
        for index, value in enumerate(doc, 1):
            messages += criteria_conflicts(value, f"{path}[{index}]")
    return messages
