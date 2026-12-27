"""선지 순서: 문항마다 기준 하나를 정하고, 그 기준의 열쇠로 늘 정렬한다 (바147, main 결정 2026-12-20). 표준 라이브러리만 쓴다.

기준을 정하는 차례: 교사 지정 → 표 선지·짝 선지 → 조합 개수 → 값 → 대상(앞머리 규칙: 표지, 표 이름, 자료의 대상 이름) → 차례 → 인쇄 폭.
자료의 대상 이름(fill_exam_material.py, 바154 r58)이 앞머리면 도구가 정하고, AI가 적은 order_by는 지우게 한다.
글자로 기준을 알 수 없는 문항(표지·표 이름·자료의 대상 이름·값으로 시작하지 않는 문장과 짧은 말)은 AI가 지시에 order_by를 적고, 없으면 만들지 않는다.
도구는 어림한 순서를 내밀지 않고, 판단을 묻지 않고, 느슨함도 두지 않는다.

채점 문장, 출제 안내, 도구, 채점 모델이 서로 다른 규칙 네 벌을 써서 도구를 고칠 때마다 다른 꼴이 나왔다
(r53·r54·r56 문항 1, reports/evals/tools/main-checks/fable/option-order.md). 안내 문서는 ORDER_RULE_TEXT를 그대로 싣는다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from fill_exam_graph import read_table
from fill_exam_order import (ATOM, FORMULA, GOES_AROUND, ION, NUMBER_CHOICE, ORDINALS, PLAIN_NUMBER, RANGE, SHORT_NUMBER, SUBSCRIPT,
                             _charge, _choice_plain, _context, _has_math, _label_key, _label_kind, _leading_numbers, _numbers,
                             _people_words, declared_letters, label_of, labels_of)
from fill_exam_parse import CIRCLED, GRID_TABLE, _text_width
from fill_exam_material import GROUP_HEAD, _names_at_head, binds_all, joined_parts, material_heads, material_place, material_ties
from fill_exam_table_order import _mentioned, _names, _starts

ORDER_RULE_TEXT = (
    "선지는 문항마다 한 가지 기준으로 놓는다. "
    "(1) 교사가 순서를 정해 준 문항은 그대로 둔다. "
    "(2) 칸이 나뉜 표 선지와 짝 선지는 앞 칸이 같은 것끼리 붙이고, 앞 칸끼리는 (5)와 같은 자료 순서로 놓는다(자료에 없는 앞 칸은 그 뒤에 사전 순, 수는 값 순). "
    "(3) ㄱㄴㄷ 조합이나 표지·자료 항목만 고르는 선지는 개수 순으로 놓고, 같은 개수는 사전 순(자료 항목은 자료에 나온 순서)으로 놓는다. "
    "(4) 수·연도·화학식·이온식처럼 값이 있는 선지는 작은 값부터 놓는다(연도는 이른 해부터, 기원전은 큰 수가 먼저). "
    "(5) 표지(㉠, (가), A, 갑, [A], ㄱ)나 표의 항목 이름, 자료에 나란히 나온 대상 이름(\"기체 A\", 원소 기호, 자료 상자에 나열한 물질)처럼 "
    "자료의 대상으로 시작하는 선지가 둘 이상이면 길이·차례 같은 다른 기준을 쓰지 않는다. 앞머리 대상이 하나인 선지를 자료 순서"
    "(표지는 표지 순서, 표에 있는 대상은 표에 적힌 순서, 그 밖에는 자료에 처음 나온 순서)로 먼저 놓고, "
    "그 뒤에 앞머리에 둘 이상을 함께 쓴 선지(\"A와 B는\")를 표지 순서로(A와 B → A와 C → B와 C), 그 뒤에 모두를 묶는 선지(\"(가)~(다)는\", \"두 물질은\"), 대상으로 시작하지 않는 선지를 맨 뒤에 놓는다. "
    "문장 안에서 다른 대상과 견주어도 앞머리 대상이 하나면 하나인 선지로 보되, 앞머리 대상이 같은 선지끼리는 그 대상만 말하는 선지를 먼저, 다른 대상을 함께 말하는 선지(\"B는 A보다\")를 뒤에 놓고, 견주는 대상끼리는 자료 순서(\"C는 A보다\" → \"C는 B보다\" → \"C는 A, B와\")로 놓는다. 앞머리가 모두 같거나 거의 같고 견주는 대상만 다른 선지도 이렇게 놓는다. "
    "(6) 시간·단계처럼 내용에 차례가 있으면 그 차례로 놓는다(12월 → 1월처럼 돌아오는 달·날·시각도 여기에 든다). "
    "(7) 어느 것도 아니면 인쇄 폭이 좁은 것부터 놓는다(한글 1, 영문·숫자 약 0.55, 문장 부호 약 0.35, 빈칸 0.3으로 어림하며 글자 수가 아니다). "
    "앞머리 대상이 같은 선지끼리와 묶는 선지·대상 없는 선지 안에서는 좁은 것부터 놓고, 폭이 같으면 서로 다른 낱말이 자료에 나온 순서(표지는 표지 순서, 자료에 기호만 있으면 기호의 순서)로 놓으며, 수만 다른 같은 꼴 선지는 붙여서 값 순서로 놓는다. "
    "\"모두 옳다\", \"정답 없음\"처럼 다른 선지를 가리키는 선지는 맨 뒤에 둔다."
)

ORDER_BY = ("길이", "대상", "차례", "값")            # AI가 적는 기준. 차례·값은 steps, 대상은 targets와 함께
WHOLE_CHOICE = re.compile(r"\s*(?:위의\s|모두\s(?:옳|맞|틀|아니)|정답\s?없|해당\s?없|답\s?없|없다\.?\s*$|없음\.?\s*$)")     # 다른 선지를 가리키는 선지
CONSONANT_SET = re.compile(r"^[ㄱ-ㅎ](?:\s*,\s*[ㄱ-ㅎ])*$")
PAIR_SPLIT = re.compile(r"\s[-–—]\s")
HEAD_END = re.compile(r"(.+?)(?:은|는|이|가)\s")                                                            # 앞머리: 첫 주어 조사까지
ALL_AFTER = re.compile(r"\s*(?:은|는|이|가)?\s?모두")                                                          # "갑과 을 모두"
PARTICLES = r"(?:은|는|이|가|을|를|의|와|과|에|에서|로|으로|도|만|나|이나|부터|까지){0,2}(?![가-힣])"


class BasisError(ValueError):
    """기준을 정할 수 없거나 AI가 적은 기준이 글자와 맞지 않음. 지시 검사가 FillError로 바꿔 알린다."""


class Unreadable(BasisError):
    """값 선지인데 도구가 값을 읽지 못함. AI가 order_by("값"·"차례")를 적으면 그것을 쓴다."""


UNIT_SCALES = ({"nm": 1e-9, "μm": 1e-6, "µm": 1e-6, "mm": 1e-3, "cm": 1e-2, "m": 1, "km": 1e3}, {"mg": 1e-3, "g": 1, "kg": 1e3, "t": 1e6},
               {"mL": 1e-3, "L": 1, "kL": 1e3}, {"ms": 1e-3, "초": 1, "s": 1, "분": 60, "min": 60, "시간": 3600, "h": 3600})


@dataclass(frozen=True)
class Basis:
    name: str               # 교사 지정, 표 선지, 짝 선지, 조합, 값, 대상, 차례, 길이
    keys: tuple             # 선지마다의 열쇠 (지금 번호 순서). 같은 열쇠끼리는 어느 쪽이 앞이어도 된다
    detail: str = ""        # 근거 문장에 쓸 말
    by_ai: bool = False
    tied: bool = False      # 기준으로 갈리지 않는 선지를 자료에 나온 순서로 놓았다


# ---------------------------------------------------------------- 길이

def _width(text: str) -> float:
    return round(_text_width(text, 1), 1)


def _value(number: str) -> float:
    return float(number.replace("−", "-").replace(",", ""))


def _length_keys(texts: list[str]) -> list[tuple]:
    """(자리 폭, 꼴, 값, 폭). 수만 다른 같은 꼴("약 100배이다", "약 1000배이다")은 붙여서 값 순서로, 묶음의 자리는 가장 좁은 선지의 폭."""
    frames = [PLAIN_NUMBER.sub("#", text) if PLAIN_NUMBER.search(text) and not re.search("[/√]", text) else None for text in texts]
    widths = [_width(text) for text in texts]
    glued = {frame: min(widths[at] for at, other in enumerate(frames) if other == frame)
             for frame in set(frames) - {None} if frames.count(frame) > 1}
    return [(glued[frame], frame, tuple(_value(number) for number in PLAIN_NUMBER.findall(text)), widths[at]) if frame in glued
            else (widths[at], "", (), widths[at]) for at, (text, frame) in enumerate(zip(texts, frames))]


# ---------------------------------------------------------------- 표·짝·조합

NUMBER_PART = re.compile(r"([+\-−]?\d+(?:\.\d+)?)")


def _natural(text: str) -> tuple:
    """글 순서 열쇠. 수 부분은 값으로 견준다('+5' < '+11', '9' < '11'): 글자 순서로 놓으면 AI가 바르게 쓴 값 순서를 흩트린다."""
    parts = NUMBER_PART.split(text)
    return tuple((0, float(part.replace("−", "-")), "") if at % 2 else (1, 0.0, part) for at, part in enumerate(parts) if part)


def _head_keys(heads: list[str], context: str, item: dict) -> tuple:
    """앞 칸이 같은 것끼리 붙이는 열쇠: 묶음은 자료 순서(표에 있으면 표에 적힌 순서, 그 밖에는 자료 상자·대화, 발문에 나온 자리),
    없으면 글 순서. 넣은 순서를 쓰지 않아 섞어 넣어도 같다. 규칙 (5)의 대상 순서와 같다 (바154 r58: 자료 상자에 먼저 나온 이름이 표 순서를 앞질렀다).
    수만 있는 앞 칸은 자료에서 찾지 않고 값으로 놓는다(자료의 '16' 안에서 '6'을 찾아 묶음 순서로 쓴 일이 있다).
    표지 칸은 표지 순서로 놓는다(문두 "(가)~(다)"의 (다)가 먼저 나와 (가) → (다) → (나)로 놓은 일이 있다)."""
    label, in_material = _label(context), material_place(item)

    def place(head: str) -> tuple:
        if not head or NUMBER_PART.fullmatch(head):
            return (3, 0)
        found = in_material(head) or ((2, said.start()) if (said := re.search(rf"(?<![가-힣A-Za-z0-9]){re.escape(head)}(?![0-9]|(?<=원자)핵)", context)) else None)
        return found or (3, 0)
    return tuple((((-1, 0), _label_key(head)) if re.fullmatch(label, head) else (place(head), _natural(head)),) for head in heads)


def _pairs(texts: list[str]) -> list[str] | None:
    comma = all(text.count(", ") == 1 for text in texts) and len({text.split(", ")[0] for text in texts}) < len(texts)
    if comma or all(PAIR_SPLIT.search(text) for text in texts):
        return [(text.split(", ")[0] if comma else PAIR_SPLIT.split(text, maxsplit=1)[0]).strip() for text in texts]
    return None


IN_TURN = re.compile(r"차례로|순서로\s*나타|순서대로\s*(?:쓴|나타|짝)")


def _in_turn(lists: list, context: str) -> bool:
    """(가)·(나)에 차례로 넣는 짝인가: 같은 항목을 순서만 바꾼 선지("네온, 붕소"와 "붕소, 네온")가 있거나 문두가 "차례로"라고 한다.
    그러면 고르는 조합(규칙 3)이 아니다 (바147 재기). 조합은 "N₂, HCl"처럼 자료 순서와 다르게 써도 조합이다."""
    seen = {}
    for one in lists:
        if seen.setdefault(tuple(sorted(one)), tuple(one)) != tuple(one):
            return True
    return bool(IN_TURN.search(context))


def _listed(texts: list[str], label: str, context: str) -> Basis | None:
    """ㄱㄴㄷ 조합, 표지만 고르는 목록("(가), (다)"), 자료 항목만 고르는 목록("수소" / "산소, 질소"): 개수 → 사전·자료 순."""
    if all(CONSONANT_SET.match(text) for text in texts):
        sets = [tuple(re.findall(r"[ㄱ-ㅎ]", text)) for text in texts]
        return Basis("조합", tuple((len(one), one) for one in sets), "사전 순")
    only = re.compile(rf"\s*{label}(?:\s*[,·]\s*{label})*\s*")
    if all(only.fullmatch(text) for text in texts):
        lists = [tuple(_label_key(one) for one in re.findall(label, text)) for text in texts]
        if not _in_turn(lists, context):
            return Basis("조합", tuple((len(one), tuple(sorted(one))) for one in lists), "표지 순서")
        return None
    lists = [re.split(r"\s*[,·]\s*", text) for text in texts]
    marked = all(re.search(rf"[①-⑤]\s*(?:__)?{re.escape(text)}", context) for text in texts)     # 지문 속 밑줄 친 말(일본어·한자도 있다)을 하나씩 고르는 문항
    if not marked and any(len(name.split()) > 2 or not re.search(r"[가-힣A-Za-z]", name) for one in lists for name in one):
        return None
    places = {}
    for name in {name for one in lists for name in one}:
        found = re.search(rf"(?<![가-힣A-Za-z]){re.escape(name)}(?![A-Za-z₀-₉⁰-⁹⁺⁻]){PARTICLES}", context)
        if not found:
            return None
        places[name] = found.start()
    if _in_turn(lists, context):
        return None
    return Basis("조합", tuple((len(one), tuple(sorted(places[name] for name in one))) for one in lists), "자료에 나온 순서")


# ---------------------------------------------------------------- 값

def _formula_keys(texts: list[str]) -> tuple | None:
    found = [FORMULA.fullmatch(text) for text in texts]
    if not all(found) or len(set(texts)) < 2:
        return None
    atoms = [ATOM.findall(one[2]) for one in found]
    counts = [[int(count.translate(SUBSCRIPT) or 1) for _, count in atom] for atom in atoms]
    if len({tuple(name for name, _ in atom) for atom in atoms}) == 1:
        return tuple((int(one[1] or 1), tuple(count)) for one, count in zip(found, counts))
    return tuple((int(one[1] or 1), (sum(count),)) for one, count in zip(found, counts))


def _ion_keys(texts: list[str]) -> tuple[str, tuple] | None:
    """이온식의 열쇠. "2S⁻"처럼 앞에 수가 붙은 이온식이 섞이면 화학식처럼 앞의 수부터 본다 (r70 문항 1 r10)."""
    counts = [re.match(r"\d*", text)[0] for text in texts]
    if not any(counts):
        return _single_ion_keys(texts)
    found = _single_ion_keys([text[len(count):].strip() for text, count in zip(texts, counts)])
    return (f"앞의 수, 그다음 {found[0]}", tuple((int(count or 1), *key) for count, key in zip(counts, found[1]))) if found else None


def _single_ion_keys(texts: list[str]) -> tuple[str, tuple] | None:
    parts = [text.split(", ") for text in texts]
    if len({len(one) for one in parts}) == 1 and len(parts[0]) > 1:          # "X²⁻, Y²⁺": 앞 이온의 전하부터
        found = [[ION.fullmatch(part) for part in one] for one in parts]
        if all(all(one) for one in found) and any(ion.group(3) for one in found for ion in one):
            return "앞 이온부터 전하 순서", tuple(tuple(_charge(ion) for ion in one) for one in found)
    found = [ION.fullmatch(text) for text in texts]
    if not all(found) or not any(ion.group(3) for ion in found):
        return None
    labels = [ion.group(1) for ion in found]
    if len(set(labels)) == 1:
        return "이온의 전하 순서", tuple((0, _charge(ion)) for ion in found)
    if all(len(one) == 1 for one in labels) and len({_label_kind(one) for one in labels} | {None}) == 2:
        return "표지 순서, 같은 표지 안에서는 전하 순서", tuple((ord(ion.group(1)), _charge(ion)) for ion in found)
    return "이온의 전하 순서", tuple((_charge(ion), 0) for ion in found)          # 실제 원소가 여럿(K⁺, F⁻, Mg²⁺): 전하 값


YEAR = re.compile(r"\s*(기원전)?\s*(\d+)\s*년")          # "기원전 2333년"은 -2333: 수만 보면 기원전 108년이 앞에 온다


ROOTED = re.compile(r"\s*(?:\d*\s*\{\{.*\}\}|\d+(?:\.\d+)?)\s*[A-Za-z°%]{0,4}[²³]?\s*")          # 근호가 든 수와 단위


def _same_frame(choices: list, texts: list[str]) -> bool:
    return (not any(_has_math(choice) for choice in choices) and len({PLAIN_NUMBER.sub("#", text) for text in texts}) == 1
            and all(PLAIN_NUMBER.search(text) for text in texts) and not any(re.search("[/√]", text) for text in texts))


def _values(choices: list, texts: list[str]) -> Basis | None:
    """값이 있는 선지면 값 순서. 값으로 읽지 못하는 수(수식, 단위가 다른 수)만 있으면 BasisError(AI가 order_by를 적는다)."""
    ions = _ion_keys(texts)
    if ions:
        return Basis("값", ions[1], ions[0])
    years = [YEAR.match(text) for text in texts]
    if all(years) and any(year[1] for year in years):
        return Basis("값", tuple((-int(year[2]) if year[1] else int(year[2]),) for year in years), "이른 해부터(기원전은 큰 수가 먼저)")
    if all(GOES_AROUND.match(text) for text in texts):          # 12월 → 1월은 수의 크기로 알 수 없다 (2026-12-17 검토)
        raise Unreadable('달·날·시각은 해·달·날이 바뀌며 돌아올 수 있어(12월 → 1월) 도구가 순서를 정할 수 없습니다. '
                         '"order_by": "차례"와 "steps": [선지마다 차례 번호]를 적어 주세요')
    numbers = _numbers(choices, texts) or _unit_values(texts)
    if numbers is not None:
        return Basis("값", tuple((value,) for value in numbers), "작은 수부터")
    if _same_frame(choices, texts):
        return Basis("값", tuple(tuple(_value(number) for number in PLAIN_NUMBER.findall(text)) for text in texts), "수만 다른 같은 꼴, 앞의 수부터")
    short = all(SHORT_NUMBER.fullmatch(text) for text in texts)
    rooted = any("sqrt" in str(choice) for choice in choices) and all(ROOTED.fullmatch(str(choice)) for choice in choices)          # "4√3 m"를 4로 읽지 않는다
    if short or rooted or all(re.fullmatch(r"\s*\{\{.*\}\}\s*", str(choice)) for choice in choices):
        raise Unreadable("값으로 읽지 못하는 수(수식, 단위가 다른 수)라 도구가 순서를 정할 수 없습니다. "
                         '"order_by": "값"과 "steps": [선지마다 값의 차례 1~5]를 적어 주세요')
    formula = _formula_keys(texts)
    if formula:
        return Basis("값", formula, "화학식의 계수, 원자 수 순서")
    leading = _leading_numbers(texts)
    if None not in leading and len(set(leading)) > 1:
        return Basis("값", tuple((value,) for value in leading), "앞머리 수가 작은 것부터")
    for words in ORDINALS:
        places = [next((at for at, word in enumerate(words) if text.startswith(word)), None) for text in texts]
        if None not in places:
            return Basis("값", tuple((place,) for place in places), "첫째, 둘째 … 차례")
    return None


def _unit_values(texts: list[str]) -> list[float] | None:
    """"1 m / 1 km"처럼 단위가 한 갈래(길이·질량·부피·시간)면 같은 단위로 바꾼 값. 앞머리 수만 보면 1 km가 10 m 앞에 온다 (r56 r8 11번)."""
    found = [NUMBER_CHOICE.match(text) for text in texts]
    if not all(found):
        return None
    units = [(one[2] or "").strip() for one in found]
    scale = next((scale for scale in UNIT_SCALES if all(unit in scale for unit in units)), None)
    return [_value(one[1]) * scale[unit] for one, unit in zip(found, units)] if scale else None


# ---------------------------------------------------------------- 대상

def _label(context: str) -> str:
    return rf"(?:{label_of(declared_letters(context))}|\(\d{{1,2}}\)|학생\s?\d|\[[A-Z가-하]\]|[ㄱ-ㅎ](?=[은는이가과와의만]|$))"      # [A], "ㄱ은"도 표지


NO_TARGET = 3
TOPIC_PLACE = re.compile(r"^(\S+?)(?:에는|에서는|에서도|에도|도|만)(?=\s)")          # "증류수에는 이온이 들어 있다"도 증류수를 말한다


def _group(text: str, head: str, count: int) -> int:
    """0 앞머리 대상 하나, 1 둘 이상, 2 모두를 묶음, 3 대상으로 시작하지 않음."""
    if re.search(RANGE, head) or GROUP_HEAD.match(text) or (head and count < 2 and ALL_AFTER.match(text[len(head):])):          # "A와 B는 모두"는 A와 B만 말하니 표지 순서로 놓는다
        return 2
    return NO_TARGET if not count else 0 if count == 1 else 1


AFTER_TARGET = r"(?![A-Za-z0-9₀-₉⁺⁻²³])(?=(?:은|는|이|가|을|를|의|과|와|에|에서|에게|로|으로|도|만|보다|처럼|이나|나){0,2}(?![가-힣]))"
COMPARES = re.compile(r"[가-힣A-Z)](?:보다|처럼|만큼)(?![가-힣])|(?:과|와)(?:는|도)?\s(?:[가-힣]+\s){0,3}?(?:같|다르|다른|비슷|달리|반대)|\s배(?:이|가|쯤|로|\s)|절반|같이\s")


def _says_other(text: str, head: str, targets: list[str]) -> tuple:
    """앞머리 뒤에서 말하는 다른 대상. 없음 () → 하나 (0, 자료에 나온 차례) → 둘 이상 (1,). "B는 A보다 무겁다"는 단독 선지 뒤에 놓고
    (r65 문항 1 r8 4번), 견주는 대상끼리는 자료 순서로 놓는다 (r66 문항 1 r5·r7)."""
    rest, said = text[len(head):], []
    for at in sorted(range(len(targets)), key=lambda at: -len(targets[at])):          # 긴 이름부터 지운다: "산화 구리"의 "구리"는 따로 말한 것이 아니다
        if targets[at] and (found := re.compile(rf"(?<![A-Za-z가-힣]){re.escape(targets[at])}{AFTER_TARGET}")).search(rest):
            rest = found.sub(" ", rest)
            said += [] if head.startswith(targets[at]) else [at]          # "소금물은 물보다"의 물은 다른 대상이다
    return () if not said else (0, said[0]) if len(said) == 1 else (1,)


def _target_basis(texts: list[str], heads: list[str], names: list[tuple], shown: str, by_ai: bool = False, targets: tuple[str, ...] = ()) -> Basis:
    """열쇠 (앞머리 무리, 대상 차례, 다른 대상도 말하는가, 길이 열쇠). 묶는 선지와 대상 없는 선지는 대상 차례 없이 길이로."""
    buckets: dict[tuple, list[int]] = {}
    every = {name for one in names for name in one}
    for at, (text, head, one) in enumerate(zip(texts, heads, names)):
        whole = len(one) > 2 and set(one) == every and ALL_AFTER.match(text[len(head):])          # "A, B, C는 모두"가 대상 전부이면 "A~C는 모두"와 같이 묶는 선지다
        group = 2 if whole else _group(text, head, len(one))
        buckets.setdefault((group, one if group < 2 else (), _says_other(text, head, list(targets)) if group == 0 else ()), []).append(at)      # 둘 이상인 선지도 표지 순서(A와 B → B와 C), 같은 대상끼리는 폭 순서
    keys: list[tuple] = [()] * len(texts)
    for bucket, members in buckets.items():
        for at, length in zip(members, _length_keys([texts[at] for at in members])):
            keys[at] = (*bucket, length)
    return Basis("대상", tuple(keys), shown, by_ai)


def _ties_by_material(basis: Basis, texts: list[str], names: list[str]) -> Basis:
    """대상으로 시작하지 않는 선지끼리 폭이 같으면 글 안에 먼저 나온 대상의 자료 순서 (r62 문항 1 r1 11번)."""
    def first(text: str) -> int:
        """글에 먼저 나온 이름의 차례. "기체 A", "기체 B"는 첫 낱말이 같아 온 이름이 있는 쪽을 먼저 본다."""
        found = [(text.find(name if name in text else name.split()[0]), name not in text, at) for at in _mentioned(text, names) for name in [names[at]]]
        return min(found)[-1] if found else len(names)
    return replace(basis, keys=tuple((*key, first(text) if key[0] == NO_TARGET else 0) for key, text in zip(basis.keys, texts)))


def _by_labels(texts: list[str], label: str) -> Basis | None:
    if _people_words(texts):
        return None
    pattern = labels_of(label)
    heads = [found[0] if (found := pattern.match(text)) else "" for text in texts]
    more = [[found[0] for part in joined_parts(text, len(head)) if head and (found := re.match(label, part))] for text, head in zip(texts, heads)]
    found = [list(dict.fromkeys([*re.findall(label, head), *extra])) for head, extra in zip(heads, more)]          # "A가 있는 곳과 B가 있는 곳은"
    if sum(bool(one) for one in found) < 2 or len({one[0] for one in found if one}) < 2:
        return None
    names = [tuple(_label_key(one) for one in labels) for labels in found]
    singles = sorted({labels[0] for labels in found if len(labels) == 1}, key=_label_key)
    return _target_basis(texts, heads, names, " → ".join(singles) or "표지 순서", targets=tuple(sorted({one for text in texts for one in re.findall(label, text)}, key=_label_key)))


def _named_heads(texts: list[str], names: list[str]) -> tuple[list[str], list[tuple]] | None:
    """(선지마다 앞머리, 앞머리에 든 대상 자리를 쓴 순서대로). 이름으로 시작하는 선지가 둘 이상이고 이름이 둘 이상이어야 한다."""
    starts = [_starts(text, names) for text in texts]
    whole = all(text.startswith(names[start]) for text, start in zip(texts, starts) if start is not None)          # "접시 A", "접시 B"는 첫 낱말만 같다
    if sum(start is not None for start in starts) < 2 or (len({start for start in starts if start is not None}) < 2 and not (binds_all(texts) and whole)):
        return None
    heads, keys = [], []
    for text, start in zip(texts, starts):
        span = ((found[1] if (found := HEAD_END.match(text)) else text) if start is not None else "")
        more = [_starts(part, names) for part in joined_parts(text, 0)] if start is not None else []          # 이어 쓴 이름만 함께 말한 것이다: "네온 모형에서 1개를 빼면 플루오린 모형이"는 네온의 선지
        said = [at for at in dict.fromkeys([start, *more]) if at is not None]
        heads.append(span)
        keys.append(tuple((at,) for at in said))
    return heads, keys


def _compared(item: dict, texts: list[str], context: str) -> Basis | None:
    """앞머리가 같고("Z는 …", "원자의 질량은 …") 견주는 대상만 다른 선지: 견주는 대상의 자료 순서. 다른 대상이 없는 선지를 먼저,
    둘 이상을 견주는 선지를 뒤에, 앞머리가 다른 선지를 맨 뒤에 놓는다. 길이로만 놓으면 자료의 X → Y가 뒤집혔다 (r66 문항 1 r5·r7)."""
    heads = [found[1] if (found := HEAD_END.match(text)) else "" for text in texts]
    same = max(filter(None, heads), key=heads.count, default="")
    if not same or heads.count(same) < 3 or heads.count(same) * 2 <= len(texts) or _people_words(texts):
        return None
    table = read_table(item)
    rows = [row[0] for row in table.get("rows", []) if isinstance(row, list) and row]
    labels = sorted(set(re.findall(_label(context), " ".join(texts))), key=_label_key)
    for targets in (labels, *(_names([_choice_plain(cell) for cell in cells]) for cells in (rows, table.get("head", [])[1:]))):
        said = [_says_other(text, same, targets) if head == same else None for text, head in zip(texts, heads)]
        ones = [(text, one[1]) for text, one in zip(texts, said) if one and len(one) == 2]
        named = sorted({at for _, at in ones})
        shapes = {re.sub(rf"{re.escape(targets[at])}{PARTICLES}", "○", text) for text, at in ones}
        if len(named) < 2 or not (all(COMPARES.search(text) for text, _ in ones) or len(shapes) == 1):          # "꽃이 지고 (라)가 된다"는 견주는 선지가 아니다
            continue
        buckets = {(int(one is None), one or ()): [at for at, other in enumerate(said) if other == one] for one in said}
        keys = {at: (*bucket, length) for bucket, members in buckets.items() for at, length in zip(members, _length_keys([texts[at] for at in members]))}
        return Basis("견줌", tuple(keys[at] for at in range(len(texts))), " → ".join(targets[at] for at in named))
    return None


def _by_table(item: dict, texts: list[str]) -> Basis | None:
    table = read_table(item)
    rows = [row[0] for row in table.get("rows", []) if isinstance(row, list) and row]
    for cells in (rows, table.get("head", [])[1:]):
        names = _names([_choice_plain(cell) for cell in cells])
        found = _named_heads(texts, names)
        if found:
            used = sorted({key[0][0] for key in found[1] if len(key) == 1})
            return _ties_by_material(_target_basis(texts, *found, " → ".join(names[at] for at in used) or "표 순서", targets=tuple(names)), texts, names)
    return None


def _by_material(item: dict, texts: list[str]) -> Basis | None:
    """앞머리가 자료 상자·대화·표 칸에 나온 대상 이름이면 자료 순서 (바154 r58: AI가 "길이"를 골라 산소 → 수소 → 금속이 흩어졌다)."""
    found = material_heads(item, texts)
    if not found:
        return None
    heads, keys, names = found
    singles = [names[at] for at in sorted({key[0][0] for key in keys if len(key) == 1})]
    return _ties_by_material(_target_basis(texts, heads, keys, " → ".join(singles) or "자료 순서", targets=tuple(names)), texts, names)


def _by_targets(item: dict, texts: list[str], context: str) -> Basis:
    targets = item.get("targets")
    if not isinstance(targets, list) or len(targets) < 2 or not all(isinstance(one, str) and one.strip() for one in targets):
        raise BasisError('order_by가 "대상"이면 "targets"에 자료에 나온 대상 이름을 자료에 나온 순서로 둘 이상 적어 주세요(예: ["파란색", "보라색"])')
    names = [one.strip() for one in targets]
    # "Ⅰ~Ⅲ"은 모두를 묶는 말이라 차례를 알려 주지 않는다. 다른 곳에도 나온 이름은 묶는 말을 빼고 찾는다
    apart = re.sub(rf"(\S+?)\s?{RANGE}\s?(\S+)", lambda one: " " * len(one[0]) if one[1].endswith(tuple(names)) and one[2].startswith(tuple(names)) else one[0], context)
    places = {name: re.search(rf"(?<![가-힣A-Za-z]){re.escape(name)}", apart) or re.search(rf"(?<![가-힣A-Za-z]){re.escape(name)}", context) for name in names}
    missing = [name for name, place in places.items() if not place]
    if missing:
        raise BasisError(f"targets의 {', '.join(missing)}이(가) 문두·자료·표에 없습니다. 자료에 쓴 이름 그대로 적어 주세요")
    if [places[name].start() for name in names] != sorted(places[name].start() for name in names):
        shown = ", ".join(sorted(names, key=lambda name: places[name].start()))
        raise BasisError(f"targets는 자료에 나온 순서로 적어 주세요: {shown}")
    found = _named_heads(texts, names)
    if not found:
        raise BasisError("targets의 이름으로 시작하는 선지가 둘 이상이어야 합니다. 대상으로 시작하는 선지가 아니면 order_by를 \"길이\"나 \"차례\"로 적어 주세요")
    return _ties_by_material(_target_basis(texts, *found, " → ".join(names), by_ai=True, targets=tuple(names)), texts, names)


# ---------------------------------------------------------------- 기준 정하기

def _steps(item: dict, texts: list[str]) -> tuple:
    steps = item.get("steps")
    if not isinstance(steps, list) or len(steps) != len(texts) or not all(
            isinstance(one, int) and not isinstance(one, bool) and 1 <= one <= len(texts) for one in steps):
        raise BasisError(f'order_by가 "{item.get("order_by")}"이면 "steps"에 선지마다 차례 번호(1~{len(texts)})를 지금 선지 순서대로 적어 주세요(예: [2, 1, 3, 5, 4])')
    # 앞머리 수와 견주지 않는다: 앞머리 수로 읽히는 선지는 도구가 값으로 정하고, steps는 앞머리 수가 속이는 선지("5천 원 / 1만 원",
    # "2³ / 3²", "12월 / 1월")에만 적는다. 견주면 맞는 차례를 막는다 (option-order.md 2.4의 검사를 바147 시험에서 뺌)
    return tuple((one,) for one in steps)


def _sequences(texts: list[str], label: str) -> Basis | None:
    """"(나) → (가) → (다)"처럼 표지를 차례로 늘어놓은 선지: 앞 표지부터 견준 표지 순서. 폭이 같아 넣은 순서대로 남았다 (지난 문항 검토, r68 뒤)."""
    if not all(re.fullmatch(rf"\s*{label}(?:\s*(?:→|➝|⇒)\s*{label})+\s*", text) for text in texts):
        return None
    found = [[_label_key(one) for one in re.findall(label, text)] for text in texts]
    return Basis("대상", tuple((0, len(one), tuple(one)) for one in found), "늘어놓은 표지의 순서")


def _automatic(item: dict, texts: list[str], context: str) -> Basis | None:
    if item.get("type") == GRID_TABLE:
        return Basis("표 선지", _head_keys([_choice_plain(row[0]) for row in item.get("rows", []) if row], context, item), "앞 칸이 같은 것끼리")
    label = _label(context)
    if turns := _sequences(texts, label):
        return turns
    listed = _listed(texts, label, context)          # 조합과 이온 짝을 짝 선지보다 먼저 본다: 앞 칸이 겹쳐 짝 선지로 잡히면
    ions = None if listed else _ion_keys(texts)      # 자료 순서 조합(규칙 3)과 전하 순서(규칙 4)가 깨졌다 (바147 검토)
    if listed or ions:
        return listed or Basis("값", ions[1], ions[0])
    pairs = _pairs(texts)
    if pairs:
        return Basis("짝 선지", _head_keys(pairs, context, item), "앞 칸이 같은 것끼리")
    return _values(item["choices"], texts) or _labels_or_material(item, texts, label) or _by_table(item, texts) or _by_material(item, texts)


def _labels_or_material(item: dict, texts: list[str], label: str) -> Basis | None:
    """표지 순서. 표지 없는 대상("증류수")이 섞였고 자료 순서가 그 대상까지 읽으면 자료 순서를 쓴다.
    표지만 보면 "증류수 → X → Y"에서 증류수 선지가 맨 뒤로 간다 (r60 문항 1 r8). 표지끼리는 늘 표지 순서다."""
    labels = _by_labels(texts, label)
    if not labels or all(key[0] != NO_TARGET for key in labels.keys):
        return labels
    place = material_place(item)
    found = material_heads(item, [text if _names_at_head(text, place) else TOPIC_PLACE.sub(r"\1는", text) for text in texts])
    if not found:
        return labels
    heads, places, names = found
    material = _target_basis(texts, heads, places, " → ".join(names))          # 폭은 원래 글로 잰다
    both = list(zip(labels.keys, material.keys))
    gained = any(old[0] == NO_TARGET != new[0] for old, new in both)
    lost = any(new[0] == NO_TARGET != old[0] for old, new in both)
    if not gained or lost:
        return labels
    return replace(material, keys=_labels_in_turn(both), detail="표지 없는 대상은 자료에 나온 자리, 표지는 표지 순서")


def _labels_in_turn(both: list[tuple]) -> tuple:
    """표에 Y가 X보다 먼저 나와도 표지끼리는 표지 순서: 표지들이 차지한 자료 자리를 표지 순서대로 다시 나눠 준다."""
    named = sorted({(old[1], new[1]) for old, new in both if old[0] == 0 == new[0]})
    turned = {new: slot for (_, new), slot in zip(named, sorted(new for _, new in named))}
    return tuple((new[0], turned.get(new[1], new[1]), *new[2:]) for _, new in both)


MISSING = ("선지가 표지·표 이름·자료의 대상 이름·값으로 시작하지 않아 도구가 순서 기준을 정할 수 없습니다. 선지를 읽고 order_by를 적어 주세요: "
           '"길이"(인쇄 폭이 좁은 것부터. 도구가 옮김), "차례"와 "steps": [선지마다 차례 번호](시간·단계·풀이 순서), '
           '"대상"과 "targets": [자료에 나온 대상 이름](자료의 대상을 하나씩 말하는 선지)')


def basis_of(item: dict) -> Basis:
    """문항의 선지 순서 기준. 기준으로 갈리지 않는 선지(폭이 같은 "인 원자는", "황 원자는")는 자료에 나온 순서로 놓는다 (바165)."""
    basis = _plain_basis(item)
    if basis.name not in ("길이", "대상", "견줌"):
        return basis
    texts = [_choice_plain(choice) for choice in item.get("choices") or []]
    ties = material_ties(item, texts, basis.keys, re.compile(_label(_context(item))), _label_key)
    if not any(ties):
        return basis
    return replace(basis, keys=tuple((*key, tie) for key, tie in zip(basis.keys, ties)), tied=True)


def _plain_basis(item: dict) -> Basis:
    """문항의 선지 순서 기준. 글자로 정할 수 없는데 order_by가 없거나, 적은 기준이 글자와 맞지 않으면 BasisError."""
    if item.get("keep_order"):
        return Basis("교사 지정", tuple((at,) for at in range(len(item.get("choices") or item.get("rows") or []))), str(item["keep_order"]).strip())
    texts = [_choice_plain(choice) for choice in item.get("choices") or []]
    if len(texts) < 2 and item.get("type") != GRID_TABLE:
        return Basis("길이", tuple(_length_keys(texts)))          # 선지가 하나면 순서가 없다. 선지 수는 다른 검사가 알린다
    context = _context(item)
    asked = item.get("order_by")
    try:
        found = _automatic(item, texts, context)
    except Unreadable:
        if asked is None:
            raise
        found = None
    if found:
        if asked is not None or "targets" in item or "steps" in item:
            raise BasisError(f"이 문항은 도구가 글자로 기준을 정합니다({found.name}: {found.detail}). order_by·targets·steps를 지워 주세요")
        return found
    if asked is None:
        raise BasisError(MISSING)
    if asked not in ORDER_BY:
        raise BasisError(f"order_by에는 {', '.join(ORDER_BY)} 가운데 하나를 적어 주세요")
    if (asked != "대상" and "targets" in item) or (asked not in ("차례", "값") and "steps" in item):
        raise BasisError('targets는 order_by "대상"에만, steps는 "차례"·"값"에만 적습니다')
    if asked == "대상":
        return _by_targets(item, texts, context)
    if asked in ("차례", "값"):
        return Basis(asked, _steps(item, texts), "", True)
    return _compared(item, texts, context) or Basis("길이", tuple(_length_keys(texts)), "", True)


def full_keys(item: dict, basis: Basis) -> tuple:
    """다른 선지를 가리키는 선지("모두 옳다")를 맨 뒤로 보내는 표시까지 붙인 열쇠."""
    if basis.name in ("교사 지정", "표 선지"):
        return tuple((0, key) for key in basis.keys)
    return tuple((int(bool(WHOLE_CHOICE.match(text))), key) for text, key in zip(_plain_rows(item), basis.keys))


def _plain_rows(item: dict) -> list[str]:
    return [_choice_plain(choice) for choice in item.get("choices") or []] or [" - ".join(map(_choice_plain, row)) for row in item.get("rows") or []]


def arranged_order(item: dict, basis: Basis | None = None) -> list[int]:
    """놓을 순서(새 자리마다 옛 자리). 열쇠가 같은 선지끼리는 AI가 적은 order를 따르고, order가 없으면 선지 글 순서로 놓아
    어떤 순서로 넣어도 같은 시험지가 나온다. 교사 지정은 그대로."""
    basis = basis or basis_of(item)
    keys = full_keys(item, basis)
    if item.get("order"):
        return sorted((CIRCLED.index(mark) for mark in item["order"]), key=lambda at: keys[at])
    texts = _plain_rows(item)
    return sorted(range(len(keys)), key=lambda at: (keys[at], () if basis.name == "교사 지정" else _natural(texts[at])))


def order_problem(item: dict, basis: Basis) -> str | None:
    """order가 열쇠가 다른 선지끼리 자리를 바꾸면 그 까닭. order는 폭이 같은 선지처럼 열쇠가 같은 선지끼리만 바꾼다."""
    keys = full_keys(item, basis)
    places = {CIRCLED.index(mark): at for at, mark in enumerate(item.get("order") or "")}
    # 넣은 순서가 아니라 기준 순서와 견준다: 도구가 옮긴 문항에 시험지 순서로 적은 order가 막혔다 (바147 검토)
    crossed = [(CIRCLED[a], CIRCLED[b]) for a in places for b in places if keys[a] < keys[b] and places[a] > places[b]]
    if not crossed:
        return None
    shown = ", ".join(f"{a}과 {b}" for a, b in crossed[:3])
    return (f"order가 기준({basis.name})의 순서가 다른 선지끼리 자리를 바꿉니다({shown}). 순서는 도구가 기준대로 정하니, "
            "order는 폭이 같은 선지처럼 순서가 같은 선지끼리 정답 자리를 바꿀 때만 적습니다. 지우거나 고쳐 주세요")


def same_key_swaps(item: dict, basis: Basis) -> list[list[int]]:
    """정답 선지를 열쇠가 같은 다른 선지와 맞바꾼 배열들(자리마다 놓을 옛 자리). 정답 번호를 고르게 할 때 권한다."""
    if basis.name in ("교사 지정", "표 선지", "짝 선지"):
        return []
    keys, at = full_keys(item, basis), item["answer"] - 1
    swaps = []
    for other in range(len(keys)):
        if other != at and keys[other] == keys[at]:
            order = list(range(len(keys)))
            order[at], order[other] = other, at
            swaps.append(order)
    return swaps


def basis_line(number: int, item: dict, basis: Basis | None = None) -> str:
    """정답및채점기준의 "선지 순서 기준" 한 줄. 폭은 시험지에 찍히는 순서로 적는다(옮기기 전 문항을 주어도 같은 줄)."""
    basis = basis or basis_of(item)
    by = " (AI가 정함)" if basis.by_ai else ""
    if basis.name == "교사 지정":
        return f"{number}번: 교사가 정한 순서 그대로 ({basis.detail})"
    if basis.name in ("표 선지", "짝 선지"):
        return f"{number}번: {basis.name}, 앞 칸이 같은 것끼리 붙임"
    if basis.name == "조합" and basis.detail == "자료에 나온 순서" and all(key[0] == 1 for key in basis.keys):
        return f"{number}번: 자료에 나온 순서"               # 밑줄 낱말처럼 하나씩 고르는 선지
    if basis.name == "조합":
        return f"{number}번: 고르는 개수 순서, 같은 개수는 {basis.detail}"
    if basis.by_ai and basis.name in ("차례", "값"):
        return f"{number}번: {basis.name} 순서{by}, 내용의 {'시간·단계·풀이 차례' if basis.name == '차례' else '값 크기'}"
    if basis.name == "값":
        return f"{number}번: 값 순서 ({basis.detail})"
    if basis.name == "견줌":
        return f"{number}번: 앞머리가 같은 선지끼리 견주는 대상의 자료 순서 ({basis.detail}), 다른 대상이 없는 선지 먼저"
    if basis.name == "대상":
        return (f"{number}번: 대상 순서{by} ({basis.detail}). 앞머리 대상이 하나인 선지 → 둘 이상인 선지 → 묶는 선지 → "
                "대상으로 시작하지 않는 선지. 하나인 선지와 둘 이상인 선지는 각각 표지(자료) 순서, 앞머리 대상이 같은 선지끼리는 그 대상만 말하는 선지 먼저(견주는 대상은 자료 순서), 그 안과 묶는 선지·대상 없는 선지 안에서는 인쇄 폭이 좁은 것부터")
    texts = [_choice_plain(choice) for choice in item.get("choices") or []]
    printed = [texts[at] for at in arranged_order(item, basis)] if len(texts) > 1 else texts
    return f"{number}번: 짧은 것부터{by} (인쇄 폭 {' → '.join(f'{_width(text):g}' for text in printed)})" + (", 폭이 같은 선지는 자료에 나온 순서" if basis.tied else "")
