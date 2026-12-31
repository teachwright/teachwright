"""fill_exam 지시(JSON) 검사. 표준 라이브러리만 쓴다.

문항 지시가 틀 고르기와 복제로 넘어가기 전에 모양을 한꺼번에 검사해 모든 문제를 모아 알린다."""

from __future__ import annotations

import re

from fill_exam_reason import direction_notes, value_reason_notes
from fill_exam_checks import (all_that_apply_notes, check_key_statements, check_statements, check_variables, is_statement_set, key_statement_notes,
                              letter_case_notes, reading_notes, shape_notes)
from fill_exam_figure import check_figure
from fill_exam_graph import check_graph
from fill_exam_asks import SIDES
from fill_exam_judge import ask, check_judged
from fill_exam_key import BasisError, basis_of, order_problem
from fill_exam_parse import CIRCLED, COMBO_TABLE, GRID_TABLE, PARAGRAPHS, SHORT_TABLE, WRITTEN
from fill_exam_panel import check_panel, check_scene, panels_of
from fill_hwpx import FillError, is_count, is_text, validate_spec
from make_hwpx_save import unknown_keys
from make_hwpx_text import _clean

PASSAGE = "passage"
CHOICE_KINDS = (SHORT_TABLE, COMBO_TABLE, PARAGRAPHS)
COMMON_KEYS = {"type", "stem", "points", "box", "bogi", "layout", "dialogue", "dialogue_layout", "picture", "graph", "figure", "panel", "scene", "table", "base"}
CHOICE_KEYS = COMMON_KEYS | {"choices", "answer", "verdicts", "keep_order", "order", "order_by", "targets", "steps", "variables", "key", "facts", "asks"}
VERDICT = re.compile(r"\s*(정답|오답)\s*(?:[:：]\s*(.*\S))?\s*", re.S)
# 덜 말했다는 까닭이면 그 선지는 맞는 말이다 (Codex 호환 시험 7차: "아이오딘 용액을 떨어뜨린다"를 "처리 과정이 생략되어 오답"이라 함)
WEAK_REASON = re.compile(r"불완전|생략|충분하지 않|(?:설명|내용|근거|정보)[이가]?\s*부족|모두 (?:설명|말)하지|(?:맞|옳|필요하|사실이|가능하)(?:기는 하)?지만|항상 그[렇런]")
ABSOLUTE = re.compile(r"항상|언제나|모든|모두|반드시|만(?:\s|$)|전혀")          # 이 말이 든 선지는 "항상 그렇지는 않다"가 바른 까닭이다
BOGI_SET = re.compile(r"[\s①-⑤,ㄱ-ㅎ]+")
PAIR_STEM = re.compile(r"짝\s?(?:지|을)")
PAIR_PARTS = re.compile(r"\s*(?:[-–—,/]|와\s|과\s)\s*")
DIALOGUE_LAYOUTS = ("row", "column")
SPEAKER_KEYS = {"who", "text", "figure"}
PICTURE_KEYS = {"file", "width_mm", "caption", "credit"}         # credit는 정답및채점기준에만 찍는다 (make_exam.py)
LICENSE_FULL = re.compile(r"(?<![A-Za-z])(?:CC\sBY(?:-NC)?(?:-SA|-ND)?\s\d\.\d(?!\d)|CC0)")
LICENSE_SEEN = re.compile(r"(?<![A-Za-z])(?:CCL?(?![A-Za-z])(?!\s+(?!BY|NC|ND|SA)[A-Za-z])|(?i:cc[\s_-]*by))")          # "CC Chapman"은 사람 이름
OPEN_LICENSE = re.compile(r"공공누리|퍼블릭 도메인|(?<![A-Za-z])CC(?:0|\sBY)")
WEB_ADDRESS = re.compile(r"https?://[^\s·]+", re.I)
MAX_SPEAKERS = 4
ITEM_KEYS = {SHORT_TABLE: CHOICE_KEYS, COMBO_TABLE: CHOICE_KEYS,
             PARAGRAPHS: CHOICE_KEYS, GRID_TABLE: COMMON_KEYS | {"head", "rows", "answer", "verdicts", "keep_order", "facts"},
             WRITTEN: {"type", "stem", "points", "box", "base"}, PASSAGE: {"type", "count", "lead", "paragraphs"}}
SPEC_KEYS = {"head", "fills", "items", "key", "info", "no_info", "level", "judged", "clues", "trials"}        # key와 info, level은 make_exam.py가 쓴다
PICTURE_GUIDE = ('그림은 "picture": {"file": "그림.png"}로 넣고(두 장은 목록), 막대·꺾은선·산점도는 "graph", 직접 그린 장치·모식도·연표·도형은 "figure", 신문·칠판·편지·휴대폰 같은 틀은 "panel", 대화 장면은 "dialogue", 칠판 앞 설명·토의·강연은 "scene", 칸 있는 표는 "table"로 넣어 주세요. '
                 "서답형(written)과 지문(passage)에는 넣을 수 없습니다. 서답형의 자료 글은 box에 적어 주세요")
TABLE_KEYS = {"head", "rows", "caption", "widths", "align"}
MAX_TABLE_COLS = 8
MAX_TABLE_ROWS = 30
LAYOUT = re.compile(r"\d+\s*[x×X]\s*\d+")


def _texts(value: object, where: str, label: str) -> list[str]:
    if not isinstance(value, list) or not value or not all(is_text(item) for item in value):
        raise FillError(f"{where}: {label}는 글 목록이어야 함")
    return [_plain(item) for item in value]


def _plain(value: object) -> str:
    return _clean(str(value).replace("\r\n", "\n"))


def _check_answer(item: dict, count: int, where: str) -> None:
    answer = item.get("answer")
    if not is_count(answer) or answer > count:
        raise FillError(f"{where}: answer는 1부터 {count}까지의 번호여야 함")


def _check_verdicts(item: dict, choices: list[str], where: str) -> None:
    """선지마다 적은 판정에서 정답이 하나뿐이고 answer와 같은지 본다. 내용이 맞는지는 판정하지 못한다.
    맞는 답이 둘인 문항이 그대로 나온 일이 있어, 만들기 전에 선지를 하나씩 풀게 한다 (Codex 호환 시험 문제 16, 2026-12-15)."""
    if "verdicts" not in item:
        return
    if isinstance(item["verdicts"], dict) or is_statement_set(choices):
        check_statements(item, choices, where)
        return
    verdicts = _texts(item["verdicts"], where, "verdicts")
    found = [VERDICT.fullmatch(text) for text in verdicts]
    if len(verdicts) != len(choices) or not all(found) or any(one[1] == "오답" and not one[2] for one in found):
        raise FillError(f'{where}: verdicts는 선지 순서대로 {len(choices)}개를 "정답: 맞는 까닭"이나 "오답: 틀린 까닭"으로 적어야 함')
    right = [number for number, one in enumerate(found, 1) if one[1] == "정답"]
    if len(right) != 1:
        raise FillError(f"{where}: verdicts에 정답인 선지가 {len(right)}개임 ({', '.join(map(str, right)) or '없음'}). 맞는 답이 하나만 남게 문항을 고치고 다시 풀어 주세요")
    if right[0] != item["answer"]:
        raise FillError(f"{where}: verdicts의 정답은 {right[0]}번인데 answer는 {item['answer']}번임. 선지를 옮겼으면 verdicts도 같은 순서로 옮겨 주세요")
    if PAIR_STEM.search(str(item.get("stem", ""))):
        _check_pair_verdicts(choices, [one[2] if one[1] == "오답" else None for one in found], where)


def _check_pair_verdicts(choices: list[str], reasons: list[str | None], where: str) -> None:
    """짝 짓기의 오답은 틀린 쪽을 먼저 적게 한다. 둘 다 맞는 선지는 적을 쪽이 없어 드러난다."""
    for number, (choice, reason) in enumerate(zip(choices, reasons), 1):
        parts = [part for part in PAIR_PARTS.split(choice) if part]
        if reason is not None and len(parts) > 1 and not reason.startswith(tuple(parts)):
            raise FillError(f'{where}: verdicts {number}번은 짝 선지 "{choice}"에서 틀린 쪽을 먼저 적어 주세요 (예: "오답: {parts[0]} - 틀린 까닭"). '
                            "선지를 문두에 넣어 읽어 보고, 틀린 쪽이 없으면 그 선지도 정답이니 문항을 고쳐 주세요")


def _weak_verdicts(item: dict) -> list[str]:
    """까닭이 "덜 말했다"뿐인 오답의 자리와 글."""
    choices = item.get("choices") or [" ".join(map(str, row)) for row in item.get("rows", [])]
    if item.get("bogi") or all(BOGI_SET.fullmatch(str(choice)) for choice in choices):
        return []        # ㄱㄴㄷ 조합은 "ㄱ은 옳지만 ㄷ도 옳다"가 바른 까닭이다
    return [f"{number}번 '{found.group(0)}'" for number, (choice, verdict) in enumerate(zip(choices, item.get("verdicts", [])), 1)
            if str(verdict).strip().startswith("오답") and (found := WEAK_REASON.search(str(verdict)))
            and not (found.group(0).startswith("항상") and ABSOLUTE.search(str(choice)))]


def verdict_notes(named: list[tuple[str, dict]]) -> list[str]:
    """선지별 판정을 적지 않은 선택형을 한 줄로 알린다. 예전 지시도 만들 수 있게 막지는 않는다."""
    notes = [ask(f"{where}: 오답의 까닭이 틀린 사실이 아닙니다 ({', '.join(weak)}). 덜 말했다는 까닭(불완전, 생략, 필요하지만 등)이면 그 선지도 맞는 말입니다. "
             "선지를 분명히 틀린 말로 고치고 까닭에는 틀린 사실을 적어 주세요", ("틀린 사실임",), item.get("choices"), weak) for where, item in named if (weak := _weak_verdicts(item))]
    notes += credit_notes(named) + key_statement_notes(named)
    notes += shape_notes(named) + reading_notes(named) + all_that_apply_notes(named) + letter_case_notes(named) + direction_notes(named) + value_reason_notes(named)
    missing = [where for where, item in named if "verdicts" in ITEM_KEYS[item["type"]] and "verdicts" not in item]
    if not missing:
        return notes
    return [*notes, f"{', '.join(missing)}: 선지별 판정이 없습니다. 선지를 하나씩 문두에 넣어 풀고 "
            '"verdicts": ["오답: 까닭", "정답: 까닭", …](<보기> 문항은 {"ㄱ": "맞음: 까닭", "ㄴ": "틀림: 까닭", …})을 더해 다시 만들어 주세요. 맞는 답이 둘이거나 answer와 다르면 도구가 알려 줍니다']


def pictures_of(item: dict) -> list[dict]:
    """문항의 그림들을 {"file": …} 꼴로."""
    found = [item.get("picture"), *(panel.get("picture") for panel in panels_of(item))]
    return [{"file": one} if isinstance(one, str) else one for value in found
            for one in (value if isinstance(value, list) else [value] if value else [])]


def printed_picture(value: object) -> object:
    """시험지에 찍히는 그림 칸. 출처(credit)는 찍히지 않아, 단서를 견주거나 선지를 옮길 때 보지 않는다."""
    if isinstance(value, list):
        return [printed_picture(one) for one in value]
    return {key: one for key, one in value.items() if key != "credit"} if isinstance(value, dict) else value


def credit_notes(named: list[tuple[str, dict]]) -> list[str]:
    """그림 출처의 CC 사용권 이름이 온전하지 않거나 주소가 없으면 알린다. 막지는 않는다."""
    notes = []
    for where, item in named:
        credits = [str(one["credit"]).strip() for one in pictures_of(item) if one.get("credit")]
        unclear = [text for text in credits if LICENSE_SEEN.search(LICENSE_FULL.sub("", WEB_ADDRESS.sub("", text)))]
        lost = [text for text in credits if OPEN_LICENSE.search(text) and not WEB_ADDRESS.search(text)]
        if unclear:
            notes.append(f'{where}: 그림 출처의 사용권 이름이 온전하지 않습니다 ({" / ".join(unclear)}). 원문을 열어 "CC BY-SA 4.0"처럼 종류와 판까지 적고, 찾지 못하면 답변의 확인 필요에 적어 주세요')
        if lost:
            notes.append(f'{where}: 그림 출처에 주소가 없습니다 ({" / ".join(lost)}). 그림이 있는 쪽의 주소를 " · https://…"로 뒤에 이어 적어 주세요')
    return notes


def _check_order(item: dict, where: str) -> None:
    """order는 선지를 놓을 순서("②①③④⑤", 지금 번호로). 모든 번호가 한 번씩 있어야 한다."""
    if item.get("order") is None:
        return
    choices = item.get("choices")
    marks = CIRCLED[:len(choices)] if isinstance(choices, list) else ""
    if not isinstance(item["order"], str) or sorted(item["order"]) != sorted(marks):
        raise FillError(f"{where}: order에는 선지를 놓을 순서를 지금 번호로 모두 한 번씩 적습니다(예: \"②①③④⑤\"). 옮길 것이 없으면 지우세요")


def _check_order_by(item: dict, where: str) -> None:
    """선지 순서 기준을 정할 수 있는지, AI가 적은 order_by·targets·steps·order가 글자와 맞는지 본다 (바147, fill_exam_key.py)."""
    try:
        basis = basis_of(item)
    except BasisError as error:
        raise FillError(f"{where}: {error}") from None
    problem = order_problem(item, basis)
    if problem:
        raise FillError(f"{where}: {problem}")


def _check_facts(item: dict, where: str) -> None:
    """facts는 자료를 만든 수를 적어 두는 칸이다. 문제지에 찍히지 않고 검산(make_exam.py --verify)만 읽는다."""
    if "asks" in item and item["asks"] not in SIDES:
        raise FillError(f'{where}: asks는 고르는 쪽을 "맞음"이나 "틀림"으로 적음 (<보기> 조합 문항의 문두만으로 알 수 없을 때만)')
    facts = item.get("facts")
    if "facts" in item and (not isinstance(facts, dict) or not facts):
        raise FillError(f'{where}: facts는 {{"이름": 값}} 꼴이어야 함. 적을 것이 없으면 지워 주세요')
    if again := sorted({"graph", "table"} & set(facts or {})):
        raise FillError(f"{where}: facts에 {', '.join(again)}의 값을 다시 적지 않습니다. 검산이 문항의 {', '.join(again)} 칸을 그대로 읽습니다")


def _check_common(item: dict, where: str) -> None:
    if not is_text(item.get("stem")) or not str(item.get("stem")).strip():
        raise FillError(f"{where}: stem에 문제 글을 적어 주세요")
    if "points" in item and (not is_text(item["points"]) or not re.fullmatch(r"\d+(\.\d+)?", str(item["points"]))):
        raise FillError(f"{where}: points는 3 또는 3.2 같은 수여야 함")
    kept = item.get("keep_order")        # true를 받으니 AI가 모든 문항에 켜서 순서를 맞추지 못했다 (호환 시험 문제 19, 2026-12-15)
    if kept is not None and kept is not False and not (isinstance(kept, str) and kept.strip()):
        raise FillError(f"{where}: keep_order를 지워 주세요. 교사가 선지 순서를 직접 정해 준 문항에만 쓰고, 그때는 true 대신 교사가 한 말을 글로 적습니다")
    _check_order(item, where)
    _check_facts(item, where)
    if "box" in item and not (is_text(item["box"]) or isinstance(item["box"], list)):
        raise FillError(f"{where}: box는 글이나 글 목록이어야 함")
    if "box" in item and isinstance(item["box"], list):
        _texts(item["box"], where, "box")
    if "bogi" in item:
        _texts(item["bogi"], where, "bogi")
    if "dialogue" in item:
        _check_dialogue(item["dialogue"], where)
    if "dialogue_layout" in item and ("dialogue" not in item or item["dialogue_layout"] not in DIALOGUE_LAYOUTS):
        raise FillError(f'{where}: dialogue_layout은 dialogue와 함께 "row"(머리 위 말풍선)나 "column"(옆 말풍선)으로 적어 주세요')
    if "picture" in item:
        _check_pictures(item["picture"], where)
    if "graph" in item:
        check_graph(item["graph"], where)
    if "figure" in item:
        check_figure(item["figure"], where)
    if "panel" in item:
        check_panel(item["panel"], where, _check_pictures, _check_table)
    if "scene" in item:
        check_scene(item["scene"], where, _check_pictures, _check_table, _check_dialogue)
    if "table" in item:
        _check_table(item["table"], where)
    if "layout" in item and not (isinstance(item["layout"], str) and LAYOUT.fullmatch(item["layout"].strip())):
        raise FillError(f'{where}: layout은 선지 표의 행x칸이어야 함 (예: "5x1", "2x3", "1x5")')


def _check_dialogue(value: object, where: str) -> None:
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_SPEAKERS:
        raise FillError(f"{where}: dialogue는 1~{MAX_SPEAKERS}명의 목록이어야 함")
    for person in value:
        if not isinstance(person, dict) or set(person) - SPEAKER_KEYS:
            raise FillError(f'{where}: dialogue의 사람은 {{"who", "text", "figure"}} 꼴이어야 함')
        if not is_text(person.get("who")) or not str(person["who"]).strip():
            raise FillError(f"{where}: dialogue의 who에 갑, 교사처럼 이름을 적어 주세요")
        if not is_text(person.get("text")) or not str(person["text"]).strip():
            raise FillError(f"{where}: dialogue의 text에 말풍선 글을 적어 주세요")
        if "figure" in person and not (isinstance(person["figure"], str) and person["figure"].strip()):
            raise FillError(f"{where}: dialogue의 figure는 boyA_talk 같은 인물 이름이나 그림 파일 경로여야 함")


def _check_pictures(value: object, where: str) -> None:
    """picture는 그림 하나나 한 줄에 나란히 놓을 그림 둘의 목록이다."""
    if not isinstance(value, list):
        _check_picture(value, where)
        return
    if not 1 <= len(value) <= 2:
        raise FillError(f"{where}: picture 목록은 그림 한두 장이어야 함 (한 줄에 나란히 놓는 것은 두 장까지)")
    for one in value:
        _check_picture(one, where)


def _check_table(value: object, where: str) -> None:
    guide = '{"head": ["구분", "값"], "rows": [["가", "1"]], "caption": "<표> 설명", "widths": [2, 1]} 꼴이어야 함'
    if not isinstance(value, dict) or set(value) - TABLE_KEYS or not {"head", "rows"} <= set(value):
        raise FillError(f"{where}: table은 {guide}")
    head = _texts(value["head"], where, "table의 head")
    rows = value["rows"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_TABLE_ROWS:
        raise FillError(f"{where}: table의 rows는 1~{MAX_TABLE_ROWS}개 행의 목록이어야 함")
    if not 1 <= len(head) <= MAX_TABLE_COLS:
        raise FillError(f"{where}: table은 1~{MAX_TABLE_COLS}칸까지 만들 수 있음")
    for row in rows:
        if len(_texts(row, where, "table의 rows의 행")) != len(head):
            raise FillError(f"{where}: table의 행마다 칸 수가 head와 같아야 함 ({len(head)}칸)")
    if "caption" in value and (not is_text(value["caption"]) or not str(value["caption"]).strip()):
        raise FillError(f"{where}: table의 caption은 글이어야 함")
    _check_table_layout(value, len(head), where)


def _check_table_layout(value: dict, count: int, where: str) -> None:
    widths = value.get("widths")
    if widths is not None and (not isinstance(widths, list) or len(widths) != count or not all(
            isinstance(w, (int, float)) and not isinstance(w, bool) and w > 0 for w in widths)):
        raise FillError(f"{where}: table의 widths는 칸 수({count}개)와 같은 양수 목록이어야 함 (예: [2, 1, 1])")
    align = value.get("align")
    if align is not None and (not isinstance(align, list) or len(align) != count
                              or any(a not in ("left", "center", "right") for a in align)):
        raise FillError(f'{where}: table의 align은 칸 수({count}개)와 같은 "left", "center", "right" 목록이어야 함')


def _check_picture(value: object, where: str) -> None:
    spec = {"file": value} if isinstance(value, str) else value
    if not isinstance(spec, dict) or set(spec) - PICTURE_KEYS or not isinstance(spec.get("file"), str):
        raise FillError(f'{where}: picture는 "그림.png"나 {{"file", "width_mm", "caption", "credit"}} 꼴이어야 함')
    width = spec.get("width_mm")
    if width is not None and (isinstance(width, bool) or not isinstance(width, (int, float)) or not 5 <= width <= 180):
        raise FillError(f"{where}: picture의 width_mm는 5~180 사이의 수여야 함")
    if "caption" in spec and not is_text(spec["caption"]):
        raise FillError(f"{where}: picture의 caption은 글이어야 함")
    if "credit" in spec and not (isinstance(spec["credit"], str) and spec["credit"].strip()):
        raise FillError(f'{where}: picture의 credit에는 "사진: 만든 이 · 사용권 · 출처"처럼 글을 적어 주세요. 모르면 지우고 답변의 확인 필요에 적습니다')


def _check_grid(item: dict, where: str) -> None:
    head = _texts(item.get("head"), where, "head")
    rows = item.get("rows")
    if not isinstance(rows, list) or not rows:
        raise FillError(f"{where}: rows에 선지 행을 적어 주세요")
    for row in rows:
        if len(_texts(row, where, "rows의 행")) != len(head):
            raise FillError(f"{where}: rows의 행마다 칸 수가 head와 같아야 함 ({len(head)}칸)")
    _check_answer(item, len(rows), where)
    _check_verdicts(item, [" - ".join(map(str, row)) for row in rows], where)


def _check_passage(item: dict, where: str) -> None:
    if not is_count(item.get("count")):
        raise FillError(f"{where}: count에 이 지문으로 푸는 문항 수를 적어 주세요")
    if not is_text(item.get("lead")):
        raise FillError(f"{where}: lead에 '다음 글을 읽고 물음에 답하시오.' 같은 글을 적어 주세요")
    parts = item.get("paragraphs")
    if not isinstance(parts, list) or not parts:
        raise FillError(f"{where}: paragraphs에 지문을 적어 주세요")
    for part in parts:
        text = part.get("text") if isinstance(part, dict) else part
        if not is_text(text) or (isinstance(part, dict) and set(part) - {"label", "text"}):
            raise FillError(f'{where}: paragraphs의 항목은 글이나 {{"label", "text"}} 꼴이어야 함')


def _check_item(item: object, where: str) -> None:
    if not isinstance(item, dict):
        raise FillError(f"{where}: 항목은 {{...}} 꼴이어야 함")
    kind = item.get("type")
    if kind not in ITEM_KEYS:
        raise FillError(f"{where}: type은 {', '.join(ITEM_KEYS)} 가운데 하나여야 함")
    if "image" in item or (kind in (WRITTEN, PASSAGE) and {"picture", "graph", "figure", "panel", "dialogue", "scene", "table"} & set(item)):
        raise FillError(f"{where}: {PICTURE_GUIDE}")
    extra = set(item) - ITEM_KEYS[kind]
    if extra:
        raise FillError(unknown_keys(f"{where}: ", extra, ITEM_KEYS[kind]))
    if kind == PASSAGE:
        _check_passage(item, where)
        return
    _check_common(item, where)
    if kind == GRID_TABLE:
        _check_grid(item, where)
    elif kind in CHOICE_KINDS:
        choices = _texts(item.get("choices"), where, "choices")
        _check_answer(item, len(choices), where)
        _check_verdicts(item, choices, where)
        check_key_statements(item, choices, where)
        check_variables(item, where)
        _check_order_by(item, where)


def _numbered(items: list[dict]) -> list[tuple[str, dict]]:
    """(문항 이름, 지시) 목록. 오류 문장에 쓸 이름이다."""
    named = []
    count = 0
    for index, item in enumerate(items, start=1):
        is_item = isinstance(item, dict) and item.get("type") != PASSAGE
        count += is_item
        named.append((f"문항 {count}" if is_item else f"{index}번째 지문", item))
    return named


def _validate(spec: object) -> tuple[list[dict], list[tuple[str, dict]]]:
    if not isinstance(spec, dict):
        raise FillError('지시는 {"items": [...]} 꼴이어야 함')
    extra = set(spec) - SPEC_KEYS
    if extra:
        raise FillError(unknown_keys("", extra, SPEC_KEYS))
    check_judged(spec.get("judged"))
    items = spec.get("items")
    if not isinstance(items, list) or not any(isinstance(i, dict) and i.get("type") != PASSAGE for i in items):
        raise FillError('지시에 "items" 문항 목록이 없음')
    fills = validate_spec({"fills": spec["fills"]}) if spec.get("fills") else []
    named = _numbered(items)
    failures = []
    for where, item in named:
        try:
            _check_item(item, where)
        except FillError as error:
            failures.append(str(error))
    if failures:
        raise FillError("\n".join(failures))
    return fills, named
