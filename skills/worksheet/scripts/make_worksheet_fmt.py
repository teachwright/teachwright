"""학습지 편집기 서식(계약 1·2·5절)을 생성기 안쪽 표지로 바꾼다. 표준 라이브러리만 쓴다.

- 구간 꼬리표 `{[c=#C62828;h=#FFE566;z=11;f=맑은 고딕;i;u;s]}글{[/]}` → 글 조각 앞뒤의 표지 글자(사용 영역 문자)
- 글을 가진 물건의 `fmt` (al·lh·ml·f·z·c) → 그 글의 줄마다 앞에 문단 표지 글자
- `page.page_no == false` → 꼬리말 쪽 번호 끔
- 2차(2026-12-04, 나-글자): 꼬리표 k(자간 %) · sup · sub(위·아래 첨자), fmt sb · sa(문단 위·아래 간격 pt — 글 덩어리 첫 줄 위 · 끝 줄 아래),
  `**`·`__` 짝이 꼬리표 경계를 가로지른 옛 표기는 경계에서 닫고 다시 연다(화면 ws-render-fmt.js crossFix 와 같은 셈)

표지 글자는 한 글자라 생성기의 너비·높이 어림을 거의 흔들지 않는다. 한글 파일로 쓸 때 make_hwpx_rich.py 가
표지를 글자 모양·문단 모양으로 바꾸고 지운다. 새 키가 없는 자료는 아무것도 바꾸지 않는다(옛 기록 회귀 0).
서버(worksheet.js forGenerator)는 이 파일의 `def apply_fmt(` 줄을 보고 새 생성기인지 안다.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

TAG_RE = re.compile(r"\{\[([^\]\n]*)\]\}([\s\S]*?)\{\[/\]\}")
STRAY_RE = re.compile(r"\{\[[^\]\n]*\]\}|\{\[/\]\}")
COLOR_RE = re.compile(r"#[0-9A-Fa-f]{6}")
TAG_BASE, PARA_BASE, IMAGE_BASE, CLOSE = 0xF0000, 0xF8000, 0xFF000, 0xFFFF0   # 꼬리표 열기 · 문단 서식 · 그림 · 꼬리표 닫기
MAX_TAGS, MAX_PARAS, MAX_IMAGES = 0x8000, 0x7000, 0xFF0
MARK_RE = re.compile("[\U000F0000-\U000FFFFD]")
TEXT_MARK_RE = re.compile("[\U000F0000-\U000FEFFF\U000FFFF0]")      # 그림 표지는 남긴다
IMAGE_RE = re.compile("([\U000FF000-\U000FFFEF])")
PARA_MARK_RE = re.compile("[\U000F8000-\U000FEFFF]")
SEGMENT_RE = re.compile("([\U000F0000-\U000F7FFF])(.*?)\U000FFFF0", re.S)
ALIGNS = ("left", "center", "right", "justify")
FLAGS = ("i", "u", "s", "sup", "sub")
SIZE_RANGE, SPACING_RANGE, INDENT_RANGE = (6, 40), (100, 300), (0, 8)
KERN_RANGE, GAP_MAX = (-50, 50), 40               # 자간 %(한글 글자 모양 자간 값과 같은 범위) · 문단 위·아래 간격 pt
# 굵게 짝이 꼬리표 경계를 가로지른 옛 표기 고치기(화면 ws-render-fmt.js 와 같은 정규식)
BOLD_JS = re.compile(r"(^|[^0-9A-Za-z*_])(\*\*|__)(?=\S)([^\n]*?\S)\2(?![0-9A-Za-z])")
TOKEN_RE = re.compile(r"\{\[(?:/|[a-z]+(?:=[^;\]\n]*)?(?:;[a-z]*(?:=[^;\]\n]*)?)*)\]\}")
SEP = "\ue00f"
ATOM_JS = re.compile(r"\[\[[^\n\ue00f]+?\]\]|\{\{[^\n\ue00f]+?\}\}")
# 글씨체 목록 (이름, 묶음, 한글 파일 글꼴 이름, 그 글꼴이 없는 PC 의 대체 글꼴). 이름이 입력 자료에 들어가는 값이다.
#  - 묶음 "hwp": 한글(한컴오피스)에 늘 있는 글씨체
#  - 묶음 "app": PC 에 따로 깔려 있어야 보이는 글씨체. 없으면 한글이 대체 글꼴로 보여 준다
FONT_LIST = (
    ("맑은 고딕", "hwp", "맑은 고딕", "맑은 고딕"),
    ("함초롬돋움", "hwp", "함초롬돋움", "맑은 고딕"),
    ("함초롬바탕", "hwp", "함초롬바탕", "바탕"),
    ("HY견명조", "hwp", "HY견명조", "바탕"),
    ("HY헤드라인M", "hwp", "HY헤드라인M", "맑은 고딕"),
    ("Pretendard Variable", "app", "Pretendard Variable", "맑은 고딕"),
    ("Noto Sans KR", "app", "Noto Sans KR", "맑은 고딕"),
    ("Nanum Gothic", "app", "Nanum Gothic", "맑은 고딕"),
    ("IBM Plex Sans KR", "app", "IBM Plex Sans KR", "맑은 고딕"),
    ("Wanted Sans Variable", "app", "Wanted Sans Variable", "맑은 고딕"),
    ("Gowun Dodum", "app", "Gowun Dodum", "함초롬돋움"),
    ("Gowun Batang", "app", "Gowun Batang", "함초롬바탕"),
    ("Nanum Myeongjo", "app", "Nanum Myeongjo", "함초롬바탕"),
    ("Hahmlet", "app", "Hahmlet", "함초롬바탕"),
    ("Jua", "app", "Jua", "맑은 고딕"),
    ("Do Hyeon", "app", "Do Hyeon", "맑은 고딕"),
    ("Black Han Sans", "app", "Black Han Sans", "HY헤드라인M"),
    ("Sunflower", "app", "Sunflower", "맑은 고딕"),
    ("Gaegu", "app", "Gaegu", "맑은 고딕"),
    ("Nanum Pen Script", "app", "Nanum Pen Script", "맑은 고딕"),
)
SKIP_KEYS = ("theme",)          # 디자인 값에는 글이 없다


@lru_cache(maxsize=1)
def font_table() -> dict:
    """글씨체 이름 → {face, sub, group}. check_worksheet_json.py 의 글씨체 검사도 이 표를 쓴다."""
    return {name: {"face": face, "sub": sub, "group": group} for name, group, face, sub in FONT_LIST}


def _color(value) -> str | None:
    return value.upper() if isinstance(value, str) and COLOR_RE.fullmatch(value) else None


def _size(value) -> float | None:
    try:
        size = float(value)
    except (TypeError, ValueError):
        return None
    if isinstance(value, bool) or not SIZE_RANGE[0] <= size <= SIZE_RANGE[1] or (size * 2) % 1:
        return None
    return size


def _int_in(value, low: int, high: int) -> int | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if isinstance(value, bool) or number % 1 or not low <= number <= high:
        return None
    return int(number)


def _char_values(source: dict) -> dict:
    """글자 모양 열쇠(c h z f i u s) 가운데 맞는 값만. 모르는 열쇠·범위 밖 값은 버린다."""
    out = {}
    for key, read in (("c", _color), ("h", _color), ("z", _size)):
        value = read(source.get(key))
        if value is not None:
            out[key] = value
    if isinstance(source.get("f"), str) and source["f"] in font_table():
        out["f"] = source["f"]
    out.update({flag: True for flag in FLAGS if source.get(flag) is True})
    if out.get("sup") and out.get("sub"):          # 위·아래 첨자는 서로 배타(둘 다면 위 첨자만)
        del out["sub"]
    kern = _int_in(source.get("k"), *KERN_RANGE)
    if kern:
        out["k"] = kern
    return out


def read_tag(spec: str) -> dict:
    """꼬리표 열쇠 글 `c=#C62828;z=11;i` → 값 사전(c·h·z·f·i·u·s 차례)."""
    raw = {}
    for item in spec.split(";"):
        key, has_value, value = item.strip().partition("=")
        if key in FLAGS:
            raw[key] = True
        elif has_value and key in ("c", "h", "z", "f", "k"):
            raw[key] = value.strip()
    return _char_values(raw)


def read_para(fmt) -> dict:
    """문단 서식 fmt(al lh ml f z c) 가운데 맞는 값만."""
    if not isinstance(fmt, dict):
        return {}
    out = {key: value for key, value in _char_values(fmt).items() if key in ("c", "z", "f")}
    if fmt.get("al") in ALIGNS:
        out["al"] = fmt["al"]
    spacing = _int_in(fmt.get("lh"), *SPACING_RANGE)
    if spacing is not None:
        out["lh"] = spacing
    indent = _int_in(fmt.get("ml"), *INDENT_RANGE)
    if indent:
        out["ml"] = indent
    for key in ("sb", "sa"):
        gap = _gap(fmt.get(key))
        if gap:
            out[key] = gap
    return out


def _gap(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    number = round(number * 2) / 2
    return number if not isinstance(value, bool) and 0 < number <= GAP_MAX else None


class _Registry:
    """같은 서식은 한 번호로. 번호는 표지 글자에 들어간다."""

    def __init__(self, limit: int):
        self.items: list[dict] = []
        self._index: dict[str, int] = {}
        self._limit = limit

    def add(self, values: dict) -> int | None:
        key = json.dumps(values, sort_keys=True, ensure_ascii=False)
        if key not in self._index:
            if len(self.items) >= self._limit:
                return None
            self._index[key] = len(self.items)
            self.items.append(values)
        return self._index[key]


class _State:
    def __init__(self):
        self.tags = _Registry(MAX_TAGS)
        self.paras = _Registry(MAX_PARAS)

    def result(self) -> dict | None:
        if not self.tags.items and not self.paras.items:
            return None
        return {"tags": self.tags.items, "paras": self.paras.items}


def _tagged(text: str, state: _State) -> str:
    """꼬리표 → 표지 글자. 값이 없는 꼬리표·빈 구간은 글만 남기고, 짝 없는 꼬리표는 지운다."""
    text = cross_bold(text)

    def change(found: re.Match) -> str:
        body = STRAY_RE.sub("", found.group(2))
        values = read_tag(found.group(1))
        index = state.tags.add(values) if values and body else None
        return body if index is None else f"{chr(TAG_BASE + index)}{body}{chr(CLOSE)}"
    return STRAY_RE.sub("", TAG_RE.sub(change, text))


def cross_bold(text: str) -> str:
    """`**`·`__` 짝이 꼬리표 경계를 가로지른 줄만 경계에서 닫고 다시 여는 꼴로. 그런 짝이 없으면 같은 글."""
    if "{[" not in text or ("**" not in text and "__" not in text):
        return text
    return "\n".join(_cross_line(line) for line in text.split("\n"))


def _cross_line(line: str) -> str:
    tokens = [found.group(0) for found in TOKEN_RE.finditer(line)]
    if not tokens:
        return line
    joined, crossings, position = TOKEN_RE.sub(SEP, line), [], 0
    pieces = [(found.start(), found.end()) for found in ATOM_JS.finditer(joined)]
    for start, end in [*[(a, b) for a, b in _between(pieces, len(joined))]]:
        for found in BOLD_JS.finditer(joined, start, end):
            opening = found.start() + len(found.group(1))
            body = opening + len(found.group(2))
            closing = body + len(found.group(3))
            if found.group(2) == "__" and "_" in (joined[body:body + 1], joined[closing - 1:closing], joined[closing + 2:closing + 3]):
                continue                            # 세 개 이상 이어진 밑줄은 손으로 쓰는 빈칸이지 표기가 아니다
            if SEP in joined[opening:closing + 2]:
                crossings.append((opening, body, closing, found.group(2)))
    if not crossings:
        return line
    skip, active = set(), {}
    for opening, body, closing, mark in crossings:
        skip.update((opening, opening + 1, closing, closing + 1))
        active.update({index: mark for index in range(body, closing)})
    out, current, rest = [], None, iter(tokens)

    def close(mark: str) -> None:
        tail = []
        while out and out[-1].isspace():
            tail.append(out.pop())
        out.append(mark)
        out.extend(reversed(tail))
    for index, char in enumerate(joined):
        if index in skip:
            continue
        if char == SEP:
            if current:
                close(current)
                current = None
            out.append(next(rest))
            continue
        want = active.get(index)
        if want != current:
            if current:
                close(current)
                current = None
            if want and not char.isspace():
                out.append(want)
                current = want
        out.append(char)
    if current:
        close(current)
    return "".join(out)


def _between(atoms: list, size: int) -> list:
    """빈칸·수식(atom) 사이 글 자리 목록 [(시작, 끝)]."""
    spans, position = [], 0
    for start, end in atoms:
        spans.append((position, start))
        position = end
    spans.append((position, size))
    return spans


def _text(text: str, para: dict, state: _State) -> str:
    if "{[" in text:
        text = _tagged(text, state)
    if para and (para.get("sb") or para.get("sa")):
        return _gapped(text, para, state)
    index = state.paras.add(para) if para else None
    if index is None:
        return text
    mark = chr(PARA_BASE + index)
    return mark + text.replace("\n", "\n" + mark)


def _gapped(text: str, para: dict, state: _State) -> str:
    """문단 위 간격은 첫 줄에만, 아래 간격은 끝 줄에만(화면: 글 덩어리 위·아래 바깥 여백과 같다)."""
    lines = text.split("\n")
    base = {key: value for key, value in para.items() if key not in ("sb", "sa")}
    out = []
    for number, line in enumerate(lines):
        values = dict(base)
        if number == 0 and para.get("sb"):
            values["sb"] = para["sb"]
        if number == len(lines) - 1 and para.get("sa"):
            values["sa"] = para["sa"]
        index = state.paras.add(values) if values else None
        out.append(line if index is None else chr(PARA_BASE + index) + line)
    return "\n".join(out)


def _para_for(fmt: dict | None, rel: list[str]) -> dict:
    """계약 2절 찾는 규칙: O.fmt[R] 이 있으면 그것, 없으면 O.fmt[R 의 첫 조각]."""
    if not fmt or not rel:
        return {}
    exact = fmt.get(".".join(rel))
    return read_para(exact if exact is not None else fmt.get(rel[0]))


def _walk(node, fmt: dict | None, rel: list[str], state: _State):
    if isinstance(node, str):
        return _text(node, _para_for(fmt, rel), state) if ("{[" in node or fmt) else node
    if isinstance(node, list):
        return [_walk(item, fmt, [*rel, str(index)], state) for index, item in enumerate(node)]
    if isinstance(node, dict):
        own = node.get("fmt") if isinstance(node.get("fmt"), dict) else None
        return {key: value if key in SKIP_KEYS else _walk(value, own, [key], state)
                for key, value in node.items() if key != "fmt"}
    return node


def apply_fmt(doc: dict) -> tuple[dict, dict | None]:
    """학습지 자료의 꼬리표·fmt·page 를 생성기 표지로 바꾼 새 자료와 서식 목록(없으면 None)을 돌려준다.

    새 키가 하나도 없으면 받은 자료를 그대로 돌려준다(옛 기록 회귀 0)."""
    if not isinstance(doc, dict) or not _has_new_keys(doc):
        return doc, None
    state = _State()
    page = doc.get("page") if isinstance(doc.get("page"), dict) else {}
    result = _walk(doc, doc.get("fmt") if isinstance(doc.get("fmt"), dict) else None, [], state)
    found = state.result() or {}
    if page.get("page_no") is False:
        found["page_no"] = False
    return result, found or None


def _has_new_keys(node) -> bool:
    if isinstance(node, str):
        return "{[" in node
    if isinstance(node, list):
        return any(_has_new_keys(item) for item in node)
    if isinstance(node, dict):
        if "fmt" in node or isinstance(node.get("page"), dict):
            return True
        return any(_has_new_keys(value) for key, value in node.items() if key not in SKIP_KEYS)
    return False


def with_fmt(spec: dict, found: dict | None) -> dict:
    """문서 명세에 서식 목록을 붙이고, 쪽 번호를 끄면 꼬리말 쪽 번호를 뺀다."""
    if not found:
        return spec
    spec = {**spec, "ws_fmt": found}
    if found.get("page_no") is False:
        spec["page_numbers"] = None
        if spec.get("footer"):
            spec["footer"] = _without_page_numbers(spec["footer"])
    return spec


def _without_page_numbers(node):
    if isinstance(node, list):
        return ["" if isinstance(item, dict) and item.get("page_number") else _without_page_numbers(item)
                for item in node]     # 쪽 번호 칩 자리는 빈 글로(칸 content 는 비울 수 없음)
    if isinstance(node, dict):
        return {key: _without_page_numbers(value) for key, value in node.items()}
    return node


# ---------------------------------------------------------------- 한글 파일로 쓸 때 (make_hwpx_rich.py)

def has_marks(text: str) -> bool:
    return bool(MARK_RE.search(text))


def strip_marks(text: str) -> str:
    return MARK_RE.sub("", text)


def split_marks(text: str, table: list | None = None) -> tuple[int | None, list[tuple[str, int | None]]]:
    """표지가 든 글 → (문단 서식 번호 또는 None, [(글 조각, 꼬리표 번호 또는 None)]).
    table(문단 서식 목록)을 주면, 한 문단에 든 여러 줄 표지(2차 sb 첫 줄 · sa 끝 줄)를 한 서식으로 합친다."""
    paras = PARA_MARK_RE.findall(text)
    para = ord(paras[0]) - PARA_BASE if paras else None
    if table is not None and len(set(paras)) > 1:
        para = _joined(table, para, ord(paras[-1]) - PARA_BASE)
    text = PARA_MARK_RE.sub("", text)
    pieces, position = [], 0
    for found in SEGMENT_RE.finditer(text):
        pieces.append((text[position:found.start()], None))
        pieces.append((found.group(2), ord(found.group(1)) - TAG_BASE))
        position = found.end()
    pieces.append((text[position:], None))
    return para, [(TEXT_MARK_RE.sub("", piece), tag) for piece, tag in pieces if piece]


def _joined(table: list, first: int, last: int) -> int:
    """첫 줄 서식에 끝 줄의 아래 간격(sa)을 더한 서식 번호(목록에 없으면 덧붙인다)."""
    if not (0 <= first < len(table) and 0 <= last < len(table)) or not table[last].get("sa"):
        return first
    merged = {**table[first], "sa": table[last]["sa"]}
    if merged not in table:
        table.append(merged)
    return table.index(merged)


def split_images(text: str) -> list:
    """글 조각을 글과 그림 번호(int)로 가른다."""
    return [ord(piece) - IMAGE_BASE if IMAGE_RE.fullmatch(piece) else piece for piece in IMAGE_RE.split(text) if piece]


def used_fonts(found: dict | None) -> list[str]:
    """서식 목록에 쓰인 글씨체 이름(차례대로, 겹치지 않게)."""
    names = [item.get("f") for group in ("tags", "paras") for item in (found or {}).get(group, [])]
    return list(dict.fromkeys(name for name in names if name in font_table()))
