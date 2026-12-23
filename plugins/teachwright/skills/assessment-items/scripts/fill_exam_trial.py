"""서답형 채점표로 본보기 답을 매겨 본 기록(지시의 trials)을 본다. 표준 라이브러리만 쓴다.

틀린 채점표의 말투를 하나씩 찾아 막았더니 바퀴마다 다른 말투로 새로 나왔다 (문항 1의 r73~r75: 6건, 6건, 11건).
그래서 선택형의 verdicts처럼, 채점 요소마다 답을 써서 매겨 본 점수와 그 답이 들어가는 칸의 말을 적게 하고 점수의 앞뒤를 견준다.
답을 제대로 썼는지는 판정하지 못한다.

지시 JSON: "trials": {"1": [{"시킨 것만": ["답", 5, "칸의 말", "문두의 말"], "답만": ["답", 0, "칸의 말"], …}]}
"""

from __future__ import annotations

import re

from fill_exam_copied import CODE, FIX, OR, _data, accepted_copies, cell_faults, comparable, copied_answer, is_worked, reading_fault
from fill_exam_judge import PLAIN_ASK, QUOTE_MIN, _bare
from fill_exam_led import answers_with_data, led_faults, swapped_for_counts
from fill_exam_parse import WRITTEN
from fill_exam_rubric import AFTER_RUBRIC, WRITTEN_TITLE, _asked, rubric_levels
from fill_exam_scoring import _elements

FULL, BARE, REASON, COPIED, OTHER = "시킨 것만", "답만", "까닭만", "자료만", "다른 까닭"
KINDS = {FULL: "문두와 조건이 시킨 것만 다 쓴 가장 짧은 답. 만점이어야 함",
         BARE: "맞는 답만 쓰고 까닭을 쓰지 않은 답",
         REASON: "까닭은 맞게 썼으나 답(판단, 종류, 고른 것)을 빠뜨린 답",
         COPIED: "맞는 답 뒤에, 까닭이나 원리 없이 자료의 말을 옮기거나 자료의 값을 견준 말만 붙인 답(㉠이다. 둘은 4개로 같다). 0점이어야 함. 답만 쓴 답에 점수를 준 요소에서는 맞는 답을 빼고 씀",
         OTHER: "답은 맞고, 학생이 흔히 대는 다른 까닭을 쓴 답"}
REST = "다른 칸"
PARTLY, FORM, ONLY_DATA, FALSE = "맞는 까닭을 일부만 씀", "까닭은 맞고 어법, 분량, 형식만 어긋남", "자료를 견준 말뿐", "틀린 말이 있음"
REST_SHAPE = f'"{REST}": [["답 글", 3, "칸의 말", "{PARTLY}" 또는 "{FORM}" 또는 "{ONLY_DATA}" 또는 "{FALSE}"]]'
NONE = re.compile(r"\s*없음\s*[:：]\s*(.*\S)", re.S)
REASON_MIN = 10
ANSWER_END = re.compile(r"(?:이다|이라고함|라고함|[을를]?띤다|임|함|다)$")
COMPARES = re.compile(r"같|다르|다름|달라|많|적[다어은고]|크|큰|커|작(?![용성업품])|길(?!이)|긴|짧|높|낮|차이|늘|줄|그대로|변하지|더\s|모두|둘 다|[<>=]"
                      r"|\b(?:same|equal|both|more|less|fewer|than|different|differs?|as\s\w+\sas)\b", re.I)
VALUE_UNIT = re.compile(r"\d(?:\s?([가-힣A-Za-z%]))?")
PLACE = frozenset("연행번월일년시쪽장절")                    # 자리나 때를 가리키는 수는 견줄 값이 아니다
BINARY = 2
SELF_MADE = "스스로 구함"                    # 답만 쓴 답의 넷째 자리. 수나 식처럼 고를 답의 목록이 없는 답
PICKS = re.compile(r"옳은지|맞는지|타당한지|가운데|중에서|고르|종류를|인지[^.?]{0,14}인지")
NOT_A_CHOICE = re.compile(r"\s*(?:모름|모르겠음|없음|무응답|쓰지 않음|기타|그 밖.*|둘 다.*)\s*")
BARE_CELL = re.compile(r"(?:까닭|근거|이유|과정|풀이|식)\s?없이")
# 틀린 까닭을 대면 까닭이 없는 답보다 점수가 높은 칸 (r80 문항 1의 서답형 2)
WRONG_REASON = re.compile(r"(?:다른|엉뚱한|틀린|잘못된|맞지 않는|관계\s?없는|관계가 없는)\s(?:까닭|이유|근거)(?!와|과|도 함께|\s?없이|[은는을를도이가]?\s(?:하나도\s|전혀\s)?(?:함께|찾|고르|골라|지적|쓰지|들지|밝히지|적지|빠))")
SHAPE = ('"trials": {"1": [{"시킨 것만": ["답 글", 5, "그 답이 들어가는 칸의 말", "그 답이 채운 문두의 말"], "답만": ["답 글", 0, "칸의 말"], '
         '"까닭만": ["답 글", 2, "칸의 말"], "자료만": ["답 글", 0, "칸의 말"], "다른 까닭": ["답 글", 0, "칸의 말"]}, {둘째 채점 요소}], "2": …}')
HOW = ("[매겨 보기] 서답형 채점표로 본보기 답을 매겨 본 기록이 없습니다. 부분 점수가 있는 채점 요소마다 아래 답을 학생이 되어 써 보고, 채점표만 보고 점수를 매깁니다. "
       + ". ".join(f"{kind}: {told}" for kind, told in KINDS.items())
       + f'. 이 답들이 들어가지 않은 부분 점수 칸은 {REST_SHAPE}로 하나씩 더 매겨 봄' + '. 그런 답이 있을 수 없는 요소는 "없음: 까닭"으로 적습니다. 들어갈 칸이 없거나 점수가 이상하면 기록이 아니라 채점표나 문두를 고칩니다. 지시에 더할 꼴: ' + SHAPE)


def _around(key: object) -> dict[int, str]:
    """서답형 번호마다, 표 밖의 글(인정 범위, 유의점). 예시 답안은 뺀다."""
    found: dict[int, str] = {}
    number = 0
    for block in key if isinstance(key, list) else []:
        text = str(block.get("text", "")) if isinstance(block, dict) else ""
        if isinstance(block, dict) and block.get("type") == "heading":
            title = WRITTEN_TITLE.search(text)
            number = int(title.group(1)) if title else 0 if AFTER_RUBRIC.search(text) else number
        elif number and not text.lstrip().startswith("예시 답안"):
            found[number] = found.get(number, "") + "\n" + text
    return found


def _is_row(row: object) -> bool:
    return (isinstance(row, list) and len(row) >= 3 and isinstance(row[0], str) and bool(row[0].strip())
            and isinstance(row[1], (int, float)) and not isinstance(row[1], bool) and isinstance(row[2], str))


def _holds(source: str, quote: object) -> bool:
    return isinstance(quote, str) and len(_bare(quote)) >= QUOTE_MIN and _bare(quote) in _bare(source)


def _in_cell(text: str, quote: object) -> bool:
    """칸의 말인가. "없음", "답만 씀"처럼 짧은 칸은 칸 전체를 옮기면 된다."""
    return _holds(text, quote) or (isinstance(quote, str) and bool(_bare(quote)) and _bare(quote) == _bare(text))


def _in_around(around: str, quote: object, points: float, top: float) -> bool:
    """표 밖의 글에서 그 말을 한 문장이, 적은 점수를 준다고 하는가. "요소마다 더한다" 같은 말로는 칸을 대신하지 못한다."""
    for sentence in re.split(r"(?<=\.)\s|\n", around):
        refused = "인정하지 않" in sentence
        gives = (re.search(rf"(?<![\d.]){points:g}\s?점", sentence) or (points == top and not refused and re.search(r"인정|만점|감점하지 않", sentence))
                 or (points == 0 and refused))
        if gives and _holds(sentence, quote):
            return True
    return False


def _cell_fault(row: list, levels: list[tuple[float, str]], around: str) -> str:
    """적은 점수의 칸에 그 말이 있는가."""
    points, quote = row[1], row[2]
    if points not in [at for at, _ in levels]:
        return f"{points}점 칸이 이 채점 요소에 없음"
    if any(at == points and _in_cell(text, quote) for at, text in levels) or _in_around(around, quote, points, levels[0][0]):
        return ""
    other = next((at for at, text in levels if _in_cell(text, quote)), None)
    if other is not None:
        return f'"{quote}"은 {points}점이 아니라 {other:g}점 칸의 말임'
    return f'{points}점 칸이나 인정 범위에 "{quote}"이라는 말이 없음. 이 답이 들어갈 칸이 없으면 채점표에 칸을 더하고, 있으면 그 칸의 말을 {QUOTE_MIN}글자 넘게 그대로 옮김(짧은 칸은 칸 전체). 표 밖의 글은 그 답에 몇 점을 주는지 적은 문장만 됨'


def _asked_fault(row: list, asked: str) -> str:
    quotes = row[3] if len(row) > 3 else None
    quotes = [quotes] if isinstance(quotes, str) else quotes
    if not isinstance(quotes, list) or not quotes:
        return "넷째 자리에 이 답이 채운 문두의 말을 그대로 옮겨 적음"
    wrong = [str(quote) for quote in quotes if not _holds(asked, quote) or len(PLAIN_ASK.sub("", _bare(str(quote)))) <= 1]
    return f'문두에 없거나 무엇을 묻는지 말하지 않는 말임: "{wrong[0]}"' if wrong else ""


def _bare_fault(row: list, top: float, asked: str) -> str:
    """답만 맞힌 답의 점수. 둘 중 고르는 답은 찍어도 맞으니 0점이다."""
    if row[1] >= top:
        return "까닭 없이 답만 써도 만점임. 까닭을 묻지 않는 요소이면 \"없음: 까닭\"으로 적음"
    if row[1] == 0:
        return ""
    choices = row[3] if len(row) > 3 else None
    if choices == SELF_MADE:
        return "문두가 고르게 하거나 옳은지 판단하게 하므로 고를 수 있는 답을 목록으로 적음" if PICKS.search(asked) and not re.search(r"\d", str(row[0])) else ""
    if not isinstance(choices, list) or not choices:
        return f'답만 쓴 답에 점수를 주려면 넷째 자리에 고를 수 있는 답을 모두 적음 (예: ["늘어남", "줄어듦", "그대로임"]). 수나 식처럼 고를 답이 없으면 "{SELF_MADE}"이라고 적음'
    return "둘 중 고르는 답은 답만 써서 점수를 받을 수 없음. 그 칸을 0점으로 내림" if len({_bare(str(choice)) for choice in choices if not NOT_A_CHOICE.fullmatch(str(choice))}) <= BINARY else ""


def _score_faults(rows: dict[str, list], top: float, asked: str) -> list[str]:
    faults = []
    if FULL in rows:
        if rows[FULL][1] != top:
            faults.append(f"{FULL}: 문두가 시킨 것을 다 쓴 답인데 {rows[FULL][1]}점임. 문두에 빠진 내용을 묻는 말을 더하거나 이 답을 만점 칸에 넣음")
        if fault := _asked_fault(rows[FULL], asked):
            faults.append(f"{FULL}: {fault}")
    if BARE in rows and (fault := _bare_fault(rows[BARE], top, asked)):
        faults.append(f"{BARE}: {fault}")
    if COPIED in rows and rows[COPIED][1] > 0:
        faults.append(f"{COPIED}: 자료를 옮기거나 견주기만 해도 {rows[COPIED][1]:g}점임. {FIX}")
    if FULL in rows and COPIED in rows and _bare(rows[FULL][0]) == _bare(rows[COPIED][0]):
        faults.append(f"{COPIED}: {FULL}과 같은 글임. 시킨 것만 써도 자료를 옮기는 것뿐이면 문두를 고침")
    texts = [_bare(rows[kind][0]) for kind in (BARE, REASON, COPIED, OTHER) if kind in rows]
    if len(set(texts)) < len(texts):
        faults.append("서로 다른 답을 매겨 보아야 하는데 같은 글이 두 번 있음")
    return faults


def _has_values(item: dict) -> bool:
    """자료에 같은 단위로 견줄 값이 둘 넘게 있는가."""
    units = [unit for unit in VALUE_UNIT.findall(_data(item)) if unit not in PLACE]
    return len(units) > len(set(units))


def _answer_left_out(rows: dict[str, list], item: dict) -> list[str]:
    """답만 써서 0점인 요소에서, 맞는 답에 자료를 견준 말만 붙인 답을 매겨 보았는가. 값만 옮긴 답을 0점으로 적고 지나친 채점표가 있었다 (r82 문항 1)."""
    if BARE not in rows or COPIED not in rows or rows[BARE][1] > 0 or is_worked(item) or comparable(item) < 2:
        return []
    said = re.split(r"(?<=다)\.\s", rows[BARE][0].strip())[0].rstrip(". ")
    answer, copied = ANSWER_END.sub("", _bare(said)) or _bare(said), _bare(rows[COPIED][0])
    is_led = copied.startswith(answer) or _bare(rows[BARE][0]) in copied
    if is_led and (COMPARES.search(rows[COPIED][0].replace(said, "")) or not _has_values(item)):
        return []
    return [f'{COPIED}: 맞는 답을 앞에 쓰고 자료의 값을 견준 말만 붙인 답으로 다시 적음 (예: "{rows[BARE][0]} 두 값이 같다/더 많다"). '
            "그 답에 점수를 주는 칸이 있으면 기록을 바꾸지 말고 그 칸을 0점으로 내리거나, 자료에 없는 원리를 쓴 답의 칸으로 고침"]


def _wrong_reason_faults(rows: dict[str, list], levels: list[tuple[float, str]]) -> list[str]:
    """틀린 까닭을 단 답이 까닭 없이 답만 쓴 답보다 점수를 더 받는가."""
    bare = rows[BARE][1] if BARE in rows else 0
    return [f'{points:g}점 칸 "{text}": 틀린 까닭을 대면 까닭을 쓰지 않은 답({bare:g}점)보다 점수가 높아짐. 틀린 까닭은 답만 쓴 답과 같은 점수로 둠. '
            "맞는 까닭을 일부만 쓴 답에 줄 점수이면 칸의 말을 그 답으로 고침"
            for points, text in levels[1:] if points > bare and WRONG_REASON.search(text)]


def _rest_faults(record: dict, rows: dict[str, list], levels: list[tuple[float, str]], around: str) -> list[str]:
    """본보기 답이 들어가지 않은 부분 점수 칸. 써 보지 않은 칸에 틀린 까닭이 남아 있었다 (r83 문항 1의 서답형 2)."""
    told = record.get(REST, [])
    if not isinstance(told, list) or not all(map(_is_row, told)):
        return [f"{REST}: {REST_SHAPE} 꼴로 적음"]
    bare, faults = rows[BARE][1] if BARE in rows else 0, []
    for row in told:
        if fault := _cell_fault(row, levels, around):
            faults.append(f"{REST}: {fault}")
        elif len(row) < 4 or row[3] not in (PARTLY, FORM, ONLY_DATA, FALSE):
            faults.append(f'{REST}: 넷째 자리에 "{PARTLY}", "{FORM}", "{ONLY_DATA}", "{FALSE}" 가운데 하나를 적음. 답에 적은 관계나 원리가 언제나 맞는지 교과 내용으로 따져 봄')
        elif row[3] in (ONLY_DATA, FALSE) and row[1] > bare:
            faults.append(f'{REST}: "{row[0]}"은 "{row[3]}"인데 답만 쓴 답({bare:g}점)보다 높은 {row[1]:g}점임. 그 칸을 {bare:g}점으로 내리거나, 맞는 까닭을 일부만 쓴 답의 칸으로 고침')
    tried = [*rows.values(), *told]
    parts = [(points, part.strip()) for points, text in levels[1:] if points > 0 for part in OR.split(text)]
    return faults + [f'{REST}: {points:g}점 칸 "{part}"에 들어가는 답을 매겨 보지 않음. {REST_SHAPE}로 더함(칸의 말은 "또는"의 한쪽에서만 옮김)'
                     for points, part in parts if not any(row[1] == points and _in_cell(part, row[2]) for row in tried)]


def _none_fault(kind: str, reason: str, levels: list[tuple[float, str]], used: frozenset[str]) -> str:
    """그런 답이 있을 수 없다고 했는데 채점표나 문항의 모습과 어긋나는가."""
    cell = next((text for _, text in levels if BARE_CELL.search(text)), None)
    if kind == BARE and cell:
        return f'없다고 했으나 "{cell}" 칸이 있음. 답을 써서 매겨 봄'
    return reading_fault(reason, used) if kind == COPIED else ""


def _reads_data(record: object, used: frozenset[str]) -> bool:
    """자료 읽기나 셈이 성취기준이라고 원문을 들어 적은 요소인가."""
    told = record.get(COPIED) if isinstance(record, dict) else None
    reason = NONE.fullmatch(told) if isinstance(told, str) else None
    return reason is not None and not reading_fault(reason[1], used)


def _copied_faults(record: object, levels: list[tuple[float, str]], item: dict, used: frozenset[str]) -> list[str]:
    """자료의 수를 옮기거나 견주기만 한 답이 점수를 받는 칸과 본보기 답."""
    if is_worked(item) or _reads_data(record, used):
        return []
    rows = {kind: told for kind, told in record.items() if kind != COPIED and _is_row(told)} if isinstance(record, dict) else {}
    others = record.get(REST, []) if isinstance(record, dict) else []
    bare = rows[BARE][1] if BARE in rows else 0
    led = [f'{REST}: "{row[0]}"은 맞는 답에 자료의 수만 붙인 답인데 답만 쓴 답({bare:g}점)보다 높은 {row[1]:g}점임. {FIX}'
           for row in (others if isinstance(others, list) else []) if _is_row(row) and row[1] > bare and answers_with_data(row[0], item)]
    return led + cell_faults(levels, item) + led_faults(levels, item) + [f"{kind}: 자료의 수를 옮기거나 견주기만 한 답인데 {row[1]:g}점임. {FIX}"
                                        for kind, row in rows.items() if row[1] > 0 and copied_answer(row[0], item, is_reason=kind == REASON)]


def _element_faults(record: object, levels: list[tuple[float, str]], around: str, asked: str, used: frozenset[str], item: dict) -> list[str]:
    if not isinstance(record, dict) or set(record) - {*KINDS, REST}:
        return [f"{{{', '.join(KINDS)}}} 꼴로 적음"]
    faults, rows = [], {}
    for kind in KINDS:
        told = record.get(kind)
        if _is_row(told):
            rows[kind] = told
            if fault := _cell_fault(told, levels, around):
                faults.append(f"{kind}: {fault}")
        elif kind == FULL or not isinstance(told, str) or (reason := NONE.fullmatch(told)) is None or len(reason[1]) < REASON_MIN:
            faults.append(f'{kind}: ["답 글", 점수, "칸의 말"]' + ("" if kind == FULL else f'이나 "없음: 까닭"({REASON_MIN}글자 넘게)') + f"으로 적음 ({KINDS[kind]})")
        elif fault := _none_fault(kind, reason[1], levels, used):
            faults.append(f"{kind}: {fault}")
    return faults + _score_faults(rows, levels[0][0], asked) + _wrong_reason_faults(rows, levels) + ([] if is_worked(item) or _reads_data(record, used) else _rest_faults(record, rows, levels, around)) + _answer_left_out(rows, item)


def _standards_used(spec: dict | None, key: object) -> frozenset[str]:
    return frozenset(CODE.findall(str({name: told for name, told in spec.items() if name != "trials"} if spec else key)))


def _names(elements: list[list[tuple[float, str]]]) -> str:
    """채점 요소가 어떻게 나뉘었는지. 채점표의 차례와 trials의 차례를 맞추게 한다."""
    return ", ".join(f'{at}) {levels[0][0]:g}점 "{levels[0][1][:18]}…"' + ("" if _has_part(levels) else " {}") for at, levels in enumerate(elements, 1))


def _has_part(levels: list[tuple[float, str]]) -> bool:
    return any(0 < points < levels[0][0] for points, _ in levels)


def _is_rising(elements: list[list[tuple[float, str]]]) -> bool:
    """0점 한 칸뿐인 요소 뒤에 점수가 두 번 더 올라가는가 (0점, 2점, 4점)."""
    tops = [levels[0][0] if len(levels) == 1 else None for levels in elements]
    return any(first == 0 and second and third and second < third for first, second, third in zip(tops, tops[1:], tops[2:]))


def open_trials(named: list[tuple[str, dict]], trials: object, key: object, spec: dict | None = None) -> list[str]:
    """아직 매겨 보지 않았거나 매겨 본 점수가 어긋난 곳. 답은 부분 점수가 있는 채점 요소만 매겨 보고, 자료만으로 채워지는 칸은 모든 요소에서 본다. spec은 지시 전체이고, trials를 뺀 곳에 적은 성취기준만 이 시험지의 것으로 본다."""
    found, around, used = rubric_levels(key), _around(key), _standards_used(spec, key)
    written = [item for _, item in named if item.get("type") == WRITTEN]
    needed = {number: elements for number in range(1, len(written) + 1) if any(map(_has_part, elements := _elements(found.get(number, []))))}
    lines = [f"[매겨 보기] 서답형 {number}: 수행 수준을 높은 점수부터 적음. 낮은 점수부터 적으면 채점 요소를 나누지 못함"
             for number in range(1, len(written) + 1) if _is_rising(_elements(found.get(number, [])))]
    for number, item in enumerate(written, 1):
        elements = _elements(found.get(number, []))
        records = trials.get(str(number)) if isinstance(trials, dict) else None
        records = records if isinstance(records, list) and len(records) == len(elements) else [None] * len(elements)
        lines += [f"[매겨 보기] 서답형 {number}의 채점 요소 {at}: {fault}" for at, (record, levels) in enumerate(zip(records, elements), 1)
                  for fault in _copied_faults(record, levels, item, used)]
        if not is_worked(item) and not any(_reads_data(record, used) for record in records):
            lines += [f'[매겨 보기] 서답형 {number}의 인정 범위: "{quote}"은 자료의 값을 견주기만 한 답인데 점수를 준다고 함. '
                      "그 답을 인정 범위에서 빼고, 원리나 관계까지 쓴 답으로 바꿔 적음. 자료 읽기가 성취기준이면 trials의 이 요소에 \"자료만\": \"없음: [성취기준 코드] '원문'\"으로 적음" for quote in accepted_copies(around.get(number, ""), item)]
            lines += [f'[매겨 보기] 서답형 {number}의 인정 범위: "{line}"은 자료의 수만 견준 답에도 점수를 줌. '
                      "그 수가 무엇을 뜻하는지(원리나 성질)를 함께 밝힌 답만 인정한다고 고쳐 적음" for line in swapped_for_counts(around.get(number, ""), item)]
    if not needed:
        return lines
    if not isinstance(trials, dict) or not trials:
        return [*lines, HOW + "\n적을 채점 요소: " + " / ".join(f'"{number}": {_names(elements)}' for number, elements in needed.items())]
    for number, elements in needed.items():
        records = trials.get(str(number))
        if not isinstance(records, list) or len(records) != len(elements):
            lines.append(f"[매겨 보기] 서답형 {number}: 채점 요소가 {len(elements)}개이니 trials의 \"{number}\"에 요소마다 하나씩, 채점표의 차례대로 적음(부분 점수가 없는 요소는 {{}}): {_names(elements)}. 꼴: {SHAPE}")
            continue
        asked = _asked(written[number - 1])
        lines += [f"[매겨 보기] 서답형 {number}의 채점 요소 {at}: {fault}" for at, (record, levels) in enumerate(zip(records, elements), 1) if _has_part(levels)
                  for fault in _element_faults(record, levels, around.get(number, ""), asked, used, written[number - 1])]
    return lines
