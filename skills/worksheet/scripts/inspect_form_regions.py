"""학교 양식(hwpx)에서 채울 자리를 찾고, 칸 이름 낱말로 용도를 고른다. 표준 라이브러리만 쓴다.

자리는 이 모듈이 정한다. AI 는 자리마다 용도만 고른다(자리를 새로 만들 수 없다).
AI 가 없거나 틀린 용도를 주면 칸 이름 낱말 규칙(rule_use)으로 되돌린다.
"""

from __future__ import annotations

import re
from typing import Any

from fill_hwpx import Form
from fill_hwpx_parse import BODY, OBJECT

USES = ("title", "info", "goal", "intro", "activity", "concept", "check", "keep")
USE_NAME = {
    "title": "제목", "info": "단원·차시·교과만 채움", "goal": "학습 목표", "intro": "도입 질문",
    "activity": "활동 (자료 + 질문)", "concept": "개념 정리 (빈칸 문장)", "check": "이해 확인 문제",
    "keep": "그대로 두기 (학생이 씀)",
}
NO_INFO = tuple(use for use in USES if use != "info")
# 자리 종류마다 고를 수 있는 용도. 묶음은 학생이 쓰는 칸 묶음만 만들므로 '그대로 두기'만 둔다
ALLOWED = {"para": ("title", "keep"), "info": ("info", "keep"), "cell": NO_INFO, "line": NO_INFO,
           "group": ("keep",)}

HU_PER_LINE = 2400          # 칸 높이(HWPUNIT) -> 줄 수 어림
LABEL_MAX = 14
TITLE_MAX_CHARS = 40
REGIONS_MAX = 40
CELL_TEXT_MAX = 160
INFO_RE = re.compile(r"이름|성명|번호|학번|날짜|일자")
INFO_KEYS = (("unit", re.compile("단원")), ("lesson", re.compile("차시")), ("subject", re.compile("교과|과목")))
PERSONAL_RE = re.compile(r"학년|^반$")
TITLE_RE = re.compile(r"학습지|공책|활동지|평가지|배움|탐구|보고서|기록지|노트")
SCHOOL_RE = re.compile(r"학교|학년도|교과$|과$|^\d+\s*/\s*\d+$")
KEEP_RE = re.compile(r"돌아보기|성찰|느낀|잘한|노력할|소감|자기\s*평가|친구\s*평가|서명|확인란|메모")
LINE_RE = re.compile(r"^(?P<label>[^:：]{1,14}?)\s*[:：]\s*")
CELL_SIZE = re.compile(r'<hp:cellSz\b[^>]*\bwidth="(\d+)"[^>]*\bheight="(\d+)"')
# 칸 이름 낱말 규칙: 앞에서부터 먼저 맞는 것. 성찰·자기 평가는 학생이 쓰는 칸이라 '평가'보다 먼저 본다
WORD_RULES = (
    ("keep", KEEP_RE, "학생이 쓰는 칸 이름"),
    ("goal", re.compile("목표"), "칸 이름에 '목표'"),
    ("intro", re.compile(r"생각\s*열기|도입|동기|마음\s*열기|들어가기|떠올리기"), "도입을 뜻하는 칸 이름"),
    ("concept", re.compile(r"정리|개념|핵심|알아\s*두기"), "정리를 뜻하는 칸 이름"),
    ("check", re.compile("문제|평가|확인|형성|점검|퀴즈|풀어"), "문제·확인을 뜻하는 칸 이름"),
    ("activity", re.compile(r"활동|탐구|실험|과제|해\s*보기|관찰|토의|토론|전개"), "활동을 뜻하는 칸 이름"),
)

Cell = dict[str, Any]
Region = dict[str, Any]


def clip(value: object, limit: int) -> str:
    return re.sub(r"\s+", " ", "" if value is None else str(value)).strip()[:limit]


def lines_of(height: int) -> int:
    return max(1, round((height or HU_PER_LINE) / HU_PER_LINE))


def _is_label(cell: Cell) -> bool:
    text = clip(cell["text"], 99)
    return not cell["obj"] and 0 < len(text) <= LABEL_MAX


def _is_empty(cell: Cell) -> bool:
    return not cell["obj"] and not clip(cell["text"], 9)


def _patterns() -> list[re.Pattern]:
    return [INFO_RE, PERSONAL_RE, *(rule[1] for rule in WORD_RULES), *(pattern for _, pattern in INFO_KEYS)]


def _name_hit(cell: Cell, whole: bool) -> bool:
    """칸 이름 낱말에 맞는 글인가. whole 이면 글 전체가 그 낱말(숫자·공백 빼고)일 때만(값 칸이 이름 낱말을 품은 것과 가르려고)."""
    text = cell["text"]
    if not whole:
        return any(pattern.search(text) for pattern in _patterns())
    core = re.sub(r"[\d\s.()·\-]", "", text)
    return bool(core) and any(pattern.fullmatch(core) for pattern in _patterns())


def is_name_cell(cell: Cell) -> bool:
    """글 전체가 칸 이름 낱말인 칸(값이 아니라 이름표)."""
    return not cell["obj"] and _name_hit(cell, True)


def _is_box(label: Cell, box: Cell, table: dict) -> bool:
    """칸 이름 옆 값 칸인가. 빈 칸이거나, 지난 학습지·예시 글이 든 칸(칸 이름 낱말에 맞는 이름 옆, 표 머리 줄이 아닌 칸)."""
    if box["obj"]:
        return False
    if _is_empty(box):
        return True
    header_row = box["r"] == 0 and table["rows"] >= 3
    return bool(_name_hit(label, False) and not _name_hit(box, True) and not header_row)


# ---------------------------------------------------------------- 양식 -> 표 구조

def _nested(table: Any, tables: tuple) -> bool:
    """다른 표의 칸 안에 든 표인가 (칸 안 표는 따로 채울 자리로 보지 않는다)."""
    return any(other is not table and other.section == table.section
               and any(cell.start < table.start < cell.end for cell in other.cells) for other in tables)


def _cell_dict(xml: str, cell: Any) -> Cell:
    sizes = CELL_SIZE.findall(xml[cell.start:cell.end])
    height = int(sizes[-1][1]) if sizes else 0      # 칸 자신의 크기는 칸 끝쪽에 있다
    busy = any(p.objects or p.has_control for p in cell.paragraphs)
    return {"r": cell.row, "c": cell.col, "rs": cell.row_span, "cs": cell.col_span,
            "text": cell.text.replace(OBJECT, "").strip()[:CELL_TEXT_MAX], "h": height, "obj": busy}


def table_dicts(form: Form) -> list[dict[str, Any]]:
    """맨 위 표들(칸 안 표 제외)을 칸 목록이 든 사전으로 바꾼다."""
    out = []
    for table in form.tables:
        if _nested(table, form.tables):
            continue
        xml = form.section_xml[table.section]
        out.append({"n": table.number, "rows": table.rows, "start": (table.section, table.start),
                    "cells": [_cell_dict(xml, cell) for cell in table.cells]})
    return out


# ---------------------------------------------------------------- 표 하나 -> 자리

def _info_region(table: dict, labels: list[Cell], taken: set) -> tuple[Region, list[Cell]]:
    """학생 정보 표: 단원·차시·교과만 채우는 자리 하나. 이름·번호·학년 반 칸은 짝을 찾지 않는다."""
    at = _cell_lookup(table)
    cells, info_labels = [], []
    for key, pattern in INFO_KEYS:
        label = next((c for c in labels if pattern.search(c["text"])), None)
        if label is None:
            continue
        info_labels.append(label)
        box = at.get((label["r"], label["c"] + label["cs"])) or at.get((label["r"] + label["rs"], label["c"]))
        if box and _is_box(label, box, table):
            cells.append({"key": key, "row": box["r"] + 1, "col": box["c"] + 1, "label": clip(label["text"], LABEL_MAX)})
            taken.add((box["r"], box["c"]))
    personal = [c for c in labels if INFO_RE.search(c["text"]) or PERSONAL_RE.search(clip(c["text"], 99))]
    names = list(dict.fromkeys(clip(c["text"], LABEL_MAX) for c in info_labels + personal))
    region = {"label": "학생 정보", "small": "·".join(names), "target": {"kind": "info", "table": table["n"], "cells": cells},
              "lines": 1, "wide": False, "order": (-1, -1)}
    rest = [c for c in labels if c not in info_labels and c not in personal]
    return region, rest


def _cell_lookup(table: dict) -> dict[tuple[int, int], Cell]:
    return {(c["r"], c["c"]): c for c in table["cells"]}


def _pairs(table: dict, labels: list[Cell], taken: set) -> list[dict]:
    """칸 이름 -> 빈 칸 짝. 오른쪽 빈 칸을 먼저, 아래 빈 칸은 아직 자리가 아닐 때만."""
    at = _cell_lookup(table)
    pairs: list[dict] = []
    for label in labels:
        if (label["r"], label["c"]) in taken:       # 이미 값 칸으로 정해진 칸은 칸 이름이 아니다
            continue
        box = at.get((label["r"], label["c"] + label["cs"]))
        if box and box["rs"] == label["rs"] and _is_box(label, box, table) and (box["r"], box["c"]) not in taken:
            pairs.append({"lab": label, "box": box, "wide": False})
            taken.add((box["r"], box["c"]))
    for label in labels:
        if any(p["lab"] is label for p in pairs) or (label["r"], label["c"]) in taken:
            continue
        box = at.get((label["r"] + label["rs"], label["c"]))
        if box and box["cs"] == label["cs"] and _is_empty(box) and (box["r"], box["c"]) not in taken:
            pairs.append({"lab": label, "box": box, "wide": True})
            taken.add((box["r"], box["c"]))
    return pairs


def _inside(pairs: list[dict], head: Cell, used: list) -> list[dict]:
    return [p for p in pairs if not any(p is u for u in used) and p["lab"] is not head
            and head["r"] <= p["lab"]["r"] < head["r"] + head["rs"] and p["lab"]["c"] > head["c"]]


def _group_regions(table: dict, labels: list[Cell], pairs: list[dict]) -> tuple[list[Region], list]:
    """학생이 쓰는 칸을 묶는 머리 칸(돌아보기 -> 잘한 점 / 더 노력할 점)은 '그대로 두기' 자리 하나로 묶는다.

    다른 머리 칸 아래 칸들은 따로 자리가 되고 이름에 머리 칸 이름을 붙인다.
    """
    used: list = []
    tall = [g for g in labels if g["rs"] > 1 and not any(p["lab"] is g for p in pairs)]
    for head in tall:
        inside = _inside(pairs, head, used)
        if len(inside) >= 2 and not KEEP_RE.search(head["text"]):
            for pair in inside:
                pair["head"] = clip(head["text"], LABEL_MAX)
    out = []
    for head in (g for g in tall if KEEP_RE.search(g["text"])):
        inside = _inside(pairs, head, used)
        if len(inside) < 2:
            continue
        used.extend(inside)
        cells = [{"row": p["box"]["r"] + 1, "col": p["box"]["c"] + 1, "label": clip(p["lab"]["text"], LABEL_MAX)}
                 for p in inside]
        out.append({"label": clip(head["text"], LABEL_MAX), "small": " / ".join(c["label"] for c in cells),
                    "target": {"kind": "group", "table": table["n"], "cells": cells},
                    "lines": max(lines_of(p["box"]["h"]) for p in inside), "wide": True,
                    "order": (head["r"], head["c"])})
    return out, used


def _size_text(lines: int, wide: bool) -> str:
    return f"{'큰 칸' if wide else '1칸'} · 줄 {lines}개 높이"


def table_regions(table: dict) -> list[Region]:
    labels = [c for c in table["cells"] if _is_label(c)]
    taken: set = set()
    out: list[Region] = []
    if any(INFO_RE.search(c["text"]) for c in labels):
        info, labels = _info_region(table, labels, taken)
        out.append(info)
    pairs = _pairs(table, labels, taken)
    groups, used = _group_regions(table, labels, pairs)
    out.extend(groups)
    for pair in (p for p in pairs if not any(p is u for u in used)):
        lines = lines_of(pair["box"]["h"])
        head = f"{pair['head']} · " if pair.get("head") else ""
        out.append({"label": clip(pair["lab"]["text"], LABEL_MAX), "small": head + _size_text(lines, pair["wide"]),
                    "target": {"kind": "cell", "table": table["n"], "row": pair["box"]["r"] + 1, "col": pair["box"]["c"] + 1},
                    "lines": lines, "wide": pair["wide"], "order": (pair["lab"]["r"], pair["lab"]["c"])})
    return sorted(out, key=lambda r: r["order"])


# ---------------------------------------------------------------- 문단 자리

def _body_paragraphs(form: Form) -> list[Any]:
    return [p for p in form.paragraphs if p.cell is None and p.kind == BODY and not p.objects]


def title_region(form: Form) -> Region | None:
    """첫 구역의 짧은 글 가운데 학습지 이름 같은 것, 없으면 학교 이름이 아닌 첫 글."""
    paras = [p for p in _body_paragraphs(form) if p.section == 0
             and 0 < len(clip(p.text, 99)) <= TITLE_MAX_CHARS and OBJECT not in p.text]
    found = (next((p for p in paras if TITLE_RE.search(p.text) and not SCHOOL_RE.search(p.text)), None)
             or next((p for p in paras if not SCHOOL_RE.search(p.text)), None))
    if found is None:
        return None
    return {"label": "제목", "small": clip(found.text, TITLE_MAX_CHARS), "target": {"kind": "para", "para": found.number},
            "lines": 1, "wide": False, "order": (found.section, found.start)}


def line_regions(form: Form, skip: int | None) -> list[Region]:
    """'학습 목표 : …' 처럼 칸 이름과 글이 한 문단에 든 줄(문단 양식)."""
    out = []
    for paragraph in _body_paragraphs(form):
        found = LINE_RE.match(paragraph.text.strip())
        if paragraph.number == skip or found is None or OBJECT in paragraph.text:
            continue
        label = clip(found.group("label"), LABEL_MAX)
        if not any(rule[1].search(label) for rule in WORD_RULES):
            continue
        out.append({"label": label, "small": clip(paragraph.text, 60),
                    "target": {"kind": "line", "para": paragraph.number, "prefix": found.group(0)},
                    "lines": 2, "wide": True, "order": (paragraph.section, paragraph.start)})
    return out


# ---------------------------------------------------------------- 전체

def find_regions(form: Form) -> list[Region]:
    """양식 -> 번호(id)가 붙은 자리 목록. 제목, 그 뒤로 문서 순서."""
    title = title_region(form)
    skip = title["target"]["para"] if title else None
    rest = [dict(r, order=t["start"]) for t in table_dicts(form) for r in table_regions(t)]
    rest += line_regions(form, skip)
    rest.sort(key=lambda r: r["order"])      # 같은 표 안은 표 안 순서가 그대로 남는다(정렬이 안정적)
    ordered = ([title] if title else []) + rest
    return [{"id": number, **{k: v for k, v in r.items() if k != "order"}}
            for number, r in enumerate(ordered[:REGIONS_MAX], start=1)]


def rule_use(region: Region) -> dict[str, Any]:
    kind = region["target"]["kind"]
    if kind == "para":
        return {"use": "title", "sure": True, "why": "맨 위 짧은 글"}
    if kind == "info":
        if region["target"]["cells"]:
            return {"use": "info", "sure": True, "why": "'이름' '번호' 칸이 있는 표"}
        return {"use": "keep", "sure": True, "why": "학생이 쓰는 정보 칸"}
    name = f"{region['label']} {region.get('small') or ''}"
    for use, pattern, why in WORD_RULES:
        if pattern.search(name):
            return {"use": use, "sure": True, "why": f"{why} '{region['label']}'"}
    return {"use": "keep", "sure": False, "why": "칸 이름으로 용도를 알 수 없어 그대로 두었어요."}


def where_of(region: Region) -> str:
    target = region["target"]
    kind = target["kind"]
    if kind in ("para", "line"):
        return f"문단 {target['para']}"
    if kind == "info":
        return f"표 {target['table']} 학생 정보"
    first = target["cells"][0] if kind == "group" else target
    return f"표 {target['table']} 행 {first['row']} 열 {first['col']}" + (" 묶음" if kind == "group" else "")


def with_rules(regions: list[Region]) -> list[Region]:
    return [{**r, **rule_use(r), "by": "rule"} for r in regions]
