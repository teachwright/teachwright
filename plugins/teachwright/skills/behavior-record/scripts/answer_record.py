"""학생부 답변의 문장 칸을 검사하고 글로 만든다 (answer_record_build.py가 부름). 표준 라이브러리만 쓴다.

문장은 record_check.py와 같은 함수로 다시 점검한다. 점검한 글이 그대로 답변에 실리므로 옮기다 달라지지 않는다.
근거 표는 answer_evidence.py가 본다.
"""

from __future__ import annotations

import re
import unicodedata

from answer_evidence import Entry
from answer_notes import say
from answer_rules import NAME_LABEL

# 이름표는 학생A, 또는 쉼표 뒤에 과목을 적은 것이다. "학생A 홍길동"처럼 이름을 이어 쓰면 읽지 않는다
STUDENT = re.compile(r"^\[(?P<label>학생\s?[A-Z]+\d*(?:\s*,\s*[^\]\n]+)?)\](?P<mark>\s*\[확인 필요\])?\s*$")
LABEL_LINE = re.compile(r"^\[[^\]\n]+\](?:\s*\[확인 필요\])?\s*$")
# 새로 쓴 문장을 '안내'로 내면 문장 점검과 근거 대조를 모두 피하게 된다
ENDING = re.compile(r"[함음임됨봄움]\.?\s*$")
LABELLED = re.compile(r"^[\s>#*\-]*(?:\d+[.)]\s*)?(?:\[\s*학생\s?[A-Z][^\]\n]*\]|\*\*\s*학생\s?[A-Z][^*\n]*\*\*)[\s*:]*(?P<rest>.*)$")
# 이름표 없이 적은 학생부 문장: 한 문단이 모두 "~함."으로 끝난다. 점검 결과를 설명하는 말(문장, 글자 수, 규정)과 괄호·코드로 적은 예는 아니다
PLAIN_MIN = 25
PLAIN_ENDS = re.compile(r"[함음임됨봄움낌남냄줌핌힘짐킴춤옴듦](?:\.|$)")
NOT_RECORD = re.compile(r"문장\s?(?:끝|수|길이|부호|점검|마다|[은이]\s|[을를]\s?(?:고|바|다|줄|나|합|뺌|빼|씀|써))|글자\s?수|바이트|한도|(?:낱말|표현)(?:을|를|이|가|은|는)?\s?(?:바꿈|고침|고쳐|바꿔|뺌|빼|씀|써|다듬|줄임|피함|조심)|\((?:어떤|무엇|무슨|누구)[^)]*\)|○|기재|(?:기재|작성)\s?규정|규정(?:에|상|대로)|요령|성취기준|교육과정|메모(?!지)|[없않]음\.?$|(?:[야](?:만)?|필요|가능|불가|해당|부족)\s?함\.?$|평가어")
OLD_TEXT = re.compile(r"원문|원래|수정안|고친|고쳐|보내\s?주신|쓰신|선생님[이의]|예시?\s*[:：(]|가상")
GIVEN = re.compile(r"메모|장면|사실|기록|자료|내용|근거|관찰|까닭|점검")
QUOTED = re.compile(r"^(?:[|#\"'“‘`]|- |(?:원문|원래 글|문제|까닭|수정안|고친 글|고친 문장|결과)\s*[:：])")
NOTHING = re.compile(r"(?:없음|않음)\.?\s*$")
# '문장 못 씀'의 까닭에 쓰는 말. "메모지"는 메모가 아니다
REASON = re.compile(r"메모(?!지)|장면|평가어|(?:부족|필요|뿐임|못\s?함|어려움|모자람|모름)|만\s(?:적혀\s?)?있음")
REASON_END = re.compile(r"(?:없음|부족함|뿐임|모름|어려움|필요함|모자람|못\s?함|있음|아님|않음)\.?\s*$")          # 까닭은 이렇게 끝난다. "메모에 적힌 대로 …함."은 까닭이 아니다
# 문장 칸에 들어간 까닭. 학생이 한 일을 적은 문장("메모지에 적고", "자료에 없는 조건을 찾아")에는 나오지 않는 꼴만 본다
_MATERIAL = r"(?:메모|장면|활동|기록|자료)"
ABOUT_MATERIAL = re.compile(rf"쓸\s(?:수\s있는\s)?(?:장면|문장)[이은]?\s*(?:없|부족|모자)\S*|메모(?:가|에는?|는)\s[^.\n]{{0,20}}뿐\S*"
                            rf"|(?<![가-힣]){_MATERIAL}(?:에는?|이|가|은|는)?\s?(?:{_MATERIAL}[이가은]?\s)?(?:없음|뿐임|부족함)(?=[.\s]|$)")
BYTES_PER_HANGUL = 3
THOUGHT_KEY = "학생 글"
# 뜻을 읽어야 하는 점검은 '판단' 칸에 까닭을 적으면 둘 수 있다 (예: 간호사 직업 조사의 '병원'). 아래 넷은 까닭이 있어도 두지 않는다
NEVER_KEPT = ("format", "foreign", "inner", "wish")
# '판단' 칸이 바140을 다시 새게 하지 않도록 좁힌다 (main r55 지시).
# - 고치기 전의 잘못은 두지 않는다. 바깥 자료·배우는 내용은 record_lint가 먼저 걸렀다
# - 금지 소재는 교과 내용이 될 수 있는 종류만, 부정 서술은 모두, 그 낱말이 교사 메모에도 있을 때만 둔다
NEVER_KEPT_KINDS = ("고치기 전의 잘못",)
CONTENT_KINDS = ("건강·상담", "가정·부모", "학교폭력")
IN_MEMO_ONLY = ("prohibited", "negative")


def parse_entries(body: str) -> tuple[list[Entry], list[str]]:
    """'[학생A, 국어 세특]' 줄과 그 아래 문장을 읽는다."""
    found, problems = [], []
    for line in filter(str.strip, body.splitlines()):
        match = STUDENT.match(line.strip())
        if match:
            found.append((match["label"].strip(), bool(match["mark"]), []))
        elif found and re.fullmatch(r"\s*-{3,}\s*", line):      # 학생 사이의 가로줄
            continue
        elif found and not LABEL_LINE.match(line.strip()):
            found[-1][2].append(line.strip())
        else:
            problems.append(say("entry_shape"))
    problems += [say("entry_name")] if NAME_LABEL.search(body) else []
    entries = [Entry(label, marked, "\n".join(lines)) for label, marked, lines in found]
    labels = [entry.label for entry in entries]
    problems += [say("entry_twice", label=label) for label in labels if labels.count(label) > 1]
    return entries, list(dict.fromkeys(problems)) + [say("entry_empty", label=entry.label) for entry in entries if not entry.text]


def has_new_sentences(body: str, reasons: bool = False) -> bool:
    """본문에 [학생A, …] 이름표와 학생부 문장이 있는가. reasons는 '문장 못 씀'처럼 이름표 아래에 까닭을 적는 답변이다.

    점검 표와 목록, 교사 문장의 인용(원문: …, "…")과 "고칠 곳 없음"은 새 문장이 아니다."""
    lines = [line for line in (re.sub(r"^\s*>\s?", "", line).strip() for line in body.splitlines()) if line] + [""]
    for line, following in zip(lines, lines[1:]):
        match = LABELLED.match(line)
        text = (match["rest"] or following) if match else ""
        if QUOTED.match(text) or not ENDING.search(text) or NOTHING.search(text) or reasons and REASON.search(text) and REASON_END.search(text):
            continue
        return True
    return False


WRAPPED = re.compile(r"^(?:\*\*|\()(?P<in>[^*()]{10,}?[함음임됨]\.?)(?:\*\*|\))$")
# 말머리 뒤를 굵게 감싼 문장 ("이렇게 고치면 됩니다: **…함.**"). 교사의 글을 옮기는 말머리("원문:")는 아니다 (넷째 검토 H2)
LEAD_WRAPPED = re.compile(r"^(?P<lead>[^*\n]{1,30})[:：]\s*\*\*(?P<in>[^*]{10,}?[함음임됨]\.?)\*\*\s*$")


def _paragraph_lines(body: str) -> list[str]:
    """줄들. 한 문장을 두 줄로 나눈 것("…정리하여" + "친구들에게 설명함.")은 한 줄로 잇는다."""
    lines: list[str] = []
    for line in filter(None, map(str.strip, body.splitlines())):
        joins = lines and re.search(r"[가-힣,]$", lines[-1]) and not re.match(r"[-*>|#(]|\d+[.)]|[가-하][.)]|\*\*", line) and not re.match(r"[-*>|#]|\d+[.)]|\*\*", lines[-1]) and not lines[-1].endswith(("다", "요", "함", "음", "임", "됨"))
        if joins:
            lines[-1] += " " + line
        else:
            lines.append(line)
    return lines


def has_plain_sentences(body: str, reasons: bool = False) -> bool:
    """이름표 없이 '안내'에 적은 새 학생부 문장이 있는가. 확실한 꼴만 본다: 한 줄이 모두 "~함."으로 끝나는 문장이고, 점검이나 예의 글이 아니다."""
    before, table = "", ""
    for line in _paragraph_lines(body):
        head = re.match(r"^(?:[-*>]\s+|\d+[.)]\s+)?(?:\*\*)?학생\s?[A-Z]+\d*[^:：\n]{0,15}[:：](?:\*\*)?\s*", line)
        cells = [cell.strip() for cell in line.strip("|").split("|")] if line.startswith("|") else []
        table = (table or line) if cells else ""          # 표의 머리 줄
        if cells and line != table and not set(line) <= set("|-: ") and not re.search(r"원문|문제|수정|까닭|근거|자료|점검|고칠", table):          # "| 학생A | …함. |", "| 1 | …함. |"
            head, line = True, max(cells[1:], key=len, default="")
        text = re.sub(r"`?\[확인 필요\]`?", "", line[head.end():] if head and head is not True else line).strip()
        text = WRAPPED.sub(r"\g<in>", text)          # 한 줄 전체를 굵게나 괄호로 감싼 문장
        lead = LEAD_WRAPPED.match(text)
        text = lead["in"] if lead and not OLD_TEXT.search(lead["lead"]) and not QUOTED.match(lead["lead"] + ":") else text
        listed = re.match(r"^(?:[-*]|\d+[.)]|[가-하][.)])\s+", text) if not head else None
        if listed and (not GIVEN.search(before) or re.search(r"쓴\s?문장|문장\s?(?:안|초안)", before)):          # 이름표 없는 목록. 메모의 장면이나 뺀 내용을 적은 목록은 아니다
            text = text[listed.end():]
        parts = [part for part in re.split(r"(?<=\.)\s+", text) if part]
        plain = not QUOTED.match(text) and not re.match(r"[-*>(]|\d+[.)] |\*\*", text) and "`" not in text
        if reasons and (REASON.search(text) or about_material(text)):          # '문장 못 씀'의 까닭
            plain = False
        if plain and len(text) >= PLAIN_MIN and all(map(PLAIN_ENDS.search, (part[-2:] for part in parts))) and not NOT_RECORD.search(text) and not OLD_TEXT.search(before):
            return True
        before = before if listed or head else line
    return False


def about_material(text: str) -> str:
    """학생이 한 일이 아니라 받은 자료를 두고 하는 말 ("메모에 장면이 없음"). 없으면 빈 글."""
    found = ABOUT_MATERIAL.search(text)
    return found.group().strip() if found else ""


def _may_excuse(issue: dict, memo: str) -> bool:
    kind = issue.get("kind", "")
    if issue["code"] in NEVER_KEPT or kind in NEVER_KEPT_KINDS:
        return False
    if issue["code"] == "prohibited" and not kind.startswith(CONTENT_KINDS):
        return False
    return issue["code"] not in IN_MEMO_ONLY or issue["word"].strip() in memo


def _excuse(issue: dict, text: str, judged: dict[str, str], memo: str = "") -> str:
    """이 자리를 둔 '판단' 칸의 말. 걸린 말과 같거나, 걸린 말이 든 더 긴 말("병원 실습")이 바로 그 자리에 있어야 한다."""
    if not _may_excuse(issue, unicodedata.normalize("NFC", memo or "")):
        return ""
    for key in judged:
        starts = [found.start() for found in re.finditer(re.escape(key), text)]
        if key == issue["word"].strip() or any(start <= issue["start"] and issue["end"] <= start + len(key) for start in starts):
            return key
    return ""


CONTEST = ' 행사 이름에서 이 말만 빼면 됨 ("노래 대회를 준비할 때" → "노래를 준비할 때"). 시상이 있었는지는 "확인 필요"에서 물음.'


def _lint_problem(entry: Entry, issue: dict, memo: str = "") -> str:
    key = "lint_judged" if _may_excuse(issue, unicodedata.normalize("NFC", memo or "")) else "lint"
    word = issue["word"].strip()
    return say(key, label=entry.label, sentence=issue["sentence"], word=word, kind=issue["label"], message=f"{issue['message']}{CONTEST if word == '대회' else ''}")


def sentence_problems(entry: Entry, result: dict, judged: dict[str, str], memo: str = "") -> tuple[list[str], set[str]]:
    """record_check.check_entry의 결과에서 (고칠 곳, 쓰인 판단). judged는 '판단' 칸에 까닭을 적은 말이다."""
    text = unicodedata.normalize("NFC", entry.text).strip()
    excuses = [(issue, _excuse(issue, text, judged, memo)) for issue in result["lint"]]
    told = about_material(text)
    if told:        # 문장이 아니므로 낱말마다 고치게 하지 않는다
        return [say("about_material", label=entry.label, words=told)], {excuse for _, excuse in excuses if excuse}
    problems = [_lint_problem(entry, issue, memo) for issue, excuse in excuses if not excuse]
    used = {excuse for _, excuse in excuses if excuse}
    if result["bytes"]["ok"] is False:
        problems.insert(0, say("over_limit", label=entry.label, bytes=-result["bytes"]["remaining_bytes"]))
    if result["unsupported"]:
        problems.append(say("unsupported", label=entry.label, words=", ".join(f"'{word}'" for word in result["unsupported"])))
    copied = result["copied"]
    if copied["blocked"]:
        problems.append(say("copied", label=entry.label, words=", ".join(f"'{word}'" for word in copied["blocked"])))
    if copied["noticed"] and THOUGHT_KEY in judged:
        used.add(THOUGHT_KEY)
    elif copied["noticed"]:
        problems.append(say("copied_near", label=entry.label, thought=copied["noticed"][0]))
    return problems, used


def entry_text(entry: Entry, result: dict) -> str:
    """답변에 실을 학생 한 명의 글: 이름표 줄(글자 수와 바이트)과 문장."""
    size = result["bytes"]
    limit = f", 한도 {size['limit_bytes'] // BYTES_PER_HANGUL}자 / {size['limit_bytes']}바이트" if size["limit_bytes"] else ""
    mark = " `[확인 필요]`" if entry.marked else ""
    return f"**{entry.label}** ({size['chars']}자 / {size['bytes']}바이트{limit}){mark}\n\n{entry.text}"
