"""초안과 고친 글을 낱말로 견주어 바꾼 곳 표에 없는 고침과, 고치다 빠진 계기를 찾는다 (answer_revise.py가 부름). 표준 라이브러리만 쓴다.

표에 줄이 하나라도 있는 문장은 다른 고침이 말없이 지나갔다 (2027-01-01 네 앱 시험: "넘겨줌"이 "전달함"으로 바뀐 것이 표에 없었다).
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import NamedTuple

from answer_memo_lines import WORD
from answer_revise_facts import sound

NEAR_GAP = 1          # 그대로인 낱말이 이만큼뿐이면 앞뒤 고침을 한 줄로 묶는다
LONG_CONTEXT = 1
TOKEN = re.compile(r"\S+")
# 다음 행동의 계기를 말한 마디의 풀이말: "어려워하자", "갈리면", "물을 때". "혼자", "그림자", "하고자", "내자고"는 아니다
_NOT_CAUSE = (r"(?:혼|각|저|의|모|타|글|숫|상|과|기|학|환|화|독|용|비|제|여|남|탁|액|판|피|주|약|한|문|철|전|양|입|원|분|부|투|감|그림|참여|사용|소비|연구|관계|담당|발표|진행|기록|책임|참가|생산|관람|당사|보호|봉사|개발|지도|후보|당선|토론|사회)자|"
              r".*[고려]자|화면|장면|측면|방면|표면|단면|평면|정면|수면|지면|도면|반면|이면|가면|라면|대면|내면|전면|외면|겉면|윗면|옆면|아랫면")
CAUSE_END = re.compile(r"(?<![가-힣])([가-힣]+(?:자|면))(?=[\s,])|(?<![가-힣])([가-힣]+)\s때(?:는|에|에는|마다)?(?=[\s,])")
SUBJECT = re.compile(r"[가-힣]+(?:이|가|은|는|을|를|에|게|도|로)\s(?:[가-힣]+\s){0,3}$")
CLAUSE_START = re.compile(r"[.,]\s|(?<=[가-힣][고며])\s|(?<=하여)\s|(?<=에서)\s|(?<=에서는)\s")
OWNER = re.compile(r"(?<![가-힣])([가-힣]+?)(?:이|가)(?=\s)")
PERSON_WORD = re.compile(r"(?<![가-힣])((?:친구|학생|모둠원|조원|팀원|부원|급우|아이|후배|선배|동급생|관객|청중|손님|짝)들?)(?=[이가은는을를에의과와도]|께|\s)")
PEOPLE = re.compile(r"(?:친구|학생|모둠원|조원|팀원|부원|급우|아이|후배|선배|동급생|관객|청중|손님|짝)들?$")
# 여럿이 그 자리에서 겪은 상황. 한 학생의 부족을 말한 "친구가 어려워하자"와 달리 누구인지 좁혀지지 않고 다음 행동의 까닭이 된다
GROUP_SCENE = re.compile(r"(?<![가-힣])(?:친구|학생|모둠원|조원|팀원|부원|급우|아이|후배|선배|동급생)들(?:이|은|도)\s[^.,]{0,30}?(?:어려워하|힘들어하|낯설어하|당황하|헷갈려\s?하)(?:자|면|는\s것을\s보고)(?=[\s,])")


class Edit(NamedTuple):
    """바뀐 자리 하나. 글자 자리는 초안과 고친 글에서 센다."""
    old: str
    new: str
    old_at: tuple[int, int]
    new_at: tuple[int, int]


class Row(NamedTuple):
    """바꾼 곳 표의 한 줄이 초안과 고친 글에서 차지한 자리들."""
    old: list[tuple[int, int]]
    new: list[tuple[int, int]]


def _tokens(text: str) -> list[tuple[str, int, int]]:
    return [(match[0], match.start(), match.end()) for match in TOKEN.finditer(text)]


def _merged(codes: list[tuple], ends: set[int]) -> list[list[int]]:
    """한 문장 안에서 가까이 붙은 고침을 묶는다. ends는 초안에서 문장이 끝난 낱말의 번호. "같은 흙을 → 같은 흙의 산성도를"처럼 낱말 하나를 사이에 두고 잘게 갈리면 읽을 수 없다."""
    found: list[list[int]] = []
    for tag, first, last, start, end in codes:
        if tag == "equal":
            continue
        near = found and not ends & set(range(found[-1][1] - 1, first))
        if near and first - found[-1][1] <= NEAR_GAP and start - found[-1][3] <= NEAR_GAP:
            found[-1][1], found[-1][3] = last, end
        else:
            found.append([first, last, start, end])
    return found


def _split_at_ends(spot: list[int], before: list[tuple], after: list[tuple]) -> list[list[int]]:
    """두 문장에 걸친 고침을 마침표에서 나눈다. 양쪽의 마침표 수가 다르면 문장을 합치거나 나눈 것이라 그대로 둔다."""
    first, last, start, end = spot
    cuts = [[number + 1 for number in range(low, high - 1) if words[number][0].endswith(".")] for low, high, words in ((first, last, before), (start, end, after))]
    if not cuts[0] or len(cuts[0]) != len(cuts[1]):
        return [spot]
    olds, news = [first, *cuts[0], last], [start, *cuts[1], end]
    return [[olds[number], olds[number + 1], news[number], news[number + 1]] for number in range(len(olds) - 1)]


def _with_context(spot: list[int], before: int, after: int) -> list[int]:
    """더하거나 빼기만 한 자리는 옆 낱말을 함께 보인다. 빈칸만으로는 어디인지 알 수 없다."""
    first, last, start, end = spot
    if first < last and start < end:
        return spot
    if last < before and end < after:
        return [first, last + LONG_CONTEXT, start, end + LONG_CONTEXT]
    return [max(0, first - LONG_CONTEXT), last, max(0, start - LONG_CONTEXT), end]


def edits(old: str, new: str) -> list[Edit]:
    """낱말로 견준 모든 고침."""
    before, after = _tokens(old), _tokens(new)
    codes = SequenceMatcher(None, [word for word, *_ in before], [word for word, *_ in after], autojunk=False).get_opcodes()
    found = []
    sentence_ends = {number for number, (word, *_) in enumerate(before) if word.endswith(".")}
    for spot in [part for spot in _merged(codes, sentence_ends) for part in _split_at_ends(spot, before, after)]:
        gone, came = " ".join(word for word, *_ in before[spot[0]:spot[1]]), " ".join(word for word, *_ in after[spot[2]:spot[3]])
        if not gone and len(came.split()) > 1:          # 옮겨 간 자리는 떠난 자리에서 한 번만 알린다
            at = (after[spot[2]][1], after[spot[3] - 1][2])
            found += [] if came in old else [Edit("", new[slice(*at)], (0, 0), at)]
            continue
        if not came and len(gone.split()) > 1:
            at = (before[spot[0]][1], before[spot[1] - 1][2])
            found.append(Edit(old[slice(*at)], "", at, (0, 0)))
            continue
        first, last, start, end = _with_context(spot, len(before), len(after))
        old_at = (before[first][1], before[last - 1][2]) if first < last else (0, 0)
        new_at = (after[start][1], after[end - 1][2]) if start < end else (0, 0)
        if old[slice(*old_at)].endswith(".") and new[slice(*new_at)].endswith("."):          # 문장 끝의 마침표는 고친 것이 아니다
            old_at, new_at = (old_at[0], old_at[1] - 1), (new_at[0], new_at[1] - 1)
        found.append(Edit(old[slice(*old_at)], new[slice(*new_at)], old_at, new_at))
    return found


def _inside(at: tuple[int, int], spots: list[tuple[int, int]]) -> bool:
    return any(start <= at[0] and at[1] <= end for start, end in spots)


def _untold_part(text: str, at: tuple[int, int], told: list[tuple[int, int]]) -> tuple[int, int]:
    """이미 표에 적힌 앞뒤 낱말을 뺀 자리."""
    words = [(start, end) for _, start, end in _tokens(text) if at[0] <= start and end <= at[1] + 1]
    while words and _inside(words[0], told):
        words.pop(0)
    while words and _inside(words[-1], told):
        words.pop()
    return (words[0][0], min(words[-1][1], at[1])) if words else at


def _touches(at: tuple[int, int], spots: list[tuple[int, int]]) -> bool:
    return any(start < at[1] and at[0] < end for start, end in spots)


def _is_told(edit: Edit, row: Row) -> bool:
    """표의 한 줄이 이 고침을 알렸는가. 같은 말이 여러 문장에 있으므로 초안 쪽과 고친 글 쪽이 함께 맞아야 한다."""
    old_in, new_in = bool(edit.old) and _inside(edit.old_at, row.old), bool(edit.new) and _inside(edit.new_at, row.new)
    if old_in and (not edit.new or not row.new) or new_in and (not edit.old or not row.old):
        return True
    return old_in and _touches(edit.new_at, row.new) or new_in and _touches(edit.old_at, row.old)


def untold_edits(old: str, new: str, rows: list[Row]) -> list[Edit]:
    """바꾼 곳 표의 어느 줄에도 들지 않은 고침."""
    found, told_old, told_new = [], [spot for row in rows for spot in row.old], [spot for row in rows for spot in row.new]
    for edit in edits(old, new):
        if any(_is_told(edit, row) for row in rows):
            continue
        old_at, new_at = _untold_part(old, edit.old_at, told_old), _untold_part(new, edit.new_at, told_new)
        found.append(Edit(old[slice(*old_at)], new[slice(*new_at)], old_at, new_at))
    return found


def in_group_scene(text: str, start: int, old: str) -> bool:
    """초안에 있던 "친구들이 그래프를 어려워하자" 안의 자리인가."""
    return any(match.start() <= start < match.end() and any(_same_scene(match[0], known[0]) for known in GROUP_SCENE.finditer(old)) for match in GROUP_SCENE.finditer(text))


def _same_scene(new: str, old: str) -> bool:
    """무엇을 어려워했는지까지 같은 장면인가. 사람을 부르는 말은 달라도 된다 (급우들, 친구들)."""
    (_, *new_words, new_verb), (_, *old_words, old_verb) = new.split(), old.split()
    shared = {sound(word) for word in new_words} & {sound(word) for word in old_words}
    return sound(new_verb) == sound(old_verb) and (bool(shared) or not new_words)


def _closest(sentence: str, new: str) -> str:
    """고친 글에서 이 문장을 옮겨 쓴 문장과 그 다음 문장. 나눠 쓴 문장도 함께 본다."""
    parts, words = re.split(r"(?<=\.)\s", new), {sound(word) for word in WORD.findall(sentence)}
    shared = [len(words & {sound(word) for word in WORD.findall(part)}) for part in parts]
    at = shared.index(max(shared))
    return " ".join(parts[at:at + 2])


def _is_there(verb: str, text: str) -> bool:
    """계기의 풀이말이 남았는가. "어려워하자"를 "어려움을 겪자"로 바꾼 것은 남은 것이다."""
    words = WORD.findall(text)
    return verb[0] in {word[0] for word in words if len(word) > 1} if len(verb) <= 2 else sound(verb) in {sound(word) for word in words}


def _keeps_cause(clause: str, verb: str, near: str) -> bool:
    """계기가 남았는가. 여러 사람이 겪은 일은 누가 겪었는지까지 남아야 한다. 빼면 학생 자신의 일로 읽힌다."""
    owners = OWNER.findall(clause)
    person = [word for word in owners if PEOPLE.search(word)]
    if person:
        return _is_there(verb, near) and any(other.endswith("들") == word.endswith("들") for word in person for other in PERSON_WORD.findall(near))          # "급우들"을 "친구들"로 바꾼 것은 같은 사람이다
    return _is_there(verb, near) or any(re.search(rf"(?<![가-힣]){word}(?:이|가|은|는|을|를|에|의|도)(?![가-힣])", near) for word in owners)          # "질문이 나오자" → "질문을 받고"


def _told_at(sentence: str, at: int, reasoned: list[str]) -> bool:
    """까닭을 적은 구절이 이 계기의 자리를 덮는가. 다른 장면에 적은 까닭은 세지 않는다."""
    return any(sentence.rstrip(".") in phrase or any(match.start() <= at < match.end() for match in re.finditer(re.escape(phrase), sentence)) for phrase in reasoned if phrase)


def lost_causes(changed: list[str], new: str, reasoned: list[str]) -> list[str]:
    """바뀐 문장에서 까닭 없이 사라진 계기. reasoned는 까닭을 적은 바꾼 곳의 초안 구절."""
    lost = []
    for sentence in changed:
        near = _closest(sentence, new)
        for match in CAUSE_END.finditer(sentence):
            verb, before = match[1] or match[2], sentence[:match.start()]
            clause = CLAUSE_START.split(before)[-1]
            told = _told_at(sentence, match.start(), reasoned)
            if re.fullmatch(_NOT_CAUSE, verb) or not SUBJECT.search(before) or told or _keeps_cause(clause, verb, near):
                continue
            lost.append(f"{clause}{match[0]}".strip())
    return list(dict.fromkeys(lost))
