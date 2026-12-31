"""<보기>에서 맞는 말을 고르는 문항인지 틀린 말을 고르는 문항인지 문두로 가른다. 표준 라이브러리만 쓴다.

부정하는 말이 있는지가 아니라, 고르는 대상("것", "진술", "학생"…)을 바로 앞에서 꾸미는 말을 본다.
"잘못된 주장을 바르게 고쳐 쓴 것만을 고른 것은?"은 맞는 쪽, "윗글의 내용과 일치하지 않는 것만을 고른 것은?"은 틀린 쪽이다.
두 곳(fill_exam_checks.py, exam_verify.py)이 말을 따로 알아 바른 정답을 막고 틀린 정답을 받은 일이 있어 하나로 모았다 (2026-12-30).

아는 꼴일 때만 답하고 나머지는 짐작하지 않는다. 모르면 "맞음"으로 보던 때에는 낱말을 더할 때마다 반대로 읽는 문두가 나왔다. 문두를 고치거나, 문항에 "asks": "맞음"이나 "틀림"을 적는다. 고르는 쪽의 verdicts 판정이다.
"""

from __future__ import annotations

import re

RIGHT, WRONG = "맞음", "틀림"
SIDES = (RIGHT, WRONG)
ASK_GUIDE = ('문두가 묻는 쪽을 알 수 없음. "옳은 것"이나 "옳지 않은 것"으로 묻게 문두를 고치거나, '
             '문항에 고르는 쪽을 적어 주세요: "asks": "맞음"(verdicts가 맞음인 보기를 고름)이나 "틀림"')

_ASIDE = re.compile(r"\((?:[^()]|\([^()]*\))*\)|\[[^\[\]]*\]|[<〈《][^<>〈〉《》]*[>〉》](?:에서|의|\s*중에?서?)?|[*_]")
_SENTENCE = re.compile(r"(?<=[가-힣])\.\s+")
_SAID = r"(?:진술|설명|서술|주장|말|내용|문장|의견|해석|추론|이해|판단|반응|대답|답변|발언|분석|평가)"
_CASES = ("사례", "경우", "근거", "까닭")
_TARGET = re.compile(rf"(?<![가-힣])(것|보기|항목|사항|부분|{'|'.join(_CASES)}|{_SAID}|학생|사람|인물|모둠|친구|카드)(?:들)?(?=(?:만을|만|끼리만|끼리|을|를|은|는)?(?:[\s?.,]|$))")
_NOUN = re.compile(r"(?<![가-힣])([가-힣]+?)(?=만?(?:을|를)(?:\s|$))")          # "화합물만을", "원소를". 맞는 쪽을 물을 때만 본다
_GATHERED = re.compile(r"(?:고른|묶은|짝지은|나열한|제시한|배열한|모은|놓은)$")          # "고른 것은"의 "것"은 고르는 대상이 아니다
_COUNT = r"(?:한|두|세|네|\d)\s*(?:가지|개|명|사람)?"
# 고르는 대상 뒤에 올 수 있는 말. 다른 말이 오면("…을 제외한", "…을 반박한") 고르는 대상이 아니다
_REST = re.compile(rf"(?:만을|만|끼리만|끼리|을|를|은|는)?(?:\s*(?:모두|전부|있는\s*대로|바르게|옳게|알맞게|{_COUNT}(?:만을|만|을|를)?))*"
                   r"\s*(?:(?:고른|묶은|짝지은|나열한|제시한|배열한|모은|모아\s*놓은)\s*것은(?:\s*어느\s*것인가요?|\s*무엇인가요?)?|고르면|고르시오|고르세요|고르라)?[\s?.]*")
_FIT = r"(?:옳|맞|적절하|적합하|알맞|바르|올바르|타당하|정확하)"
_NOT = r"지\s*(?:않은|않는|못한|못하는|아니한)"
_GOOD = r"(?:옳은|맞는|바른|적절한|적합한|알맞은|올바른|타당한|정확한)"
_WELL = r"(?:바르게|옳게|올바르게|알맞게|적절하게|적절히|정확하게|정확히|타당하게)"
_SOURCE = r"(?:내용|자료|글|윗글|본문|사실|설명|표|그림|그래프|대화|기록|결과|원문|제시문|지문)"
_DENIED = (rf"(?:{_FIT}{_NOT}|틀린|잘못된|거짓인|거짓|그릇된|부적절한|부정확한|(?:사실|참|것|설명|진술|내용)이\s*아닌"
           r"|(?:옳|맞|적절하|알맞|타당하)다고\s*(?:[가-힣]+\s*){1,2}(?:없는|어려운|힘든)"
           rf"|{_SOURCE}(?:과|와|에)\s*(?:(?:일치하|부합하|맞){_NOT}|다른|어긋나는|어긋난|(?:가장\s*)?거리가\s*(?:가장\s*)?먼|반대되는))")
_FAULTY = re.compile(rf"{_DENIED}|{_FIT}지\s*(?:않|못)|잘못|틀리|틀린|오류|오개념|오답|거짓|모순|그릇|반박|반례|결함|부적절|부정확|부당")
_NEGATED = re.compile(r"않|못|없|아닌|아니|안\s")
_REMADE = re.compile(r"고친|고쳐|바꾼|바꿔|바꾸어|수정|바로잡")
# 고르는 대상을 바로 앞에서 꾸미는 말
_ASK_WRONG = (re.compile(rf"(?:^|\s){_DENIED}$"),
              re.compile(rf"(?:^|\s){_DENIED}\s*(?:것|{_SAID})(?:만)?(?:을|를)?\s*(?:[가-힣]+\s+)?(?:한|말한|제시한)$"),
              re.compile(r"(?:^|\s)(?:잘못|틀리게|옳지\s*않게)\s*[가-힣]*(?:한|된|은|린|쓴|든)$"))
_ASK_RIGHT = (re.compile(rf"(?:^|\s){_GOOD}$"),
              re.compile(rf"(?:^|\s){_GOOD}\s*(?:것|{_SAID})(?:만)?(?:을|를)?\s*(?:한|말한|제시한)$"),
              re.compile(rf"(?:^|\s){_WELL}\s*(?:[가-힣]+(?:을|를)\s*)?[가-힣]*(?:한|된|은|는|린|쓴|든|친|꾼|낸)$"),
              re.compile(r"(?:^|\s)해당하는$"),
              re.compile(r"(?:^|\s)\S+(?:인|(?:으로|로)\s*이루어진|에\s*(?:해당하는|속하는)|에\s*맞게\s*[가-힣]+)$"),          # 갖출 조건을 그대로 적은 말
              re.compile(r"(?:^|\s)(?:알|볼)\s*수\s*있는$"))
_KIND_ONLY = re.compile(r"(?:(?:.*\s)?(?:중|가운데)(?:에서)?)?(?:(?:^|\s)[가-힣]+(?:의|(?:을|를)\s*나타낸))?")          # "(가)~(라) 중 원소만을"
_OPPOSED = re.compile(r"(?:반대|예외|별개|부정적|비판적)(?:적)?인$")
# 앞에 틀렸다는 말이 있어도 맞는 쪽을 묻는 꼴. "…에게 해 줄 말로 적절한", "잘못된 주장을 바르게 고쳐 쓴"
_STILL_RIGHT = (re.compile(rf"(?:{_SAID}|까닭|근거|이유|방법)(?:으로|로)\s+(?:가장\s+)?{_GOOD}$"),
                re.compile(rf"(?:^|\s){_WELL}\s*(?:고친|바꾼|수정한|바로잡은|(?:고쳐|바꿔|바꾸어)\s*쓴)$"))
# "예상이 결과와 다른", "가설과 결과가 일치하지 않는"처럼 두 가지를 견준 말. 맞고 틀림이 아니라 고르는 조건이다
_COMPARED = re.compile(rf"[가-힣](?:이|가)\s+(?:(?!\S*[한은는된린]\s)\S+\s+)?(?:\S+(?:과|와)\s*)?(?:다른|(?:일치하|부합하){_NOT})$")
_TWICE = re.compile(rf"(?:{_FIT}지\s*(?:않|못)|틀린|잘못|거짓)\S*(?:\s*\S+)?\s*(?:것|{_SAID})이\s*아닌$")          # "옳지 않은 것이 아닌"

# 맞고 틀림을 매긴 것이나 명제의 부정, 역을 다시 묻는 꼴. 무엇이 맞는지 두 번 뒤집힐 수 있다
_JUDGED = re.compile(r"[○×✕✗]|(?:^|\s)[OX](?=[로에표를가]|\s)|(?:이|가)\s*(?:참|거짓|사실)인$|(?:표시|채점|판정|판별)\S*$")
_ODD_NOUN = re.compile(r"[비불부오반미무위허]\S+")          # "비문", "불량품"처럼 이름에 부정이 든 것


def _asks_right(before: str) -> bool:
    """꾸미는 말이 맞는 쪽이나 갖출 조건을 그대로 묻는가. 틀렸다는 말이나 부정이 가까이 있으면 아니라고 본다."""
    return (any(one.search(before) for one in _ASK_RIGHT) and not _OPPOSED.search(before) and not _FAULTY.search(before)
            and not _NEGATED.search(" ".join(before.split()[-3:])))


def _read_side(stem: object) -> str | None:
    plain = " ".join(_ASIDE.sub(lambda one: "" if one[0] in "*_" else " ", str(stem)).split())
    asked = _SENTENCE.split(plain)[-1]
    found = next((one for one in _TARGET.finditer(asked) if _REST.fullmatch(asked, one.end()) and not _GATHERED.search(asked[:one.start()].rstrip())), None)
    if found is None:
        noun = next((one for one in _NOUN.finditer(asked) if _REST.fullmatch(asked, one.end())), None)
        found = noun if noun and not _FAULTY.search(noun[1]) and not _ODD_NOUN.fullmatch(noun[1]) else None
        if found is None:
            return None
        if _JUDGED.search(asked[:found.start()].rstrip()):
            return None
        if _KIND_ONLY.fullmatch(asked[:found.start()].rstrip(" ,~")):
            return RIGHT
        return RIGHT if _asks_right(asked[:found.start()].rstrip()) else None
    before, target = re.sub(r"\s(?:두|세|네|\d)\s*(?:가지|개|명)?$", "", asked[:found.start()].rstrip()), found[1]
    if _JUDGED.search(before):
        return None
    if any(one.search(before) for one in _STILL_RIGHT) or target not in ("것", "부분") and before and _KIND_ONLY.fullmatch(before) and not _FAULTY.search(before):
        return RIGHT
    if _asks_right(before):
        return RIGHT
    if target in _CASES or _COMPARED.search(before) or _TWICE.search(before) or _REMADE.search(before) and not _ASK_WRONG[0].search(before):
        return None
    if any(one.search(before) for one in _ASK_WRONG) or re.fullmatch(_SAID, target) and re.search(rf"(?:^|\s)(?:일치하|부합하){_NOT}$", before):
        return WRONG
    return None


def asked_side(stem: object, told: object = None) -> str | None:
    """고르는 쪽: "맞음", "틀림". 알 수 없으면 None. told(문항에 적은 asks)는 문두로 알 수 없을 때만 쓴다."""
    return _read_side(stem) or (str(told) if told in SIDES else None)


def ask_problem(stem: object, told: object = None) -> str:
    """고르는 쪽을 정하지 못하는 까닭. 없으면 ""."""
    read = _read_side(stem)
    if read and told in SIDES and told != read:
        return f'문두는 {read}인 것을 고르게 읽히는데 asks는 "{told}"임. 문두가 뚜렷하면 asks를 지우고, 문두가 다르게 읽혔으면 문두를 고쳐 주세요'
    return "" if asked_side(stem, told) else ASK_GUIDE
