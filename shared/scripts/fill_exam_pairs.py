"""문항 사이의 단서를 모든 쌍에서 대조한 기록(지시의 clues). 표준 라이브러리만 쓴다.

"모든 쌍을 대조하라"고 안내문에만 적었더니, AI가 알아채지 못한 단서가 회차마다 하나씩 남았다 (r58, r62, r63 문항 1).
그래서 문항마다 정답을 알게 하는 사실(fact)과 가장 가까운 문항을 견준 까닭(near)을 적어야 파일이 나온다. 도구는 fact와 정답의 낱말을
다른 모든 문항의 글과 견주어 겹치는 쌍을 찾고, 그 쌍의 까닭도 묻는다. 문항을 고치면 표시(code)가 달라져 고친 문항을 다시 대조한다.

지시 JSON: "clues": {"code": "도구가 알린 표시", "items": {"1": {"fact": "정답을 알게 하는 사실", "near": {"4": "4번을 읽어도 좁혀지지 않는 까닭"}}}}
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass

from fill_exam_clues import _shown_text, _strings
from fill_exam_graph import read_table
from fill_exam_material import SYMBOLS, WORD_END
from fill_exam_order import _choice_plain
from fill_exam_panel import said_lines
from fill_exam_parse import WRITTEN
from fill_exam_parts import part_faults
from fill_exam_spec import PASSAGE, printed_picture
from fill_hwpx import FillError

REASON_MIN = 10
CODE_SIZE = 3               # 문항 하나의 표시 길이. 이어 붙여 두어 어느 문항이 바뀌었는지 알 수 있다
RARE = 2                    # 다른 문항 둘까지만 나오는 낱말. 단원에서 늘 쓰는 낱말("원소")은 단서로 보지 않는다
SHARED = 2                  # 드문 낱말이 둘 이상 겹치면 묻는다 (지난 시험지 194벌에서 한 벌에 평균 3쌍)
MAX_WORDS = 4
FEW = 3                     # 한 진술의 낱말 둘이 다른 문항의 한 문장에 있고, 그 가운데 하나는 자료 셋까지만 나올 때 묻는다
BRIEF = 2                   # 낱말이 둘뿐인 진술("고래는 어류이다")은 흔한 낱말이어도 묻는다
PER_ITEM = 2                # 문항마다 가장 가까운 둘만 묻는다. 모두 물으면 한 벌에 12쌍이 넘어 건성으로 적는다
QUOTE = 46
MARKS = "①②③④⑤"
GIVEN = ("stem", "box")
WORD = re.compile(r"[가-힣]+|(?:[A-Z][a-z]?[₀-₉]*)+(?![a-z])[⁰¹²³⁴-⁹]*[⁺⁻]?|\d+(?:\.\d+)?\s?(?:[A-Za-zμ]{1,3}(?:/[a-z]+)?(?![A-Za-z₀-₉])|[%℃])|\d{2,}\s?[개명배번쌍]")
PLAIN = frozenset("다른 다르 다르게 모두 가운데 대부분 이루어져 이루어진 있다 없다 이다 한다 된다 않는다 않고 띤다 띠지 가장 매우 다시 보다 에서 들어 필요하다 결합한 나타낸 옳은 "
                  "것이다 하나 각각 서로 같은 같다 많다 적다 크다 작다 크기 종류 성질 물질 가지 번호 자료 정답 내용".split())          # 어느 문항에나 나오는 말
ELEMENT = "|".join(sorted(SYMBOLS.values(), key=len, reverse=True))
FORMULA = re.compile(rf"(?<![A-Za-z])(?:(?:{ELEMENT})[₀-₉]*)+(?![A-Za-z])")          # DNA, ATP, KBS는 화학식이 아니다
# 화학식 앞의 수(3SO₂). 다른 문항이 이 꼴을 보여 주면 수를 어디에 쓰는지 알게 된다. 물질이 달라도 같다 (r63 문항 1 r6)
COUNTED = re.compile(r"(?<![A-Za-z0-9₀-₉.])[2-9](?![A-Z][a-z]?(?![A-Za-z₀-₉]))(?:[A-Z][a-z]?[₀-₉]*)+(?![A-Za-z₀-₉⁰¹²³⁴-⁹⁺⁻])")
# 수가 붙지 않은 화학식이 분자 하나라고 밝히는 글. 화학식 앞의 수를 묻는 문항의 오답이 지워진다 (r68 문항 1 r8)
ONE_UNIT = re.compile(r"(?:입자|분자)\s?(?:1|한)\s?개(?:를|의)?\s?(?:나타내는\s?)?(?:화학식(?!량)|분자식)")
WRITE_COUNTED = re.compile(r"(?:분자|물질)[^.]{0,12}\d+\s?개[^.]{0,20}(?:화학)?식[^.]{0,12}(?:쓰|나타내|적)")
ADMITS = re.compile(r"약한\s?단서(?!도)|(?:답|정답)[을를]\s?(?:알려|보여)\s?주지만|(?:오답|선지)[^.]{0,8}지(?:울\s?수\s?있지만|워지)|(?:직접|바로)(?:적으로)?\s?(?:밝히|알려|말하|드러내)[가-힣]*\s?(?:지는?|주지는?)?\s?않(?:지만|으므로|아서|으니)|단서가\s?(?:될|되)[가-힣]*\s?(?:수\s?있|지만)|힌트가\s?되(?!지\s?(?:않|못))|(?:답|정답)[을를이가은는]?\s?(?:조금|약간|어느\s?정도)(?!도)|도움이\s?(?:될|되)(?!지\s?(?:않|못))|(?<!않게\s)좁히지만(?!은)")
BY_TEACHER = re.compile(r"교사가\s?정함\s?:")
SHAPE = ('"clues": {"code": "%s", "items": {"1": {"fact": "정답을 알게 하는 사실이나 표기 한 줄", "near": {"4": "4번을 읽어도 답이 좁혀지지 않는 까닭"}}, "2": …}}')


def check_clues(clues: object) -> tuple[str, dict]:
    if clues is None:
        return "", {}
    items = clues.get("items") if isinstance(clues, dict) else None
    fine = (isinstance(items, dict) and set(clues) <= {"code", "items"} and isinstance(clues.get("code", ""), str)
            and all(isinstance(one, dict) and set(one) <= {"fact", "near", "parts"} and isinstance(one.get("fact", ""), str)
                    and all(isinstance(one.get(name, {}), dict) and all(isinstance(text, str) for text in one.get(name, {}).values()) for name in ("near", "parts")) for one in items.values()))
    if not fine:
        raise FillError("clues는 " + SHAPE % "도구가 알린 표시" + " 꼴이어야 함")
    if odd := [key for one in items.items() for key in (one[0], *one[1].get("near", {})) if not (re.fullmatch(r"\s*\d+\s*번?\s*", key) or key != one[0] and re.fullmatch(r"\s*지문\s*\d+\s*", key))]:
        raise FillError(f"clues의 {', '.join(odd)}: 문항은 시험지에 놓인 차례의 번호로 적음(선택형 10개 뒤의 서답형 1은 \"11\")")
    number = lambda key: ("지문" if "지문" in key else "") + re.sub(r"\D", "", key)
    if len({number(key) for key in items}) < len(items):
        raise FillError("clues에 같은 문항이 두 번 있음(예: \"1\"과 \"1번\"). 하나로 합쳐 적음")
    return clues.get("code", ""), {number(key): {"fact": one.get("fact", ""), "near": {number(to): text.strip() for to, text in one.get("near", {}).items()},
                                                "parts": {number(to): text.strip() for to, text in one.get("parts", {}).items()}} for key, one in items.items()}


def _written_answers(key: object) -> dict[int, str]:
    """정답 및 채점기준에 적은 서답형의 예시 답안. 서답형 차례 → 글. 지시의 문항에는 답이 없다 (독립 검토 3-1)."""
    found, at = {}, 0
    for block in key if isinstance(key, list) else []:
        text = str(block.get("text", "")) if isinstance(block, dict) else ""
        if block_title := re.match(r"\s*(?:\d+\s*번?\s*)?[\[(<]?\s*(?:서답형|서술형|논술형)\s*(\d+)", text) if isinstance(block, dict) and block.get("type") == "heading" else None:
            at = int(block_title[1])
        elif at and (answer := re.match(r"\s*(?:(?:예시|모범|인정)\s?답안?|정답)\s*(?:\(?\d+\)?)?\s*[:：]\s*", text)):
            found[at] = f"{found.get(at, '')} {text[answer.end():]}".strip()
    return found


def with_answers(named: list[tuple[str, dict]], key: object) -> list[tuple[str, dict]]:
    """서답형에 예시 답안을 붙인 문항들."""
    answers, at, made = _written_answers(key), 0, []
    for place, item in named:
        at += item.get("type") == WRITTEN
        made.append((place, {**item, "told": answers[at]} if item.get("type") == WRITTEN and at in answers else item))
    return made


def _answers(item: dict) -> str:
    """정답 선지와 그 까닭. <보기>의 판정이면 맞는 진술의 까닭. 서답형은 예시 답안."""
    if item.get("type") == WRITTEN:
        return item.get("told", "")
    verdicts, answer = item.get("verdicts"), item.get("answer")
    if isinstance(verdicts, dict):
        return " ".join(str(text) for text in verdicts.values() if str(text).startswith("맞음"))
    rows = item.get("choices") or [" ".join(map(str, row)) for row in item.get("rows") or [] if isinstance(row, list)]
    if not isinstance(answer, int) or not 1 <= answer <= len(rows):
        return ""
    reason = str(verdicts[answer - 1]) if isinstance(verdicts, list) and len(verdicts) >= answer else ""
    return f"{_choice_plain(rows[answer - 1])} {reason.removeprefix('정답:')}"


def _words(text: str) -> set[str]:
    """견줄 낱말. 조사를 떼고, 원소는 기호와 이름을 한 낱말로 본다."""
    found = {re.sub(r"(?<=[가-힣]{2})임$", "", WORD_END.sub("", word) or word) for word in WORD.findall(text)}          # "원소임"도 "원소"
    return {SYMBOLS.get(word, word) for word in found - PLAIN if word in SYMBOLS or len(word) > 1}          # 글자 하나("B")는 표지일 때가 많다


def _digest(item: dict) -> str:
    seen = json.dumps([_shown_text(item), printed_picture(item.get("picture")), _answers(item), *(item[name] for name in ("graph", "figure", "panel", "scene") if name in item)], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(seen.encode("utf-8")).hexdigest()[:CODE_SIZE].upper()


def _counted(text: str) -> str:
    """글에 처음 나오는 수를 붙인 화학식("2CH₄"). 선분 2AB, 용량 4GB는 아니다."""
    return next((match.group() for match in COUNTED.finditer(text) if FORMULA.fullmatch(match.group()[1:])), "")


def _shows_unit(text: str) -> str:
    """분자의 수를 쓰는 법을 알려 주는 말: 수를 붙인 화학식이나 "입자 1개를 화학식으로"."""
    return _counted(text) or (found.group() if (found := ONE_UNIT.search(text)) else "")


def _asks_count(item: dict) -> bool:
    """화학식 앞에 수를 쓰는 법을 묻는 문항: 정답만 바르게 쓴 선지들이거나, 몇 개의 화학식을 쓰게 하는 서답형."""
    if _counted(" ".join(_given(item, questions=True))):          # 제 자료가 이미 보여 주면 그 표기를 묻는 문항이 아니다(반응식)
        return False
    choices, answer = [_choice_plain(choice).strip() for choice in item.get("choices") or []], item.get("answer")
    if item.get("type") == WRITTEN:
        return bool(WRITE_COUNTED.search(_shown_text(item)))
    return isinstance(answer, int) and 1 <= answer <= len(choices) and bool(COUNTED.fullmatch(choices[answer - 1]) and _counted(choices[answer - 1])) and not all(map(COUNTED.fullmatch, choices))


def _whole_answer(item: dict) -> str:
    """다른 문항에 통째로 나오면 하나라도 묻는 정답 선지("100 ℃"). 표지나 ㄱㄴㄷ 조합, 수만 있는 선지는 아니다."""
    choices, answer = item.get("choices") or [], item.get("answer")
    whole = _choice_plain(choices[answer - 1]).strip(" .") if isinstance(answer, int) and 1 <= answer <= len(choices) else ""
    return whole if len(whole) > 2 and re.search(r"[가-힣A-Za-z]{2}|[A-Z%℃=]", whole) and not re.fullmatch(r"[ㄱ-ㅎ,\s]+", whole) else ""


def _statements(item: dict) -> list[tuple[str, str, str]]:
    """(표시, 진술, 까닭). <보기>의 ㄱㄴㄷ이나 선지. 까닭까지 붙여 견준다("고래는 어류이다" + "포유류이다")."""
    verdicts = item.get("verdicts")
    if isinstance(verdicts, dict):
        bogi = {text.strip()[:1]: text for text in map(_choice_plain, _strings(item.get("bogi")))}
        return [(mark, bogi.get(mark, ""), str(reason)[3:]) for mark, reason in verdicts.items()]
    rows = item.get("choices") or [" ".join(map(str, row)) for row in item.get("rows") or [] if isinstance(row, list)]
    reasons = verdicts if isinstance(verdicts, list) else []
    return [(mark, _choice_plain(str(row)), str(reasons[at])[3:] if at < len(reasons) else "") for at, (mark, row) in enumerate(zip(MARKS, rows))]


def _given(item: dict, questions: bool = False) -> list[str]:
    """학생이 사실로 받아들이는 글: 문두, 자료, 대화, 표의 줄. 맞는지 모르는 선지와 <보기>, 묻는 문장(questions면 넣음), 표의 머리줄, "임의의 원소 기호" 줄은 뺀다."""
    lines = [one for text in [*(text for key in GIVEN for text in _strings(item.get(key))), *said_lines(item)] for one in re.split(r"(?<=[.?!])\s+|\n", _choice_plain(text))]
    table = read_table(item)
    return [line for line in lines if line.strip() and "임의의" not in line and (questions or not re.search(r"(?:\?|시오\.?)\s*(?:\(.*\)|\[.*\])?\s*$", line))] + [" ".join(_choice_plain(str(cell)) for cell in row) for row in table.get("rows") or []]


def _telling(items: list[dict], facts: list[str], sources: list, asked: dict) -> dict[tuple[int, int], str]:
    """(묻는 문항, 다른 문항) → 어느 진술이 어느 문장으로 가려질 수 있는지. 정답을 몰라도 오답 하나가 지워지면 단서다 (r64 문항 1 r2·r7)."""
    # 이미 묻는 쌍(asked)은 가까운 둘에 세지 않고, 딸리지 않은 지문의 문장도 견준다
    lines_of = [_given(item) for item in items] + [re.split(r"(?<=[.?!])\s+|\n", source.text) for source in sources[len(items):]]
    given = [[(_words(line), line) for line in lines] for lines in lines_of]
    often = Counter(word for lines in given for word in set().union(*(words for words, _ in lines)))
    found = {}
    for a, item in enumerate(items):
        near = []
        written = [("예시 답안", f"{_answers(item)} {facts[a]}", "")] if item.get("type") == WRITTEN else []          # key의 예시 답안과 fact를 본다
        for mark, text, reason in written or _statements(item):
            needed, brief = _words(f"{text} {reason}"), len(_words(text)) == BRIEF
            for b, lines in enumerate(given):
                for words, line in lines if a not in sources[b].own and (a, b) not in asked else []:
                    both = needed & words
                    if len(both) >= SHARED and (brief or min(often[word] for word in both) <= FEW):
                        said = mark if mark == "예시 답안" else f'{mark} "{text.strip()[:QUOTE]}"'          # 도구가 선지를 옮기므로 글도 보인다
                        near.append((-len(both), sum(often[word] for word in both), b, said, line))
        for _, _, b, mark, line in sorted(near):
            if (a, b) not in found and sum(at == a for at, _ in found) < PER_ITEM:
                found[(a, b)] = f"{a + 1}번 {mark} ↔ {sources[b].name}의 \"{line.strip()[:QUOTE]}\""
    return found


SYMBOL_ONLY = re.compile(r"\s*[A-Z][a-z]?(?:\s*[,·\-–]\s*[A-Z][a-z]?)*\s*")


NAME_IN_TEXT = r"(?<![가-힣]){}(?=(?:은|는|이|가|을|를|의|과|와|에|로|으로|도|만)?(?![가-힣])|\s?(?:원자|원소|이온|기체))"          # "철수는"은 철이 아니다
WRITE_SYMBOL = re.compile(r"기호[를로]?\s?[^.?]{0,8}(?:쓰|적|나타내)")
AROUND_SYMBOL = re.compile(r"(?:원소\s?)?기호(?:는|가)?|이다|[-–:()=→,.\s]")


def _names_in(text: str) -> set[str]:
    return {symbol for name, symbol in SYMBOLS.items() if re.search(NAME_IN_TEXT.format(name), text)}


def _asked_symbols(item: dict) -> set[str]:
    """기호를 묻는 문항이 견주게 하는 기호: 기호만 있거나 이름과 짝 지은 선지("칼륨 - K"), 기호를 쓰게 하는 서답형의 원소.
    문두와 자료에 원소 이름도 "기호"도 없으면(주기율표의 자리, 영어 낱말) 이름과 기호의 짝을 묻는 문항이 아니다."""
    choices = [_choice_plain(choice) for choice in item.get("choices") or []]
    asking = " ".join(_given(item, questions=True))
    if item.get("type") == WRITTEN:
        return _names_in(asking) if WRITE_SYMBOL.search(asking) else set()
    named = any(map(_names_in, choices))
    left = [AROUND_SYMBOL.sub(" ", re.sub("|".join(sorted(SYMBOLS, key=len, reverse=True)), " ", choice)) for choice in choices]
    if not choices or not all(map(SYMBOL_ONLY.fullmatch, left)) or not (named or "기호" in asking or _names_in(asking)):
        return set()
    asked = {symbol for choice in left for symbol in re.findall(r"[A-Z][a-z]?", choice)}
    real = "기호" in asking and bool(_names_in(asking))          # "산소의 원소 기호는?" (선지 O, N, C)
    return asked if named or real or any(len(symbol) > 1 for symbol in asked) else set()          # A~E, X·Y는 자리나 물질의 표지다


def _named_symbols(item: dict, text: str) -> list[str]:
    """기호를 묻는 문항의 기호 가운데, 다른 글에 이름과 함께 나온 것("질소 1개 … N₃H"). 표지로 쓴 글자 하나는 뺀다."""
    asked = _asked_symbols(item) & _names_in(text)
    formulas = [part for part in FORMULA.findall(text) if len(part) > 1 or part + "는" not in text and "기호" in text] if asked else []
    said = {symbol for part in formulas for symbol in re.findall(r"[A-Z][a-z]?", part)}
    return [f"{name}({symbol})" for name, symbol in SYMBOLS.items() if symbol in asked & said]


@dataclass(frozen=True)
class Source:
    """단서가 될 수 있는 글: 문항이나 공통 지문. own은 이 글을 보고 풀어도 되는 문항의 자리."""
    key: str
    text: str
    own: frozenset[int]

    @property
    def name(self) -> str:
        return self.key if self.key.startswith("지문") else f"{self.key}번"


def _sources(named: list[tuple[str, dict]]) -> tuple[list[dict], list[Source], list[str]]:
    """(문항들, 글들, 글마다의 표시). 문항 글이 먼저이고 지문은 그 뒤에 지문1, 지문2로 잇는다."""
    items, passages = [], []
    for _, item in named:
        if item.get("type") == PASSAGE:
            parts = [part.get("text", "") if isinstance(part, dict) else part for part in item.get("paragraphs") or []]
            passages.append((" ".join(map(str, parts)), frozenset(range(len(items), len(items) + int(item.get("count") or 0)))))
        else:
            items.append(item)
    sources = [Source(str(at + 1), _shown_text(item), frozenset({at})) for at, item in enumerate(items)]
    sources += [Source(f"지문{at}", text, own) for at, (text, own) in enumerate(passages, 1)]
    marks = [_digest(item) for item in items] + [hashlib.sha256(text.encode("utf-8")).hexdigest()[:CODE_SIZE].upper() for text, _ in passages]
    return items, sources, marks


def _shared(items: list[dict], facts: list[str], sources: list[Source]) -> dict[tuple[int, int], list[str]]:
    """(묻는 문항의 자리, 알려 줄 수 있는 글의 자리) → 겹치는 드문 낱말이나 통째로 나온 정답."""
    shown = [_words(source.text) for source in sources]
    found = {}
    for a, item in enumerate(items):
        others = [b for b, source in enumerate(sources) if a not in source.own]
        whole = _whole_answer(item)
        hits = [b for b in others if whole and re.search(rf"(?<![0-9.A-Za-z가-힣]){re.escape(whole)}", sources[b].text)]
        if len(hits) <= RARE:
            found.update({(a, b): [whole] for b in hits})
        rare = {word for word in _words(f"{_answers(item)} {facts[a]}") if sum(word in shown[b] for b in others) <= RARE}
        found.update({(a, b): sorted(both, key=lambda word: (-len(word), word))[:MAX_WORDS] for b in others if len(both := rare & shown[b]) >= SHARED})
    return found


def _must_fix(items: list[dict], records: dict, sources: list[Source]) -> list[str]:
    told = []
    for a, item in enumerate(items):
        near = records.get(str(a + 1), {}).get("near", {})
        shows = _counted if ONE_UNIT.search(" ".join(_given(item, questions=True))) else _shows_unit          # 제 자료가 "분자 1개를 화학식으로"를 이미 밝히면 다른 문항이 알려 줄 것도 없다
        left = [f"{source.name}에 {found}" for source in sources if a not in source.own and _asks_count(item)
                and (found := shows(source.text)) and not BY_TEACHER.match(near.get(source.key, ""))]
        if left:
            told.append(f"[대조] {a + 1}번은 분자의 수를 화학식 어디에 쓰는지 묻는데, {', '.join(left)}이(가) 나와 답을 알려 줍니다. 물질이 달라도 같습니다. "
                        "까닭으로 넘기지 말고 한쪽을 고쳐 주세요: 다른 문항의 자료를 수가 붙지 않은 화학식·모형·말로 바꾸고 '입자 1개를 화학식으로'라는 말을 빼거나, 두 문항을 하나로 합치고 다른 것을 묻습니다")
    return told


def _symbols_to_fix(items: list[dict], records: dict, sources: list[Source]) -> list[str]:
    told = []
    for a, item in enumerate(items):
        near = records.get(str(a + 1), {}).get("near", {})
        left = [f"{source.name}에 {', '.join(found)}" for source in sources if a not in source.own
                and (found := _named_symbols(item, source.text)) and not BY_TEACHER.match(near.get(source.key, ""))]
        if left:
            told.append(f"[대조] {a + 1}번은 원소 기호를 고르는데, {'; '.join(left)}이(가) 이름과 함께 나와 선지를 지울 수 있습니다. "
                        f"까닭으로 넘기지 말고 고쳐 주세요: {a + 1}번 선지를 다른 문항에 나오지 않는 기호로 바꾸거나, 다른 문항에서 이름이나 화학식 한쪽만 씁니다")
    return told


def teacher_notes(clues: object) -> list[str]:
    """교사가 정했다고 적어 넘긴 쌍. AI가 지어 적어도 답변에서 드러나게 한다 (sub 검토)."""
    records = check_clues(clues)[1]
    left = [f"{at}번과 {to if to.startswith('지문') else to + '번'}({text.strip()})" for at, one in records.items() for to, text in one["near"].items() if BY_TEACHER.match(text)]
    left += [f"{at}번의 물음 ({to})({text.strip()})" for at, one in records.items() for to, text in one["parts"].items() if BY_TEACHER.match(text)]
    return [f"교사가 정했다고 적어 단서를 그대로 둔 문항 쌍: {', '.join(left)}. 교사가 한 말이 아니면 문항을 고치고, 맞으면 답변의 확인 필요에 적어 주세요"] if left else []


def _fault(reason: str) -> str:
    if len(reason.strip()) < REASON_MIN:
        return "까닭이 없거나 짧음"
    return "단서를 인정하는 까닭임. 문항을 고침" if ADMITS.search(reason) and not BY_TEACHER.match(reason) else ""


def _same_words(records: dict) -> list[str]:
    said = [re.sub(r"\d+번|지문\s?\d+", "○번", text).strip() for one in records.values() for text in (one["fact"], *one["near"].values(), *one["parts"].values()) if not BY_TEACHER.match(text)]
    twice = sorted({text for text in said if len(text) >= REASON_MIN and said.count(text) > 1})
    return [f"[대조] 같은 말을 여러 곳에 적음: \"{twice[0][:40]}\". 쌍마다 두 문항의 내용을 들어 적음"] if twice else []


def _record_faults(at: int, record: dict | None, shared: dict[str, list[str]], names: dict[str, str]) -> list[str]:
    """names: 이 문항이 견줄 수 있는 글의 열쇠 → 부르는 이름."""
    if not record:
        return [f"{at}번: 기록이 없음"]
    near = {to: text for to, text in record["near"].items() if to in names}
    faults = ["fact가 없거나 짧음"] if len(record["fact"].strip()) < REASON_MIN else []
    faults += ["near에 이 문항과 가장 가까운 다른 문항이 없음"] if not near else []
    faults += [f"near의 {names[to]}: {fault}" for to, text in near.items() if (fault := _fault(text))]
    faults += [f"{names[to]}에 {', '.join(words)}이(가) 함께 나오는데 near에 {names[to]}이 없음" for to, words in shared.items() if to not in near]
    return [f"{at}번: {'; '.join(faults)}"] if faults else []


def open_pairs(named: list[tuple[str, dict]], clues: object, key: object = None) -> list[str]:
    """아직 대조하지 않은 것. 빈 목록이면 모든 쌍을 대조한 기록이 지금 문항과 맞는다."""
    told, records = check_clues(clues)
    items, sources, marks = _sources(with_answers(named, key))
    if len(items) < 2:          # 견줄 문항은 없어도 물음끼리는 견준다
        return [f"[대조] {line}" for item in items for line in part_faults(1, item, records.get("1"), _fault)]
    facts = [records.get(str(at), {}).get("fact", "") for at in range(1, len(items) + 1)]
    code, shared = "".join(marks), _shared(items, facts, sources)
    telling = _telling(items, facts, sources, shared)
    lines = _must_fix(items, records, sources) + _symbols_to_fix(items, records, sources) + _same_words(records)
    known = {source.key for source in sources}
    if odd := sorted({to for at, one in records.items() for to in (at, *one["near"]) if to not in known}):
        lines.append(f"[대조] clues에 이 시험지에 없는 번호가 있음: {', '.join(odd)}. 시험지에 놓인 차례로 적음")
    if not records:
        pairs = "; ".join(f"{a + 1}번 정답과 {sources[b].name} 글에 {', '.join(words)}" for (a, b), words in shared.items())
        pairs = "; ".join([*([pairs] if pairs else []), *telling.values()])
        return [*lines, f"[대조] 문항 {len(items)}개의 모든 쌍을 대조한 기록이 없습니다. 문항마다 정답을 알게 하는 사실을 fact에 적고(이름을 가린 대상은 실제 이름을, 서답형은 채점 요소마다 점수를 받는 내용을 하나도 빠짐없이. fact에 쓴 낱말도 다른 문항과 견줌), "
                "그 사실을 다른 모든 문항의 문두·자료·<보기>·선지(와 딸리지 않은 지문)와 하나씩 견줍니다. 서답형은 채점 요소 하나라도 다른 문항에서 읽어 낼 수 있으면 단서입니다. 같은 원리를 대상만 바꾸거나 거꾸로 물어 한쪽의 자료나 옳은 진술이 다른 쪽 답의 본보기가 되면 한 문항만 남깁니다(수나 문장이 달라 저마다 새로 풀어야 하는 계산·문법 문항은 그대로 둡니다). 기호로 가린 대상도 자리·수로 무엇인지 알 수 있으면 이름을 적은 것과 같이 봅니다. 한 문항이 가리고 성질로 알아내게 한 대상은, 다른 문항이 이름과 그 성질을 함께 적어도 단서입니다. 정답을 몰라도 오답 하나를 지울 수 있거나 <보기>의 한 진술이 맞고 틀림을 알 수 있으면 단서이니 문항을 고칩니다. 그렇지 않으면 가장 가까운 문항을 near에 적고 그 문항을 읽어도 좁혀지지 않는 까닭을 씁니다. "
                f"지시에 더할 꼴: {SHAPE % code}" + (f". 도구가 찾은 겹치는 쌍(near에 꼭 적음): {pairs}" if pairs else ""),
                *(f"[대조] {line}" for a, item in enumerate(items) for line in part_faults(a + 1, item, None, _fault))]
    moved: set[int] = set()
    if told != code:
        old = [told[at:at + CODE_SIZE] for at in range(0, len(told), CODE_SIZE)]
        moved = {at for at in range(len(sources)) if len(old) != len(marks) or old[at] != marks[at]}
        changed = [sources[at].name for at in sorted(moved)]
        lines.append(f"[대조] 대조한 뒤에 바뀐 문항: {', '.join(changed)}. 바뀐 문항의 fact와 near(물음이 둘 이상이면 parts도)를 다시 적고, 다른 문항의 fact도 바뀐 문항의 글과 다시 견준 뒤 \"code\": \"{code}\"로 바꿔 주세요")
    for a in range(len(items)):
        lines += [f"[대조] {line}" for line in part_faults(a + 1, items[a], records.get(str(a + 1)), _fault)]
        names = {source.key: source.name for source in sources if a not in source.own}
        lines += [f"[대조] {line}" for line in _record_faults(a + 1, records.get(str(a + 1)), {sources[b].key: words for (at, b), words in shared.items() if at == a}, names)]
        lines += [f"[대조] {said}: 이 문장으로 그 진술의 맞고 틀림을 알 수 있으면 문항을 고치고, 아니면 {a + 1}번의 near에 {names[sources[b].key]}과 까닭을 적음"
                  for (at, b), said in telling.items() if at == a and records.get(str(a + 1)) and (sources[b].key not in records[str(a + 1)]["near"] or moved & {a, b})]
    return lines
