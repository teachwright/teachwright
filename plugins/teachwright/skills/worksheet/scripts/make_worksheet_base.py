"""개념 정리 학습지 공용 바탕: 하우스 스타일 색, 쪽 모양, 글자 너비 어림, 칸·도형 도우미, 빈칸 처리.

make_worksheet_concept.py(개요·옆 칸·문서)와 make_worksheet_quiz.py(형성평가)가 함께 쓴다. 모든 크기는 앱 화면 px.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

# 하우스 스타일 색(앱 디자인 학습지 samples/app-sample/write_sheet.py와 같은 값). 활동지(make_worksheet.py)도 여기서 가져다 쓴다
NAVY, BLUE, ANS = "#1F3F7A", "#2E6DB4", "#1D4ED8"
INK, MUTED, FAINT = "#14213D", "#556070", "#767676"
SKY, SKY_LINE, PALE, TINT = "#EAF0F7", "#B9CDE6", "#F6F9FD", "#E3EDF9"
HAIR, ROW_LINE = "#C9D3DF", "#97AECB"
GOLD, CREAM, FILL = "#A8670F", "#FFF6E3", "#FFEFC2"       # 노랑 포인트(FILL은 빈칸 음영색으로 공용 모듈 기본값과 같다)
WHITE, BAND_TEXT, GRAY = "#FFFFFF", "#DCE7F6", "#7F7F7F"
CIRCLED = "①②③④⑤"
QUESTION_KINDS = ("선택형", "단답형", "O·X", "서술형")
BLANK_MARK = re.compile(r"\[\[(.+?)\]\]", re.S)
TYPED_BLANK = re.compile(r"\(\s{3,}\)")

# ---- 쪽 모양 (px)
PAGE_W, BODY_X, BODY_W = 794, 48, 698
BAND_H = 101
TOP_MARGIN = 58.7                                 # 본문이 시작하는 자리: 위 여백 40px + 첫 문단 14px + 도형 문단 둘
SIDE_X, SIDE_W, MAIN_W, SIDE_GAP = 550, 196, 488, 10
FIRST_TOPIC_GAP = 15
BOX_GAP = 8                                       # 상자(제시문·서술 칸)와 앞뒤 글 사이
QUESTION_GAP = 6                                  # 문항 글과 보기·답 칸 사이, 보기 줄 사이
TOP_PAGE_MARGIN = 40                              # 쪽 위 여백(px)
QUIZ_BOTTOM = 1046                                # 형성평가 쪽의 아래 끝(높이 어림이 쪽마다 조금 다르다)
BODY_BOTTOM = 1041                                # 본문 아래 끝(꼬리말 위쪽). 개념 정리·형성평가가 여기까지 찬다
MIN_TOPIC_GAP, MIN_QUESTION_GAP, FIRST_QUESTION_GAP = 12, 14, 16
MAX_GAP = 44                                      # 내용이 적을 때 간격이 끝없이 벌어지지 않게 하는 상한
SAFETY_PX = 8                                     # 형성평가 쪽 아래에 남기는 여유 (한글은 표마다 높이가 조금씩 늘어난다)
TEACHER_MIN_QUESTION_GAP = 8                      # 교사용(해설 줄이 더 있음)은 문항 사이를 이만큼까지 좁혀 2쪽을 지킨다
BORDER_PX, BOX_PAD = 1.5, 8                      # 상자 선 두께와 안쪽 위아래 여백
LINE_145, LINE_160, LINE_165 = 145, 160, 165      # 줄 간격 %(앱 line-height 1.45·1.6·1.65)
LINE_PX = 14 * 1.45                               # 10.5pt 글자 한 줄 (px)
FOOTER_LABEL = "교사용"
BLANK_UNIT_PX = 0.49 * 14                         # 공백 한 칸의 너비 어림(px)
BLANK_PAD_PX, MIN_BLANK_UNITS = 26, 4             # 가장 긴 답 양옆 여유, 빈칸 최소 공백 수
SHORT_ANSWER_PAD_PX, MIN_SHORT_ANSWER_PX = 60, 220    # 단답 칸 기본 너비 = 앱 판 answer_line(220px)
ESSAY_LINES = (1, 8)                              # 서술형 쓰기 줄 수 범위
ESSAY_ROW_PX = 30                                 # 서술형 쓰기 줄 한 줄 높이
THIN, THICK = 0.25, 0.4                           # 선 굵기 mm: 1px 점선, 1.5px 상자 선

# ---- 글자 너비 어림(em). 한컴오피스 함초롬바탕·맑은 고딕을 한글에서 PDF로 바꿔 잰 값
SERIF_EM = {"han": 1.0, "digit": 0.67, "latin": 0.58, " ": 0.33, "narrow": 0.22, "wide": 0.72, "arrow": 0.95}
SANS_EM = {"han": 1.0, "digit": 0.55, "latin": 0.52, " ": 0.35, "narrow": 0.22, "wide": 0.70, "arrow": 0.95}
NARROW_MARKS, WIDE_MARKS = "·.,:()'", "~+/-“”"
PX_PER_PT = 96 / 72
SANS_RATIO, SERIF_RATIO = 92, 85                  # 장평 %: 앱 글꼴(Noto Sans KR·Hahmlet)의 글자 너비에 맞춘다
SERIF = "myeongjo"                                # HY견명조: 한컴오피스 기본 명조 계열 중 굵게가 앱 Hahmlet과 가장 비슷하다
WIDTH_SLACK = 1.06                                # 어림이 모자라 줄바꿈되지 않게 두는 여유
# 문단(paragraph) 부품의 글자 폭(em, 장평 100%). 문단은 맑은 고딕 장평 100%로 그려져 표 칸(장평 92%)과 셈이 다르다.
# 2026-12-11 한글 2024 PDF 실측(10·12pt 문단 5천여 글자, 다음 글자까지 거리 ÷ 글자 크기의 평균): 한글·○ 1.0035,
# 빈칸 0.5045(글꼴 파일 0.352 보다 넓다), 숫자 0.5545, A 0.663, B 0.591 — 영문·숫자는 글꼴 파일 폭의 약 1.007배.
# 영문·숫자·기호(! ~ ~)는 맑은 고딕 글꼴 파일 폭(1/1000 em)에 PARAGRAPH_ASCII_SCALE 을 곱한다. 그 밖의 글자는 PARAGRAPH_HAN_EM.
# 경계 확인: 본문 폭 51.02em 에 "99. …" 표본 문장(실측 합 51.00em)은 한 줄, "100. …"(51.55em)은 두 줄
_MALGUN_ASCII = ("289 395 606 551 836 818 232 305 305 425 701 219 410 219 396 551 551 551 551 551 551 551 551 551 551 219 219 "
                 "701 701 701 460 979 658 583 635 717 517 499 702 725 270 360 590 480 917 765 773 571 773 610 543 534 703 "
                 "634 954 601 563 583 305 764 305 701 426 272 520 601 473 602 535 316 602 579 246 246 506 246 880 578 599 "
                 "601 602 354 433 345 578 487 736 465 493 462 305 239 305 701")
PARAGRAPH_ASCII_SCALE = 1.007
PARAGRAPH_EM = {chr(33 + i): int(v) / 1000 * PARAGRAPH_ASCII_SCALE for i, v in enumerate(_MALGUN_ASCII.split())}
PARAGRAPH_EM.update({" ": 0.5045, "·": 0.23, "“": 0.39, "”": 0.39, "→": 0.96, "↔": 0.96, "…": 0.75})
PARAGRAPH_HAN_EM = 1.0035
PARAGRAPH_WIDTH = 51024 / 75 / 698      # 한글 본문 폭(A4 - 옆 여백 2 × 15mm = 680.3px) ÷ 어림 본문 폭 698


def text_px(text: str, pt: float, serif: bool = False) -> float:
    """글 한 줄의 너비 어림 (px)."""
    table = SERIF_EM if serif else SANS_EM
    total = 0.0
    for char in text:
        if char in NARROW_MARKS:
            total += table["narrow"]
        elif char in WIDE_MARKS:
            total += table["wide"]
        elif char in "→↔":
            total += table["arrow"]
        elif char == " ":
            total += table[" "]
        elif char.isdigit():
            total += table["digit"]
        elif char.isascii():
            total += table["latin"]
        else:
            total += table["han"]
    return total * pt * PX_PER_PT * (SERIF_RATIO if serif else SANS_RATIO) / 100


def wrapped_lines(text: str, width: float, pt: float, serif: bool = False) -> int:
    """칸 너비에 글이 몇 줄로 들어갈지 어림한다 (줄바꿈 \\n은 그대로 센다)."""
    shown = plain_text(text)                            # 표기를 떼고 빈칸은 학생용 너비로 센다 (교사용도 같은 줄 수)
    return sum(max(1, math.ceil(text_px(part, pt, serif) * WIDTH_SLACK / max(width, 1))) for part in shown.split("\n"))


def paragraph_em(char: str) -> float:
    return PARAGRAPH_EM.get(char, PARAGRAPH_HAN_EM)


def paragraph_lines(block: dict, width: float, pt: float) -> int:
    """문단 부품의 줄 수. 맑은 고딕(글꼴 지정 없음)은 실측 글자 폭(PARAGRAPH_EM)·장평·자간으로 어절 줄바꿈을 센다.
    다른 글꼴은 예전 셈(wrapped_lines)"""
    if block.get("font") not in (None, "malgun"):
        return wrapped_lines(block.get("text", ""), width, pt, block.get("font") in ("serif", "myeongjo"))
    scale = pt * PX_PER_PT * block.get("ratio", 100) / 100 * (1 + block.get("track", 0) / 100)
    room = width * PARAGRAPH_WIDTH
    return sum(_word_wrap(part, room, scale) for part in plain_text(block.get("text", "")).split("\n"))


def _word_wrap(text: str, room: float, scale: float) -> int:
    """어절 줄바꿈(한글 문단 기본: 어절 단위로 넘기고, 한 줄보다 긴 어절만 글자로 끊는다). 줄 끝 빈칸은 넘쳐도 된다"""
    count, used = 1, 0.0
    for word in text.split(" "):
        size = sum(paragraph_em(char) for char in word) * scale
        if used and used + size > room:
            count, used = count + 1, 0.0
        while size > room:
            count, size = count + 1, size - room
        used += size + PARAGRAPH_EM[" "] * scale
    return count



def has_answer(answer) -> bool:
    return answer is not None and answer != ""      # 숫자 0도 답이다


def text_list(value, name: str) -> list[str]:
    """목록 자리에 글 하나가 오면 [글]로 감싼다. 글이나 글 목록이 아니면 한국어 오류. 활동지·개념 정리가 함께 쓴다."""
    if value is None:
        return []
    items = [value] if isinstance(value, (str, int, float)) and not isinstance(value, bool) else value
    if not isinstance(items, list) or not all(isinstance(item, (str, int, float)) and not isinstance(item, bool)
                                              for item in items):
        raise ValueError(f"'{name}'은 글 또는 글 목록이어야 함 (받은 값: {value!r})")
    return [str(item) for item in items]


@dataclass
class Widths:
    """한 학습지 안에서 모두 같게 쓰는 칸 너비. build_concept_spec이 학습지마다 새로 정한다."""
    blank_units: int = MIN_BLANK_UNITS      # 개요 빈칸의 공백 수
    short_answer_px: int = MIN_SHORT_ANSWER_PX


WIDTHS = Widths()


# ---------------------------------------------------------------- 칸·선 도우미

def edge(width_mm: float, color: str, kind: str = "SOLID") -> list:
    return [kind, width_mm, color]


def cell(content=None, **options) -> dict:
    """표 칸. content는 글 또는 글·도형 목록. 기본은 테두리 없음·왼쪽 위·여백 없음·앱 글자 색."""
    pad = options.pop("pad", (0, 0, 0, 0))
    base = {"edges": "none", "valign": "top", "align": "left", "pad_px": list(pad), "color": INK,
            "ratio": SERIF_RATIO if options.get("font") == SERIF else SANS_RATIO, "font_space": True}
    if isinstance(content, list):
        base["content"] = content
    elif content is not None:
        base["text"] = content
        if "**" in str(content):                # **굵게**는 칸 글자 색 그대로 굵게
            base["mark_color"] = options.get("color", INK)
    return {**base, **options}


def table(widths: list, rows: list, **options) -> dict:
    return {"type": "table", "widths": widths, "border": "none", "rows": rows, **options}


def chip(text: str, fill: str, color: str, height: float = 20, pt: float = 9, serif: bool = False, **extra) -> dict:
    """둥근 이름표(글상자). 너비는 글 길이에 맞춘다."""
    width = text_px(text, pt, serif) * WIDTH_SLACK + 22
    return {"shape": "round", "w": round(width), "h": height, "fill": fill, "text": text, "color": color,
            "bold": True, "size": pt, "pad_px": 4, "ratio": SERIF_RATIO if serif else SANS_RATIO, "font_space": True,
            **extra}


def circle(text: str, fill: str, size: int = 24, pt: float = 10.5, **extra) -> dict:
    return {"shape": "ellipse", "w": size, "h": size, "fill": fill, "text": text, "color": WHITE, "bold": True,
            "font": SERIF, "size": pt, "pad_px": 0, "ratio": SERIF_RATIO, "font_space": True, **extra}


def run(text: str, pt: float, color: str = INK, **extra) -> dict:
    ratio = SERIF_RATIO if extra.get("font") == SERIF else SANS_RATIO
    return {"run": text, "size": pt, "color": color, "ratio": ratio, "font_space": True, **extra}


@dataclass
class Flow:
    """위에서 아래로 놓는 블록과 그 높이를 세어 둔다 (종이 기준으로 놓는 옆 칸의 자리를 정할 때 쓴다)."""
    y: float = TOP_MARGIN
    blocks: list = field(default_factory=list)

    def add(self, block: dict, height: float, above: float = 0, below: float = 0) -> None:
        self.blocks.append({**block, "gap_px": [above, below]})
        self.y += above + height + below

    def extra(self, block: dict) -> None:
        self.blocks.append(block)


# ---------------------------------------------------------------- 빈칸

def blank_text(answer: str, teacher: bool) -> str:
    """[[답]]을 ~~음영 밑줄~~ 칸으로. 너비는 답과 상관없이 늘 같고(WIDTHS.blank_units), 교사용은 그 안에 답이 든다."""
    units = WIDTHS.blank_units
    if not teacher:
        return "~~" + " " * units + "~~"
    spare = max(1, int((units - text_px(answer, 10.5) / BLANK_UNIT_PX) // 2))
    return "~~" + " " * spare + answer + " " * spare + "~~"


def plain_blank(text: str, teacher: bool) -> str:
    """음영을 못 쓰는 곳(도형 글·문서 제목)의 [[답]]: 학생용은 같은 너비의 괄호, 교사용은 (답)."""
    return BLANK_MARK.sub(lambda found: f"({found.group(1) if teacher else ' ' * WIDTHS.blank_units})", text)


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)


def set_widths(doc: dict) -> None:
    """학습지 전체에서 가장 긴 답에 맞춰 개요 빈칸·단답 칸 너비를 한 값으로 정한다 (학생용·교사용이 같은 값)."""
    answers = [found for text in _strings(doc) for found in BLANK_MARK.findall(text)]
    longest = max((text_px(answer, 10.5) for answer in answers), default=0)
    WIDTHS.blank_units = max(MIN_BLANK_UNITS, round((longest + BLANK_PAD_PX) / BLANK_UNIT_PX))
    shorts = [str(item["answer"]) for item in doc.get("questions") or [] if item.get("kind") == "단답형"
              and has_answer(item.get("answer"))]
    widest = max((text_px(answer, 11.25) for answer in shorts), default=0)
    WIDTHS.short_answer_px = max(MIN_SHORT_ANSWER_PX, round(widest + SHORT_ANSWER_PAD_PX))


def fill_blanks(text: str, teacher: bool) -> str:
    return BLANK_MARK.sub(lambda found: blank_text(found.group(1), teacher), text)


def plain_text(text: str) -> str:
    """글자 너비를 어림할 때 쓰는, 표기를 뗀 글. [[답]]은 학생용 빈칸 너비로 센다."""
    return re.sub(r"~~|\*\*", "", fill_blanks(text, False))


def activity_row_heights(block: dict, width: float = 698, scale: float = 1, accurate: bool = False,
                         fit: bool = False) -> list[float]:
    """활동 표의 높이를 줄바꿈·쓰기 줄·합친 칸으로부터 보수적으로 어림한다.
    fit: 쪽 수 어림 전용. 한글은 칸의 마지막 줄을 줄 간격 없이 글자 높이만큼만 그린다(2026-12-11 실측: 16.8pt 한 줄
    칸 26.4px = 22.4 + 안쪽 여백 4, 12pt 두 줄 칸 40.8px = 20.8 + 16 + 4). 생성기가 칸 좌표를 정하는 데는 쓰지 않는다"""
    from make_hwpx_cells import layout_table
    from make_hwpx_design import size_height
    cells, columns = layout_table(_without_fonts(block["rows"]), 0)
    ratios = block.get("widths") or [1] * columns
    if len(ratios) != columns or any(isinstance(v, bool) or not isinstance(v, (int, float))
                                    or not math.isfinite(v) or v <= 0 for v in ratios):
        raise ValueError("widths는 표의 열 수에 맞는 양수 목록이어야 함")
    explicit = {}
    for item in cells:
        if item.rowspan == 1 and item.design and item.design.height_px:
            explicit[item.row] = max(explicit.get(item.row, 0), item.design.height_px)
    heights = [explicit.get(row, 24.0) for row in range(len(block["rows"]))]
    for item in cells:
        design = item.design
        pt = size_height(design.size if design and design.size else "normal") / 100 * scale
        run_sizes = [size_height(piece.get("size", "normal")) / 100 * scale for piece in item.content
                     if isinstance(piece, dict) and "run" in piece]
        pt = max([pt, *run_sizes])
        pad = design.pad if design and design.pad else (6.8, 6.8, 1.88, 1.88)
        usable = width * sum(ratios[item.col:item.col + item.colspan]) / sum(ratios) - (sum(pad[:2]) if accurate else 14)
        pitch = pt * PX_PER_PT * (design.spacing if design and design.spacing else 130) / 100
        padding = sum(pad[2:]) if accurate else 8
        text_height = wrapped_lines(item.text, usable, pt) * pitch + padding if item.text else 0
        if fit and text_height:
            text_height -= max(0.0, pitch - pt * PX_PER_PT)
        height = max(item.lines * 32, text_height,
                     design.height_px if design and design.height_px else 0)
        for piece in item.content:
            if isinstance(piece, dict) and "shape" in piece:
                height = max(height, piece.get("h", 0) * scale + 8)
        start, end = item.row, item.row + item.rowspan
        extra = max(0, height - sum(heights[start:end])) / item.rowspan
        for index in range(start, end):
            heights[index] += extra
    return heights


def _without_fonts(node):
    if isinstance(node, list):
        return [_without_fonts(value) for value in node]
    if isinstance(node, dict):
        return {key: _without_fonts(value) for key, value in node.items() if key != "font"}
    return node


def fits(block: dict) -> bool:
    """쪽 수 어림에서 칸 마지막 줄 셈(fit)을 쓰는 표. 두 단 표(keep_together)는 생성기가 어림 높이로 칸을 그려 예전 셈"""
    return not block.get("keep_together")


def activity_height(block: dict, width: float = 698) -> float:
    """활동지의 문단·표 높이를 보수적으로 어림한다. 실제 한글 조판과는 차이가 있다."""
    if block["type"] == "page_break":
        return 0
    if block["type"] == "paragraph":
        from make_hwpx_design import size_height
        pt = size_height(block.get("size", "normal")) / 100
        return paragraph_lines(block, width, pt) * pt * PX_PER_PT * 1.45 + 1
    if block["type"] == "table":
        gap = block.get("gap_px", [6, 6])
        gap = sum(gap) if isinstance(gap, (list, tuple)) else gap * 2
        return sum(activity_row_heights(block, width, accurate=True, fit=fits(block))) + gap + 1.34
    return float(block.get("h", 24)) + 12


ACTIVITY_CAPACITY = 1032.0  # A4 compact 본문 높이에서 첫 빈 문단·꼬리말 여유를 뺀 값(px)


def activity_units(block):
    """쪽을 넘길 수 있는 표는 행 묶음으로, 짧은 표·합친 두 단은 한 덩이로 센다."""
    height = activity_height(block)
    if block["type"] != "table":
        return [height]
    rows = activity_row_heights(block, accurate=True, fit=fits(block))
    if block.get("keep_together") or len(rows) == 1 or sum(rows) <= 200:
        return [height]
    from make_hwpx_cells import layout_table
    cells, _ = layout_table(_without_fonts(block["rows"]), 0)
    units, start, end = [], 0, 1
    while start < len(rows):
        for index in range(start, end):
            end = max([end, *(cell.row + cell.rowspan for cell in cells if cell.row == index)])
        # rowspan이 덮은 행에서 다시 시작한 합치기도 함께 묶는다.
        while any(cell.row < end < cell.row + cell.rowspan for cell in cells):
            end = max(cell.row + cell.rowspan for cell in cells if cell.row < end)
        units.append(sum(rows[start:end]))
        start, end = end, end + 1
    units[0] += height - sum(rows)
    return units


def keep_chain(blocks: list, index: int, units_of) -> float:
    """index 에서 시작하는 keep_with_next 덩어리의 높이: 이어진 부품 전부 + 덩어리 뒤 첫 부품의 첫 단위.
    덩어리 중간(앞 부품도 keep_with_next)이거나 덩어리가 아니면 0.
    2026-12-11 한글 2024 실측: 문단 N개가 모두 keep_with_next 로 이어진 학습지에서, 덩어리가 남은 자리에 들어가지
    않으면 쪽보다 길어도 덩어리 전체를 다음 쪽으로 민 뒤 보통처럼 흘린다(앞 쪽에는 머리 표만 남음)."""
    if not blocks[index].get("keep_with_next") or (index and blocks[index - 1].get("keep_with_next")):
        return 0.0
    total, end = 0.0, index
    while end < len(blocks) and blocks[end]["type"] != "page_break":
        units = units_of(blocks[end])
        if not blocks[end].get("keep_with_next"):
            return total + units[0]
        total, end = total + sum(units), end + 1
    return total


def activity_flow(blocks, capacity=ACTIVITY_CAPACITY, compact=True):
    """자동 넘김·명시적 쪽 나눔 후 현재 쪽의 사용 높이를 함께 돌려준다."""
    count, used = 1, 0.0
    for index, block in enumerate(blocks):
        if block["type"] == "page_break":
            count, used = count + 1, 0.0
            continue
        units = activity_units(block)
        if not compact:
            units[0] += 24 if block["type"] == "table" else 8
        # 소제목만 쪽 끝에 남지 않도록 keep_with_next 덩어리(뒤 부품의 첫 행까지)를 함께 민다.
        if used and used + keep_chain(blocks, index, activity_units) > capacity:
            count, used = count + 1, 0.0
        for height in units:
            if used and used + height > capacity:
                count, used = count + 1, 0.0
            while height > capacity:
                count += 1
                height -= capacity
            used += height
    return count, used


def activity_page_warnings(blocks: list[dict], pages, compact=True) -> list[str]:
    """명시적 쪽 나눔과 흐르는 높이를 함께 세어 입력의 쪽 수 상한을 점검한다."""
    if pages is None:
        return []
    if isinstance(pages, bool) or not isinstance(pages, int) or pages < 1:
        raise ValueError("pages는 1 이상의 정수여야 함")
    count, _ = activity_flow(blocks, compact=compact)
    return ([f"확인: 활동지 예상 {count}쪽으로 pages 상한 {pages}쪽을 넘음 — 내용이나 쓰기 줄을 줄이세요"]
            if count > pages else [])
