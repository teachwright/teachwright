"""만든 파일에서 교사가 채우거나 확인할 자리를 찾는다. 표준 라이브러리만 쓰고 파일을 고치지 않는다.

자리는 두 가지다. 같은 글은 여러 파일에 있어도 한 자리로 센다.
- `[확인 필요]`처럼 대괄호 안이 '확인 필요', '입력 필요', '선정 필요'인 표시 (`[확인 필요: 까닭]`도 같다)
- 값 자리의 ○: `○점`, `총 ○면`, `○월 ○일`, `2026. ○. ○.`, `○○중학교`처럼 뒤에 단위나 학교가 붙은 것과, 이름표 오른쪽 칸을 ○○로만 채운 것
○× 퀴즈의 ○, 보기 표시 ○, 글 속의 '○○ 마을'은 자리가 아니다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from answer_notes import with_ro
from answer_private import hide_private, private_kinds
from answer_reading import PAGES, UNREADABLE, read_units, script_text

MARK = re.compile(r"\[[^\[\]\n]{0,30}(?:확인|입력|선정) ?필요(?: ?[:：][^\[\]\n]{0,80})?\]")
_UNIT = (r"(?:점|면|쪽|매|교시|월|일|주|학기|학년도|학년|년|반|번|명|문항|회|차시|시간|분|%|％|퍼센트|개교|바이트)(?![가-힣])"
         r"|(?:점|면|매|월|일|년)(?:을|를|은|는|이|로|까지|부터|에)(?![가-힣])")
VALUE = re.compile(r"(?:\d{4}|○{2,4}) ?[.년] ?○{1,2} ?[.월](?: ?○{1,2} ?[.일])?"          # 2026. ○. ○.
                   r"|(?:오전|오후) ?○{1,2} ?시|○{1,2} ?시 ?○{1,2} ?분|(?<![○\d])○{1,2} ?: ?○{2}(?![○\d])|(?<![○\d/])○{1,2} ?/ ?○{1,2}(?![○\d/])"          # ○○:○○, ○/○
                   rf"|(?<![○×xXㄱ-ㅎ])○{{1,4}} ?(?:{_UNIT})")
VALUES = re.compile(rf"(?:{VALUE.pattern})(?: ?(?:{VALUE.pattern}))*")          # ○월 ○일
CIRCLES = str.maketrans("◯〇", "○○")
SCHOOL = re.compile(r"○{2,} ?(?:(?:초등|중|고등|여자?중|여자?고등|특수)?학교|(?:초|중|고|여중|여고)(?![가-힣]))")          # "○○초", "○○고"
TEACHER = re.compile(r"○{2,4} ?(?:선생님|교사)(?![가-힣]{2})")          # "담당: ○○○ 선생님"
BULLET = re.compile(r"○ ")                     # 글 맨 앞의 "○ 점을 찍고"는 목록 기호다
# 표시 앞의 번호("①, ②", "①~③")와 "(내용: …)"의 꼴만 다르면 같은 빈칸이다. 주마다 따로 세면 한 답변에 55개까지 나왔다
_CIRCLED = r"[①-⑳](?: ?[,·~\-]? ?[①-⑳])*"
NAMED_MARK = re.compile(rf"[·\- ]*(?:{_CIRCLED} ?)?(?P<mark>{MARK.pattern}) ?(?:\((?:내용|단원|주제) ?: ?(?P<inside>[^()]+)\)$|(?P<name>[가-힣A-Za-z].*))")
NUMBERED_MARK = re.compile(rf"{_CIRCLED} ?(?P<mark>{MARK.pattern})$")
TAIL_NOTE = re.compile(r" ?\([^()]*\)$")
ONLY_BLANK = re.compile(r"○{2,}$")
LABEL_BLANK = re.compile(r"^(?P<name>[가-힣][가-힣 ]{0,10}?)\s*(?:[:：]\s*|\s)○{1,4}$")          # "총점: ○○", "담당: ○○○", "만점 ○"
LABEL_NAMES = re.compile(r"[:：]|총점|배점|만점|점수|비율|기한|마감|교사|담당|학교")
CLAUSE_ENDS = ",;/|"
SNIPPET, BEFORE = 46, 20
COVERED = "개인정보로 보이는 글과 함께 있어 나머지를 가림"


@dataclass(frozen=True)
class Place:
    """자리 하나. text는 그 자리가 든 글, files는 나온 파일 이름, spots는 이 자리로 묶은 곳의 수."""
    number: int
    text: str
    files: tuple[str, ...]
    spots: int = 1

    def line(self) -> str:
        others = f" 외 {len(self.files) - 1}" if len(self.files) > 1 else ""
        same = f", 같은 표시 {self.spots}곳" if self.spots > 1 else ""
        return f"자리 {self.number}: {self.text}  ({self.files[0]}{others}{same})"


def _around(text: str, start: int, end: int) -> str:
    """자리 앞뒤를 조금 붙인 글. 같은 자리인지 볼 때도 이 글을 쓴다."""
    room = max(0, SNIPPET - (end - start)) // 2
    left, right = max(0, start - room), min(len(text), end + room)
    return ("…" if left else "") + text[left:right].strip() + ("…" if right < len(text) else "")


def _clause(text: str, start: int, end: int) -> str:
    """자리가 든 마디. 한 글에 자리가 여럿이면 글 전체로는 구별되지 않는다."""
    left = max(text.rfind(mark, 0, start) for mark in CLAUSE_ENDS) + 1
    right = min([found for mark in CLAUSE_ENDS if (found := text.find(mark, end)) >= 0], default=len(text))
    return _around(text[left:right], start - left, end - left)


def _value_spans(text: str, marks: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """○ 자리. 한 마디의 ○ 여러 개(○월 ○일 ○교시)는 한 자리이고, 표시와 같은 마디에 있으면 그 표시의 자리다."""
    spans = [match.span() for match in VALUE.finditer(text) if match.start() or not BULLET.match(text)]
    apart = [span for span in spans if not any(re.fullmatch(rf"[^{CLAUSE_ENDS}]*", text[min(span[1], mark[1]):max(span[0], mark[0])]) for mark in marks)]
    clauses = {}          # 쉼표·빗금으로 나뉜 마디마다 한 자리: "총점 ○점, 제출 기한 ○월 ○일"은 둘이다
    for span in apart:
        clauses.setdefault(sum(text[:span[0]].count(mark) for mark in CLAUSE_ENDS), span)
    return list(clauses.values())


def _found(label: str, text: str, before: str) -> list[str]:
    """글 하나에 든 자리들. before는 같은 파일에서 바로 앞에 나온 글이다."""
    marks = [match.span() for match in MARK.finditer(text)]
    named = NAMED_MARK.match(text)          # "[확인 필요] 삼각비의 활용"은 그 글이 이름이다. 여러 주차에 나와도 한 자리다
    if named and len(marks) == 1:
        return [f"{named['mark']} {(named['inside'] or named['name']).strip()}"]
    numbered = NUMBERED_MARK.match(text)
    if numbered:
        return [f"{numbered['mark']} (번호로 가리킨 칸)"]
    prefix = f"{label[:BEFORE]}: " if label and label != text else ""
    if ONLY_BLANK.match(text):
        return [prefix + text] if label else []
    blank = LABEL_BLANK.match(text)
    if blank and LABEL_NAMES.search(text[:blank.end("name") + 2]):
        return [prefix + text]
    if marks == [(0, len(text))] and not prefix and before:         # 표시만 있는 줄은 앞 글이 있어야 어느 빈칸인지 안다
        prefix = f'앞 글 "{before[-BEFORE:]}": '
    schools = [f"학교 이름 {match.group()}" for match in SCHOOL.finditer(text)] + [f"교사 이름 {match.group()}" for match in TEACHER.finditer(text)]
    spans = sorted(marks + _value_spans(text, marks))
    shown = _clause if len(spans) > 1 else _around
    return schools + [prefix + shown(text, *span) for span in spans]


def _merged(found: dict[str, list[str]]) -> dict[str, list[str]]:
    """"[확인 필요] 대푯값 (2015 개정 성취기준)"은 괄호를 뺀 "[확인 필요] 대푯값"이 따로 있을 때만 거기에 묶는다."""
    merged: dict[str, list[str]] = {}
    for text, files in found.items():
        plain = TAIL_NOTE.sub("", text)
        key = plain if MARK.match(text) and plain in found else text
        merged[key] = [*merged.get(key, []), *files]
    return merged


def _covered(places: list[str], label: str, number: int) -> list[str]:
    """개인정보와 함께 있는 자리: 이름표나 자리 바로 앞의 낱말과 자리만 남기고 나머지 글은 보이지 않는다."""
    shown = []
    for place in places:
        found = MARK.search(place) or VALUES.search(place) or SCHOOL.search(place) or TEACHER.search(place)
        start, end = found.span() if found else (len(place), len(place))
        near = place[:start].split()[-1:] if place[:start].strip() else []
        name = f"{hide_private(label)[:BEFORE]}:" if label else hide_private(" ".join(near))
        shown.append(f"{name} {place[start:end] or '빈칸'}".strip() + f" {COVERED} ({number}번째 글)")
    return shown


def _file_places(units: list[tuple[str, str]]) -> list[str]:
    """파일 하나의 자리들. 개인정보가 함께 있는 글은 다 보이지 않고 어느 자리인지만 적는다."""
    found, before = [], ""
    for number, (label, raw) in enumerate(units, 1):
        text = raw.translate(CIRCLES)
        places = _found(label, text, before)
        near = " ".join((label, text, before))
        found += _covered(places, label, number) if places and private_kinds(near, strict=False) else places
        before = text if not MARK.fullmatch(text) else before
    return found


def _alerts(path: Path, units: list[tuple[str, str]]) -> list[str]:
    """막지 않고 알리는 것: 지어낸 번호일 수 있는 개인정보, 이 도구가 읽지 못하는 꼴."""
    if path.suffix.lower() in UNREADABLE:
        return [f"{path.name}은 이 도구가 글을 읽지 못하는 꼴이라 채울 자리를 찾지 못함. 직접 열어 확인함"]
    drawn = script_text(path) if path.suffix.lower() in PAGES else ""
    unseen = [f"{path.name}에 스크립트가 그리는 글이 있어 이 도구가 다 읽지 못함. 브라우저로 열어 채울 자리를 직접 확인함"] if drawn and (not units or MARK.search(drawn)) else []
    kinds = private_kinds("\n".join(text for _, text in units), strict=False)
    told = [with_ro(f"{path.name}에 {', '.join(kinds)}로 보이는 글이 있음. 지어낸 것이 아니면 파일에서 빼고 다시 만듦")] if kinds else []
    return unseen + told          # 문서 스킬은 지어낸 번호를 쓸 수 있어 막지 않고 알린다 (main의 결정, 코드 검토 1차)


def _cut(text: str) -> str:
    longest = SNIPPET + BEFORE
    return text if len(text) <= longest or COVERED in text else text[:longest] + "…"


def scan_files(paths: list[Path]) -> tuple[list[Place], list[str]]:
    """(파일들에서 찾은 자리, 막지 않는 알림). 자리 번호는 1부터, 처음 나온 차례다."""
    files: dict[str, list[str]] = {}
    alerts = []
    for path in paths:
        units = read_units(path)
        alerts += _alerts(path, units)
        for found in _file_places(units):       # 가린 자리는 다른 파일의 자리와 같은지 알 수 없어 합치지 않는다
            files.setdefault(f"{found}\0{path}" if COVERED in found else found, []).append(path.name)
    places = [Place(number, _cut(text.partition("\0")[0]), tuple(dict.fromkeys(names)), len(names))
              for number, (text, names) in enumerate(_merged(files).items(), 1)]
    return places, alerts


def find_places(paths: list[Path]) -> list[Place]:
    return scan_files(paths)[0]
