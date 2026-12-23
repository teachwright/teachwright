"""서답형 채점표의 칸끼리, 칸과 인정 범위가 어긋나는지 본다. 표준 라이브러리만 쓴다.

r74 문항 1에서 구분만 맞힌 답은 0점인데 구분을 틀리고 자료만 옮긴 답은 3점이었고, 수행 수준으로는 만점이 아닌 답을 인정 범위가 만점으로 올렸다.
"""

from __future__ import annotations

import re

from fill_exam_judge import ask
from fill_exam_parse import WRITTEN
from fill_exam_rubric import AFTER_RUBRIC, WRITTEN_TITLE, rubric_levels

ANSWER = r"(?:구분|분류|판단|종류|결론|이름|예상)"
# "분류를 빠뜨렸거나 틀리게 분류함"도 답이 틀린 칸이다. "판단이 틀렸다고 썼으나"는 학생이 남의 말을 판단한 것이라 뺀다
WRONG_ANSWER = re.compile(ANSWER + r"(?:이|가|은|는|을|를|도)?\s?(?:(?:빠뜨리|빠뜨렸|쓰지 않|쓰지 않았|없|빠지|빠졌)거나\s)?(?:틀리|틀림|틀렸|맞지 않|옳지 않|잘못)(?!다고|다는)|(?:틀리게|잘못)\s?" + ANSWER)
ANSWER_ALONE = re.compile(ANSWER + r"만\s?(?:맞|옳|바르|쓰|썼|쓴|씀|적|하|했|함)")
ASKS_EVIDENCE = re.compile(r"(?:결과|자료|표|그래프|기록|값)(?:의|에서|를|을|와|과)?[^.]{0,14}(?:근거|들어|이용|바탕)")
EVIDENCE = re.compile(r"결과|자료|그래프|기록|표의|표에서|값")
QUOTED = re.compile(r"‘([^’]*)’|“([^”]*)”|'([^']*)'|\"([^\"]*)\"")
QUOTED_MIN = 12
ONLY_THIS = re.compile(r"([가-힣]+)만\s(?:들어|들고|쓴|써|쓰|씀|비교|견주|견준|견줌|설명)")
COUNTS = {"하나", "가지", "한쪽", "일부", "답"}     # "하나만"은 무엇인지 말하지 않아 같은 답인지 알 수 없다
ONE_SIDE = re.compile(r"^(.*?)(?:다고|라고|이라고)?만\s(?:쓰고|썼으나|들고|들어)(.*(?:않음|없음|빠짐))")
EITHER = re.compile(r"하나만|한 가지만|가운데|또는|거나|중 ")
JOINED = re.compile(r"(?:므로|이어서|여서|아서|어서|때문에|있어)[,\s]")     # 한쪽이 다른 쪽의 까닭이 되는 만점 칸

COMMON_STEMS = {"쓰지", "않음", "없음", "까닭", "근거", "들지", "설명", "관련", "위치", "이라", "라는", "있음", "있다"}


def _elements(levels: list[tuple[float, str]]) -> list[list[tuple[float, str]]]:
    """채점 요소마다 나눈 칸. 점수가 다시 올라가거나 만점이 또 나오면 다음 요소다."""
    found: list[list[tuple[float, str]]] = []
    for at, level in enumerate(levels):
        if at == 0 or level[0] > levels[at - 1][0] or level[0] == found[-1][0][0]:
            found.append([])
        found[-1].append(level)
    return found


def _accepted(key: object) -> dict[int, list[str]]:
    """서답형 번호마다, 인정 범위에서 만점을 준다고 한 문장."""
    found: dict[int, list[str]] = {}
    number = 0
    for block in key if isinstance(key, list) else []:
        text = str(block.get("text", "")) if isinstance(block, dict) else ""
        if isinstance(block, dict) and block.get("type") == "heading":
            title = WRITTEN_TITLE.search(text)
            number = int(title.group(1)) if title else 0 if AFTER_RUBRIC.search(text) else number
        elif number and "인정" in text:
            found.setdefault(number, []).extend(part for part in re.split(r"(?<=다)\.\s*|\n", text) if re.search(r"만점|정답으로|맞[은는] (?:답|것)으로", part))
    return found


def _is_one_side(part: str, full: str) -> bool:
    """만점 칸의 두 내용 가운데 뒤쪽만 쓴 답의 칸인가. 앞쪽만 쓴 답은 문두를 채우고도 들어갈 칸이 없게 된다."""
    joined, sides = JOINED.search(full), ONE_SIDE.search(part)
    if joined is None or sides is None or EITHER.search(part):
        return False
    first, second = full[:joined.start()], full[joined.end():]
    told = _stems(sides[1])                                              # "나트륨과 비슷하다"의 끝말이 뒤쪽에만 있어야 뒤쪽만 쓴 답이다
    return bool(told) and told[-1] in second and told[-1] not in first and any(stem in first for stem in _stems(sides[2]))


def _stems(told: str) -> list[str]:
    return [word[:2] for word in re.findall(r"[가-힣]{2,}", told) if word[:2] not in COMMON_STEMS]


def _saw(char: str) -> bool:
    """"나뉘었", "변했"처럼 지난 일을 적는 글자(받침 ㅆ)인가. "있"과 "겠"은 뺀다."""
    return "가" <= char <= "힣" and (ord(char) - ord("가")) % 28 == 20 and char not in "있겠"


def _states_no_evidence(told: str) -> bool:
    """따옴표로 든 긴 답 가운데, 본 일(지난 일이나 수)을 적지 않고 뜻만 쓴 것이 있는가."""
    answers = ["".join(groups) for groups in QUOTED.findall(told)]
    return any(len(answer) >= QUOTED_MIN and not re.search(r"\d", answer) and not any(map(_saw, answer)) for answer in answers)


def _table_notes(where: str, asked: str, element: list[tuple[float, str]]) -> list[str]:
    top = element[0][0]
    parts = [text for points, text in element if 0 < points < top]
    zeros = [text for points, text in element if points == 0]
    notes = [ask(f'{where}: 답(구분, 판단, 종류)이 틀려도 "{part}"에 점수를 주는데, 답만 맞힌 "{zero}"은 0점입니다. 자료를 옮겨 적기만 한 답이 답을 맞힌 답보다 높아집니다. '
                 "둘 중 고르는 답이면 답만 맞힌 답은 0점으로 두고, 답이 틀린 칸도 0점으로 내려 주세요. 여럿 가운데 고르거나 스스로 구하는 답이면 답만 맞힌 답에 부분 점수를 주어도 됩니다", ("점수가 맞음",), asked, part, zero)
             for part in parts if WRONG_ANSWER.search(part) for zero in zeros if ANSWER_ALONE.search(zero)]
    alone = [text for text in parts if _is_one_side(text, element[0][1])]
    if len(alone) == 1 and len(parts) == 1:
        notes.append(ask(f'{where}: 만점은 두 내용을 이어 쓴 답인데("{element[0][1]}") 부분 점수는 한쪽만 쓴 답("{alone[0]}")에만 있습니다. 반대쪽만 쓴 답이 들어갈 칸이 없습니다. '
                         '부분 점수 칸에 "또는 …만 씀"을 더해 주세요', ("반대쪽만 쓴 답은 없음",), asked, element))
    return notes


def _accepted_notes(where: str, asked: str, levels: list[tuple[float, str]], accepted: list[str]) -> list[str]:
    notes = [ask(f'{where}: 문두는 결과나 자료를 근거로 들라고 했는데 인정 범위의 "{told}"은 근거 없이 쓴 답도 만점으로 올립니다. '
                 '"결과와 이어 썼으면"을 더하거나 빼 주세요', ("근거가 들어 있음",), asked, told)
             for told in accepted if ASKS_EVIDENCE.search(asked) and _states_no_evidence(told) and not EVIDENCE.search(told)]
    for told in accepted:
        words = {match.group(1) for match in ONLY_THIS.finditer(told)} - COUNTS
        same = [text for element in _elements(levels) for points, text in element if points < element[0][0] and words & {match.group(1) for match in ONLY_THIS.finditer(text)}]
        if same:
            notes.append(ask(f'{where}: 인정 범위의 "{told}"은 만점인데 수행 수준의 "{same[0]}"은 만점이 아닙니다. 같은 답이 두 점수로 읽힙니다. '
                             "만점이 되려면 무엇을 함께 써야 하는지 인정 범위에 적어 주세요", ("다른 답임",), told, same))
    return notes


def scoring_notes(named: list[tuple[str, dict]], key: object) -> list[str]:
    levels, accepted = rubric_levels(key), _accepted(key)
    notes: list[str] = []
    for number, item in enumerate((item for _, item in named if item.get("type") == WRITTEN), 1):
        where, asked, found = f"서답형 {number}", "\n".join([str(item.get("stem")), str(item.get("box"))]), levels.get(number, [])
        notes += [note for element in _elements(found) for note in _table_notes(where, asked, element)]
        notes += _accepted_notes(where, asked, found, accepted.get(number, []))
    return notes
