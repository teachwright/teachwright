"""AI가 자주 틀리는 문항 꼴을 지시에서 검사한다: <보기> 조합, 변인 문항, 정답만 꼴이 다른 선지. 표준 라이브러리만 쓴다.

선지마다 까닭을 쓰게 했더니 "ㄱ, ㄴ"의 까닭에 "ㄱ"의 까닭을 베꼈고, "같게 해야 하는 조건"의 정답이 알아보려는 조건이었다
(Codex 호환 시험 10차 문제 25·27, 2026-12-15). 지시에 적는 법:
    "verdicts": {"ㄱ": "맞음: 까닭", "ㄴ": "틀림: 까닭", "ㄷ": "맞음: 까닭"}                       <보기>(ㄱㄴㄷ) 조합 문항
    "variables": {"change": "빛의 세기", "keep": ["온도", "물의 양"], "measure": "기포 수"}       변인을 묻는 문항
    "key": ["ㄱ"]                                                                    <보기> 조합 문항에서 핵심 개념을 판단하는 보기 (없어도 된다)
"""

from __future__ import annotations

import re

from fill_exam_judge import ask
from fill_exam_asks import ask_problem, asked_side
from fill_exam_parse import CIRCLED, WRITTEN
from fill_hwpx import FillError, is_text

STATEMENT = re.compile(r"\s*(맞음|틀림)\s*[:：]\s*(.*\S)\s*", re.S)
CONSONANTS = re.compile(r"\s*[①-⑤]?\s*[ㄱ-ㅎ](?:\s*[,·]\s*[ㄱ-ㅎ])*\s*")
VARIABLE_KEYS = {"change": "바꾸는 것", "keep": "같게 하는 것", "measure": "재는 것"}
SAME = re.compile(r"(?:같게|일정하게|똑같이)\s*(?:해야|할|하는|유지)|통제\s*변인")
DIFFERENT = re.compile(r"다르게\s*(?:해야|할|하는)|조작\s*변인")
ASKS_CONDITION = re.compile(r"조건|변인|것은|요인")
NOT_CONDITION = re.compile(r"까닭|이유|아닌|않|짝")
EXCEPT = re.compile(r"제외|이외|외에|외의|나머지")
JOINED = re.compile(r"[가-힣A-Za-z]{1,}[와과]\s+\S")
# "세포벽은 식물 세포에서만 관찰되지 않는다"는 "그곳에만 있지는 않다"로도 읽혀 맞는 말이 된다 (호환 시험 문제 28, 2026-12-16)
TWO_WAYS = re.compile(r"(?:(?<!지)만|모두|모든|항상|반드시)\s(?:(?!고\s|며\s|지만\s|,).)*?(?:지(?:는)?\s?(?:않|못)|아니)")
BOGI_MARKS = "ㄱㄴㄷㄹㅁㅂㅅ"
_LABEL = r"(?:[ㄱ-ㅎ㉠-㉻㉮-㉻ⓐ-ⓩ갑을병정무A-E]|\([가-하]\))"
LABEL_SET = re.compile(rf"\s*[①-⑤]?\s*{_LABEL}(?:\s*[,·]\s*{_LABEL})*\s*")
ALL_THAT_APPLY = re.compile(r"있는\s?대로|모두|모든|전부|빠짐없이")
ANSWER_BOX = re.compile(r"\s*[\[<(]?\s*(?:서술형|서답형|논술형|단답형)?\s*(?:예시\s*)?(?:답안|답)\s*(?:란|칸|쓰기)?\s*[\]>):：]?\s*")
VARIABLES_GUIDE = ('variables에 실험 계획을 먼저 적어 주세요: "variables": {"change": "바꾸는 것 하나", "keep": ["같게 하는 것", …], "measure": "재는 것"}. '
                   "문두에는 무엇을 알아보는 실험인지 밝히고, 정답과 까닭이 이 계획과 맞는지 견줍니다")


def _parts(choice: object) -> tuple[str, ...]:
    return tuple(part.strip() for part in re.split(r"[,·]", str(choice).lstrip(CIRCLED + " ")))


def is_statement_set(choices: list) -> bool:
    """모든 선지가 ㄱㄴㄷ 조합인가."""
    return bool(choices) and all(CONSONANTS.fullmatch(str(choice)) for choice in choices)


def _statement_marks(item: dict) -> str:
    return BOGI_MARKS[:len(item.get("bogi") or [])]


def check_key_statements(item: dict, choices: list[str], where: str) -> None:
    """key는 <보기> 조합 문항에서 핵심 개념을 판단하는 보기의 글자 목록이다."""
    if "key" not in item:
        return
    marks, key = _statement_marks(item), item["key"]
    if not marks or not is_statement_set(choices) or all(len(_parts(choice)) == 1 for choice in choices):
        raise FillError(f'{where}: key는 <보기>(bogi)의 ㄱㄴㄷ을 "ㄱ, ㄴ"처럼 묶어 고르는 조합 문항에만 적습니다. 지워 주세요')
    if not isinstance(key, list) or not key or not all(isinstance(mark, str) for mark in key):
        raise FillError(f'{where}: key는 핵심 개념을 판단하는 보기의 글자 목록이어야 함 (예: "key": ["ㄱ"])')
    unknown = [mark for mark in key if mark not in list(marks)]
    if unknown:
        shown = ", ".join(f'"{mark}"' for mark in unknown)
        raise FillError(f"{where}: key의 {shown}는 <보기>에 없음. {', '.join(marks)} 가운데에서 적어 주세요")
    if len(set(key)) != len(key):
        raise FillError(f"{where}: key에는 같은 보기를 한 번만 적어 주세요")


def _object(word: str) -> str:
    """"ㄱ, ㄷ을"처럼 목적격 조사를 붙인다. ㄱㄴㄷ은 모두 받침으로 끝나는 이름(기역, 니은…)이다."""
    last = word[-1]
    return word + ("을" if "ㄱ" <= last <= "ㅎ" or "가" <= last <= "힣" and (ord(last) - ord("가")) % 28 else "를")


def check_statements(item: dict, choices: list[str], where: str) -> None:
    """ㄱㄴㄷ마다 적은 맞음·틀림으로 정답 조합이 하나이고 answer와 같은지 본다."""
    verdicts = item["verdicts"]
    names = sorted({part for choice in choices for part in _parts(choice)})
    if item.get("bogi") and is_statement_set(choices):
        names = [chr(code) for code in (0x3131, 0x3134, 0x3137, 0x3139, 0x3141, 0x3142, 0x3145)][:len(item["bogi"])]
    shown = ", ".join(names)
    if not isinstance(verdicts, dict) or not set(names) <= set(verdicts):
        raise FillError(f'{where}: verdicts는 선지가 아니라 {shown}마다 적어야 함. 예: "verdicts": {{"{names[0]}": "맞음: 까닭", "{names[-1]}": "틀림: 까닭"}}')
    found = {name: STATEMENT.fullmatch(str(text)) for name, text in verdicts.items()}
    if not all(found.values()):
        raise FillError(f'{where}: verdicts의 {", ".join(name for name, one in found.items() if not one)}에 "맞음: 까닭"이나 "틀림: 까닭"을 적어 주세요')
    if problem := ask_problem(item.get("stem", ""), item.get("asks")):
        raise FillError(f"{where}: {problem}")
    side = asked_side(item.get("stem", ""), item.get("asks"))
    picked = {name for name, one in found.items() if one[1] == side}
    rights = [number for number, choice in enumerate(choices, 1) if set(_parts(choice)) == picked]
    if not rights:
        raise FillError(f"{where}: verdicts대로면 {_object(', '.join(sorted(picked)) or '아무것도 아닌 것')} 고른 선지가 없음. 문항을 다시 풀고 선지 조합을 고쳐 주세요")
    if item["answer"] not in rights:
        raise FillError(f"{where}: verdicts대로면 정답은 {rights[0]}번인데 answer는 {item['answer']}번임. 진술을 하나씩 다시 풀어 주세요")


def statement_lines(item: dict) -> list[str]:
    """<보기> 문항의 해설 줄."""
    mark = CIRCLED[item["answer"] - 1]
    particle = "이" if mark in "①③" else "가"          # 일이, 이가, 삼이, 사가, 오가
    chosen = _object(", ".join(_parts(item["choices"][item["answer"] - 1])))
    return [f"{name} {str(text).strip()}" for name, text in item["verdicts"].items()] + [f"따라서 {chosen} 고른 {mark}{particle} 정답이다."]


def _tight(text: object) -> str:
    return re.sub(r"\s", "", str(text)).lstrip(CIRCLED).rstrip(".")


def check_variables(item: dict, where: str) -> None:
    """변인을 묻는 문항이면 실험 계획을 적게 하고, 묻는 것과 정답이 그 계획과 맞는지 본다."""
    stem = str(item.get("stem", ""))
    same, different = SAME.search(stem), DIFFERENT.search(stem)
    plan = item.get("variables")
    if plan is None:
        if same or different or "변인" in stem:
            raise FillError(f"{where}: {VARIABLES_GUIDE}")
        return
    keeps = plan.get("keep") if isinstance(plan, dict) else None
    if (not isinstance(plan, dict) or set(plan) != set(VARIABLE_KEYS) or not isinstance(keeps, list) or not keeps
            or not all(is_text(one) and _tight(one) for one in (plan["change"], plan["measure"], *keeps))):
        raise FillError(f"{where}: {VARIABLES_GUIDE}")
    choices = [_tight(choice) for choice in item.get("choices") or []]
    if not choices or bool(same) == bool(different) or NOT_CONDITION.search(stem) or not ASKS_CONDITION.search(stem) or is_statement_set(item["choices"]):
        return
    change, right = _tight(plan["change"]), choices[item["answer"] - 1]
    if different:
        if change not in right:
            raise FillError(f"{where}: 다르게 할 조건을 묻는데 정답 선지에 바꾸는 것({plan['change']})이 없음. 문두·정답·variables를 다시 견주어 주세요")
        return
    if change in right and not EXCEPT.search(right):
        raise FillError(f"{where}: 같게 할 조건을 묻는데 정답 선지가 바꾸는 것({plan['change']})임. 같게 하는 것이 정답이 되게 문항을 고쳐 주세요")
    if not any(_tight(keep) in right for keep in keeps) and not EXCEPT.search(right):
        raise FillError(f"{where}: 정답 선지가 variables의 같게 하는 것에 없음. 문두·정답·variables를 다시 견주어 주세요")
    also = [number for number, choice in enumerate(choices, 1) if number != item["answer"] and choice in map(_tight, keeps)]
    if also:
        raise FillError(f"{where}: {', '.join(map(str, also))}번도 같게 하는 것이라 정답이 둘 이상임. 오답을 같게 하는 것이 아닌 조건으로 고쳐 주세요")


def variable_line(item: dict) -> list[str]:
    plan = item.get("variables")
    return [" / ".join(f"{label}: {', '.join(plan[key]) if key == 'keep' else plan[key]}" for key, label in VARIABLE_KEYS.items())] if plan else []


def reading_notes(named: list[tuple[str, dict]]) -> list[str]:
    """두 가지로 읽힐 수 있는 부정 선지와, 자료 대신 답안 칸 글을 넣은 서답형 box를 알린다. 고치거나 판단을 적어야 파일이 나온다."""
    notes = []
    for where, item in named:
        texts = [*(item.get("choices") or []), *(item.get("bogi") or [])]
        doubtful = [f'"{text}"' for text in texts if TWO_WAYS.search(str(text))]
        if doubtful:
            notes.append(ask(f"{where}: {', '.join(doubtful)}는 부정이 어디까지 걸리는지에 따라 두 가지로 읽힐 수 있습니다(모두 아니다 / 모두 그런 것은 아니다). "
                         "둘 다로 읽어 보고, 한쪽이 맞는 말이면 부정을 빼고 고쳐 주세요(예: 식물 세포에서만 관찰된다). 어느 쪽으로 읽어도 판정이 같은지 봅니다", ("판정 같음",), doubtful))
        box = item.get("box")
        lines = [box] if isinstance(box, str) else box or []
        if item.get("type") == WRITTEN and any(ANSWER_BOX.fullmatch(str(line)) for line in lines):
            notes.append(ask(f"{where}: 서답형 box는 자료를 넣는 곳입니다. 답 쓰는 칸은 도구가 만드니 답안 칸 제목과 되풀이한 물음을 지워 주세요", ("자료임",), lines))
    return notes


def _skipped(item: dict) -> list[tuple[str, str]]:
    """(판단하지 않아도 답이 정해지는 핵심 보기, 그 보기를 판단하게 만드는 선지) 목록. 핵심 보기만 답이면 그런 선지가 없어 빈 글."""
    sets = {frozenset(_parts(choice)) for choice in item["choices"]}
    right = frozenset(_parts(item["choices"][item["answer"] - 1]))
    return [(mark, ", ".join(sorted(right ^ {mark}))) for mark in item["key"] if right ^ {mark} not in sets]


def key_statement_notes(named: list[tuple[str, dict]]) -> list[str]:
    """핵심 보기를 판단하지 않고 다른 보기만 풀어도 답이 하나로 정해지는 문항을 알린다. 핵심을 몰라도 맞히면 재려던 것을 재지 못한다."""
    notes = []
    for where, item in named:
        skipped = _skipped(item) if item.get("key") else []
        if not skipped:
            continue
        marks = _object(", ".join(mark for mark, _ in skipped))
        fixes = [f'오답 선지 하나를 "{pair}"{"으로" if pair[-1] != "ㄹ" else "로"} 바꾸면 {_object(mark)} 판단해야 합니다' if pair else
                 f"{mark}만 답인 문항은 선지로 막을 수 없으니, 다른 보기 하나도 답에 들게 보기와 선지를 고쳐 주세요" for mark, pair in skipped]
        if len({len(_parts(choice)) for choice in item["choices"]}) == 1 and not ALL_THAT_APPLY.search(str(item.get("stem"))):
            fixes.append('선지마다 고르는 개수가 달라지니 문두도 "옳은 것만을 <보기>에서 있는 대로 고른 것은?"처럼 고쳐 주세요')
        notes.append(ask(f"{where}: 핵심 보기 {marks} 판단하지 않아도 다른 보기만으로 답이 하나로 정해집니다. {'. '.join(fixes)}",
                         ("교사가 정한 문항", "핵심을 다른 곳에서 물음"), item["key"], item["bogi"], item["choices"], item["answer"]))
    return notes


def bogi_lines(texts: list[str]) -> list[str]:
    """<보기> 진술 앞에 기호를 한 번만 찍는다 (r72). "ㄱ) 물이"의 기호는 늘 떼고, "ㄱ 물이"는 모든 진술이 제 차례의 기호로 시작할 때만 뗀다.
    하나만 그러면 "ㄴ 첨가가 일어난다"처럼 문장의 글자다."""
    marked = len(texts) > 1 and all(re.match(rf"\s*{mark}[ .):：]", text) for mark, text in zip(BOGI_MARKS, texts))
    space = r"|[ ]+(?!자[ ])" if marked else ""
    return [text if re.match(r"\s*[ㄱ-ㅎ]\s*\.", text) else f"{mark}. {re.sub(rf'^[ ]*{mark}(?:[ ]*[):：][ ]*{space})', '', text)}"
            for mark, text in ((BOGI_MARKS[at], text) for at, text in enumerate(texts))]


def all_that_apply_notes(named: list[tuple[str, dict]]) -> list[str]:
    """고르는 개수가 다른 조합 선지인데 문두에 "있는 대로"가 없는 문항을 알린다. 옳은 것이 둘이면 하나만 든 선지도 "옳은 것만을 고른" 답이 된다 (r72 문항 1)."""
    notes = []
    for where, item in named:
        choices = [str(choice) for choice in item.get("choices") or []]
        if not choices or not all(LABEL_SET.fullmatch(choice) for choice in choices) or ALL_THAT_APPLY.search(str(item.get("stem"))):
            continue
        if len({len(_parts(choice)) for choice in choices}) > 1:
            picks = re.search(r"고른|고르|골라", str(item.get("stem")))          # "가장 빠른 구간은?"의 "(가), (나)"는 둘이 같다는 말일 수 있다
            notes.append(ask(f"{where}: 선지마다 고르는 개수가 다른데 문두에 \"있는 대로\"가 없어 맞는 것을 일부만 든 선지도 답이 됩니다. "
                             "\"옳은 것만을 <보기>에서 있는 대로 고른 것은?\"처럼 고쳐 주세요", ("교사가 준 문두",) if picks else ("교사가 준 문두", "일부만 든 선지는 틀림"), item.get("stem"), choices))
    return notes


def letter_case_notes(named: list[tuple[str, dict]]) -> list[str]:
    """대문자와 소문자만 다른 선지를 자료의 방법대로 고르게 했는데, 그 방법에 대문자·소문자 규칙이 없는지 본다 (r74 문항 1의 mg와 Mg)."""
    notes = []
    for where, item in named:
        choices = [str(choice) for choice in item.get("choices") or []]
        # 그래프가 없는 문항의 글이 한 글자라도 달라지면 교사가 적어 둔 판단 표시가 무효가 되므로, graph는 있을 때만 더한다
        told = "\n".join(str(item.get(part) or "") for part in ("box", "bogi", "table", "rows", *(["graph"] if item.get("graph") else [])))
        shown = re.search(r"대문자|소문자|(?<![A-Za-z])[A-Z][a-z](?![A-Za-z])", told)     # 자료에 "Ca" 같은 본보기가 있으면 거기서 규칙을 찾는다
        twins = len({choice.casefold() for choice in choices}) < len(set(choices))
        if twins and re.search(r"규칙|방법|방식|글자", told) and not shown:
            notes.append(ask(f"{where}: 대문자와 소문자만 다른 선지가 있는데 자료의 규칙에는 대문자·소문자를 어떻게 쓰는지 없습니다. 자료대로 하면 다른 선지도 맞습니다. "
                             "규칙에 대문자와 소문자를 쓰는 법을 더해 주세요", ("다른 조건으로 정해짐",), told, choices))
    return notes


def shape_notes(named: list[tuple[str, dict]]) -> list[str]:
    """정답만 하나이고 오답은 모두 "핵과 액포"처럼 둘인(또는 그 반대인) 문항을 알린다."""
    found = []
    for where, item in named:
        choices, answer = item.get("choices") or [], item.get("answer")
        if len(choices) < 3 or not isinstance(answer, int) or not 1 <= answer <= len(choices):
            continue
        joined = [bool(JOINED.search(str(choice))) and len(str(choice).split()) == 2 for choice in choices]
        single = [len(str(choice).split()) == 1 for choice in choices]
        others = [index for index in range(len(choices)) if index != answer - 1]
        if single[answer - 1] and all(joined[index] for index in others) or joined[answer - 1] and all(single[index] for index in others):
            found.append((where, choices))
    return [ask(f"{', '.join(where for where, _ in found)}: 정답만 낱말 수가 달라 눈에 띕니다. 오답도 정답과 같은 개수의 낱말로 적어 주세요(예: 엽록체 / 핵 / 액포 / 세포벽)", ("눈에 띄지 않음",), [choices for _, choices in found])] if found else []
