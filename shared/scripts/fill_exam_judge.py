"""글의 뜻을 읽어야 하는 알림과, 그 판단을 적는 칸(지시의 judged). 표준 라이브러리만 쓴다.

알리기만 했더니 "그대로 두어도 됩니다"를 까닭 없이 골라 틀린 것이 시험지에 남았다 (전체 평가 3~9회차, 2026-12-17).
그래서 이런 알림은 고치거나, "종류: 까닭"을 적기 전에는 파일을 내지 않는다. 표시(네 글자)는 그 문항의 내용으로 만들어서
문항을 고치면 전에 적은 판단은 맞지 않게 된다. 선지 순서는 바147부터 판단을 묻지 않는다(도구가 기준대로 정렬한다).

지시 JSON: "judged": {"3F2A": "두 줄로 둠: 시험용 양식의 칸이 좁아서 생기는 줄바꿈임"}
"""

from __future__ import annotations

import hashlib
import json
import re

from fill_hwpx import FillError

REASON_MIN = 10
QUOTE_MIN = 4
QUOTE_MARKS = "\"“”'‘’「」『』"
PLAIN_ASK = re.compile(r"다음|물음|읽고|(?:답하|쓰|설명하|서술하|구하)시오|[.,()<>\d]")     # 이것뿐인 말은 무엇을 묻는지 말하지 않는다


class Question(str):
    """판단이 필요한 알림. code는 표시, kinds는 적을 수 있는 종류."""
    code: str
    kinds: tuple[str, ...]
    source: str = ""          # 비어 있지 않으면 까닭에 이 글의 말을 따옴표로 옮겨 적어야 한다 (서답형 문두)


def _tight(text: str) -> str:
    return "".join(text.split())


def _bare(text: str) -> str:
    return "".join(letter for letter in _tight(text) if letter not in QUOTE_MARKS)


def _quotes(source: str, reason: str) -> bool:
    """따옴표 사이의 말이 원문에 있는가. 옮긴 말 안에 따옴표가 또 있을 수 있어 모든 짝을 보고, 견줄 때는 따옴표와 빈칸을 뺀다."""
    marks = [at for at, letter in enumerate(reason) if letter in QUOTE_MARKS]
    text = _bare(source)
    quotes = [_bare(reason[start + 1:end]) for start in marks for end in marks if start < end]
    return any(len(quote) >= QUOTE_MIN and quote in text and len(PLAIN_ASK.sub("", quote)) > 1 for quote in quotes)


def ask(note: str, kinds: tuple[str, ...], *basis: object) -> Question:
    """basis는 판단의 바탕이 되는 글(선지, 문항). 바뀌면 표시도 바뀐다."""
    made = Question(note)
    digest = hashlib.sha256(json.dumps([kinds, basis], ensure_ascii=False, sort_keys=True).encode("utf-8"))
    made.code, made.kinds = digest.hexdigest()[:4].upper(), kinds
    return made


def check_judged(judged: object) -> dict[str, str]:
    if judged is None:
        return {}
    if not isinstance(judged, dict) or not all(isinstance(value, str) for pair in judged.items() for value in pair):
        raise FillError('judged는 {"표시": "종류: 까닭"} 꼴이어야 함')
    return {code.strip().upper(): text for code, text in judged.items()}


def _fault(question: Question, told: str) -> str:
    kind, _, reason = told.partition(":")
    if kind.strip() not in question.kinds:
        return f"적은 종류를 쓸 수 없음. 쓸 수 있는 종류: {', '.join(question.kinds)}"
    if question.source and not _quotes(question.source, reason):
        return '문두에 있는 말을 따옴표로 그대로 옮겨 적지 않음 (예: "문두에 있음: 문두가 "…"라고 물음")'
    return "까닭이 짧음. 선지의 내용을 들어 적음" if len(reason.strip()) < REASON_MIN else ""


def settle(notes: list[str], judged: object) -> tuple[list[str], list[str]]:
    """(판단을 적었거나 판단이 필요 없는 알림, 아직 판단하지 않은 알림)."""
    told, plain, open_questions = check_judged(judged), [], []
    codes = {note.code for note in notes if isinstance(note, Question)}
    for note in notes:
        if not isinstance(note, Question):
            plain.append(note)
            continue
        fault = _fault(note, told[note.code]) if note.code in told else "판단을 적지 않음"
        if fault:
            open_questions.append(f"[판단 {note.code}] {note} → {fault}" + ("" if note.code in told else f". 종류: {', '.join(note.kinds)}"))
        else:
            plain.append(f"판단함 [{note.code}] {note.split('. ')[0]}. {told[note.code]}")
    stale = sorted(set(told) - codes)
    return plain + ([f"judged의 {', '.join(stale)}는 지금 문항과 맞지 않아 쓰지 않았습니다. 지워 주세요"] if stale else []), open_questions


HOW = ('판단이 필요한 곳이 있어 파일을 만들지 않았습니다. 문항을 고치거나, 고칠 것이 아니면 지시에 '
       '"judged": {"표시 네 글자": "종류: 까닭"}을 더해 다시 실행하세요. 문항을 고치면 표시가 바뀌니 새 표시로 다시 적습니다')


HOW_PAIRS = "문항 사이의 단서를 모두 대조하지 않았거나 서답형 답을 매겨 보지 않았거나 그림이 겹쳐 파일을 만들지 않았습니다. 아래를 고치거나 지시의 clues([대조])와 trials([매겨 보기])에 적고, [겹침]은 한쪽 문항의 그림이나 틀을 바꿔 다시 실행하세요"


def require_judged(notes: list[str], judged: object, pairs: list[str] | None = None) -> list[str]:
    """판단하지 않은 알림이나 대조하지 않은 문항 쌍(pairs)이 있으면 막는다. 없으면 알림을 돌려준다."""
    plain, open_questions = settle(notes, judged)
    if open_questions or pairs:
        raise FillError("\n".join([HOW if open_questions else HOW_PAIRS, *open_questions, *(pairs or []), *(f"참고: {note}" for note in plain)]))
    return plain
