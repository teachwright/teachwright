"""한 서답형 안의 물음끼리 단서를 대조한 기록(clues의 parts). 표준 라이브러리만 쓴다.

문항끼리만 견주게 했더니 (2)의 묻는 말이 (1)의 답을 알려 준 문항이 나왔다 (r84 문항 1 r4). (1) "뜨는지 판단", (2) "그릇이 뜨는 까닭"과 같은 꼴이다.
그래서 물음이 둘 이상이면 물음마다, 다른 물음의 말을 따옴표로 옮기고 그 말을 읽어도 답이 드러나지 않는 까닭을 적게 한다.

지시 JSON: "clues": {"items": {"11": {"fact": …, "near": …, "parts": {"1": "(2)의 "…"은 …라서 (1)의 답이 드러나지 않음", "2": …}}}}
"""

from __future__ import annotations

import re

from fill_exam_judge import _quotes
from fill_exam_order import _choice_plain
from fill_exam_parse import WRITTEN

NUMBER = re.compile(r"\((\d)\)(?!(?:처럼|보다|부터|까지|에서|에게|에|의|과|와|을|를|은|는|이|가|로|번)(?![가-힣])|\s?[,，~])")          # "(1)에서 고른"은 앞 물음을 가리키는 말이다
ASK = re.compile(r"시오|세요|\?\s*(?:[(（][^()]*[)）]\s*)?$|고\s?(?:[(（]\s?\d+점\s?[)）])?[\s,]*$")          # "…하고, (2)"는 물음이지만 활동 순서의 "고르고 무게를 잰다"는 아니다
BARE_ASK = re.compile(r"답하(?:시오|세요)\.?$|(?:읽|보)으?(?:시오|세요)\.?$")
ASIDE = re.compile(r"[(（](?:단|각)[^()（）]*(?:[(（][^()（）]*[)）][^()（）]*)*[)）]|[(（][^()（）]*(?:시오|세요)\.?\s?[)）]")
CONDITION = re.compile(r"[<\[〈]\s?(?:작성\s?)?(?:조건|유의\s?사항|유의점)\s?[>\]〉](?:\s*\(1\).*?(?=\n\s?[<\[〈]|\Z)|.*?(?=\n\s?(?:[<\[〈]|\(1\))|\Z))", re.S)
FORM = re.compile(r"^(?:단,|답[은만]?\s|풀이\s?과정[을도]\s)|(?:문장|자|줄|단어|낱말|영어|우리말|한글)(?:\s?(?:이내|이상|안팎|내외))?(?:으?로)\s(?:쓰|답하|서술하|나타내)(?:시오|세요)")
OBJECT = re.compile(r"(?<!답)[을를]\s")          # "까닭을 한 문장으로 쓰시오"는 쓰는 꼴이 아니라 물음이다
TOLD = re.compile(r"(?:^|(?<=[,.?!\n]))(?!\s*(?:(?:또|그리고),?\s)?(?:그렇게|이렇게|이와 같이)\s)[^,.?!\n]*[가-힣](?:는|은|인|한|된|던|할|될)\s(?:까닭|이유)")          # "…인 까닭"은 그 앞의 말을 사실로 알려 준다
BY_TEACHER = re.compile(r"교사가\s?정함\s?:")
QUOTE = 60


def _numbered(text: str) -> dict[str, str]:
    """(1), (2)로 나눈 물음. 실험 과정에 붙은 번호처럼 묻는 말이 없는 것은 뺀다."""
    marks = list(NUMBER.finditer(text))
    ends = [mark.start() for mark in marks[1:]] + [len(text)]
    return {mark[1]: body for mark, end in zip(marks, ends) if ASK.search(body := text[mark.end():end].strip())}


def _asks(sentence: str) -> bool:
    """묻는 문장인가. "물음에 답하시오"와 "2문장 이내로 쓰시오"처럼 답하는 법만 적은 문장은 아니다."""
    if not re.search(r"시오|세요|\?", sentence) or BARE_ASK.search(sentence):
        return False
    form = FORM.search(sentence)
    return not form or (form.start() > 0 and bool(OBJECT.search(sentence)))


def questions(item: dict) -> dict[str, str]:
    """서답형의 물음. 번호 → 글. 번호 없이 "…시오. 또 …시오."로 이은 것은 차례로 센다. 물음이 하나면 빈 사전."""
    if item.get("type") != WRITTEN:
        return {}
    box = item.get("box") if isinstance(item.get("box"), list) else [item.get("box") or ""]
    texts = [_choice_plain(item.get("stem", "")), "\n".join(_choice_plain(line) for line in box)]
    stem, lines = (ASIDE.sub(" ", CONDITION.sub(" ", text)) for text in texts)
    for text in (stem, lines):
        if len(found := _numbered(text)) > 1:
            return found
    asks = [one.strip() for one in re.split(r"(?<=시오\.)\s*|(?<=세요\.)\s*|(?<=\?)\s+", stem) if _asks(one.strip())]
    return {str(at): one for at, one in enumerate(asks, 1)} if len(asks) > 1 else {}


def _told_facts(asked: dict[str, str]) -> str:
    found = [f'({at})의 "{told.group().strip()[-QUOTE:]}"' for at, text in asked.items() if (told := TOLD.search(text))]
    return f" 특히 {', '.join(found)}은 까닭 앞의 말을 사실로 알려 줍니다." if found else ""


def _fault_of(one: str, asked: dict[str, str], reason: str, fault) -> str:
    """이 물음의 까닭에 있는 흠. 까닭 앞의 말을 사실로 알려 주는 물음이 있으면 그 물음의 말을 꼭 옮겨야 한다."""
    others = {at: text for at, text in asked.items() if at != one}
    if said := fault(reason):
        return said
    if BY_TEACHER.match(reason):
        return ""
    if missed := [f"({at})" for at, text in others.items() if TOLD.search(text) and not _quotes(text, reason)]:
        return f"까닭 앞의 말을 사실로 알려 주는 {', '.join(missed)}의 말을 따옴표로 옮겨 적지 않음"
    return "" if _quotes("\n".join(others.values()), reason) else "다른 물음에 있는 말을 따옴표로 옮겨 적지 않음"


def part_faults(at: int, item: dict, record: dict | None, fault) -> list[str]:
    """물음끼리 아직 견주지 않은 것. fault는 까닭 글의 흠을 말해 주는 함수(fill_exam_pairs)."""
    asked = questions(item)
    if not asked:
        return []
    parts = (record or {}).get("parts", {})
    left = [f"({one}): {said}" for one in asked if (said := _fault_of(one, asked, parts.get(one, ""), fault))]
    if odd := sorted(set(parts) - set(asked)):
        left.append(f"없는 물음: {', '.join(odd)}")
    if not left:
        return []
    shape = ", ".join(f'"{one}": "다른 물음의 말을 따옴표로 옮기고, 그 말을 읽어도 이 물음의 답이 드러나지 않는 까닭"' for one in asked)
    return [f"{at}번은 물음이 {len(asked)}개인데 물음끼리 견준 기록이 모자랍니다({'; '.join(left)}). 물음도 사실을 말합니다: (2)가 \"그릇이 뜨는 까닭\"을 물으면 (1) \"뜨는지 판단\"의 답이 드러납니다."
            f"{_told_facts(asked)} 다른 물음을 읽고 판단, 고를 것, 까닭의 일부라도 알 수 있으면 물음을 고칩니다(답을 말하지 않는 말로 바꾸거나 한 물음으로 합치거나 다른 것을 물음). "
            f"아니면 clues의 \"{at}\"에 \"parts\": {{{shape}}}를 적습니다"]
