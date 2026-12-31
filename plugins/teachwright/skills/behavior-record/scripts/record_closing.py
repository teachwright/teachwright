"""행동특성 및 종합의견의 마무리 문장을 본다 (answer_record_build.py, answer_revise.py, answer_saved.py, answer_flow.py가 부름). 표준 라이브러리만 쓴다.

행발은 어떤 학생인지 맺는 글이라 마지막 문장에는 앞날의 기대와 전망을 쓸 수 있다 (2026-12-31 사용자 결정).
앞날을 말한 부분은 학생이 이미 한 일이 아니므로 새 사실로 보지 않는다. 그 앞에서 어떤 학생인지 말하지 않은 덕담("앞으로가 기대됨")은 그대로 막는다.
"""

from __future__ import annotations

import re

from answer_memo_lines import WORD
from record_about import future_spots
from record_lint import sentence_spans

BEHAVIOR = "behavior-record"
_LABEL = re.compile(r"행특|행발|행동\s?특성|종합\s?의견")
_AHEAD = re.compile(r"(?<![가-힣])(?:앞으로|장차|훗날|언젠가|머지않아|장래에)")
_NAMES_PERSON = re.compile(r"(?:학생|사람|인재|재목|인물)임$")
_TRAIT = re.compile(r"(?:[가-힣]{2,}(?:함|심|성|력|감)|마음|마음씨|태도|자세|면모|성품|모습|시선|안목|눈|힘|끈기|열정|열의|장점)(?P<more>도|까지)?(?:이|가|을|를|은|는|에서)?(?=\s)")
_ENDS_TRAIT = re.compile(r"(?:돋보임|드러남|엿보임|인상적임|보임|있음|지님|갖춤|장점임|뛰어남|깊음|큼|남다름|느껴짐|뚜렷함|앎|한결같음)$")
_ONE_SCENE = re.compile(r"[가-힣](?:는|은|한)\s등\s")          # "응원하는 등 배려심이 큼"은 마지막 장면에 붙인 평가다
_HABIT = re.compile(r"[가-힣]+(?:는|은|한)\s편임$|[가-힣]+곤\s함$")          # 늘 그렇게 한다는 맺음
# 누구에게나 붙는 말. 이 말만 있으면 어떤 학생인지 말한 것이 아니다
_ANYONE = re.compile(r"(?:이런|이러한|그런|그러한|이와|같은|모습|모든|매사|여러|면에서|최선|다하|열심히|성장|발전|학생|사람|인재|더욱|더\b|크게|기대|가능성|잠재력|훌륭|좋은|뛰어난|바람직|미래|보임|지속|꾸준한?$|일에|노력)[가-힣]*")
# 전망 안에 섞은 이미 한 일. 이런 말이 있으면 앞날의 말로 보지 않고 사실을 확인한다
_ALREADY = re.compile(r"\d|(?<![가-힣])(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|여러)\s?(?:번|차례|개|명|곳|회)|(?:진행|수행|개최|운영|발표|제작|기획|완성|달성|수상|입상|우승|참가|참여)(?:한|했던)\s|[았었했]던\s|경험(?:을\s(?:살|바탕)|으로)|경력|실적|수상|입상|우승")
_VIRTUE = re.compile(r"책임|성실|배려|차분|끈기|꼼꼼|세심|친절|정직|협동|리더십|따뜻|적극|부지런|다정|밝[고은]|겸손|신중|사려")
_OWN_WORD = re.compile(_VIRTUE.pattern + r"|모범|귀감|신뢰|믿음|예의|인기|존경|칭찬|학생으로|인사성")
_OWN_END = re.compile(r"(?:강함|바름|밝음|높음|많음|좋음|두터움|넘침|만함|성실함|차분함|꼼꼼함|세심함|친절함|정직함|겸손함|신중함|부지런함|다정함|따뜻함|적극적임|[이가을를]\s(?:됨|받음|얻음|있음)|고\s있음)$")
_HELPS = re.compile(r"있|없|않|보는|하는|되는|앞으로|함께|먼저")
_CAREER = re.compile(r"진로|직업|전공|대학|(?<![가-힣])(?:학과|분야|기자|작가|경찰|교사|리더(?!십))|의료인|간호사|연구원|연구자|과학자|공학자|개발자|디자이너|건축가|법조인|소방관|예술가|외교관|기업가|경영인|지도자|전문가|입학|진학|합격|취업|입사|수상")
# 전망에서 무엇이 된다고 한 말. 직업 이름을 모두 적을 수 없어 자리로 찾는다 ("이름난 건축가로 자랄", "요리사가 될", "의사의 길")
_BECOMES = re.compile(r"([가-힣]+?)(?:(?:으로|로)서?\s(?:(?![가-힣]*로\s)[가-힣]+\s)?(?:자라|자랄|성장|거듭|활약|나아|이름|일할|일하|커|클|설|살아)|(?:이|가)\s(?:되|될|돼)|의\s(?:길|꿈))")
_ANY_ROLE = re.compile(r"(?:사람|어른|인재|인물|재목|학생|존재|구성원|일원|시민|이웃|친구|동료|주인|주인공|버팀목|일꾼|기둥|본보기|모범|귀감|힘|보탬|도움|빛|등불|밑거름|바탕|디딤돌|자리|쪽|모습|방향|앞|앞으|뒤|스스|그대|서|새|따|바|함께|실제|삶|배움|믿음|위로)$")
LEAST_SCENES = 3          # 장면이 이만큼은 있어야 묶어서 새 말로 맺을 수 있다
LEAST_TOLD = 2          # 전망 앞에 이 학생을 말한 낱말이 이만큼은 있어야 한다


def is_behavior(label: str, skill: str = "") -> bool:
    return skill == BEHAVIOR or bool(_LABEL.search(label))


def last_sentence(text: str) -> tuple[int, int, int]:
    """(번호, 시작, 끝). 글이 없으면 (0, 0, 0)."""
    spans = [(start, end) for start, end in sentence_spans(text) if text[start:end].strip()]
    return (len(spans), *spans[-1]) if spans else (0, 0, 0)


def outlook(text: str) -> tuple[int, int] | None:
    """마지막 문장에서 앞날을 말한 부분의 자리. 이 학생을 말한 앞부분이 없으면 덕담이라 None이다."""
    _, start, end = last_sentence(text)
    spots = future_spots(text[start:end])
    if not spots:
        return None
    ahead = _AHEAD.search(text, start, end)
    first = ahead.start() if ahead else start + spots[0][0]
    told = [word for word in WORD.findall(text[start:first]) if len(word) > 1 and not _ANYONE.fullmatch(word)]
    return (first, end) if len(told) >= LEAST_TOLD else None


def without_outlook(text: str) -> str:
    """앞날을 말한 부분을 뺀 글. 새 사실을 찾을 때 쓴다. 그 안에 이미 한 일이 섞였으면 빼지 않는다."""
    spot = outlook(text)
    return text if spot is None or _ALREADY.search(text[slice(*spot)]) else f"{text[:spot[0]].rstrip()}{text[spot[1]:]}"


def allow_outlook(result: dict, text: str) -> dict:
    """마지막 문장의 전망을 막지 않은 점검 결과. 앞날에만 나오는 말은 메모에 없어도 된다."""
    if outlook(text) is None:
        return result
    number, rest = last_sentence(text)[0], without_outlook(text)
    return {**result, "lint": [issue for issue in result["lint"] if not (issue["code"] in ("wish", "gloss") and issue["sentence"] == number)],
            "unsupported": [word for word in result["unsupported"] if word in rest]}


def has_conclusion(text: str) -> bool:
    """마지막 문장이 어떤 학생인지 맺었는가. 앞의 장점에 하나를 더 보탠 말("꼼꼼함도 지님")과 장면 끝에 붙인 평가("~하는 등 배려심이 큼")는 맺음이 아니다."""
    _, start, end = last_sentence(text)
    sentence = text[start:end].strip().rstrip(".")
    if outlook(text) or _NAMES_PERSON.search(sentence) or _HABIT.search(sentence):
        return True
    traits = list(_TRAIT.finditer(sentence))
    return bool(traits and _ENDS_TRAIT.search(sentence) and not traits[-1]["more"] and not _ONE_SCENE.search(sentence))


def closing_sentence(text: str) -> str:
    """어떤 학생인지 맺은 마지막 문장. 맺지 않았으면 빈 글."""
    _, start, end = last_sentence(text)
    return text[start:end].strip() if has_conclusion(text) else ""


def made_up_future(text: str, known: str) -> list[str]:
    """맺음에 쓴 진로와 자리 가운데 글감에 없는 것. 전망 안의 말도 본다."""
    closing = closing_sentence(text)
    roles = [found[1] for found in _BECOMES.finditer(closing) if not _ANY_ROLE.search(found[1])] if outlook(text) else []
    return [word for word in dict.fromkeys([*_CAREER.findall(closing), *roles]) if word not in known]


def is_settled(text: str) -> bool:
    """맺음이 있거나, 선생님이 나름으로 맺은 글("친구들에게 깊은 믿음을 얻음")인가. 이런 글에는 새 맺음을 시키지 않는다."""
    _, start, end = last_sentence(text)
    sentence = text[start:end].strip().rstrip(".")
    return has_conclusion(text) or bool(_OWN_WORD.search(sentence) and _OWN_END.search(sentence) and not _ONE_SCENE.search(sentence))


def _telling(text: str) -> list[str]:
    """무엇을 했고 어떤 학생인지 말한 낱말. 누구에게나 붙는 말과 돕는 말은 뺀다."""
    return [word for word in WORD.findall(text) if len(word) > 1 and not _ANYONE.fullmatch(word) and not _HELPS.match(word)]


def restated(text: str, before: str = "") -> list[str]:
    """마지막 문장이 앞에서 한 말을 절반 넘게 다시 쓰면 그 낱말. before는 고치기 전 초안이다. 초안의 맺음을 그대로 두었거나 장면이 적으면 보지 않는다."""
    number, start, end = last_sentence(text)
    closing = text[start:end].strip()
    old_number, old_start, _ = last_sentence(before)
    own_end = old_number and has_conclusion(before)          # 초안이 스스로 맺은 문장은 되풀이로 세지 않는다
    if number <= LEAST_SCENES or (own_end and closing == before[old_start:].strip()):
        return []
    known = f"{text[:start]} {before[:old_start] if own_end else before}"
    moved = [virtue for virtue in dict.fromkeys(_VIRTUE.findall(closing)) if virtue in known]
    if len(moved) > 1:          # 앞의 칭찬을 모아 끝에 다시 적은 것
        return moved
    said = {word[:2] for word in _telling(known)}
    words = _telling(closing)
    again = [word for word in words if word[:2] in said]
    return list(dict.fromkeys(again)) if len(again) * 2 > len(words) else []
