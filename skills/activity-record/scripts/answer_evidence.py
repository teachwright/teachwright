"""학생부 답변의 근거 표를 문장, 교사 메모와 견준다 (answer_record_build.py가 부름). 표준 라이브러리만 쓴다.

- 문장마다 줄이 있어야 한다. 첫 칸은 이름표 전체나 과목 이름이 그대로 같아야 그 문장의 줄로 본다 (물리학Ⅰ과 물리학Ⅱ를 섞지 않게).
- 근거 자료 칸의 괄호나 따옴표 안 글은 그 학생의 메모에 글자 그대로 있어야 한다.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache

from answer_notes import say
from record_lint import CHECK_NOTE, sentence_spans
from record_memo import SHARED

NO_SOURCE = "(자료 없음)"
STUDENT_NAME = re.compile(r"학생\s?([A-Z]+\d*)(?![A-Za-z])")
AFTER_NAME = re.compile(r"(?<![A-Za-z])([A-Z]+\d*)\s?학생")          # "B 학생"
_NUMBER = r"\d{1,4}(?:\s*(?:번째|번)?\s*[~\-–]\s*\d{1,4})?"
_LIST = rf"{_NUMBER}(?:\s*(?:번째|번)?\s*(?:[,·]|와|과)\s*{_NUMBER})*"
# 앞 장면들을 묶은 특성 문장은 새 구절 대신 앞 문장을 가리킨다: "1, 2번 장면을 묶은 특성", "위 두 장면을 묶은 평가"
NUMBERED_ROWS = re.compile(rf"({_LIST})\s*(?:번째|번)?\s*(?:문장|장면)")
ROWS_ABOVE = re.compile(r"(?:위|앞)의?\s*(?:두|세|네)?\s*(?:문장|장면)")
FIRST_CELL = re.compile(rf"(?:문장\s*)?({_LIST})\s*(?:번째|번)?\s*(?:문장)?\s*(?:\([^()]*\))?")
MANY = 3                                        # 이만큼이면 문장별이 아니라 학생당 한 줄로 쓴다
STEM = 2                                        # 낱말을 견줄 때 보는 앞 글자 수 ("검산을"과 "검산하여")
PART_MIN = 4                                    # 근거 구절의 글자 수. "함", "…"는 근거가 아니다
LONGEST_NAME = 200                             # 첫 칸과, 다른 문장을 가리키는 말은 이보다 길지 않다
WIDEST = 100                                    # 이보다 큰 범위는 펼치지 않는다
ITEM_WORDS = "세특|행특|창체|활동|특기사항"
LIST_NUMBER = re.compile(r"(?<![\d(])\d{1,2}\)\s*(?=\S)")           # 메모의 "1) 2)" 번호
DAY = r"(?:\s*(?:\d{1,4}\s?[./\-년월]\s?){1,2}\d{0,2}일?\.?\s*(?:\([월화수목금토일]\))?\s*)?"          # 줄 앞의 날짜
BARE_HEAD = re.compile(r"^[\s\-*•]*([A-Z])\s*[:：]", re.M)
CLAUSES = re.compile(r"[.,;:：/\n()]|\s-\s")


@dataclass(frozen=True)
class Entry:
    """학생 한 명의 문장."""
    label: str
    marked: bool
    text: str

    @property
    def student(self) -> str:
        return "학생" + STUDENT_NAME.match(self.label)[1]

    @property
    def count(self) -> int:
        """문장 수. 문장에 붙인 [확인 필요]는 문장이 아니다."""
        return len(sentence_spans(CHECK_NOTE.sub("", self.text).strip()))

    def sentences(self, numbers: list[int]) -> str:
        """그 번호의 문장들."""
        text = CHECK_NOTE.sub("", self.text).strip()
        return " ".join(text[start:end] for number, (start, end) in enumerate(sentence_spans(text), 1) if number in numbers)


@lru_cache(maxsize=16384)          # 근거 줄마다 같은 메모를 다시 고르지 않는다 (40명이면 근거 줄 120개가 같은 메모를 본다, 넷째 검토 M6)
def letters(text: str) -> str:
    """빈칸과 부호를 뺀 글자."""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFC", text))


def _names(entry: Entry) -> set[str]:
    """첫 칸에서 이 문장을 가리킬 수 있는 말: 없음, 학생A, 이름표 전체, 과목 이름."""
    rest = STUDENT_NAME.sub("", entry.label, count=1)
    short = re.sub(rf"\s+(?:{ITEM_WORDS})\s*$", "", rest)
    return {"", entry.student, letters(entry.label), letters(entry.student + short), letters(rest), letters(short)}


def _heads(entry: Entry, entries: list[Entry]) -> set[str]:
    """이 문장만 가리키는 말. 다른 문장도 가리키는 말은 뺀다."""
    return _names(entry) - {name for other in entries if other is not entry for name in _names(other)}


def _expand(numbers: str) -> list[int]:
    """"1~3, 5번" -> [1, 2, 3, 5]. 범위가 크면 양 끝만 낸다(없는 번호로 알려진다)."""
    found: list[int] = []
    for first, last in re.findall(r"(\d+)(?:\s*(?:번째|번)?\s*[~\-–]\s*(\d+))?", numbers):
        low, high = sorted((int(first), int(last or first)))
        found += range(low, high + 1) if high - low < WIDEST else [low, high]
    return found


def _row_target(first: str, entries: list[Entry], heads: list[set[str]]) -> tuple[Entry | None, list[int]]:
    """첫 칸이 가리키는 문장과 번호. 번호 앞의 글이 이름표나 과목 이름과 전체가 같아야 한다 ("공통국어1 2"는 공통국어1의 2번)."""
    for found in re.finditer(r"(?<!\d)\d", first) if len(first) <= LONGEST_NAME else ():
        match = FIRST_CELL.fullmatch(first[found.start():].strip())
        head = letters(re.sub(r"문장\s*$", "", first[:found.start()]))
        target = next((entry for entry, names in zip(entries, heads) if head in names), None)
        if match and target:
            return target, _expand(match[1])
    return None, []


def _parts(cell: str) -> list[str] | None:
    """'교사 메모(검산 과정에서 …)'에서 바깥 괄호 안의 글과, 괄호 밖 따옴표 안의 글. 괄호 짝이 맞지 않으면 None."""
    parts, outside, depth, start = [], [], 0, 0
    for index, char in enumerate(cell):
        if char == "(":
            start, depth = (index + 1 if depth == 0 else start), depth + 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                break
            parts += [cell[start:index]] if depth == 0 else []
        elif depth == 0:
            outside.append(char)
    if depth:       # "교사 메모(1) 표로 정리함)"처럼 구절에 번호가 있으면 번호를 빼고 다시 읽는다
        plain = re.sub(r"(?<=[(\s])\d{1,2}\)\s*(?=[^\s,)(])", "", cell)
        return _parts(plain) if plain != cell else None
    quoted = [part for found in re.findall(r'"([^"]+)"|“([^”]+)”', "".join(outside)) for part in found if part]
    return [part.strip() for part in parts + quoted]


def _joined(memo: str) -> str:
    """학생을 나열하다 바뀐 줄을 잇는다 ("학생A 및" 아래의 "학생B는 …")."""
    return re.sub(r"(학생\s?[A-Z]+\d*\s*(?:,|·|및|와|과))[ \t]*\r?\n\s*(?=학생\s?[A-Z])", r"\1 ", memo)


def other_lines(memo: str, student: str, names: dict[str, str]) -> tuple[str, str]:
    """메모를 (다른 학생 한 명의 것이 분명한 줄, 나머지)로 나눈다. 같은 학생이면 한 번만 나눈다."""
    return _other_lines("\n".join(memo.splitlines()), student, tuple(names.items()))          # 줄바꿈 꼴만 다른 같은 메모를 두 번 나누지 않는다


@lru_cache(maxsize=256)
def _other_lines(memo: str, student: str, pairs: tuple[tuple[str, str], ...]) -> tuple[str, str]:
    """메모를 (다른 학생 한 명의 것이 분명한 줄, 나머지)로 나눈다. names는 교사가 쓴 가명 -> 학생A.

    "학생B: …"와 그 아래 들여 쓴 줄, "[학생B]"만 적은 줄의 아래(빈 줄까지)처럼 주인이 한 명만 적힌 줄만 분명하다.
    범위(학생A~C), 나열(학생A, B)과 "모두"·"함께"가 든 줄은 이 학생의 것일 수 있어 나머지에 둔다 (공통 메모를 막아 맞는 사실을 빼게 한 일, 코드 검토 2차)."""
    names = dict(pairs)
    alias = "|".join(map(re.escape, sorted(names, key=len, reverse=True))) or "(?!)"
    bare = not STUDENT_NAME.search(memo) and len(set(BARE_HEAD.findall(memo))) > 1          # "A: …", "B: …"만 있는 메모
    letter = r"|(?P<bare>[A-Z])(?=\s*[:：])" if bare else ""
    who = rf"^{DAY}[\s\-*•▶▷■□◆◇○●#\[(|]*(?:\d{{1,3}}\s*\|[\s|]*)?{DAY}(?:학생\s?(?P<mark>[A-Z]+\d*)|(?<![A-Za-z])(?P<mark2>[A-Z]+\d*)\s?학생|(?P<alias>{alias}){letter})\s*(?:\([^()\n]*\))?"          # 표의 번호 칸 뒤, "B 학생"도 받는다
    owner = re.compile(who + r"\s*(?P<end>[:：|]|\t|[\])*]*$|[\])]\s|\s(?:-|→|=>|>)\s|의\s?[가-힣]{0,4}\s?[:：]|의\s?경우\s|,\s(?!\s*(?:학생|[A-Z](?![a-z]))))")          # "학생B, …", "학생B의 경우 …"          # "학생B - …", "(학생B) …", "[학생B] …", "학생B의 활동: …"
    start = re.compile(who + r"(?P<end>(?:[은는이가도](?![가-힣]))?)\s+(?=[가-힣\d'\"])")          # "학생B는 …", "5/12 학생B …"

    def named(found: re.Match) -> str:
        mark = found["mark"] or found["mark2"]
        return names[found["alias"]] if found["alias"] else "학생" + (mark or found["bare"] if bare else mark)

    each = any(named(found) == student for line in memo.splitlines() if (found := start.match(line) or owner.match(line)))          # 줄마다 학생을 적은 메모
    others, rest, holder, heading = [], [], student, False
    for line in _joined(memo).splitlines():
        match = owner.match(line.rstrip())
        if match:
            holder, heading = named(match), match["end"] not in (":", "：", "|", "\t") and not match["end"].strip(" ])") or not line[match.end():].strip()          # "학생B:"만 적은 줄도 아래 줄의 이름표다
        elif not line.strip() or not (heading or line.startswith((" ", "\t"))):
            holder, heading = student, False
            if each and (found := start.match(line)):
                holder = named(found)
        told = {"학생" + name for name in [*STUDENT_NAME.findall(line), *AFTER_NAME.findall(line)]} | {mark for name, mark in names.items() if name in line}
        clear = holder != student and student not in told and (bool(told - {holder}) or not SHARED.search(line))          # 이 학생 없이 다른 학생들만 적은 줄은 함께 낱말이 있어도 그들의 것이다
        (others if clear else rest).append(line)
    return "\n".join(others), "\n".join(rest)


def _mixed(part: str, student: str, memo: str, names: dict[str, str]) -> str:
    """한 줄에 여러 학생이 섞인 메모에서, 구절이 다른 학생의 말("학생B는 …") 뒤에만 있으면 그 학생. 아니면 빈 글."""
    alias = "|".join(map(re.escape, sorted(names, key=len, reverse=True))) or "(?!)"
    mark = re.compile(rf"(?:학생\s?(?P<mark>[A-Z]+\d*)|(?<![가-힣])(?P<alias>{alias}))\s*(?:\([^()\n]*\)\s*)?(?P<end>[:：]|[은는도](?![가-힣]))")
    listed = re.compile(rf"(?:학생\s?[A-Z]+\d*|{alias}|(?<![A-Z])[A-Z])\s*(?:(?:,|·|/|와|과|이랑|랑|하고|및|그리고)\s*)+$")
    owner = ""
    for line in _joined(memo).splitlines():
        if not _in_memo(part, line):
            continue
        found = list(mark.finditer(line))
        if not found or SHARED.search(line) or any(listed.search(line[:match.start()]) for match in found):
            return ""
        if any(match["end"] == "도" and ("학생" + match["mark"] if match["mark"] else names[match["alias"]]) == student for match in found):
            return ""          # "학생B: …(학생A도 참여)"는 함께 한 일이다
        starts = [0, *(match.start() for match in found), len(line)]
        holders = ["", *("학생" + match["mark"] if match["mark"] else names[match["alias"]] for match in found)]
        places = [holder for holder, start, end in zip(holders, starts, starts[1:]) if _in_memo(part, line[start:end])]
        own = [student, *(alias for alias, name in names.items() if name == student)]          # "학생B: 학생A와 …"는 함께 한 일이다
        together = any(_in_memo(part, line[start:end]) and any(name in line[start:end] for name in own) for start, end in zip(starts, starts[1:]))
        if not places or together or any(holder in ("", student) for holder in places):
            return ""
        owner = places[0]
    return owner


def _stems(text: str) -> set[str]:
    return {word[:STEM] for word in re.findall(r"[가-힣A-Za-z0-9]{2,}", unicodedata.normalize("NFC", text))}


def _is_apart(text: str, parts: list[str], memo: str) -> bool:
    """문장과, 구절이나 그 구절이 든 메모 줄에 같은 낱말이 하나도 없는가. 저장된 근거 줄 237개에서 바른 줄은 하나도 걸리지 않았다 (2026-12-18)."""
    pieces = _pieces(parts, memo)
    lines = [line for line in memo.splitlines() if any(_in_memo(piece, line) for piece in pieces)]
    return bool(_stems(text)) and not _stems(text) & _stems(" ".join([*parts, *lines]))


# "검산하면서 자기 풀이의"처럼 꾸미는 말에서 끊긴 구절 (12-22 세특 1 r3). "토의", "마을"처럼 그 글자로 끝나는 이름은 두고 본다
CUT = re.compile(r"[가-힣](?:의|을|를)$")
WHOLE_WORD = re.compile(r"(?:회|토|강|논|협|합|창|심|항|거|유)의$|(?<![가-힣])(?:의|정|주|동|모|상|문|건|결|예|성|질|발|제|고|열|호|편)의$|(?:마|가|노|고)을$")


def _cut_part(parts: list[str], memo: str) -> str:
    """꾸미는 말에서 끊겨 무엇을 했는지 알 수 없는 구절. 메모가 그 자리에서 끝나면 끊긴 것이 아니다."""
    for part in parts:
        place = memo.find(part)
        if place >= 0 and CUT.search(part) and not WHOLE_WORD.search(part) and re.match(r"\s+[가-힣\d]", memo[place + len(part):]):
            return part
    return ""


SHIFTED = 2                                     # 자기 구절과는 하나도 안 겹치고 다른 줄의 구절과 이만큼 겹치면 줄이 밀린 것이다


def _shifted_rows(quoted_rows: list[tuple[str, str, list[str]]]) -> list[str]:
    """(첫 칸, 문장, 구절들) 가운데 구절이 다른 줄로 밀린 줄. 메모의 같은 줄에 있는 말끼리는 _is_apart가 가르지 못한다."""
    problems = []
    for index, (first, told, parts) in enumerate(quoted_rows):
        words = _stems(told)
        others = [(row, len(words & _stems(" ".join(quotes)))) for place, (row, _, quotes) in enumerate(quoted_rows) if place != index]
        nearest = max(others, key=lambda pair: pair[1], default=("", 0))
        if words and not words & _stems(" ".join(parts)) and nearest[1] >= SHIFTED:
            problems.append(say("row_shifted", row=first, other=nearest[0]))
    return problems


BORROWED = 3                                    # 다른 학생 줄에만 있는 문장 낱말이 이만큼이고 문장 낱말의 반을 넘으면 그 학생의 일이다


def _borrowed(text: str, parts: list[str], memo: str, student: str, names: dict[str, str]) -> bool:
    """문장의 낱말 대부분이 구절에는 없고 다른 학생 한 명의 줄에만 있는가. "토론" 한 낱말만 겹치는 구절로 다른 학생의 일을 쓴 것을 잡는다."""
    others, rest = other_lines(memo, student, names)
    words = _stems(text)
    extra = words - _stems(" ".join([*parts, rest]))
    return bool(others) and len(extra) >= BORROWED and len(extra) * 2 > len(words) and extra <= _stems(others)


@lru_cache(maxsize=4096)
def _plain_forms(memo: str) -> frozenset[str]:
    """메모의 글자, 그리고 번호("1)")를 뺀 글자."""
    return frozenset({letters(memo), letters(LIST_NUMBER.sub("", memo))})


@lru_cache(maxsize=1024)
def _wanted(part: str) -> tuple[str, tuple[str, ...]]:
    """구절의 글자와, 쉼표로 나눈 조각마다의 글자. 같은 구절을 메모의 줄마다 다시 나누지 않는다."""
    return letters(part), tuple(letters(piece) for piece in re.split(r",| / ", part) if letters(piece))


def _in_memo(part: str, memo: str) -> bool:
    """구절 전체나, 쉼표로 나눈 조각마다 메모에 있는가. 메모의 "1)" 같은 번호는 있어도 없어도 된다."""
    whole, pieces = _wanted(part)
    return any(whole in text or len(pieces) > 1 and all(piece in text for piece in pieces) for text in _plain_forms(memo))


def _too_short(part: str, memo: str) -> bool:
    """"함", "…"는 근거가 아니다. 메모의 한 마디 전체("경청함", "상")나 날짜·횟수("3/5")는 짧아도 근거다."""
    if len(letters(part)) >= PART_MIN:
        return False
    whole = {letters(clause) for clause in CLAUSES.split(memo)} | {letters(word) for word in memo.split() if re.search(r"\d", word)}
    return not all(letters(piece) and letters(piece) in whole for piece in part.split(","))


def _quote_problem(row: str, cell: str, students: list[str], memo: str, names: dict[str, str]) -> str:
    """근거 자료 칸에 적은 구절의 문제. 없으면 빈 글."""
    parts = _parts(cell)
    if parts is None:
        return say("row_bracket", row=row)
    if not parts:
        return say("row_no_part", row=row)
    short = next((part for part in parts if _too_short(part, memo)), None)
    if short is not None:
        return say("row_short", row=row, part=short)
    missing = [part for part in parts if not _in_memo(part, memo)]
    if missing:
        return say("row_not_in_memo", row=row, parts=", ".join(missing))
    cut = _cut_part(parts, memo)
    if cut:
        return say("row_cut", row=row, part=cut)
    split = [other_lines(memo, student, names) for student in students]
    wrong = [part for part in _pieces(parts, memo) if split and all(_in_memo(part, others) and not _in_memo(part, rest) for others, rest in split)]
    if wrong:
        return say("row_other_student", row=row, parts=", ".join(wrong), student=", ".join(students))
    apart = next(((part, student) for part in _pieces(parts, memo) for student, (others, rest) in zip(students, split)
                  if len(students) > 1 and _in_memo(part, others) and not _in_memo(part, rest)), None)          # 여러 학생을 한 줄에 적으면 학생마다 자기 메모의 구절이어야 한다
    if apart:
        return say("row_many", row=row, part=apart[0], student=apart[1])
    mixed = next(((part, other) for part in _pieces(parts, memo) if len(students) == 1 and (other := _mixed(part, students[0], memo, names))), None)
    return say("row_mixed", row=row, part=mixed[0], other=mixed[1], student=students[0]) if mixed else ""


def _pieces(parts: list[str], memo: str) -> list[str]:
    """구절을 쉼표로 나눈 조각. 걸린 조각만 알려 맞는 구절까지 빼게 하지 않는다. 전체가 메모에 이어져 있으면 나누지 않는다."""
    found = []
    for part in parts:
        found += [part] if letters(part) in letters(memo) else [piece.strip() for piece in re.split(r",| / ", part) if letters(piece)]
    return found


def _reference(cell: str) -> list[int] | None:
    """다른 문장을 가리키는 칸의 번호. 번호 없이 "위 두 장면"이면 빈 목록, 가리키는 칸이 아니면 None."""
    cell = cell[:LONGEST_NAME]
    found = NUMBERED_ROWS.search(cell)
    if found:
        return _expand(found[1])
    return [] if ROWS_ABOVE.search(cell) else None


def _head_problem(head: list[str], many: bool) -> list[str]:
    """세 명부터는 비교표와 한 표로 합치므로(각 스킬 3절) 가운데 칸을 더할 수 있다."""
    if many:
        fine = len(head) >= 4 and head[0] == "학생" and head[-2:] == ["근거 자료", "확인 방식"]
        return [] if fine else [say("table_head_many")]
    return [] if head == ["문장", "근거 자료", "확인 방식"] else [say("table_head")]


def table_rows(body: str) -> list[list[str]]:
    lines = [line.strip() for line in body.splitlines() if line.strip().startswith("|")]
    rows = [[cell.strip() for cell in line.removeprefix("|").removesuffix("|").split("|")] for line in lines]
    return [row for row in rows if not all(re.fullmatch(r":?-{2,}:?", cell) for cell in row)]


def _unsourced(row: list[str]) -> list[str]:
    return [] if "확인 필요" in row[-1] else [say("row_no_source", row=row[0])]


def _student_rows(rows: list[list[str]], entries: list[Entry], memo: str, names: dict[str, str]) -> list[str]:
    """세 명부터: 학생당 한 줄."""
    problems, seen = [], set()
    for row in rows:
        students = ["학생" + name for name in STUDENT_NAME.findall(row[0])]
        seen |= set(students)
        if NO_SOURCE in row[-2]:
            problems += _unsourced(row)
            continue
        problems.append(_quote_problem(row[0], row[-2], students, memo, names))
    lacking = dict.fromkeys(entry.student for entry in entries if entry.student not in seen)
    return problems + [say("row_student", student=student) for student in lacking]


def _reference_problems(references: list[tuple], quoted: dict[str, set[int]]) -> list[str]:
    """앞 장면을 묶은 줄은 메모 구절을 적은 다른 문장을 가리켜야 한다. 서로 가리키기만 하면 근거가 없다."""
    problems = []
    for first, label, numbers, pointed in references:
        based = quoted.get(label, set()) - set(numbers)
        fine = set(pointed) <= based if pointed else any(number < min(numbers) for number in based)
        problems += [] if based and fine else [say("row_reference", row=first)]
    return problems


def _sentence_rows(rows: list[list[str]], entries: list[Entry], memo: str, names: dict[str, str]) -> list[str]:
    """한두 명: 문장마다 한 줄."""
    heads = [_heads(entry, entries) for entry in entries]
    example = "첫 칸은 {}처럼 씀".format('"1"' if len(entries) < 2 else ", ".join(f'"{entry.label} 1"' for entry in entries))
    problems, covered, quoted, references, quoted_rows = [], {}, {}, [], {}
    for row in rows:
        entry, numbers = _row_target(row[0], entries, heads)
        if entry is None:
            problems.append(say("row_unread", row=row[0], how=example))
            continue
        beyond = [str(number) for number in numbers if not 1 <= number <= entry.count]
        problems += [say("row_number", row=row[0], numbers=", ".join(beyond), last=entry.count)] if beyond else []
        covered.setdefault(entry.label, set()).update(numbers)
        pointed = None if _parts(row[-2]) else _reference(row[-2])
        if NO_SOURCE in row[-2]:
            problems += _unsourced(row)
        elif pointed is not None:
            references.append((row[0], entry.label, numbers, pointed))
        else:
            problem = _quote_problem(row[0], row[-2], [entry.student], memo, names)
            told = entry.sentences(numbers)
            apart = told and (_is_apart(told, _parts(row[-2]) or [], memo) or _borrowed(told, _parts(row[-2]) or [], memo, entry.student, names))
            problems.append(problem or (say("row_apart", row=row[0]) if apart else ""))
            if told and not problem and not apart:
                quoted_rows.setdefault(entry.label, []).append((row[0], told, _parts(row[-2]) or []))
            quoted.setdefault(entry.label, set()).update(numbers)
    problems += _reference_problems(references, quoted)
    problems += [problem for rows_of_one in quoted_rows.values() for problem in _shifted_rows(rows_of_one)]
    for entry in entries:
        lacking = [str(number) for number in range(1, entry.count + 1) if number not in covered.get(entry.label, set())]
        how = example if len(entries) < 2 else f'첫 칸은 "{entry.label} 1"처럼 씀'
        problems += [say("row_missing", label=entry.label, numbers=", ".join(lacking), how=how)] if lacking else []
    return problems


def evidence_problems(body: str, entries: list[Entry], memo: str, names: dict[str, str]) -> list[str]:
    """근거 표의 꼴, 문장마다 줄이 있는지, 구절이 그 학생의 메모에 있는지."""
    rows, many = table_rows(body), len({entry.student for entry in entries}) >= MANY
    wrong = _head_problem(rows[0] if rows else [], many)
    if wrong:
        return wrong
    problems = [say("row_cells", row=row[0]) for row in rows[1:] if len(row) != len(rows[0])]
    whole = [row for row in rows[1:] if len(row) == len(rows[0])]
    found = (_student_rows if many else _sentence_rows)(whole, entries, memo, names)
    return problems + [problem for problem in found if problem]
