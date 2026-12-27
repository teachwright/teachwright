"""fill_exam.py의 자료 틀(panel)과 장면(scene): 쓸 수 있는 칸과 검사. 표준 라이브러리만 쓴다.

자료 틀 `panel`. 그리는 일은 fill_exam_sheet.py(누리집과 한 장짜리 카드는 fill_exam_grid.py)가 한다.

    {"kind": "칠판", "title": "오늘의 학습 내용", "lines": ["1. …"], "table": {"head": […], "rows": […]}, "figure": …, "foot": "각주"}
    전자칠판, 스크린도 같다. table의 칸에는 글 대신 {"svg": "…"} 같은 figure를 넣을 수 있다
    {"kind": "신문", "title": "○○신문", "side": "19○○년 ○월 ○일", "headline": "굵은 기사 제목", "lines": ["기사 글"], "picture": …}
    {"kind": "포스터", "title": "표어", "lines": ["…"], "foot": ["때: …", "곳: …"]}
    {"kind": "편지", "to": "친구에게", "lines": ["…"], "from": "사막 마을에서"}
    {"kind": "안내장", "title": "…", "parts": [["때", "20○○년 …"], ["곳", "…"]], "foot": "○○고등학교"}
    {"kind": "보고서", "title": "…", "parts": [["1. 조사한 까닭", "…"], …]}
    {"kind": "검색", "title": "검색어", "parts": [["결과 제목", "글"], …]}
    {"kind": "휴대폰", "title": "모둠방", "me": "나", "talk": [["수아", "…"], ["나", "…"]]}
    {"kind": "게시판", "title": "…", "parts": [["쪽지 제목", "글"], …]}      (쪽지 네 장까지)
    {"kind": "카드", "parts": [["(가)", "글"], ["(나)", "글"]]}             (나란한 카드 네 장까지)
    {"kind": "책", "side": "머리글", "title": "제목", "lines": ["…", "그림 옆에 놓일 마지막 문단"], "picture": {"file": "peddler"}}
    {"kind": "누리집", "title": "역사 누리집 > 자료실", "picture": …, "lines": ["○ …"]}
    {"kind": "카드", "title": "탐구 카드", "figure": …, "lines": ["○ …"]}

장면 `scene`. 그리는 일은 fill_exam_scene.py가 한다.

    {"kind": "설명", "say": [{"who": "교사", "figure": "teacherL_explain", "text": "…"}], "board": {"kind": "전자칠판", …}}
    {"kind": "토의", "title": "학습 주제 : [[(가)]]", "say": [{"who": "학생 1", "text": "…"}, …]}       (말풍선 뒤에 스크린)
    {"kind": "토의", "board": {"kind": "칠판", …}, "say": […]}                                         (위에 자료 틀)
    {"kind": "토의", "back": "village", "say": [{"who": "갑", "figure": "scholar_talk", "text": "…"}, …]}   (뒤에 배경)
    {"kind": "강연", "say": [{"who": "강연자", "figure": "speakerC_talk", "text": "…"}], "podium": true}

- board에는 위의 자료 틀을 어느 것이나 넣는다. figure는 `python fill_exam_people.py`가 보여 주는 인물이나 그림 파일이다.
- 토의에서 세 사람이 figure를 모두 비우면 탁자에 둘러앉은 그림(together: discuss_a, discuss_b)을 쓴다.
- names: 이름표를 보일지. 안 적으면 토의에만 보인다. 글 안의 [[(가)]]는 테두리를 두른 빈칸 상자가 된다.
"""

from __future__ import annotations

from typing import Callable, NamedTuple

from fill_exam_figure import check_figure, figure_words
from fill_exam_people import figures
from fill_hwpx import FillError, is_text

LEFT_BOX, RIGHT_BOX = "[[", "]]"


class Shape(NamedTuple):
    """틀 한 가지에 꼭 있어야 하는 칸, 하나는 있어야 하는 칸, 더 적을 수 있는 칸."""
    needs: frozenset[str]
    one_of: frozenset[str]
    more: frozenset[str] = frozenset()


def _shape(needs: str, one_of: str, more: str = "") -> Shape:
    return Shape(*(frozenset(names.split()) for names in (needs, one_of, more)))


BOARD = _shape("", "title lines table figure picture", "foot")
SHAPES = {"칠판": BOARD, "전자칠판": BOARD, "스크린": BOARD,
          "신문": _shape("title", "lines picture figure", "side headline"),
          "포스터": _shape("title", "lines foot picture figure"),
          "편지": _shape("lines", "lines", "to from"),
          "안내장": _shape("title", "parts lines", "foot"),
          "보고서": _shape("title", "parts lines table figure picture"),
          "검색": _shape("title", "parts"),
          "휴대폰": _shape("title", "talk", "me"),
          "게시판": _shape("parts", "parts", "title"),
          "카드": _shape("", "parts lines picture figure", "title side headline"),
          "책": _shape("lines", "lines", "side title picture"),
          "누리집": _shape("title", "lines picture figure", "side headline")}
KINDS = tuple(SHAPES)
WORDS = ("side", "title", "headline", "to", "from", "me")          # 글 하나를 적는 칸
MOST_PARTS = {"게시판": 4, "카드": 4}
LEAST_CARDS = 2
SCENE_KINDS = {"설명": 1, "토의": 4, "강연": 1}                      # 장면마다 말하는 사람 수의 상한
SCENE_KEYS = {"설명": {"board"}, "토의": {"board", "title", "back", "together"}, "강연": {"podium"}}
SCENE_SHARED = {"kind", "say", "names"}
BACKS = ("village", "classroom")
TOGETHER = {"discuss_a": 3, "discuss_b": 3}                       # 여럿이 한 그림에 앉은 장면과 사람 수


def _filled(value: object) -> bool:
    return is_text(value) and bool(str(value).strip())


def _pairs(value: object) -> bool:
    return isinstance(value, list) and bool(value) and all(
        isinstance(one, list) and len(one) == 2 and all(map(_filled, one)) for one in value)


def many(value: object) -> list:
    """글 하나나 글 목록을 목록으로."""
    return value if isinstance(value, list) else [value]


def is_new(panel: dict) -> bool:
    """fill_exam_sheet.py가 그리는 틀인가. 누리집과 parts가 없는 카드는 fill_exam_grid.py가 그린다."""
    return panel["kind"] != "누리집" and (panel["kind"] != "카드" or "parts" in panel)


def check_panel(value: object, where: str, check_pictures: Callable, check_table: Callable, name: str = "panel") -> None:
    if not isinstance(value, dict) or not is_text(value.get("kind")) or value["kind"] not in SHAPES:
        raise FillError(f'{where}: {name}은 {{"kind": "{"/".join(KINDS)}", "title": "이름", "lines": ["글"]}} 꼴이어야 함')
    kind = value["kind"]
    shape, keys = SHAPES[kind], set(value) - {"kind"}
    if kind == "카드" and "parts" in value:
        shape = _shape("parts", "parts")
    elif kind == "카드":
        shape = _shape("title", "lines picture figure", "side headline")
    allowed = shape.needs | shape.one_of | shape.more
    if keys - allowed:
        raise FillError(f"{where}: {name} {kind}에 쓸 수 없는 칸: {', '.join(sorted(keys - allowed))}. 쓸 수 있는 칸: {', '.join(sorted(allowed))}")
    if shape.needs - keys or not shape.one_of & keys:
        raise FillError(f"{where}: {name} {kind}에 {', '.join(sorted(shape.needs - keys)) or '·'.join(sorted(shape.one_of)) + ' 가운데 하나'}를 적어 주세요")
    if empty := [key for key in WORDS if key in value and not _filled(value[key])]:
        raise FillError(f"{where}: {name}의 {', '.join(empty)}에 글을 적어 주세요")
    _check_words(value, where, name)
    if "picture" in value:
        check_pictures(value["picture"], where)
        if kind == "책" and isinstance(value["picture"], list):
            raise FillError(f"{where}: {name} 책의 picture에는 글 옆에 놓을 그림 한 장만 적습니다")
    if not is_new(value) and any(LEFT_BOX in str(value.get(key, "")) for key in ("title", "side", "headline", "lines")):
        raise FillError(f"{where}: {name} {kind}에는 [[ ]] 빈칸 상자를 쓰지 못함. (가)처럼 그냥 적어 주세요")
    if "figure" in value:
        check_figure(value["figure"], where)
    if "table" in value:
        _check_cells(value["table"], where, check_table)


def _check_words(value: dict, where: str, name: str) -> None:
    for key in ("lines", "foot"):
        given = many(value.get(key, "없음")) if key == "foot" else value.get(key, ["없음"])
        if not isinstance(given, list) or not given or not all(map(_filled, given)):
            raise FillError(f"{where}: {name}의 {key}는 글 목록이어야 함")
    for key in ("parts", "talk"):
        if key in value and not _pairs(value[key]):
            raise FillError(f'{where}: {name}의 {key}는 [["{"이름" if key == "talk" else "제목"}", "글"], …] 꼴이어야 함')
    most = MOST_PARTS.get(value["kind"])
    if most and "parts" in value and len(value["parts"]) > most:
        raise FillError(f"{where}: {name} {value['kind']}의 parts는 {most}개까지 넣을 수 있음")
    if value["kind"] == "카드" and "parts" in value and len(value["parts"]) < LEAST_CARDS:
        raise FillError(f"{where}: {name} 카드의 parts는 둘부터임. 한 장이면 title과 lines로 적어 주세요")


def _check_cells(table: object, where: str, check_table: Callable) -> None:
    """칸에 figure를 넣은 표. 그림 칸을 글로 바꾸어 표의 꼴을 보고, 그림은 따로 본다."""
    if not isinstance(table, dict) or not isinstance(table.get("rows"), list):
        check_table(table, where)
        return
    if "caption" in table:
        raise FillError(f"{where}: 틀 안의 표에는 caption을 쓰지 않습니다. 틀의 title이나 foot에 적어 주세요")
    rows = [[("그림" if isinstance(one, dict) else one) for one in row] if isinstance(row, list) else row for row in table["rows"]]
    check_table({**table, "rows": rows}, where)
    for row in table["rows"]:
        for one in row:
            if isinstance(one, dict):
                check_figure(one, where)


def check_scene(value: object, where: str, check_pictures: Callable, check_table: Callable, check_people: Callable) -> None:
    kind = value.get("kind") if isinstance(value, dict) else None
    if not is_text(kind) or kind not in SCENE_KINDS or not value.get("say"):
        raise FillError(f'{where}: scene은 {{"kind": "{"/".join(SCENE_KINDS)}", "say": [{{"who": "교사", "text": "말"}}]}} 꼴이어야 함')
    allowed = SCENE_SHARED | SCENE_KEYS[kind]
    if set(value) - allowed:
        raise FillError(f"{where}: scene {kind}에 쓸 수 없는 칸: {', '.join(sorted(set(value) - allowed))}. 쓸 수 있는 칸: {', '.join(sorted(allowed))}")
    check_people(value["say"], where)
    if len(value["say"]) > SCENE_KINDS[kind]:
        raise FillError(f"{where}: scene {kind}에서 말하는 사람은 {SCENE_KINDS[kind]}명까지임. 여럿이면 토의를 쓰거나 자료 상자에 글로 적어 주세요")
    if kind == "설명" and "board" not in value:
        raise FillError(f"{where}: scene 설명에는 교사 옆에 놓을 board를 적어 주세요. 자료가 없으면 dialogue나 강연을 쓰세요")
    if "board" in value:
        check_panel(value["board"], where, check_pictures, check_table, "scene의 board")
        if not is_new(value["board"]):
            raise FillError(f"{where}: scene의 board에는 누리집과 한 장짜리 카드를 넣지 못함. 검색, 전자칠판, 스크린처럼 다른 틀을 골라 주세요")
    if {"board", "title"} <= set(value):
        raise FillError(f"{where}: scene에는 title(말풍선 뒤 스크린)과 board(위쪽 자료 틀) 가운데 하나만 적습니다")
    if "title" in value and not _filled(value["title"]):
        raise FillError(f"{where}: scene의 title에 글을 적어 주세요")
    if "back" in value and ("title" in value or value["back"] not in BACKS):
        raise FillError(f"{where}: scene의 back은 {', '.join(BACKS)} 가운데 하나이고 title과 함께 쓰지 않습니다")
    for key in ("names", "podium"):
        if key in value and not isinstance(value[key], bool):
            raise FillError(f"{where}: scene의 {key}는 true나 false여야 함")
    _check_together(value, where)


def _check_together(value: dict, where: str) -> None:
    if "together" not in value:
        return
    count = TOGETHER.get(value["together"]) if is_text(value["together"]) else None
    if count is None:
        raise FillError(f"{where}: scene의 together는 {', '.join(TOGETHER)} 가운데 하나여야 함")
    if len(value["say"]) != count or "back" in value or any("figure" in one for one in value["say"]):
        raise FillError(f"{where}: scene의 together는 {count}명이 말할 때 쓰고, back이나 사람마다의 figure와 함께 쓰지 않습니다")


def all_figures_known() -> bool:
    """이 스킬의 그림 묶음에 배경과 장면 그림이 들어 있는가 (시험이 본다)."""
    return {*BACKS, *TOGETHER} <= set(figures())


# ---------------------------------------------------------------- 찍히는 글

def unboxed(text: str) -> str:
    return text.replace(LEFT_BOX, "").replace(RIGHT_BOX, "")


def _table_words(table: dict) -> list[str]:
    cells = [*table["head"], *(cell for row in table["rows"] for cell in row)]
    return [word for cell in cells for word in (figure_words(cell) if isinstance(cell, dict) else [str(cell)])]


def panel_words(panel: dict) -> list[str]:
    """자료 틀에 찍히는 글. 출처(credit)는 찍히지 않아 뺀다."""
    pictures = many(panel.get("picture") or [])
    mine = str(panel.get("me", "나"))
    words = [str(panel[name]) for name in WORDS if panel.get(name) and name != "me"]
    words += [str(line) for name in ("lines", "foot") for line in many(panel.get(name, []))]
    words += [str(word) for pair in panel.get("parts", []) for word in pair]
    words += [str(word) for who, text in panel.get("talk", []) for word in ((text,) if str(who) == mine else (who, text))]          # 내 말에는 이름이 없다
    words += [str(one["caption"]) for one in pictures if isinstance(one, dict) and one.get("caption")]
    words += figure_words(panel["figure"]) if panel.get("figure") else []
    words += _table_words(panel["table"]) if panel.get("table") else []
    return [unboxed(word) for word in words]


def scene_words(scene: dict) -> list[str]:
    """장면에 찍히는 글. 이름표를 보이지 않는 장면의 이름은 뺀다."""
    board, names = scene.get("board"), scene.get("names", scene.get("kind") == "토의")
    said = [str(one[key]) for one in scene.get("say", []) for key in (("who", "text") if names else ("text",)) if one.get(key)]
    return [*([unboxed(str(scene["title"]))] if scene.get("title") else []), *(panel_words(board) if board else []), *map(unboxed, said)]


def panels_of(item: dict) -> list[dict]:
    """문항과 장면에 든 자료 틀들."""
    scene = item.get("scene")
    found = (item.get("panel"), scene.get("board") if isinstance(scene, dict) else None)
    return [one for one in found if isinstance(one, dict)]


def said_lines(item: dict) -> list[str]:
    """대화와 장면에서 사람이 하는 말과, 자료 틀에 적힌 글. 표지의 순서와 단서를 보는 도구가 읽는다."""
    said = [str(line.get("text", "")) for line in item.get("dialogue", []) if isinstance(line, dict)]
    said += panel_words(item["panel"]) if isinstance(item.get("panel"), dict) and is_new(item["panel"]) else []
    return said + (scene_words(item["scene"]) if isinstance(item.get("scene"), dict) else [])
