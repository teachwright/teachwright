"""답변 글 파일에서 완성본을 짠다 (make_answer.py가 부름). 표준 라이브러리만 쓴다.

조립한 글은 저장된 답변과 같은 규칙(answer_rules.check_answer)으로 다시 검사한다.
"""

from __future__ import annotations

import importlib
import re

from answer_document import PLACE_NUMBERS, document_guide, document_result
from answer_draft import ITEM, Draft, shape_problems
from answer_notes import say
from answer_private import private_lines
from answer_questions import asked_items, checked, claimed_files, question_block, shown_tail, told_hints, unsure_first, unsure_range, use_of, year_problem
from answer_rules import ASK, GUIDE, REVISE, check_answer
from answer_said import SAID, said_problems
from answer_sources import Source

RECORD_MODULE = "answer_record_build"           # 학생부 세 스킬에만 들어 있어 쓸 때만 부른다


# 답변에 글자 그대로 싣지 않는 칸. 정해 둔 말만 받거나(종류, 장기결석 안내 등) 도구에게만 알리는 까닭이다
NOT_SHOWN = ("종류", "책임 안내", "학년도", "용도", "덧붙임", "자료 요청", "자리 아님", "받은 파일", "받은 자료", "바꾼 이름", "판단", "뼈대", "교사의 말", "바꿔 쓴 말", "되묻기 답", "쓰지 않은 메모", "장기결석 안내",
             "성취기준 후보", "있으면", "요청", "요청 풀이")        # "교사의 말"의 읽지 못한 줄은 answer_reading_word.py가 알린다. 뒤의 칸은 answer_questions.py가 줄마다 읽고, 읽지 못한 줄을 알린다
KEYS = {"질문": re.compile(r"^(?:더|범위)\.?\s*[:：]?\s*")}


def _letters(text: str) -> str:
    """표시와 부호를 뺀 글자만."""
    return re.sub(r"[\W_]+", "", PLACE_NUMBERS.sub("", text).replace("[확인 필요]", ""))


QUIZ_USES = ("형성평가", "단원평가")


def draft_first(source: Source, sections: dict[str, str]) -> list[str]:
    """바149 B (r57 문항 1): 형성평가·단원평가는 묻지 않고 기본 구성으로 초안을 먼저 낸다. 같은 요청이 실행마다 "묻기"와 "만들기"로 갈렸다.
    질문 답변은 1번(출제 범위)을 물을 때만 받는다. 용도를 모르면("모름") 정기시험이면 이 규칙이 아니다. 멈춤 답변은 질문 답변이 아니다."""
    use = sections.get("용도", "").split(",")[0].strip()
    if source.skill != "assessment-items" or use not in QUIZ_USES:
        return []
    asked = {match[0] for line in sections.get("질문", "").splitlines() for match in [re.match(r"\s*(\d+|범위)", line)] if match}
    return [] if asked & {"1", "범위"} else [say("draft_first")]


def lost_lines(source: Source, sections: dict[str, str], answer: str) -> list[str]:
    """칸에 적었는데 완성본에 없는 줄. 도구가 글을 말없이 버리지 않게 한다 (고른 까닭이 사라진 일, 2026-12-17).

    질문 칸에서는 "더:"와 "범위" 줄만 본다. 번호 줄은 answer_items.py가 원본에서 다시 쓰고, 읽지 못한 말을 알린다."""
    shown = _letters(answer)
    lines = [(name, line.strip()) for name, body in sections.items() if name not in NOT_SHOWN for line in body.splitlines()
             if name != "질문" or line.strip().startswith(("더", "범위"))]
    return [say("lost_line", name=name, line=line) for name, line in lines
            if _letters(KEYS.get(name, ITEM).sub("", line)) not in shown]


# 첫 질문에서만 보는 것. 초안을 낸 답변에서는 정한 값을 "기본값으로 정한 내용"에 밝히므로 묻지 않아도 되고, 파일은 이미 받아 썼을 수 있다
FIRST_ONLY = ("said_missed", "said_part", "said_use", "said_use_told", "said_use_other", "said_unit", "said_if_any", "said_file", "said_file_other")


def _against_request(source: Source, draft: Draft) -> list[str]:
    """교사의 요청 문장과 어긋난 질문. 첫 질문도, 초안 안의 질문도 이 길을 지난다."""
    use = use_of(source, draft.sections)[0]
    return said_problems(source, draft.sections, draft.today, asked_items(source, draft.sections, use), use,
                         shown_tail(source, draft.sections), claimed_files(source, draft.sections))


def soft_notes(source: Source, draft: Draft) -> list[str]:
    """완성본과 함께 내는, 막지 않는 알림."""
    if source.is_record:
        return importlib.import_module(RECORD_MODULE).record_soft(draft, source.skill) if draft.get("문장").strip() else []
    if not draft.sections.get(SAID, "").strip() or draft.get("종류").strip() not in ("", "질문"):
        return []
    use = use_of(source, draft.sections)[0]
    asked = asked_items(source, draft.sections, use)
    return unsure_range(source, draft.sections) + unsure_first(source, draft.sections, asked.get(1)) + told_hints(source, draft.sections, asked, use)


def build_answer(source: Source, draft: Draft) -> tuple[str, list[str], bool]:
    """(완성본, 고칠 곳, 파일의 자리 목록을 함께 보일까). 고칠 곳이 있으면 완성본을 내지 않는다."""
    problems, shown = shape_problems(source, draft.sections), False
    note = "private_record" if source.is_record else "private_document"
    parts = [*((f'"{name}" 칸', text) for name, text in draft.sections.items() if name != SAID), ("메모", draft.memo or ""), ("초안 파일", draft.old or "")]
    found: dict[str, list[str]] = {}
    for where, text in parts:          # 값은 보이지 않고 어느 칸 몇째 줄인지만 알린다
        for kind, line in private_lines(text, source.is_record):
            found.setdefault(kind, []).append(f"{where} {line}째 줄")
    problems += [say(note, kind=kind, where=", ".join(dict.fromkeys(places[:5]))) for kind, places in found.items()]
    if problems:
        return "", problems, shown
    kind = draft.get("종류").strip()
    if draft.old and kind != REVISE:
        return "", [say("old_only_revise", kind=kind)], shown
    if source.is_record:
        blocks, problems = importlib.import_module(RECORD_MODULE).record_answer(source, draft, kind)
    elif kind == ASK:
        blocks, problems = question_block(source, draft.sections, draft.today)
        problems += year_problem(source, draft.sections, draft.today, ASK)
        told = _against_request(source, draft)
        exact = any(problem.key.startswith("said_") and "유형과 분량" in problem for problem in told)      # 요청을 보고 만든 꼴이 있으면 일반 꼴은 알리지 않는다
        problems = [problem for problem in problems if not (exact and problem.key == "ask_type")] + told + draft_first(source, draft.sections)
    elif kind == GUIDE:
        blocks, problems = document_guide(source, draft)
    else:
        blocks, problems, shown = document_result(source, draft)
        if draft.get("질문").strip() or SAID in draft.sections:
            problems += [problem for problem in _against_request(source, draft) if problem.key not in FIRST_ONLY]
    notice = [] if draft.later else [source.notice]
    answer = "\n\n".join(block.strip() for block in [*notice, *blocks] if block.strip())
    if not problems:         # 조립한 글도 저장된 답변과 같은 규칙으로 본다. 뜻을 읽는 [판단]은 위에서 칸으로 받았다
        problems = [problem for problem in check_answer(answer, source, None, draft.later, kind) if not problem.startswith("[판단]")]
        # 학생부의 뺀 내용은 answer_left_out이 종류마다 정한 줄로 바꿔 적는다 (바152). 알아보지 못한 항목은 그대로 싣는다
        shown_sections = {name: body for name, body in draft.sections.items() if not (source.is_record and name == "뺀 내용") and not (kind == REVISE and (name == "바꾼 곳" or body.strip(" -") == "없음"))}
        problems += lost_lines(source, shown_sections, answer)
    return ("" if problems else answer), checked(source, draft.sections, list(dict.fromkeys(problems))), shown
