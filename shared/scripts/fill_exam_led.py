"""서답형에서 맞는 답에 자료의 값이 많다거나 이름표가 같다는 말만 붙인 답이 점수를 받는지 본다. 표준 라이브러리만 쓴다.

"(-)전하라고 쓰고 전자 수가 더 많기 때문이라고 씀"이 만점이고, 자료에 1족이라고 적힌 원소를 두고 "같은 족이기 때문"이라고만 써도 부분 점수를 주는 채점표가 있었다 (r85 문항 1).
"""

from __future__ import annotations

import re
from collections import Counter

from fill_exam_copied import (CELL_SAID, GENERAL, LACKS, NOT_COMPARED, OR, PLAIN, READING_SHAPE, SIGN, STATED, UNSAID, _data, _given_words, _numbers, _signs,
                              copied_cell, solvable, values_told)
from fill_exam_rubric import PARTICLE, _tight

# "…라고 쓰고, 수가 …보다 많기 때문이라고 씀"에서 답과 까닭을 가른다
LED = re.compile(r"(?:[라다]고\s(?:쓰|답하|판단하|예상하)|[을를]\s(?:쓰|고르|골라\s쓰)|고르)고,?\s(?P<why>.+)$")
WHY = re.compile(r"(?:이?기\s)?때문[가-힣]*|이?므로|이?라서|이유[로를]?|까닭[으로을]*|근거[로를]?")
MORE = re.compile(r"보다\s(?:\d+[가-힣]*\s|더\s)*(?:많|적(?![용응])|크|큼|작(?![용동성])|길|긺|짧|높|낮|무겁|가볍|빠르|느리)|[가이]\s(?:서로\s|\d+[가-힣]*로\s)*(?:같|다르|다름|달라)"
                  r"|[가이]\s더\s(?:많|적(?![용응])|크|큼|작(?![용동성])|길|짧|높|낮)")
MORE_WORD = re.compile(r"높|낮|무겁|가볍|빠르|느리")
# "수가 더 많아서 오른쪽이라고 씀"처럼 까닭을 앞에 쓴 칸
LED_BACK = re.compile(r"^(?P<why>.*?(?:많|적|크|커|작|길|짧|높|낮)[가-힣]{0,2}(?:므로|아서?|어서?|서))\s[^.]*?[라다]고\s(?:씀|답함|판단함)\s*\.?$")
# "…많다고 썼으나, …를 쓰지 않음", "수를 구하였으나 …와 관련짓지 않음"에서 쓴 말만 본다 (r86 문항 1의 서답형 3)
WROTE_ONLY = re.compile(r"(?:썼|밝혔|적었|들었|설명했|답했|했|하였)으?(?:나|지만)[,\s]")
# "값"은 여러 단계로 셈한 것(인구 밀도, 비율)일 수 있어 뺀다. "10개를 썼으나"는 앞에서 "썼"을 떼었으므로 "를"로 끝난다
COUNTED = re.compile(r"(?:수[를을]?\s(?:[가-힣]+\s){0,2}|\d+[가-힣]*[를을]?\s(?:(?:모두|각각|맞게|옳게|바르게)\s){0,2})(?:구|비교|견주)[가-힣]*$|\d+개[를을]$"
                     r"|수만\s(?:[가-힣]+게\s)?(?:구|비교|견|씀)")
UNTIED = re.compile(r"관련|관계|잇|이어|연결|원리|까닭|기준")
LEFT_OUT = re.compile(r"없|않(?!다고)|빠")
NOUN = re.compile(r"([가-힣]{2,}?)[이가을를]\s")
# "3주기 1족"처럼 수 뒤에 붙은 이름표. 둘 넘는 대상에 같은 값이 있으면 "같은 족"은 자료를 옮긴 말이다.
# 이름표 뒤에는 조사나 끝만 온다. "3종류", "2군데", "3반복"은 이름표가 아니고 "같은 반응", "같은 군락"은 이름표를 견준 말이 아니다
END = r"(?=$|[^가-힣]|(?:이[다며고라어기지]?|임|인|의|에|으로|로|을|를|과|와|은|는|도|만|끼리)(?![가-힣]*(?:류|응|복))|이[가-힣]|에[가-힣]|임[가-힣])"
LABEL = re.compile(r"(?<![\d.])(\d+)(족|주기|학년|반|모둠|등급|단계|호선|종|류|군)" + END)
TOLD_UNTIL = re.compile(r"(?:[다라]고|음을|임을|[을를])?\s?(?:썼|밝혔|적었|들었|설명했|답했)[가-힣]*(?:나|지만)")
EXPLAINS = re.compile(r"비슷|닮|성질|특징|끼리|원리|관계|법칙|뜻|기준으로|(?:반응|관찰|실험)[가-힣]*\s결과|다는\s결과")
DENIED = re.compile(r"^[^,]{0,12}(?:아닌|아니|지\s?않|없)")
EVERY = re.compile(r"마다\s|(?:많아|적어|작아|커서?|같아|달라)\s")          # 원리로 말했거나, 견주어 이끌어 낸 판단까지 쓴 칸
# 이름표를 견줄 때 곁들이는 말. 이 밖에 자료에 없는 말(또래, 껍질의 수)까지 쓴 칸은 자료만 옮긴 것이 아니다
BESIDE = re.compile(r"세로줄|가로줄|위치|자리|주기율표|원소|사실|판단|예상|예측|이유|까닭|결과|활발|격렬|반응|족|주기|학년|모둠|등급|단계|놓[이여인]|들[어었]|때문|이기"
                    r"|있[음다는어]|함께|가운데|이?므로|이지만|달라|이라|옮겨|동일|일치")
# 인정 범위의 "무게를 추의 수와 구슬의 수로 비교해도 인정한다"는 수만 견준 답에 점수를 준다 (r87 문항 1의 서답형 2)
# "분수와 소수", "홀수와 짝수"는 센 수가 아니다. "추와 구슬의 수로", "개수로"도 본다
COUNT = r"(?<![분소정홀짝배])수"
SWAPPED = re.compile(rf"(?:[을를]|대신)\s[^.,]*?(?:{COUNT}[와과]\s[^.,]*?{COUNT}|[와과]\s[^.,]*?의\s(?:개)?수)로\s?(?:만\s)?(?:바꾸어\s|바꿔\s)?(?:비교|견주|견준|설명|나타|쓴|써)")
# 바꾸어 쓴 말 뒤에 원리나 까닭까지 쓰게 한 문장. 그 앞에서 이미 "3점", "인정"이라고 했으면 수만 견준 답에 점수를 준 것이다
REASONED_TOO = re.compile(r"[^점정]*?(?:원리|까닭|이유|뜻|의미|성질|관계)[을를]?\s(?:[가-힣]+\s)?(?:쓰|쓴|적|들|든|설명|말하|말한)|[가-힣\s]{0,12}?(?:오답|틀린)")
MOVED = re.compile(r"\d+[가-힣]*\s(?:더\s)?(?:잃|얻|얹|덜|빼|떼|떨어|더하|더해)|\d+[가-힣]*[가이]\s떨어져")
# 바뀐 수만 적힌 자료에서도 어느 쪽이 많은지는 바로 나온다 (r87 문항 1의 이온 서답형). 양(전하의 양)을 견준 말은 보지 않는다
TWO_COUNTS = re.compile(r"수[와과]\s[^,.]*?수(?:의\s(?:많고\s적음|크기|크고\s작음))?[을를]\s(?:[가-힣]+게\s)?(?:비교|견주|견준|견줌)|수[가는]\s[^,.]*?수보다\s[^,.]*?(?:많|적)"
                        r"|[가이]\s[가-힣]+보다\s(?:\d+[가-힣]*\s|더\s)*(?:많|적)")
AMOUNT = re.compile(r"의\s양[가-힣]*|크기|전체로")
# 두 수를 견준 말 말고 원리(입자의 전하, 한 개의 무게가 같음)도 쓴 칸은 자료만 옮긴 것이 아니다
TOLD_WHY = re.compile(r"전하|중성|상쇄|(?:무게|질량|크기|세기)[가이]\s(?:모두\s|서로\s)?같|관련|이어|잇")
# "이온이 되면 양성자가 더 많다"의 "되면"은 바뀐 뒤를 말할 뿐 원리가 아니다 (r88 문항 1의 서답형 3)
AFTER = re.compile(r"[이가]\s(?:되면|된\s뒤에?면)\s")
NO_ANSWER = re.compile(r"(?:종류|답|판단|쪽|대상|것|이름|기호)[을를]?\s(?:쓰|고르|밝히|적|답하)지\s?않")
# "양을 수로 바꾸어 '추의 수가 구슬의 수보다 많다'고 설명한 답도 인정"처럼 견준 말을 따옴표로 든 것 (r88 문항 1의 서답형 2)
QUOTED = re.compile(r"[\'\"‘“]([^\'\"’”]{6,})[\'\"’”]")
# 실험 결과를 말로 옮긴 답. 나뉘었다는 말은 "두 물질이 나왔다"를 달리 쓴 것이다 (r88 문항 1의 서답형 1)
RESULT_WORD = re.compile(r"분해|분리|나뉘|나누|나눠|쪼개|갈라|생기|생겼|생긴|나오|나왔|나온|변하|변했|바뀌|이루|되어|되었|아니|않|옳|사실|결과|실험|관찰")
# 문두는 뜻을 밝히라고 했는데 뜻은 다른 채점 요소에 두고, 자료의 말을 근거로 판단만 하면 채워지는 칸 (r88 문항 1의 서답형 1).
# "실험 결과를 근거로 구분하시오"처럼 뜻을 묻지 않은 문항과 "두 인물의 관계를 설명하시오"처럼 관계가 답인 문항은 보지 않는다
ASKS_PRINCIPLE = re.compile(r"(?:뜻|원리|관계|기준)[을를]\s(?:[가-힣]+\s){0,2}(?:밝혀|밝히[며고]|들어|써서|이용|바탕|관련)")
# "화합물이라고 썼으나"는 고른 답만 쓴 것이고, "두 가지 원소로 이루어졌음"은 화합물의 뜻을 쓴 것이다
ONLY_ANSWER = re.compile(r"^\s*(?:[가-힣A-Za-z㉠-㉻ⓐ-ⓩ()]+[은는이가]\s)?[가-힣]+(?<!아니)(?<!다)(?:이라고|라고|임을)\s*$")
MADE_OF = re.compile(r"(?:원소|성분|원자|입자)(?:들)?(?:로|으로)\s(?:이루|구성|되어)")
# 따옴표로 든 말 뒤에 원리나 까닭까지 쓰게 한 문장
MORE_TOO = re.compile(r"[^점정]*?(?:원리|까닭|이유|뜻|의미|성질|관계)[을를]\s(?:[가-힣]+\s)?(?:더하|더한|덧붙|갖추)")
JUDGED_BY = re.compile(r"^(?P<why>[^,]+?음)을\s(?:근거|까닭|이유)로\s[^,]*?(?:판단|답|분류|고르|고름|씀|설명)[가-힣]*\s*\.?$")
KIND = re.compile(r"종류|가지|한$|두$|로만$")
NO_PRINCIPLE = re.compile(r"(?:뜻|원리|관계|기준|성질|정의)[은는을를이가도]?\s(?:[가-힣]+\s)?(?:쓰|밝히|들|적|설명하|말하|제시하)지\s?않|(?:어떤|무엇)[^,]{0,14}인지[는를도]?\s(?:쓰|밝히|적|설명하)지\s?않")
GRANTS = re.compile(r"인정|것으로 (?:본다|한다)|감점하지 않|만점|정답|(?:같은|\d+)\s?점")
TIED = re.compile(r"함께|이어|잇|밝히|밝혔|밝힌|관련|드러나|인정하지|않[는음]|못|아니|(?<!\d)0\s?점")
ONLY = re.compile(r"만\s?(?:을\s|으로\s)?(?:쓰|씀|써|들|까닭|근거|옮)")          # "…라는 점만 쓰고"는 이름표뿐이라고 칸이 스스로 말한 것이다
MISSED = re.compile(r",?[^,]*(?:지\s?(?:않|못)|없이|없음|빠)[^,]*")
FIX = ("자료를 견주면 나오는 말이라 0점으로 둠. 점수를 주려면 자료에 없는 원리나 성질까지 쓴 답의 칸으로 고치고, 문두가 그것을 묻게 함. "
       f"자료 읽기나 셈이 성취기준이면 trials의 이 요소에 \"자료만\": {READING_SHAPE}로 적음")


def _leaves(told: str, item: dict) -> bool:
    """남은 낱말이 모두 자료가 준 말이거나 견주는 말인가."""
    source = _given_words(item)
    words = [PARTICLE.sub("", re.sub(r"보다$", "", word)) for word in re.findall(r"[가-힣]{2,}", told) if not CELL_SAID.match(word)]
    return all(len(word) < 2 or word[:2] in source or MORE_WORD.match(word) or (PLAIN.match(word) and not NOT_COMPARED.match(word)) for word in words)


def _concludes_more(told: str, item: dict) -> bool:
    """까닭 뒤의 맺는말이 자료와 문두에 없는 것("자연 증가가 크다", "평형을 이룬다")을 말하는가."""
    source = _tight(_data(item))
    return any(noun[:2] not in source and not PLAIN.match(noun) for noun in NOUN.findall(told))


def _only_counted(wrote: str, missing: list[str], item: dict) -> bool:
    """맞는 답에 수를 구하거나 견준 것만 붙이고 원리와 잇지 않은 칸인가. 셈만 묻는 칸은 빠진 것이 원리가 아니므로 보지 않는다."""
    counted = COUNTED.search(wrote.strip())
    if counted is None or STATED.search(wrote) or GENERAL.search(wrote) or not _signs(wrote) <= _signs(_data(item)):
        return False
    if not all(_leaves(before, item) for before in re.split(r"고,?\s", wrote)[:-1]):
        return False                                    # 수를 구하기 앞에 "두 입자의 전하를 밝히고"처럼 자료에 없는 것도 쓴 칸
    return "만" in counted[0] or bool(missing and UNTIED.search(missing[0]))


def answers_with_data(answer: str, item: dict) -> bool:
    """맞는 답 한 문장 뒤에 자료의 수를 옮기거나 견준 문장만 붙인 답인가."""
    first, *rest = re.split(r"(?<=다)\.\s+", answer.strip(), maxsplit=1)
    if not rest or _numbers(first) or values_told(item) < 2:
        return False
    told, numbers = re.sub(r"\d+[가-힣]*", " ", WHY.sub(" ", rest[0])), _numbers(rest[0])
    if _signs(told) or STATED.search(told) or GENERAL.search(told) or EVERY.search(told):
        return False
    return len(numbers) > 1 and set(numbers) <= solvable(item) and _leaves(told, item)


def swapped_for_counts(around: str, item: dict) -> list[str]:
    """표 밖의 글 가운데, 물은 것을 자료의 수를 견준 말로 바꾸어 써도 점수를 준다는 문장."""
    if not _numbers(_data(item)):
        return []
    lines = [line.strip() for line in re.split(r"(?<=\.)\s|\n", around)]
    return [line for line in lines if GRANTS.search(line) and not TIED.search(line)
            and (_quotes_counts(line, item) or ((swap := SWAPPED.search(line)) and not REASONED_TOO.match(line, swap.end())))]


def _quotes_counts(line: str, item: dict) -> bool:
    """점수를 준다고 든 본보기가 바뀐 뒤의 두 수를 견준 말뿐인가."""
    return bool(MOVED.search(_data(item))) and any(
        TWO_COUNTS.search(quote[1]) and not any(more.search(AFTER.sub(" ", quote[1])) for more in (SIGN, AMOUNT, STATED, GENERAL, TOLD_WHY, EVERY))
        and not REASONED_TOO.match(line, quote.end()) and not MORE_TOO.match(line, quote.end()) for quote in QUOTED.finditer(line))


def _counts_after_change(cell: str, item: dict) -> bool:
    """맞는 답과, 더하거나 덜어 낸 뒤 어느 쪽의 수가 많은지만으로 채워지는 칸인가."""
    told = cell.replace("\n", " ").strip()
    led = LED.search(told)
    if not MOVED.search(_data(item)) or (led is None and not NO_ANSWER.search(told)):
        return False
    wrote, *missing = WROTE_ONLY.split(AFTER.sub(" ", led["why"] if led else told), maxsplit=1)
    if LEFT_OUT.search(wrote) or (not missing and LACKS.search(wrote)) or not TWO_COUNTS.search(wrote):
        return False
    return not any(more.search(wrote) for more in (SIGN, AMOUNT, STATED, GENERAL, EVERY, TOLD_WHY))


def retells_result(cell: str, item: dict) -> bool:
    """원리를 쓰지 않은 답의 칸인데, 쓴 말이 모두 자료의 결과를 옮긴 것인가."""
    told = cell.replace("\n", " ").strip()
    judged = JUDGED_BY.search(told) if ASKS_PRINCIPLE.search(str(item.get("stem", ""))) else None
    wrote, *missing = [judged["why"], ""] if judged else WROTE_ONLY.split(told, maxsplit=1)
    if not missing or not (judged or NO_PRINCIPLE.search(missing[0])) or LEFT_OUT.search(re.sub(r"않다고", "", wrote)) or STATED.search(wrote) or GENERAL.search(wrote):
        return False
    if ONLY_ANSWER.match(wrote) or MADE_OF.search(told):
        return False
    source = _tight(_data(item))
    words = [PARTICLE.sub("", word) for word in re.findall(r"[가-힣]{2,}", wrote) if not CELL_SAID.match(word) and not RESULT_WORD.match(word) and not KIND.match(word)]
    return bool(words) and _signs(wrote) <= _signs(_data(item)) and all(len(word) < 2 or word[:2] in source for word in words)


def led_by_compare(cell: str, item: dict) -> bool:
    """맞는 답과 두 값을 견준 말만으로 채워지는 칸인가."""
    told = cell.replace("\n", " ").strip()
    led = LED.search(told)
    back = None if led else LED_BACK.search(told)
    if (led or back) is None or values_told(item) < 2:
        return False
    wrote, *missing = WROTE_ONLY.split((led or back)["why"], maxsplit=1)
    if LEFT_OUT.search(wrote) or (not missing and LACKS.search(wrote)):
        return False
    if led and _only_counted(wrote, missing, item):
        return True
    if back and _concludes_more(told[back.end("why"):], item):
        return False
    why = WHY.sub(" ", wrote)
    if not MORE.search(why) or STATED.search(why) or GENERAL.search(why) or (led and EVERY.search(why)) or re.search(r"마다\s", why):
        return False
    return _signs(why) <= _signs(_data(item)) and set(_numbers(why)) <= solvable(item) and _leaves(why, item)


def _shared_labels(item: dict) -> set[str]:
    """자료의 두 대상이 같은 값으로 가진 이름표의 이름."""
    return {name for (_, name), count in Counter(LABEL.findall(_data(item))).items() if count > 1}


def _adds_label_only(told: str, same: re.Match, item: dict) -> bool:
    """답과 빠진 것을 뺀 나머지에 자료에 없는 말이 있는가. "…라고 쓰고"까지는 답이므로 보지 않는다."""
    after = told[same.end():]
    if ONLY.search(after):
        return True
    before, source = re.split(r"고,?\s", told[:same.start()])[-1], _tight(_data(item))
    left = [PARTICLE.sub("", word) for word in re.findall(r"[가-힣]{2,}", before + " " + MISSED.sub(" ", after)) if not CELL_SAID.match(word) and not BESIDE.match(word)]
    return all(len(word) < 2 or word[:2] in source or PLAIN.match(word) for word in left)


def shares_label(text: str, item: dict) -> bool:
    """자료에 적힌 이름표가 같다는 말만 까닭으로 댄 글인가. "썼으나" 뒤는 빠진 것을 말하므로 보지 않는다."""
    names = "|".join(_shared_labels(item))
    if not names:
        return False
    told = TOLD_UNTIL.split(text.replace("\n", " "))[0]
    same = re.search(rf"(?:같은|동일한)\s?(?:\d+)?(?:{names}){END}(?![가-힣]*\s?원소(?:는|끼리|의|가|들))|(?:{names})[이가]\s(?:서로\s)?(?:같|일치)|(?:둘\s?다|모두|처럼)\s\d+(?:{names}){END}", told)
    if same is None or DENIED.search(told[same.end():]):
        return False
    return not EXPLAINS.search(UNSAID.sub("", told)) and not GENERAL.search(told) and _adds_label_only(told, same, item)


def led_faults(levels: list[tuple[float, str]], item: dict) -> list[str]:
    """점수를 주는 칸 가운데 맞는 답에 자료를 견준 말만 붙여도 채워지는 것. cell_faults가 이미 알린 칸은 뺀다."""
    return [f'{points:g}점 칸 "{text}"은 맞는 답에 자료를 견준 말만 붙여도 채워짐. {FIX}' for points, text in levels
            if points > 0 and not copied_cell(text, item) and any(led_by_compare(part, item) or _counts_after_change(part, item) or retells_result(part, item) or shares_label(part, item) for part in OR.split(text))]
