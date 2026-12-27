"""교사가 정한 난이도와 문항정보표의 난이도 분포가 맞는지 본다. 표준 라이브러리만 쓴다.

지시 JSON의 "level"에 교사의 답을 적는다: "쉽게", "보통", "어렵게", 또는 직접 정한 비율(%) {"어려움": 40, "보통": 40, "쉬움": 20}.
"평균 60점쯤"처럼 말로 답했으면 비율로 바꿔 적고 "말"에 그 답을 옮긴다: {"어려움": 25, "보통": 55, "쉬움": 20, "말": "평균 60점쯤"}.
"""

from __future__ import annotations

import json
import re

NAMES = ("어려움", "보통", "쉬움")
LEVELS = {"쉽게": (10, 50, 40), "보통": (20, 60, 20), "어렵게": (30, 55, 15)}
SAME = {"어려움": "어려움", "상": "어려움", "보통": "보통", "중": "보통", "쉬움": "쉬움", "하": "쉬움"}      # 학교 양식의 말
SPARE = 1          # 비율이 문항 수로 딱 떨어지지 않을 때가 있어 한 문항까지는 봐준다
COLUMN = "난이도"


def shares_of(level: object) -> tuple[float, ...]:
    """(어려움, 보통, 쉬움) 비율."""
    if isinstance(level, str) and level.strip() in LEVELS:
        return LEVELS[level.strip()]
    if isinstance(level, dict) and set(NAMES) <= set(level) <= {*NAMES, "말"}:
        shares = tuple(level[name] for name in NAMES)
        if all(isinstance(one, (int, float)) and not isinstance(one, bool) and one >= 0 for one in shares) and abs(sum(shares) - 100) < 0.01:
            return shares
    raise ValueError('level은 "쉽게", "보통", "어렵게"나 합이 100인 비율 {"어려움": 40, "보통": 40, "쉬움": 20}으로 적어 주세요. '
                     '교사가 말로 답했으면 비율로 바꾸고 "말"에 그 답을 옮겨 적습니다')


def _words(cell: object) -> str:
    text = cell if isinstance(cell, str) else str(cell.get("text", "")) if isinstance(cell, dict) else str(cell)
    return re.sub(r"[*_~\s]", "", text)


def _found(blocks: list[dict]) -> list[str] | None:
    """문항정보표의 난이도들. 난이도 칸이 있는 표가 없으면 None. 번호가 없는 줄(합계)은 세지 않는다."""
    levels, seen = [], False
    for block in blocks:
        header = [_words(name) for name in block.get("header") or []]
        if COLUMN not in header or "문항" not in header:
            continue
        seen, at, number = True, header.index(COLUMN), header.index("문항")
        for row in block.get("rows") or []:
            name = _words(row[number])
            if not re.search(r"\d", name):
                continue
            if _words(row[at]) not in SAME:
                raise ValueError(f"문항정보표 {name}번의 난이도 칸({json.dumps(row[at], ensure_ascii=False)})을 읽지 못함. 어려움/보통/쉬움(또는 상/중/하)으로 적어 주세요")
            levels.append(SAME[_words(row[at])])
    return levels if seen else None


def check_level(level: object, blocks: list[dict], is_exam: bool) -> list[str]:
    """교사의 답과 다르면 ValueError. 돌려주는 것은 알림이다. 형성평가·단원평가는 level을 적었을 때만 본다."""
    if level is None and not is_exam:
        return []
    levels = _found(blocks)
    if level is None and levels is None:
        return []
    if level is None:
        raise ValueError('정기시험은 교사가 정한 난이도를 지시의 "level"에 적어야 함: "쉽게", "보통", "어렵게" 또는 비율. '
                         '아직 묻지 않았으면 먼저 묻고(references/ask-text.md), 질문 없이 진행하면 "보통"으로 적습니다')
    shares = shares_of(level)
    if not levels:
        return [f"참고: 문항정보표에 {COLUMN} 칸이 없어 교사가 정한 난이도와 견주지 못했습니다"]
    want = [share * len(levels) / 100 for share in shares]
    have = [levels.count(name) for name in NAMES]
    wrong = [f"{name} {count}문항(정한 값 {goal:.1f})" for name, count, goal in zip(NAMES, have, want) if abs(count - goal) > SPARE + 1e-9]
    if wrong:
        raise ValueError(f"문항정보표의 난이도가 교사가 정한 난이도와 다름: {', '.join(wrong)}. 난이도 표시만 바꾸지 말고 문항을 고쳐 맞춥니다")
    return []
