"""학생부 세 스킬의 답변을 짠다 (answer_build.py가 부름). 표준 라이브러리만 쓴다."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from answer_draft import REASON_MIN, Draft, body_problems, bulleted, list_items
from answer_evidence import NO_SOURCE, evidence_problems, table_rows
from answer_flow import flow_notes
from answer_left_out import fixed_left_out, told_again
from answer_memo_lines import _own_memo, missed
from answer_named import TABLE as COMPETENCY_TABLE, code_check, competency_check
from answer_notes import say
from answer_pages import GUIDE as PAGE_GUIDE, page_check, student_level
from answer_record import entry_text, has_new_sentences, has_plain_sentences, parse_entries, sentence_problems
from answer_askback import ANSWERS, ask_problems, sentence_questions
from answer_reading_word import REWORDED, SECTION as WORDS, allowed, closing_doubts, closing_problems, doubt_notes, ending_notes, link_questions, read_words, reworded_problems, untold_problems, without_closing, word_notes, word_problems
from answer_revise import read_old, revised
from answer_scene import KINDS, LINE_KINDS, LINES_NAME, SECTION_NAME, health_reason, read_cells, read_lines, scene_problems, shown_lines
from answer_rules import ASK, BYTES, CHECKS, DEFAULTS, MAX_RECORD_CHECKS, NO_SENTENCE, RESULT, REVISE, STUDENT_WORK
from answer_sources import RECORDS, Source, SourceError
from record_closing import BEHAVIOR, allow_outlook, made_up_future, without_outlook
from record_context import peer_traits, without_changes
from record_check import _ESSAY_LABEL, ITEMS, check_entry
from record_lint import lint, sentence_spans
from record_overlap import overlap

MATERIALS = ("교사 메모", "채점 기록", "학생 결과물", "학생부용 글", "없음")
TEACHER_RECORD = re.compile(rf"(?:{STUDENT_WORK.pattern})\s*(?:확인|점검|채점|검토)?\s*(?:메모|기록)")
NAME_PAIR = re.compile(r"^(?:-\s*)?([가-힣A-Za-z]{1,10})\s*(?:=|→|->)\s*(학생\s?[A-Z])$")
MEMO_PSEUDONYM = re.compile(r"(?<![가-힣])([가-힣]{2,4})\s?\((?:가명|임의 이름)\)")
# 학교 행사의 이름은 상의 이름이 아니다. 같은 줄에 상이나 등수가 있으면 막는다
_EVENT = r"(?:교내|학년|학급|반별|가을|봄|한마음)*(?:체육|합창|운동|축구|농구|배구|피구|족구|야구|티볼|풋살|탁구|배드민턴|줄넘기|줄다리기|계주|이어달리기|구기|스포츠|노래|장기\s?자랑|응원)"
_PRIZE = r"(?<![가-힣])(?:금|은|장려|최우수|우수)상(?=[^가-힣]|[을를은이의도과]|$)"
# 대회나 상의 이름. "교내 대회"처럼 종류만 말한 것은 이름이 아니다
AWARD_NAME = re.compile(rf"(?<![가-힣A-Za-z0-9])(?!(?:교내|교외|각종|모든|학교)(?:경시)?대회|경시대회|{_EVENT}대회)[가-힣A-Za-z0-9]+(?:대회|공모전|올림피아드)|{_PRIZE}")
EVENT_NAME = re.compile(rf"(?<![가-힣A-Za-z0-9]){_EVENT}\s?대회|(?<=\s)대회")
PLACED = re.compile(r"(?<!\d)\d{1,2}\s?[위등](?![가-힣]*급)|[일이삼]등|우승|입상|수상|동상|메달|상장|상을\s")


def _numbered(items: list[str]) -> list[str]:
    """번호를 매긴 확인 필요 목록."""
    if items == ["없음"]:
        return [f"**{CHECKS}**\n없음"]
    return [f"**{CHECKS}**\n" + "\n".join(f"{number}. {item}" for number, item in enumerate(items, 1))] if items else []


def _renamed(draft: Draft) -> tuple[dict[str, str], list[str]]:
    """교사가 밝힌 가명 -> 학생A. 메모에 '이름(가명)'이 있는데 적지 않았으면 막는다."""
    matches = [NAME_PAIR.match(line.strip()) for line in draft.get("바꾼 이름").splitlines() if line.strip()]
    names = {match[1]: match[2].replace(" ", "") for match in matches if match}
    problems = [] if all(matches) else [say("names_shape")]
    told = dict.fromkeys(MEMO_PSEUDONYM.findall(draft.memo or ""))
    missing = [name for name in told if name not in names]
    return names, problems + ([say("names_missing", count=len(missing))] if missing else [])


def _renamed_note(names: dict[str, str]) -> list[str]:
    """바꾼 것을 알리는 줄. 가명이라고 했어도 실제 이름일 수 있어 답변에 다시 쓰지 않는다."""
    return [f"받은 가명은 {', '.join(dict.fromkeys(names.values()))}로 적었습니다"] if names else []


def _names_left(text: str, names: dict[str, str]) -> list[str]:
    after = r"(?=(?:이|가|은|는|을|를|의|에게|도|와|과)?(?:[^가-힣]|$))"
    return [say("names_left", mark=mark) for name, mark in names.items()
            if re.search(rf"(?<![가-힣]){re.escape(name)}{after}", text)]


def _judged(body: str) -> tuple[dict[str, str], list[str]]:
    """'판단' 칸의 "말: 까닭"."""
    pairs = [line.strip().removeprefix("- ").partition(":") for line in body.splitlines() if line.strip()]
    short = [say("judged_reason", word=word.strip()) for word, _, reason in pairs if len(reason.strip()) < REASON_MIN]
    return {word.strip(" `'\""): reason.strip() for word, _, reason in pairs}, short


def _is_essay(line: str) -> bool:
    """'독후감: …다.'처럼 학생이 쓴 글이 든 줄인가. '독후감 발표: 책 내용을 요약함'은 교사의 메모다."""
    label = _ESSAY_LABEL.match(line)
    return bool(label and not re.search(r"[함음임됨]\.?\s*$", line[label.end():].strip()))


def _material_problems(draft: Draft) -> tuple[bool, list[str]]:
    """(학생 결과물을 받았나, 문제). 메모나 근거 표에 학생 결과물이 보이는데 적지 않았으면 막는다."""
    given = {name.strip() for name in re.split(r"[,\n]", draft.get("받은 자료")) if name.strip()}
    problems = [say("materials", names=", ".join(MATERIALS))] if not given or given - set(MATERIALS) else []
    # 확인 방식 칸("활동지 확인")과 메모 구절은 받은 자료가 아니므로 근거 자료 칸의 괄호 밖만 본다
    # "활동지 확인 메모"는 교사가 적은 기록이다
    sources = [TEACHER_RECORD.sub("", re.sub(r"\(.*\)|\"[^\"]*\"", "", row[-2])) for row in table_rows(draft.get("근거 표"))[1:] if len(row) > 2]
    seen = STUDENT_WORK.search(" ".join(sources)) or any(map(_is_essay, (draft.memo or "").splitlines()))
    if seen and not {"학생 결과물", "학생부용 글"} & given:
        problems.append(say("student_work"))
    return "학생 결과물" in given, problems


@dataclass(frozen=True)
class RecordParts:
    """학생부 답변에서 종류와 상관없이 쓰는 조각."""
    names: dict[str, str]
    lists: dict[str, list[str]]
    worked: bool
    absence: list[str]


def _record_parts(source: Source, draft: Draft) -> tuple[RecordParts, list[str]]:
    names, problems = _renamed(draft)
    lists = {}
    for title in ("기본값", "뺀 내용", "못 쓴 학생", "확인 필요"):
        lists[title], wrong = list_items(draft.get(title), title)
        problems += wrong
    if len(lists["확인 필요"]) > MAX_RECORD_CHECKS:
        problems.append(say("too_many_checks", count=len(lists["확인 필요"])))
    lists["뺀 내용"] = fixed_left_out(lists["뺀 내용"], source.skill, draft.memo or "") + _renamed_note(names)          # 종류 이름과 까닭은 도구가 정한 말로 (바152)
    worked, material = _material_problems(draft)
    if "장기결석 안내" in draft.sections and not source.absence:
        material.append(say("absence_skill"))
    elif draft.sections.get("장기결석 안내", "넣음") not in ("넣음", source.absence):
        material.append(say("absence_switch"))
    wanted = draft.get("장기결석 안내") or re.search(r"장기\s?결석", draft.get("못 쓴 학생"))
    return RecordParts(names, lists, worked, [source.absence] if wanted and source.absence else []), problems + material


NO_LIMIT_NOTE = "글자 수 제한을 적용하지 않았습니다. 학교에서 정한 기준이 있으면 알려 주세요. 그 기준에 맞추겠습니다."
ELEMENTARY_NAME = "성취수준 및 특기사항"


NOT_ELEMENTARY = re.compile(r"고등|중학|(?<![가-힣])[중고]\s?[1-3]|초\s?[1-6]\s?(?:학년)?\s?(?:때|학생들|동생|아이들)|초등학(?:교\s?때|생들)")


def _entry_level(labels: str, memo: str) -> str | None:
    """글자 수와 항목 이름을 정하는 학교급. 제목의 학년을 보고, 제목에 없으면 메모가 초등만 말할 때 초등이다. 메모의 "초6 때부터"는 지금 학년이 아니다."""
    level = student_level("", labels)
    if level or re.search(r"(?<![가-힣])(?:초|중|고)\s?[1-6]", labels):
        return level
    return "초" if student_level(memo, "") == "초" and not NOT_ELEMENTARY.search(memo) else None


def _elementary_notes(skill: str, draft: Draft, level: str | None, limited: bool) -> list[str]:
    """초등의 교과 항목 이름과, 글자 수 한도를 두지 않았다는 안내 (12-22 전체 평가, 세특 2와 창체 20)."""
    written = draft_text(draft)
    names = [f"초등학교의 교과 항목 이름은 '{ELEMENTARY_NAME}'입니다."] if skill == "subject-record" and level == "초" and ELEMENTARY_NAME not in written else []
    notes = names + ([] if limited or re.search(r"학교[^.\n]{0,15}기준", written) else [NO_LIMIT_NOTE])
    return [" ".join(notes)] if notes else []


# 학생이나 학부모에게 학생부에 쓸 글을 쓰게 하는 일을 말한 답변
_ITEM, _MADE = r"(?:학생부|세특|행특|창체|특기사항)", r"(?:쓰게|적게|작성하게|써서\s?내|적어\s?내|써\s?낸)"
RECORD_WRITING = re.compile(rf"학생부용\s?(?:글|요약|양식)|{_ITEM}[^.\n]{{0,40}}(?:(?:학생|학부모)[^.\n]{{0,20}}(?:{_MADE}|요구|받(?:으면|는\s?(?:것|일)|아서는|을\s?수))|(?:써서\s?내|적어\s?내|써\s?낸|쓰게\s?하|적게\s?하))|"
                            rf"(?:학생|학부모)[^.\n]{{0,30}}{_ITEM}[^.\n]{{0,30}}(?:{_MADE}|요구)")
USABLE = ("관찰 메모", "채점 기록", "동료평가서", "자기평가서", "수업산출물", "소감문", "독후감")
NO_ASKING = "학생부 서술형 항목에 쓸 글은 학생에게도 학부모에게도 요구하거나 받으면 안 됩니다."
USABLE_NOTE = ("근거로 쓸 수 있는 자료는 교사 관찰 메모, 채점 기록, 교육활동에서 교사 지도로 나온 동료평가서·자기평가서·수업산출물·소감문·독후감입니다.")


def _writing_note(draft: Draft, body: str) -> list[str]:
    """공통 규칙 2장의 안내에서 학부모나 자료의 범위가 빠졌으면 빠진 쪽만 정한 말로 붙인다 (12-22 전체 평가, 세특 9)."""
    if not RECORD_WRITING.search(body) and "학생부용 글" not in draft.get("받은 자료"):
        return []
    close = body.replace(" ", "")
    notes = ([] if "학부모" in body else [NO_ASKING]) + ([] if all(name.replace(" ", "") in close for name in USABLE) else [USABLE_NOTE])
    return [" ".join(notes)] if notes else []


def _memo_line_problems(draft: Draft, entries: list, checks: list[str], names: dict[str, str]) -> tuple[list[str], list[str]]:
    """(답변에 덧붙일 뺀 내용 줄, 문제). 소리 없이 빠진 메모 구절을 알린다 (2026-12-30 셋째 바퀴)."""
    items, problems = list_items(draft.get(LINES_NAME), LINES_NAME)
    memo = "\n".join(line for line in (draft.memo or "").splitlines() if not _is_essay(line))
    rows, wrong = read_lines(items, memo, [(_own_memo(memo, entry.label, names), entry.text) for entry in entries])
    problems += [say("memo_missed_shape", phrases="; ".join(wrong), kinds=", ".join(LINE_KINDS))] if wrong else []
    left_out = bool(draft.get("뺀 내용").strip())
    problems += [say("memo_missed_kind")] if not left_out and any(kind in KINDS for _, kind in rows) else []
    problems += scene_problems(draft.get(SECTION_NAME), entries, memo, checks, [phrase for phrase, _ in rows], names)
    cells, _ = read_cells(draft.get(SECTION_NAME), entries)
    told = "\n".join([*(cell.phrase for own in cells for cell in own), *(phrase for phrase, _ in rows)])
    found = missed(memo, [(entry.label, entry.text) for entry in entries], told, left_out, names, "\n".join(checks))
    if found:
        problems.append(say("memo_missed", phrases="; ".join(f'{"[까닭일 수 있음] " if one.is_why else ""}"{one.phrase}"' for one in found), kinds=", ".join(LINE_KINDS)))
    return health_reason(rows, cells) + shown_lines(rows), problems


def _question_problems(checks: list[str]) -> list[str]:
    """한 번호에 물음이 둘 이상이면 교사가 한마디로 답할 수 없다."""
    numbers = [str(number) for number, item in enumerate(checks, 1) if len(re.findall(r"[?？](?=\s|$)", item)) > 1]
    return [say("two_questions", numbers=", ".join(numbers))] if numbers else []


def peer_problems(told: str) -> list[str]:
    """문장 밖에 실린 다른 학생의 단서. 문장에서 지워도 근거 표로 다시 나온다."""
    found = dict.fromkeys(told[start:end] for start, end in peer_traits(told))
    return [say("peer_told", words=", ".join(f'"{word}"' for word in found))] if found else []


def _record_result(source: Source, draft: Draft) -> tuple[list[str], list[str]]:
    """문장을 낸 학생부 답변."""
    if not (draft.memo or "").strip():
        return [], [say("memo_missing")]
    parts, problems = _record_parts(source, draft)
    entries, misshapen = parse_entries(draft.get("문장"))
    judged, unsaid = _judged(draft.get("판단"))
    level = _entry_level(" ".join(entry.label for entry in entries), draft.memo or "")
    limit = None if draft.no_limit or draft.limit_bytes or (level == "초" and not draft.limit) else (draft.limit or ITEMS[RECORDS[source.skill]])
    results = [check_entry(entry.text, draft.memo, limit, draft.limit_bytes, entry.label) for entry in entries]
    readings, unread = read_words(draft.get(WORDS), entries, draft.memo)
    results = [allowed(result, entry, readings.of(entry.label), source.skill) for entry, result in zip(entries, results)]
    own = {entry.label: _own_memo(draft.memo, entry.label, parts.names) for entry in entries}
    problems += unread + word_problems(readings, entries, own, own, draft.get(REWORDED)) + reworded_problems(draft.get(REWORDED), without_closing(readings, entries, source.skill), own) + closing_problems(readings, entries, own, draft.get(REWORDED), source.skill) + untold_problems(entries, readings, own)
    results = [{**result, "lint": without_changes(entry.text, result["lint"])} for entry, result in zip(entries, results)]
    behavior = source.skill == BEHAVIOR          # 행발은 어떤 학생인지 맺는 전망을 쓸 수 있다
    results = [allow_outlook(result, entry.text) for entry, result in zip(entries, results)] if behavior else results
    problems += [say("closing_future", label=entry.label, words=", ".join(future)) for entry in entries if behavior and (future := made_up_future(entry.text, own[entry.label]))]
    asked = [replace(entry, text=without_outlook(entry.text)) for entry in entries] if behavior else entries
    asks = [question for entry in asked for question in sentence_questions(entry, sentence_spans(entry.text))] + link_questions(draft.get(REWORDED), readings, own)
    problems += ask_problems(draft.get(ANSWERS), asks)
    extra, table = draft.get("더 알릴 것"), draft.get("근거 표").strip()
    problems += peer_problems("\n".join([table, extra, *parts.lists["확인 필요"], *parts.lists["뺀 내용"], *parts.lists["기본값"]]))
    problems += misshapen + unsaid + body_problems(extra, draft)
    checked = [sentence_problems(entry, result, judged, draft.memo or "") for entry, result in zip(entries, results)]
    problems += _label_problems(entries) + _same_problems(entries, parts.lists["확인 필요"])
    problems += _prize_problems(source.skill, [entry.text for entry in entries], parts.lists["확인 필요"], draft.memo or "")
    problems += _told_problems(draft) + _question_problems(parts.lists["확인 필요"])
    dropped, unseen = ([], []) if misshapen else _memo_line_problems(draft, entries, parts.lists["확인 필요"], parts.names)
    problems += unseen
    left_out = parts.lists["뺀 내용"] + dropped
    used = set().union(*(words for _, words in checked))
    problems += [problem for found, _ in checked for problem in found]
    problems += [say("judged_unused", word=word) for word in judged if word not in used]
    # 이름표를 읽지 못했으면 표의 첫 칸도 맞춰 볼 수 없다. 이름표만 알린다
    problems += ([] if misshapen else evidence_problems(table, entries, draft.memo, parts.names)) + _award_problems(source, draft, left_out)
    unsourced = [row[0] for row in table_rows(table) if any(NO_SOURCE in cell for cell in row)]
    if unsourced and not any(re.search(r"근거|자료|문장|사실", item) for item in parts.lists["확인 필요"]):          # 자료 없는 문장은 교사에게 묻는다
        problems.append(say("row_no_source_ask", rows=", ".join(unsourced)))
    pages, page_problems = _pages(source, draft, left_out)
    problems += page_problems
    sentences = "\n\n---\n\n".join(entry_text(entry, result) for entry, result in zip(entries, results))
    work = [source.student_work] if parts.worked and source.student_work and source.student_work not in extra else []
    blocks = [sentences, *_elementary_notes(source.skill, draft, level, bool(limit or draft.limit_bytes)), *bulleted(DEFAULTS, parts.lists["기본값"]), f"**근거 표**\n\n{table}", *word_notes(readings), *doubt_notes(entries, without_closing(readings, entries, source.skill), own, draft.get(REWORDED)), *closing_doubts(readings, entries, own, draft.get(REWORDED), source.skill), *work,
              *bulleted("뺀 내용", left_out), *bulleted("문장을 쓰지 못한 학생", parts.lists["못 쓴 학생"]), extra, *pages,
              *_numbered(parts.lists["확인 필요"]), "그 외 통과", *parts.absence, source.end_notice]
    return blocks, problems + _names_left("\n".join([draft_text(draft), *dropped]), parts.names)


PAGE_FILES = re.compile(r"(?<![\w-])(record-[a-z-]+\.md|[a-z-]+-details\.md)")


def page_sources(source: Source) -> str:
    """쪽수를 대조할 글: 기재요령 요약과, SKILL.md가 가리키는 학생부 참고 파일. 스킬이 싣는 파일을 그대로 옮긴 쪽수는 받는다."""
    skill = source.read("SKILL.md")
    names = dict.fromkeys([PAGE_GUIDE.split("/", 1)[1]] + PAGE_FILES.findall(skill))
    texts = [skill]
    for name in names:
        try:
            texts.append(source.read(f"references/{name}"))
        except SourceError:
            continue                    # SKILL.md가 다른 스킬의 파일 이름을 말하기만 한 때
    return "\n".join(texts)


def _table(source: Source) -> str:
    """교과 역량 표. 표를 싣지 않는 스킬(행특)은 빈 글이라 이름을 쓰면 [확인 필요]를 달아야 한다."""
    try:
        return source.read(COMPETENCY_TABLE)
    except SourceError:
        return ""


def _pages(source: Source, draft: Draft, left_out: list[str] | None = None) -> tuple[list[str], list[str]]:
    """(도구가 대조했다는 줄, 문제). 기재요령 쪽수(바141), 역량 이름과 성취기준 코드(바145)를 학생부 참고 파일과 대조한다.
    뺀 내용은 도구가 바꿔 적은 줄을 본다. AI가 쓴 줄의 쪽수가 답변에 남지 않을 수 있다 (12-22 전체 평가, 창체 4)."""
    text = draft_text(draft) if left_out is None else "\n".join([draft_text(draft, ("뺀 내용",)), *left_out])
    checked = [page_check(page_sources(source), draft.memo or "", text), competency_check(_table(source), text),
               code_check(source.standard_sentence, text, draft.memo or "")]
    return [note for note, _ in checked if note], [problem for _, found in checked for problem in found]


IN_SENTENCE_LABEL = re.compile(r"(?<![A-Za-z가-힣])학생\s?[A-Z]+\d*(?![A-Za-z])")


def _label_problems(entries: list) -> list[str]:
    """문장 안의 학생 이름표. 이름표는 답변의 머리에만 쓰고, 학생부 문장에는 다른 학생도 자기도 이름표로 부르지 않는다 (넷째 검토 H1)."""
    return [say("sentence_label", label=entry.label, marks=", ".join(dict.fromkeys(IN_SENTENCE_LABEL.findall(entry.text))))
            for entry in entries if IN_SENTENCE_LABEL.search(entry.text)]


PRIZE_SKILLS = ("activity-record", "behavior-record")
# 시상이 있을 수 있는 행사. 합창부와 조사한 주제("지역 축제의 유래를 조사함")는 행사에 나간 장면이 아니다
_TOPIC = r"(?:를|을|에\s?(?:대해|대한|관해|관한))\s(?:(?!준비|앞두)[^.]){0,15}(?:조사|탐구|분석)|(?:의)?\s?(?:유래|역사|문화|자료를\s(?:조사|수집|찾|모))"
PRIZE_EVENT = re.compile(r"(?<!지역\s)(?<!고장\s)(?<!마을\s)(?<!나라의\s)(?:발표회|학예회|운동회|체육대회|체육\s?한마당|축제|예술제|학술제|연극제|장기\s?자랑"
                         rf"|합창(?!\s?(?:부|단|반(?!주)|동아리)))(?!{_TOPIC})")
SCHOOL_EVENT = re.compile(r"(?:교내|학교)\s?행사")          # 문장 점검이 "체육대회"를 막아 이렇게 바꾼 것. 행사 이름은 메모에서 본다
PRIZE_ASKED = re.compile(r"시상|수상\s?(?:여부|계획|이\s?있|한\s?학생)|(?<![가-힣])상(?:을\s?(?:주|받|수여)|이\s?있)|상장을")
PRIZE_GIVEN = re.compile(r"시상(?:식)?(?:도|이|은)?\s?(?:있|했|함)")
NO_PRIZE = re.compile(r"시상(?:식)?(?:은|이)?(?:\s?계획(?:은|이)?)?\s?(?:따로\s?)?(?:없(?!지|나|는지|었지|었나|었는지)|하지\s?않(?!았는지|았나)|안\s?(?:했(?!는지|나)|함|하는))")


def _prize_problems(skill: str, texts: list[str], checks: list[str], memo: str) -> list[str]:
    """시상이 있을 수 있는 행사의 장면을 쓰고 시상 여부를 묻지 않은 답변 (activity-record-details.md, behavior-record-details.md. 바178)."""
    told_none = NO_PRIZE.search(memo) and not PRIZE_GIVEN.search(memo)
    if skill not in PRIZE_SKILLS or told_none or any(PRIZE_ASKED.search(item) for item in checks):
        return []
    places = [*texts, memo] if any(map(SCHOOL_EVENT.search, texts)) else texts
    events = dict.fromkeys(found.group() for text in places for found in PRIZE_EVENT.finditer(text))
    return [say("prize_ask", events=", ".join(events))] if events else []


SAME_ASKED = re.compile(r"같은\s?문장|문장이\s?같|겹치|겹침|다른\s?장면|구별")


def record_soft(draft: Draft, skill: str = "") -> list[str]:
    """막지 않는 알림: 여러 학생의 맺음이 겹침, 읽기 어려운 문장, 행발의 마무리, 빠진 칭찬."""
    entries, misshapen = parse_entries(draft.get("문장"))
    if misshapen:
        return []
    old = read_old(draft.old, entries)[0] if (draft.old or "").strip() else None
    notes = flow_notes(entries, skill, old, draft.get("요청"))
    if any(getattr(note, "key", "") == "flow_endings" for note in notes):          # 같은 까닭으로 두 번 알리지 않는다
        return notes
    return notes + ending_notes(entries, read_words(draft.get(WORDS), entries, f"{draft.old or ''}\n{draft.memo or ''}")[0])


def _same_problems(entries: list, checks: list[str]) -> list[str]:
    """학생 사이에 같은 문장 (R8 '수정'). 닮은 표현과 같은 끝맺음은 R8 '주의'라 막지 않는다 (넷째 검토 M5).
    근거가 같으면 문장만 바꾸지 않고 교사에게 묻는다 (record-audit.md R8). "확인 필요"에서 물었으면 둔다."""
    if len(entries) < 2 or any(SAME_ASKED.search(item) for item in checks):
        return []
    groups = [group for group in overlap([entry.text for entry in entries])["groups"] if group["kind"] == "same"]
    places = [" = ".join(f"{entries[item['entry'] - 1].label} {item['sentence']}번째 문장" for item in group["items"]) for group in groups]
    return [say("same_sentence", places="; ".join(places))] if places else []


SUGGESTION_HEAD = re.compile(r"수정안|고친\s?(?:글|문장)|바꾼\s?(?:글|문장)|추천\s?문장|예시\s?문장")
SURE_CODES = ("prohibited", "negative", "inner", "wish", "superlative", "foreign")          # 안내의 수정안에서도 고쳐야 하는 것. 형식과 어색한 말은 교사가 볼 글이라 두지 않는다


def _guide_problems(body: str, skill: str = "") -> list[str]:
    """안내에 표(원문, 문제, 수정안)로 보인 수정안 문장도 학생부 문장 점검을 받는다 (넷째 검토 H2)."""
    problems, head = [], []
    for row in table_rows(body):
        if any(SUGGESTION_HEAD.search(cell) for cell in row) and not head:
            head = row
            continue
        for title, cell in zip(head, row):
            if not SUGGESTION_HEAD.search(title):
                continue
            text = cell.strip("*` ")
            result = {"lint": lint(text), "unsupported": []}
            issues = (allow_outlook(result, text) if skill == BEHAVIOR else result)["lint"]
            problems += [say("guide_lint", sentence=cell, word=issue["word"].strip(), kind=issue.get("kind") or issue["label"], message=issue["message"])
                         for issue in issues if issue["code"] in SURE_CODES]
    return list(dict.fromkeys(problems))


def _award_problems(source: Source, draft: Draft, left_out: list[str]) -> list[str]:
    """행특: 문장 밖의 글에도 대회나 상의 이름을 쓰지 않는다 (문장은 문장 점검이 본다). 뺀 내용은 도구가 바꿔 적은 줄을 본다."""
    if source.skill != "behavior-record":
        return []
    told = [line for name in ("본문", "기본값", "못 쓴 학생", "더 알릴 것", "확인 필요") for line in draft.get(name).splitlines()] + left_out
    lines = [re.sub(r"^-?\s*수상\s?실적\s*[:：]", "", line) for line in told]
    return [say("award")] if any(AWARD_NAME.search(line) or EVENT_NAME.search(line) and PLACED.search(line) for line in lines) else []


TOLD_SECTIONS = ("기본값", "못 쓴 학생", "더 알릴 것", "확인 필요")          # 결과 답변에서 문장과 표 밖의 글
ODD_WORD = re.compile(r"구체해[가-힣]*")


def _told_problems(draft: Draft) -> list[str]:
    """문장 밖의 글: 뺀 값을 다시 적었는지, 우리말에 없는 말이 있는지."""
    told = "\n".join(draft.get(name) for name in TOLD_SECTIONS)
    values, odd = told_again(draft.memo or "", told), ODD_WORD.search(told)
    return ([say("told_again", sections=", ".join(TOLD_SECTIONS), values=", ".join(values))] if values else []) + ([say("odd_word", word=odd[0])] if odd else [])


def draft_text(draft: Draft, skipped: tuple[str, ...] = ()) -> str:
    """답변에 실리는 칸의 글 (가명이 남았는지 볼 때)."""
    return "\n".join(text for name, text in draft.sections.items() if name not in ("바꾼 이름", "판단", SECTION_NAME, LINES_NAME, *skipped))


def _record_no_sentence(source: Source, draft: Draft) -> tuple[list[str], list[str]]:
    """자료가 모자라거나 쓸 수 없는 글이라 문장을 쓰지 못한 답변."""
    parts, problems = _record_parts(source, draft)
    body = draft.get("본문")
    problems += body_problems(body, draft) + ([say("reason_only")] if BYTES.search(body) or has_new_sentences(body, reasons=True) or has_plain_sentences(body, reasons=True) else [])
    problems += _award_problems(source, draft, parts.lists["뺀 내용"])
    tell = source.student_work and source.student_work not in body and (parts.worked or STUDENT_WORK.search(body))
    pages, page_problems = _pages(source, draft, parts.lists["뺀 내용"])
    blocks = [body, *_writing_note(draft, body), *([source.student_work] if tell else []), *pages, *bulleted("뺀 내용", parts.lists["뺀 내용"]), *_numbered(parts.lists["확인 필요"]), *parts.absence]
    return blocks, problems + page_problems + _names_left(draft_text(draft), parts.names)


SIZE_ASKED = re.compile(r"글자|바이트|\d\s?자(?!리)|분량|길이")          # 고침에서는 글자 수를 말했을 때만 학교 기준을 묻는다
PRIZE_NOTE = "축제나 발표회처럼 시상이 있을 수 있는 행사가 나옵니다. 시상이 있었다면 그 대목은 빼 주세요."


def _record_revised(source: Source, draft: Draft) -> tuple[list[str], list[str]]:
    """교사가 쓴 초안을 고친 답변. 고친 글을 먼저 내고 바꾼 곳, 뺀 내용, 물음을 붙인다."""
    names, problems = _renamed(draft)
    lists = {}
    for title in ("뺀 내용", "확인 필요"):
        lists[title], wrong = list_items(draft.get(title), title)
        problems += wrong
    given = "\n".join([draft.old or "", draft.memo or ""])
    lists["뺀 내용"] = fixed_left_out(lists["뺀 내용"], source.skill, given) + _renamed_note(names)
    checks = lists["확인 필요"]
    entries, misshapen = parse_entries(draft.get("문장"))
    if misshapen:
        return [], problems + misshapen
    judged, unsaid = _judged(draft.get("판단"))
    level = _entry_level(" ".join(entry.label for entry in entries), given)
    limit = None if draft.no_limit or draft.limit_bytes or (level == "초" and not draft.limit) else (draft.limit or ITEMS[RECORDS[source.skill]])
    blocks, found, owner_asks = revised(draft, entries, lists, judged, (limit, draft.limit_bytes), names, source.skill)
    problems += unsaid + found + _label_problems(entries) + _same_problems(entries, checks) + _question_problems(checks)
    prize = [PRIZE_NOTE] if _prize_problems(source.skill, [entry.text for entry in entries], checks, given) else []          # 교사가 부탁하지 않은 물음이 자리를 차지하지 않게 알리기만 한다
    problems += _award_problems(source, draft, lists["뺀 내용"])
    problems += [say("too_many_checks", count=len(checks))] if len(checks) > MAX_RECORD_CHECKS else []
    checks = [item for item in checks if item != "없음"]
    room = max(MAX_RECORD_CHECKS - len(checks), 0)          # 도구가 더하는 물음은 한도를 넘기지 않는다. 남는 것은 알림으로 낸다
    checks, left = [*checks, *owner_asks[:room]], owner_asks[room:]
    prize += ["무엇의 수인지 가릴 수 없는 곳이 더 있습니다. " + " ".join(ask.replace("는 각각 무엇의 수인가요? 메모와 초안만으로는 짝을 가릴 수 없습니다.", ".") for ask in left)] if left else []
    asks = [*_numbered(checks), "그 외 통과"] if checks else []
    blocks = [*blocks, *_elementary_notes(source.skill, draft, level, bool(limit or draft.limit_bytes) or not SIZE_ASKED.search(draft.get("요청"))), *bulleted("뺀 내용", lists["뺀 내용"]), *prize, *asks, source.end_notice]
    return blocks, problems + _names_left(draft_text(draft, ("요청",)), names)


def record_answer(source: Source, draft: Draft, kind: str) -> tuple[list[str], list[str]]:
    if kind == RESULT:
        return _record_result(source, draft)
    if kind == REVISE:
        return _record_revised(source, draft)
    if kind == NO_SENTENCE:
        return _record_no_sentence(source, draft)
    if kind == ASK:
        more, problems = list_items(draft.get("질문"), "질문")
        names = [name.strip() for name in re.split(r"[,\n]", draft.get("자료 요청")) if name.strip()]
        problems += [say("ask_record", names=", ".join(source.record_names), fixed=", ".join(dict.fromkeys(["자료", *(name for name in names if name in source.record_names)])))] if set(names) - set(source.record_names) else []
        added = [text for name, text in source.record_parts.items() if name in names]
        listed = "\n".join(filter(None, [*added, *(f"- {item}" for item in more)]))
        return [source.record_request(names), source.behavior_list, listed], problems
    body = draft.get("본문")
    checks, problems = list_items(draft.get("확인 필요"), "확인 필요")
    problems += body_problems(body, draft) + ([say("new_sentences")] if has_new_sentences(body) or has_plain_sentences(body) else []) + _guide_problems(body, source.skill)
    problems += [say("end_extra")] if source.end_notice in body else []
    problems += [say("too_many_checks", count=len(checks))] if len(checks) > MAX_RECORD_CHECKS else []
    pages, page_problems = _pages(source, draft)
    return [body, *_writing_note(draft, body), *pages, *_numbered(checks)], problems + page_problems
