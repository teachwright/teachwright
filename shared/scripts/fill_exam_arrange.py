"""선지를 기준대로 옮기고, 옮긴 순서 그대로 정답표와 해설, 선지 순서 기준을 만든다. 표준 라이브러리만 쓴다.

알리기만 했더니 AI가 손으로 옮기다 해설의 선지 번호만 어긋나거나 같은 알림을 열 번 받는 일이 있었다 (Codex 호환 시험 문제 17·18,
2026-12-15). fill_exam.py와 make_hwpx.py가 같은 지시에 이 파일을 써서 시험지와 해설의 순서가 늘 같다. 지시 파일은 고치지 않는다.
순서는 문항마다 기준 하나의 열쇠로 늘 정한다(fill_exam_key.py, 바147 2026-12-20). 어림한 순서를 내밀고 판단을 묻던 길은 없앴다.

make_hwpx.py 입력(정답및채점기준, 문항정보표)에 쓰는 블록. exam은 같은 폴더의 fill_exam.py 지시 파일 이름이다.
    {"type": "exam_table", "exam": "지시.json"}                  선택형 정답표 (문항 | 배점 | 정답)
    {"type": "exam_explain", "exam": "지시.json"}                선택형 해설 ("1번 정답 ③"과 선지별 까닭. verdicts에서 가져온다)
    {"type": "exam_order", "exam": "지시.json"}                  선지 순서 기준 ("4번: 대상 순서(A → B → C). …" 한 줄씩. 도구가 정한다)
    {"type": "table", "exam": "지시.json", "header": [..., "정답"], "rows": [...]}   문항정보표의 선택형 정답 칸을 채운다
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from fill_exam_checks import statement_lines, variable_line
from fill_exam_key import BasisError, arranged_order, basis_line, basis_of, same_key_swaps
from fill_exam_order import _choice_plain, _circled
from fill_exam_parse import CIRCLED, GRID_TABLE, WRITTEN
from fill_exam_spec import CHOICE_KINDS, PASSAGE, VERDICT, _validate, printed_picture
from fill_hwpx import FillError
from make_hwpx_answers import ANSWER_HEADS, NUMBER_HEADS, WRITTEN_WORD
from make_hwpx_text import real_newlines

NUMBER_MARK = re.compile(f"[{CIRCLED}]")
BLOCK_KEYS = {"exam_table": {"type", "exam"}, "exam_explain": {"type", "exam", "level"}, "exam_order": {"type", "exam"}}
ORDER_TITLE = "선지 순서 기준"
FEW, SOME = 5, 10                                             # 정답표 묶음 수를 가르는 문항 수


def _strings(value: object) -> str:
    if isinstance(value, dict):
        return " ".join(_strings(one) for one in value.values())
    return " ".join(map(_strings, value)) if isinstance(value, list) else str(value)


def _without_order(items: list[dict]) -> list[dict]:
    """order의 "②①③"과 시험지에 찍히지 않는 그림 출처는 선지 번호를 가리키는 글이 아니다."""
    return [{key: printed_picture(value) if key == "picture" else value for key, value in item.items() if key != "order"} for item in items]


LEANS = re.compile(r"위와 달리|앞의\s*(?:두|세|네)?\s*(?:설명|선지)|그다음에는|앞 선지")          # 앞 선지를 이어받는 말 (2026-12-17 검토)


def _points_at_choices(item: dict, others: list[dict], number: int) -> bool:
    """문두·자료·선지·판정이나 다른 문항이 선지 번호(①~⑤)를 가리키거나, 선지가 앞 선지를 이어받으면("위와 달리") 참.
    이런 문항은 옮기면 글이 어긋난다."""
    if NUMBER_MARK.search(_strings({key: value for key, value in _without_order([item])[0].items() if key != "choices"})):
        return True
    choices = [_choice_plain(choice) for choice in item.get("choices", [])]
    if any(NUMBER_MARK.search(text[1:]) or LEANS.search(text) for text in choices):      # 맨 앞의 ①은 번호로 적은 것
        return True
    named = re.compile(rf"(?<!\d){number}\s*번")
    return any(named.search(text) and NUMBER_MARK.search(text) for text in map(_strings, _without_order(others)))


def _moved(item: dict, order: list[int]) -> dict:
    """선지·판정·steps를 함께 옮긴 문항. order를 적었던 문항은 "①②③…"(그대로)로 바꿔 둔다: 옮긴 문항을 다시 넣어도 같은 순서다."""
    lists = {key: [item[key][index] for index in order] for key in ("choices", "rows", "verdicts", "steps") if isinstance(item.get(key), list)}
    kept = {"order": CIRCLED[:len(order)]} if item.get("order") else {}
    return {**item, **lists, **kept, "answer": order.index(item["answer"] - 1) + 1}


def _shown(item: dict) -> str:
    choices = item["choices"] if "choices" in item else [" - ".join(map(str, row)) for row in item["rows"]]
    return " ".join(f"{CIRCLED[index]} {_choice_plain(choice).lstrip(CIRCLED).strip()}" for index, choice in enumerate(choices))


def _spread(items: list[dict], free: set[int]) -> dict[int, list[int]]:
    """정답 번호가 고르게 되도록 열쇠가 같은 선지끼리 맞바꿀 자리. {문항 자리: 놓을 순서}. free에 든 문항만 본다.

    AI에게 글을 고쳐 맞추라고 하면 내용이 망가진다 (호환 시험 문제 26, 2026-12-15). 권하기만 하고, 쓰려면 AI가 order에 적는다."""
    swaps: dict[int, list[int]] = {}
    answers = {index: item["answer"] for index, item in enumerate(items) if "answer" in item}
    sizes = {index: len(items[index].get("choices") or items[index].get("rows") or []) for index in answers}
    choices = {index: same_key_swaps(items[index], basis_of(items[index])) for index in sorted(free)}
    better = True
    while better:
        better = False
        for index, orders in choices.items():
            count = Counter(answer for other, answer in answers.items() if other != index and sizes[other] == sizes[index])
            best = min(orders, key=lambda order: count[order.index(items[index]["answer"] - 1) + 1], default=None)
            spot = best.index(items[index]["answer"] - 1) + 1 if best else 0
            if best and count[spot] < count[answers[index]]:
                swaps[index], answers[index], better = best, spot, True
    return swaps


def _spread_note(named: list, swaps: dict[int, list[int]], placed: dict[int, list[int]]) -> list[str]:
    """swaps는 옮긴 뒤의 자리라서, 지시의 지금 번호(placed: 새 자리마다 옛 자리)로 바꿔 알린다."""
    if not swaps:
        return []
    shown = ", ".join(f"{named[index][0]} \"order\": \"{_circled([placed[index][at] for at in order])}\"" for index, order in sorted(swaps.items()))
    return [f"정답 번호가 한쪽으로 몰렸습니다. 순서 기준이 같은 선지(폭이 같은 선지 등)끼리 바꾸면 풀리는 문항: {shown}. "
            "그 문항에 order를 적어 다시 만드세요(지금 번호로 적습니다). choices·verdicts·answer는 손으로 옮기지 않습니다"]


def _basis(where: str, item: dict):
    try:
        return basis_of(item)
    except BasisError as error:
        raise FillError(f"{where}: {error}") from None


def arrange_choices(named: list[tuple[str, dict]]) -> tuple[list[tuple[str, dict]], list[str]]:
    """(선지·판정·정답 번호를 기준대로 함께 옮긴 문항들, 알림). 선지 번호를 가리켜 옮길 수 없는데 순서가 기준과 다르면 FillError."""
    items, notes, free, placed, number = [], [], set(), {}, 0
    for index, (where, item) in enumerate(named):
        number += item["type"] != PASSAGE
        if item["type"] not in CHOICE_KINDS and item["type"] != GRID_TABLE:
            items.append(item)
            continue
        basis = _basis(where, item)
        order = arranged_order(item, basis)
        fixed = _points_at_choices(item, [other for _, other in named if other is not item], number)
        placed[index] = order
        if order != sorted(order):
            if fixed:
                raise FillError(f"{where}: 문두·자료·판정이나 다른 문항이 선지 번호(①~⑤)를 가리키거나 선지가 앞 선지를 이어받아(「위와 달리」) 옮길 수 없는데, 선지가 순서 기준({basis.name})과 다릅니다. "
                                "번호 대신 내용을 적어 도구가 옮길 수 있게 하거나, 선지를 기준 순서로 다시 적어 주세요")
            item = _moved(item, order)
            told = basis_line(number, item).split(": ", 1)[1]
            notes.append(f"{where}: 선지 순서 기준은 {told}. 도구가 {_circled(order)} 순서로 옮겼습니다(지시는 고치지 않아도 됩니다). "
                         f"시험지의 선지: {_shown(item)} / 정답 {CIRCLED[item['answer'] - 1]}")
        items.append(item)
        if not fixed and item["type"] in CHOICE_KINDS and "order" not in named[index][1]:
            free.add(index)
    arranged = [(where, item) for (where, _), item in zip(named, items)]
    return arranged, notes + _spread_note(named, _spread(items, free), placed)


def arranged_spec(spec: dict) -> dict:
    """원안지 지시를 시험지에 찍히는 순서로. 지시가 바르지 않으면 그대로 돌려준다 (알리는 일은 fill_exam.py가 한다)."""
    try:
        _, named = _validate(spec)
        return {**spec, "items": [item for _, item in arrange_choices(named)[0]]}
    except (FillError, TypeError, KeyError, AttributeError):
        return spec


# ---------------------------------------------------------------- 정답표와 해설 블록

def _exam_items(name: object, folder: Path) -> list[tuple[int, dict]]:
    """(문항 번호, 시험지 순서로 옮긴 선택형) 목록."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError('exam에는 fill_exam.py 지시 파일 이름을 적어 주세요 (예: "exam": "지시.json")')
    path = folder / name
    if not path.is_file():
        raise ValueError(f"exam의 지시 파일이 없음: {name}. 이 입력과 같은 폴더에 있는 fill_exam.py 지시 파일 이름을 적어 주세요")
    _, named = _validate(real_newlines(json.loads(path.read_text(encoding="utf-8-sig"))))
    return _numbered_choices(named, name)


def _numbered_choices(named: list[tuple[str, dict]], name: str) -> list[tuple[int, dict]]:
    items = [item for _, item in arrange_choices(named)[0] if item["type"] != PASSAGE]
    kinds = [item["type"] == WRITTEN for item in items]
    if kinds != sorted(kinds):
        raise ValueError(f"{name}에서 서답형이 선택형보다 앞에 있어 문항 번호를 정할 수 없음. items에 선택형을 모두 적은 뒤 서답형을 적어 주세요")
    chosen = [(number, item) for number, item in enumerate(items, 1) if item["type"] != WRITTEN]
    if not chosen:
        raise ValueError(f"{name}에 선택형 문항이 없음. exam_table과 exam_explain은 선택형에만 씁니다")
    return chosen


def explainable(spec: dict) -> set[int]:
    """해설을 자동으로 만들 수 있는 선택형 번호. 지시가 바르지 않거나 서답형이 앞에 있으면 빈 집합."""
    try:
        _, named = _validate(spec)
        return {number for number, _ in _numbered_choices(named, "지시")}
    except (ValueError, TypeError, KeyError, AttributeError):
        return set()


def _answer_table(items: list[tuple[int, dict]]) -> dict:
    groups = 1 if len(items) <= FEW else 2 if len(items) <= SOME else 4
    height = -(-len(items) // groups)
    cells = [[str(number), str(item.get("points", "")), CIRCLED[item["answer"] - 1]] for number, item in items]
    cells += [["", "", ""]] * (height * groups - len(cells))
    rows = [[cell for group in range(groups) for cell in cells[row + group * height]] for row in range(height)]
    return {"type": "table", "header": ["문항", "배점", "정답"] * groups, "rows": [[{"text": cell, "align": "center"} for cell in row] for row in rows], "keep_together": True}


def _explained(number: int, item: dict, level: int) -> list[dict]:
    """"1번 정답 ③" 제목과 선지별 까닭 한 줄씩."""
    if "verdicts" not in item:
        raise ValueError(f'{number}번에 verdicts가 없어 해설을 만들 수 없음. 지시에 선지별 판정 ["오답: 까닭", "정답: 맞는 까닭", …]을 더해 주세요')
    lines = variable_line(item)
    if isinstance(item["verdicts"], dict):
        lines += statement_lines(item)
    for mark, verdict in zip(CIRCLED, [] if isinstance(item["verdicts"], dict) else item["verdicts"]):
        kind, reason = VERDICT.fullmatch(str(verdict)).groups()
        if not reason:
            raise ValueError(f'{number}번 {mark}의 verdicts에 까닭이 없음. "정답: 맞는 까닭"처럼 적어 주세요')
        lines.append(f"{mark} {kind}: {reason}")
    return [{"type": "heading", "level": level, "text": f"{number}번 정답 {CIRCLED[item['answer'] - 1]}"},
            *({"type": "paragraph", "text": line} for line in lines)]


def _cell_text(cell: object) -> str:
    return str(cell.get("text", "") if isinstance(cell, dict) else cell)


def answer_columns(header: object) -> tuple[int, int] | None:
    """표 머리에서 (문항 번호 칸, 정답 칸)."""
    head = [re.sub(r"\s", "", _cell_text(cell)) for cell in header or []]
    numbers = [at for at, name in enumerate(head) if name in NUMBER_HEADS]
    answers = [at for at, name in enumerate(head) if name in ANSWER_HEADS]
    return (numbers[0], answers[0]) if numbers and answers else None


def _filled_answers(block: dict, items: list[tuple[int, dict]]) -> dict:
    """표의 '정답' 칸을 시험지의 정답으로 채운다. 선택형 번호가 있는 줄만 고친다."""
    plain = {key: value for key, value in block.items() if key != "exam"}
    columns = answer_columns(plain.get("header"))
    if not columns or not isinstance(plain.get("rows"), list):
        raise ValueError('exam을 적은 table에는 header에 "문항"과 "정답" 칸이 있어야 함')
    at, to = columns
    answers = {str(number): CIRCLED[item["answer"] - 1] for number, item in items}
    rows, filled = [], set()
    for row in plain["rows"]:
        usable = isinstance(row, list) and len(row) > max(at, to) and not any(WRITTEN_WORD.search(_cell_text(cell)) for cell in row[:at + 2])
        number = re.fullmatch(r"\s*(?:선택형\s*)?(\d+)\s*번?\s*", _cell_text(row[at])) if usable else None
        answer = answers.get(number[1]) if number else None
        if answer and number[1] in filled:
            raise ValueError(f"문항과 정답이 있는 표에 {number[1]}번이 두 줄임. 서답형 줄의 문항 칸은 '서답형 1'처럼 적어 주세요")
        if answer:
            filled.add(number[1])
            answer = {**row[to], "text": answer} if isinstance(row[to], dict) else answer
        rows.append([*row[:to], answer, *row[to + 1:]] if answer else row)
    missing = [number for number in answers if number not in filled]
    if missing:
        raise ValueError(f"문항과 정답이 있는 표에 선택형 {', '.join(missing)}번 줄이 없음. 문항 칸을 시험지 번호(1, 2, …)로 적어 주세요")
    return {**plain, "rows": rows}


def expand_blocks(spec: dict, folder: Path) -> dict:
    """exam_table, exam_explain, exam이 적힌 table을 보통 블록으로 바꾼 문서 명세."""
    blocks = []
    for block in spec["blocks"]:
        kind = block.get("type") if isinstance(block, dict) else None
        if kind in BLOCK_KEYS:
            extra = set(block) - BLOCK_KEYS[kind]
            if extra:
                raise ValueError(f"{kind}: 모르는 항목 {', '.join(sorted(extra))}. 쓸 수 있는 항목: {', '.join(sorted(BLOCK_KEYS[kind]))}")
            items = _exam_items(block.get("exam"), folder)
            if kind == "exam_table":
                blocks.append(_answer_table(items))
            elif kind == "exam_order":
                blocks += [{"type": "paragraph", "text": basis_line(number, item)} for number, item in items]
            else:
                blocks += [one for number, item in items for one in _explained(number, item, block.get("level", 3))]
        elif kind == "table" and "exam" in block:
            blocks.append(_filled_answers(block, _exam_items(block["exam"], folder)))
        else:
            blocks.append(block)
    return {**spec, "blocks": blocks}
