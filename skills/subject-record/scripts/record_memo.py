"""교사 메모 읽기: 어느 학생의 메모인지, 어디까지가 평가 기준인지, 목적을 적은 문장이 무엇인지 (record_check.py가 쓴다).

2026-12-22 독립 검토: 평가 기준이 목록이나 두 문장이면 읽지 못했고, 다른 학생의 메모가 근거가 되었고,
메모에 목적이 하나만 있어도 상관없는 목적이 모두 지나갔다."""

from __future__ import annotations

import re
from functools import lru_cache

_LABEL = re.compile(r"(?<![가-힣A-Za-z0-9])(학생\s?[A-Za-z가-하\d]{1,2})(?:\s*[:：]|\s+[-–]\s)")          # "학생A:", "학생A - "
_ALONE = re.compile(r"[\s\-*•#\[(]*(?:\d{1,2}[.)]\s*)?(학생\s?[A-Za-z가-하\d]{1,2})[\s\])*]*$")          # 이름만 있는 줄. "조원: 학생B, 학생C"는 이름표가 아니다
_NAME = re.compile(r"학생\s?[A-Za-z가-하\d]{1,2}")
SHARED = re.compile(r"모두(?!\s?앞|에게)|함께|공통|각각|같이|전원|다 같이|둘 다|둘이|(?:두|세|네)\s?(?:학생|명)|공동")     # 여러 학생의 일일 수 있는 줄


def _plain_name(name: str) -> str:
    return re.sub(r"\s", "", name)


@lru_cache(maxsize=256)
def memo_of(memo: str, label: str) -> str:
    """이 학생의 메모와 이름표가 없는 공통 메모. 이름표("학생A:")가 둘 이상이고 이 학생의 것이 있을 때만 나눈다."""
    own = _NAME.match(label.strip())
    names = {_plain_name(match[1]) for match in [*_LABEL.finditer(memo), *filter(None, map(_ALONE.match, memo.splitlines()))]}
    if not own or len(names) < 2 or _plain_name(own.group()) not in names:
        return memo
    me = _plain_name(own.group())
    # 다른 학생의 줄이라도 이 학생이 함께한 일("학생A도 참여", "학생A와 같이")이면 근거로 둔다
    together = re.compile(rf"{me[:2]}\s?{re.escape(me[2:])}(?:도|와|과|랑|이랑|하고)(?![가-힣])(?!\s?(?:달리|다르게|비교))")
    def is_mine(name: str, said: str) -> bool:
        """이 학생의 줄이거나 함께한 줄. 다른 학생들만 적은 줄("학생C와 함께")은 그들의 일이다 (answer_evidence.py와 같은 판단)."""
        return _plain_name(name) == me or bool(together.search(said)) or bool(SHARED.search(said)) and not _NAME.search(said)

    kept, owner = [], ""          # owner: 이름표만 있는 줄 아래의 글이 누구의 것인지
    for line in memo.splitlines():
        marks = list(_LABEL.finditer(line))
        if alone := _ALONE.match(line):
            owner = alone[1]
            kept += [line] if _plain_name(owner) == me else []
            continue
        if not marks:
            owner = owner if line.strip() and not _CRITERION_LABEL.search(line) else ""
            kept += [line] if not owner or is_mine(owner, line) else []
            continue
        ends = [match.start() for match in marks[1:]] + [len(line)]
        kept.append(line[:marks[0].start()])
        kept += [line[match.start():end] for match, end in zip(marks, ends)
                 if is_mine(match[1], line[match.end():end])]
        owner = "" if line[marks[-1].end():].strip() else marks[-1][1]
    return "\n".join(kept)


# ---- 평가 기준: 이름표, 이어지는 따옴표·목록·"~할 수 있다" 문장
_CRITERION_LABEL = re.compile(
    r"(?:평가|채점)\s?(?:기준|요소|항목|관점)(?:표)?|채점표|루브릭|(?:학습|수업|활동)\s?목표(?=\s?(?:은|는|[:：\n'\"‘“]))"
    r"|성취\s?기준(?!\s?\[[^\]\n]+\]\s?(?:에|을|으로|과))")
_QUOTE = re.compile(r"'[^'\n]+'|\"[^\"\n]+\"|‘[^’\n]+’|“[^”\n]+”")
_BEFORE_QUOTE = re.compile(r"[^'\"‘“.!?\n]{0,12}")
_BETWEEN_QUOTES = re.compile(r"\s*(?:,|·|/|와|과|및|그리고)?\s*(?=['\"‘“])")
_SENTENCE = re.compile(r"[^.!?\n]*[.!?]?")
_LIST_LINE = re.compile(r"\s*(?:[-•*·▪○]|\d{1,2}[.)]|[①-⑩])\s*[^\n]+")
_DEED_AFTER = re.compile(r"(?:이고|인데|이며|이지만|대로),?\s|(?<![가-힣])(?:학생\s?[A-Za-z가-하\d]?|[가-힣]{2,3})(?:은|는|이|가)\s(?![^.!?\n]*(?:수\s?있다|한다)\s*[.!?]?\s*$)")
_DID = re.compile(r"(?:[했었았였렸졌왔갔봤냈쟀됐줬썼]어?|[했었았였렸졌왔갔봤냈쟀됐줬썼](?:음|다|습니다|어요|고|는데)|함|냄|음)\s*[.!?]?\s*$")
_USED = re.compile(r"표?(?:[을를]|에|대로)\s")          # "평가 기준을 보며", "기준에 따라": 기준을 적은 것이 아니라 한 일이다
_ABLE = re.compile(r"수\s?있다\s*[.!?]?\s*$")
_CAN = re.compile(r"(?:수\s?있다|한다|하기|[가-힣]다)\s*[.!?]?\s*$")


def _unquoted_end(memo: str, at: int) -> int:
    """따옴표가 없는 기준의 끝. "~이고 민지는 …했어"의 뒤 절과 "기준 [코드] 수업에서 …했어"는 한 일이다."""
    sentence = _SENTENCE.match(memo, at)
    cut = _DEED_AFTER.search(sentence.group())
    if cut:
        return at + cut.start()
    return at if _DID.search(sentence.group()) else sentence.end()


def _criterion_end(memo: str, at: int) -> int:
    quote = _QUOTE.match(memo, _BEFORE_QUOTE.match(memo, at).end())
    if quote:
        end = quote.end()
        while (gap := _BETWEEN_QUOTES.match(memo, end)) and (quote := _QUOTE.match(memo, gap.end())):
            end = quote.end()
        return end
    first = _SENTENCE.match(memo, at).group()
    if _USED.match(first) and not _ABLE.search(first):
        return at
    end, able = _unquoted_end(memo, at), bool(_ABLE.search(first))          # "~할 수 있다" 뒤의 "표로 정리한다"는 관찰한 일이다
    while end < len(memo):          # 뒤에 이어지는 목록과 "~할 수 있다"
        start = end + len(memo[end:]) - len(memo[end:].lstrip())
        item = _LIST_LINE.match(memo, start) if "\n" in memo[end:start] or start and memo[start - 1] == "\n" else None
        following = item or _SENTENCE.match(memo, start)
        if not following.group().strip() or _DID.search(following.group()) or not item and not (_ABLE if able else _CAN).search(following.group()):
            break
        end = following.end()
    return end


@lru_cache(maxsize=256)
def split_criterion(memo: str) -> tuple[tuple[str, ...], str]:
    """(평가 기준 글들, 평가 기준을 뺀 메모)."""
    parts, left, at = [], [], 0
    for label in _CRITERION_LABEL.finditer(memo):
        if label.start() < at:
            continue
        line = memo.rfind("\n", 0, label.start()) + 1
        ahead = memo[max(line, at):label.start()]
        if ahead.endswith("(") and memo[label.end():label.end() + 1] == ")" and _CAN.search(ahead[:-1]):          # "원리를 설명할 수 있다(평가 기준)"
            parts.append(ahead[:-1])
            left.append(memo[at:label.start() - len(ahead)])
            at = label.end() + 1
            continue
        end = _criterion_end(memo, label.end())
        parts.append(memo[label.end():end])
        left.append(memo[at:label.start()])
        at = end
    return tuple(parts), " ".join([*left, memo[at:]])


# ---- 교사가 준 평가 결과
_RESULT = re.compile(r"(?<!결승점에\s)도달|충족|만족(?:했|함|하)|기준[을은]?\s?(?:모두\s|다\s|전부\s)?채[웠움워]|(?:평가|결과)[는은가이]?\s(?:결과[는은가]?\s)?['‘\"]?(?:[A-E]|상|중|하)['’\"]?(?:이[야다에]|임|야|\s?받|[.\s]*$)|달성(?!\s?(?:계획|목표))|통과했|만점(?!\s?(?:수행|평가|중|에|짜리))|기준(?:에|대로)\s?맞|(?:수행|성취)\s?수준"
                     r"|(?:[A-E]|(?<![가-힣])(?:상|하|최고)|(?<![가-힣]\s)(?<![가-힣])중)['’\"”]?\s?(?:수준|등급|단계)(?!의\s?(?:문제|문항|책|글))")
_PRAISE = re.compile(r"잘\s?(?:했|함|해)|해냈|우수(?!\s?(?:사례|작))|\d+\s?점(?!\s?(?:만점|짜리|슛|차))")
_ABOUT_ALL = re.compile(r"기준|평가|수행|과제|모두|(?<![가-힣])다\s|전부|결과|점수|받")
SHORT = 10          # "잘했어.", "만점이야."처럼 결과만 적은 문장


def has_result(memo: str) -> bool:
    """교사가 평가 결과를 주었는가. "역할 나누기는 잘했어", "3점 슛"은 평가 결과가 아니다."""
    return bool(_RESULT.search(memo)) or any(
        _PRAISE.search(one) and (_ABOUT_ALL.search(one) or len(re.sub(r"\s", "", one)) <= SHORT) for one in re.split(r"[.!?\n]", split_criterion(memo)[1]))


# ---- 메모의 목적과 문장의 목적이 같은 일을 말하는가
def _heads(text: str) -> set[int]:
    """낱말의 첫 글자에서 받침을 뺀 것. "찾게"와 "찾을", "돕기"와 "도와"를 같게 본다."""
    return {(ord(word[0]) - 0xAC00) // 28 for word in re.findall(r"[가-힣]+", text) if word not in _EMPTY}


_EMPTY = frozenset("수 있도록 있게 있게끔 하기 위해 위하여 위한 더 잘 그 이 저 것 있는 있을 함께 모두".split())


def same_aim(phrase: str, told: list[str]) -> bool:
    return any(_heads(phrase) & _heads(one) for one in told)
