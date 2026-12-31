"""저장한 학생부 결과 답변(--check)의 문장을 다시 점검한다 (answer_rules.py가 부름). 표준 라이브러리만 쓴다.

조립할 때는 문장 칸을 record_check로 보지만, 저장한 답변을 --check로 보면 그 점검이 빠졌다 (넷째 검토 L5).
답변에 실린 "**학생A** (N자 / M바이트, 한도 …)" 줄 아래의 문장을 같은 점검(record_lint, 글자 수)으로 다시 본다.
"판단" 칸은 답변에 실리지 않으므로 여기서는 둘 수 없다. --memo를 함께 주면 조립할 때와 같이 메모 대조(메모에 없는 말, 학생 글을 옮긴 말)도 한다 (r55).
"""

from __future__ import annotations

import importlib
import re

from answer_notes import say
from answer_reading_word import allowed, saved_words
from answer_evidence import Entry
from neis_bytes import check
from record_check import copied_student_text, unsupported_words
from record_closing import allow_outlook, is_behavior
from record_context import without_changes
from record_joint import joint_numbers
from record_lint import lint

# 고친 답변(answer_revise.py)에서 그대로 둔 교사의 말투는 막지 않는다. REVISED는 answer_rules에 있다
SURE = ("prohibited", "negative", "inner", "wish", "superlative", "foreign")

HEADER = re.compile(r"^\*\*(?P<label>학생\s?[A-Z]+\d*[^*\n]*)\*\* \(\d+자 / \d+바이트(?:, 한도 \d+자 / (?P<limit>\d+)바이트)?\)(?: `\[확인 필요\]`)?\s*$")
STOP = re.compile(r"^(?:-{3,}\s*$|\*\*|\||[-*] |> |\d+\. )")


def saved_entries(text: str) -> list[tuple[str, str, int | None]]:
    """(이름표, 문장, 바이트 한도). 이름표 줄 아래 빈 줄 뒤의 문단이 문장이다."""
    lines, found = text.splitlines(), []
    for index, line in enumerate(lines):
        header = HEADER.match(line.strip())
        if not header:
            continue
        body = []
        for following in lines[index + 1:]:
            if following.strip().startswith("```"):          # 문장을 감싼 코드 울타리는 문장이 아니다
                continue
            if STOP.match(following.strip()) or not following.strip() and body:
                break
            body += [following.strip()] if following.strip() else []
        found.append((header["label"].strip(), " ".join(body), int(header["limit"]) if header["limit"] else None))
    return found


KEPT_LINE = re.compile(r'초안의 ("[^\n]+")은\(는\) 그대로 두었습니다')


def _memo_problems(label: str, sentence: str, memo: str, text: str, skill: str) -> list[str]:
    told = saved_words(text, label, sentence, memo)
    result = allowed({"lint": [], "unsupported": unsupported_words(sentence, memo)}, Entry(label, False, sentence), told, skill)
    words = (allow_outlook(result, sentence) if is_behavior(label, skill) else result)["unsupported"]
    copied = copied_student_text(sentence, memo)
    return ([say("unsupported", label=label, words=", ".join(f"'{word}'" for word in words))] if words else []) + \
           ([say("copied", label=label, words=", ".join(f"'{word}'" for word in copied["blocked"]))] if copied["blocked"] else [])


def saved_problems(text: str, memo: str | None = None, skill: str = "") -> list[str]:
    """저장한 답변의 문장에서 찾은 문제. memo가 있으면 메모 대조도 한다."""
    problems, is_revised = [], bool(importlib.import_module("answer_rules").REVISED.search(text))
    kept = {word for line in KEPT_LINE.findall(text) for word in re.findall(r'"([^"]+)"', line)}          # 까닭을 받고 두었다고 알린 말
    for label, sentence, limit in saved_entries(text):
        sentence = re.sub(r"`\s*(\[[^\[\]\n]{0,20}확인 필요\])\s*`", r"\1", sentence)          # 답변에 실린 `[확인 필요]`는 문장의 부호가 아니다
        joint = {number for block in joint_numbers(sentence) for number in block} if is_revised else set()          # 고치지 않고 알리기만 한 문장
        result = {"lint": without_changes(sentence, lint(sentence), sure=True), "unsupported": []}
        issues = (allow_outlook(result, sentence) if is_behavior(label, skill) else result)["lint"]          # 행발은 전망으로 맺을 수 있다
        problems += [say("saved_lint", label=label, sentence=issue["sentence"], word=issue["word"].strip(), kind=issue["label"], message=issue["message"])
                     for issue in issues if not is_revised or issue["code"] in SURE and issue["sentence"] not in joint and issue["word"].strip() not in kept]
        problems += _memo_problems(label, sentence, memo, text, skill) if memo is not None else []
        size = check(sentence, None, limit)
        problems += [say("over_limit", label=label, bytes=-size["remaining_bytes"])] if size["ok"] is False else []
    return problems
