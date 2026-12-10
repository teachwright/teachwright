"""학습지 입력 JSON 정리: 글 꼬리표 · fmt · page · 그림 값 (Teachpod server/ws-fmt-check.js · ws-page-check.js 를 옮김).

원칙은 "막지 않고 고쳐서 받는다": 틀린 값은 버리거나 가까운 값으로 고치고 계속 간다.
값의 범위와 글씨체 표는 생성기(make_worksheet_fmt.py · make_worksheet_page.py · make_worksheet_image.py)와 같다.
표준 라이브러리만 쓴다.
"""

from __future__ import annotations

import math
import re

import make_worksheet_fmt as gen_fmt
from make_worksheet_page import MARGIN as PAGE_MARGINS, one_line

HEX = re.compile(r"#[0-9A-Fa-f]{6}")
# 꼬리표처럼 생긴 것만 꼬리표로 본다(열쇠가 영어 소문자로 시작). "{[1,2]}" 같은 글은 그대로 둔다
TOKEN = re.compile(r"\{\[(/|[a-z]+(?:=[^;\]\n]*)?(?:;[a-z]*(?:=[^;\]\n]*)?)*)\]\}")
TAG_ORDER = ("c", "h", "z", "f", "i", "u", "s", "sup", "sub", "k")
FLAGS = ("i", "u", "s", "sup", "sub")
Z_MIN, Z_MAX = gen_fmt.SIZE_RANGE
LH_MIN, LH_MAX = gen_fmt.SPACING_RANGE
ML_MAX = gen_fmt.INDENT_RANGE[1]
K_MIN, K_MAX = gen_fmt.KERN_RANGE
GAP_MAX = gen_fmt.GAP_MAX
CONTRAST_MIN = 4.5          # 글자색은 흰 바탕 대비 4.5:1 이상만(흐린 색은 버린다)
ALIGN = gen_fmt.ALIGNS
CELL_AL = ("left", "center", "right")
FMT_PATH = re.compile(r"^[A-Za-z_]\w*(\.\w+)*$")
FMT_PATH_MAX, ALT_MAX = 80, 200
IMG_W_MIN, IMG_W_MAX = 10, 100
PAGE_MARGIN_KEYS = tuple(PAGE_MARGINS)      # ("narrow", "wide")


# ---------- 값 하나 ----------

def number(value) -> float | None:
    """숫자(또는 숫자 글)를 실수로. 참거짓·글자·무한대는 None."""
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def rnd(value: float) -> int:
    """반올림(0.5 는 위로. 원본 JS 의 Math.round 와 같은 셈)."""
    return math.floor(value + 0.5)


def whole(value: float):
    """정수로 떨어지면 정수로(JSON 에 5.0 대신 5)."""
    return int(value) if value == int(value) else value


def color(value) -> str | None:
    return value.upper() if isinstance(value, str) and HEX.fullmatch(value) else None


def _luminance(hex_color: str) -> float:
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ink_color(value) -> str | None:
    """글자색: 흰 바탕과 대비가 4.5:1 미만이면 버린다."""
    found = color(value)
    return found if found and 1.05 / (_luminance(found) + 0.05) >= CONTRAST_MIN else None


def size(value):
    """글자 크기: 0.5 단위로 맞추고 6~40pt 안만."""
    n = number(value)
    if n is None:
        return None
    n = rnd(n * 2) / 2
    return whole(n) if Z_MIN <= n <= Z_MAX else None


def font(value) -> str | None:
    """글씨체: 생성기의 표(font_table)에 있는 이름만."""
    return value if isinstance(value, str) and value in gen_fmt.font_table() else None


def gap(value):
    """문단 위·아래 간격 pt: 0.5 단위, 0 초과 40 이하."""
    n = number(value)
    if n is None:
        return None
    n = rnd(n * 2) / 2
    return whole(n) if 0 < n <= GAP_MAX else None


# ---------- 글 꼬리표 {[c=#C62828;z=11]}글{[/]} ----------

def tag_keys(raw: str) -> str:
    """꼬리표 안쪽 글을 약속한 값만 남겨 다시 쓴다. 남는 것이 없으면 빈 글."""
    got: dict = {}
    for part in raw.split(";"):
        key, eq, value = part.partition("=")
        value = value.strip()
        if key == "c" and (found := ink_color(value)):
            got["c"] = found
        elif key == "h" and (found := color(value)):
            got["h"] = found
        elif key == "z" and (found := size(value)) is not None:
            got["z"] = found
        elif key == "f" and (found := font(value)):
            got["f"] = found
        elif key in FLAGS and not eq:
            got[key] = True
        elif key == "k" and (n := number(value)) is not None and K_MIN <= rnd(n) <= K_MAX and rnd(n):
            got["k"] = rnd(n)          # 자간 %
    if got.get("sup") and got.get("sub"):
        del got["sub"]                 # 위·아래 첨자는 함께 못 쓴다(위 첨자만)
    return ";".join(k if got[k] is True else f"{k}={got[k]}" for k in TAG_ORDER if k in got)


def clean_text(text: str) -> str:
    """짝 없는 표기 지움, 겹친 꼬리표는 앞 것을 닫고 새로 엶, 줄을 넘는 꼬리표는 줄마다 따로,
    빈 구간·값 없는 꼬리표 지움, 이웃한 같은 꼬리표 합침."""
    if not isinstance(text, str) or "{[" not in text:
        return text
    text = gen_fmt.cross_bold(text)
    tokens = list(TOKEN.finditer(text))
    if not tokens:
        return text
    last_close = max((t.start() for t in tokens if t.group(1) == "/"), default=-1)
    lines: list[list[list[str]]] = [[]]
    state = {"open": ""}

    def add(piece_text: str) -> None:
        for i, piece in enumerate(piece_text.split("\n")):
            if i:
                lines.append([])
            if not piece:
                continue
            runs = lines[-1]
            if runs and runs[-1][0] == state["open"]:
                runs[-1][1] += piece
            else:
                runs.append([state["open"], piece])

    pos = 0
    for token in tokens:
        add(text[pos:token.start()])
        pos = token.end()
        if token.group(1) == "/":
            state["open"] = ""
        elif token.start() < last_close:
            state["open"] = tag_keys(token.group(1))
    add(text[pos:])
    render = lambda r: "{[" + r[0] + "]}" + r[1] + "{[/]}" if r[0] else r[1]  # noqa: E731
    return "\n".join("".join(render(r) for r in runs) for runs in lines)


# ---------- 글 덩어리 서식 fmt ----------

def _fmt_one(value) -> dict | None:
    if not isinstance(value, dict):
        return None
    out: dict = {}
    if value.get("al") in ALIGN:
        out["al"] = value["al"]
    lh = number(value.get("lh"))
    if lh is not None and LH_MIN <= rnd(lh / 10) * 10 <= LH_MAX:
        out["lh"] = rnd(lh / 10) * 10          # 줄 간격 %: 10 단위로
    ml = number(value.get("ml"))
    if ml is not None and 1 <= rnd(ml) <= ML_MAX:
        out["ml"] = rnd(ml)                     # 왼쪽 들여쓰기 단계
    for key, found in (("f", font(value.get("f"))), ("z", size(value["z"]) if value.get("z") is not None else None),
                       ("c", ink_color(value.get("c"))), ("sb", gap(value.get("sb"))), ("sa", gap(value.get("sa")))):
        if found is not None and found != "":
            out[key] = found
    return out or None


def clean_fmt(fmt) -> dict | None:
    """fmt: {"글 열쇠 경로": {al, lh, ml, f, z, c, sb, sa}}. 약속한 값만 남기고, 남는 것이 없으면 None."""
    if not isinstance(fmt, dict):
        return None
    out = {}
    for path, value in fmt.items():
        if len(path) > FMT_PATH_MAX or not FMT_PATH.match(path):
            continue
        one = _fmt_one(value)
        if one:
            out[path] = one
    return out or None


# ---------- 쪽 설정 page ----------

def clean_page(page) -> dict | None:
    """page: page_no(참거짓) · margin(narrow|wide) · header · footer(꼬리표 떼고 한 줄 40자). 남는 것이 없으면 None."""
    if not isinstance(page, dict):
        return None
    out: dict = {}
    if isinstance(page.get("page_no"), bool):
        out["page_no"] = page["page_no"]
    if page.get("margin") in PAGE_MARGIN_KEYS:
        out["margin"] = page["margin"]
    for key in ("header", "footer"):
        line = one_line(page.get(key))
        if line:
            out[key] = line
    return out or None


# ---------- 그림 ----------

def clean_image_width(value):
    """그림 너비 %: 10~100 으로 맞춘다. 숫자가 아니면 None."""
    n = number(value)
    return None if n is None else max(IMG_W_MIN, min(IMG_W_MAX, rnd(n)))


def clean_image(part: dict) -> dict:
    """그림 부품: w 는 10~100, al 은 left|center|right, alt·credit 은 200자까지. 파일 경로(src_file)는 건드리지 않는다."""
    out = dict(part)
    if "w" in out:
        width = clean_image_width(out["w"])
        if width is None:
            del out["w"]
        else:
            out["w"] = width
    if "al" in out and out["al"] not in CELL_AL:
        del out["al"]
    for key in ("alt", "credit"):
        if key in out:
            out[key] = ("" if out[key] is None else str(out[key]))[:ALT_MAX]
    return out
