"""원안지 머리·꼬리 점검: 적힌 문항 수·점수가 지시와 맞는지, 양식의 자리 표시(○○고등학교, 000, 제0학년)가 남았는지.

fill_exam.py가 부른다. 표준 라이브러리만 쓴다. 알리기만 하고 고치지 않는다.
"""

from __future__ import annotations

import re
from dataclasses import replace

from fill_exam_parse import WRITTEN

KINDED = re.compile(r"(선택형|서답형|서술형|단답형|논술형|서[·./]?\s?논술형)\s*\(?\s*(\d+)\s*문항(?:\s*[,(]?\s*(\d+(?:\.\d+)?)\s*점)?")
COUNT = re.compile(r"(\d+)\s*문항")
TOTAL = re.compile(r"\((\d+(?:\.\d+)?)\s*점\)")
CHOICE = "선택형"
# 양식이 비워 둔 자리. ○○중학교처럼 학교급만 맞춘 이름은 남겨도 된다 (exam-file-making.md 머리와 꼬리)
PLACEHOLDERS = (re.compile(r"00\s*(?:초등|중|고등)학교"), re.compile(r"0학기|제0회|제0학년"), re.compile(r"00월 00일|\(0\)(?= *\d*교시)"),
                re.compile(r"<000>|^\s*0{2,3}\s*$"))
TEACHER_CELL = re.compile(r"\(인\)|출제 교사|인쇄\s*매수|선행 출제|결재")      # 교사가 쓰는 칸
PAGE_SLOT = re.compile(r"전체\s*\(?0\)?\s*쪽\s*(?:가운데|중)\s*\(?0\)?\s*쪽?")      # fill_page_numbers가 자동 쪽 번호로 바꾸는 자리
MEANINGS = {"(0)": "요일"}                                              # 무엇을 적는 자리인지 글만으로 모르는 것
TERM_VALUE = re.compile(r"(?<!\d)[1-9]학기|제[1-9]\d?회")
FORM_SAMPLES = (re.compile(r"35\*11=385\s*매"), re.compile(r"(?<!\d)3교시"))     # 양식에 적혀 있던 예시
WORD = re.compile(r"[가-힣]{2,}")
GRADE = re.compile(r"(?<!\d)([1-6])\s?학년(?!도)")
EMPTY_COPIES = re.compile(r"(?:매수\s*[:：]?|^)\s*매$")
DOUBLE_NAME = re.compile(r"(?:형성|단원|수행)평가\s*정기시험|정기시험\s*(?:형성|단원|수행)평가")
DATE_VALUE = re.compile(r"(?<!\d)(?!00)\d{1,2}월\s*\d{1,2}일")
HIGH_SCHOOL_BLANK = re.compile(r"(?:○○|00|OO)\s*고등학교")
HIGH_LEVEL = re.compile(r"고등학교|고등학생|(?<![가-힣])고\s?[1-3](?!\d)")
OTHER_LEVEL = (("중학교", re.compile(r"중학교|중학생|(?<![가-힣])중\s?[1-3](?!\d)")), ("초등학교", re.compile(r"초등학교|초등학생|(?<![가-힣])초\s?[1-6](?!\d)")))


def without_page_slots(paragraphs: tuple, fills: list[dict]) -> tuple:
    """꼬리말 쪽 번호 자리의 글자를 뺀 문단들. 요일 "(0)"을 모두 바꾸는 지시가 쪽 번호까지 바꾸지 않게 한다.
    지시가 쪽 번호 글("…쪽")을 콕 집어 고치면 그대로 둔다."""
    if any("쪽" in str(fill.get("find", "")) for fill in fills):
        return paragraphs
    kept = []
    for paragraph in paragraphs:
        slot = PAGE_SLOT.search(paragraph.text)
        kept.append(replace(paragraph, chars=paragraph.chars[:slot.start()] + paragraph.chars[slot.end():]) if slot else paragraph)
    return tuple(kept)


def _left_label(fill: dict, tables: tuple) -> str:
    """fills가 채우는 칸의 왼쪽 이름표(빈칸 없이). fills의 행·칸은 1부터, 양식의 칸은 0부터 센다."""
    table = next((one for one in tables if one.number == fill.get("table")), None)
    row, col = fill.get("row"), fill.get("col")
    if table is None or not isinstance(row, int) or not isinstance(col, int):
        return ""
    left = [cell for cell in table.cells if cell.row == row - 1 and cell.col < col - 1]
    return re.sub(r"\s", "", max(left, key=lambda cell: cell.col).text) if left else ""


def head_fills(texts: list[str], fills: list[dict], tables: tuple = ()) -> list[dict]:
    """남은 ○○고등학교·제0학년·<000> 자리를 이미 적힌 학교급·학년·과목으로 채우는 fills 지시. 값이 하나로 분명할 때만 만든다."""
    found = school_level_fills(texts)
    grades = {grade for text in texts for grade in GRADE.findall(text)}
    if len(grades) == 1 and any("제0학년" in text for text in texts):
        found.append({"find": "제0학년", "replace": f"제{grades.pop()}학년", "all": True})
    subjects = {str(fill.get("text", "")).strip() for fill in fills if "과목" in _left_label(fill, tables)}
    subject = subjects.pop() if len(subjects) == 1 else ""
    if WORD.fullmatch(subject) and any("<000>" in text for text in texts):
        found.append({"find": "<000>", "replace": f"<{subject}>", "all": True})
    return found


def odd_value_notes(fills: list[dict], texts: list[str], tables: tuple = ()) -> list[str]:
    """잘못 채운 머리: 코드번호 칸의 낱말, 수가 빠진 인쇄매수, 겹친 시험 이름 (Codex 호환 시험 5차, 2026-12-15)."""
    notes = []
    for fill in fills:
        value = str(fill.get("replace", fill.get("text", ""))).strip()
        if "코드" in _left_label(fill, tables) and WORD.search(value):
            notes.append(f"코드번호 칸에 적은 값이 번호가 아닙니다: '{value}'. 교사가 알려 준 번호가 아니면 ○○로 바꿔 주세요")
        if EMPTY_COPIES.search(value):
            notes.append("인쇄매수에 수가 없습니다. 모르면 ○매로 적고 교사에게 알려 주세요")
    doubled = next((found.group(0) for text in texts if (found := DOUBLE_NAME.search(text))), None)
    if doubled:
        notes.append(f"시험 이름이 겹쳤습니다: '{doubled}'. '정기시험'까지 함께 바꿔 하나만 남겨 주세요")
    return notes


def given_value_notes(fills: list[dict]) -> list[str]:
    """fills로 적은 시험 날짜·요일·숫자뿐인 칸(코드번호 등)을 보여 주고, 교사가 준 값인지 되묻는다."""
    found = []
    for fill in fills:
        value = str(fill.get("replace", fill.get("text", ""))).strip()
        found += DATE_VALUE.findall(value)
        if str(fill.get("find", "")).strip() == "(0)" and re.fullmatch(r"\(?[월화수목금토일]\)?", value):
            found.append(value)
        found += TERM_VALUE.findall(value)
        if "table" in fill and re.fullmatch(r"0*[1-9]\d{0,3}|\[[^\]]*\d[^\]]*\]", value):
            found.append(f"표 {fill['table']} 행 {fill.get('row')} 칸 {fill.get('col')}의 '{value}'")
    if not found:
        return []
    return [f"머리에 적은 값을 확인하세요: {', '.join(dict.fromkeys(found))}. 교사가 알려 준 값이 아니면 지어내지 말고 "
            "○(○학기, ○월 ○일 (○), 코드번호 ○○)로 바꿔 다시 만든 뒤 교사에게 물어보세요"]


def sample_notes(texts: list[str], fills: list[dict]) -> list[str]:
    """양식에 적혀 있던 예시 값이 그대로면, 고치지 않되 교사에게 알리게 한다."""
    given = " ".join(str(fill.get("replace", fill.get("text", ""))) for fill in fills)
    left = [found.group(0) for pattern in FORM_SAMPLES for text in texts if (found := pattern.search(text)) and found.group(0) not in given]
    if not left:
        return []
    return [f"양식의 예시 값이 그대로 있습니다: {', '.join(dict.fromkeys(left))}. 답변의 확인 필요 목록에 적어 교사가 고치게 하세요"]


def _written(kind: str) -> bool:
    return kind != CHOICE


def _kind_notes(found: list[tuple[str, str, str]], items: list[dict]) -> list[str]:
    """한 문단에 '선택형 3문항(6점), 서술형 1문항(4점)'처럼 나눠 적은 것을 종류별 수와 점수로 견준다."""
    notes, everything = [], round(sum(float(item.get("points", 0)) for item in items), 1)
    scored = all("points" in item for item in items)
    for written in (False, True):
        parts = [part for part in found if _written(part[0]) == written]
        if not parts:
            continue
        mine = [item for item in items if (item["type"] == WRITTEN) == written]
        label = "·".join(dict.fromkeys(part[0] for part in parts))
        count = sum(int(part[1]) for part in parts)
        if count != len(mine):
            notes.append(f"머리에 적힌 {label} {count}문항이 지시의 문항 수 {len(mine)}개와 다릅니다. fills로 고치거나 확인해 주세요")
        points = [float(part[2]) for part in parts if part[2]]
        total = round(sum(float(item.get("points", 0)) for item in mine), 1)
        # 점수는 그 종류의 합이거나, 끝에 한 번 적은 전체 합('서답형 1문항(100점)')이다
        if scored and points and round(sum(points), 1) not in (total, everything):
            notes.append(f"머리에 적힌 {label} {sum(points):g}점이 지시의 배점 합계 {total:g}점과 다릅니다. 확인해 주세요")
    return notes


def count_notes(texts: list[str], items: list[dict]) -> list[str]:
    """머리 문단들에 적힌 문항 수와 점수가 지시(공통 지문을 뺀 문항)와 다르면 알린다."""
    notes: list[str] = []
    scored = all("points" in item for item in items)
    total = round(sum(float(item.get("points", 0)) for item in items), 1)
    for text in texts:
        notes += _kind_notes(KINDED.findall(text), items)
        rest = KINDED.sub(" ", text)
        notes += [f"머리에 적힌 {found}문항이 지시의 문항 수 {len(items)}개와 다릅니다. fills로 고치거나 확인해 주세요"
                  for found in COUNT.findall(rest) if int(found) != len(items)]
        notes += [f"머리에 적힌 {found}점이 지시의 배점 합계 {total:g}점과 다릅니다. 확인해 주세요"
                  for found in TOTAL.findall(rest) if scored and float(found) != total]
    return list(dict.fromkeys(notes))


def _school(texts: list[str]) -> tuple[str | None, str | None, bool]:
    """(남은 고등학교 자리 표시, 머리·꼬리에 적힌 다른 학교급, 고등학교라는 말이 따로 있는지)."""
    blank = next((found.group(0) for text in texts if (found := HIGH_SCHOOL_BLANK.search(text))), None)
    others = " ".join(HIGH_SCHOOL_BLANK.sub(" ", text) for text in texts)
    levels = [name for name, pattern in OTHER_LEVEL if pattern.search(others)]
    return blank, levels[0] if len(levels) == 1 else None, bool(HIGH_LEVEL.search(others))


def school_level_fills(texts: list[str]) -> list[dict]:
    """머리·꼬리의 학교급이 하나로 분명할 때, 남은 자리 표시(00고등학교, ○○고등학교)를 ○○중학교처럼 바꾸는 fills 지시."""
    texts = [text for text in texts if not TEACHER_CELL.search(text)]
    _, level, high = _school(texts)
    if not level or high:
        return []
    blanks = dict.fromkeys(found for text in texts for found in HIGH_SCHOOL_BLANK.findall(text))
    return [{"find": blank, "replace": f"○○{level}", "all": True} for blank in blanks]


def placeholder_notes(texts: list[str]) -> list[str]:
    """채운 뒤에도 남은 자리 표시와, 다른 학교급 이름을 알린다. 교사가 쓰는 칸은 보지 않는다."""
    texts = [text for text in texts if not TEACHER_CELL.search(text)]
    notes = []
    blank, level, _ = _school(texts)
    if blank and level:
        notes.append(f"학교급이 다릅니다: 머리·꼬리말에 {level}가 있는데 '{blank}'가 남았습니다. fills로 학교 이름이나 '○○{level}'로 바꿔 주세요")
    left = list(dict.fromkeys(found.group(0).strip() for text in texts for pattern in PLACEHOLDERS for found in pattern.finditer(text)))
    left = [word for word in left if not (blank and level and word == blank)]
    if left:
        notes.append(f"양식의 자리 표시가 남았습니다: {', '.join(f'{word}({MEANINGS[word]})' if word in MEANINGS else word for word in left)}. "
                     "교사가 알려 준 값만 fills로 채우고, 모르는 날짜·요일·코드번호는 지어내지 말고 ○로 바꾼 뒤 교사에게 알려 주세요")
    return notes
