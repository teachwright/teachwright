"""fill_exam.py의 선지 순서와 정답 번호 점검. 표준 라이브러리만 쓴다.

순서를 계산만 한다. 옮기는 일은 fill_exam_arrange.py가 하고, 선지 번호를 가리키는 문항처럼 옮길 수 없는 것만 여기서 알린다.
"""

from __future__ import annotations

import re
from collections import Counter
from fractions import Fraction

from fill_exam_parse import CIRCLED, COMBO_TABLE, GRID_TABLE, PARAGRAPHS, SHORT_TABLE, _text_width
from make_hwpx_lint import MARKS

LABEL_START = re.compile(r"\s*(?:[㉠-㉭ⓐ-ⓩ]|\([가-하A-Za-z0-9]\)|[갑을병정무]\b|학생\s*\d|[A-E]\s*[:.)])")
NUMBER_CHOICE = re.compile(r"\s*[-−+]?\d+(?:[.,]\d+)?\s*(?:[^\s\d].{0,3})?\s*$")
CONSONANT_SET = re.compile(r"^[ㄱ-ㅎ](?:\s*,\s*[ㄱ-ㅎ])*$")
STEP_SLACK = 0.5                            # 이만큼(em)은 짧아져도 계단으로 본다 (어림 오차)


def _choice_plain(value: object) -> str:
    return re.sub(r"\{\{|\}\}", "", MARKS.sub("", str(value))).strip()


def _number_value(text: str) -> float | None:
    found = re.match(r"\s*([-−+]?\d+(?:[.,]\d+)?)", text)
    return float(found.group(1).replace("−", "-").replace(",", "")) if found else None


EXACT_NUMBER = re.compile(r"([-−]?)\s*(?:(\d+)\s+)?(\d+)\s*/\s*(\d+)|([-−+]?\d+(?:[.,]\d+)?)")


def _exact_value(raw: object) -> Fraction | None:
    """정수·소수·분수·대분수(음수 포함)를 정확한 값으로 읽는다. {{3/4}}, {{1 7/12}}, {{-2/3}}처럼 한글 수식 꼴도 받는다.
    제곱근 같은 수식이나 단위가 붙은 글은 읽지 못해 None."""
    text = _choice_plain(raw)
    found = EXACT_NUMBER.fullmatch(text)
    if found is None:
        return None
    sign, whole, top, bottom, plain = found.groups()
    if plain is not None:
        return Fraction(plain.replace("−", "-").replace(",", ""))
    if int(bottom) == 0:
        return None
    value = Fraction(int(whole or 0) * int(bottom) + int(top), int(bottom))
    return -value if sign else value


def _has_math(raw: object) -> bool:
    return "{{" in str(raw)


PAIR_SPLIT = re.compile(r"\s[-–—]\s")       # "(A) - (B)"처럼 칸을 나눈 짝 선지


REPEAT_MIN = 4                              # 되풀이로 볼 가장 짧은 정답 번호 순서
REPEAT_CHANCE = 0.1                         # 무작위 배열에서 우연히 되풀이가 나올 어림 확률이 이보다 크면 길이를 늘린다


def _repeat_min(count: int, size: int) -> int:
    """우연한 되풀이 알림을 줄이는 최소 길이. 20문항 5지선다는 5, 4지선다는 6 (무작위 2000회 흉내로 알림 비율을 확인)."""
    length = REPEAT_MIN
    while length < count and (count - length) ** 2 / 2 * size ** -length > REPEAT_CHANCE:
        length += 1
    return length


def _repeated_run(sequence: list[int], shortest: int = REPEAT_MIN) -> tuple[int, int, int] | None:
    """겹치지 않고 두 번 나오는 가장 긴 정답 번호 순서 (길이, 첫 자리, 둘째 자리). shortest보다 짧거나
    한 번호만 이어진 순서(③③③③, "이어짐" 알림이 따로 있음)면 None."""
    for length in range(len(sequence) // 2, shortest - 1, -1):
        for first in range(len(sequence) - 2 * length + 1):
            run = sequence[first:first + length]
            if len(set(run)) == 1:
                continue
            for second in range(first + length, len(sequence) - length + 1):
                if sequence[second:second + length] == run:
                    return length, first, second
    return None


SOLVE_AGAIN = ("정답 번호를 맞추려고 선지 글을 고쳤으면 그 문항의 선지를 모두 다시 풀어 맞는 답이 하나뿐인지, "
               "해설이 새 선지와 맞는지 확인하세요. 오답을 늘이거나 줄이다가 맞는 말로 만들지 않습니다")


FEW_ITEMS = 5                               # 선택형이 이보다 적으면 쏠림을 알리기만 한다
LEAVE_FEW = ("선택형이 5문항보다 적으니 선지 글은 고치지 말고 그대로 두세요. 답변의 최종 정답 번호 분포에 이 숫자를 밝히면 됩니다")
# 선지 순서는 도구가 다시 놓으므로 자리만 바꿔서는 정답 번호가 움직이지 않는다
MOVE_ANSWER = ("자리만 바꾸면 도구가 순서를 다시 놓습니다. 정답이나 오답의 글을 새로 써서(길이·값) 정답 자리를 옮기되, 한 번만 고쳐 보세요. "
               "내용이 먼저입니다. 묻는 것(색 변화, 까닭 등)을 선지에서 빼거나 정답만 다른 꼴로 만들지 말고, 그래도 남으면 그대로 두고 답변에 밝히세요")


def _circled(numbers: list[int]) -> str:
    return "".join(CIRCLED[number] for number in numbers)


def _move_note(where: str, reason: str, order: list[int], answer: object = None) -> str:
    """옮길 순서와 새 정답 번호까지 계산해 알린다. "오답 길이를 고쳐 맞춥니다"라고 알렸더니 AI가 선지 글을 새로 써서
    답이 여러 개인 문항을 냈다 (Codex 호환 시험 문제 13, 2026-12-15). order는 새 자리마다 놓을 옛 선지 자리(0부터)."""
    moved = ""
    if isinstance(answer, int) and not isinstance(answer, bool) and 1 <= answer <= len(order):
        moved = f" 정답 번호: {CIRCLED[answer - 1]} → {CIRCLED[order.index(answer - 1)]}. answer, verdicts, 정답표, 해설의 선지 번호를 함께 맞춥니다"
    return f"{where}: {reason}. 선지 글은 한 글자도 고치지 말고 지금 번호로 {_circled(order)} 순서가 되게 자리만 옮기세요.{moved}"


def _placed(size: int, keys: dict[int, object]) -> list[int]:
    """keys에 든 자리의 선지만 그 자리들 안에서 값 순서로 다시 놓은 순서. 값이 같으면 지금 순서를 지킨다."""
    slots = sorted(keys)
    order = list(range(size))
    for slot, index in zip(slots, sorted(slots, key=lambda index: keys[index])):
        order[slot] = index
    return order


def _grouped(heads: list[str]) -> list[int]:
    """앞 칸이 같은 것끼리 붙인 순서. 묶음은 처음 나온 순서를 지킨다."""
    return _placed(len(heads), {index: heads.index(head) for index, head in enumerate(heads)})


LABEL = r"(?:[㉠-㉭ⓐ-ⓩ]|\([가-하A-Za-z]\)|[갑을병정무](?=[은는이가과와의만]|,|\s|$)|[A-EP-RX-Z](?![A-Za-z0-9⁺⁻⁰¹²³⁴-⁹₀-₉]))"
RANGE = "[~∼～]"                                                              # "(가)~(라)"는 모두를 묶는 말
LABELS = re.compile(rf"\s*{LABEL}(?:\s*(?:과|와|,|·|{RANGE})\s*{LABEL})*")              # 선지 앞머리의 표지들: "A", "㉠과 ㉡", "A, B, D"
PEOPLE = "갑을병정무"
SYMBOL = re.compile(r"[^가-힣]+")                                             # Na⁺ 같은 기호 대상
SUBJECT = re.compile(r"([가-힣A-Za-z₀-₉⁰¹²³⁴-⁹⁺⁻]+?)(와|과|은|는|이|가|을|를|의|에(?:서)?(?:는|만|도)?)?\s+(\S+)")   # 선지 첫 어절(대상), 조사, 다음 어절
ION = re.compile(r"([A-Z][A-Za-z]*)[₀-₉]*([⁰¹²³⁴-⁹]*)([⁺⁻]?)")
SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def _context(item: dict) -> str:
    """선지보다 먼저 읽는 글(발문, 자료 상자, 대화, 표)을 한 줄로 잇는다."""
    table = item.get("table") if isinstance(item.get("table"), dict) else {}
    box = item.get("box", [])
    parts = [item.get("stem", ""), *(box if isinstance(box, list) else [box]),
             *(line.get("text", "") for line in item.get("dialogue", []) if isinstance(line, dict)),
             *table.get("head", []), *(cell for row in table.get("rows", []) for cell in row)]
    return " ".join(_choice_plain(part) for part in parts)


NOT_SUBJECTS = frozenset("두 세 네 이 그 저 한 각 위".split())


def _without_shared_opening(texts: list[str]) -> list[str]:
    """모든 선지가 똑같이 시작하는 어절("중심에", "이 물질은")을 뺀 글."""
    words = [text.split() for text in texts]
    shared = 0
    while all(len(line) > shared + 2 for line in words) and len({line[shared] for line in words}) == 1:
        shared += 1
    return [" ".join(line[shared:]) for line in words]


def _subjects(texts: list[str], context: str) -> dict[int, tuple[str, int, str]]:
    """{선지 자리: (꼴, 지문에서 처음 나온 자리, 대상)}. 지문에 나온 대상으로 시작하는 선지만 담는다."""
    found_at = {}
    for index, text in enumerate(_without_shared_opening(texts)):
        found = SUBJECT.match(text)
        usable = found and "수록" not in text and found[1] not in NOT_SUBJECTS and (len(found[1]) > 1 or not found[2])      # "물은"의 물은 어디에나 나와 뺀다
        place = re.search(rf"(?<![가-힣A-Za-z]){re.escape(found[1])}", context) if usable else None
        if place:
            named = found[2] and (found[2] in "은는이가" or SYMBOL.fullmatch(found[1]))
            frame = "견줌" if found[2] in ("와", "과") or found[3][-1:] in ("와", "과") else "주어" if named else found[3]
            found_at[index] = (frame, place.start(), found[1])
    return found_at


WHOLE = re.compile(r"모두|모든|^(?:두|세|네|다섯|여러)\s|수록")                  # 묶어 말하는 선지는 맨 뒤


def _passage_order(texts: list[str], context: str) -> tuple[str, list[int]] | None:
    """지문의 대상을 나란히 말하는 선지들이면 (까닭, 놓을 순서). "파란색 이온은 / 보라색 이온은"처럼 같은 꼴로 시작하고
    대상만 다른 선지가 둘 이상일 때만 지문에 나온 순서를 따진다. 그 뒤에 둘을 견주는 선지, 그 밖의 선지, 묶어 말하는 선지를 둔다.
    그 밖의 선지를 제자리에 두었더니 종합·단독·종합·비교·단독으로 섞인 문항이 나왔다 (재평가 r2-fix8, 2026-12-15)."""
    subjects = _subjects(texts, context)
    frames = sorted({frame for frame, _, _ in subjects.values() if frame != "견줌"})
    frame = next((one for one in frames if len({name for kind, _, name in subjects.values() if kind == one}) > 1), None)
    if frame is None:
        return None
    single = [(place, name) for kind, place, name in subjects.values() if kind == frame]
    places = [place for place, _ in single]
    names = " → ".join(dict.fromkeys(name for _, name in sorted(single)))
    reason = f"선지가 지문에 나온 순서({names})가 아닙니다" if places != sorted(places) else "둘을 견주는 선지나 묶어 말하는 선지가 하나만 말하는 선지보다 앞에 있습니다"
    keys = {index: (3 if WHOLE.search(text) else 2, _text_width(text, 1)) for index, text in enumerate(_without_shared_opening(texts))}
    keys |= {index: (1, 0) if kind == "견줌" else (0, place) for index, (kind, place, _) in subjects.items() if kind in (frame, "견줌")}
    return reason, _placed(len(texts), keys)


def _listed_order(texts: list[str], context: str) -> list[int] | None:
    """자료의 항목을 골라 늘어놓은 선지("HCl" / "O₂, N₂", "수소" / "산소")면 개수 순, 같은 개수는 자료에 나온 순서. 아니면 None.

    선지가 모두 자료에 나와야 한다. "산소"처럼 흔한 말 하나가 우연히 나온 것은 근거가 아니다."""
    lists = [re.split(r"\s*[,·]\s*", text) for text in texts]
    if any(len(name.split()) > 2 for one in lists for name in one):
        return None                                            # 문장은 항목이 아니다
    places = {}
    for name in {name for one in lists for name in one}:
        found = re.search(rf"(?<![가-힣A-Za-z]){re.escape(name)}(?![A-Za-z₀-₉⁰-⁹⁺⁻])", context)
        if not name or not found:
            return None
        places[name] = found.start()
    return _placed(len(texts), {index: (len(one), sorted(places[name] for name in one)) for index, one in enumerate(lists)})


LABEL_KINDS = ("㉠-㉭", "ⓐ-ⓩ", "(", PEOPLE, "A-E", "P-R", "X-Z")                              # 첫 글자로 가르는 표지의 종류


def _label_kind(label: str) -> str | None:
    return next((kind for kind in LABEL_KINDS if re.match(f"[{kind}]", label)), None)


def _named_labels(text: str, head: str) -> list[str]:
    """선지가 말하는 표지들. "A는 C와 성질이 같다", "A는 C보다 크다"면 둘을 견주는 선지다 (재평가 r2-fix9, 2026-12-15).

    "(나)는 (가)의 안쪽에 있다"는 (나)만 말하는 선지라 세지 않는다 (재평가 r2-fix13, 2026-12-16).
    "㉠의 수가 11개인 원자는 (다)와 같은 원소이다"의 (다)도 ㉠과 종류가 달라 세지 않는다 (전체 평가 3회차, 2026-12-16)."""
    first = re.findall(LABEL, head)
    compared = re.findall(rf"(?<![가-힣A-Za-z0-9]){LABEL}(?=\s?(?:와|과|보다|처럼|만큼|에 비해))", text[len(head):])
    return list(dict.fromkeys(first + [label for label in compared if _label_kind(label) == _label_kind(first[0])]))


def _led_by_labels(texts: list[str]) -> bool:
    """모두 표지로 시작하거나, 절반 넘게 시작하면서 표지가 둘 이상이면 참. "원자핵은 A와 C로 이루어져 있다"처럼
    표지 없는 선지가 섞여도 표지 순서를 지킨다 (재평가 r2-fix15, 2026-12-16)."""
    heads = [re.findall(LABEL, found[0])[0] for text in texts if (found := LABELS.match(text))]
    return len(heads) == len(texts) or (len(heads) * 2 > len(texts) and len(set(heads)) > 1)


def _label_order(texts: list[str]) -> list[int]:
    """표지로 시작하는 선지끼리 표지 순서로. 표지 하나 → 둘 → 셋, 개수가 같으면 앞 표지부터 견준다."""
    heads = {index: (bool(re.search(RANGE, found[0])), _named_labels(text, found[0])) for index, text in enumerate(texts) if (found := LABELS.match(text))}
    # 갑·을·병은 가나다순이 아니다
    return _placed(len(texts), {index: (whole, len(head), [(PEOPLE.find(label), label) for label in head])
                                for index, (whole, head) in heads.items()})


FORMULA = re.compile(r"(\d*)\s*((?:[A-Z][a-z]?[₀-₉]*)+)")
ATOM = re.compile(r"([A-Z][a-z]?)([₀-₉]*)")
SUBSCRIPT = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
PLAIN_NUMBER = re.compile(r"(?<![\d.])[-−+]?\d+(?:,\d{3})*(?:\.\d+)?")


def _formula_order(texts: list[str]) -> list[int] | None:
    """같은 원소들로 된 화학식이면 계수, 앞 원소의 원자 수, 뒤 원소의 원자 수 순서. 아니면 None."""
    found = [FORMULA.fullmatch(text) for text in texts]
    if not all(found):
        return None
    atoms = [ATOM.findall(one[2]) for one in found]
    if len({tuple(name for name, _ in one) for one in atoms}) > 1 or len(set(texts)) < 2 or not any(one[1] or re.search("[₀-₉]", one[2]) for one in found):
        return None
    return _placed(len(texts), {index: (int(one[1] or 1), [int(count.translate(SUBSCRIPT) or 1) for _, count in atom])
                                for index, (one, atom) in enumerate(zip(found, atoms))})


def _same_frame_order(texts: list[str]) -> list[int] | None:
    """수만 다른 같은 꼴("1주기 18족", "x=1, y=4", "1 : 2")이면 앞의 수부터 견준 순서. 아니면 None."""
    numbers = [PLAIN_NUMBER.findall(text) for text in texts]
    if any("/" in text for text in texts) or min(map(len, numbers)) < 2 or len({PLAIN_NUMBER.sub("#", text) for text in texts}) > 1:
        return None
    return _placed(len(texts), {index: [float(number.replace("−", "-").replace(",", "")) for number in one] for index, one in enumerate(numbers)})


def _ion_order(texts: list[str]) -> list[int] | None:
    """같은 원소의 이온식 선지들이면 전하 값 순서. (+)끼리·(−)끼리 크기 순서나 내림도 받는다."""
    found = [ION.fullmatch(text) for text in texts]
    if not all(found) or len({ion.group(1) for ion in found}) > 1 or not any(ion.group(3) for ion in found):
        return None
    charges = [int(ion.group(2).translate(SUPERSCRIPT) or 1) * {"⁺": 1, "⁻": -1, "": 0}[ion.group(3)] for ion in found]
    by_sign = [sorted(charges, key=lambda charge: (charge * sign < 0, abs(charge))) for sign in (1, -1)]
    if charges in (sorted(charges), sorted(charges, reverse=True), *by_sign):
        return list(range(len(texts)))
    return _placed(len(texts), dict(enumerate(charges)))


def _numbers(choices: list, texts: list[str]) -> list | None:
    """모두 수인 선지의 값. 수가 아닌 것이 섞이면 None."""
    exact = [_exact_value(choice) for choice in choices]
    if all(value is not None for value in exact):
        return exact
    if any(_has_math(choice) for choice in choices) or not all(NUMBER_CHOICE.match(text) for text in texts):
        return None
    values = [_number_value(text) for text in texts]
    return values if all(value is not None for value in values) else None


def _width_order(texts: list[str]) -> list[int]:
    widths = [_text_width(text, 1) for text in texts]
    if all(later >= earlier - STEP_SLACK for earlier, later in zip(widths, widths[1:])):
        return list(range(len(texts)))
    return _placed(len(texts), dict(enumerate(widths)))


def _wanted_order(choices: list, context: str) -> tuple[str, list[int]] | None:
    """(알릴 까닭, 놓을 순서). 합답형은 개수, 표지로 시작하면 표지, 수는 크기, 짝은 앞 칸 묶음, 이온식은 전하,
    지문의 대상으로 시작하면 지문 순서, 나머지는 계단식. 순서를 따질 수 없으면 None."""
    texts = [_choice_plain(choice) for choice in choices]
    if all(CONSONANT_SET.match(text) for text in texts):
        sets = [re.findall(r"[ㄱ-ㅎ]", text) for text in texts]
        return "합답형 선지가 개수 순(같은 개수는 ㄱㄴㄷ 순)이 아닙니다", _placed(len(texts), {i: (len(one), one) for i, one in enumerate(sets)})
    if any(LABEL_START.match(text) for text in texts) or _led_by_labels(texts):
        return "선지가 표지 순서(A → B → A와 B → A와 C → B와 D)가 아닙니다", _label_order(texts)
    framed = None if any(_has_math(choice) for choice in choices) else _same_frame_order(texts)
    if framed is not None:
        return "수만 다른 선지는 앞의 수가 작은 것부터 놓습니다", framed
    values = _numbers(choices, texts)
    if values is not None:
        return "수 선지는 작은 수부터 놓습니다", _placed(len(texts), dict(enumerate(values)))
    if any(_has_math(choice) for choice in choices):
        return None                             # 값으로 읽지 못하는 수식(제곱근 등)이 섞이면 순서를 점검하지 않는다
    comma_pairs = all(text.count(", ") == 1 for text in texts) and len({text.split(", ")[0] for text in texts}) < len(texts)
    if comma_pairs or all(PAIR_SPLIT.search(text) for text in texts):          # "엽록체, 산소"처럼 쉼표로 묶은 짝도 본다
        heads = [(text.split(", ")[0] if comma_pairs else PAIR_SPLIT.split(text, maxsplit=1)[0]).strip() for text in texts]
        return "짝 선지는 앞 칸이 같은 것끼리 붙여 놓습니다", _grouped(heads)
    formula = _formula_order(texts)
    if formula is not None:
        return "같은 원소의 화학식은 계수, 원자 수 순서로 놓습니다", formula
    ions = _ion_order(texts)
    if ions is not None:
        return "이온식 선지는 전하 순서(X²⁻, X⁻, X⁺, X²⁺)로 놓습니다", ions
    listed = _listed_order(texts, context)
    if listed is not None:
        return "항목을 고르는 선지가 개수 순(같은 개수는 자료에 나온 순서)이 아닙니다", listed
    return _passage_order(texts, context) or ("선지가 짧은 것부터 긴 것 순서(계단식)가 아닙니다", _width_order(texts))


# 선지만 보아서는 알기 어려운 순서 기준. _wanted_order가 주는 까닭의 앞머리로 찾는다
HIDDEN_BASIS = {"같은 원소의 화학식은": "화학식의 계수, 원자 수 순서", "이온식 선지는": "이온의 전하 순서",
                "항목을 고르는": "항목 개수 순서, 개수가 같으면 자료에 나온 순서",
                "선지가 지문에": "자료에 나온 순서", "둘을 견주는": "자료에 나온 순서. 견주거나 묶는 선지는 뒤"}


def order_basis_note(named: list) -> list[str]:
    """길이 순서가 아닌데 기준이 바로 보이지 않는 문항과 그 기준. "NH₃, N₂H₆, 2NH"를 바르게 놓고도 답변에 기준이 없어
    순서가 틀린 것으로 읽혔다 (재평가 r2-fix18, 2026-12-16)."""
    found = []
    for where, item in named:
        choices = item.get("choices")
        if not choices or item.get("keep_order") or item.get("type") not in (SHORT_TABLE, COMBO_TABLE, PARAGRAPHS):
            continue
        as_is = list(range(len(choices)))
        reason, order = _wanted_order(choices, _context(item)) or ("", as_is)
        basis = next((text for start, text in HIDDEN_BASIS.items() if reason.startswith(start)), None)
        if basis and order == as_is and _width_order([_choice_plain(choice) for choice in choices]) != as_is:
            found.append(f"{where}({basis})")
    if not found:
        return []
    return [f"선지를 길이 순서로 놓지 않은 문항: {', '.join(found)}. 고칠 것은 없습니다. 답변의 검증 결과에 '선지 순서' 줄로 이 문항과 기준을 적으세요"]


def _order_note(where: str, choices: list, context: str = "", answer: object = None) -> str | None:
    """선지 순서 알림 한 줄. 이미 맞으면 None."""
    reason, order = _wanted_order(choices, context) or ("", list(range(len(choices))))
    return None if order == list(range(len(choices))) else _move_note(where, reason, order, answer)


def same_width_swaps(item: dict) -> list[list[int]]:
    """짧은 것부터 놓는 문항에서, 정답을 폭이 같은 선지와 맞바꿔도 순서가 지켜지는 배열들 (자리마다 놓을 옛 자리)."""
    found = _wanted_order(item["choices"], _context(item))
    if not found or not found[0].startswith("선지가 짧은 것부터") or found[1] != sorted(found[1]):
        return []
    texts, at = [_choice_plain(choice) for choice in item["choices"]], item["answer"] - 1
    swaps = []
    for other in range(len(texts)):
        order = list(range(len(texts)))
        order[at], order[other] = order[other], order[at]
        if other != at and _width_order([texts[index] for index in order]) == list(range(len(texts))):
            swaps.append(order)
    return swaps


def _longest_answers(named: list) -> list[str]:
    """정답이 다른 선지보다 뚜렷이 길어 계단식에서 맨 뒤로 가는 문항 이름."""
    found = []
    for where, item in named:
        texts = [_choice_plain(choice) for choice in item.get("choices") or []]
        answer = item.get("answer")
        if len(texts) < 3 or not isinstance(answer, int) or not 1 <= answer <= len(texts) or _numbers(item["choices"], texts) is not None:
            continue
        widths = [_text_width(text, 1) for text in texts]
        if widths[answer - 1] > max(width for index, width in enumerate(widths, 1) if index != answer) + STEP_SLACK:
            found.append(where)
    return found


def _answer_notes(answered: list[tuple[str, int, int]], longest: list[str] = ()) -> list[str]:
    """(문항 이름, 선지 수, 정답) 목록으로 같은 번호 이어짐, 순서 되풀이, 번호 분포를 알린다."""
    notes: list[str] = []
    few = len(answered) < FEW_ITEMS
    advice = LEAVE_FEW if few else MOVE_ANSWER
    run_length, run_answer = 0, None
    for where, _, answer in answered:          # 이어짐은 선지 수와 상관없이 문항 순서대로 센다
        run_length = run_length + 1 if answer == run_answer else 1
        run_answer = answer
        if run_length == 4:
            notes.append(f"{where}: 정답 {CIRCLED[answer - 1]}이 4문항 이어짐. {advice}")
    sequence = [answer for _, _, answer in answered]
    sizes = Counter(size for _, size, _ in answered)
    shortest = _repeat_min(len(sequence), sizes.most_common(1)[0][0]) if sizes else REPEAT_MIN
    repeat = _repeated_run(sequence, shortest)
    if repeat:
        length, first, second = repeat
        shown = "".join(CIRCLED[answer - 1] for answer in sequence[first:first + length])
        spans = [f"{answered[start][0]}~{answered[start + length - 1][0]}" for start in (first, second)]   # 실제 문항 이름
        notes.append(f"정답 번호 {shown}가 {spans[0]}과 {spans[1]}에서 같은 순서로 되풀이됨. {advice}")
    for size in sorted(sizes):
        group = Counter(answer for _, item_size, answer in answered if item_size == size)
        spread_values = [group.get(n, 0) for n in range(1, size + 1)]
        if sum(spread_values) >= 2 and max(spread_values) - min(spread_values) > 1:
            spread = " ".join(f"{CIRCLED[n - 1]}{group.get(n, 0)}" for n in range(1, size + 1))
            kind = "" if size == 5 else f"{size}지선다 "
            notes.append(f"{kind}정답 번호 분포가 고르지 않음({spread}). {advice if few else f'번호마다 개수 차이가 1을 넘지 않게 맞춰 주세요. {advice}'}")
    if few:
        return notes
    if notes and longest:
        notes.append(f"{', '.join(longest)}: 정답 선지가 가장 깁니다. 정답은 줄이고 오답은 틀린 내용을 구체로 써서 길이를 비슷하게 하면 정답이 뒤 번호로 몰리지 않습니다")
    return notes + ([SOLVE_AGAIN] if notes else [])


def choice_order_notes(named: list) -> list[str]:
    """선지 순서(계단식·수 크기·짝 선지 묶음)와 정답 번호(이어짐·되풀이·분포)를 알린다.

    표지(㉠, (가), 갑…)로 시작하는 선지, 합답형(ㄱ, ㄴ…) 선지는 길이로 보지 않는다. 글은 고치지 않고 옮길 자리만 알린다."""
    notes: list[str] = []
    answered: list[tuple[str, int, int]] = []
    for where, item in named:
        choices = item.get("choices")
        kept = bool(item.get("keep_order"))        # 교사가 정한 순서
        if item.get("type") == GRID_TABLE and not kept:
            order = _grouped([_choice_plain(row[0]) for row in item.get("rows", []) if row])
            if order != sorted(order):
                notes.append(_move_note(where, "표 선지는 앞 칸이 같은 것끼리 붙여 놓습니다", order, item.get("answer")))
        if not choices or item.get("type") not in (SHORT_TABLE, COMBO_TABLE, PARAGRAPHS):
            continue
        answer = item.get("answer")
        if isinstance(answer, int) and len(choices) >= 3:
            answered.append((where, len(choices), answer))
        note = None if kept else _order_note(where, choices, _context(item), answer)
        if note:
            notes.append(note)
    return notes + _answer_notes(answered, _longest_answers(named))
