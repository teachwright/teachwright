"""서답형에서 자료의 수를 옮기거나 견주기만 한 답이 점수를 받는지 본다. 표준 라이브러리만 쓴다.

자료의 두 수를 빼면 나오는 "몇 개를 잃었다"가 만점이고, 자료의 수를 옮긴 답이 부분 점수를 받은 채점표가 있었다 (r76 문항 1, 2026-12-22 사용자 결정: 확실한 잘못).
글의 뜻은 모르므로, 답이나 채점 칸의 수가 모두 자료의 수이거나 두 수의 차이고 까닭이나 원리를 말하는 말이 없을 때만 알린다.
자료 읽기나 셈이 배우는 내용인 문항은 성취기준의 원문을 옮겨 적으면 본다고 친다.
"""

from __future__ import annotations

import re
from itertools import chain
from pathlib import Path

from fill_exam_rubric import PARTICLE, _asked, _tight

NUMBER = re.compile(r"(?<![\d.\[(A-Za-z_^])\d+(?:\.\d+)?(?![\d.A-Z]|\s?(?:가지|점|번째|번|단계|문장|줄|\)))")
NO_REASON = re.compile(r"(?:까닭|근거|이유|과정|풀이|원리|기준)[^,.]*?(?:없이|없음|않[가-힣]*|빠[가-힣]*|틀리[가-힣]*|틀림)")
# 까닭, 원리, 판단을 함께 말하는 칸. 견주기로 이끌어 낸 판단("…보다 많아 …라고 씀")도 여기에 든다
REASONED = re.compile(r"까닭|이유|근거|기준|때문|므로|이라서|는데|[가-힣](?:아서|어서|여서|해서)|들어|원리|뜻|정의|성질|관계|관련|정[한함해하]|순서|배치|고르|골라|골랐|(?:같아|달라|많아|적어|작아)\s|설명|예상|예측|수록|보다\s?[가-힣]+[아어여]\s"
                      r"|과정|풀이|식[을으]|계산|화학식|이온식|기호|모형|고치|고쳐|바꾸|바꾼|계획")
WORKED = re.compile(r"풀이|계산|(?<![가-힣])(?:방정|부등|관계)?식[을으]\s?(?:세우|쓰|구|이용)")      # 셈을 배우는 문항. 수가 자료의 수와 우연히 같을 수 있다
MATH = re.compile(r"\{\{[^}]*(?:=|(?<![A-Za-z])[a-z](?![A-Za-z])|\d\s*[/*×÷+-]\s*\d)")             # 화학식만 든 {{Mg^{2+}}}는 셈이 아니다
COUNTS = {"한": "1", "두": "2", "세": "3", "네": "4", "다섯": "5", "여섯": "6"}
COUNTED = re.compile(rf"(?<![가-힣])({'|'.join(COUNTS)})\s?(?=(?:개|명|마리|배|칸|장|그루|송이|권)(?!월))")
# 까닭을 말하지 않는 "근거로", "설명함". 자료를 보고 썼다는 말일 뿐이다
SAID = re.compile(r"(?:자료|표|그림|그래프|(?<![가-힣])수)[가-힣]*\s(?:[가-힣]+\s){0,3}?(?:근거|기준)로|(?<=[을를])\s?(?:[가-힣]+게\s)?설명함\s*\.?$")
# 견주기로 이끌어 낸 판단을 함께 요구하는 칸. "…만 씀"은 하나만 쓴 칸이라 뺀다
JUDGED = re.compile(r"옳(?:지\s?않)?다고|다른\s[가-힣]+(?:이?라고|이?라는)|전하를\s?(?:띠고|띤다고|쓰고)|중성이라고")
LACKS = re.compile(r"만\s?(?:쓰|씀|썼|밝)|없|않(?!다고)|빠")
YEAR = re.compile(r"\d{3,4}\s?년")                                             # 시나 사료의 연도는 견줄 값이 아니다
COMPARED = re.compile(r"(?:잃|얻|같|다르|다름|많|적|크|큼|작|길|긺|짧|늘|줄)[가-힣]*\s?(?:고|음을|함을)?\s?(?:씀|씀\.|밝힘|견줌|비교함|적음)?$")
PLAIN = re.compile(r"잃|얻|내놓|빠져|이동|보다|같|다르|다름|많|적|크|큰|작|길|긴|짧|늘|줄|차이|때문|되|된|이다|있|없|에서|더|가장|각각|모두|개수|하나|둘|만큼")
READS = re.compile(r"세부\s?정보|해석|읽|측정|비교|분석|계산|구할|구하|그래프|관찰")
CODE = re.compile(r"\[\d+[가-힣A-Za-z]+\d+-\d+\]")
QUOTE = re.compile(r"[‘'\"“]([^’'\"”]{6,})[’'\"”]")
QUOTE_MIN = 6
PAIR = re.compile(r"[‘'\"“]([^’'\"”]+)[’'\"”]")                       # 짧은 따옴표도 짝을 지어야 다음 따옴표와 엇갈리지 않는다
HERE = Path(__file__).resolve().parent.parent
FOLDERS = (HERE / "references" / "curriculum" / "2022", HERE / "curriculum" / "2022")
READING_SHAPE = "\"없음: [성취기준 코드] '성취기준 원문에서 자료를 읽거나 재거나 셈한다고 한 말'\""
FIX = ("그 값이 그렇게 된 까닭이나 원리를 문두가 함께 묻고 만점 칸에 넣거나, 판단을 묻는 요소와 한 요소로 합침. 값만 쓴 답은 0점으로 둠. "
       f"자료 읽기나 셈이 성취기준이면 trials의 이 요소에 \"자료만\": {READING_SHAPE}로 적음")


def _texts(value: object) -> list[str]:
    if isinstance(value, dict):
        return list(chain.from_iterable(map(_texts, value.values())))
    if isinstance(value, (list, tuple)):
        return list(chain.from_iterable(map(_texts, value)))
    return [str(value)] if isinstance(value, (str, int, float)) and not isinstance(value, bool) else []


def _data(item: dict) -> str:
    """문두와 자료의 글. 배점과 유형은 뺀다."""
    return "\n".join(chain.from_iterable(_texts(value) for name, value in item.items() if name not in ("type", "points")))


def _numbers(text: str) -> list[float]:
    return [float(number) for number in NUMBER.findall(COUNTED.sub(lambda found: COUNTS[found[1]], text))]


def _reachable(item: dict) -> set[float]:
    """자료에 적힌 수와 두 수의 차."""
    given = set(_numbers(_data(item)))
    return given | {round(abs(one - other), 6) for one in given for other in given}


def solvable(item: dict) -> set[float]:
    """견준 말에 나올 수 있는 수. 수를 먼저 구하게 한 문항은 두 수의 합도 넣는다(얻은 것을 더한 값)."""
    given = set(_numbers(_data(item))) if SOLVED.search(_data(item)) else set()
    return _reachable(item) | {round(one + other, 6) for one in given for other in given}


def _only_numbers(text: str, item: dict) -> bool:
    found = _numbers(text)
    return bool(found) and set(found) <= _reachable(item)


def _adds_nothing(answer: str, item: dict) -> bool:
    """답의 낱말이 모두 자료와 문두의 말이거나 견주는 말인가."""
    source = _tight(_data(item))
    words = [PARTICLE.sub("", re.sub(r"보다$", "", word)) for word in re.findall(r"[가-힣]{2,}", answer)]
    return all(word[:2] in source or PLAIN.match(word) for word in words)


def is_worked(item: dict) -> bool:
    return WORKED.search(_asked(item)) is not None or MATH.search(_data(item)) is not None


def copied_answer(answer: str, item: dict, is_reason: bool = False) -> bool:
    """자료의 수를 옮기거나 견주기만 한 답인가. 까닭만 쓴 답은 "때문이다"로 끝나므로 그 말을 빼고 본다."""
    told = re.sub(r"때문[가-힣]*", "", answer) if is_reason else answer
    return _only_numbers(told, item) and not REASONED.search(told) and _adds_nothing(told, item)


CELL_SAID = re.compile(r"쓰|썼|쓴|씀|밝|적|맞|바르|옳게|제시|비교|견주|구하|구함|나타|수를|수가|수와|수의|이동|개수|근거|처음|그대로|이고|까지|이라|라고|임을|또는|(?:것|점)[을과이은도]?$")


def _from_data(cell: str, item: dict) -> bool:
    """칸의 말이 자료와 문두에 다 있는가. 자료에 없는 말(이름, 원리, 주장)이 있으면 자료만으로 채워지지 않는다."""
    return _adds_nothing(" ".join(word for word in re.findall(r"[가-힣]{2,}", cell) if not CELL_SAID.match(word)), item)


# "더 크다고 썼으나 종류를 쓰지 않음"에서 쓴 말만 떼어 낸다. "같다"는 원리일 수 있어 뺀다. "작용", "적용"은 견주는 말이 아니다
HELD = re.compile(r"^(.{0,200}?(?:잃|얻|많|적(?![용응절극합])|크|큼|작(?![용동성업전])|길|긺|짧|늘|줄|그대로|(?:변하|달라지|바뀌)지\s?않)[가-힣]{0,8}?)"
                  r"(?:[다라]고는?만?|다는\s(?:것|점|사실)(?:[은을]|만|까지)?|(?<=[음큼긺임])[을은]?만?)\s(?:[가-힣]+게\s)?"
                  r"(?:(?:썼|밝혔|적었|설명했|서술했|비교했|답했|제시했|언급했|하였|했)[가-힣]*(?:나|지만)[,\s]"
                  r"|(?:쓰|밝히|적)고\s(?=[^,.]*(?:지\s?(?:않|못)(?!는다고|다고|았다고)|빠(?:뜨|짐|지거)|없(?:음|거나|이)))|(?<=만\s)씀\s*\.?$)")
OR = re.compile(r"(?:(?<=씀)|(?<=[않없]음)|(?<=틀림)|(?<=밝힘)|(?<=빠짐)|(?<=부족함)|(?<=다\.))[,.]?\s*또는\s")     # 서술이 끝난 말 뒤에서만 가른다
SIGN = re.compile(r"\([+\-−–]\)")
LABELED = re.compile(r"[:：]\s*[+\-−–]?\s?\d")
CHANGED = re.compile(r"잃|얻[었으고]|늘[었어]|줄[었어]|빠져|더해")
NOT_COMPARED = re.compile(r"작[용동]|적[용응]")
CONCLUDED = re.compile(r"않았?으나\s(?!.*(?:잘못|틀리|만\s?씀|(?:수|값|양)[를을]\s(?:[가-힣]+게\s)?씀)).*씀")          # 빠진 것이 있어도 맞는 결론까지 쓴 칸
# 고른 답에 자료의 값이 같다거나 크다는 말만 붙인 칸. 고르는 일도 값을 견준 것뿐이다 (r80 문항 1의 서답형 1)
MEASURE = r"(?:[가-힣]+\s)?[가-힣]*(?:수|값|양|길이|무게|부피|질량|온도|높이|넓이|속력|시간)"
PICKED = re.compile(rf"(?:고르|골라|골랐|고름|라고\s쓰고|[을를]\s쓰고)[^.]{{0,60}}?({MEASURE})(?:만[을]?\s?(?:근거|까닭|이유)|[가이]\s?(?:같|다르|크|많|적|작|길|짧)[가-힣]*\s?(?:것|점|사실|음)?만"
                    r"|[가이]\s(?:[가-힣]+(?:\s수|의\s수)?보다\s)?(?:서로\s|더\s|\d+[가-힣]*로\s)?(?:같|다르|크|많|적|작|길|짧)[가-힣]*\s?(?:까닭을\s|것을\s|점을\s)?(?:썼|들었|밝혔|적었|설명했|서술했)으?나)")
# 원리나 관계를 쓴 칸과, 빈칸을 채워 얻은 값을 견준 칸은 자료를 옮긴 것이 아니다
STATED = re.compile(r"관계|원리|법칙|성질|기준|뜻|식을|달려|정[하해한함]|므로|따라")
UNSAID = re.compile(r"(?:관계|원리|법칙|성질|기준|뜻)[^,]{0,10}(?:않|없이|없|빠)[가-힣]*")
BLANK = r"[^\n,.]{0,6}(?:[㉠-㉻ⓐ-ⓩ]|\(\s*\)|\?|□)"
# 앞 물음에서 구한 수는 뒤 물음에서 자료의 값과 같다 (r83 문항 1의 서답형 3). 값이나 양은 여러 단계로 셈한 것일 수 있어 뺀다
# "두 수를 각각 구하여 쓰고, 그 까닭을 …"처럼 한 문장이 이어 물을 때도 같다 (r85 문항 1의 서답형 2)
SOLVED = re.compile(r"\(\d+\)[^\n]*?수[를을]\s(?:[가-힣]+\s)?구하|[^\n.]*?수[를을]\s(?:[가-힣]+\s){0,2}구하(?:고|여)")
# 인정 범위에서 만점을 준 본보기 답. 표에서 0점인 답을 표 아래에서 되살린 채점표가 있었다 (r83 문항 1)
SCORED = re.compile(r"만점|(?<![\d.])[1-9]\d*(?:\.\d+)?\s?점")                       # "…도 인정한다"만으로는 답 전체인지 한 부분의 다른 말인지 모른다
ACCEPTS = re.compile(r"인정|것으로 본다|감점하지 않")
# 점수를 주지 않는다는 말. "아니다"는 답의 말일 수도 있어 따옴표 밖에서만 찾는다
REFUSES = re.compile(r"인정(?:하지 않|할 수 없|\s?범위에 들지 않)|(?<!감점)(?:주|보|받|하)지\s?(?:않는|않음|못)|(?:받을|줄) 수 없|(?:만점|정답)이 아니|제외|(?<![\d.])0\s?점|대신")
TOGETHER = re.compile(r"함께|이어|덧붙")
CLAUSE = re.compile(r"[은는인]데\s")                                             # "…가 같아 중성인데"는 판단을 이어 쓴 답이다
JOINS = re.compile(r"이?므로|이?라서|달라서?(?=[\s,])|이?니까|(?:이?기\s)?때문[가-힣]*")
TAIL = re.compile(r"\s?(?:것)?이다\.?$")
SAME = re.compile(r"같|다르|다른|다름|많|적[다어은고]|크다|큰|커서|작[다은아]|그대로")
STAYS = re.compile(r"(?:변하|달라지|바뀌)지\s?않[가-힣]*")
LONE = re.compile(r"(?<![가-힣])[가-힣](?:처럼|보다|[의이가은는을를도와과])(?![가-힣])")                  # "홈의"처럼 한 글자 이름에 조사가 붙은 말
GENERAL = re.compile(r"[면야]\s|수록|려면")                                         # "수가 다르면 다른 종류이다"는 원리이다
ASKING = re.compile(r"\s*(?:\(\d+\)|<물음>)")


def _given_list(item: dict) -> list[float]:
    """자료에 바로 적힌 값. 같은 값도 따로 센다. "2개를 잃는다"처럼 바뀐 양만 말한 문장과 연도는 견줄 값을 주지 않는다."""
    lines = re.split(r"\n|(?<=다)\.\s", YEAR.sub("", _data(item)))
    return list(chain.from_iterable(_numbers(line) for line in lines if LABELED.search(line) or not CHANGED.search(line)))


def _given_values(item: dict) -> set[float]:
    return set(_given_list(item))


def values_told(item: dict) -> int:
    """자료에 적힌 값과 앞에서 구한 값의 수. 같은 값도 따로 센다."""
    return len(_given_list(item)) + len(SOLVED.findall(_data(item)))


def comparable(item: dict) -> int:
    """견줄 수 있는 값의 수. 앞 물음에서 구한 값도 센다."""
    return len(_given_values(item)) + len(SOLVED.findall(_data(item)))


def _given_words(item: dict) -> str:
    """자료가 준 말. 묻는 말에만 나온 낱말은 이끌어 내야 할 판단일 수 있어 뺀다."""
    box = [line for name, value in item.items() if name not in ("type", "points", "stem") for text in _texts(value) for line in text.split("\n") if not ASKING.match(line)]
    stem = [line for line in re.split(r"(?<=[다오])\.\s", str(item.get("stem", ""))) if _numbers(line)]
    return _tight("\n".join(box + stem + SOLVED.findall(_data(item))))


def _signs(text: str) -> set[str]:
    return {re.sub(r"[−–]", "-", sign) for sign in SIGN.findall(text)}


def _held_is_copied(cell: str, item: dict) -> bool:
    """빠진 것을 뺀 나머지, 곧 점수를 받는 말이 자료의 두 값을 견준 말뿐인가."""
    held = HELD.search(cell.replace("\n", " "))
    if held is None or REASONED.search(held[1]) or CONCLUDED.search(cell, held.end()) or comparable(item) < 2:
        return False
    if not _signs(held[1]) <= _signs(_data(item)) or not set(_numbers(held[1])) <= _reachable(item):
        return False
    source = _given_words(item)
    words = [PARTICLE.sub("", re.sub(r"보다$", "", word)) for word in re.findall(r"[가-힣]{2,}", STAYS.sub("", held[1])) if not CELL_SAID.match(word)]
    return all(word[:2] in source or (PLAIN.match(word) and not NOT_COMPARED.match(word)) for word in words)


def copied_cell(cell: str, item: dict) -> bool:
    """채점 칸이 요구하는 것이 자료의 수를 옮기거나 견준 말뿐인가. "또는"으로 이은 칸은 하나씩 본다."""
    return _picked_by_value(cell, item) or any(_held_is_copied(part, item) or _copied_part(part, item) for part in OR.split(cell))


def _picked_by_value(cell: str, item: dict) -> bool:
    """맞는 것을 고르고 자료의 값만 까닭으로 댄 칸인가. 그 값의 이름이 자료에 있을 때만 본다."""
    told = cell.replace("\n", " ")
    picked = PICKED.search(told)
    if picked is None or len(_given_values(item)) < 2 or STATED.search(UNSAID.sub("", re.split(r"또는|\.\s", told[:picked.end()])[-1])):
        return False
    words = picked[1].split()
    name = re.sub(r"의$", "", words[-2]) if words[-1] in ("수", "값", "양") and len(words) > 1 else re.sub(r"(?<=[가-힣]{2})(?:수|값)$", "", words[-1])
    return name in _given_words(item) and not re.search(re.escape(name) + BLANK, _data(item))


def _copied_part(cell: str, item: dict) -> bool:
    told = SAID.sub("", NO_REASON.sub("", cell)).strip(" ,.")
    if REASONED.search(told) or (JUDGED.search(cell) and not LACKS.search(cell)):
        return False
    if not LACKS.search(cell) and not _from_data(told, item):
        return False
    return _only_numbers(told, item) or (not _numbers(told) and len(_numbers(YEAR.sub("", _data(item)))) > 1 and COMPARED.search(told) is not None)


def cell_faults(levels: list[tuple[float, str]], item: dict) -> list[str]:
    return [f'{points:g}점 칸 "{text}"은 자료의 수를 옮기거나 견주기만 해도 채워짐. {FIX}' for points, text in levels if points > 0 and copied_cell(text, item)]


def accepted_copies(around: str, item: dict) -> list[str]:
    """표 밖의 글이 점수를 준 본보기 답 가운데 자료를 견준 말뿐인 것."""
    if values_told(item) < 2:
        return []
    return list(chain.from_iterable(_copies_in(line, item) for line in _sentences(around)))


def _sentences(around: str) -> list[str]:
    """따옴표 안의 마침표에서는 문장을 가르지 않는다."""
    joined = PAIR.sub(lambda found: re.sub(r"\.\s", ".\x01", found[0]), around)
    return [line.replace("\x01", " ") for line in re.split(r"(?<=\.)\s|\n", joined)]


def _copies_in(line: str, item: dict) -> list[str]:
    quotes, told = [quote for quote in PAIR.findall(line) if len(quote) >= QUOTE_MIN], PAIR.sub(" ", line)
    has_principle = any(STATED.search(JOINS.sub(" ", quote)) or GENERAL.search(quote) for quote in quotes)
    if REFUSES.search(told) or (has_principle and TOGETHER.search(told)):
        return []
    return [quote for quote in quotes
            if (SCORED.search(told) or (ACCEPTS.search(told) and (JOINS.search(quote) or (SOLVED.search(_data(item)) and len(_numbers(quote)) > 1)))) and not CLAUSE.search(quote) and _is_copied_quote(quote, item)]


def _is_copied_quote(quote: str, item: dict) -> bool:
    if GENERAL.search(quote) or SIGN.search(quote) or not re.search(r"다\.?$", quote.strip()):
        return False
    if not JOINS.search(quote) and not _numbers(quote):
        return False                                    # "서로 다른 종류이다"처럼 결론만 옮긴 말
    told = LONE.sub(lambda found: found[0][0], JOINS.sub(" ", TAIL.sub("", re.sub(r"달라서?(?=[\s,])", "다르므로", quote.strip()))))
    return (SAME.search(told) is not None and not STATED.search(told)
            and set(_numbers(told)) <= solvable(item) and _adds_nothing(re.sub(r"서로|다른|않[가-힣]*", " ", told), item))


def _standard(code: str) -> str:
    """성취기준의 원문. 자료 폴더가 없으면 빈 글."""
    folder = next((path for path in FOLDERS if path.is_dir()), None)
    lines = chain.from_iterable(path.read_text(encoding="utf-8").splitlines() for path in sorted(folder.rglob("*.md"))) if folder else ()
    return " ".join(line for line in lines if line.lstrip().startswith("|") and code in line)


def reading_fault(reason: str, used: frozenset[str] = frozenset()) -> str:
    """자료 읽기가 성취기준이라는 말에, 정말 그렇다고 볼 원문이 있는가. used는 이 시험지에 적은 성취기준 코드다."""
    code, quote = CODE.search(reason), QUOTE.search(reason)
    if code is None or quote is None or not READS.search(quote[1]):
        return f"자료를 옮겨 적은 답은 어느 문항에나 있음. 답을 써서 매겨 봄. 자료 읽기나 셈이 성취기준일 때만 {READING_SHAPE}로 적음"
    if any(path.is_dir() for path in FOLDERS) and _tight(quote[1]) not in _tight(_standard(code.group())):
        return f"{code.group()}의 원문에 '{quote[1]}'이라는 말이 없음. 원문을 그대로 옮기거나, 답을 써서 매겨 봄"
    if used and code.group() not in used:
        return f"{code.group()}은 이 시험지에 적은 성취기준이 아님. 이 문항의 성취기준에서 옮기거나, 답을 써서 매겨 봄"
    return ""
