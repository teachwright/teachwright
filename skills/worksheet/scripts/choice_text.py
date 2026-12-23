"""정답으로 적은 글이 몇 번 선지인지 찾는다. 표준 라이브러리만 쓴다.

AI가 선지 번호 자리에 문항 번호를 적은 정답지가 나왔다 (Gemini 웹 호환 시험 문제 35, 2026-12-17).
그래서 정답 선지의 글도 함께 받아 번호와 견준다. 시험지(make_exam_plain.py)와 학습지(check_worksheet_choice.py)가 함께 쓰고,
원격 MCP(packages/mcp-remote/src/hwpx/choice-text.ts)가 같은 규칙을 JS로 옮겼다.
쓰는 법:
    find_choice(선지 목록, 글) -> (같은 선지 번호들(1부터), 글 앞에 붙은 번호 또는 0)
    read_numbers("②, ④") -> [2, 4]. 번호만 적은 글이 아니면 빈 목록
    listed_choice(선지 목록, "2, 3") -> 수를 늘어놓은 선지("2, 3")의 번호 또는 0
    names_all(선지 목록, 번호들, 글) -> 글이 그 번호의 선지를 빠짐없이, 그것만 적었는지
"""

from __future__ import annotations

import re
import unicodedata

CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩"
MARKS = re.compile(r"\*\*|(?<!_)__(?!_)|\{\{|\}\}|\s")
LABEL = re.compile(rf"\s*(?:([{CIRCLED}])(?:\s*번)?|\(([0-9]{{1,2}})\)|([0-9]{{1,2}})(?:\s*번|[.)](?![0-9])))\s*[:：.]?\s*(?=\S)")
ONE_NUMBER = rf"(?:[{CIRCLED}]|(?<![0-9])[0-9]{{1,2}}(?![0-9]))(?:\s*번)?"
NUMBERS = re.compile(rf"\s*{ONE_NUMBER}(?:(?:\s*(?:,|·|와|과|및|또는)\s*|\s*(?=[{CIRCLED}])){ONE_NUMBER})*\s*")
EACH_NUMBER = re.compile(rf"[{CIRCLED}]|[0-9]+")
# 뜻이 같은데 앱마다 다르게 적는 글자
FOLDS = ((re.compile("[−–—‐‑]"), "-"), (re.compile("[’‘´`]"), "'"), (re.compile("[“”]"), '"'), (re.compile("[ㆍ・･‧•]"), "·"),
         (re.compile("[∼〜～]"), "~"), (re.compile("×"), "x"), (re.compile(r"[$^]"), ""), (re.compile(r"(?<=[0-9]),(?=[0-9]{3}(?![0-9]))"), ""),
         (re.compile(r"(?<=[0-9a-zA-Z)])over(?=[0-9a-zA-Z(])"), "/"))


def _number(text: str) -> int:
    return CIRCLED.index(text) + 1 if text in CIRCLED else int(text)


def read_numbers(value: str) -> list[int]:
    """번호만 적은 글의 번호들."""
    return list(dict.fromkeys(map(_number, EACH_NUMBER.findall(value)))) if NUMBERS.fullmatch(value) else []


def _bare(value: str) -> str:
    """띄어쓰기와 굵게·밑줄·수식 표지를 걷은 글."""
    return MARKS.sub("", value)


def _loose(value: str) -> str:
    text = _bare(value)
    for pattern, plain in FOLDS:
        text = pattern.sub(plain, text)
    return unicodedata.normalize("NFKC", text).rstrip(".。")


def _unlabeled(value: str) -> str:
    return _loose(LABEL.sub("", value, count=1))


def _same(choices: list[str], value: str, forms: tuple = (_bare, _loose, _unlabeled)) -> list[int]:
    """그대로 같은 선지부터 찾고, 없으면 표기 차이를 조금씩 걷는다. 표기를 걷어 여럿이 같아지면 어느 것인지 모르니 없는 것으로 본다."""
    exact = [number for number, choice in enumerate(choices, 1) if choice.strip() == value.strip()]
    if exact:
        return exact
    for form in forms:
        want = form(value)
        found = [number for number, choice in enumerate(choices, 1) if want and form(choice) == want]
        if found:
            return found if len(found) == 1 else []
    return []


def find_choice(choices: list[str], value: str) -> tuple[list[int], int]:
    """(글이 같은 선지 번호들, 앞에 붙은 번호). "② 엽록체"는 ②번 선지부터 견준다. 선지 글에 든 번호("1번 염색체")는 앞 번호로 보지 않는다."""
    if value.strip() in [choice.strip() for choice in choices]:
        return _same(choices, value), 0
    label = LABEL.match(value)
    if label:
        head, rest = _number(label[1] or label[2] or label[3]), _same(choices, value[label.end():])
        whole = _same(choices, value, (_bare, _loose))
        if whole and head not in rest:        # "1번염색체"처럼 선지 글에 든 번호
            return whole, 0
        if rest:
            return ([head] if head in rest else rest), head
    return _same(choices, value), 0


def listed_choice(choices: list[str], value: str) -> int:
    """"2, 3"이 번호 둘이 아니라 "2, 3"이라는 선지의 글이면 그 번호. 맞는 정답 ②가 "②, ③"으로 나왔다 (2026-12-17 검토)."""
    plain = value.strip()
    if plain not in [choice.strip() for choice in choices] and re.search(f"[{CIRCLED}]", plain):
        return 0                                    # "②, ③"은 번호로 적은 것
    found = _same(choices, value, (_bare, _loose))
    return found[0] if found else 0


def names_all(choices: list[str], numbers: list[int], value: str) -> bool:
    """복수 정답의 글이 그 번호의 선지들과 맞는지. 번호만 적었으면 번호끼리 견준다."""
    if read_numbers(value):
        return sorted(read_numbers(value)) == sorted(numbers)
    rest = _bare(value)
    for number in sorted(numbers, key=lambda one: -len(_bare(choices[one - 1]))):
        text = _bare(choices[number - 1]).rstrip(".。")
        if text not in rest:
            return False
        rest = rest.replace(text, "\n", 1)
    marks = [_number(mark) for mark in EACH_NUMBER.findall(rest)]
    left = re.sub(rf"[{CIRCLED}0-9\n,.。·/;:：()번와과및]", "", rest)
    return not left and (not marks or sorted(marks) == sorted(numbers))
