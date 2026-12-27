"""파일을 만드는 일곱 스킬의 답변을 짠다 (answer_build.py가 부름). 표준 라이브러리만 쓴다."""

from __future__ import annotations

import importlib
import re
from pathlib import Path

from answer_draft import REASON_MIN, Draft, Fact, FileFacts, body_problems, bulleted, list_items
from answer_files import MARK, Place
from answer_notes import say
from answer_questions import ASK_YEAR, ASKS_IN_RESULT, FORM_GIVEN, PLAN, front_notices, question_block, use_of, year_problem
from answer_rules import CHECKS, DEFAULTS, RESULT, default_problem
from answer_said import SAID
from answer_reading import slide_count
from answer_sources import Source

_KINDS = r"\.(?:hwpx|hwp|pptx|xlsx|docx|pdf|html?)"
QUOTED_FILE = re.compile(rf"`([^`\n]+{_KINDS})`", re.I)
EXAMPLE_FILE = re.compile(rf"`[^`\n]+{_KINDS}`(?=\s?(?:처럼|같은|같이))", re.I)     # "`1학년_학습지.hwpx`처럼 바꾸셔도 됩니다"
_NAME = r"\s`'\"()\[\]<>,|*:;/\\"
BARE_FILE = re.compile(rf"(?<![^{_NAME}])[^{_NAME}]+{_KINDS}(?![A-Za-z0-9])", re.I)      # 이름의 첫 글자에서만 찾는다 (긴 글에서 느려지지 않게)
GIVEN_FILE = re.compile(r"`([^`\n]+)`|([^`,:*\n]+?\.[A-Za-z0-9]{2,5})(?=\s*(?:[,:(]|\s[-–]\s|$))")
LINK = re.compile(r"https?://\S+")
PLACE_NUMBERS = re.compile(r"[ \t]*\(자리\s*([\d\s,\-~]+)\)")
CHECK_MARK = re.compile(r"^[`*]{0,2}\[확인 필요\][`*]{0,2}\s*:?\s*")
MARK_MEANING = re.compile(rf"[`'\"‘“]?{MARK.pattern}[`'\"’”]?\s?(?:(?:은|는|라고|이라고|로|가|이)\s|표시)")          # 표시의 뜻을 적은 글
FOR_STUDENTS = re.compile(r"(?:학생|친구|모둠|아이)[^.]{0,30}(?:적|쓰|씀|쓸|채우|채울|답하|고르|표시|그리|기록|붙이)|(?:적|쓰|채우|답하)는\s(?:빈칸|칸|자리)")          # 학생이 채우는 칸
TO_FILL = re.compile(r"질문|물음|물었|물어|여쭤|모름|미정|나중|안 정|못 정|확인\s?(?:필요|전|해)|(?:선생님|교사|학교)[이가]?\s[^.]{0,12}(?:정|채|적|넣|확인)")          # 이런 까닭이면 채울 칸이라는 뜻이다
VALUE_NAME = re.compile(r"(?:총점|배점|만점|기본\s?점수|반영\s?비율|미제출|미참여|결시|장기\s?결석|제출\s?(?:일|기한)|마감|학교\s?이름|학교명)[^○\n]{0,12}○")
NOT_A_VALUE = re.compile(r"보기|○\s?표|맞으면|맞는 것에|도형|기호|정답|문제의|문제 속|학생이 아니라")          # ○가 빈칸이 아니라 글의 일부라는 까닭
MAX_DIGITS = 9
PLAN_MOVE = "학교 양식으로 옮겨야 합니다."           # 양식 없이 만든 평가계획 (rubric-request-details.md "1절 요약 줄")
NO_PLACES = ("기본값", "질문", "본문", "있으면", "성취기준 후보")      # 자리 번호를 적을 수 없는 칸


def _told_files(body: str, known: tuple[str, ...]) -> set[str]:
    """글에 나온 파일 이름. `학습지.hwpx`와 `교사용 학습지.hwpx`를 섞지 않게 전체가 같은 이름부터 찾는다."""
    body = LINK.sub(" ", body)
    examples = {name.strip("`") for name in EXAMPLE_FILE.findall(body)} - set(known)
    body = EXAMPLE_FILE.sub(lambda match: " " if match.group().strip("`") in examples else match.group(), body)
    told = {name.replace("\\", "/").rsplit("/", 1)[-1] for name in QUOTED_FILE.findall(body)}
    body = QUOTED_FILE.sub(" ", body)
    for name in sorted(known, key=len, reverse=True):
        body, count = re.subn(rf"(?<![\w.\-]){re.escape(name)}(?![A-Za-z0-9])", " ", body)
        told |= {name} if count else set()
    return told | set(BARE_FILE.findall(body))


def _received(text: str) -> tuple[str, ...]:
    """"받은 파일" 칸의 이름들. 목록 기호, 쉼표 나열, 이름 뒤의 설명을 받는다."""
    lines = [re.sub(r"^[-*•]\s+", "", line.strip()) for line in text.splitlines()]
    return tuple(dict.fromkeys((quoted or bare).strip() for line in lines for quoted, bare in GIVEN_FILE.findall(line)))


def _file_problems(body: str, draft: Draft) -> list[str]:
    """본문의 파일 이름은 만든 파일(--files)이거나 교사가 올린 파일("받은 파일" 칸)이어야 한다."""
    received = _received(draft.get("받은 파일"))
    told = _told_files(body, (*draft.names, *received))
    problems = [say("file_not_given", name=name) for name in sorted(told - {*draft.names, *received})]
    return problems + [say("file_not_told", name=name) for name in draft.names if name not in told]


def _numbers(text: str, last: int) -> tuple[set[int], list[str]]:
    """"1, 3-5" -> {1, 3, 4, 5}와, 1~last 밖의 번호. 범위는 있는 자리 안에서만 펼친다."""
    found, outside = set(), []
    for first, end in re.findall(r"(\d+)(?:\s*[-~]\s*(\d+))?", text):
        ends = [int(number[:MAX_DIGITS]) for number in (first, end or first)]
        outside += [str(number) for number in ends if not 1 <= number <= last]
        found |= set(range(max(1, min(ends)), min(last, max(ends)) + 1))
    return found, list(dict.fromkeys(outside))


def _is_marked(place: Place) -> bool:
    """파일에 "[확인 필요]"라고 적어 둔 빈칸인가. "`[확인 필요]`는 채울 칸입니다"처럼 표시의 뜻을 적은 글은 아니다."""
    return bool(MARK.search(MARK_MEANING.sub("", place.text)))


def _value_place(draft: Draft, match: re.Match) -> Place | None:
    """"총점 ○점"처럼 교사가 정할 값의 이름이 적힌 자리를, 학생이 채우는 칸이나 보기 글이라는 까닭 없이 뺀 것."""
    numbers = _numbers(match[1], len(draft.places))[0]
    if FOR_STUDENTS.search(match[2]) and len(numbers) == 1:          # 범위로 묶으면 그 안의 총점까지 학생 칸이 된다. 값 자리는 번호 하나로 따로 적는다
        return None
    value = next((place for place in draft.places if place.number in numbers and VALUE_NAME.search(place.text)), None)
    return None if value and NOT_A_VALUE.search(match[2]) and NOT_A_VALUE.search(value.text) else value          # "보기"라는 까닭은 그 자리의 글에도 보기가 있을 때만 받는다


def _excused(draft: Draft) -> tuple[list[str], list[str]]:
    """'자리 아님' 칸: 값 자리처럼 보이지만 아닌 곳의 번호. "[확인 필요]"가 적힌 칸은 뺄 수 없다.

    까닭만 적으면 빠졌더니 점수 칸 넷 가운데 셋이 확인 필요 목록 없이 나갔다 (r47 수행평가 6, 2026-12-18)."""
    numbers, problems = [], []
    marked = {place.number: place for place in draft.places if _is_marked(place)}
    for line in filter(str.strip, draft.get("자리 아님").splitlines()):
        match = re.match(r"^(?:-\s*)?([\d\s,\-~]+)\s*:\s*(.+)$", line)
        kept = sorted(_numbers(match[1], len(draft.places))[0] & set(marked)) if match else []
        if match and not kept and TO_FILL.search(match[2]) and not FOR_STUDENTS.search(match[2]):
            problems.append(say("place_to_fill"))
        elif match and (value := _value_place(draft, match)):
            problems.append(say("place_value", place=value.line(), number=value.number))
        elif match and len(match[2].strip()) >= REASON_MIN:
            problems += [say("place_marked", place=marked[number].line(), number=number) for number in kept]
            numbers.append(match[1])
        else:
            problems.append(say("place_excuse"))
    return numbers, problems


def _check_items(draft: Draft) -> tuple[list[str], list[str]]:
    """확인 필요 칸의 항목: 자리 번호와 손으로 붙인 표시를 떼고 [확인 필요]를 붙인다."""
    items, problems = list_items(draft.get("확인 필요"), "확인 필요")
    plain = [CHECK_MARK.sub("", PLACE_NUMBERS.sub("", item)).strip() for item in items]
    problems += [say("empty_check", number=number) for number, item in enumerate(plain, 1) if not re.search(r"\w", item)]
    return ["- [확인 필요] " + item for item in plain], problems


def _unnamed(draft: Draft, item: str) -> list[Place]:
    """여러 자리를 묶은 항목에서, 어떤 자리의 이름은 항목의 글에 있는데 이름이 없는 값의 자리. "학교 이름 (자리 1-5)"이 총점과 제출일까지 덮으면 교사가 모른다."""
    covered = _numbers(" , ".join(PLACE_NUMBERS.findall(item)), len(draft.places))[0]
    if len(covered) < 2:
        return []
    told = {word[:2] for word in re.findall(r"[가-힣]{2,}", PLACE_NUMBERS.sub("", item))}
    names = {place: {word[:2] for word in re.findall(r"[가-힣]{2,}", place.text)} for place in draft.places if place.number in covered}
    return [place for place, own in names.items() if not told & own and (VALUE_NAME.search(place.text) or _is_marked(place))]          # "빈칸 (자리 1-5)"처럼 이름 없이 묶어도 값 자리는 이름을 적는다


def _place_problems(draft: Draft) -> tuple[list[str], bool]:
    """파일의 자리와 확인 필요 항목을 하나하나 짝짓는다. (문제, 자리 목록을 보일까)."""
    excused, problems = _excused(draft)
    used, unknown = _numbers(" , ".join([*excused, *PLACE_NUMBERS.findall(draft.get("확인 필요"))]), len(draft.places))
    missing = [place for place in draft.places if place.number not in used]
    problems += [say("place_missing", place=place.line(), number=place.number) for place in missing]
    problems += [say("place_shared", place=place.line(), number=place.number) for item in draft.get("확인 필요").splitlines() for place in _unnamed(draft, item)]
    return problems + [say("place_unknown", number=number) for number in unknown], bool(missing or unknown)


def _stray_places(draft: Draft) -> list[str]:
    return [say("place_outside", name=name) for name in NO_PLACES if PLACE_NUMBERS.search(draft.get(name))]


def _checks_block(checks: list[str]) -> list[str]:
    return [f"**{CHECKS}**\n" + "\n".join(checks)] if checks else []


def _under_file(body: str, name: str, notes: list[str]) -> str:
    """파일을 알린 줄 바로 아래에 안내를 넣는다. 목록이면 그 항목 안에, 표나 문단이면 그 묶음 뒤에 둔다."""
    lines = body.splitlines()
    place = next((index for index, line in enumerate(lines) if name in line), None)
    notes = [note for note in notes if note not in body]
    if place is None or not notes:
        return body
    listed = bool(re.match(r"\s*(?:[-*]|\d+\.)\s", lines[place]))
    end = place + 1
    while end < len(lines) and lines[end].strip() and (not listed or re.match(r"\s+(?![-*]\s|\d+\.\s)", lines[end])):
        end += 1
    indent = " " * (len(lines[place]) - len(lines[place].lstrip()) + 2)
    return "\n".join([*lines[:end], *([indent + note for note in notes] if listed else ["", *notes]), *lines[end:]])


SCORES = re.compile(r"\d\s?점(?!검)|배점|총점|만점|기본\s?점수|점수\s?(?:환산|기준|분포|합계)|\(\s?\d{1,3}\s?\)|최고\s?\d|합\s?\d|\d\s?점?\s?만점")          # 점수를 쓰지 않는 초등 표(단계 이름만)에는 배점 안내가 맞지 않는다 (r48 바127)


STAGES = re.compile(r"잘함|노력\s?(?:요함|필요)|미도달|도달함|단계\s?이름")
# 점수가 있을 수 있는 다른 꼴: "점수" 낱말("점수 없음"은 아님), 환산, 숫자만 든 표 칸, 단계 이름 바로 뒤의 숫자 ("잘함 3"). 하나라도 있으면 전처럼 안내를 붙인다
NO_SCORE = re.compile(r"(?:총점|배점|점수)?\s?[:：]?\s?점수\s?(?:는|를|가)?\s?(?:없음|없이|없다|없어요|없습니다|매기지\s?않[음는아]|주지\s?않[음는아])")          # "총점: 점수 없음"
MAYBE_SCORES = re.compile(r"점수(?!\s?(?:는|를|가)?\s?(?:없|안|매기지|주지))|환산|\|\s*\d{1,3}(?:\.\d)?\s*(?=\|)|(?:잘함|보통|노력\s?요함|우수|미흡|도달)\s?[:(]?\s?\d")


def _stages_only(draft: Draft) -> bool:
    """점수 없이 단계 이름만 쓰는 표인가. 답변이 "점수 없음"이라고 밝히고, 단계 이름이 있고, 그 밖에 점수일 수 있는 말이 하나도 없을 때만 그렇게 본다 (모르면 안내를 붙인다)."""
    text = "\n".join(draft.get(name) for name in ("본문", "기본값", "확인 필요"))
    rest = NO_SCORE.sub(" ", text)
    return rest != text and bool(STAGES.search(text)) and not SCORES.search(rest) and not MAYBE_SCORES.search(rest)


PLAN_VALUES = (("학기 반영비율", re.compile(r"반영\s?비율|학기\s?반영"), True), ("평가 시기", re.compile(r"(?:평가|실시|시행)\s?시기|시기\s?[:：`\[○(]|\d\s?학기\s?\d{1,2}\s?주|\d{1,2}월\s?(?:\d\s?주|초|중순|말|\d{1,2}\s?일)|\d{1,2}월에"), False))


DATE = r"(?:\d{4}년\s?)?\d{1,2}월\s?\d{1,2}\s?일"
TODAY = re.compile(rf"오늘(?:은|이|\s?날짜[는인]?)?\s?({DATE})|{DATE}\s?(?=(?:을|를)?\s?기준)")          # 오늘 날짜와 "…일 기준"은 평가 시기가 아니다


def plan_values(text: str, scored: bool) -> list[str]:
    """채점기준표 답변이 말하지 않은 학교 값. 반영비율은 점수가 있을 때만 본다 (rubric SKILL.md 1절, 12-22 전체 평가)."""
    return [name for name, shape, needs_score in PLAN_VALUES if not shape.search(text) and (scored or not needs_score)]


def _month_day(date: str) -> str:
    """해를 뺀 월일. 답변이 "5월 12일"처럼 해 없이 적어도 같은 날로 본다."""
    return re.sub(r"\d{4}년|\s", "", date)


def _plan_check(source: Source, draft: Draft) -> list[str]:
    if source.skill != "rubric" or MARK.search(draft.get("본문")) and not draft.get("확인 필요"):          # 빠진 목록을 알리는 검사를 가리지 않는다
        return []
    asked = draft.get("요청")
    today = {_month_day(found) for found in TODAY.findall(asked) if found}
    told = TODAY.sub(" ", "\n".join([*(draft.get(name) for name in ("본문", "기본값", "확인 필요", "질문")), asked]))
    told = re.sub(DATE, lambda found: " " if _month_day(found[0]) in today else found[0], told)          # 답변이 오늘 날짜를 다시 적은 곳
    missing = plan_values(told, not _stages_only(draft))
    return [f"- [확인 필요] {', '.join(missing)}: 이 답변에는 적지 않았습니다. 파일의 값이 학교 평가계획과 맞는지 확인해 주세요"] if missing else []


def _file_checks(draft: Draft) -> list[str]:
    """도구의 확인 안내를 답변에도 붙인다. AI가 같은 문장을 이미 옮겼으면 다시 넣지 않는다 (번호 없는 문장은 번호를 적은 문장이 있으면 넣지 않는다)."""
    return [f"- [확인 필요] {line}" for line in draft.checks if line.removeprefix("서술형 문항은 ") not in draft.get("확인 필요")]


def _with_notices(source: Source, draft: Draft, body: str, use: str, told: frozenset[str]) -> str:
    """스킬의 출력 절이 "그대로 덧붙인다"고 한 글. 본문에 이미 있으면 다시 넣지 않는다."""
    for name in draft.names:
        body = _under_file(body, name, source.slide_notices(name))
    ends = ([PLAN_MOVE] if use == PLAN and FORM_GIVEN not in told else []) + ([source.rubric_line] if source.rubric_line and not _stages_only(draft) else [])
    return "\n\n".join([body, *(line for line in ends if line.rstrip(".") not in body)])


ORDER_PREVIEW_MARK = "**선지 순서 기준**"         # answer_file_values.ORDER_PREVIEW_TITLE의 앞머리. 그 모듈은 hwpx 스킬 묶음에만 들어 가져오지 않는다
FACT_MODULE = "answer_file_values"          # hwpx를 만드는 스킬의 문서가 언급해 그 묶음에만 든다 (수업 PPT 묶음은 파일 200개 상한)
FACT_SKILLS = ("assessment-items", "lesson-plan", "course-plan", "unit-design", "rubric")
FACTS_TITLE = "**도구가 파일에서 확인한 값**"
PREVIEW_TITLE = "**문항 미리보기** (도구가 시험지 순서대로 읽음)"
FILE_LIST = re.compile(r"^\*\*만든 파일")
OWN_PREVIEW = re.compile(r"^\s*(?:#+\s*|\*\*)?\s*(?:문항\s?)?미리\s?보기")
TABLE_HEAD = re.compile(r"^(?=[^\n]*\|\s*문항\s*\|)(?=[^\n]*\|\s*정답\s*\|)\s*\|[^\n]*\|\s*\n\s*\|[\s:|-]+\|", re.M)          # 칸 이름이 "문항"과 "정답"인 표 머리와 구분 줄
MARKED = r"(?:만든|모두|총|파일은|파일에|시험지는|시험지에)\s?"          # main 결정 (2026-12-20): 이 말이 수 바로 앞에 붙은 경우만 견준다
WHOLE = re.compile(r"^\s*(?:[-*•]\s+|\d+\.\s+)?(?:\*\*)?(?:(?:문항\s?구성|구성|문항\s?수|총점|배점\s?합계|슬라이드|장\s?수|차시|시수)\s?\**\s?:\s?|(?:만든\s)?(?:파일|시험지|PPT|슬라이드|자료)[은는]\s)?$")
# 수 앞이 줄 첫머리(목록 기호, 위 이름표, "만든 시험지는")일 때만 파일 전체의 수로 본다. "선택형은 총 12문항", "1학기는 총 34시간"은 일부의 수다 (r56 검토)
PART_AFTER = re.compile(r"^\s?(?:가운데|중(?![가-힣])|씩|을|를)")          # "총 20문항 가운데", "총 2문항을 고쳤습니다"
UNITS = {"문항": r"(?:문항|문제)", "점": r"점(?!검)", "차시": r"차시", "시간": r"(?:시간|차시)(?!\s?(?:째|분))", "장": r"장(?![가-힣])"}
SPREAD_LINE = re.compile(r"정답\s?(?:번호\s?)?분포")
SPREAD = re.compile(r"([①②③④⑤])\s?:?\s?(\d+)\s?(?:개)?")


def file_facts(skill: str, paths: list[Path]) -> tuple[tuple[FileFacts, ...], str]:
    """만든 파일에서 도구가 읽은 값과 문항 미리보기 (r56). 읽을 수 없는 스킬·파일이면 빈 값 (지어 붙이지 않는다)."""
    try:
        if skill == "class-slides":
            return tuple(FileFacts(path.name, f"슬라이드 {count}장", (Fact(f"{count}장", "장", count),)) for path in paths if (count := slide_count(path))), ""
        return importlib.import_module(FACT_MODULE).file_facts(skill, paths) if skill in FACT_SKILLS and paths else ((), "")
    except Exception:          # 손본 파일의 뜻밖의 꼴로 읽기가 멈추면 값을 내지 않는다. 답변은 막지 않는다 (값을 짐작하지 않는 것과 같은 뜻)
        return (), ""


def file_checks(skill: str, paths: list[Path]) -> tuple[str, ...]:
    """서답형이 든 시험지의 확인 안내. 열지 못하는 파일은 앞의 scan_files가 오류로 알린다."""
    try:
        return tuple(importlib.import_module(FACT_MODULE).file_checks(skill, paths)) if skill == "assessment-items" and paths else ()
    except Exception:          # file_facts와 같다: 파일을 읽지 못해도 답변은 막지 않는다
        return ()


def _same(facts: tuple[FileFacts, ...], unit: str, kind: str = "") -> float | None:
    """여러 파일이 같은 단위에 같은 값을 줄 때만 그 값 (파일마다 다르면 본문의 수가 어느 파일 것인지 모른다)."""
    values = {fact.number for found in facts for fact in found.facts if fact.unit == unit and fact.kind == kind}
    return values.pop() if len(values) == 1 else None


def _shown(facts: tuple[FileFacts, ...], unit: str) -> str:
    return next(fact.text for found in facts for fact in found.facts if fact.unit == unit and not fact.kind)


def _fmt(value: float) -> str:
    return f"{value:g}"


def _whole_numbers(line: str, facts: tuple[FileFacts, ...]) -> list[str]:
    """줄 첫머리에서 "총·모두·만든·파일·시험지"가 붙은 수가 파일 전체의 값과 다른 곳."""
    problems = []
    for unit, shape in UNITS.items():
        found = _same(facts, unit)
        for match in re.finditer(rf"{MARKED}(\d+(?:\.\d+)?)\s?{shape}", line) if found is not None else ():
            if WHOLE.match(line[:match.start()]) and not PART_AFTER.match(line[match.end():]) and float(match[1]) != found:
                problems.append(say("fact_differs", said=match.group().strip(), found=_shown(facts, unit)))
    return problems


def _kind_numbers(line: str, facts: tuple[FileFacts, ...]) -> list[str]:
    """"총 15문항: 선택형 12문항 + 서답형 3문항"처럼 유형별 수의 합이 앞의 전체 수와 같은 나열에서, 파일에서 유형별로 읽힌 수와 다른 곳.

    파일의 서답형은 선택형이 아닌 문항을 다 센다: 서술형·단답형·논술형이 함께 적힌 줄의 서답형은 견주지 않는다
    (지난 답변 199개에서 "서답형 1문항 + 서술형 1문항"을 파일의 서답형 2문항과 견줘 8개를 헛막았다)."""
    whole = next((match for match in re.finditer(rf"{MARKED}(\d+)\s?{UNITS['문항']}", line) if WHOLE.match(line[:match.start()])), None)
    kinds = re.findall(r"(선택형|서답형|서술형|단답형|논술형)\s?(?:\([^)]*\)\s?)?(\d+)\s?문항", line[whole.end():]) if whole else []
    if not kinds or sum(int(number) for _, number in kinds) != int(whole[1]):
        return []
    split = any(kind not in ("선택형", "서답형") for kind, _ in kinds)
    return [say("fact_differs", said=f"{kind} {number}문항", found=f"{kind} {_fmt(want)}문항") for kind, number in kinds
            if kind in ("선택형", "서답형") and not (split and kind == "서답형") and (want := _same(facts, "문항", kind)) is not None and float(number) != want]


def _spread(line: str, facts: tuple[FileFacts, ...]) -> list[str]:
    """정답 번호 분포 줄이 파일의 모든 번호를 적었을 때만 견준다 ("① 3개, ② 3개로 몰리지 않게 했습니다"처럼 일부만 적은 줄은 보지 않는다)."""
    marks = {mark: count for found in facts for mark, count in found.marks}
    told = {mark: int(count) for mark, count in SPREAD.findall(line)} if marks and len(facts) == 1 and SPREAD_LINE.search(line) else {}
    if not told or not set(marks) <= set(told) or all(told.get(mark, 0) == marks.get(mark, 0) for mark in {*told, *marks}):
        return []
    return [say("fact_differs", said=" ".join(f"{mark} {count}개" for mark, count in told.items()), found=" ".join(f"{mark} {count}개" for mark, count in marks.items()))]


def fact_problems(body: str, facts: tuple[FileFacts, ...]) -> list[str]:
    """본문의 수가 도구가 파일에서 읽은 값과 다른 곳 (main 결정 2026-12-20: 좁게 견주고, 헛막음이 나면 좁힌다)."""
    problems = [problem for line in body.splitlines() for problem in (*_whole_numbers(line, facts), *_kind_numbers(line, facts), *_spread(line, facts))]
    return list(dict.fromkeys(problems))


def facts_block(facts: tuple[FileFacts, ...]) -> list[str]:
    return [FACTS_TITLE + "\n" + "\n".join(f"- `{found.name}`: {found.shown}" for found in facts)] if facts else []


def with_preview(body: str, preview: str) -> str:
    """도구가 만든 문항 미리보기를 "만든 파일" 목록 앞에 넣는다 (스킬의 출력 순서: 요약 → 미리보기 → 검증 → 파일). 목록이 없으면 끝에."""
    if not preview:
        return body
    lines = body.splitlines()
    place = next((index for index, line in enumerate(lines) if FILE_LIST.match(line.strip())), len(lines))
    return "\n".join([*lines[:place], PREVIEW_TITLE, preview, "", *lines[place:]]).strip()


def own_preview(skill: str, body: str, draft: Draft) -> list[str]:
    """문항 출제의 미리보기는 도구가 시험지에서 읽어 붙인다. AI가 쓴 미리보기는 시험지 순서와 어긋날 수 있다 (r53 문항 1)."""
    if skill != "assessment-items" or not draft.preview:
        return []          # 도구가 미리보기를 만들지 못했으면(옛 꼴, 시험지가 둘) 막지 않는다: 막으면 답변에 미리보기가 없게 된다
    return [say("own_preview")] if any(OWN_PREVIEW.match(line) for line in body.splitlines()) or TABLE_HEAD.search(body) else []


OWN_ORDER = re.compile(r"^\s*(?:[-*]\s*)?(?:#+\s*)?(?:\*\*)?\s*선지\s?(?:배열\s?)?순서(?:\s?기준)?\s*(?:\*\*)?\s*[:：(]")


def own_order_basis(skill: str, body: str, draft: Draft) -> list[str]:
    """선지 순서의 근거는 도구가 정답및채점기준에서 읽어 붙인다. AI가 쓴 "선지 순서:" 줄은 도구의 기준과 어긋날 수 있다 (바147)."""
    if skill != "assessment-items" or ORDER_PREVIEW_MARK not in draft.preview:
        return []          # 도구가 붙이지 못했으면(옛 꼴) 막지 않는다
    return [say("own_order_basis")] if any(OWN_ORDER.match(line) for line in body.splitlines()) else []


def document_guide(source: Source, draft: Draft) -> tuple[list[str], list[str]]:
    """성취기준 조회, 이어지는 물음처럼 파일도 질문 목록도 없는 답변."""
    body = draft.get("본문")
    checks, problems = _check_items(draft)
    problems += body_problems(body, draft) + _stray_places(draft) + _file_problems(body, draft)
    problems += [say("guide_question")] if source.ask.first in body else []
    problems += [say("place_unknown", number=number) for number in _numbers(" , ".join(PLACE_NUMBERS.findall(draft.get("확인 필요"))), 0)[1]]
    return [body, *_checks_block(checks)], problems


def document_result(source: Source, draft: Draft) -> tuple[list[str], list[str], bool]:
    """파일을 만드는 스킬의 결과 답변. (글 묶음, 문제, 자리 목록을 보일까)."""
    body = draft.get("본문")
    defaults, problems = list_items(draft.get("기본값"), "기본값")
    checks, unfit = _check_items(draft)
    unmatched, shown = _place_problems(draft)
    problems += unfit + body_problems(body, draft) + _stray_places(draft) + unmatched + _file_problems(body, draft)
    problems += own_preview(source.skill, body, draft) + own_order_basis(source.skill, body, draft) + fact_problems(body, draft.facts)
    problems += year_problem(source, draft.sections, draft.today, RESULT)
    use, told, unfit_use = use_of(source, draft.sections)
    problems += unfit_use + default_problem(source, use, told, draft.sections.get(SAID, ""), draft.get("기본값"), draft.later)
    asked = []
    if source.skill in ASKS_IN_RESULT and (draft.get("질문") or draft.get("학년도") == ASK_YEAR):
        asked, wrong = question_block(source, draft.sections, draft.today, in_result=True)
        problems += [problem for problem in wrong if problem not in problems]
    elif draft.get("질문"):
        problems.append(say("ask_in_result"))
    blocks = front_notices(source, use, told, asking=False) + bulleted(DEFAULTS, defaults) + asked
    blocks.append(with_preview(_with_notices(source, draft, body, use, told), draft.preview))
    return blocks + facts_block(draft.facts) + _checks_block([*checks, *_plan_check(source, draft), *_file_checks(draft)]), problems, shown
