"""칸 부품(자료 상자·개념 상자·도움말·문장 틀·쓰기 줄·풀이 칸·보기·도전 과제)과 서술형 칸의 셀 꾸밈 덮기 (셀 나누기 담당 2026-12-04).

부품(또는 문항)의 "cell" 키가 있을 때만 쓴다. 없으면 이 파일은 불리지 않는다(옛 기록은 바이트까지 그대로).
  "cell": { "bg": "#DCE9F7", "al": "center", "va": "middle",
            "bd": { "t": [종류, 굵기mm, 색], "r": …, "b": …, "l": … },      # 바깥 테두리(칸 하나 둘레)
            "rule": [종류, 굵기mm, 색] }                                      # 쓰기 줄(줄 사이 선) — 쓰기 줄·서술형 칸만
- 칸 하나로 내려가는 부품은 본문 칸(자료 → 글 칸, 개념 상자·도움말 → 오른쪽 글 칸, 문장 틀·보기·풀이 칸 → 마지막 칸, 도전 과제 → 쓰는 칸)에 입힌다.
- 줄이 여럿인 칸(쓰기 줄 · 서술형)은 모든 줄 칸에 바탕·좌우 선을 주고, 첫 줄 위·마지막 줄 아래에 위·아래 선, 줄 사이 선은 rule 로 바꾼다.
셀 꾸밈 하나를 한글 칸 값으로 바꾸는 일은 make_worksheet_table._apply 와 같은 함수를 쓴다(디자인 꾸밈 위에 덮기)."""

from __future__ import annotations

import re

from make_worksheet_table import _apply

COLOR = re.compile(r"#[0-9A-Fa-f]{6}")
KINDS = ("SOLID", "DOT", "DASH", "DOUBLE_SLIM", "NONE")
SIDE = {"t": "top", "r": "right", "b": "bottom", "l": "left"}
MAIN = {"source": (1, 0), "card": (0, 1), "hint": (0, 1), "frame": (0, -1), "choices": (0, -1), "space": (0, -1), "challenge": (1, 0)}


def _line(value):
    if not isinstance(value, list) or len(value) < 1 or value[0] not in KINDS:
        return None
    if value[0] == "NONE":
        return ["NONE"]
    try:
        width = float(value[1])
    except (TypeError, ValueError, IndexError):
        return None
    color = value[2] if len(value) > 2 else ""
    if not 0 < width <= 3 or not isinstance(color, str) or not COLOR.fullmatch(color):
        return None
    return [value[0], round(width, 2), color.upper()]


def clean(cell) -> dict:
    """편집기가 저장한 cell 값 → 쓸 수 있는 것만 남긴 값(없으면 {})."""
    if not isinstance(cell, dict):
        return {}
    out: dict = {}
    if isinstance(cell.get("bg"), str) and COLOR.fullmatch(cell["bg"]):
        out["bg"] = cell["bg"].upper()
    if cell.get("al") in ("left", "center", "right"):
        out["al"] = cell["al"]
    if cell.get("va") in ("top", "middle", "bottom"):
        out["va"] = {"top": "top", "middle": "center", "bottom": "bottom"}[cell["va"]]
    bd = cell.get("bd")
    if isinstance(bd, dict):
        sides = {SIDE[key]: line for key, value in bd.items() if key in SIDE for line in [_line(value)] if line}
        if sides:
            out["edges"] = sides
    rule = _line(cell.get("rule"))
    if rule:
        out["rule"] = rule
    return out


def _over(own: dict, edges: dict | None = None) -> dict:
    over = {key: own[key] for key in ("bg", "al", "va") if key in own}
    if edges:
        over["edges"] = edges
    return over


def _stamp(cell: dict, over: dict) -> dict:
    """입힌 꾸밈을 칸에 적어 둔다(cf_over). 디자인이 칸 모양을 다시 만든 뒤 reapply 가 같은 꾸밈을 다시 입힌다."""
    cell["cf_over"] = [*cell.get("cf_over", []), over]
    return cell


def _has_stamp(node) -> bool:
    if isinstance(node, list):
        return any(_has_stamp(v) for v in node)
    if isinstance(node, dict):
        return "cf_over" in node or any(_has_stamp(v) for v in node.values())
    return False


def reapply(node, redo: bool = True):
    """명세 안 모든 칸의 cf_over 를 거두고(redo 면 다시 입힌 뒤) 돌려준다. 꾸밈 기억이 하나도 없으면 같은 값을 그대로 돌려준다."""
    if not _has_stamp(node):
        return node

    def walk(item):
        if isinstance(item, list):
            return [walk(v) for v in item]
        if not isinstance(item, dict):
            return item
        out = {key: walk(value) for key, value in item.items() if key != "cf_over"}
        if redo:
            for over in item.get("cf_over", []):
                out = _apply(out, over, False)
        return out

    return walk(node)


def _put(rows: list, r: int, c: int, over: dict) -> None:
    if over and isinstance(rows[r][c], dict):
        rows[r][c] = _stamp(_apply(rows[r][c], over, False), over)


def _tall(rows: list, col: int, own: dict, first: int, last: int, rule_rows: range) -> None:
    """줄이 여럿인 칸: first..last 줄의 col 칸에 바탕·좌우, 위·아래 바깥 선, 줄 사이 rule."""
    edges = own.get("edges", {})
    for r in range(first, last + 1):
        side = {key: edges[key] for key in ("left", "right") if key in edges}
        if r == first and "top" in edges:
            side["top"] = edges["top"]
        if r == last and "bottom" in edges:
            side["bottom"] = edges["bottom"]
        elif r in rule_rows and "rule" in own:
            side["bottom"] = own["rule"]
        _put(rows, r, col, _over(own, side))


def apply_part(blocks, kind: str, part: dict):
    own = clean(part.get("cell"))
    if not own or not isinstance(blocks, dict) or not isinstance(blocks.get("rows"), list) or not blocks["rows"]:
        return blocks
    rows = [list(row) for row in blocks["rows"]]
    if kind in MAIN:
        r, c = MAIN[kind]
        r = min(r, len(rows) - 1)
        _put(rows, r, c if c >= 0 else len(rows[r]) - 1, _over(own, own.get("edges")))
    elif kind == "lines":
        _tall(rows, 0, own, 0, len(rows) - 1, range(0, len(rows) - 1))
    else:
        return blocks
    return {**blocks, "rows": rows}


def apply_essay(block: dict, item: dict) -> dict:
    """서술형 칸(make_worksheet_quiz.essay_table): 줄마다 [빈 칸, 본문 칸], 맨 끝에 여백 줄."""
    own = clean(item.get("cell"))
    rows = [list(row) for row in block.get("rows") or []]
    if not own or len(rows) < 2:
        return block
    start = 1 if item.get("starter") else 0
    last = len(rows) - 1
    _tall(rows, 1, own, 0, last, range(start, last))
    return {**block, "rows": rows}


# ---------------------------------------------------------------- 칸이 여럿인 칸: cellmap ("[갈래/]줄.칸" → 꾸밈)
# 저장 모양은 public/js/ws-render-cells.js 머리 글과 같다. 줄·칸은 편집기 화면의 줄·칸(0부터)이고, 갈래마다 한글 표의 어느 칸인지 옮긴다.

OPPOSITE = {"top": "bottom", "bottom": "top", "left": "right", "right": "left"}
STEP = {"top": (-1, 0), "bottom": (1, 0), "left": (0, -1), "right": (0, 1)}


def clean_map(cellmap, slot: str = "") -> dict:
    """cellmap 에서 갈래(slot)에 드는 것만: {(줄, 칸): 정리한 꾸밈}. slot 이 ""면 갈래 없는 열쇠."""
    out: dict = {}
    if not isinstance(cellmap, dict):
        return out
    for key, value in cellmap.items():
        if not isinstance(key, str):
            continue
        head, _, tail = key.rpartition("/")
        if head != slot:
            continue
        parts = tail.split(".")
        if len(parts) != 2 or not all(p.isdigit() for p in parts):
            continue
        own = clean(value)
        own.pop("rule", None)
        if own:
            out[(int(parts[0]), int(parts[1]))] = own
    return out


def _paint(rows: list, r: int, c: int, own: dict, sync: bool = True) -> None:
    if not (0 <= r < len(rows) and 0 <= c < len(rows[r])) or not isinstance(rows[r][c], dict):
        return
    over = _over(own, own.get("edges"))
    rows[r][c] = _stamp(_apply(rows[r][c], over, False), over)
    if not sync:
        return
    for side, value in own.get("edges", {}).items():      # 이웃 칸이 맞닿은 변도 같은 선으로(한글에서 선이 겹쳐 지워지지 않게)
        dr, dc = STEP[side]
        nr, nc = r + dr, c + dc
        if 0 <= nr < len(rows) and 0 <= nc < len(rows[nr]) and isinstance(rows[nr][nc], dict):
            mirror = {"edges": {OPPOSITE[side]: value}}
            rows[nr][nc] = _stamp(_apply(rows[nr][nc], mirror, False), mirror)


def apply_cells(block, cellmap, slot: str, place) -> dict:
    """block(표)의 rows 에 cellmap 갈래 slot 을 입힌다. place(줄, 칸) → 한글 표의 [(줄, 칸), …]."""
    entries = clean_map(cellmap, slot)
    if not entries or not isinstance(block, dict) or not isinstance(block.get("rows"), list):
        return block
    rows = [list(row) for row in block["rows"]]
    for (r, c), own in sorted(entries.items()):
        for rr, cc in place(r, c):
            _paint(rows, rr, cc, own)
    return {**block, "rows": rows}


def _same(r: int, c: int):
    return [(r, c)]


def apply_partmap(blocks, kind: str, part: dict):
    """칸 여럿 부품(labels · steps · check · pictures): 편집기 줄·칸 = 한글 표 줄·칸."""
    if kind == "notebook":
        return apply_notebook(blocks, part)
    if kind not in ("labels", "steps", "check", "pictures", "stars") or not isinstance(blocks, dict):
        return blocks
    if kind == "check":
        return apply_cells(blocks, part.get("cellmap"), "", lambda r, c: [(r, 0)])
    return apply_cells(blocks, part.get("cellmap"), "", _same)


def apply_notebook(block, part: dict):
    """칸 공책 부품: 화면 줄 0 = 견본 글자 칸(한글 맨 윗줄 한 칸), 줄 1 = 쓰는 칸(한글에서 2×2 안내선 네 칸 — 바깥 변만 입힌다).
    화면 칸 번호는 낱말을 이어 센 글자 번호."""
    entries = clean_map(part.get("cellmap"), "")
    words = [w.strip() for w in part.get("words") or [] if isinstance(w, str)]
    if not entries or not isinstance(block, dict) or not isinstance(block.get("rows"), list) or len(block["rows"]) < 3:
        return block
    rows = [list(row) for row in block["rows"]]
    where, k = {}, 0
    for w, word in enumerate(words):
        for _ in word:
            where[k] = (k, w)
            k += 1
    corner = {(1, 0): ("top", "left"), (1, 1): ("top", "right"), (2, 0): ("bottom", "left"), (2, 1): ("bottom", "right")}
    for (r, c), own in sorted(entries.items()):
        if c not in where:
            continue
        k, w = where[c]
        if r == 0:
            _paint(rows, 0, 1 + k + w, own, sync=False)
        elif r == 1:
            edges = own.get("edges", {})
            for (rr, half), sides in corner.items():
                sub = {key: own[key] for key in ("bg", "al", "va") if key in own}
                kept = {side: edges[side] for side in sides if side in edges}
                if kept:
                    sub["edges"] = kept
                if sub and 0 <= 2 * k + half < len(rows[rr]):
                    _put(rows, rr, 2 * k + half, sub)
    return {**block, "rows": rows}


def _opts_place(item: dict):
    """선택형 보기: 화면은 --cols(1~5, 없으면 1)칸씩 줄바꿈, 한글은 맨 왼쪽 빈 칸 뒤에 cols 칸씩."""
    try:
        screen = min(max(int(item.get("cols") or 1), 1), 5)
        hwp = min(max(int(item.get("cols", 3)), 1), len(item.get("options") or []) or 1)
    except (TypeError, ValueError):
        return None
    return lambda r, c: [((r * screen + c) // hwp, 1 + (r * screen + c) % hwp)]


QUESTION_PLACE = {          # 문항 칸 갈래 → 한글 표에서의 자리(make_worksheet_quiz.py 의 표 모양과 같게)
    "source": lambda r, c: [(0, 1)],
    "view": lambda r, c: [(1, 1)],
    "pics": lambda r, c: [(0, 1 + c)],
    "cells": lambda r, c: [(0, 1 + c)],
    "oxb": lambda r, c: [(0, 2 + c)],
}


def apply_question(made, item: dict, slot: str, kind: str = ""):
    """question_blocks 의 (표, 높이) 한 쌍에 문항 cellmap 갈래를 입힌다."""
    if not item.get("cellmap"):
        return made
    if slot == "opts":
        place = _opts_place(item)
    elif slot == "short":
        place = (lambda r, c: [(0, 1)]) if kind == "O·X" else (lambda r, c: [(0, 2)])
    else:
        place = QUESTION_PLACE.get(slot)
    if place is None:
        return made
    return (apply_cells(made[0], item["cellmap"], slot, place), *made[1:])


def apply_head(blocks: list, doc: dict, has_info: bool) -> list:
    """활동 학습지 머리: 이름·날짜 줄(blocks[1]) = who, 학습 목표·핵심 질문·정보 표(blocks[2]) = head(줄 · 칸 그대로)."""
    cellmap = doc.get("cellmap")
    if not cellmap:
        return blocks
    out = list(blocks)
    out[1] = apply_cells(out[1], cellmap, "who", _same)
    if has_info and len(out) > 2:
        out[2] = apply_cells(out[2], cellmap, "head", _same)
    return out


def apply_who_names(doc: dict, rows: list, where: dict) -> None:
    """디자인(변주)이 이름 줄을 이름표 표로 다시 만들었을 때: 화면 칸 뜻으로 찾아 입힌다(rows 를 그 자리에서 바꾼다).
    화면 who 줄 0: 칸 0 = 학년·반·번호와 이름 줄 전체, 칸 1.. = 날짜, 점수(켜 둔 것만 차례로). where = {이름표 글: (줄, 칸)}.
    찾는 이름표가 하나라도 없으면 아무것도 입히지 않는다(엉뚱한 칸에 입히지 않기)."""
    entries = {c: own for (r, c), own in clean_map(doc.get("cellmap"), "who").items() if r == 0}
    if not entries:
        return
    extras = [name for key, name in (("date", "날짜"), ("score", "점수")) if doc.get(key)]
    targets = {0: ["학년·반·번호", "이름"], **{1 + i: [name] for i, name in enumerate(extras)}}
    for c, own in sorted(entries.items()):
        names = targets.get(c)
        if not names or any(name not in where for name in names):
            continue
        for name in names:
            _paint(rows, where[name][0], where[name][1], own, sync=False)


def apply_closing(blocks: list, doc: dict) -> list:
    """마무리 점검 표(스스로 평가 · 도달 점검): 줄 · 칸 그대로."""
    cellmap = doc.get("cellmap")
    if not cellmap:
        return blocks
    out = []
    for block in blocks:
        first = block.get("rows", [[None]])[0][0] if isinstance(block, dict) and block.get("rows") else None
        if isinstance(first, dict) and first.get("text") in ("스스로 평가", "도달 점검"):
            block = apply_cells(block, cellmap, "check", _same)
        out.append(block)
    return out


def apply_goal(block: dict, doc: dict, starts: list) -> dict:
    """개념 정리 학습 목표 상자: 화면 머리 칸의 줄 r(이름 = 0, 글 = 1)은 그 묶음 모든 줄의 첫째·둘째 칸.
    starts[i] = 그 줄이 묶음(학습 목표 · 핵심 질문)의 첫 줄인가."""
    groups, g = [], -1
    for index, first in enumerate(starts):
        if first:
            g += 1
            groups.append([])
        groups[g].append(index)
    return apply_cells(block, doc.get("cellmap"), "head", lambda r, c: [(i, c) for i in groups[r]] if r < len(groups) and c < 2 else [])


def apply_topic(block: dict, doc: dict, index: int, topic: dict) -> dict:
    """개념 정리 주제 줄: 화면 줄 j 의 이름(0)은 한글 표 셋째 칸, 글(1)은 다섯째 칸이고 글이 여러 줄이면 그 줄들 모두."""
    spans, at = [], 0
    for row in topic["rows"]:
        count = len(row["lines"]) if isinstance(row["lines"], list) else 1
        spans.append(list(range(at, at + count)))
        at += count
    return apply_cells(block, doc.get("cellmap"), f"topics.{index}",
                       lambda r, c: [(i, 2 if c == 0 else 4) for i in spans[r]] if r < len(spans) and c < 2 else [])


def apply_terms(block: dict, doc: dict, slot: str) -> dict:
    """용어 풀이(terms) · 한눈에(side): 화면 줄 r 의 이름 · 풀이는 모두 한글 표 한 칸(머리띠 아래 r+1줄). 연표(side)는 연도 2 · 내용 3째 칸."""
    if slot == "side":
        return apply_cells(block, doc.get("cellmap"), slot, lambda r, c: [(r + 1, 1 + c)] if c < 2 else [])
    return apply_cells(block, doc.get("cellmap"), slot, lambda r, c: [(r + 1, 0)])
