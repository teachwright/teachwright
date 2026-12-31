"""완성된 답변 글을 검사한다. make_answer.py의 조립 결과와 저장된 답변(--check)에 같은 규칙을 쓴다. 표준 라이브러리만 쓴다.

막는 것은 글만 보고 확실히 알 수 있는 것뿐이다: 첫 줄, 고정 문구, 제목, 차례, [확인 필요] 표시, 질문 번호와 문구, 이름 표기.
내용이 맞는지(문장의 뜻, 문항의 정답)는 보지 않는다.
조립할 때는 답변 종류를 받아(kind) 글을 보고 짐작하지 않는다. 짐작은 종류를 모르는 저장된 답변(--check)에서만 한다.
"""

from __future__ import annotations

import datetime
import functools
import importlib
import re

from answer_notes import say
from answer_private import private_kinds
from answer_sources import ASK_TEXT, YEAR_ASK_MONTHS, Source, SourceError

RESULT, ASK, GUIDE, NO_SENTENCE, REVISE = "결과", "질문", "안내", "문장 못 씀", "고침"          # 답변 종류
DEFAULTS, CHECKS = "기본값으로 정한 내용", "확인 필요"
RENAMED = {"제가 정한 기본값": DEFAULTS, "정한 기본값": DEFAULTS, "기본값": DEFAULTS, "가정한 내용": DEFAULTS,
           "확인할 것": CHECKS, "확인할 점": CHECKS, "확인이 필요한 것": CHECKS, "확인해 주세요": CHECKS, "확인 필요 목록": CHECKS}
STOP_FIRST = "학생 개인정보가 들어 있어 작업을 멈췄습니다. 아직 아무것도 쓰지 않았습니다."
STOP_AGAIN = "이 대화를 삭제하고, 개인정보를 지운 자료를 새 대화에서 다시 올려 주세요."
# 답변을 여는 작업 설명. 이 말로 끝나는 첫 줄은 책임 안내나 기본값보다 위에 올 수 없다
# 낱말 하나씩 더하지 않고 "만들·완성·작성·준비 + 했·하였·해 드렸·두었·는 중"으로 묶는다 (r55). 약속("만들어 드립니다")과
# 계획 내용("수업 시간에 완성합니다")은 작업 설명이 아니다 (지난 답변 첫 줄 524개에서 옛 목록과 갈린 줄 0)
PROCESS = re.compile(r"(?:만들|완성|작성|준비|정리|점검|구성|제작|수정|보완|마련)"
                     r"(?:했|하였|해\s?(?:드렸|두었|놓았|봤|보았|서)|하는\s?중|었|어\s?(?:드렸|두었|놓았|봤|보았)|는\s?중)"
                     r"|만들겠|점검하겠|만드는\s?중|정리해\s?드|정리합|마쳤|마쳐|마치고|마친|통과한 초안")      # "알려 주시면 보완하겠습니다"는 약속이다
HEADING = re.compile(r"^(?:#{1,6}\s+(?P<hash>.+?)|\*\*(?P<bold>[^*\n]+)\*\*:?)\s*$")
NUMBERED = re.compile(r"^(\d+)\. (.+)$")
BYTES = re.compile(r"\d+\s?자\s?/\s?[\d,]+\s?바이트")
NOT_COUNTED = re.compile(r"(?:글자 수|바이트)[^.\n]{0,20}세지 못")    # 스크립트를 돌리지 못해 세지 못한 답변에도 문장은 있다
# "[학생A, 홍길동]": 쉼표 뒤가 과목이 아니라 이름으로 보이는 이름표. 흔한 성으로 시작하는 세 글자만 본다 (과목과 동아리 이름에 쓰는 끝 글자는 뺀다)
_SURNAME = "김이박최정강조윤장임한오서신권황안송류전홍고문양손배백허유남심노하진구주우나민원천방현함변염여추도소석선설길연위표명왕금옥육맹탁편용봉"
_NOT_NAMES = "손글씨|송곳니|손수건|도자기|고구마|조각상|한글날|방과후|전시회|우주선|노래방|천연물|송편빚|김장체|민속놀|윤리와|정보화|조선사|고려사|백일장|한자어|한국어|한국화|한국사|문화재|한마음|고고학|이야기|신소재|조형물|임베디드|전통문|진로와|도서관|방송제|연구원|천문대|하모니|구기종|주제탐|나눔이|여행지|원예반|소프트|표현력|명심보|용돈기|봉사활|선거관|민주시|우리말|주말농|석고상|설명문|추론하|도덕적|현장체"
_PERSON = rf"(?!{_NOT_NAMES})(?:남궁|황보|선우|제갈|독고|[{_SURNAME}])\s?[가-힣][가-힣](?<![론학사과부반단팀패회극장어법관실술교육업작])"
_RECORD_WORD = r"세특|창체|행특|활동|특기사항|발달상황|종합의견"
# "[학생A, 홍길동]", "[학생A, 수학 세특, 홍길동]", "[학생A, 수학 세특 홍길동]": 쉼표나 세특 뒤가 과목이 아니라 이름으로 보이는 이름표.
# 흔한 성으로 시작하는 세 글자와 두 글자 성만 본다 (과목과 동아리 이름에 쓰는 끝 글자는 뺀다). 두 글자 이름("김민")은 과목과 가르지 못해 두지 않는다
NAME_LABEL = re.compile(rf"(?:\[|\*\*)\s*학생\s?[A-Z]+\d*\s*,\s*(?:[^\]\n*,]*(?:{_RECORD_WORD})\s*,?\s*)?{_PERSON}\s*(?:입니다|님|학생|(?:의\s*)?(?:세특|창체|행특|[가-힣]{{2}}\s?(?:세특|활동)))?\s*(?:\]|\*\*)")
PSEUDONYM = re.compile(r"(?<![가-힣])[가-힣]{2,4}\s?\((?:가명|임의 이름)\)")
YEAR_LINE = re.compile(r"이번 학년도\(.+다음 학년도\(.+\?")
CLASS_NUMBER = re.compile(r"\d\s?반|\d\s?번|학번")       # 이름(가명) 곁에 반·번호가 있으면 실제 학생 자료로 본다
STOP_MORE = re.compile(r"(?:나요|가요)\?|적어 주시면|^\s*```", re.M)
STOPPED = re.compile(r"(?:작업|작성)을\s*멈췄")
STOP_WHY = re.compile(r"개인정보|실명|이름|연락처|전화번호|학번|명단")
MAX_RECORD_CHECKS = 3
# 뺀 내용의 수상 표기: 수상·입상·상 이름·등수가 있을 때만 본다. "대회 참가"만 적은 설명은 수상이 아니다 (바72, main 결정 2026-12-18)
AWARD = re.compile(r"수상|상장|입상|우승|메달|(?<![가-힣])(?:금|은|동|장려|최우수|우수|대)상(?![가-힣])|(?<!\d)\d{1,2}\s?[위등](?![가-힣])")
STUDENT_WORK = re.compile(r"독후감|감상문|소감문|활동지|자기평가서|동료평가서|학생(?:의|이 쓴)? ?글|결과물")
WORDS = re.compile(r"[가-힣A-Za-z0-9○]+")
_PARTICLE = re.compile(r"(?<=[가-힣A-Za-z0-9])(?:이나|이|가|과|와|을|를|은|는|의|나)$")
_FRAGMENT_END = re.compile(r"([가-힣A-Za-z0-9○]+)\s*(?=[,.:;/()·+]|$)")
_JOINING = re.compile(r"(?:과|와|나|의|을|를|은|는)$")
_FENCE = re.compile(r"^\s*```")


def heading_of(line: str) -> str:
    """제목 줄이면 제목 글, 아니면 빈 글."""
    match = HEADING.match(line.strip())
    return (match["hash"] or match["bold"]).strip(" *:") if match else ""


def words(text: str) -> list[str]:
    return WORDS.findall(text)


@functools.lru_cache(maxsize=4096)
def bare(word: str) -> frozenset[str]:
    """낱말과, 끝 조사를 뺀 낱말. 같은 낱말을 여러 번 읽으므로 기억해 둔다 (긴 줄인 글에서 몇 초씩 걸렸다)."""
    return frozenset({word, _PARTICLE.sub("", word)})


def _joined(text: str) -> str:
    """수 뒤의 띄어쓰기를 붙인 글 ("1~2 쪽")."""
    return re.sub(r"(?<=[\d○]) +(?=[가-힣])", "", text)


def is_shortened(text: str, original: str) -> bool:
    """text가 original에서 낱말을 빼기만 한 글인가 (더하거나 차례를 바꾸면 아니다). 조사가 바뀐 것은 같은 낱말로 본다."""
    rest = iter(words(_joined(original)))
    return bool(words(text)) and all(any(bare(word) & bare(other) for other in rest) for word in words(_joined(text)))


def added_words(text: str, original: str) -> list[str]:
    """original에 없는 낱말. 비었는데 줄인 글이 아니면 차례를 바꾼 것이다."""
    known = set().union(*map(bare, words(_joined(original))))
    return [word for word in words(_joined(text)) if not bare(word) & known]


def cut_word(text: str, original: str) -> str:
    """뒷말을 빼고 남은 이음말 ("단원 차시 수와"). 원본에서도 그 자리에서 끝나는 낱말("교과, 과제"의 교과)은 아니다. 없으면 빈 글."""
    ends = set(_FRAGMENT_END.findall(original))
    return next((word for word in _FRAGMENT_END.findall(text) if _JOINING.search(word) and word not in ends), "")


def _pseudonym_problems(lines: list[str], strict: bool) -> list[str]:
    """학생부는 '이름(가명)'을 모두 막는다. 문서 스킬은 이야기 속 인물일 수 있어 반·번호가 함께 있을 때만 막는다."""
    found = [line for line in lines if PSEUDONYM.search(line)]
    if strict:
        return [say("pseudonym_record")] if found else []
    return [say("pseudonym_document")] if any(map(CLASS_NUMBER.search, found)) else []


def _outside_fences(text: str) -> list[str]:
    """코드 묶음(```) 안의 줄을 빈 줄로 바꾼 줄들."""
    lines, fenced = [], False
    for line in text.splitlines():
        mark = bool(_FENCE.match(line))
        lines.append("" if fenced or mark else line)
        fenced ^= mark
    return lines


def open_fence(text: str) -> bool:
    """열고 닫지 않은 코드 묶음이 있는가. 그 뒤의 제목과 표시를 읽지 못하게 된다."""
    return sum(bool(_FENCE.match(line)) for line in text.splitlines()) % 2 == 1


def _section(lines: list[str], title: str) -> tuple[int, int] | None:
    """제목 아래 줄의 범위 (제목 다음 줄, 다음 제목 줄)."""
    start = next((index for index, line in enumerate(lines) if heading_of(line) == title), None)
    if start is None:
        return None
    end = next((index for index in range(start + 1, len(lines)) if heading_of(lines[index])), len(lines))
    return start + 1, end


def _first_line_problems(text: str, lines: list[str], source: Source) -> list[str]:
    first = next((line.strip() for line in lines if line.strip()), "")
    if source.notice:
        if text.startswith(source.notice):
            return []
        if source.notice in text:
            return [say("notice_place")]
        return [say("notice_text")]
    if heading_of(first) != DEFAULTS and any(heading_of(line) == DEFAULTS for line in lines):
        return [say("defaults_place")]
    if first != source.ask.first and source.ask.first in lines:
        return [say("ask_place")]
    return [say("process")] if PROCESS.search(first) else []


def _question_problems(lines: list[str], source: Source, today: datetime.date | None) -> list[str]:
    """질문 번호와 문구. 학년도 질문은 따로 1번이어야 한다."""
    problems = []
    year = [line for line in lines if YEAR_LINE.search(line)]
    if year and not any(re.match(r"1\. 이번 학년도\(\d{4}학년도\) 자료인가요, 다음 학년도\(\d{4}학년도\) 자료인가요\?$", line.strip()) for line in year):
        problems.append(say("year_text"))
    if source.ask.first not in lines:
        return problems
    start = lines.index(source.ask.first) + 1
    if not year and source.asks_year and today and today.month in YEAR_ASK_MONTHS:
        problems.append(say("year_unasked"))
    numbers = []
    for line in lines[start:]:
        match = NUMBERED.match(line.strip())
        if match:
            numbers.append(int(match[1]))
        elif numbers and line.strip():
            break
    if numbers != list(range(1, len(numbers) + 1)):
        problems.append(say("ask_order"))
    return problems


def _heading_problems(lines: list[str]) -> list[str]:
    problems = []
    titles = [title for title in map(heading_of, lines) if title]
    for title in titles:
        right = RENAMED.get(title)
        if right and right not in titles:
            problems.append(say("title_name", title=title, right=right))
    return problems + [say("title_twice", title=title) for title in (DEFAULTS, CHECKS) if titles.count(title) > 1]


def _document_checks(lines: list[str], asks_only: bool) -> list[str]:
    """파일을 만드는 스킬의 확인 필요 목록: 맨 아래, 항목마다 [확인 필요]로 시작."""
    place = _section(lines, CHECKS)
    marked = any("[확인 필요]" in line for line in lines) and not asks_only     # 질문만 하는 답변은 표시를 설명할 뿐이다
    if place is None:
        return [say("checks_missing")] if marked else []
    start, end = place
    items = [line.rstrip() for line in lines[start:end] if line.strip()]
    items = [item.strip() for index, item in enumerate(items) if index == 0 or not item.startswith((" ", "\t"))]     # 들여 쓴 줄은 윗 항목의 일부다
    bare = [item for item in items if re.match(r"(?:[-*]|\d+\.) ", item) and not re.match(r"(?:[-*]|\d+\.) [`*]{0,2}\[확인 필요\]", item)]
    problems = [say("checks_bare", count=len(bare))] if bare else []
    problems += [] if items else [say("checks_empty")]
    return problems + ([say("checks_last")] if end < len(lines) else [])


REVISED = re.compile(r"^고치기 전 [\d,]+자|^고칠 곳이 없습니다\. 초안을 그대로 두었습니다\.|^지금 있는 사실로는 고칠 곳이 없습니다\.", re.M)          # 고친 답변에만 있는 줄 (answer_revise.py)


def _record_checks(text: str, lines: list[str], source: Source, has_sentences: bool, saved: bool = False, memo: str | None = None) -> list[str]:
    """학생부 답변: 마지막 한 줄, 확인 필요 3개 이내, 이름 표기, 학생 글 안내, 수상 표기. saved는 저장한 답변을 --check로 볼 때다 (문장도 다시 본다)."""
    problems = []
    if has_sentences and not text.rstrip().endswith(source.end_notice):
        problems.append(say("end_missing"))
    if not has_sentences and source.end_notice in text:
        problems.append(say("end_extra"))
    place = _section(lines, CHECKS)
    if place:
        items = [line for line in lines[place[0]:place[1]] if NUMBERED.match(line)]
        problems += [say("too_many_checks", count=len(items))] if len(items) > MAX_RECORD_CHECKS else []
        problems += [say("others_pass")] if has_sentences and "그 외 통과" not in text else []
    elif has_sentences and not REVISED.search(text):          # 고친 답변은 물을 것이 없으면 이 칸을 두지 않는다
        problems.append(say("record_checks"))
    if source.ask.first not in text and source.student_work and STUDENT_WORK.search(text) and source.student_work not in text:
        problems.append(say("student_text"))
    if source.skill == "behavior-record" and _award_detail(lines):
        problems.append(say("award_item"))
    saved_module = "answer_saved"          # 학생부 세 스킬에만 들어 있어 쓸 때만 부른다
    return problems + (importlib.import_module(saved_module).saved_problems(text, memo, source.skill) if saved and has_sentences else [])


def _award_detail(lines: list[str]) -> bool:
    """행특의 뺀 내용에서 항목 이름에 대회·수상을 '수상 실적'이 아닌 말로 적었는가."""
    place = _section(lines, "뺀 내용")
    names = [re.split(r"[:：]", line, maxsplit=1)[0] for line in lines[place[0]:place[1]]] if place else []
    return any(AWARD.search(name.replace("수상 실적", "").replace("수상실적", "")) for name in names)


def _stop_problems(text: str, source: Source) -> list[str]:
    plain = re.sub(r"^>\s?", "", text, flags=re.M)
    problems = [say("stop_notice")] if source.notice and source.notice in text else []
    problems += [] if plain.startswith(STOP_FIRST) else [say("stop_first")]
    problems += [] if STOP_AGAIN in plain else [say("stop_again")]
    return problems + ([say("stop_more")] if STOP_MORE.search(plain) else [])


def is_stop(text: str) -> bool:
    """저장된 답변이 개인정보 멈춤 안내인가. '노동자들이 작업을 멈췄다' 같은 글은 아니다."""
    return bool(STOPPED.search(text[:400]) and STOP_WHY.search(text[:400])) and not BYTES.search(text)


# "남은 단서는 없습니다"와 고친 목록("5번의 약한 단서가 됨 | 고침")은 걸리지 않는다
CLUE_LEFT = re.compile(r"단서(?:가|는|도|를)?\s?(?:(?:조금|일부|아직|하나|한 곳)\s)?(?:남아\s?있(?!지|는지|던)|남았(?!는지)|남겼|남겨\s?두|그대로\s?(?:두(?!지)|남))"
                       r"|\[확인 필요\][^\n:]{0,20}단서\s?:(?!\s*없)|약한 단서가 있|단서를[^\n.]{0,10}없애지 못")
CLUE_FIXED = re.compile(r"(?:바꿨|바꾸었|고쳤|고침|갈았|없앴|뺐|없었|없음|없습니다)[가-힣]*[.)]?\s*$")          # 고쳤거나 없다고 끝나는 문장


def _leaves_clue(line: str) -> bool:
    return any(CLUE_LEFT.search(one) and not CLUE_FIXED.search(one) for one in re.split(r"(?<=[.?!])\s+", line))


def _clue_problems(lines: list[str], source: Source) -> list[str]:
    """시험지는 단서를 남긴 채 내지 않는다 (SKILL.md "문항 간 단서 차단"). r62 문항 1 r5는 알고도 확인 필요에 적고 냈다."""
    if source.skill != "assessment-items":
        return []
    return [say("clue_left", line=line.strip()[:60]) for line in lines if _leaves_clue(line)][:1]


def check_answer(text: str, source: Source, today: datetime.date | None = None, later: bool = False, kind: str = "", memo: str | None = None) -> list[str]:
    """답변에서 찾은 문제. 빈 목록이면 통과. later는 책임 안내를 이미 낸 대화의 이어지는 답변, kind는 조립할 때 아는 답변 종류다.
    memo는 저장한 학생부 답변(--check)을 교사 메모와 대조할 때 준다."""
    text = text.replace("\r\n", "\n").strip()
    if not text:
        return [say("answer_empty")]
    lines = _outside_fences(text)
    problems = [say("answer_private", kind=name) for name in private_kinds(text, source.is_record)]
    problems += [say("entry_name")] if source.is_record and NAME_LABEL.search(text) else []
    if not kind and source.is_record and is_stop(text):
        return problems + _stop_problems(text, source)
    if not later:
        problems += _first_line_problems(text, lines, source)
    problems += [say("fence")] if open_fence(text) else []
    problems += _clue_problems(lines, source)
    problems += _pseudonym_problems(text.splitlines(), source.is_record) + _heading_problems(lines)
    problems += _question_problems(lines, source, today) if kind in ("", ASK, RESULT) else []
    if source.is_record:
        return problems + _record_checks(text, lines, source, kind in (RESULT, REVISE) if kind else bool(BYTES.search(text) or NOT_COUNTED.search(text)), saved=not kind, memo=memo)
    return problems + _document_checks(lines, kind == ASK if kind else source.ask.first in lines)


# ── 정기시험의 난이도 질문 ── 문구와 표는 references/ask-text.md에서 읽는다.
# 정기시험이면 교사가 난이도를 말하지 않은 한 늘 묻는다. AI가 번호로 고르게 하지 않고 도구가 넣는다 (사용자 결정 2026-12-27).

EXAM_USE, LEVEL_TOLD = "정기시험", "난이도 말함"
LEVEL, DEFAULT_LEVEL, TABLE_HEADING = "난이도: 쉽게, 보통", "난이도: 보통(", "## 난이도 표"
# 시험 전체의 난이도를 말한 것만 센다. "쉬운 개념 확인 문제도", "쉽게 설명해 줘"는 난이도를 말한 것이 아니다
LEVEL_SAID = re.compile(
    r"(?:쉽게|어렵게|평이하게|까다롭게)(?!\s*(?:설명|풀이|풀어|알려|이해|말해|써))|(?:어렵|쉽)지\s*않게|(?:쉬운|어려운|보통)\s*(?:시험|수준|편)(?:으로|로|이면)"
    r"|(?:쉬운|어려운|까다로운)\s*(?:문제|문항)\S{0,2}\s*(?:위주|중심|많이)|(?:어려운|쉬운)\s*(?:문제|문항)으?로|킬러\s*문|고난도"
    r"|난이도[^.,\n]{0,12}?(?:쉽|쉬|보통|중간(?!고사)|어려|어렵|높|낮|(?<!\S)[상중하](?=\s|으로|로|$)|\d+\s*(?:%|퍼|[:：/대]))"
    r"|평균\s*(?:점수\S?\s*)?\d{2}\s*점|\d\s*등급\S{0,2}\s*(?:가를|가르|구분|변별|컷|나눌)|변별|(?:어려움|보통|쉬움)\s*\d|(?<!\S)상\s*\d+\D{0,6}중\s*\d")


def level_said(said: str) -> bool:
    return bool(LEVEL_SAID.search(said))


def asks_level(use: str, told: frozenset[str], said: str, in_result: bool = False) -> bool:
    """난이도를 물을까. 요청에 난이도가 있으면 "난이도 말함"을 적지 않아도 묻지 않는다."""
    return use == EXAM_USE and not in_result and LEVEL_TOLD not in told and not level_said(said)


def told_problem(told: frozenset[str], said: str) -> list[str]:
    """요청에 난이도가 없는데 말했다고 적은 것. 그대로 두면 꼭 물어야 할 질문이 빠진다."""
    return [say("level_unsaid")] if LEVEL_TOLD in told and said.strip() and not level_said(said) else []


def level_item(source: Source) -> str:
    return source.quoted(ASK_TEXT, LEVEL)


def level_table(source: Source) -> str:
    """질문 목록 아래에 붙이는 표와 그 아래 설명."""
    found = re.search(rf"^{TABLE_HEADING}[^\n]*\n+((?:\|[^\n]*\n)+)\n([^\n]+)", source.read(ASK_TEXT), re.M)
    if not found:
        raise SourceError("ask-text.md에서 난이도 표를 찾지 못함")
    return f"{found[1].strip()}\n\n{found[2].strip()}"


def default_problem(source: Source, use: str, told: frozenset[str], said: str, defaults: str, later: bool) -> list[str]:
    """묻지 않고 바로 만든 정기시험 결과에 난이도를 보통으로 정했다는 줄이 있는가."""
    if later or not asks_level(use, told, said):
        return []
    line = source.quoted(ASK_TEXT, DEFAULT_LEVEL)
    return [] if line in re.sub(r"\s+", " ", defaults) else [say("level_default", line=line)]
