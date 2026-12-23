"""표의 행(또는 열) 이름을 읽어 선지가 어느 이름으로 시작하는지 찾는다 (바142 r53 문항 1). 표준 라이브러리만 쓴다.

순서를 정하는 일은 fill_exam_key.py가 한다 (바147, 2026-12-20). 여기에는 이름 읽기만 남았다.
"설탕은 / 탄산 나트륨 수용액에는 / 증류수에는"처럼 조사가 서로 달라도 이름으로 시작하는 것을 찾는다 (r5 11번).
"""

from __future__ import annotations

import re

NAME_END = r"(?=\s|:|,|은|는|이|가|을|를|의|에|과|와|도|만|으로|로|$)"
PLAIN_NAME = re.compile(r"\s*\([^)]*\)\s*")


def _names(cells: list[str]) -> list[str]:
    """표 칸의 이름들. 괄호 속 말과 표지("(가)")를 걷고, 두 글자가 안 되거나 수가 든 칸은 빈 이름으로 둔다.
    한 글자 한글 이름("철", "금")은 이름이다 (바154 r58: 빠지면 대상 없는 선지로 맨 뒤에 갔다)."""
    names = [PLAIN_NAME.sub(" ", cell).strip() for cell in cells]
    return [name if (len(name) > 1 or re.fullmatch(r"[가-힣]", name)) and not re.search(r"\d", name) else "" for name in names]


def _forms(name: str) -> list[str]:
    """선지가 이 이름으로 시작할 때 쓰는 꼴. "설탕 수용액"은 "설탕"으로도, "강낭콩"은 "강낭콩씨"로도 쓴다."""
    first = name.split()[0]
    return [name, f"{name}씨"] + ([first] if " " in name and len(first) > 1 else [])


def _mentioned(text: str, names: list[str]) -> list[int]:
    return [at for at, name in enumerate(names)
            if name and any(re.search(rf"(?<![가-힣A-Za-z]){re.escape(form)}{NAME_END}", text) for form in _forms(name))]


def _starts(text: str, names: list[str]) -> int | None:
    return next((at for at, name in enumerate(names) if name and any(re.match(rf"{re.escape(form)}{NAME_END}", text) for form in _forms(name))), None)
