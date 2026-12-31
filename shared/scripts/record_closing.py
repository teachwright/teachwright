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
_HABIT = re.compile(r"[가-힣]+(?:는|은|한)\s편임$|[가-힣]+곤\s함$")          # 늘 그렇게 한다는 맺음
# 누구에게나 붙는 말. 이 말만 있으면 어떤 학생인지 말한 것이 아니다
_ANYONE = re.compile(r"(?:이런|이러한|그런|그러한|이와|같은|모습|모든|매사|여러|면에서|최선|다하|열심히|성장|발전|학생|사람|인재|더욱|더\b|크게|기대|가능성|잠재력|훌륭|좋은|뛰어난|바람직|미래|보임|지속|꾸준한?$|일에|노력)[가-힣]*")
# 전망 안에 섞은 이미 한 일. 이런 말이 있으면 앞날의 말로 보지 않고 사실을 확인한다
_ALREADY = re.compile(r"\d|(?<![가-힣])(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|여러)\s?(?:번|차례|개|명|곳|회)|(?:진행|수행|개최|운영|발표|제작|기획|완성|달성|수상|입상|우승|참가|참여)(?:한|했던)\s|[았었했]던\s|경험(?:을\s(?:살|바탕)|으로)|경력|실적|수상|입상|우승")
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
    """마지막 문장이 어떤 학생인지 맺었는가. 앞의 장점에 하나를 더 보탠 말("꼼꼼함도 지님")은 맺음이 아니다."""
    _, start, end = last_sentence(text)
    sentence = text[start:end].strip().rstrip(".")
    if outlook(text) or _NAMES_PERSON.search(sentence) or _HABIT.search(sentence):
        return True
    traits = list(_TRAIT.finditer(sentence))
    return bool(traits and _ENDS_TRAIT.search(sentence) and not traits[-1]["more"])
