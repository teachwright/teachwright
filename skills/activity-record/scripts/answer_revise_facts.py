"""고친 글에서 낱말만으로는 보이지 않는 어긋남을 찾는다 (answer_revise.py가 부름). 표준 라이브러리만 쓴다.

수가 무엇의 수인지, 뜻을 가르는 낱말 하나가 빠졌는지, 딱딱한 말이 남았는지, 물을 필요 없는 것을 묻는지 본다.
"""

from __future__ import annotations

import re
from typing import NamedTuple

from answer_memo_lines import COMMON, TAIL, WORD

COUNTS = {"한": "1", "두": "2", "세": "3", "네": "4", "다섯": "5", "여섯": "6", "일곱": "7", "여덟": "8", "아홉": "9", "열": "10"}
_UNITS = "번|명|개|가지|장|권|회|차례|곳|편|쪽|팀|사람|모둠|시간|달|주|종류|학교|반|마리|자루|칸|줄|병|바퀴"
COUNTED = re.compile(rf"(?<![가-힣\d.])(?:(\d+(?:\.\d+)?)\s?({_UNITS}|초|분|일|점|표|도|cm|mm|kg|mL|m|g|L|%|℃)|({'|'.join(COUNTS)})\s?({_UNITS}))(?!째)")
TOPIC = re.compile(r"[은는]\s")
LISTED = re.compile(r"\s*(?:와|과|,|·|이고)?\s*(?:각각\s*)?")
ITEMS = re.compile(r"(?<![결효])(?:와|과)\s|,\s")
ITEM_WORDS = 4
NAMING = re.compile(r"\s[가-힣]*[은는한된친]\s")          # "두 번 접은 끈"의 "두 번"은 센 결과가 아니라 끈의 이름이다
NOT_LABEL = re.compile(r"(?:각각|은|는|이|가|을|를|의|에|도|만|와|과|로|씩|및|차)$")
# 하나만 빠져도 뜻이 달라지는 말
QUALIFIER = re.compile(r"(?<![가-힣])(?:먼저|다시|직접|함께|같이|처음|나중|일부|거의|대체로|대부분|주로|조금|한쪽|양쪽|각자|혼자|따로|서로|번갈아|새로|아직|가끔|때때로|절반)")
SAME_QUALIFIER = {"함께": "같이", "같이": "함께", "따로": "각각", "각자": "각각", "번갈아": "번갈"}
ONLY = re.compile(r"(?<![가-힣])([가-힣]{2,}?)(?:에|에서|에게)?만(?=\s)")
NOT_ONLY = re.compile(r"(?:지|다|하지)$")
ROLE = re.compile(r"(?<![가-힣])([가-힣]{2,}?)(?:으로|로|에서|에게|까지|부터|마다)(?=[\s.,]|$)")          # 방법, 자리, 상대, 범위를 말하는 낱말
NAMED = re.compile(r"(?<![가-힣])(모의|가상|예비|공동|개인|임시|초기|최종|1차|2차|비교|대조|추가)\s(?=[가-힣]{2,})")          # 활동의 성격을 가르는 앞말
NOT_ROLE = re.compile(r"(?:.*적|.*[함음임됨것짐]|바탕|토대|중심|대상|결과|과정|모습|활동|앞|뒤|위|새|스스|서|별|이|그|실제|따|대|통해|방식|기준|주제|때)$")
STIFF = re.compile(r"[하한되된는]\s?모습을\s보(?:임|여\s?줌|였음)|(?:이|가)\s이루어(?:짐|졌음|지)|각각[^.]*각각|필요(?:가|는)?\s없(?:었음|음|이)|에\s대한\s[가-힣]+(?:을|를)\s(?:함|진행함|수행함|실시함|가짐)|도움을\s제공|에\s있어서?\s")
POLISH = re.compile(r"다듬|자연스|풀어|딱딱|고쳐|매끄|어색")
ASKING = re.compile(r"문장\s?\d|어떻게|무엇|어떤|언제|어디|누구|얼마나|왜|혹시")
WANTS_ASKED = re.compile(r"구체|자세|생생|물어|확인해|맞는지|누가")


# 메모에 교사가 했다고 적은 일. "내가 빼 둔 나사", "그린 사람은 교사인 나였음"
TEACHER_DID = re.compile(r"(?<![가-힣])(?:내가|제가|교사가|선생님이)\s(?P<after>[^.,\n]+)|(?P<before>[^.\n]+?)\s(?:사람|것|건)[은는]\s(?:교사|나(?=였|임|이)|내가|저(?=였|임|이))")
TEACHER_SAID = re.compile(r"교사|선생|권유|안내에")
DID_WORDS = 3
NEAR_WORDS = 4          # "내가 빼 둔 나사를 받아 놓았음"에서 받아 놓은 사람은 학생이다


class Count(NamedTuple):
    number: str
    unit: str
    start: int
    end: int


def sound(word: str) -> str:
    """둘째 글자의 받침을 뗀 앞 두 글자. "맡긴"과 "맡김", "나눠"와 "나누어"는 같은 말이다."""
    if len(word) < 2 or not "가" <= word[1] <= "힣":
        return word[:2]
    code = ord(word[1]) - 0xAC00
    vowel = {14: 13, 9: 8, 6: 20}.get(code // 28 % 21, code // 28 % 21)          # ㅝ→ㅜ, ㅘ→ㅗ, ㅕ→ㅣ
    return word[0] + chr(0xAC00 + code // 588 * 588 + vowel * 28)


def counts(text: str) -> list[Count]:
    """"세 개"와 "3개"를 같은 수로 읽는다."""
    return [Count(match[1] or COUNTS[match[3]], match[2] or match[4], match.start(), match.end()) for match in COUNTED.finditer(text)]


def _label(text: str, unit: str) -> frozenset[str]:
    """수가 무엇의 수인지 말해 주는 낱말. "한 번 접은"의 "한 번"도 낱말로 본다."""
    found, rest = set(), text
    for count in reversed(counts(text)):
        rest = f"{rest[:count.start]} {rest[count.end:]}"
        found |= {f"{count.number}{count.unit}"} if count.unit != unit else set()
    words = [TAIL.sub("", word) for word in re.findall(r"[가-힣A-Za-z0-9]+", rest)]
    words = [word for word in words if not NOT_LABEL.fullmatch(word)]
    return frozenset({*found, *words, *map(sound, words)})          # 온도계와 온도조절기는 앞 두 글자만으로 가려지지 않는다


def _last_two(text: str) -> str:
    return " ".join(re.split(r"\.\s|\n", text)[-2:])


def _items(before: str, unit: str) -> list[frozenset[str]] | None:
    """"가와 나를 … 각각"의 가와 나."""
    found = list(ITEMS.finditer(before))
    if not found:
        return None
    left, right = before[:found[-1].start()].split(), before[found[-1].end():].split()
    return [_label(" ".join(left[-ITEM_WORDS:]), unit), _label(" ".join(right[:ITEM_WORDS]), unit)] if left and right else None


def owners(text: str, unit: str) -> dict[str, frozenset[str] | None]:
    """수 → 그 수의 임자를 말하는 낱말. 가릴 수 없으면 None."""
    same = [count for count in counts(text) if count.unit == unit and not NAMING.match(text[count.end:])]
    found: dict[str, frozenset[str] | None] = {}
    if len(same) < 2:
        return {}
    trailing = all(TOPIC.match(text[count.end:]) for count in same) or not _label(re.split(r"[.,\n]", text[:same[0].start])[-1], unit)          # "세 개는 상자에, 두 개는 봉투에"
    ends = [*(count.start for count in same[1:]), len(text)]
    for index, count in enumerate(same):
        before = text[same[index - 1].end if index else 0:count.start]
        listed = [index > 0 and LISTED.fullmatch(before), index + 1 < len(same) and LISTED.fullmatch(text[count.end:same[index + 1].start])]
        if any(listed):
            first = index - 1 if listed[0] else index
            items = _items(_last_two(text[same[first - 1].end if first else 0:same[first].start]), unit)
            label = items[index - first] if items else None
        else:
            label = _label(re.split(r"[.\n]", text[count.end:ends[index]])[0] if trailing else _last_two(before), unit)
        found[count.number] = None if label is None or found.get(count.number, label) is None else found.get(count.number, frozenset()) | label
    return found


def _compare(new: dict, known: dict, first: str, second: str) -> str:
    """두 수의 임자가 근거와 같은가: 바뀜, 모름, 같음."""
    if None in (new[first], new[second], known[first], known[second]):
        return "모름"
    own, other = known[first] - known[second], known[second] - known[first]
    crossed = new[first] & other and not new[first] & own or new[second] & own and not new[second] & other
    straight = new[first] & own and not new[first] & other or new[second] & other and not new[second] & own
    return "바뀜" if crossed and not straight else "같음" if straight and not crossed else "모름" if crossed else "같음"


def count_owners(old: str, new: str, memo: str) -> tuple[list[str], list[str]]:
    """(임자가 뒤바뀐 두 수, 임자를 가릴 수 없는 두 수). 메모에 두 수가 다 있으면 메모와, 아니면 초안과 견준다."""
    swapped, unsure = [], []
    for unit in dict.fromkeys(count.unit for count in counts(new)):
        written = owners(new, unit)
        numbers = list(written)
        for first, second in ((a, b) for index, a in enumerate(numbers) for b in numbers[index + 1:]):
            source = next((text for text in (memo, old) if {first, second} <= owners(text, unit).keys()), None)
            if source is None or source is old and _plain(old) == _plain(new):
                continue
            result = _compare(written, owners(source, unit), first, second)
            pair = f"{first}{unit}, {second}{unit}"
            swapped += [pair] if result == "바뀜" else []
            unsure += [pair] if result == "모름" and len(numbers) == 2 else []
    return swapped, unsure


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _key_words(sentence: str) -> dict[str, str]:
    """하나만 빠져도 뜻이 달라지는 낱말: 적힌 말 → 새 글에서 찾을 말."""
    found = {word: word for word in QUALIFIER.findall(sentence)}
    found |= {match[0]: match[0] for match in ONLY.finditer(sentence) if not NOT_ONLY.search(match[1])}
    found |= {word: word for word in NAMED.findall(sentence)}
    return found | {match[0]: match[1] for match in ROLE.finditer(sentence) if not NOT_ROLE.fullmatch(match[1]) and not COMMON.fullmatch(match[1])}


def lost_key_words(changed: list[str], new: str, reasoned: str) -> list[str]:
    """바뀐 문장에서 까닭 없이 빠진 뜻 있는 낱말. reasoned는 까닭을 적은 바꾼 곳의 초안 구절."""
    sounds, close = {sound(word) for word in WORD.findall(new)}, re.sub(r"\s", "", new)
    lost = []
    for sentence in changed:
        for word, base in _key_words(sentence).items():
            limits = word.endswith("만") and base == word
            there = base in new or not limits and (SAME_QUALIFIER.get(base, base) in new or base not in SAME_QUALIFIER and not QUALIFIER.fullmatch(base) and sound(base) in sounds)
            partner = re.search(rf"([가-힣]+[와과])\s{word}", sentence) if word in ("함께", "같이") else None          # "짝과 함께"는 "짝과"로 줄여도 뜻이 같다
            there = there or bool(partner and partner[1] in new)
            if not there and word not in reasoned and not (len(word) > 2 and word in close):          # "두가지로"와 "두 가지로"는 같은 말이다
                lost.append(word)
    return list(dict.fromkeys(lost))


def _near(after: str) -> str:
    """"내가 빼 둔 나사를 받아 놓았음"에서 교사가 한 일은 "빼 둔"까지다."""
    words = after.split()[:NEAR_WORDS]
    ends = [index for index, word in enumerate(words) if "가" <= word[-1] <= "힣" and (ord(word[-1]) - 0xAC00) % 28 == 4]          # ㄴ 받침: 꾸미는 말의 끝
    return " ".join(words[:ends[0] + 1] if ends else words)


def teacher_deeds(new: str, memo: str) -> list[str]:
    """메모에는 교사가 했다는 일이 교사라는 말 없이 고친 글에 있는 것. 낱말이 여럿 겹칠 때만 본다."""
    found, own = [], {sound(TAIL.sub("", word)) for line in re.split(r"[.\n]", memo) if not TEACHER_DID.search(line) for word in WORD.findall(line)}
    for sentence in re.split(r"(?<=\.)\s", new):
        written = {sound(TAIL.sub("", word)) for word in WORD.findall(sentence)}
        for match in TEACHER_DID.finditer(memo) if not TEACHER_SAID.search(sentence) else ():
            deed = _near(match["after"]) if match["after"] else match["before"]
            words = {sound(TAIL.sub("", word)) for word in WORD.findall(deed) if len(word) > 1 and not COMMON.fullmatch(word)}
            shared = words & written - own          # 학생이 한 일로도 적힌 낱말은 뺀다
            acted = sound(TAIL.sub("", deed.split()[-1])) in written or sound(deed.split()[-1]) in written          # 물건 이름만 겹친 것은 그 일을 했다는 말이 아니다
            if acted and (len(shared) >= DID_WORDS or len(shared) >= 2 and len(shared) * 3 >= len(words) * 2):
                found.append(deed.strip())
    return list(dict.fromkeys(found))


def stiff_words(old: str, new: str, request: str) -> list[str]:
    """딱딱한 말. 다듬어 달라고 하지 않았으면 교사가 쓴 말은 두고 새로 쓴 것만 본다."""
    return list(dict.fromkeys(match[0].strip() for match in STIFF.finditer(new) if POLISH.search(request) or match[0] not in old))


def needless_asks(checks: list[str], removed: list[str], new: str, request: str) -> list[str]:
    """뺀 대목만 묻는 물음. 답이 없어도 글이 되므로 묻지 않는다."""
    if WANTS_ASKED.search(request):
        return []
    kept, gone = {sound(word) for word in WORD.findall(new)}, {sound(word) for word in WORD.findall(" ".join(removed))} - {sound(word) for word in WORD.findall(new)}
    found = []
    for item in checks:
        words = {sound(TAIL.sub("", word)) for word in WORD.findall(ASKING.sub("", item)) if len(word) > 1 and not COMMON.fullmatch(word)}
        if len(words & gone) >= 2 and len(words & gone) > len(words & kept):
            found.append(item)
    return found
