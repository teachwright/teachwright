"""선지 앞머리를 자료(표 칸, 자료 상자, 대화)의 대상 이름으로 읽는다 (바154, r58 문항 1). 표준 라이브러리만 쓴다.

자료 순서: 표에 있는 이름은 표에 적힌 순서(머리 줄부터, 줄마다 왼쪽에서 오른쪽), 그 밖에는 자료 상자·대화에 처음 나온 자리.
발문에만 나온 이름은 대상이 아니다(발문은 자료가 아니다). "기체 A"처럼 두 낱말 이름을 먼저 보고("기체"로 줄이면
기체 A와 기체 B가 한 대상이 된다), 낱말 안의 글자("물질"의 "물")는 이름으로 보지 않는다.
"""

from __future__ import annotations

import re

from fill_exam_order import _choice_plain

ENDINGS = ("은", "는", "이", "가", "의", "와", "과")       # 주어·주제·견줌·매김 조사만: "물을 준 씨는", "냉장고 안에 둔"은 대상이 아니라 목적어·자리
KINDS = ("이온", "입자", "용액", "수용액", "물질", "원소", "원자", "분자", "기체", "액체", "고체", "금속", "화합물", "혼합물", "색")
GENERIC = {"원자", "분자", "원소", "이온", "입자", "물질", "화합물", "혼합물", "순물질", "양이온", "음이온"}      # 갈래 이름만으로는 대상이 아니다
OTHER_CASE = r"(?:을|를|에|에서|로|으로|도|만)"
LATIN = re.compile(r"[A-Z][a-z]?(?:[A-Z][a-z]?|[₀-₉0-9⁰-⁹⁺⁻²³]|\([a-z]+\))*")   # 라틴 글자 이름은 원소·이온·화학식 꼴만 (영어 지문의 the, what은 아니다)
JOINING = ("와", "과", "와도", "과도")                       # "Li과 Be은": 앞머리에 대상을 함께 쓴다
AFTER = r"(?![A-Za-z0-9₀-₉⁰-⁹⁺⁻])(?:은|는|이|가|을|를|의|와|과|에|에서|로|으로|도|만|나|이나|부터|까지){0,2}(?![가-힣])"

# 앞머리를 끊지 않는 말: 꾸미는 풀이말("띠는", "발생하는", "녹은", "만든")과 "이"로 끝나는 어찌씨
MODIFIER = re.compile(
    r"[가-힣]*(?:하|되|있|없|나타나|나타내|이루|생기|나오|모이|따르|가지|만드|이끄|다루|움직이|일으키|흐르)는|[가-힣]+한"
    r"|(?:띠|나|돕|닿|주|받|막|잇|쓰|맡|보|읽|넣|담|묻|붙|먹|사|살|타|녹|끓|얻|잃|내|뜨|지나)는"
    r"|(?:녹|받|얻|잃|읽|넣|쌓|묻|담|붙|닿|섞|맡|막|맺|젖|같|많|적|높|낮|작|않|좋|깊|얇|짧|넓|좁|굵)은"
    r"|만든|띤|이룬|낸|된|생긴|가진|쓴|준|본|나온|모인|이끈|일으킨|녹인")
JOINED = re.compile(r"(?:와도?|(?<![결효성통초경사학])과도?|(?<![고며면서만아어여니지])(?<!\s때)(?<!\s뒤)(?<!\s후)(?<!경우)(?<!비해),|(?<=[가-힣A-Z)])\s및)\s+")          # "결과", "사과", "(가)이고,", "가열할 때,"는 이은 말이 아니다
ADVERBS = {"많이", "같이", "높이", "깊이", "굳이"}


def head_span(text: str) -> str:
    """첫 주어·주제 조사까지의 앞머리. "파란색을 띠는", "산소가 발생하는"의 어미와 조사는 지나간다.
    첫 "는"에서 끊으면 "파란색을 띠는 입자와 보라색을 띠는 입자는"이 대상 하나로 읽힌다 (바157 r59b 문항 1 r1)."""
    words, end = text.split(" "), -1
    for at, word in enumerate(words):
        end += len(word) + 1
        if word in ADVERBS or (at and MODIFIER.fullmatch(word)) or len(word) < 2:
            continue
        after = next((one for one in words[at + 1:] if one not in ADVERBS), "")
        if word.rstrip(",").endswith(("은", "는")) or (word.endswith(("이", "가")) and not MODIFIER.fullmatch(after)):
            return text[:end - 1]
    return text


NOT_OBJECTS = r"(?!(?:번|배|시간|차례|개월|달|주|해|살|쪽|칸|줄|걸음|바퀴|방울|숟가락|컵)\s)"          # "두 번 저으면"은 대상을 묶는 말이 아니다
GROUP_HEAD = re.compile(rf"\s*(?:(?:두|세|네|다섯|여러|모든)\s{NOT_OBJECTS}[가-힣]+(?:은|는|이|가|의|을|를|에서|에)?\s|모든\s)")      # "두 물질은", "모든 원자는"


def binds_all(texts: list[str]) -> bool:
    """대상 이름이 하나뿐이어도 "두 물질은"이 있으면 하나인 선지를 먼저 놓아야 한다 (r62 문항 1 r2 3번)."""
    return any(GROUP_HEAD.match(text) for text in texts)


def joined_parts(text: str, start: int) -> list[str]:
    """앞머리에서 start 뒤에 "와/과/쉼표"로 이은 자리부터의 글들. 그 글이 대상 이름으로 시작하면 앞머리의 대상이 둘 이상이다."""
    return [text[found.end():] for found in JOINED.finditer(head_span(text)) if found.end() > start]


def _cells(item: dict) -> list[tuple[str, str]]:
    """(칸 글, 축): 머리 줄은 "열", 줄의 첫 칸은 "행", 나머지는 "칸". 표에 적힌 순서(머리 줄부터 줄마다 왼쪽에서 오른쪽)."""
    table = item.get("table") if isinstance(item.get("table"), dict) else {}
    rows = [table.get("head", []), *table.get("rows", [])]
    return [(_choice_plain(cell), "열" if not y else "행" if not x else "칸") for y, row in enumerate(rows) if isinstance(row, list)
            for x, cell in enumerate(row) if isinstance(cell, str) and (x or y)]          # 왼쪽 위 칸("씨", "구분")은 행 이름들의 갈래 이름이다


def _lines(item: dict) -> str:
    box = item.get("box", [])
    parts = [*(box if isinstance(box, list) else [box]), *(line.get("text", "") for line in item.get("dialogue", []) if isinstance(line, dict))]
    return " ".join(_choice_plain(part) for part in parts if isinstance(part, str))


def material_place(item: dict, wholes: frozenset[str] = frozenset()):
    """wholes: 갈래 이름이지만 이 문항에서는 대상인 이름("원자핵"과 견주는 "원자").
    이름 → 자료 자리 (0, 표 칸 차례) / (1, 자료 상자·대화의 자리) / None(자료에 없음)."""
    cells, lines = _cells(item), _lines(item)

    def place(name: str) -> tuple | None:
        if not name or (name in GENERIC and name not in wholes) or re.search(rf"[가-힣]{OTHER_CASE}$", name) or re.fullmatch(r"[\d.,\s]+", name) or (re.search(r"[A-Za-z]", name) and not re.search(r"[가-힣]", name) and not LATIN.fullmatch(name)):
            return None
        pattern = re.compile(rf"(?<![가-힣A-Za-z0-9]){re.escape(name)}{AFTER}")
        at = next(((index, found.start()) for index, (cell, _) in enumerate(cells) if (found := pattern.search(cell))), None)
        if at is not None:
            return (0, *at)
        found = pattern.search(lines)
        return (1, found.start(), 0) if found else None
    return place


def _table_axis(item: dict, name: str) -> str | None:
    """표 칸 하나가 통째로 그 이름이면 그 칸의 축. "Cu, He, CO"나 "수소 2개, 산소 1개"처럼 칸 안의 목록도 통째로 본다."""
    for cell, axis in _cells(item):
        if any(name in (part.strip(), AMOUNT.sub("", part).strip()) for part in re.split(r"[,·]", PAREN.sub("", cell))):
            return axis
    return None


def _sentences(item: dict) -> list[str]:
    return [one for one in re.split(r"(?<=[.?!])\s+|\s*/\s*", _lines(item)) if one.strip()]


def _after_head(text: str, span: str) -> str:
    rest = text[len(span):]
    rest = re.sub(rf"^(?:{'|'.join(ENDINGS)})", "", rest).split()
    return rest[0] if rest else ""


def _kept(item: dict, texts: list[str], spans: list[str], heads: list[list], place) -> set[str]:
    """자료의 대상이라는 근거가 있는 이름만 남긴다 (바154: "씨", "길이", "6일", "자라"처럼 자료의 낱말이지만 대상이 아닌 것을 뺀다).
    1 표지가 붙은 이름("기체 A")과 원소·이온·화학식 꼴, 2 표 칸 하나가 통째로 그 이름(같은 축끼리), 3 자료의 한 문장에 다른 이름과 함께 나옴,
    4 다른 이름의 선지와 이름 뒤의 말이 같음("수소와 반응시켜" / "산소와 반응시켜")."""
    names = {name for one in heads for name, _ in one if not name[:1].isdigit()}
    kept = {name for name in names if LABELLED.search(name) or (LATIN.fullmatch(name) and not re.search(r"[가-힣]", name))}
    axes = {name: _table_axis(item, name) for name in names}
    counted = [axis for axis in axes.values() if axis]
    if counted:
        main = max(sorted(set(counted), key="행열칸".index), key=counted.count)          # 같은 수면 행 이름(대상)이 열 이름(성질)보다 먼저
        kept |= {name for name, axis in axes.items() if axis == main}
    edge = r"(?<![가-힣A-Za-z0-9])"
    listed = lambda a, b, one: re.search(rf"{edge}{re.escape(a)}(?:\s\S+?)?(?:와|과|,|및)\s*{re.escape(b)}", one)          # "A와 B", "A 7개와 B", "A, B"
    defined = {name for name in names if re.search(rf"{edge}{re.escape(name)}\s?:\s", _lines(item))}          # "흰 구슬: 중성자, 빨간 구슬: 전자" (r70 문항 1 r9)
    kept |= defined if len(defined) > 1 else set()
    topic = lambda a, one: re.search(rf"{edge}{re.escape(a)}(?:은|는)\s", one)                                       # "A는 …, B는 …"
    kept |= {name for one in _sentences(item) for name in names for other in names - {name}
             if listed(name, other, one) or listed(other, name, one) or (topic(name, one) and topic(other, one))}
    firsts = [(one[0][0], _after_head(text, span).rstrip(".,")) for text, span, one in zip(texts, spans, heads) if one and place(one[0][0])[0] == 1]
    kept |= {name for name, word in firsts if len(word) > 2 and any(other != name and same == word for other, same in firsts)}
    kept |= {name for name in names if any(name.endswith(f" {other}") for other in kept)}          # "은"이 대상이면 "산화 은"도 대상이다 (r68 문항 1 r9)
    return kept & names


def _with_objects(texts: list[str], heads: list[list], kept: set[str], place) -> list[list]:
    """대상 이름이 목적어·한정으로 시작하는 선지("빨간 구슬을 주위로 옮긴다", "빨간 구슬만 남긴다")도 그 대상의 선지로 읽는다.
    그런 선지가 있다고 자료 순서를 버리면 단독 선지가 맨 뒤로 갔다 (r68 문항 1 r8)."""
    longest = sorted(kept, key=len, reverse=True)
    found = [next((name for name in longest if re.match(rf"{re.escape(name)}(?:{OTHER_CASE}|\s[가-힣]{{1,3}}(?:은|는|의|에는|에서))\s", text)), None) for text in texts]          # "양성자 수는"도 양성자의 선지
    other = lambda part, first: next((name for name in longest if name != first and re.match(rf"{re.escape(name)}{AFTER}", part)), None)
    more = [[one for part in joined_parts(text, len(name)) if (one := other(part, name))] if name else [] for text, name in zip(texts, found)]          # "산소에 닿는 금속과 수소에 닿는 금속은"
    return [one or [(name, place(name)) for name in dict.fromkeys([first, *rest] if first else [])] for one, first, rest in zip(heads, found, more)]


AMOUNT = re.compile(r"\s*\d+\s?(?:개|명|마리|그루|장|번|g|kg|mL|L|cm|m|%)\s*$")          # "산소 1개"의 수. 단위 없는 "실험 1", "탄소 12"의 수는 이름이다
LISTED = re.compile(r"\s*[^\s,]+(?:\s*,\s*[^\s,]+)+\s*")
PAREN = re.compile(r"\s*\([^)]*\)")
LABELLED = re.compile(r"\s(?:[A-Z]|\([가-하]\)|[㉠-㉭])$")          # "기체 A", "물질 (가)"
COUNTING = re.compile(r"(?:두|세|네|다섯|여러|모든|각|몇)$")         # "두 이온은"은 대상이 아니라 묶는 선지


def _readings(token: str, after: str = "") -> list[tuple[str, str]]:
    """(이름 후보, 뗀 조사). 조사를 뗀 꼴이 먼저다: "물은"과 "물이"가 한 대상 "물"이 되게.
    조사 없는 낱말은 쌍점이 붙거나 끝이거나, 갈래 이름이 이어질 때("파란색 이온은")만 이름이다. "지난해 얻은", "이온 1개가"는 아니다."""
    plain = token.rstrip(".:,;")
    kind = re.match(rf"(?:{'|'.join(KINDS)})(?:{'|'.join(ENDINGS)})?$", after)
    whole = [(plain, "")] if token[-1:] in ":," or not after or (kind and not re.search(r"[한된던운른늘]$", plain)) else []
    return [(plain[:-len(end)], end) for end in ("와도", "과도", *ENDINGS) if plain.endswith(end) and len(plain) > len(end)] + whole


def _joined_readings(token: str) -> list[tuple[str, str]]:
    plain = token.rstrip(".:,;")
    return [(plain[:-len(end)], end) for end in ("에서", "으로", "을", "를", "에", "로", "도", "만") if plain.endswith(end) and len(plain) > len(end)]


def _wholes(item: dict, texts: list[str]) -> frozenset[str]:
    """부분과 함께 나온 전체: 자료와 선지가 "원자핵"과 "원자"를 견주면 "원자"도 대상이다. 갈래 이름이라고 빼면
    원자와 원자핵의 선지가 길이순으로 섞였다 (지난 문항 검토에서 10개)."""
    lines = " ".join([_lines(item), *(cell for cell, _ in _cells(item))])
    begins = lambda name: any(re.match(rf"{name}(?:{AFTER}|\s)", text) for text in texts) and re.search(rf"(?<![가-힣]){name}{AFTER}", lines)
    return frozenset(whole for whole, part in (("원자", "원자핵"),) if begins(whole) and begins(part))


def _names_at_head(text: str, place) -> list[tuple[str, tuple]]:
    """선지 맨 앞에 이어 쓴 대상 이름들 (이름, 자리). "A와 B는"이면 둘."""
    tokens, found, at = text.split(), [], 0
    while at < len(tokens) and not COUNTING.match(tokens[at]):
        bare = not any(tokens[at].rstrip(".:,;").endswith(end) for end in ENDINGS)
        after = lambda step: tokens[at + step] if at + step < len(tokens) else ""
        two = [(f"{tokens[at]} {name}", end) for name, end in _readings(tokens[at + 1], after(2)) + (_joined_readings(tokens[at + 1]) if found else [])] if at + 1 < len(tokens) and bare else []
        two += [(name, end) for name, end in ((f"{tokens[at]} {name}", end) for name, end in _joined_readings(tokens[at + 1])) if LABELLED.search(name)] if at + 1 < len(tokens) and bare else []          # "접시 A를", "접시 B만"
        one = _readings(tokens[at], after(1)) + (_joined_readings(tokens[at]) if found else [])          # "가와 다를": 이어 쓴 이름은 어느 조사든
        hit = next(((name, end, 2) for name, end in two if place(name)), None) or next(((name, end, 1) for name, end in one if place(name)), None)
        if not hit:
            break
        found.append((hit[0], place(hit[0])))
        at += hit[2]
        joined = hit[1] in JOINING
        if not hit[1] and at < len(tokens) and tokens[at].endswith(JOINING):          # "파란색 입자와 보라색 입자는"
            at, joined = at + 1, True
        if not joined:
            break
    return found


def material_heads(item: dict, texts: list[str]) -> tuple[list[str], list[tuple], list[str]] | None:
    """(선지마다 앞머리 글, 앞머리 대상 차례를 쓴 순서대로, 자료 순서의 이름들). 대상으로 시작하는 선지가 둘 이상이고 이름이 둘 이상이어야 한다."""
    if any(LISTED.fullmatch(text) for text in texts):          # "O₂, N₂"처럼 고르는 목록은 조합(규칙 3)이다
        return None
    wholes = _wholes(item, texts)
    place = material_place(item, wholes)
    heads = [_names_at_head(text, place) for text in texts]
    spans = [text[:text.find(one[-1][0]) + len(one[-1][0])] if one else "" for text, one in zip(texts, heads)]
    kept = _kept(item, texts, spans, heads, place) | wholes | ({"원자핵"} if wholes else set())
    heads = [one if one and all(name in kept for name, _ in one) else [] for one in heads]
    for text, span, one in zip(texts, spans, heads):          # "파란색이 있는 쪽과 보라색이 있는 쪽은"의 둘째 대상
        more = [found[0] for part in joined_parts(text, len(span)) if one and (found := _names_at_head(part, place))]
        one += [pair for pair in more if pair[0] in kept and pair not in one]
    heads = _with_objects(texts, heads, kept, place)
    if sum(bool(one) for one in heads) < 2 or (len({one[0][0] for one in heads if one}) < 2 and not binds_all(texts)):
        return None
    names = sorted({name for one in heads for name, _ in one}, key=lambda name: place(name))
    spans = [text[:text.find(one[-1][0]) + len(one[-1][0])] if one else "" for text, one in zip(texts, heads)]
    return spans, [tuple((names.index(name),) for name, _ in one) for one in heads], names


# ---------------------------------------------------------------- 기준으로 갈리지 않는 선지

# 자료에는 기호만 있고 선지에는 이름이 나오는 원소 (r63 문항 1 r2 2번)
SYMBOLS = dict(zip("수소 헬륨 리튬 베릴륨 붕소 탄소 질소 산소 플루오린 네온 나트륨 마그네슘 알루미늄 규소 인 황 염소 아르곤 칼륨 칼슘 철 구리 아연 브로민 은 아이오딘 바륨 금 수은 납".split(),
                   "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Fe Cu Zn Br Ag I Ba Au Hg Pb".split()))
WORD_END = re.compile(r"(?:이다|입니다|에서는|에서|에는|으로|은|는|이|가|을|를|의|에|로|도|만|과|와)?[.,]?$")


def _spoken_place(item: dict, word: str) -> tuple | None:
    """낱말이나 그 원소 기호가 처음 나온 자리: 표 칸 → 자료 상자·대화 → 문두."""
    symbol = SYMBOLS.get(word)
    patterns = [rf"(?<![가-힣A-Za-z0-9]){re.escape(word)}{AFTER}"] if word not in GENERIC and re.search(r"[가-힣A-Za-z]", word) else []
    patterns += [rf"(?<![a-z]){symbol}(?![a-z])"] if symbol else []
    for at, text in enumerate([*(cell for cell, _ in _cells(item)), _lines(item), _choice_plain(str(item.get("stem", "")))]):
        found = [one.start() for pattern in patterns if (one := re.search(pattern, text))]
        if found:
            return (at, min(found))
    return None


SIGN = re.compile(r"\(([+−－-])\)")


def _sign_ties(item: dict, texts: list[str], group: list[int]) -> dict[int, tuple]:
    """폭이 같은 선지가 (+)와 (−)만 다르면 자료에 먼저 나온 부호부터. 부호 없는 선지는 그 앞에 둔다 (r68 문항 1 r2)."""
    shown = [re.sub("[－-]", "−", one) for one in SIGN.findall(" ".join([*(cell for cell, _ in _cells(item)), _lines(item), _choice_plain(str(item.get("stem", "")))]))]
    signs = {at: re.sub("[－-]", "−", found[1]) for at in group if (found := SIGN.search(texts[at]))}
    shapes = {SIGN.sub("○", texts[at]) for at in signs}
    if len(set(signs.values())) < 2 or len(shapes) > 1 or not set(signs.values()) <= set(shown):
        return {}
    return {at: (2, shown.index(sign)) for at, sign in signs.items()}


def material_ties(item: dict, texts: list[str], keys: tuple, label: re.Pattern, label_key) -> list[tuple]:
    """열쇠가 같은 선지끼리의 차례. 서로 다른 낱말이 모두 표지면 표지 순서, 모두 자료에 나오면 자료 순서. 하나라도 모르면 ()."""
    ties: list[tuple] = [()] * len(texts)
    for key in set(keys):
        group = [at for at, one in enumerate(keys) if one == key]
        if len(group) < 2:
            continue
        words = {at: [WORD_END.sub("", word) or word for word in texts[at].split()] for at in group}
        common = set.intersection(*(set(one) for one in words.values()))
        own = {at: [word for word in one if word not in common] for at, one in words.items()}
        labels = {at: next(((0, label_key(word)) for word in one if label.fullmatch(word)), None) for at, one in own.items()}
        places = {at: next(((1, *place) for word in one if (place := _spoken_place(item, word))), None) for at, one in own.items()}
        for found in (labels, places):
            if None not in found.values() and len(set(found.values())) > 1:
                for at, place in found.items():
                    ties[at] = place
                break
        else:
            for at, place in _sign_ties(item, texts, group).items():
                ties[at] = place
    return ties
