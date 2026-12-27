"""승인된 질문 문구에서 남은 항목만 골라 번호를 매긴다 (answer_build.py가 부름). 표준 라이브러리만 쓴다.

질문 칸의 줄: `2`(문구 그대로), `2: 남길 항목`(글은 answer_items.py가 원본에서 다시 씀. 이미 올린 파일은 `교과서 받음`), `범위`(교과서 쪽 범위), `더: 질문`(아래 FREE에 있는 답변만).
학년도 질문은 `== 학년도 ==` 칸이 "묻기"이면 도구가 1번으로 넣는다. 문항과 수행평가는 `== 용도 ==` 칸을 보고 보안, 비율, 양식 요청을 붙인다.
make_answer.py의 --ask 명령은 ask_sections()가 같은 칸으로 바꾼다. 글 파일과 명령이 한 길을 지난다.
"""

from __future__ import annotations

import datetime
import re
from dataclasses import replace

from answer_items import AFTER_PAREN, COUNT_WORDS, MATERIAL, PAREN, RECEIVED, TYPE_LABEL, Line, MAYBE, PAGES, asked_words, file_names, fixed_form, has_mark, label_of, match_file, read_line, rebuild, received_form, respaced, same_words, shape_of, type_forms, type_item, type_line, types_of, understood, whole_item, without_label, asked_part, whole_form
from answer_notes import FORM, NOTES, Note, say
from answer_said import SAID, item_name, named_unit, resolve_type, said_types
from answer_said import (LEFT_TO_AI, PAGE_RANGE, READING, SENT, TODAY_SAID, TOLD, UNDECIDED, UNIT_ITEMS, _ITEM_HINT, _POLITE, _all_plain, _book_sent,
                        _has_unit, _is_plain, _parts, _unsaid)          # 막지 않고 알리는 두 검사(unsure_range, unsure_first)가 쓴다
from answer_parts import ITEMS, SURE_TYPES, PART_HINT as _PART_HINT, WHOLE, covered, notes_of, one_exam_date, told_items, settled_parts
from answer_rules import LEVEL_TOLD, asks_level, level_item, level_table, told_problem
from answer_rules import ASK, RESULT, added_words, bare, cut_word, is_shortened, words
from answer_sources import ASK_TEXT, PLAN_FORM, RATIO, SECURITY, YEAR_ASK_MONTHS, Source

# 승인 문구에 없는 질문을 받는 곳: (스킬, 결과 답변인가) -> (개수, 쓰는 때)
FREE = {("unit-design", False): (1, "받은 차시가 한 학기 기준에 맞는지 물을 때"),
        ("assessment-items", True): (3, "초안의 구성에서 바꿀 값을 물을 때")}
# 용도 칸: 스킬 -> (쓸 수 있는 용도, 쉼표 뒤에 더하는 말). 앞의 것은 안내가 붙는 용도다
EXAM_ITEM = ("course-plan", 4)          # 정기시험 날짜와 범위
EXAM, PLAN, UNKNOWN, RATIO_TOLD, SECURITY_TOLD, FORM_GIVEN = "정기시험", "평가계획", "모름", "비율 말함", "보안 안내함", "양식 받음"
USES = {"assessment-items": ((EXAM, "형성평가", "단원평가", UNKNOWN), (RATIO_TOLD, LEVEL_TOLD, SECURITY_TOLD)), "rubric": ((PLAN, "채점기준표"), (FORM_GIVEN,))}
USE_WORDS = re.compile(r"용도\([^)]*\), ")          # 용도를 알면 1번에서 뺀다
USE_NAME = "용도"
IF_EXAM = f"{EXAM}이면 "
NUMBER_RANGE = re.compile(r"(^|[,;]\s*|(?<=\d)\s+)(\d)\s*[~\-–∼〜]\s*(\d)(?=\s*(?:[,;]|$|\s\d))")     # "1~3", "2,4~7", "1: 맡은 학급, 2~7"의 2~7
ITEM_START = re.compile(r"(?:(?:^|[,;])\s*(?=(?:\d{1,2}|범위)\s*(?:[:：,;]|$))|\s(?=\d{1,2}\s*[:：]))(\d{1,2}|범위)\s*")
SHORTENED = re.compile(r"(?:^|[\s,;])(\d{1,2})\s*[:：]")      # 줄인 글이 붙은 번호
EMPTY = '""'                                        # --ask ""
COMPOSITION, COMPOSITION_WORDS = "문항 구성", re.compile(r"문항|선택형|서답형|서술형")
CHANGE_TITLE = "**바꿀 값이 있으면 알려 주세요**"
PICK_STANDARD = "아래 성취기준 후보 중 이번 차시에 쓸 것"
IF_ANY = "있으면 알려 주세요"
ASK_YEAR, TOLD_YEAR, DEFAULT_YEAR = "묻기", "교사가 말함: …", "기본값"
ASKS_IN_RESULT = ("assessment-items", "rubric")           # 초안을 먼저 낸 뒤 남은 값을 묻는 스킬
LINE = re.compile(r"^(?:-\s*)?(\d{1,6}|더|범위)(?:\.?\s*[:：]\s*|\.\s+|\.?$)(.*)$")      # "1: 차시", "1. 차시", "1"
CREDIT = re.compile(r"\s*\(예: [^()]{2,30}(?:은|는) (\d)학점이라 한 학기 (\d+)차시입니다\)")
CODE = re.compile(r"\[\d{1,2}[^\[\]\s]{1,8}\d{2}-\d{2}\]")
CODES_ONLY = re.compile(rf"{CODE.pattern}(?:\s*,\s*{CODE.pattern})*")
NOTE = re.compile(r"^(적용|까닭):\s*(.+)$")
STANDARD_SKILLS = ("lesson-plan", "unit-design")
REASON_SKILLS = ("unit-design",)                # 지도안은 고른 이유를 쓰지 않기로 정해져 있다 (lesson-plan/SKILL.md 3절)
WEEKS = 16                                      # 한 학기 차시 = 학점 × 16 (references/time-credit-standards.md 4절)


def _is_range(value: str, start: re.Match, items: tuple[str, ...]) -> bool:
    """교과서 쪽 범위를 뜻하는 "범위"인가. 줄인 글 뒤에 이어 적은 것은 교과서를 받았다고 적었을 때만이다.

    "1: 단원, 범위"는 단원의 범위일 수 있다. 짐작하면 묻지 않은 교과서 질문이 나가고 교과서 안내가 빠진다."""
    before = value[:start.start()]
    numbers = [int(number) for number in SHORTENED.findall(before)]
    in_item = bool(numbers) and 1 <= numbers[-1] <= len(items) and "범위" in items[numbers[-1] - 1]
    return not numbers or not in_item and bool(re.search(r"교과서[^,]*받|\d\s*$", before))


def _spread(match: re.Match) -> str:
    """"4~7" -> "4,5,6,7". 거꾸로 적은 것은 그대로 두어 알린다."""
    first, last = int(match[2]), int(match[3])
    return match[1] + ",".join(map(str, range(first, last + 1))) if first <= last else match.group()


def _plain_numbers(value: str) -> str:
    """"2번, 3번", "2번부터 7번까지", "2와 3"처럼 적은 번호를 "2,3", "2~7"로 바꾼 글."""
    value = re.sub(r"(?<!\d)(\d)\s*번?\s*부터\s*(\d)\s*번?\s*까지", r"\1~\2", value)
    value = re.sub(r"(?<!\d)(\d)\s*번(?=\s*(?:$|[,;:：~\-–∼〜·]|및|과\s|와\s|\d\s*번?))", r"\1", value)
    while (joined := re.sub(r"((?:^|[,;]\s*)\d)\s*(?:·|및|과|와|그리고)\s*(?=\d\s*(?:$|[,;:：~\-–∼〜·]|및|과|와))", r"\1,", value)) != value:
        value = joined
    return value


def _last_numbers(value: str, items: tuple[str, ...]) -> str:
    """"1: 학기, 맡은 학급 2~7", "1: 과제 / 2 / 3"처럼 줄인 글 끝에 쉼표 없이 붙은 번호를 쉼표로 가른 글.

    앞의 번호보다 크고 차례대로 커지는 것만 번호로 본다."""
    match = re.search(r"(?<=[가-힣)A-Za-z])(?:\s+|\s*[/.]\s+)(\d(?:\s*(?:,|~|-|\s/\s|\s)\s*\d)*)\s*$", value)
    before = [int(number) for number in SHORTENED.findall(value[:match.start()])] if match else []
    if not before:
        return value
    tail = NUMBER_RANGE.sub(_spread, re.sub(r"\s*(?:/|,)\s*|(?<=\d)\s+(?=\d)", ",", match[1]))
    numbers = [int(number) for number in re.findall(r"\d", tail)]
    rising = all(first < second for first, second in zip([before[-1], *numbers], numbers))
    return f"{value[:match.start()]}, {tail}" if rising and numbers[-1] <= len(items) else value


def question_lines(sections: dict[str, str]) -> list[str]:
    """질문 칸의 줄들. 이어진 빈칸은 하나로 줄인다 (빈칸 수천 개에서 느려졌다)."""
    return [" ".join(line.split()) for line in sections.get("질문", "").splitlines() if line.strip()]


WIDE_MARKS = str.maketrans({"，": ",", "、": ",", "；": ";", "～": "~"})          # 전각 쉼표 "1：단원·차시，2，3"


def ask_lines(values: list[str], items: tuple[str, ...] = ()) -> list[str]:
    """--ask의 값들 -> 질문 칸의 줄. "2,3", "1: 단원·차시", "1: 단원·차시, 2, 3"을 모두 받는다.

    읽지 못한 값은 버리지 않고 그대로 넘겨 고칠 곳으로 알린다."""
    lines = []
    for value in values:
        value = re.sub(r"(?<=\d)\s*：\s*", ": ", re.sub(r"[^\S\n]+", " ", value.translate(WIDE_MARKS)).strip()) or EMPTY
        value = _last_numbers(NUMBER_RANGE.sub(_spread, _plain_numbers(value)), items)
        value = re.sub(r"(?<=\d)\s+(?=\d)", ",", value) if re.fullmatch(r"[\d\s,]+", value) else value
        starts = list(ITEM_START.finditer(value))
        starts = [start for start in starts if start[1] != "범위" or _is_range(value, start, items)]
        if not starts or value[:starts[0].start()].strip(" ,"):
            lines.append(value.strip())
            continue
        ends = [start.start() for start in starts[1:]] + [len(value)]
        for start, end in zip(starts, ends):
            lines.append(f"{start[1]}{value[start.end():end].rstrip(' ,;')}")
    return [re.sub(r"""(?<=[:：.])\s*(["'])(.+)\1$""", r" \2", line) for line in lines if line]


def ask_sections(source: Source, ask: list[str], given: dict[str, object]) -> dict[str, str]:
    """한 줄 명령의 값 -> 답변 글 파일과 같은 칸. given은 칸 이름 -> 옵션의 값(글, 여러 줄, 켬)."""
    sections = {"종류": ASK, "자료 요청": ", ".join(ask)} if source.is_record else {"종류": ASK, "질문": "\n".join(ask_lines(ask, source.ask.items))}
    for name, value in given.items():
        text = "\n".join(value) if isinstance(value, list) else "이미 냄" if value is True else str(value)
        sections[name] = ASK_YEAR if name == "학년도" and text == "ask" else text.strip()
    return sections


def use_of(source: Source, sections: dict[str, str]) -> tuple[str, frozenset[str], list[str]]:
    """(용도, 이미 받거나 안내한 것, 문제)."""
    if source.skill not in USES:
        return "", frozenset(), [say("use_skill")] if "용도" in sections else []
    names, more = USES[source.skill]
    use, *told = (part.strip() for part in sections.get("용도", "").split(","))
    if use in names and (not told or use == names[0] and set(told) <= set(more)):
        return use, frozenset(told), []
    return "", frozenset(), [say("use", names=", ".join(names), first=names[0], more=", ".join(more))]


def year_problem(source: Source, sections: dict[str, str], today: datetime.date, kind: str) -> list[str]:
    """11~2월에는 학년도를 어떻게 정했는지 적어야 한다. 짐작으로 정하고 묻지 않은 일이 있다 (전체 평가 3회차 문항 3).

    알림에는 이 종류의 답변에서 실제로 쓸 수 있는 말만 적는다."""
    told = sections.get("학년도", "").strip()
    allowed = [ASK_YEAR] if kind == ASK or source.skill in ASKS_IN_RESULT else []
    allowed += [TOLD_YEAR] + ([DEFAULT_YEAR] if kind == RESULT else [])
    choices = ", ".join(f'"{name}"' for name in allowed)
    if not told:
        return [say("year_choice", choices=choices)] if source.asks_year and today.month in YEAR_ASK_MONTHS else []
    if told == ASK_YEAR and ASK_YEAR in allowed and today.month not in YEAR_ASK_MONTHS:
        return [say("year_off", month=today.month)]
    if told == DEFAULT_YEAR and kind == RESULT and today.month in YEAR_ASK_MONTHS and sections.get("질문", "").strip():
        return [say("year_default_ask")]
    if told == DEFAULT_YEAR and DEFAULT_YEAR in allowed:
        return [] if "학년도" in sections.get("기본값", "") else [say("year_default")]
    fine = told in allowed and told != TOLD_YEAR or re.match(r"교사가 말함:\s*\S", told)
    return [] if fine else [say("year_words", choices=choices)]


def section_hints(source: Source, today: datetime.date) -> list[str]:
    """결과 답변 글에 꼭 있어야 하는데 빠뜨리기 쉬운 칸. 자리 목록과 함께 먼저 보여 되돌아가는 일을 줄인다."""
    hints = []
    if source.asks_year and today.month in YEAR_ASK_MONTHS:
        asks = source.skill in ASKS_IN_RESULT
        choices = ([ASK_YEAR] if asks else []) + [TOLD_YEAR, DEFAULT_YEAR]
        only = f'. 질문 칸이 있으면 "{DEFAULT_YEAR}"은 쓰지 않음' if asks else ""
        hints.append(f'"== 학년도 ==" 칸: {", ".join(choices)} 가운데 하나 ("{DEFAULT_YEAR}"이면 기본값 칸에 "- 학년도: …"도 적음{only})')
    if source.skill in USES:
        names, more = USES[source.skill]
        hints.append('"== 요청 ==" 칸: "== 질문 ==" 칸이 있으면 교사의 요청 문장을 글자 그대로 옮김 (--said로 넘겨도 됨)')
        rest = ", ".join(more)
        hints.append(f'"== 용도 ==" 칸: {", ".join(names)} 가운데 하나 (이미 받았으면 "{names[0]}, {rest}")')
    return ["", "답변 글에 함께 적을 칸:", *hints] if hints else []


def received_files(sections: dict[str, str]) -> frozenset[str]:
    """다른 칸이 알려 주는 받은 자료. 교과서 범위를 물으면 교과서를, hwp 안내를 붙이면 양식을 이미 받은 것이다."""
    asks_range = any(match and match[1] == "범위" for match in map(LINE.match, question_lines(sections)))
    return frozenset((["교과서"] if asks_range else []) + (["양식"] if sections.get("덧붙임", "").strip() else []))


def _files_left_out(source: Source, text: str) -> bool:
    """파일 둘을 묻는 마지막 번호에서 하나만 적어, 적지 않은 것을 받은 것으로 치게 되는가."""
    original = source.ask.items[-1]
    if source.other_items:
        return bool(_other_item(source, text, original, frozenset())[0])
    shape = shape_of(original)
    if not shape or not MATERIAL.search(PAREN.sub("", original)):
        return False
    line = read_line(AFTER_PAREN.sub(r" \1", text), original)
    return bool(line.parts) and not line.unknown and not line.received and len(line.parts) < len(shape.parts[::2])


def claimed_files(source: Source, sections: dict[str, str]) -> dict[int, str]:
    """"받음"이라고 적은 번호 -> 그 말을 뺀 꼴. 0은 교과서 범위, hwp 안내, 양식 받음처럼 번호 밖에서 받았다고 한 것이다."""
    found = {}
    for match in filter(None, map(LINE.match, question_lines(sections))):
        text = match[2] or ""
        pieces = [piece for piece in re.split(r"[,()/;]", AFTER_PAREN.sub(r" \1", text)) if piece.strip()]
        left = [piece.strip() for piece in pieces if not RECEIVED.match(piece.strip())]
        if match[1].isdigit() and len(left) < len(pieces):
            number = int(match[1])
            known = left and 1 <= number <= len(source.ask.items)
            found[number] = fixed_form(number, ", ".join(left), _original(source, number, use_of(source, sections)[0])) if known else match[1]
        elif match[1].isdigit() and text and int(match[1]) == len(source.ask.items) and _files_left_out(source, text):          # "3: 교과서 해당 쪽 PDF"는 양식을 받은 것으로 친다
            found[int(match[1])] = match[1]
    outside = received_files(sections) or FORM_GIVEN in use_of(source, sections)[1]
    return found | ({0: ""} if outside else {})


def _other_item(source: Source, text: str, original: str, received: frozenset[str]) -> tuple[str | None, list[str]]:
    """양식과 교과서를 함께 묻는 마지막 항목: (남은 하나의 문구, 문제). 둘 다 물으면 None, 둘 다 받았으면 빈 글."""
    names = {name: PAREN.sub("", next(text for other, text in source.other_items.items() if other != name)) for name in source.other_items}
    line = read_line(text, original, list(names.values()))
    text = AFTER_PAREN.sub(r" \1", text)
    number, allowed = len(source.ask.items), " ".join([original, *source.other_items.values()])
    fixed = received_form(str(number), [name for name in names if names[name] in line.received])
    problems = [say("ask_received", number=number, what=", ".join(line.unknown), names=", ".join(names), fixed=fixed)] if line.unknown else []
    problems += [say("ask_maybe", number=number, what=name, fixed=number, received=f"{number}: {name} 받음") for name in names if names[name] in line.maybe]
    added = added_words(" ".join(line.parts), allowed)
    problems += [say("ask_words", number=number, original=original, fixed=fixed, what=", ".join(f'"{word}"' for word in added))] if added else []
    cut = cut_word(text, original) if not problems and not line.received else ""
    problems += [say("ask_cut", number=number, word=cut, fixed=fixed, original=original)] if cut else []
    if problems:
        return "", problems
    here = set().union(*map(bare, words(" ".join(line.parts))))
    given = {name for name in names if names[name] in line.received} | received & set(names)
    only = {name: set(words(full)) - set().union(*(words(other) for key, other in names.items() if key != name)) for name, full in names.items()}
    asked = {name for name in names if here & only[name]}
    given |= set(names) - asked if asked and not given else set()
    return ("" if len(given) > 1 else source.other_items[given.pop()] if given else None), []


def _type_of(number: int, plain: str, original: str, sections: dict[str, str]) -> tuple[str, list[str]]:
    item = type_item(plain, original) if is_shortened(plain, original) else ""
    item = item or resolve_type(plain, original, sections)
    told = said_types(sections.get(SAID, ""), original)          # 요청에 말한 유형이 있으면 그것을 적는 꼴로 이끈다 (r51 바137: 번호 전체를 물어 기본값 목록이 나갔다)
    return item, [] if item else [say("ask_type", number=number, fixed=f"{number}: {type_line(told, types_of(original), True)}" if told else str(number), **type_forms(number, original))]


def _without_received(line: Line, original: str) -> Line | None:
    """파일을 달라는 항목에서 받았다고 적은 것을 뺀 줄 ("7: 양식 받음" -> 작년 계획). 물을 것이 없으면 None."""
    shape = shape_of(original)
    names = [PAREN.sub("", name) for name in shape.parts[::2]] if shape else []
    left = [name for name in names if not any(is_shortened(told, name) for told in line.unknown)]
    return replace(line, parts=line.parts or tuple(left), unknown=()) if left or line.parts else None


def _shortened(number: int, plain: str, original: str, given: frozenset[str], asks_range: bool, told: frozenset[str]) -> tuple[str, list[str]]:
    """줄인 글이 남긴 항목을 원본에서 다시 쓴 (글, 문제)."""
    files, line = file_names(original), read_line(plain, original)
    if line.unknown and MATERIAL.search(PAREN.sub("", original)) and not any(added_words(re.sub(r"\s*파일$", "", name), original) for name in line.unknown):
        line = _without_received(line, original)
        if line is None:
            return "", []
    fixed, kept = fixed_form(number, plain, original, told), " ".join(line.parts)
    problems = [say("ask_received", number=number, what=", ".join(line.unknown), names=", ".join(files) or "없음", fixed=fixed)] if line.unknown else []
    owned = [match[1] for match in map(MAYBE.match, line.parts) if match and not files and MATERIAL.search(PAREN.sub("", original)) and not added_words(match[1], original)]
    if owned:          # "7: 양식 있음"
        return "", [say("ask_maybe", number=number, what=", ".join(owned), fixed=str(number), received=f"{number}: {owned[0]} 받음")]
    if line.maybe:
        problems.append(say("ask_maybe", number=number, what=", ".join(line.maybe), fixed=fixed, received=received_form(fixed, [name for name in files if name in line.maybe])))
    parens = " ".join(paren for paren in PAREN.findall(plain) if not has_mark(paren))
    added = [word for word in added_words(f"{without_label(kept, original)} {parens}", original) if not bare(word) & COUNT_WORDS]          # "문항 수", "반 수"의 "수"는 항목의 뜻을 바꾸지 않는다
    sure = understood(plain, original, told) if not problems and (added or rebuild(line, original) is None) else ""
    if sure and _keeps(plain, original, sure, sorted(told)):          # 뜻이 하나뿐인 말은 원본의 말로 바꿔 바로 낸다
        line, added = replace(read_line(sure, original), received=line.received, named=line.named), []
        kept = " ".join(line.parts)
    if added and not shape_of(original) and not problems and len(set(words(kept)) - set(added)) >= len(added) and not cut_word(kept, original):
        return whole_item(original, line.received), []          # 한 가지만 묻는 항목은 조금 달리 적어도 원본 그대로다 ("학생에게 나눠 줄 파일")
    if added:
        what = ", ".join(f'"{word}"' for word in added) + ('. 교과서 쪽 범위는 "범위"를 따로 적음' if asks_range and "범위" in added else "")
        dropped = [name for name in told if fixed != fixed_form(number, plain, original)]
        what += f". 고친 꼴에서 뺀 것: 요청에 이름이 있는 {', '.join(dropped)}" if dropped else ""
        problems.append(say("ask_words", number=number, original=original, fixed=fixed, what=what, dropped=dropped))
    cut = "" if problems else cut_word(kept, original)
    if cut:
        problems.append(say("ask_cut", number=number, word=cut, fixed=fixed, original=original))
    received = line.received | {match_file(name, files) for name in given} - {""}
    lost = [file for file in files if line.named and file not in line.named | received]
    if lost:
        problems.append(say("ask_files", number=number, what=", ".join(lost), fixed=fixed, received=received_form(fixed, lost)))
    item = rebuild(line, original, frozenset(received))
    if item is None and not problems:
        problems.append(say("ask_which", number=number, what=kept, fixed=fixed, original=original))
    return ("" if problems else item or ""), problems


def _original(source: Source, number: int, use: str) -> str:
    """번호의 승인 문구. 용도를 알면 용도를 묻는 말과 "정기시험이면"을 뺀다."""
    original = source.ask.items[number - 1]
    return original if use in ("", UNKNOWN) else USE_WORDS.sub("", original.removeprefix(IF_EXAM))


def _one_item(source: Source, number: int, text: str | None, use: str, sections: dict[str, str], given: frozenset[str] = frozenset()) -> tuple[str, list[str]]:
    """(질문 글, 문제들). 진도계획 정기시험은 교사가 한 시험 날짜만 말했으면 그 날짜를 채우고 남은 것을 묻는다 (r51 바134)."""
    item, problems = _item_of(source, number, text, use, sections, given)
    filled = one_exam_date(sections.get(SAID, "")) if (source.skill, number) == EXAM_ITEM and item and not problems else ""
    return (f"{re.split(r'[(:]', source.ask.items[number - 1])[0].strip()}: {filled}, 범위" if filled else item), problems


def _item_of(source: Source, number: int, text: str | None, use: str, sections: dict[str, str], given: frozenset[str] = frozenset()) -> tuple[str, list[str]]:
    """(질문 글, 문제들). 정기시험인지 모르면 "정기시험이면"을 그대로 둔다. given은 다른 칸에서 안 받은 자료다."""
    told = named_unit(sections.get(SAID, ""))          # 요청에 이름이 있는 항목. "범위"만 적었을 때 뺀다
    if not 1 <= number <= len(source.ask.items):
        return "", [say("ask_number", number=str(number)[:9], last=len(source.ask.items))]
    original = _original(source, number, use)
    if label_of(original) == TYPE_LABEL:
        return _type_of(number, text, original, sections) if text else (original, [])
    if source.other_items and number == len(source.ask.items):
        other, problems = _other_item(source, text or "", original, given)
        return original if other is None else other, problems
    files, text = file_names(original), respaced(text, original) if text else text
    if "양식" in given and not files and MATERIAL.search(PAREN.sub("", original)) and "양식" in original and not text:          # hwp 양식을 이미 올림
        line = _without_received(Line((), frozenset(), ("양식",), frozenset(), False, frozenset()), original)
        return (rebuild(line, original) or "") if line else "", []
    if not text:
        return whole_item(original, frozenset(match_file(name, files) for name in given)), []
    credit = CREDIT.search(text) if source.skill == "unit-design" else None
    if credit and int(credit[1]) * WEEKS != int(credit[2]):
        return "", [say("ask_credit", credit=credit[1], hours=int(credit[1]) * WEEKS)]
    item, problems = _shortened(number, CREDIT.sub("", text) if credit else text, original, given, bool(source.range_question), told)
    return (item + credit.group() if credit and item else item), problems


def _only_for_exam(source: Source, number: int, use: str) -> bool:
    """"정기시험이면 …" 항목인데 정기시험이 아닌가. 묻지 않는다."""
    return use not in ("", UNKNOWN, EXAM) and 1 <= number <= len(source.ask.items) and source.ask.items[number - 1].startswith(IF_EXAM)


TERM_HOURS = re.compile(r"(?:한|(?<!\d)[12])\s?학기(?:(?:(?!단원)[^\d.\n]){0,12}|(?:(?!단원)[^\d.\n]){0,4}\d{1,2}\s?주[^\d.\n]{0,3})(\d{2,3})\s?(?:차시|시간)")
UNIT_HOURS = re.compile(r"(\d{1,3})\s?차시|단원[은는이]?\s?(\d{1,3})\s?시간")
HOURS_SETTLED = re.compile(r"그대로|(?:지난|앞|이전|다른)\s?단원")          # 이미 정했거나 다른 단원의 차시를 말함


def hours_question(said: str) -> str:
    """단원 차시가 한 학기 기준의 절반을 넘을 때 묻는 글 (unit-design SKILL.md 1절, 12-22 전체 평가). 수가 하나씩으로 정해지지 않으면 묻지 않는다."""
    terms = set(TERM_HOURS.findall(said))
    units = {first or second for first, second in UNIT_HOURS.findall(TERM_HOURS.sub(" ", said))}
    if HOURS_SETTLED.search(said) or len(terms) != 1 or len(units) != 1:
        return ""
    term, unit = int(*terms), int(*units)
    if unit * 2 <= term:
        return ""
    over = f"한 학기 기준({term}차시)을 넘습니다" if unit > term else f"한 학기 기준({term}차시)의 절반을 넘습니다"
    return f"말씀하신 단원 차시({unit}차시)가 {over}. 그대로 진행할까요?"


def _items(source: Source, sections: dict[str, str], in_result: bool, use: str) -> tuple[list[str], list[str]]:
    ranges, numbered, free, problems, seen = [], {}, [], [], set()
    given = received_files(sections)
    limit, when = FREE.get((source.skill, in_result), (0, ""))
    for line in question_lines(sections):
        match = LINE.match(line)
        if not match:
            problems.append(say("ask_shape"))
        elif match[1] == "범위":
            ranges = [source.range_question] if source.range_question else []
            problems += [] if ranges else [say("ask_range")]
        elif match[1] == "더":
            free.append(match[2] or "")
            problems += [] if match[2] else [say("ask_free_empty")]
        elif match[1] in seen:
            problems.append(say("ask_twice", number=match[1], fixed=_merged(source, sections, int(match[1]), use)))
        else:
            seen.add(match[1])
            if _only_for_exam(source, int(match[1]), use):
                continue
            item, wrong = _one_item(source, int(match[1]), match[2], use, sections, given)
            numbered[int(match[1])] = item
            problems += wrong
    if len(free) > limit:
        problems.append(say("ask_free_many", rule=f"{limit}개까지만 씀 ({when})" if limit else "이 답변에 쓰지 않음. 지움"))
    if source.skill == "unit-design" and not in_result and not any(re.search(r"절반|넘|그대로", line) for line in free):          # AI가 다른 것을 물어도 이 안내는 빠지지 않는다
        free.append(hours_question(sections.get("요청", "")))
    return [item for item in [*ranges, *(numbered[number] for number in sorted(numbered)), *free] if item], problems          # 늘 원본의 차례


def asked_items(source: Source, sections: dict[str, str], use: str) -> dict[int, str]:
    """답변에 나갈 항목: 원본 번호 -> 글. 줄인 글이 틀렸으면 유형과 분량은 원본, 다른 항목은 빈 글이다 (틀린 곳은 _items가 알린다)."""
    found = [match for match in map(LINE.match, question_lines(sections)) if match and match[1].isdigit()]
    numbers: dict[int, str | None] = {}
    for match in found:          # 같은 번호를 두 번 적었으면 합쳐 읽는다. 번호만 적은 쪽이 있으면 번호 전체다
        number = int(match[1])
        if 1 <= number <= len(source.ask.items):
            numbers[number] = match[2] if number not in numbers else numbers[number] and match[2] and f"{numbers[number]}, {match[2]}"
    originals = {number: source.ask.items[number - 1] for number in numbers if not _only_for_exam(source, number, use)}
    given = received_files(sections)
    return {number: _one_item(source, number, numbers[number], use, sections, given)[0] or (original if label_of(original) == TYPE_LABEL else "") for number, original in originals.items()}


def _candidate_lines(source: Source, body: str) -> tuple[dict[str, list[str]], list[str], list[str]]:
    """후보 칸을 줄마다 읽는다: ({"적용": …, "까닭": …}, 후보 코드, 문제). 후보는 코드만 적은 줄에서만 읽는다.

    칸 전체에서 코드를 모으면 "[…04]~[…06]은 뺐습니다"의 코드가 후보로 들어간다 (main의 확인, 2026-12-17)."""
    notes: dict[str, list[str]] = {"적용": [], "까닭": []}
    codes, problems = [], []
    for line in (re.sub(r"^-\s+", "", line.strip()) for line in body.splitlines() if line.strip()):
        note, first = NOTE.match(line), CODE.match(line)
        if note:
            notes[note[1]].append(note[2].strip())
        elif CODES_ONLY.fullmatch(line):
            codes += CODE.findall(line)
        elif first and words(line[first.end():]) == words(source.standard_sentence(first.group()) or ""):
            codes.append(first.group())
        else:
            problems.append(say("standard_shape", line=f'. 읽지 못한 줄: "{line}"'))
    return notes, list(dict.fromkeys(codes)), problems


def _standards(source: Source, body: str) -> tuple[list[str], list[str], int]:
    """성취기준 후보: 코드만 받고 문장은 고시문 자료에서 읽는다. (글 묶음, 문제, 개수)."""
    if not body:
        return [], [], 0
    if source.skill not in STANDARD_SKILLS:
        return [], [say("standard_skill")], 0
    notes, codes, problems = _candidate_lines(source, body)
    if not codes or len(notes["적용"]) != 1:
        problems = problems or [say("standard_shape", line="")]
    if notes["까닭"] and source.skill not in REASON_SKILLS:
        problems.append(say("standard_reason"))
    sentences = {code: source.standard_sentence(code) for code in dict.fromkeys([*codes, *CODE.findall(" ".join(notes["까닭"]))])}
    lost = [code for code, sentence in sentences.items() if sentence is None]
    problems += [say("standard_code", codes=", ".join(lost))] if lost else []
    if problems:
        return [], problems, 0
    rows = "\n".join(f"- {code} {sentences[code]}" for code in codes)
    return [f"**성취기준 후보** ({notes['적용'][0]})\n{rows}", "\n".join(notes["까닭"]), source.credit_line], [], len(codes)


def _tail(source: Source, told: str, drop: bool) -> tuple[list[str], list[str]]:
    """항목 뒤의 줄. '있으면 알려 주세요' 줄만 줄이거나 뺄 수 있다. 줄인 것은 번호 질문처럼 원본에서 다시 쓴다."""
    lines, problems = [], []
    for line in source.ask.tail:
        if not line.startswith(IF_ANY):
            lines.append(line)
        elif told and told != "없음":
            whole, body = line.removeprefix(IF_ANY).lstrip(": "), " ".join(told.removeprefix(IF_ANY).lstrip(": ").split())
            body = respaced(body, whole)
            item = rebuild(read_line(body, whole), whole) if words(body) and not added_words(body, whole) else None
            lines += [f"{IF_ANY}: {item}"] if item else []
            problems += [] if item else [say("ask_if_any", fixed=whole)]
        elif told != "없음" and not drop:
            lines.append(line)
    if told and told != "없음" and not any(line.startswith(IF_ANY) for line in source.ask.tail):
        problems.append(say("lost_line", name="있으면", line=told))
    return lines, problems


def shown_tail(source: Source, sections: dict[str, str]) -> list[str]:
    """답변에 나갈, 항목 뒤의 줄. 단원 설계는 성취기준 후보를 보이면 "있으면" 줄을 뺀다."""
    return _tail(source, sections.get("있으면", ""), bool(sections.get("성취기준 후보")) and source.skill == "unit-design")[0]


def _under_items(source: Source, use: str, told: frozenset[str], items: list[str]) -> list[str]:
    """문항 구성을 묻는 글 아래에 붙이는 것: 정기시험의 비율 한 줄, 그다음 학교급 예시 표 (exam-composition.md)."""
    original = next((item for item in source.ask.items if item.startswith(COMPOSITION)), "")
    place = next((number for number, item in enumerate(items, 1) if original and is_shortened(item, original) and COMPOSITION_WORDS.search(without_label(item, original) or item)), None)
    ratio = [source.quoted(ASK_TEXT, RATIO)] if use == EXAM and RATIO_TOLD not in told else []
    return ratio + ([f"{place}번은 아래 예시를 참고해 정해 주세요.\n\n{source.level_table}"] if place else [])


def front_notices(source: Source, use: str, told: frozenset[str], asking: bool = True) -> list[str]:
    """책임 안내 바로 아래에 붙이는 것: 정기시험의 보안 안내, 평가계획의 양식 요청.

    보안 안내는 이미 냈다고 적은 때만 뺀다. 첫 질문 뒤에 정기시험임을 알면 책임 안내만 나간 상태다 (검토 3차)."""
    if use == EXAM and SECURITY_TOLD not in told:
        return [source.quoted(ASK_TEXT, SECURITY)]
    return [source.quoted(ASK_TEXT, PLAN_FORM)] if use == PLAN and asking and FORM_GIVEN not in told else []


def _without_form(source: Source, items: list[str], use: str) -> list[str]:
    """평가계획은 양식을 맨 위에서 요청하거나 이미 받았으므로 양식을 묻는 마지막 항목을 뺀다."""
    return [item for item in items if not is_shortened(item, source.ask.items[-1])] if use == PLAN else items


def question_block(source: Source, sections: dict[str, str], today: datetime.date, in_result: bool = False) -> tuple[list[str], list[str]]:
    """(질문 글 묶음, 문제). in_result는 초안을 먼저 낸 답변 안에서 남은 값을 묻는 자리다."""
    use, told, unfit_use = use_of(source, sections)
    if unfit_use:
        return [], unfit_use
    items, problems = _items(source, sections, in_result, use)
    items = _without_form(source, items, use)
    if use == UNKNOWN and not in_result and not any(USE_NAME in item for item in [*items, *question_lines(sections)]):
        problems.append(say("use_unasked", fixed=_with_use(source, sections)))
    asking_level = asks_level(use, told, sections.get(SAID, ""), in_result)
    problems += told_problem(told, sections.get(SAID, "")) if not in_result else []
    if asking_level:          # 문항 구성 다음, 학교 시험지 양식 앞
        items.insert(len(items) - bool(items and is_shortened(items[-1], _original(source, len(source.ask.items), use))), level_item(source))
    extras = {name.strip() for name in sections.get("덧붙임", "").splitlines() if name.strip()}
    if extras - set(source.extra_names):
        return [], problems + [say("ask_extra", names=", ".join(source.extra_names) or "없음. 이 칸을 쓰지 않음")]
    if sections.get("학년도") == ASK_YEAR:
        items.insert(0, source.year_question(today))
    standards, wrong, count = _standards(source, sections.get("성취기준 후보", ""))
    items += [PICK_STANDARD] if source.skill == "lesson-plan" and count > 1 else []
    problems += wrong + ([] if items or problems and _written(sections) else [say("ask_none")])          # 줄인 글이 틀린 것은 물을 것이 없는 것이 아니다
    numbered = "\n".join(f"{number}. {item}" for number, item in enumerate(items, 1))
    if in_result:
        return [CHANGE_TITLE + "\n" + numbered], problems          # 파일을 다 만든 뒤에는 "먼저 알려 주세요"가 아니다 (바5, 사용자 결정 2026-12-18)
    gap = "\n\n" if source.ask.text.startswith(source.ask.first + "\n\n") else "\n"
    tail, unfit = _tail(source, sections.get("있으면", ""), bool(standards) and source.skill == "unit-design")
    front = front_notices(source, use, told)
    if use == PLAN and front and not items:        # 양식만 받으면 되는 때
        return front, [problem for problem in problems + unfit if problem.key != "ask_none"]
    blocks = [*front, source.ask.first + gap + numbered]
    blocks += _under_items(source, use, told, items) + ([level_table(source)] if asking_level else []) + ([source.hwp_notice] if extras else [])
    return blocks + tail + standards, problems + unfit


# ── 고친 꼴의 확인: 첫 질문의 알림은 모두 checked()를 지나서 나간다 ──
# 알림을 만드는 곳마다 조심하게 했더니 고친 꼴이 물을 항목을 없애는 일이 되풀이됐다 (r47의 둘째 검토, 2026-12-18).
# 고친 꼴을 완성본과 같은 길로 다시 읽어, AI가 적은 낱말이 모두 남았는지 본다. 하나라도 빠지면 번호 전체를 권한다.

def _written(sections: dict[str, str]) -> dict[int, list[str]]:
    """AI가 적은 질문: 번호 -> 줄인 글들. 번호만 적었으면 빈 글이다."""
    found: dict[int, list[str]] = {}
    for match in filter(None, map(LINE.match, question_lines(sections))):
        if match[1].isdigit():
            found.setdefault(int(match[1]), []).append(match[2] or "")
    return found


def _merged(source: Source, sections: dict[str, str], number: int, use: str) -> str:
    """같은 번호를 두 번 적었을 때 둘을 합친 꼴."""
    texts = _written(sections)[number]
    if not 1 <= number <= len(source.ask.items) or not all(texts):
        return str(number)
    return fixed_form(number, ", ".join(texts), _original(source, number, use))


def _asked_words(text: str, original: str) -> list[str]:
    """AI가 적은 글이 묻는, 완성본에 있어야 하는 낱말들. 모르는 말은 그대로 넣어 고친 꼴이 번호 전체가 되게 한다. 받은 파일과 원본 괄호의 안내는 뺀다."""
    head = PAREN.sub("", original)
    if not text:
        return words(head)
    text = respaced(text, original)
    line, notes = read_line(text, original), " ".join(PAREN.findall(original))
    parts = [part for part in line.parts if not (match_file(part, file_names(original)) and added_words(part, head))]
    parts += [word for paren in PAREN.findall(text) if not has_mark(paren) for word in words(paren) if added_words(word, notes)]
    asked = []
    for part in parts:
        found = asked_words(part, head)
        fillers_only = found is None and all(same_words(word, head) == [] for word in words(part)) and part not in line.parts
        asked += [] if fillers_only else [part] if found is None else [word for clause in found for word in clause]
    return asked


def _keeps(text: str, original: str, item: str, dropped: list[str]) -> bool:
    """고친 꼴로 나갈 글(item)에 AI가 물으려던 것이 모두 있는가. dropped는 같은 알림이 이미 말했다고 밝힌 항목이다."""
    if label_of(original) == TYPE_LABEL:
        asked, names = type_item(text, original) if text else original, {name.partition(":")[0] for name in dropped}
        types = [name for name in types_of(original) if name in asked]
        kept_types = "유형" in names or all(name in item or name in names for name in types) or len(types) == 1 and not item          # 유형 하나만 적은 것은 유형을 묻는 것이 아니다
        return kept_types and ("쪽수" in names or PAGES not in text and bool(text) or PAGES in item)
    shape = shape_of(original)
    parts = [PAREN.sub("", name) for name in shape.parts[::2]] if shape else []
    gone = {name.partition(":")[0] for name in dropped}
    if parts and not item and all(item_name(part) in gone for part in parts):          # 모든 부분을 이미 말했다고 밝혔으면 번호째 뺀다 (이름표 낱말은 묻는 것이 아니다)
        return True
    told = {word for part in parts if item_name(part) in gone for word in words(part)} | ({"총"} if "문항 수" in gone else set())
    here = set().union(*map(bare, words(item)))
    return all(bare(word) & (here | told) for word in _asked_words(text, original))


def _safe_form(source: Source, sections: dict[str, str], form: str, note: Note, use: str) -> str:
    """고친 꼴(form)이 AI가 적은 것보다 덜 물으면 번호 전체로 바꾼 꼴."""
    match = LINE.match(form)
    if not match or not match[1].isdigit() or not 1 <= int(match[1]) <= len(source.ask.items):
        return form
    number, given = int(match[1]), received_files(sections)
    written, original = _written(sections).get(number, []), _original(source, number, use)
    item, problems = _one_item(source, number, match[2], use, sections, given)
    whole = _one_item(source, number, None, use, sections, given)[0]
    marked = read_line(match[2] or "", original).received
    seen = frozenset() if note.key == "said_file" else frozenset().union(*(read_line(text, original).received for text in written))          # 올리지 않은 파일은 되붙이지 않는다
    told = [name for name in note.given.get("dropped", []) if name in note]          # 알림의 글에 밝힌 것만
    fine = not problems and (marked <= seen | {name for name in file_names(original) if name in str(note.given.get("what", ""))})
    if fine and note.key == "said_file_again" and note.given.get("dropped") and form.startswith(f"{number}: ") and form.endswith(", ".join(f"{word} 받음" for word in note.given.get("dropped", []))):          # 교사가 올렸다고 한 파일만 "받음"으로 뺀 꼴이다
        return form
    if fine and (PAREN.sub("", item) == PAREN.sub("", whole) or all(_keeps(text, original, item, told) for text in written)):
        return form
    return received_form(str(number), [name for name in file_names(original) if name in seen])


def _safe_if_any(source: Source, sections: dict[str, str], form: str, note: Note) -> str:
    """"있으면" 줄의 고친 꼴이 덜 물으면 원본 줄 전체로 바꾼 꼴."""
    whole = next((line.removeprefix(IF_ANY).lstrip(": ") for line in source.ask.tail if line.startswith(IF_ANY)), "")
    told = [name for name in note.given.get("dropped", []) if name in note]
    asked = sections.get("있으면", "") or whole
    lost = [part for part in re.split(r",\s*(?![^()]*\))", whole)
            if not any(part.startswith(name) for name in told) and not added_words(words(part)[0], asked) and added_words(words(part)[0], form)]
    return whole if lost else form


def _safe_names(source: Source, sections: dict[str, str], form: str) -> str:
    """학생부의 자료 요청: 빼는 이름("학년 말함")은 AI가 적은 것만 두고, 더하는 이름은 하나도 빠뜨리지 않는다."""
    asked = [name.strip() for name in re.split(r"[,\n]", sections.get("자료 요청", "")) if name.strip() in source.record_names]
    return form if set(form.split(", ")) == {"자료", *asked} else ", ".join(dict.fromkeys(["자료", *asked]))


def _whole_line(source: Source, sections: dict[str, str], notes: list[Note]) -> list[Note]:
    """고친 꼴을 모두 넣은 질문 전체. 알림에 나온 번호만 다시 적어 나머지 번호가 사라지지 않게 한다."""
    if not notes or {"ask_files", "ask_maybe", "ask_shape", "ask_number", "ask_received"} & {note.key for note in notes}:
        return []
    written, ranges = _written(sections), [line for line in question_lines(sections) if line.startswith("범위")]
    extras = [line for line in question_lines(sections) if line.startswith("더")]          # AI가 적은 자유 질문도 그대로 싣는다 (r49 B1 다섯째 검토)
    forms = {number: f"{number}: {texts[0]}" if texts[0] else str(number) for number, texts in written.items()}
    for note in notes:
        for option, name in FORM.findall(NOTES[note.key]):
            if option == "ask" and (match := LINE.match(str(note.given[name]))) and match[1].isdigit():
                forms[int(match[1])] = str(note.given[name])
    told_use = next((note.given.get("told") or note.given.get("use") for note in notes if note.key in ("said_use_told", "said_use_other")), "")
    if source.skill == "assessment-items" and (any(note.key == "said_use" for note in notes) or told_use == "정기시험"):          # 용도를 묻거나 정기시험으로 바꾸면 3번(시험지 양식)도 함께 묻는다
        forms.setdefault(len(source.ask.items), str(len(source.ask.items)))
    gone = {int(note.given["number"]) for note in notes if note.key == "said_all"}
    left = [forms[number] for number in sorted(forms) if number not in gone]
    quoted = []
    if ranges and any(note.key == "said_file_other" for note in notes):          # 올린 교과서가 없으면 범위 대신 1번을 묻는다
        ranges, left = [], [*([] if 1 in forms else ["1"]), *left]
    line = " ".join(f'"{form}"' for form in [*ranges[:1], *left, *extras])
    changed = any(option == "ask" for note in notes for option, _ in FORM.findall(NOTES[note.key])) or bool(gone) or not ranges[:1] and any(text.startswith("범위") for text in question_lines(sections))
    changed = changed or bool(told_use)
    if not changed or not left or line == " ".join(f'"{form}"' for form in question_lines(sections)):          # 처음 명령과 같으면 쓸모가 없다
        return []
    told = told_use
    rest = f"위 알림대로 함께 고침: --use {told}" if told else "위 알림대로 함께 고침" if any(re.search(r"--(?:use|if-any|year)\b", str(note)) for note in notes) else "그대로 둠"
    exam_only = {number for number in forms if _only_for_exam(source, number, told_use or sections.get("용도", "").strip())}
    return [say("ask_all", line=line, rest=rest), *_quote_line(written, forms, gone | exam_only, [*ranges[:1], *extras], notes, rest)]


def _quote_line(written: dict, forms: dict[int, str], gone: set[int], ranges: list[str], notes: list[Note], rest: str = "그대로 둠") -> list[Note]:
    """여러 항목 번호를 교사가 요청에서 이미 말했을 때 쓸 명령 (r50): 요청에 표지가 든 조각이 있는 항목은 항목마다 --said-note로, 나머지 항목은 묻는다.
    도구가 고른 조각은 도구가 받는 조각이라 그대로 따르면 지나고, 말하지 않은 항목은 남는다 (바129)."""
    parts = {int(note.given["number"]): note.given.get("command", ("", ())) for note in notes if note.key == "said_part"}
    said_notes = [line for form, lines in parts.values() for line in lines]
    if not said_notes:
        return []
    kept = {number: form for number, form in forms.items() if number not in parts and number not in gone}
    kept |= {number: form for number, (form, _) in parts.items() if form}
    numbers, first = [kept[number] for number in sorted(kept)], [line for line in ranges if line.startswith("범위")][:1]
    line = " ".join(f'"{form}"' for form in [*first, *numbers, *(line for line in ranges if line.startswith("더"))]) if numbers or first else ""          # 물을 번호가 없으면 더: 줄만으로는 돌지 않는다
    slots = " ".join(f'--said-note "{note}"' for note in said_notes)
    return [say("ask_quote", line=f"--ask {line} {slots} (다른 옵션은 {rest})" if line else f"없음. {NOTHING_LEFT}")]          # --ask 없는 명령은 돌지 않는다


QUOTE_SLOT = "요청에서 글자 그대로 옮긴 말"


def _with_use(source: Source, sections: dict[str, str]) -> str:
    """1번에 용도를 더한 꼴. 1번에 적은 항목은 그대로 둔다."""
    text = ", ".join(filter(None, _written(sections).get(1, [])))
    return fixed_form(1, f"{USE_NAME}, {text}" if text else USE_NAME, source.ask.items[0])


def in_one_quote(ask: list[str], items: tuple[str, ...], notes: list[str]) -> list[str]:
    """"1: 학년, 2~3"처럼 한 따옴표에 번호를 여럿 적었으면 고친 꼴에도 나머지 번호를 넣는다. 그 값만 바꿔도 번호가 사라지지 않는다."""
    forms = {match[1]: match[0] for note in notes if isinstance(note, Note) and note.key not in ("ask_all", "ask_quote") for match in re.finditer(r'(?<=--ask ")(\d+)(?::[^"]*)?(?=")', note)}
    groups = [[(line, match[1]) for line in ask_lines([value], items) if (match := LINE.match(line)) and match[1].isdigit()] for value in ask]
    full = {number: ", ".join(dict.fromkeys(forms.get(other, line) for line, other in group)) for group in groups if len(group) > 1 for _, number in group}
    return [note if isinstance(note, Note) and note.key in ("ask_all", "ask_quote") else _same_kind(note, re.sub(r'(?<=--ask ")(\d+)(?::[^"]*)?(?=")', lambda match: full.get(match[1], match[0]), note)) for note in notes]


def _same_kind(note: object, text: str) -> object:
    """고친 글에 알림의 종류를 그대로 붙인다 (막지 않는 알림을 FIX에서 골라낼 때 쓴다)."""
    if not isinstance(note, Note) or text == note:
        return note if text == note else text
    changed = Note(text)
    changed.key, changed.given = note.key, note.given
    return changed


def checked(source: Source, sections: dict[str, str], notes: list[Note]) -> list[Note]:
    """고친 꼴이 든 알림을 모두 확인해, AI가 적은 것보다 덜 묻는 꼴을 바꾼다. 새 알림도 이 길을 지난다."""
    if not source.is_record and not sections.get("질문", "").strip() and not sections.get("있으면"):
        return notes
    use, done = use_of(source, sections)[0], []
    unsent = {note.given["number"] for note in notes if note.key == "said_file"}          # 올리지 않은 파일부터 바로잡는다. 같은 번호에 서로 다른 고친 꼴을 내지 않는다
    for note in [note for note in notes if note.key == "said_file" or note.given.get("number", 1 if note.key == "said_use" else None) not in unsent]:
        fields = FORM.findall(NOTES[note.key])
        new = dict(note.given)
        for option, name in fields:
            form, mode = str(new[name]), UNKNOWN if note.key == "said_use" else use
            new[name] = (_safe_names(source, sections, form) if source.is_record else _safe_if_any(source, sections, form, note) if option == "if-any"
                         else _safe_form(source, sections, form, note, mode))
        if note.key == "said_all" and not source.is_record:
            number = int(new["number"])
            text = _written(sections).get(number, [""])
            if not all(_keeps(one, _original(source, number, use), "", [name for name in new["dropped"] if name in note]) for one in text) and shape_of(_original(source, number, use)):
                new |= {"fixed": str(number)}
                note = say("ask_which", number=number, what=", ".join(text), original=_original(source, number, use), fixed=str(number))
                new = note.given
        done.append(say(note.key, **new) if fields else note)
    done = _one_first_form(source, done)
    return done + ([] if source.is_record else _whole_line(source, sections, done))


def _one_first_form(source: Source, notes: list[Note]) -> list[Note]:
    """용도를 물으라는 알림과 1번에서 말한 것을 빼라는 알림이 함께 나오면, 두 알림이 같은 1번 꼴을 내게 한다 (r48 셋째 검토).
    따로 내면 한쪽을 따를 때 다른 쪽이 빠졌다."""
    if any(note.key in ("said_use_told", "said_use_other") for note in notes):          # 교사가 말한 용도를 쓰라는 알림이 있으면 "모름"으로 용도를 물으라는 알림은 내지 않는다 (r48 넷째 검토)
        notes = [note for note in notes if note.key != "use_unasked"]
    use = next((note for note in notes if note.key == "use_unasked"), None)
    other = next((note for note in notes if note.key != "use_unasked" and str(note.given.get("number", "")) == "1" and "fixed" in note.given
                  and (match := LINE.match(str(note.given["fixed"]))) and match[2]), None)
    if not use or not other:
        return notes
    rest = LINE.match(str(other.given["fixed"]))[2]
    both = rest if USE_NAME in rest else fixed_form(1, f"{USE_NAME}, {rest}", source.ask.items[0])
    both = both if both.startswith("1") else f"1: {both}"
    return [say(note.key, **(note.given | {"fixed": both})) if note in (use, other) else note for note in notes]


# 막지 않는 알림이라 고칠 곳 목록(answer_notes)에 두지 않는다
UNSURE = "요청에 {names}을(를) 말했는지 이 도구가 가리지 못함(모르는 말: {words}). 교사가 말하지 않았으면 1번에 {names}을(를) 더해 다시 돌리고, 말했으면 그대로 냄"


RANGE_UNSURE = "교사가 교과서를 올렸는데 교과서 범위를 묻지 않음. 올린 것이 교과서 전체이거나 범위를 모르면 --ask 맨 앞에 \"범위\"를 더해 다시 돌리고, 해당 쪽만 올렸거나 범위를 말했으면 그대로 냄"


def unsure_range(source: Source, sections: dict[str, str]) -> list[str]:
    """막지 않고 알리는 것: 교과서를 올렸다는데 범위를 묻지 않음. 해당 쪽만 올렸는지는 글로 가릴 수 없다 (SKILL.md "교과서 파일을 받으면 범위부터 묻는다")."""
    said = re.sub(r"\s+", " ", sections.get(SAID, "")).strip()
    skip = {line.partition(":")[0].strip("- ") for line in sections.get(READING, "").splitlines()}
    if not source.range_question or "범위" in skip or PAGE_RANGE.search(said) or re.search(r"범위|전체|쪽만|부분만", said) or not _book_sent(said):
        return []
    return [] if any(line.strip().startswith("범위") for line in sections.get("질문", "").splitlines()) else [RANGE_UNSURE]


def unsure_first(source: Source, sections: dict[str, str], item: str | None) -> list[str]:
    """막지 않고 알리는 것: 요청에 모르는 낱말이 있어 1번의 항목을 말했는지 가리지 못했는데 묻지 않은 항목."""
    said = re.sub(r"\s+", " ", sections.get(SAID, "")).strip()
    if not said or _all_plain(said) or LEFT_TO_AI.search(said) or UNDECIDED.search(said):
        return []
    skip = {line.partition(":")[0].strip("- ") for line in sections.get(READING, "").splitlines()}
    original = source.ask.items[0]
    here = _parts(without_label(item, original)) if item else []
    maybe = {*UNIT_ITEMS, "교과", "과목", *(name for name, hint in _ITEM_HINT.items() if not re.search(hint, said))}
    maybe -= {*UNIT_ITEMS, "출제 범위"} if _has_unit(said) else set()          # 따옴표 단원은 출제 범위도 가리킨다 (r48 넷째 검토 A15)
    names = [name for name in _parts(original) if name in maybe and name not in here and name not in skip and not (name in TOLD and TOLD[name](said)) and name not in _unsaid(said)]
    if not names:
        return []
    unknown = [word for word in re.findall(r"[\w·]+", _POLITE.sub(" ", TODAY_SAID.sub(" ", said))) if not _is_plain(word) and not SENT.search(word) and not re.match(rf"(?:{SURE_TYPES})(?:[가-힣]{{0,2}})$", word)][:3]          # 학습지 유형 말("익힘")은 단원 후보가 아니다 (바137)
    return [UNSURE.format(names=", ".join(names), words=", ".join(unknown))]


def told_hints(source: Source, sections: dict[str, str], asked: dict[int, str], use: str) -> list[str]:
    """막지 않는 알림 (B1·r50): 여러 항목 번호에서 AI가 물은 항목 가운데 요청에 그 항목의 표지가 든 조각이 있는 것.
    맞으면 뺄 꼴과 항목마다의 --said-note를 준다. 조각은 도구가 받는 조각이라 그대로 따르면 지난다 (answer_parts.told_items)."""
    raw = sections.get(SAID, "")
    hints = []
    for place in _PART_HINT:
        skill, number = place
        if skill != source.skill or number > len(source.ask.items) or number not in asked or not raw.strip():
            continue
        original = source.ask.items[number - 1]
        what, item, told = re.split(r"[:(—]", original)[0].strip().rstrip("?"), asked[number], told_items(raw, place)
        names = [name.strip() for name in shape_of(original).parts[::2]]
        if WHOLE in told:
            quote = told[WHOLE][1]
            hints.append(say("said_told_hint", number=number, what="번호 전체", quote=f'"{quote}"', action=_drop(asked, number, f'--said-note "{what}: {quote}"를 더함')))
            continue
        heads = {key: name for name, key, _ in ITEMS[place]}
        done = covered(raw, notes_of(sections.get(READING, "")), place, what)[0]          # 이미 note로 받은 항목은 다시 알리지 않는다
        mine = {heads[key]: quote for key, quote in [(key, told[heads[key]][1]) for key in heads if heads[key] in told and key not in done]
                if not item or any(name.startswith(key) and asked_part(PAREN.sub("", item), name, _PART_HINT[place][key]) for name in names)}
        if not mine:
            continue          # AI가 물은 것 가운데 이미 말한 것 같은 항목이 없다
        noted = {name: quote for name, (key, quote) in told.items() if key not in done}          # 고친 꼴은 번호 전체에서 표지가 든 항목만 뺀 꼴이다 (일부만 물었으면 남은 항목도 묻는다)
        keep = [name for name in names if not any(name.startswith(key) and heads[key] in noted for key in heads)]
        keep = settled_parts(raw, list(noted.items()), place, keep)          # 합이 맞아 0인 유형, 곱으로 정해진 총점은 묻지 않는다 (바149 A·C)
        lines = " ".join(f'--said-note "{name}: {quote}"' for name, quote in noted.items())
        form = whole_form(source, number, keep) if keep else ""
        if form == str(number) and (not item or item.strip() == original.strip()):
            action = f"{lines}를 더함(이 번호는 일부만 뺀 꼴이 없어 질문은 그대로 둠)"          # 고친 꼴이 지금 질문과 같으면 고치라고 하지 않는다 (r50 검토 낮음 3)
        else:
            action = f'--ask "{form}"로 고치고 {lines}를 더함' if keep else _drop(asked, number, f"{lines}를 더함")
        hints.append(say("said_told_hint", number=number, what=", ".join(noted), quote=", ".join(f'"{quote}"' for quote in dict.fromkeys(noted.values())), action=action))
    return hints


def _drop(asked: dict[int, str], number: int, notes: str) -> str:
    """번호를 통째로 뺄 때의 할 일. --ask가 비면 물을 것이 남지 않는다."""
    if set(asked) - {number}:
        return f"--ask에서 {number}번을 빼고 {notes}"
    return f"--ask에서 {number}번을 빼고 {notes}. 다른 알림이 더하라는 번호나 학년도 질문은 남김. 그래서 --ask가 비면 {NOTHING_LEFT}"


NOTHING_LEFT = "물을 것이 남지 않으니 도구를 다시 돌리지 않고 질문 없이 바로 만듦"
