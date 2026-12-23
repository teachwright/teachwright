"""학생부 답변이 말한 역량 이름과 성취기준 코드를 도구가 대조한다 (바145 r54 세특 13 r7). 표준 라이브러리만 쓴다.

답변이 "교과 역량(창의적 사고력, …)은 확인했다"고 썼는데 채점자는 그 이름이 표에 있는지 답변만 보고 알 수 없었다.
쪽수(answer_pages, 바141)처럼:
- 역량 이름: "역량" 뒤 괄호나 쌍점에 이름만 늘어놓은 목록을 읽어 subject-competencies.md 표(교과 역량, 총론 핵심역량)와 견준다.
- 성취기준 코드: 2022 개정 고시문 자료(references/curriculum)에 있는지 본다.
- 표·자료에 없으면 막는다. 그 줄에 [확인 필요]를 달았으면 확인하지 못했다고 밝힌 것이라 막지 않는다.
- 모두 맞으면 도구가 대조했다는 줄을 붙인다.
문장 속 "분석하는 능력을 보임"처럼 목록이 아닌 말은 이름으로 읽지 않는다.
"""

from __future__ import annotations

import re
from typing import Callable

from answer_notes import say

TABLE = "references/subject-competencies.md"
UNCHECKED = "[확인 필요]"
DOTS = str.maketrans({"⋅": "·", "・": "·", "∙": "·"})
NAME_END = re.compile(r"(?:역량|능력|력|추론|연결|정보처리|문제해결|의사소통)$")
NAME_SHAPE = re.compile(r"[가-힣A-Za-z·\s]{2,25}")
IN_BRACKETS = re.compile(r"역량[^()\n]{0,30}\(([^()\n]+)\)")
AFTER_COLON = re.compile(r"역량[^:：()\n]{0,20}[:：]\s*([^()\n]+)$")
CODE = re.compile(r"\[\d{1,2}[^\[\]\s]{1,8}\d{2}-\d{2}\]")        # answer_questions.CODE와 같은 꼴

ASKED = re.compile(r"맞나요|맞는지|맞습니까|확인해\s?주|알려\s?주|\[확인 필요\]")


def _key(name: str) -> str:
    """견줄 때의 꼴. 가운뎃점을 하나로, 빈칸을 빼고, 끝의 "역량"을 뗀다("문제해결 역량" = 표의 "문제해결")."""
    plain = re.sub(r"\s+", "", name.translate(DOTS))
    return plain[:-2] if plain.endswith("역량") and len(plain) > 2 else plain


def known_names(table: str) -> set[str]:
    """표의 공식 이름: 교과 역량 표의 둘째 칸과 총론 핵심역량 줄. [확인 필요] 칸은 넣지 않는다."""
    names: set[str] = set()
    part = ""
    for line in table.splitlines():
        if line.startswith("## "):
            part = line[3:].strip()
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if part == "교과 역량" and len(cells) >= 3 and cells[1] not in ("공식 이름", UNCHECKED) and not set(cells[1]) <= set("-: "):
            names |= {name.strip() for name in cells[1].split(",")}
        elif part == "총론 핵심역량" and line.strip() and not cells and "역량," in line:
            names |= {name.strip() for name in re.sub(r"\([^)]*\)", "", line).split(",")}
    return {name.translate(DOTS) for name in names if name}


def _listed(line: str) -> list[str]:
    """줄에서 이름만 늘어놓은 역량 목록. 목록의 모든 항목이 이름 꼴일 때만 이름으로 읽는다."""
    found, line = [], line.translate(DOTS)
    for match in [*IN_BRACKETS.finditer(line), *([AFTER_COLON.search(line)] if not IN_BRACKETS.search(line) else [])]:
        if not match:
            continue
        items = [item.strip().rstrip(".") for item in match[1].split(",")]
        if items and all(NAME_SHAPE.fullmatch(item) and NAME_END.search(item) for item in items):
            found += items
    return found


def _particle(word: str) -> str:
    """받침이 있으면 "은", 없으면 "는". 수는 읽는 소리로 본다(1 일, 2 이)."""
    last = next((char for char in reversed(word) if "가" <= char <= "힣" or char.isdigit()), "")
    if last.isdigit():
        return "는" if last in "2459" else "은"
    return "은" if last and (ord(last) - 0xAC00) % 28 else "는"


def competency_check(table: str, text: str) -> tuple[str, list[str]]:
    """(도구가 대조했다는 줄, 문제). 답변에 역량 이름 목록이 없으면 ("", [])."""
    known = {_key(name) for name in known_names(table)}
    matched, unknown = [], []
    for line in text.splitlines():
        for name in _listed(line):
            if _key(name) in known:
                matched.append(name)
            elif UNCHECKED not in line:
                unknown.append(name)
    if unknown:
        return "", [say("competency_unknown", names=", ".join(dict.fromkeys(unknown)))]
    if not matched:
        return "", []
    names = ", ".join(dict.fromkeys(matched))
    return f"역량 이름 {names}{_particle(names)} 도구가 Teachwright 교과 역량 표(subject-competencies.md)와 대조했습니다.", []


def code_check(lookup: Callable[[str], str | None], text: str, memo: str | None = None) -> tuple[str, list[str]]:
    """(도구가 대조했다는 줄, 문제). lookup은 코드의 고시문 문장(없으면 None). [확인 필요]를 단 줄의 코드는 보지 않는다.
    memo를 주면, 거기에 없는 코드는 교사에게 맞는지 물었을 때만 받는다: [10통사01-02]를 통합사회1로 단정했는데
    통합사회2에도 같은 번호가 있다 (r62 세특 13 r4·r8·r10)."""
    codes = [code for line in text.splitlines() if UNCHECKED not in line for code in CODE.findall(line)]
    lost = [code for code in dict.fromkeys(codes) if lookup(code) is None]
    if lost:
        return "", [say("code_unknown", codes=", ".join(lost))]
    if not codes:
        return "", []
    stated = [code for line in text.splitlines() if UNCHECKED not in line and "참고" not in line for code in CODE.findall(line)]          # "과제 이해에 참고함"은 단정이 아니다
    guessed = [code for code in dict.fromkeys(stated) if memo is not None and code[1:-1] not in re.sub(r"\s+", "", memo)]
    if guessed and not any(ASKED.search(line) and ("성취기준" in line or any(code in line for code in guessed)) for line in text.splitlines()):
        return "", [say("code_not_asked", codes=", ".join(guessed))]
    cited = ", ".join(dict.fromkeys(codes))
    return f"성취기준 코드 {cited}{_particle(cited)} 도구가 2022 개정 고시문 자료(references/curriculum)와 대조했습니다.", []
