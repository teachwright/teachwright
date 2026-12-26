"""선택형의 해설과 진술에서 다시 볼 곳: 오답 값의 셈, 방향의 기준. 표준 라이브러리만 쓴다.

선지는 19인데 해설대로 셈하면 22가 되는 해설과, "처음과 같은 쪽"이 무엇을 기준으로 한 말인지 몰라
오답이 맞는 말로도 읽히는 선지가 나왔다 (r80 문항 1, 2026-12-22).
"""

from __future__ import annotations

import re
from itertools import combinations
from math import isfinite, prod

from fill_exam_judge import ask

VALUE = re.compile(r"\s*[①-⑤]?\s*(?:약\s)?([-−–]?\d[\d,]*(?:\.\d+)?)\s?(?:[가-힣A-Za-z%℃°]{0,4})\s*")
NUMBER = r"\d[\d,]*(?:\.\d+)?"
# 음수와 괄호 안의 부호도 식으로 읽는다: -3+5, (-3)+(-5)
FORMULA = re.compile(rf"(?<![\d.A-Za-z)])(?:[(]*[-−–]?{NUMBER}[)]*)(?:\s?[+\-−–×÷*/]\s?(?:[(]+[-−–+]?)?{NUMBER}[)]*)+(?![\d.A-Za-z])")
POWER = re.compile(rf"({NUMBER})([²³])")
YEAR = re.compile(r"\s*(?:1\d|20)\d\d\s?년?\s*")          # "남북을 나눈 선거"처럼 해를 고르는 문항의 말은 셈이 아니다
WORKED_OUT = re.compile(r"더한|더하[여고]|더해|합한|뺀|빼[고서]?\s|곱한|곱하[여고]|곱해|나눈|나누어|나눠|(?<!만\s)(?:구한|셈한|계산한)\s값(?!이\s아니)|넣은|넣어|차로\s구|합으로|(?:합|차|곱)(?:임|이다|이며)")
NOT_ADDED = re.compile(r"(?:더하|곱하|빼|나누)지\s?않")
WRITTEN_NUMBER = re.compile(r"(?<![\d.A-Za-z])\d[\d,]*(?:\.\d+)?(?!\d)")
MOST_NUMBERS = 6
SIGNS = str.maketrans({"−": "-", "–": "-", "×": "*", "÷": "/", ",": None})
SAFE = re.compile(r"[\d.+\-*/() ]+")

TURNED = re.compile(r"(?<![가-힣])(?<!방향이 )(?<!방향은 )(?<!방향도 )(?:서로\s?)?(?:바꾸|바꿔|바꾼|바뀌|뒤집|반대로\s(?:하|연결|놓))")
HEADING = re.compile(r"(?:같은|반대|다른)\s?(?:쪽|방향)(?:으로|이|에)(?!\s?끝)|방향[은이]\s(?:바뀌|그대로|같|반대)")
FIXED = re.compile(r"왼|오른|위쪽|아래쪽|위로|아래로|동쪽|서쪽|남쪽|북쪽|시계|바깥|안쪽|앞으로|뒤로|→|←|↑|↓")
SIDE_OF_PAGE = re.compile(r"(?:왼|오른)쪽\s?(?:그림|표|그래프|사진|자료)")
TOWARD = re.compile(r"(?:극|\)극|전극|판)(?:으로|로)\s(?:이동|움직|끌|향)|(?:극|판|벽|선|점|원|축|문|끝|\))\s?(?:쪽|방향)")


def _values(choices: list) -> list[float] | None:
    """선지가 모두 수일 때 그 값."""
    found = [VALUE.fullmatch(str(choice)) for choice in choices]
    return [float(one[1].translate(SIGNS)) for one in found] if len(found) > 1 and all(found) else None


def _powers(text: str) -> str:
    return POWER.sub(lambda found: "(" + "*".join([found[1]] * (2 if found[2] == "²" else 3)) + ")", text)


def _paired(text: str) -> str:
    """까닭을 묶은 바깥 괄호 "((-3)+(-5)"를 떼어 짝을 맞춘다."""
    while text.count("(") > text.count(")") and text.startswith("("):
        text = text[1:]
    while text.count(")") > text.count("(") and text.endswith(")"):
        text = text[:-1]
    return text


def _result(formula: str) -> float | None:
    text = _paired(formula.strip().translate(SIGNS))
    if not SAFE.fullmatch(text) or "**" in text or "//" in text:
        return None
    try:
        return float(eval(text, {"__builtins__": {}}))          # 숫자와 사칙 기호, 괄호만 남은 글이다
    except (SyntaxError, ZeroDivisionError, TypeError, ValueError, OverflowError, RecursionError, MemoryError):
        return None


def _is_value(result: float, value: float, choice: str) -> bool:
    """선지의 자릿수로 반올림해서 같은가."""
    if not isfinite(result):
        return False
    digits = re.search(r"\.(\d+)", str(choice))
    return abs(result - value) <= 0.5 * 10 ** -(len(digits[1]) if digits else 0) if result != int(result) else result == value


def _reached(numbers: list[float]) -> set[float]:
    """해설에 적힌 수 몇 개를 더하거나 빼거나 곱하면 나오는 값."""
    groups = [group for size in range(2, len(numbers) + 1) for group in combinations(numbers, size)]
    return {sum(group) for group in groups} | {prod(group) for group in groups} | {abs(group[0] - group[1]) for group in groups if len(group) == 2}


def _value_fault(choice: str, value: float, reason: str) -> str:
    """오답의 까닭이 말한 셈으로 그 값이 나오지 않거나, 나오는지 알 수 없는가. {{수식}}이 든 까닭은 셈의 단계가 많아 보지 않는다."""
    if "{{" in reason or not re.match(r"\s*오답", reason) or not WORKED_OUT.search(reason):
        return ""
    results = [result for formula in FORMULA.findall(_powers(reason)) if (result := _result(formula)) is not None]
    if not results and (NOT_ADDED.search(reason) or YEAR.fullmatch(choice)):
        return ""
    numbers = [float(number.replace(",", "")) for number in WRITTEN_NUMBER.findall(reason)][:MOST_NUMBERS]
    reached = {*results, sum(results)} if results else _reached(numbers)
    reached |= {result * 100 for result in reached} if "%" in choice else set()
    if any(_is_value(result, value, choice) for result in reached):
        return ""
    if results:
        return f'선지 {choice}의 해설에 적은 식을 셈하면 {", ".join(f"{result:g}" for result in results)}임: "{reason}"'
    return f'선지 {choice}의 해설대로 셈하면 그 값이 나오는지 알 수 없음: "{reason}"'


def value_reason_notes(named: list[tuple[str, dict]]) -> list[str]:
    """값을 고르는 문항에서, 해설이 말한 셈이 그 선지의 값이 되는가."""
    notes = []
    for where, item in named:
        choices, verdicts = item.get("choices") or [], item.get("verdicts")
        values = _values(choices)
        if values is None or not isinstance(verdicts, list) or len(verdicts) != len(choices):
            continue
        faults = [fault for choice, value, reason in zip(choices, values, verdicts) if (fault := _value_fault(str(choice), value, str(reason)))]
        if faults:
            notes.append(ask(f"{where}: {' / '.join(faults)}. 해설대로 다시 셈해 보고, 그 선지의 값이 나오는 식을 해설에 적어 주세요(예: \"더하지 않고 곱한 값임(4×3=12)\"). "
                             "그런 식이 없으면 해설이나 선지의 값을 고칩니다", ("셈으로 나온 값이 아님", "셈이 맞음"), choices, verdicts))
    return notes


def direction_notes(named: list[tuple[str, dict]]) -> list[str]:
    """바꾸어 놓은 뒤의 방향을 묻는데 "같은 쪽"의 기준이 없는 진술. 기준에 따라 맞기도 틀리기도 한다."""
    notes = []
    for where, item in named:
        # 그래프가 없는 문항의 글이 한 글자라도 달라지면 교사가 적어 둔 판단 표시가 무효가 되므로, graph는 있을 때만 더한다
        told = "\n".join(str(item.get(part) or "") for part in ("stem", "box", "table", "rows", "after", *(["graph"] if item.get("graph") else [])))
        told = SIDE_OF_PAGE.sub("", told)
        texts = [str(text) for text in [*(item.get("choices") or []), *(item.get("bogi") or [])]]
        doubtful = [text for text in texts if TURNED.search(text) and HEADING.search(text) and not FIXED.search(text)]
        if doubtful and TOWARD.search(told) and not FIXED.search(told):
            quoted = ", ".join(f'"{text}"' for text in doubtful)
            notes.append(ask(f"{where}: {quoted}는 무엇을 기준으로 한 방향인지 없어 맞는 말로도 틀린 말로도 읽힙니다. 자료에 바뀌지 않는 방향(왼쪽, 오른쪽)을 적고, "
                             "진술도 그 말로 고쳐 주세요(예: 왼쪽으로 이동한다)", ("교사가 준 문장", "기준이 분명함"), doubtful, told))
    return notes
