"""문항 사이의 표기 단서를 지시에서 찾는다. 표준 라이브러리만 쓴다.

10번 표의 O²⁻가 본보기가 되어, 이온식을 고르는 12번에서 S₂⁻ 같은 오답이 걸러졌다. 사람과 AI 검토는 사실만 견주고 쓰는 꼴은
지나쳤다 (재평가 r2-fix25, 2026-12-17). 사실 단서는 사람이 모든 쌍을 대조해야 하며, 여기서는 이온식 꼴과, 이온의 입자 수가
"이온이 될 때 달라지는 것"을 묻는 문항의 답을 알려 주는 경우(전체 평가 8회차)만 본다.

선지가 모두 같은 꼴(X²⁻, X⁻, X⁺)이면 다른 문항의 이온식을 보아도 좁혀지지 않으므로 알리지 않는다. 처음에는 이런 문항까지 알려
지난 시험지 66벌에서 나온 알림 8건 가운데 7건이 헛것이었다."""

from __future__ import annotations

import re

from fill_exam_figure import figure_words
from fill_exam_graph import graph_words
from fill_exam_panel import panel_words, scene_words
from fill_exam_judge import Question, ask
from fill_exam_order import ION, _choice_plain, _label_kind
from fill_exam_parse import WRITTEN

ION_IN_TEXT = re.compile(r"(?<![A-Za-z₀-₉])(?:[A-Z][a-z]?[₀-₉]*)+[⁰¹²³⁴-⁹]*[⁺⁻]")
ASKS_TO_WRITE = re.compile(r"이온식[을를]?\s*(?:각각\s*)?(?:쓰|적|나타내)")
SMALL_NUMBER = re.compile("[₀-₉]")
SHOWN = ("stem", "box", "dialogue", "bogi", "table", "graph", "figure", "panel", "scene", "rows", "choices", "subs")
# 원자가 이온으로 될 때 무엇이 달라지는지 묻는 글: 판단할 진술이거나, 과정을 설명하게 하는 서답형
CHANGE_STATEMENT = re.compile(r"(?:전자|양성자)(?:의)?\s*(?:개)?수[가는도]?\s*(?:달라|변하|변함|바뀌|그대로|늘어|줄어)")
CHANGE_WRITTEN = re.compile(r"이온(?:이|으로)\s*(?:되|될|된)[^.?]*(?:변화|과정|이동|달라)")
OWN_ANSWER = re.compile(r"전자\s*\d+\s*개를\s*(?:얻|잃)")       # 제 자료가 이미 밝힌 것은 다른 문항이 알려 줄 것도 없다
# 어떤 원자에서 온 이온인지 밝히고 두 입자의 수를 보여 주는 자료. "원자 또는 이온인 (가)"는 어디서 왔는지 밝히지 않는다
FROM_ATOM = re.compile(r"원자[^.]{0,20}이온(?:이|으로)\s*(?:되|된|될|변)|이온(?:이|으로)\s*되기\s*전")
ASKS_CHARGE = re.compile(r"전하의\s?종류|(?:띠는|띤)\s?전하|[(（][+−-][)）]\s?전하|이온식|양이온|음이온")
SIGNED = r"(?:[(（][+−-][)）]\s?전하|[양음]전하)"
NAMED_CHARGE = re.compile(rf"(?:전자|양성자)(?:는|은|가|이|로|이며|,)?[,\s]*(?:(?:모두|각각)\s)?{SIGNED}|{SIGNED}를\s?(?:띠는|띤|가진)\s?(?:입자인\s)?(?:전자|양성자)(?!\s?수)")
# 이름을 가린 입자의 전하를 부호로 적은 자료. "(+)극"과 대전된 물체의 부호는 입자의 전하가 아니다
SIGN_GIVEN = re.compile(r"[(（]\s?[+−–\-－＋]\s?[)）](?!\s?(?:극|단자|전극|쪽|판|끝|로\s대전|대전))|(?<![\d.A-Za-z가-힣])[+−–\-－＋]\s?1(?![\d.])|[양음]전하")
IN_ATOM = re.compile(r"양성자|중성자|원자핵|입자")
BOTH_NAMES = re.compile(r"(?:나트륨|소듐)\s?[(\[](?:Na,\s?)?(?:소듐|나트륨)[)\]]|(?:칼륨|포타슘)\s?[(\[](?:K,\s?)?(?:포타슘|칼륨)[)\]]")
MAX_EXAMPLES = 3


def _strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for one in value.values() for text in _strings(one)]
    return [text for one in value for text in _strings(one)] if isinstance(value, list) else []


def _told(item: dict, key: str) -> list[str]:
    """item의 key 칸에 적힌 글. 그래프는 값도 단서라 찍히는 수까지 읽는다."""
    if key == "figure" and item.get("figure"):
        return figure_words(item["figure"])
    if key == "panel" and item.get("panel"):
        return panel_words(item["panel"])
    if key == "scene" and item.get("scene"):
        return scene_words(item["scene"])
    return graph_words(item["graph"]) if key == "graph" and item.get("graph") else _strings(item.get(key))


def _ion_choices(item: dict) -> list[str]:
    """선지가 모두 이온식이면 그 글들. 아니면 빈 목록."""
    choices = [_choice_plain(choice) for choice in item.get("choices") or []]
    found = [ION.fullmatch(text) for text in choices]
    return choices if choices and all(found) and any(ion.group(3) for ion in found) else []


def _asks_to_write(item: dict) -> bool:
    """이온식을 쓰게 하는 서답형이거나, 쓰는 꼴이 다른 선지(S₂⁻와 S²⁻)가 섞인 선택형이면 참."""
    choices = _ion_choices(item)
    if choices:
        return 0 < sum(bool(SMALL_NUMBER.search(text)) for text in choices) < len(choices)
    return not item.get("choices") and any(ASKS_TO_WRITE.search(_choice_plain(text)) for text in _strings([item.get("stem"), item.get("subs")]))


def _element(ion: str) -> str:
    return re.match(r"[A-Z][a-z]?", ion)[0]


def _clues(item: dict, ions: list[str]) -> list[str]:
    """이 문항에 단서가 되는 이온식. 쓰는 꼴을 묻지 않으면 같은 원소의 것만. 임의의 원소 기호(A, X)는 문항마다 다른 원소다."""
    if _asks_to_write(item):
        return ions
    asked = {_element(text) for text in _ion_choices(item)}
    return [ion for ion in ions if _element(ion) in asked and not _label_kind(_element(ion))]


def _ions(item: dict) -> list[str]:
    shown = " ".join(_choice_plain(text) for key in SHOWN for text in _told(item, key))
    return list(dict.fromkeys(ION_IN_TEXT.findall(shown)))


def _question(named: list, wheres: list[str], note: str) -> Question:
    """견주어야 하는 문항들의 내용이 바뀌면 전의 판단은 맞지 않는다."""
    return ask(note, ("좁혀지지 않음",), [_shown_text(item) for where, item in named if where in wheres])


def ion_notation_notes(named: list) -> list[str]:
    """이온식을 묻는 문항마다, 쓰는 꼴이나 같은 원소의 이온식을 보여 주는 다른 문항을 한 줄로 알린다."""
    shown = [(where, _ions(item)) for where, item in named]
    notes = []
    for where, item in named:
        found = [(other, _clues(item, ions)) for other, ions in shown if other != where]
        others = [f"{other}({', '.join(ions[:MAX_EXAMPLES])})" for other, ions in found if ions]
        if others:
            notes.append(_question(named, [where, *(other for other, ions in found if ions)], f"{where}: 이온식을 묻는데 {', '.join(others)}에 이온식이 나와 답을 좁혀 줄 수 있습니다. "
                         "두 문항을 견주어 보고, 좁혀지면 그 자료를 이온 이름으로 바꾸거나 묻는 것을 바꾸세요"))
    return notes


def _shown_text(item: dict) -> str:
    return " ".join(_choice_plain(text) for key in SHOWN for text in _told(item, key))


def _asks_change(item: dict) -> bool:
    text = _shown_text(item)
    return "이온" in text and not OWN_ANSWER.search(text) and bool((CHANGE_STATEMENT if item.get("choices") else CHANGE_WRITTEN).search(text))


def _shows_ion_counts(item: dict) -> bool:
    data = " ".join(_choice_plain(text) for key in ("box", "dialogue", "table", "graph", "rows", "panel", "scene") for text in _told(item, key))
    text = _shown_text(item)
    return bool(FROM_ATOM.search(text)) and "양성자" in text and "전자" in text and bool(re.search(r"\d", data))


def ion_change_notes(named: list) -> list[str]:
    """이온이 될 때 달라지는 것을 묻는 문항마다, 이온의 양성자 수와 전자 수를 보여 주는 다른 문항을 한 줄로 알린다."""
    counts = [where for where, item in named if _shows_ion_counts(item)]
    notes = []
    for where, item in named:
        others = [other for other in counts if other != where] if _asks_change(item) else []
        if others:
            notes.append(_question(named, [where, *others], f"{where}: 원자가 이온이 될 때 달라지는 것을 묻는데 {', '.join(others)}에 이온의 양성자 수와 전자 수가 나와 "
                         "답을 알려 줄 수 있습니다. 두 문항을 견주어 보고, 좁혀지면 한 문항의 소재를 이온이 아닌 것으로 바꾸세요"))
    return notes


def _compares_counts(item: dict) -> bool:
    """양성자 수와 전자 수를 견주어 이온의 전하를 알아내는 문항."""
    text = _shown_text(item)
    if "이온" not in text and "모형" in text and item.get("type") != WRITTEN:          # 원자 모형의 가운데가 띠는 전하를 고르는 문항은 두 수를 견주지 않는다
        return False
    return bool("양성자" in text and "전자" in text and re.search(r"\d", text) and ASKS_CHARGE.search(text))


def ion_charge_notes(named: list) -> list[str]:
    """이온이 띠는 전하의 까닭을 쓰게 하는 서답형마다, 같은 견주기를 시키는 다른 문항을 알린다 (r68 문항 1 r2·r6)."""
    alike = [where for where, item in named if _compares_counts(item)]
    notes = []
    for where, item in named:
        others = [other for other in alike if other != where] if where in alike and item.get("type") == WRITTEN else []
        if others:
            notes.append(_question(named, [where, *others], f"{where}: 양성자 수와 전자 수로 이온의 전하를 설명하게 하는데 {', '.join(others)}도 같은 것을 묻습니다. "
                         "대상이 달라도 한쪽의 옳은 진술이나 표가 다른 쪽 채점 요소의 본보기가 됩니다. 채점 요소마다 견주어 보고, 하나라도 드러나면 한 문항이 다른 것을 묻게 바꾸세요"))
    return notes


def charge_name_notes(named: list) -> list[str]:
    """이온의 전하를 쓰게 하는 서답형마다, 입자 이름과 전하의 부호를 한 문장에 적은 다른 문항을 알린다. 틀린 선지라도 그 짝은 맞는 말로 읽힌다 (r73 문항 1 r4)."""
    telling = [where for where, item in named if any(NAMED_CHARGE.search(_choice_plain(text)) for key in SHOWN for text in _told(item, key))]
    notes = []
    for where, item in named:
        if item.get("type") != WRITTEN or where in telling or not ASKS_CHARGE.search(_choice_plain(str(item.get("stem")))):
            continue
        others = [other for other in telling if other != where]
        if others:
            notes.append(_question(named, [where, *others], f"{where}: 이온이 띠는 전하를 쓰게 하는데 {', '.join(others)}에 입자 이름과 전하의 부호가 함께 적혀 있습니다. "
                         "틀린 선지라도 \"전자로, (−)전하를 띠는\"의 짝은 맞는 말이라 본보기가 됩니다. 이름과 부호 가운데 하나만 적게 고치세요"))
    return notes


def _signs_of_particles(item: dict) -> bool:
    """원자를 이루는 입자의 전하를 자료에 부호로 적은 문항인가. 이온의 전하를 다루는 문항은 ion_charge_notes가 본다."""
    text = _shown_text(item)
    data = " ".join(_choice_plain(told) for key in ("box", "table", "graph", "rows", "dialogue", "panel", "scene") for told in _told(item, key))
    return "전자" in text and "이온" not in text and bool(IN_ATOM.search(text)) and bool(SIGN_GIVEN.search(data))


def particle_sign_notes(named: list) -> list[str]:
    """이온의 전하를 쓰게 하는 서답형마다, 입자의 전하를 부호로 적은 다른 문항을 알린다. 이름을 가려도 문항을 풀면 부호의 임자가 드러난다 (r87 문항 1)."""
    telling = [where for where, item in named if _signs_of_particles(item)]
    return [ask(f"{where}: 이온이 띠는 전하를 쓰게 하는데 {', '.join(others)}의 자료에 입자의 전하가 (+), (−)로 적혀 있습니다. 이름을 가렸어도 그 문항을 풀면 어느 입자의 부호인지 드러납니다. "
                "부호 대신 전하를 띠는지(있음, 없음)만 적거나, 전하 말고 자리나 질량으로 가리게 고치세요", ("교사가 준 자료", "입자의 전하가 아님"), [_shown_text(item) for at, item in named if at in (where, *others)])
            for where, item in named
            if item.get("type") == WRITTEN and ASKS_CHARGE.search(_choice_plain(str(item.get("stem")))) and (others := [other for other in telling if other != where])]


def element_name_notes(named: list) -> list[str]:
    """한 시험지에 두 가지 원소 이름 체계(나트륨·칼륨, 소듐·포타슘)가 섞이면 알린다. 나란히 적은 "소듐(나트륨)"은 섞인 것이 아니다."""
    text = BOTH_NAMES.sub(" ", " ".join(_shown_text(item) for _, item in named))
    old, new = ([name for name in names if name in text] for names in (("나트륨", "칼륨"), ("소듐", "포타슘")))
    if not old or not new:
        return []
    return [ask(f"원소 이름이 섞였습니다: {', '.join(old)}과 {', '.join(new)}. 교과서에서 쓰는 한쪽(나트륨·칼륨 또는 소듐·포타슘)으로 시험지 전체를 맞추세요", ("교사가 정함", "두 이름을 알려 줌"), old, new)]


def clue_notes(named: list) -> list[str]:
    return ion_notation_notes(named) + ion_change_notes(named) + ion_charge_notes(named) + charge_name_notes(named) + particle_sign_notes(named) + element_name_notes(named)
