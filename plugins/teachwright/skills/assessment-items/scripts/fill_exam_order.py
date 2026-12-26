"""fill_exam.py의 정답 번호 점검과 선지 순서에 함께 쓰는 글자 읽기. 표준 라이브러리만 쓴다.

선지 순서는 fill_exam_key.py가 문항마다 기준 하나로 정하고 fill_exam_arrange.py가 옮긴다 (바147, 2026-12-20).
예전의 어림 순서, 판단 표시, 느슨함 0.5, 문장 안 견줌 읽기는 없앴다. 여기에는 표지·값을 읽는 말과 정답 번호 알림만 남았다.
"""

from __future__ import annotations

import re
from collections import Counter
from fractions import Fraction

from fill_exam_graph import read_table, titled
from fill_exam_judge import ask
from fill_exam_parse import CIRCLED, _text_width
from make_hwpx_lint import MARKS

LONGEST_MARGIN = 0.5                        # 정답이 이만큼(em) 넘게 길면 "정답 선지가 가장 깁니다"를 알린다

NUMBER_CHOICE = re.compile(r"\s*([-−+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\s*([^\s\d.,/√⁰-⁹²³¹].{0,3})?\s*$")     # 수, 단위


SHORT_NUMBER = re.compile(r"\D{0,2}\d\S*(?:\s\S+)?")                         # "5천 원", "2/3배", "2³"처럼 수로 시작하는 짧은 선지


def _choice_plain(value: object) -> str:
    return re.sub(r"\{\{|\}\}", "", MARKS.sub("", str(value))).strip()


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


MOVE_ANSWER = ("자리만 바꿔도 되는 문항은 도구가 order로 따로 알립니다. 없으면 정답이나 오답의 글을 새로 써서(길이·값) 정답 자리를 옮기되, 한 번만 고쳐 보세요. "
               "내용이 먼저입니다. 묻는 것(색 변화, 까닭 등)을 선지에서 빼거나 정답만 다른 꼴로 만들지 말고, 그래도 남으면 그대로 두고 답변에 밝히세요")


def _circled(numbers: list[int]) -> str:
    return "".join(CIRCLED[number] for number in numbers)


LETTERS = "A-EP-RX-Z"                                                          # 늘 표지로 보는 글자. 그 밖의 글자는 자료가 "A~G"처럼 밝힐 때만 (바142)


def label_of(letters: str = LETTERS) -> str:
    return rf"(?:[㉠-㉭ⓐ-ⓩ]|\([가-하A-Za-z]\)|[갑을병정무](?=[은는이가과와의만]|,|\s|$)|[{letters}]′?(?![A-Za-z0-9⁺⁻⁰¹²³⁴-⁹₀-₉′]))"          # X′은 X와 다른 표지로 X 뒤에 온다 (바144)


LABEL = label_of()


RANGE = "[~∼～]"                                                              # "(가)~(라)"는 모두를 묶는 말


def labels_of(label: str = LABEL) -> re.Pattern:
    """앞머리의 표지들: "A", "㉠과 ㉡", "A, B, D", "A 수용액과 B"."""
    return re.compile(rf"\s*{label}(?:\s*(?:과|와|,|·|{RANGE})\s*{label}|\s?[가-힣]+?(?<![결효성통초경])(?:과|와)\s+{label})*")


LABELS = labels_of()


DECLARED = re.compile(r"(?<![A-Za-z])([A-Z])\s?[~∼～]\s?([A-Z])(?![A-Za-z])")          # "A~G는 임의의 원소 기호"


NAMED_LETTERS = re.compile(r"(?<![A-Za-z])([A-Z](?:\s*(?:,|와|과)\s*[A-Z])+)(?:은|는)\s+임의의")          # "D, E, G, J, L은 임의의 원소 기호"
LONE_LETTER = re.compile(r"(?<![A-Za-z0-9])([A-Z])(?![A-Za-z0-9₀-₉⁰-⁹⁺⁻])")


def declared_letters(context: str) -> str:
    """표지로 볼 글자. 자료가 "A~G"로 밝히거나 표 칸에 A부터 이어진 글자(A, B, …, F)가 있으면 그 글자까지 넣는다.
    F·G를 표지로 읽지 못해 바르게 쓴 "A와 B → C와 G → E와 F"를 흩트렸다 (바142 r53 문항 1의 r2·r5·r10)."""
    ranges = DECLARED.findall(context)
    extra = {chr(code) for first, last in ranges for code in range(ord(first), ord(last) + 1)}
    extra |= {letter for listed in NAMED_LETTERS.findall(context) for letter in re.findall(r"[A-Z]", listed)}          # 띄엄띄엄 고른 글자 (r68 문항 1 r1)
    lone, letter = set(LONE_LETTER.findall(context)), "A"
    while letter in lone and not ranges:            # 자료가 "지점 A~E"로 밝히면 따로 나온 힘 F는 표지가 아니다 (코드 검토 r54)
        extra.add(letter)
        letter = chr(ord(letter) + 1)
    extra -= {chr(code) for code in range(ord("A"), ord("Z") + 1) if re.fullmatch(f"[{LETTERS}]", chr(code))}
    return LETTERS + "".join(sorted(extra))


PEOPLE = "갑을병정무"


ION = re.compile(r"([A-Z][A-Za-z]*)[₀-₉]*([⁰¹²³⁴-⁹]*)([⁺⁻]?)")


SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def _context(item: dict) -> str:
    """선지보다 먼저 읽는 글(발문, 자료 상자, 대화, 표)을 한 줄로 잇는다."""
    table = read_table(item)
    box = item.get("box", [])
    parts = [item.get("stem", ""), *(box if isinstance(box, list) else [box]),
             *(line.get("text", "") for line in item.get("dialogue", []) if isinstance(line, dict)),
             *table.get("head", []), *(cell for row in table.get("rows", []) for cell in row),
             *([titled(item["graph"]["y"])] if item.get("graph") else [])]
    return " ".join(_choice_plain(part) for part in parts)


LABEL_KINDS = ("㉠-㉭", "ⓐ-ⓩ", "(", PEOPLE, "A-E", "P-R", "X-Z")                              # 첫 글자로 가르는 표지의 종류


def _label_kind(label: str) -> str | None:
    return next((kind for kind in LABEL_KINDS if re.match(f"[{kind}]", label)), None)


def _people_words(texts: list[str]) -> bool:
    """갑도 을도 없이 병·정·무로만 시작하면 사람 표지가 아니라 "병이 낫는다", "정의는", "무 조각" 같은 보통 말이다."""
    return any(text[:1] in "병정무" for text in texts if text) and not any(text[:1] in "갑을" for text in texts if text)


def _label_key(one: str) -> tuple[int, str, int]:
    """갑·을·병은 가나다순이 아니다. X′은 X 바로 뒤."""
    return PEOPLE.find(one), one.rstrip("′"), len(one) - len(one.rstrip("′"))


FORMULA = re.compile(r"(\d*)\s*((?:[A-Z][a-z]?[₀-₉]*)+)")


ATOM = re.compile(r"([A-Z][a-z]?)([₀-₉]*)")


GOES_AROUND = re.compile(r"\d{1,2}\s*(?:월|일|시)(?!간)(?:\s*\d{1,2}\s*(?:일|분))?\s*$")     # 12월 → 1월 → 2월


SUBSCRIPT = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")


PLAIN_NUMBER = re.compile(r"(?<![\d.])[-−+]?\d+(?:,\d{3})*(?:\.\d+)?")


def _charge(ion: re.Match) -> int:
    return int(ion.group(2).translate(SUPERSCRIPT) or 1) * {"⁺": 1, "⁻": -1, "": 0}[ion.group(3)]


def _numbers(choices: list, texts: list[str]) -> list | None:
    """모두 수인 선지의 값. 수가 아닌 것이 섞이거나 단위가 서로 다르면 None. "1,000,000"을 1000으로, "1 kg"을 1로 읽어
    500,000과 100 mg을 뒤로 보냈다 (2026-12-17 검토)."""
    exact = [_exact_value(choice) for choice in choices]
    if all(value is not None for value in exact):
        return exact
    found = [NUMBER_CHOICE.match(text) for text in texts]
    if any(_has_math(choice) for choice in choices) or not all(found) or len({one[2] for one in found}) > 1:
        return None
    return [float(one[1].replace("−", "-").replace(",", "")) for one in found]


LEADING_NUMBER = re.compile(r"(\D{0,5}?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?")


ORDINALS = ("첫", "둘째", "셋째", "넷째", "다섯째"), ("첫", "두 번째", "세 번째", "네 번째", "다섯 번째")


def _leading_numbers(texts: list[str]) -> list:
    """선지 앞머리의 수들(1876년, 2연, 약 1.25배, pH 7). 기원전은 음수로 본다. 수 앞의 말이 서로 다르면 None이 든다."""
    found = [LEADING_NUMBER.match(text) for text in texts]
    if not all(found) or len({one[1] for one in found if "기원전" not in one[1]}) > 1:
        return [None]
    return [float(one[2].replace(",", "") + (one[3] or "")) * (-1 if "기원전" in one[1] else 1) for one in found]


def _longest_answers(named: list) -> list[str]:
    """정답이 다른 선지보다 뚜렷이 길어 계단식에서 맨 뒤로 가는 문항 이름."""
    found = []
    for where, item in named:
        texts = [_choice_plain(choice) for choice in item.get("choices") or []]
        answer = item.get("answer")
        if len(texts) < 3 or not isinstance(answer, int) or not 1 <= answer <= len(texts) or _numbers(item["choices"], texts) is not None:
            continue
        widths = [_text_width(text, 1) for text in texts]
        if widths[answer - 1] > max(width for index, width in enumerate(widths, 1) if index != answer) + LONGEST_MARGIN:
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
    moved = [ask(note, ("내용 먼저",), "정답 번호", sequence) for note in notes]
    return moved + ([SOLVE_AGAIN] if notes else [])


def choice_order_notes(named: list) -> list[str]:
    """정답 번호(이어짐·되풀이·분포)를 알린다. 선지 순서는 fill_exam_arrange.py가 기준대로 옮겨서 여기서 알리지 않는다."""
    answered: list[tuple[str, int, int]] = []
    for where, item in named:
        answer, size = item.get("answer"), len(item.get("choices") or item.get("rows") or [])
        if isinstance(answer, int) and size >= 3:              # 표 선지 문항도 번호 분포에 넣는다
            answered.append((where, size, answer))
    return _answer_notes(answered, _longest_answers(named))
