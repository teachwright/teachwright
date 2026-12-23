"""줄인 질문 항목을 승인 문구 원본에서 다시 쓴다 (answer_questions.py가 부름). 표준 라이브러리만 쓴다.

줄인 글에서는 "어떤 항목을 남겼는지"만 읽는다. 이름표, 고를 것, "모르시면 찾아 드립니다", 기본값, 파일 안내는 도구가 원본에서 되붙인다.
줄인 글을 그대로 냈더니 "용도"를 물으면서 고를 것이 빠지고, 이름표가 빠지고, 파일 안내가 빠졌다 (문항 5, 학습지 2, 2026-12-18).

원본 항목의 꼴은 셋이다.
- 목록: 쉼표나 이음말("단원 차시 수와 …")로 이은 항목들. 남긴 항목만 원본의 글과 이음표로 다시 잇는다.
- 한 가지만 묻는 항목: 어떻게 줄여도 원본 그대로 쓴다.
- 유형과 분량: 고른 유형과 쪽수로 꼴을 만든다."""

from __future__ import annotations

import functools
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace

from answer_rules import WORDS, added_words, bare, words

LABEL = re.compile(r"^([^:(]{2,12}): ")                   # "유형과 분량: …". "차시 (예: 3/8)"의 쌍점은 이름표가 아니다
LAST_PAREN = re.compile(r"^(.*?)\s*(\([^()]*\))?$", re.S)
PAREN = re.compile(r"\s*\([^()]*(?:\)|$)")
OUTSIDE = r"(?![^()]*\))"                                 # 괄호 안은 아님
SEPARATOR = re.compile(rf"(,\s*|·){OUTSIDE}")             # 목록의 쉼표와 가운뎃점
JOINTS = re.compile(rf"(,\s*|·| = | \+ |(?<=수)와 ){OUTSIDE}")          # 원본 목록의 이음표. "평가 영역 수와 영역별 점수"는 두 항목이다
TEXT_JOINTS = re.compile(r"[,/=+:：;]|\.(?=\s|$)")                   # 줄인 글에서 항목을 가르는 표. 가운뎃점은 "받음"을 읽은 뒤에 가른다
WORD_JOINTS = re.compile(rf"((?:와|과|이나|나) |·){OUTSIDE}")          # 쉼표가 없는 목록의 이음말
SHARED = ("정기시험 ", "수행평가 ", "학교에서 이 과목에 배정해 안내한 ")      # 이음말 목록의 모든 항목에 걸리는 앞말. 하나만 남겨도 붙인다
SENTENCE = re.compile(r"(?:\?|주세요)$")                  # 문장으로 묻는 항목
DASH = " — "
TYPE_LABEL, PAGES = "유형과 분량", "몇 쪽"
TYPE_DEFAULT, PAGE_DEFAULT = "개념 정리", "1~2쪽"
TYPE_EXAMPLE = "형성평가"                                 # 알림에 보일 유형. 평가 사례(학습지 2)의 답인 "복습"은 쓰지 않는다
# 파일을 함께 달라는 괄호: "(정했으면, 채점기준표나 단원 설계서가 있으면 파일로)"
FILES = re.compile(r"^\((?P<before>[^(),]+, (?=.*나 ))?(?P<names>.+?)(?:이|가) (?P<after>있으면 (?:함께|파일로).*)\)$")
FILE_JOINTS = re.compile(r"(, |이나 |(?<=[A-Za-z가-힣])나 )")
_GOT = r"(?:받(?:음|았음|았을 때)|올(?:림|렸음|려\s?둠|려\s?주(?:심|셨음))|(?:첨부|제공|업로드)\s?(?:함|했음|됨|하심|완료))"          # "첨부"만 적은 것은 올려 달라는 말일 수 있다
RECEIVED = re.compile(rf"^(.+?)[을를은는]?\s*(?:이미\s*)?{_GOT}$")
MAYBE = re.compile(r"^(.+?)(?:이|가|은|는|도)?\s*(?:있음|있다|있어요|첨부|제공|업로드)$")          # 올렸다는 말인지 알 수 없다
NOT_YET = re.compile(rf"^(.+?)(?:이|가|은|는|을|를)?(?:\s+(?:안|못|아직(?: 안)?)\s*{_GOT}|\s*미\s?(?:첨부|제공|제출)|\s*없음)$")      # 안 올린 파일은 도구가 늘 달라고 한다
AFTER_PAREN = re.compile(rf"\s*\(\s*((?:이미\s*)?{_GOT}|있음)\s*\)")          # "교과서(받음)"
AND = re.compile(r"(?:이랑|랑|하고|와|과)\s+|\s+및\s+|·")                       # 파일 이름을 이은 말
MATERIAL = re.compile(r"양식|파일")                        # 파일을 달라는 항목
# 알림의 고친 꼴에서만 쓴다: 원본에 없지만 뜻이 확실한 낱말 -> 원본의 낱말 (앞에서부터 원본에 있는 것)
SYNONYMS = {"과목": ("교과",), "교과": ("과목",), "학교급": ("학년",), "단원": ("단원명",), "단원명": ("단원",), "주제": ("단원", "단원명"), "반": ("학급",), "과제명": ("과제",),
            "배점": ("점수",), "점수": ("배점",), "만점": ("총점",), "미참여": ("참여하지 않은",), "불참": ("참여하지 않은",), "담당": ("맡은",)}
# 아는 항목 곁에 있으면 뜻을 바꾸지 않는 낱말 ("차시 범위", "복습할 차시", "대상 학년")
# 마지막 항목만 남으면 이름표를 떼는 항목: "문항 구성: 배점 또는 총점" -> "배점 또는 총점" (라2, 사용자 결정 2026-12-18)
LABEL_OFF_WHEN_LAST_ALONE = frozenset({"문항 구성"})
COUNT_WORDS = frozenset({"수", "개수", "처리"})
FILLERS = {*COUNT_WORDS, "대상", "범위", "복습", "복습할", "다룰", "배울", "수업", "수업할", "시험", "해당", "몇", "이름", "배정된", "첨부", "제공", "업로드", "전체", "일부", "기본"}
RANGE_WORD, RANGE_ITEMS = "범위", ("단원", "차시")        # 항목 이름 없이 "범위"만 적은 것은 단원과 차시를 묻는 말이다
NO_FINAL = re.compile(r"[A-Za-z]$")                       # "PDF가"


@dataclass(frozen=True)
class Line:
    """줄인 글을 읽은 것. unknown은 이름을 모르는 "받음"."""
    parts: tuple[str, ...]                  # 괄호와 "받음"을 뺀 글을 항목마다 가른 것
    received: frozenset[str]
    unknown: tuple[str, ...]
    maybe: frozenset[str]                   # "교과서 있음"처럼 올렸는지 알 수 없는 파일
    bare_label: bool                        # "문항 구성과 배점"처럼 쌍점 없이 이름표를 적음
    named: frozenset[str]                   # 괄호에 직접 적은 파일


def label_of(original: str) -> str:
    """원본 항목의 이름표. 없으면 빈 글."""
    match = LABEL.match(original)
    return match[1] if match else ""


def without_label(text: str, original: str) -> str:
    """앞에 있는 이름표나 이름표의 일부("분량:")를 뗀 글. 이름표뿐이면 빈 글."""
    rest, end = words(label_of(original)), 0
    for token in WORDS.finditer(text):
        place = next((index for index, word in enumerate(rest) if bare(word) & bare(token.group())), None)
        if place is None or re.search(r"[:：(]", text[end:token.start()]):
            break
        rest, end = rest[place + 1:], token.end()
    return text[end:].lstrip(" :：,") if end else text


# ── 유형과 분량 ──

def types_of(original: str) -> list[str]:
    return without_label(original, original).split(f", {PAGES}")[0].split(" / ")


def type_line(types: list[str], every: list[str], pages: bool) -> str:
    """유형과 분량 항목의 바른 꼴. 물을 것이 없으면 빈 글."""
    chosen = types or every
    if len(chosen) == 1 and not pages:
        return ""
    default = [TYPE_DEFAULT] if TYPE_DEFAULT in chosen and len(chosen) > 1 else []
    default += [PAGE_DEFAULT] if pages else []
    return f"{TYPE_LABEL}: {' / '.join(chosen)}{f', {PAGES}' if pages else ''}" + (f" (기본: {', '.join(default)})" if default else "")


def chosen_types(asked: str, every: list[str]) -> list[str]:
    """줄인 글에 적은 유형 ("개념 / 활동지")."""
    return [name for name in every if any(bare(word) & bare(other) for word in words(name) for other in words(asked))]


def type_item(text: str, original: str) -> str:
    """줄인 글이 고른 유형과 쪽수로 쓴 항목. 유형이 보이지 않거나 물을 것이 없으면 빈 글."""
    asked = LAST_PAREN.match(text)[1]
    every = types_of(original)
    chosen = chosen_types(asked, every)
    return type_line(chosen, every, PAGES in asked) if chosen else ""


def type_forms(number: int, original: str) -> dict[str, str]:
    """유형과 분량 항목의 바른 꼴 (알림에 보인다)."""
    types = types_of(original)
    return {"told": f"{number}: {type_line([TYPE_EXAMPLE], types, True)}", "example": TYPE_EXAMPLE, "types": ", ".join(types),
            "pages": f"{number}: {type_line(types, types, False)}"}


# ── 파일 안내 ──

def file_names(original: str) -> list[str]:
    """항목 뒤의 파일 안내에 적힌 파일들. 없으면 빈 목록."""
    files = FILES.match(LAST_PAREN.match(original)[2] or "")
    return FILE_JOINTS.split(files["names"])[::2] if files else []


def _subject(name: str) -> str:
    """이름에 붙는 조사: 이/가."""
    return "가" if NO_FINAL.search(name) or (ord(name[-1]) - 0xAC00) % 28 == 0 else "이"


def _without_files(paren: str, received: frozenset[str]) -> str:
    """파일 안내에서 받은 파일만 뺀 글. 다 받았으면 앞의 조건("정했으면")만 남긴다."""
    files = FILES.match(paren)
    if not files or not received:
        return paren
    parts = FILE_JOINTS.split(files["names"])
    kept = [index for index in range(0, len(parts), 2) if parts[index] not in received]
    before = files["before"] or ""
    if not kept:
        return f"({before.rstrip(', ')})" if before else ""
    names = parts[kept[0]] + "".join(parts[index - 1] + parts[index] for index in kept[1:])
    return f"({before}{names}{_subject(names)} {files['after']})"


def match_file(name: str, files: list[str]) -> str:
    """"교과서 파일", "양식" -> 원본의 파일 이름. 없으면 빈 글."""
    asked = [word for word in words(name) if word not in ("파일", "자료", "첨부", "제공", "업로드")] or words(name)
    return next((file for file in files if all(any(bare(word) & bare(other) for other in words(file)) for word in asked)), "")


# ── 줄인 글 읽기 ──

@functools.lru_cache(maxsize=1024)
def _bares(text: str) -> frozenset[str]:
    """text의 낱말과, 끝 조사를 뺀 낱말 모두."""
    return frozenset().union(*map(bare, words(text)))


def _known(words_in: list[str], text: str) -> list[str]:
    """text에 있는 낱말만."""
    known = _bares(text)
    return [word for word in words_in if bare(word) & known]


def _in_parens(text: str, original: str) -> list[str]:
    """줄인 글의 괄호에 적은 항목들 ("과제 (성취기준은 …)", "단원(차시)"). 원본의 괄호에 있는 말은 안내라 빼고, 모르는 말이 섞인 괄호는 설명이라 읽지 않는다."""
    notes, head = " ".join(PAREN.findall(original)), PAREN.sub("", original)
    return [" ".join(found) for paren in PAREN.findall(text) if not has_mark(paren) and not added_words(paren, original)
            for found in [_known(words(head), " ".join(word for word in words(paren) if not _known([word], notes)))] if found]


def _pieces(paren: str) -> list[str]:
    return [piece.strip() for piece in re.split(r"[,()/;]", paren) if piece.strip()]


def respaced(text: str, original: str) -> str:
    """"출제범위", "맡은학급"처럼 붙여 쓴 원본의 말을 원본대로 띄운 글. "일부 차시인지"의 "인지"도 뗀다."""
    every, text = words(original), re.sub(r"(?<=[가-힣]{2})인지(?=[\s,.()]|$)", "", text)
    for size in (4, 3, 2):
        for start in range(len(every) - size + 1):
            run = every[start:start + size]
            if " ".join(run) in original:
                text = re.sub(rf"(?<![가-힣A-Za-z0-9○]){re.escape(''.join(run))}", " ".join(run), text)
    return text


def has_mark(paren: str) -> bool:
    """받은 파일을 적은 괄호인가 ("(지도안, 교과서 받음)")."""
    return any(RECEIVED.match(piece) for piece in _pieces(paren))


@dataclass
class _Reader:
    """조각을 차례로 읽어 남긴 항목과 받은 파일을 모은다."""
    files: list[str]
    head: str
    kept: list[str] = field(default_factory=list)
    received: set[str] = field(default_factory=set)
    maybe: set[str] = field(default_factory=set)
    unknown: list[str] = field(default_factory=list)

    def read(self, pieces: list[str]) -> None:
        for piece in pieces:
            mark, maybe, none = RECEIVED.match(piece), MAYBE.match(piece), NOT_YET.match(piece)
            if none and all(match_file(name, self.files) for name in AND.split(none[1])):
                continue
            if mark and not none:
                self._mark(mark[1], self.received, self.unknown)
            elif maybe and match_file(AND.split(maybe[1])[-1], self.files):
                self._mark(maybe[1], self.maybe, self.kept)
            else:
                self.kept += [part.strip() for part in piece.split("·") if part.strip()]

    def _mark(self, names: str, found_files: set[str], lost: list[str]) -> None:
        while self.kept and match_file(self.kept[-1], self.files) and added_words(self.kept[-1], self.head):      # "교과서, 지도안 받음"
            found_files.add(match_file(self.kept.pop(), self.files))
        for name in filter(None, map(str.strip, AND.split(names))):
            found, inside = match_file(name, self.files), words(name)
            for start in range(1, len(inside)):                  # "차시 교과서 받음"
                if not found and not added_words(" ".join(inside[:start]), self.head) and match_file(" ".join(inside[start:]), self.files):
                    self.kept.append(" ".join(inside[:start]))
                    found = match_file(" ".join(inside[start:]), self.files)
            is_item = not found and "·" in names and not MATERIAL.search(name) and not added_words(name, self.head)
            if found:
                found_files.add(found)
            else:
                (self.kept if is_item else lost).append(name)          # "차시·교과서 받음"


def read_line(text: str, original: str, files: list[str] | None = None) -> Line:
    """줄인 글에서 남긴 항목, 받은 파일, 괄호에 직접 적은 파일을 읽는다."""
    after = original.partition(DASH)[2].strip()
    if after and after in text:          # 원본의 " — 진도표 비고 칸에 넣습니다."까지 옮긴 글: 항목이 아니라 안내다
        text = re.sub(rf"\s*(?:{re.escape(DASH.strip())}\s*)?{re.escape(after)}", "", text)
    reader, text = _Reader(file_names(original) if files is None else files, PAREN.sub("", original)), AFTER_PAREN.sub(r" \1", text)
    plain = PAREN.sub("", text)
    body = without_label(plain, original)
    stripped = plain[:len(plain) - len(body)].rstrip()
    reader.read([part.strip() for part in TEXT_JOINTS.split(body)])
    parens, notes = PAREN.findall(text), " ".join(PAREN.findall(original))
    for paren in filter(has_mark, parens):
        inside = _Reader(reader.files, reader.head)
        inside.read(_pieces(paren))
        reader.received |= inside.received
        reader.maybe |= inside.maybe
        reader.unknown += inside.unknown
        reader.kept += [piece for piece in inside.kept if added_words(piece, notes)]          # 남은 파일 안내는 도구가 붙인다
    in_parens = " ".join(paren for paren in parens if not has_mark(paren))
    named = {file for file in reader.files if _known(words(in_parens), file)}
    return Line(tuple(part for part in reader.kept + _in_parens(text, original) if part), frozenset(reader.received), tuple(reader.unknown), frozenset(reader.maybe - reader.received),
                bool(stripped) and not stripped.endswith((":", "：")), frozenset(named))


def _direct(asked: list[str], parts: list[str]) -> int | None:
    """물은 낱말이 모두 든 하나뿐인 항목의 자리. 없거나 여럿이면 None."""
    for names in ([PAREN.sub("", part) for part in parts], parts):          # 괄호 안의 말은 항목의 말에 없을 때만 본다
        found = [index for index, name in enumerate(names) if asked and len(_known(asked, name)) == len(asked)]
        exact = [index for index in found if len(words(names[index])) == len(asked)]
        if found:
            return exact[0] if len(exact) == 1 else found[0] if len(found) == 1 else None
    return None


def _pick(asked: list[str], parts: list[str]) -> list[int] | None:
    """물은 낱말이 가리키는 항목들의 자리. "학년 교과"처럼 이음표 없이 이은 것은 길게 맞는 것부터 가른다. 알 수 없으면 None.

    여럿으로 가를 때는 이름을 다 적은 항목만 본다. "평가 총점"을 "평가 영역 수"와 "총점"으로 읽으면 묻지 않은 것이 더해진다.

    뒤에서부터 채워 낱말이 많아도 빨리 끝난다."""
    longest = max(len(words(part)) for part in parts)
    solved: dict[int, list[int] | None] = {len(asked): []}
    for start in range(len(asked) - 1, -1, -1):
        solved[start] = None
        for end in range(min(len(asked), start + longest), start, -1):
            found = _direct(asked[start:end], parts) if solved[end] is not None else None
            whole = (start, end) == (0, len(asked)) or found is not None and len(words(PAREN.sub("", parts[found]))) == end - start
            if found is not None and whole:
                solved[start] = [found, *solved[end]]
                break
    return solved[0] or None


# ── 원본에서 다시 쓰기 ──

@dataclass(frozen=True)
class Shape:
    """원본 항목의 꼴: 이름표, 모든 항목에 걸리는 앞말, 항목과 이음표가 번갈아 든 목록, 항목 뒤의 글."""
    label: str
    shared: str
    parts: list[str]
    end: str


def shape_of(original: str) -> Shape | None:
    """목록으로 묻는 항목의 꼴. 한 가지만 묻는 항목이면 None."""
    label = label_of(original)
    body, dash, after = original[len(label) + 2 if label else 0:].partition(DASH)
    head, paren = LAST_PAREN.match(body).groups()
    end = body[len(head):] + dash + after
    if SENTENCE.search(head):
        return None
    if "," in PAREN.sub("", head):                            # 파일 안내가 아닌 괄호는 마지막 항목에 딸린 안내다
        return Shape(label, "", JOINTS.split(head), end) if not paren or FILES.match(paren) else Shape(label, "", JOINTS.split(head + end), "")
    parts = WORD_JOINTS.split(head)
    if not any(joint.strip("· ") for joint in parts[1::2]):
        return None
    shared = next((words for words in SHARED if head.startswith(words)), "")
    return Shape(label, shared, [parts[0][len(shared):], *parts[1:]], end)


def _joint(parts: list[str], before: int, after: int) -> str:
    """떨어진 두 항목을 잇는 글. 사이에 쉼표가 있었으면 쉼표다."""
    between = parts[before + 1:after:2]
    return between[0] if len(between) == 1 or not any("," in joint for joint in between) else ", "


def whole_item(original: str, received: frozenset[str] = frozenset()) -> str:
    """받은 파일만 뺀 원본."""
    head, end = LAST_PAREN.match(original).groups()
    end = _without_files(end or "", received)
    return original if end == (LAST_PAREN.match(original)[2] or "") else head + (f" {end}" if end else "")


def _choose(line: Line, shape: Shape, find: Callable[[str, list[str]], list[int] | None]) -> set[int] | None:
    """줄인 글이 남긴 항목들의 자리. 한 조각이라도 알 수 없으면 None."""
    names, kept = shape.parts[::2], set()
    for part in line.parts:
        rest = " ".join(word for word in words(part) if not bare(word) & set(words(shape.shared)))
        found = find(rest, names) if rest else []
        if found is None:
            return None
        kept |= set(found)
    only_last = line.bare_label and any(" = " in joint for joint in shape.parts[1::2]) and kept <= {len(names) - 1}      # "문항 구성과 배점"
    return set(range(len(names))) if not kept or only_last else kept


def _chain(shape: Shape, kept: set[int], names: list[str]) -> str:
    """남긴 항목을 원본의 차례와 이음표로 이은 글."""
    order = sorted(kept)
    return names[order[0]] + "".join(_joint(shape.parts, before * 2, after * 2) + names[after] for before, after in zip(order, order[1:]))


def rebuild(line: Line, original: str, received: frozenset[str] = frozenset()) -> str | None:
    """남긴 항목만 원본에서 다시 쓴 글. 어느 항목인지 알 수 없으면 None."""
    shape = shape_of(original) if line.parts else None
    if not shape:
        return whole_item(original, received)
    names = shape.parts[::2]
    kept = _choose(line, shape, lambda part, every: _pick(words(part), every))
    if kept is None:
        return None
    if len(kept) == len(names):
        return whole_item(original, received)
    end = _without_files(shape.end.strip(), received) if FILES.match(shape.end.strip()) else shape.end
    alone = shape.label in LABEL_OFF_WHEN_LAST_ALONE and kept == {len(names) - 1}
    return (f"{shape.label}: " if shape.label and not alone else "") + shape.shared + _chain(shape, kept, names) + (f" {end.strip()}" if end.strip() else "")


def received_form(form: str, files: list[str]) -> str:
    """고친 꼴 뒤에 받은 파일을 이어 적은 것: "1: 차시, 교과서 쪽 PDF 받음", "6: 채점기준표 받음"."""
    told = ", ".join(f"{name} 받음" for name in files)
    return form + (": " if form.isdigit() else ", ") + told if told else form


def told_form(form: str, item: str, original: str) -> str:
    """요청 문장과 견준 알림의 고친 꼴: 파일 괄호를 빼고(도구가 붙임), item에서 이미 빠진 파일을 "받음"으로 적는다."""
    head, paren = LAST_PAREN.match(form).groups()
    files = file_names(original)
    form = head if paren and files and (FILES.match(paren) or not _known(words(paren), head)) else form
    return received_form(form, [name for name in files if item and name not in file_names(item)])


def same_words(word: str, original: str) -> list[str]:
    """고친 꼴에 있어야 하는 낱말들: 원본의 낱말이면 그대로, 뜻이 확실한 다른 이름이면 원본의 이름. 덧붙인 말은 빈 목록, 모르는 말은 그 말 그대로다."""
    if _known([word], original):
        return [word]
    for root in sorted(bare(word)):
        for other in SYNONYMS.get(root, ()):
            if len(_known(words(other), original)) == len(words(other)):
                return words(other)
    return [] if bare(word) & FILLERS else [word]


def _clauses(part: str, original: str) -> list[str]:
    """"학년과 수업 범위" -> 학년 | 수업 범위. 이음말로 이은 것은 저마다 묻는 말이다."""
    found: list[list[str]] = [[]]
    for word in words(part):
        root = re.sub(r"(?:이랑|랑|하고|이나|나|와|과)$", "", word)
        is_joint = word == "및" or root and root != word and word not in SYNONYMS and word not in words(original)          # "교과"의 "과"는 이음말이 아니다
        found[-1] += [] if word == "및" else [root if is_joint else word]
        found += [[]] if is_joint else []
    return [" ".join(clause) for clause in found if clause]


def asked_words(part: str, original: str) -> list[list[str]] | None:
    """한 조각이 묻는 원본의 낱말들 (이음말로 이은 말마다). 모르는 말이 하나라도 있으면 None.

    덧붙인 말만 있으면 무엇을 묻는지 모르는 것이다. "복습할 범위"만은 단원과 차시를 묻는 말로 본다."""
    asked = []
    for clause in _clauses(part, original):
        same = [same_words(word, original) for word in words(clause)]
        found = [word for every in same for word in every]
        ranged = any(RANGE_WORD in bare(word) for word in words(clause)) and not added_words(" ".join(RANGE_ITEMS), original)
        if added_words(" ".join(found), original) or not found and not ranged:
            return None
        asked.append(found or list(RANGE_ITEMS))
    return asked


def _meant(part: str, names: list[str], told: frozenset[str]) -> list[int] | None:
    """고친 꼴에 쓸 자리: 원본의 낱말이거나 뜻이 확실한 낱말이면 그 항목. 모르는 낱말이 하나라도 있으면 None."""
    asked, kept = asked_words(part, " ".join(names)), []
    for found in asked or []:
        found = [word for word in found if word not in told] if found == list(RANGE_ITEMS) else found
        picked = _pick(found, names)
        if picked is None:
            return None
        kept += picked
    return kept or None


def _meant_items(text: str, original: str, told: frozenset[str]) -> set[int] | None:
    """줄인 글이 묻는 항목들의 자리. 읽지 못한 말이 하나라도 있으면 None."""
    shape, line = shape_of(original), read_line(text, original)
    parts = tuple(part for part in line.parts if not (match_file(part, file_names(original)) and added_words(part, PAREN.sub("", original))))          # 파일 안내는 도구가 붙인다
    if not shape or label_of(original) == TYPE_LABEL or not parts or _unread_parens(text, original):
        return None
    names = [PAREN.sub("", name) for name in shape.parts[::2]]
    notes = " ".join(PAREN.findall(original))
    extra = [word for paren in PAREN.findall(text) if not has_mark(paren) for word in words(paren) if added_words(word, notes) and not bare(word) & (FILLERS | told)]
    return _choose(replace(line, parts=(*parts, *extra)), shape, lambda part, every: _meant(part, every, told))


def _items_form(number: int, kept: set[int], original: str) -> str:
    shape = shape_of(original)
    return f"{number}: {_chain(shape, kept, [PAREN.sub('', name) for name in shape.parts[::2]])}"


def fixed_form(number: int, text: str, original: str, told: frozenset[str] = frozenset()) -> str:
    """알림에 보일 고친 꼴. AI가 물으려던 것보다 덜 묻지 않는다: 읽지 못한 말이 하나라도 있으면 줄이지 않고 번호 전체를 권한다.

    읽은 것만 남겼더니 "영역별 배점"이 사라지고 "단원"을 적은 줄에서 단원명이 빠졌다 (r47 검토, 2026-12-18). told는 교사가 말한 것으로 보이는 항목이다."""
    kept, line = _meant_items(text, original, told), read_line(text, original)
    whole = kept is None or len(kept) == len(shape_of(original).parts[::2])
    return received_form(str(number) if whole else _items_form(number, kept, original), [name for name in file_names(original) if name in line.received])


def understood(text: str, original: str, told: frozenset[str] = frozenset()) -> str:
    """줄인 글의 모든 말이 원본의 어느 항목인지 확실할 때 그 항목들. 하나라도 모르면 빈 글.

    "복습할 범위", "과목"처럼 뜻이 하나뿐인 말은 되돌려 보내지 않고 바로 원본의 글로 낸다."""
    kept, line = _meant_items(text, original, told), read_line(text, original)
    return "" if kept is None or line.unknown or line.maybe else _items_form(0, kept, original).partition(": ")[2]


def _unread_parens(text: str, original: str) -> bool:
    """괄호에 원본에도 없고 뜻도 모르는 말이 있는가 ("(단원 전체인지 일부인지)")."""
    return any(not bare(word) & (set(SYNONYMS) | FILLERS) for paren in PAREN.findall(text) if not has_mark(paren) for word in added_words(paren, original))


# 여러 항목 번호 (answer_said._missing_parts가 쓴다)
def asked_part(item: str, name: str, hint: str) -> bool:          # AI가 그 항목을 물었다. 숫자 자리는 ○로 쓴다 ("총 ○문항"); "영역별 점수"는 그 합인 총점과 영역 수도 묻는다
    name = PAREN.sub("", name).strip()
    return name in item or bool(re.search(hint.replace(r"\d\s?", "[\\d○]\\s?"), item) or re.search(r"영역별\s?(?:배점|점수)", item) and name.startswith(("총점", "평가 영역 수")))


_WHOLE_FIX = {("course-plan", 5)}          # "배정해 안내한 시간"처럼 지우면 뜻이 흐려진다
def whole_form(source: Source, number: int, missed: list[str]) -> str:
    """통째로 뺀 번호의 고친 꼴: 빠진 항목만 남긴다 ("10문제 정도"면 총 문항 수를 뺀 2번). 지우면 뜻이 흐려지는 번호는 번호 전체."""
    shape = shape_of(source.ask.items[number - 1])
    names = [name.strip() for name in shape.parts[::2]] if shape and (source.skill, number) not in _WHOLE_FIX else []
    if not names or len(missed) == len(names):
        return str(number)
    text = ""
    for index, name in enumerate(names):
        if name in missed:
            text += (shape.parts[2 * index - 1] if index and names[index - 1] in missed else ", ") if text else ""
            text += name
    return f"{number}: {shape.label + ': ' if shape.label else ''}{shape.shared}{text}{shape.end}"
