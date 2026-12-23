"""여러 항목 번호 (B1·r50, main 결정 2026-12-18): 평가문항 2, 수행평가 2, 단원 설계 2, 진도계획 4·5·6.

요청의 낱말로 "교사가 이미 말함"을 짐작하지 않는다. AI가 항목을 빼거나 일부만 물으면 막는다.
지나는 길은 그 항목을 묻거나, 요청을 글자 그대로 옮긴 --said-note를 **항목마다 한 줄** 쓰는 것뿐이다 (r50: 인용 하나로 번호 전체가 지나가 말하지 않은 항목이 빠지던 바129).
도구는 인용이 요청에 그대로 있는지와, 인용 안에 그 항목의 확실한 표지(숫자+문항, 숫자+점, 숫자+개 영역, 날짜 둘 등)가 있는지를 글자로 본다.
범위처럼 표지를 정할 수 없는 항목은 note로 지나가지 못한다(늘 묻는다). 번호가 아예 필요 없다는 말(시험 없음, 자유학기, 초등, 수행평가 없음)만 번호 이름의 note로 번호 전체를 지난다."""

from __future__ import annotations

import re
from collections.abc import Callable

from answer_items import PAREN, asked_part, shape_of, whole_form
from answer_notes import say
from answer_private import hide_private
from answer_sources import Source

# AI가 그 항목을 물었는가. 요청이 아니라 AI가 쓴 질문(--ask)만 본다. 숫자 자리는 ○로 쓴다 ("총 ○문항")
PART_HINT = {("assessment-items", 2): {"총": r"총\s?[\d○]|전체\s?문항|문항\s?수", "선택형": r"선택\s?형|객관\s?식|지\s?선다", "서답형": r"서답|단답|주관", "서술형": r"서술|논술", "배점": r"배점|총점|만점|점수"},
             ("rubric", 2): {"총점": r"총점|만점", "평가 영역 수": r"영역\s?수|요소\s?수|몇\s?개\s?영역", "영역별 점수": r"영역별|요소별|배점", "수행평가에": r"참여|미제출|결시|불참|기본\s?점|최저"},
             ("unit-design", 2): {"단원 차시 수": r"단원\s?차시|차시\s?수", "이 교과의": r"학기|주당|시수|기준"},
             ("course-plan", 4): {"날짜": r"날짜|일정|시기|언제", "범위": r"범위"},
             ("course-plan", 5): {"교육": r"교육", "시기": r"시기|언제|날짜|일정", "시간": r"시간|차시|시수"},
             ("course-plan", 6): {"과제": r"과제|이름|종류", "시기": r"시기|언제|날짜|일정"}}
TYPES = ("선택형", "서답형", "서술형")          # 세 유형의 수를 다 물으면 총 문항 수도 물은 것이다
LEFT_TO_AI = re.compile(r"기본값|알아서|질문\s?(?:없이|하지)|묻지|상관\s?없|아무거나")          # 빠뜨린 것을 묻지 않아도 되는 요청 (여러 항목 번호에서는 짐작하지 않는다)
QUOTE_MIN = 4          # 너무 짧은 따옴("1학기")은 증거가 못 된다
QUOTE_WORDS = 12          # 마디로 못 나누는 긴 요청은 낱말 열두 개까지의 조각에서 찾는다
QUOTES = "\"'“”‘’「」『』"
WHOLE = "*"          # told_items에서 "번호가 필요 없다는 말"의 자리

# 값이 든 마디에 이런 말이 있으면 그 값은 교사가 정한 값이 아니다 (r50 둘째 검토: 부정·거절·대략·지난 일·전해 들음·불확실). 받지 않고 묻는다
UNSURE = r"아직|미정|몰라|모르|고민|정해지|안\s?정|할까|될까|좋을까|괜찮을까|어떨까|어때"          # 다음 마디까지 본다 ("20개 정도? 아직 고민 중")
REPORTED = r"작년|지난\s?(?:번|해|학기)|예전|전에는|였|이었|들었|래요|대요|다고|라고|던데"
HEDGE = (rf"{UNSURE}|{REPORTED}|(?<!기)말고|아니|않|안\s?(?:돼|되|됨|하|넣|내)|지\s?말|빼지|싫|너무|줄여|줄이|늘려|늘리|대신|바꿔|바꾸|이하|이내|미만|이상|정도|쯤|내외|더\s|추가|먼저"
         r"|차이|간격|감점|가산|평균|\d\s?명|(?<=[\d항개점소역목])\s?중(?![가-힣\d])|다음\s?학기|내년")
ABSENT_HEDGE = rf"{UNSURE}|{REPORTED}|(?<!기)말고|아니|수\s?없|면\s?안|으면|서는|안\s?(?:돼|되)|지\s?말|빼지"          # "없음"·"빼고"를 무르는 말 ("없어서는 안 돼요")
NUM_BEFORE = r"(?:(?<=[총각약당주에])|(?<![가-힣A-Za-z\d.\-]))"          # "화학1 문제", "중2 기준"의 수는 값이 아니다
N = rf"(?:{NUM_BEFORE}\d+|(?<![가-힣])(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|스무|서른)(?=\s?(?:문항|문제|개|점|차시|시간|영역|요소|항목|가지)))"
WEEK = r"(?:첫|둘|셋|넷|다섯|마지막)\s?째\s?주|(?<!\d)\d\s?째\s?주"          # "17주", "2주"(기간)는 때가 아니다
DATE = rf"(?<!\d)\d{{1,2}}\s?월(?:\s?(?:(?<!\d)\d{{1,2}}\s?일|{WEEK}|초|중순|말))?|(?<!\d)\d{{1,2}}\s?/\s?\d{{1,2}}(?!\d)"          # 월과 일·주는 한 덩어리로 센다
WHEN = rf"{DATE}|{WEEK}|학기\s?(?:초|말)|방학\s?(?:전|직전|후|중)|개학\s?(?:후|직후)"
EXAM = r"(?:중간|기말)|(?:[12]\s?차|첫\s?번째|두\s?번째)(?=\s?(?:정기\s?)?(?:고사|시험|지필))"          # "1차시", "첫 번째 단원", "1차 수행평가"는 시험이 아니다
TYPE_WORDS = {"선택형": r"선택|객관|지\s?선다|선다", "서답형": r"서답|단답|주관", "서술형": r"서술|논술"}
ANY_TYPE = "|".join(TYPE_WORDS.values())
TASKS = (r"신문|보고서|발표|토론|토의|실험|포트폴리오|프로젝트|글쓰기|쓰기|말하기|만들기|가창|기악|실기|연주|그리기|감상문|논술|에세이|탐구|조사|시연|작품|공연|"
         r"제작|퀴즈|듣기|읽기|서평|영상|포스터|마인드맵|일지|면접|창작|설계|코딩|프로그래밍|그림|노래|줄넘기|달리기|구술|모의|캠페인|카드|UCC")
EDU = r"(?<![가-힣])(?!배정|안내|따로|별도|학교|특수|사교|공교|영재|통합|평생|원격)[가-힣]{1,6}교육(?!\s?(?:과정|청|부|감|과|대상|학))"          # 교육 이름("안전교육")
ELEMENTARY = r"초등|(?<![가-힣\d])(?<!학기\s)(?<!학기)초\s?[1-6](?!\d)(?!\s?(?:주|일|차|째|번|시|분))|(?<![\d중고대])(?<!대\s)(?<!대학\s)(?<!대학)[4-6]\s?학년(?!도)"
SECONDARY = (r"(?<![가-힣\d])[중고]\s?[1-3](?!\d)|중학|고등|고교|중등|화학|물리|생명\s?과학|지구\s?과학|미적분|확률과\s?통계|기하|공통\s?(?:수학|국어|영어)|통합\s?(?:사회|과학)"
             r"|언어와\s?매체|화법과\s?작문|동아시아사|세계사|사회\s?문화|생활과\s?윤리|윤리와\s?사상|정치와\s?법|[ⅠⅡ]")          # 만들 학년이 중·고면 요청의 초등 말은 그 학년이 아니다
CUT = ".,!?;\n"
Mark = Callable[[str, int, int], bool]


def _clause(text: str, start: int, end: int) -> tuple[int, int]:
    """그 자리가 든 마디(쉼표·마침표·줄바꿈 사이)."""
    left = max(text.rfind(mark, 0, start) for mark in CUT) + 1
    right = min([found for found in (text.find(mark, end) for mark in CUT) if found >= 0] or [len(text)])
    return left, right


def _sign(pattern: str, *, need: str = "", clause_not: str = "", before_not: str = "", after_not: str = "", hedge: str = HEDGE) -> Mark:
    """표지: 인용 [start, end) 안에서 맞고, 요청 글 전체를 앞뒤로 보아도 맞는 자리가 있는가 (뒤돌아보기는 인용 밖도 본다: "2학기"를 "학기"로 자르지 않는다).
    need는 인용과 그 마디에 함께 있어야 할 항목 낱말(수행, 교육), clause_not은 마디에 있으면 다른 뜻인 말, before_not은 마디에서 앞에 있으면 다른 뜻인 말.
    hedge(부정·대략·지난 일·불확실)가 마디에 있거나 UNSURE가 다음 마디에 있으면 받지 않는다."""
    def mark(text: str, start: int, end: int) -> bool:
        for found in re.finditer(rf"(?=({pattern}))", text):          # 겹치는 자리도 모두 본다 ("15개 서술형 3개"의 "서술형 3개")
            first, last = found.span(1)
            if first < start or last > end:
                continue
            left, right = _clause(text, first, last)
            following = _clause(text, right + 1, right + 1)[1] if right < len(text) else right
            if (re.search(hedge, text[left:right]) or re.search(UNSURE, text[right:following]) or clause_not and re.search(clause_not, text[left:right])
                    or before_not and re.search(before_not, text[left:first]) or after_not and re.match(after_not, text[last:right])
                    or need and not (re.search(need, text[start:end]) and re.search(need, text[left:right]))):
                continue
            return True
        return False
    return mark


def _either(*marks: Mark) -> Mark:
    return lambda text, start, end: any(mark(text, start, end) for mark in marks)


_EXAM_GAP = r"((?:\s?(?:고사|시험|지필(?:\s?고사|\s?평가)?))?\s?(?:일정|날짜|시험일|날)?\s?(?:은|는|이|가|도|:)?\s?)"          # 시험 낱말과 날짜 사이: 조사·"일정은"만 ("범위는 3월부터", "끝나고 5월"은 시험 날짜가 아니다)
_NOT_EXAM_DATE = rf"\s?(?:(?:{WEEK})|\d{{1,2}}\s?일)?\s?(?:부터|까지|에\s?배운|이후|이전|전에|후에|쯤|경|정도)"
_HEARD = r"[였했혔렸됐났갔왔]대(?![가-힣])|(?:이|라)래(?![가-힣])|더라(?![가-힣])"          # 전해 들은 말 ("잡혔대")


EXAM_WORD = rf"{EXAM}|(?<!\d)[12]\s?차(?!\s?시)|첫\s?번째|두\s?번째"          # 범위를 끊을 때의 시험 낱말: "2차는 미정"처럼 고사·시험이 없어도 (바139 검토)
_GUESS = r"것\s?같|같고|같아|같은데|같기도|듯|거예요|거에요|걸요|[을일]걸|수도|좋겠|예상|추측|아마|글쎄|확정|바뀔|변경|\?"          # 짐작·확정 아님 ("4월 말인 것 같고", "4월 말?")
_EXAM_HEDGE = rf"{HEDGE}|{_HEARD}|{_GUESS}"
_PRIOR = rf"{UNSURE}|{_GUESS}|아니|않"          # 시험 말이 없는 앞 마디가 날짜를 무르는 말 ("아직 확정은 아닌데, 중간고사 4월 말")
_RANGE = rf"\s?(?:~|-|에서|이나|나(?=\s)|또는|내지|,\s?(?:{DATE}))"          # 날짜 범위·둘 중 하나 ("4월 말이나 5월 초", "4월 말, 5월 초 중에")
_BOTH = r"둘\s?다|모두|전부|(?<![가-힣])다(?=\s?(?:아직|미정|몰|모르|확정|예상|정해))"          # 두 시험에 함께 걸리는 말
NONE_WORDS = r"없|안\s?(?:봐|봅|치|해|함)|않"


def _exam_scope(text: str, start: int, end: int) -> tuple[int, int, bool]:
    """시험 낱말 [start, end)에 걸리는 글: 마디 안에서 앞뒤의 다른 시험 낱말까지. 세 번째 값은 뒤가 다른 시험 낱말에서 끊겼는가.
    "중간고사는 4월 말이고 기말은 아직 몰라"의 "아직"은 기말에만 걸린다 (r52 바139)."""
    left, right = _clause(text, start, end)
    after = re.search(EXAM_WORD, text[end:right])
    return start if re.search(EXAM_WORD, text[left:start]) else left, end + after.start() if after else right, bool(after)          # 앞에 다른 시험이 있으면 그 사이 글은 앞 시험의 것이다


def _same_exam(key: str) -> str:
    return r"\s?".join(key) if key[0].isdigit() or "번째" in key else key


def _taken_back(text: str, match: re.Match) -> bool:
    """날짜가 붙은 시험 낱말을 무르는 말이 있는가: 그 시험에 걸리는 글, 다른 시험 이야기가 아닌 다음 마디, 시험 말이 없는 앞 마디,
    같은 시험을 다시 말한 곳("중간은 아직 확정 아님"), 두 시험에 함께 걸리는 말("둘 다 아직"), 날짜 범위."""
    left, right, cut = _exam_scope(text, match.start(1), match.end(1))
    clause_left, clause_right = _clause(text, match.start(), match.end())
    following = _clause(text, clause_right + 1, clause_right + 1)[1] if clause_right < len(text) else clause_right
    before = _clause(text, clause_left - 1, clause_left - 1)[0] if clause_left > 0 else clause_left
    after = text[match.end():]
    if (re.match(_NOT_EXAM_DATE, text[match.end():right]) or re.match(_RANGE, after) or re.search(_EXAM_HEDGE, text[left:right])
            or (not cut and right < len(text) and text[right] == "?")
            or (not cut and not re.search(EXAM_WORD, text[clause_right:following]) and re.search(rf"{UNSURE}|{_EXAM_HEDGE}", text[clause_right:following]))
            or (before < clause_left and not re.search(EXAM_WORD, text[before:clause_left]) and re.search(_PRIOR, text[before:clause_left]))):
        return True
    key = re.sub(r"\s", "", match[1])
    again = [found for found in re.finditer(_same_exam(key), text) if found.start() != match.start(1)]
    if any(re.search(rf"{UNSURE}|{_EXAM_HEDGE}", text[slice(*_exam_scope(text, found.start(), found.end())[:2])]) for found in again):
        return True
    return any(re.search(_BOTH, piece) and re.search(rf"{UNSURE}|{_GUESS}", piece) for piece in re.split(r"[,.;!\n]", text))


def _dated_exams(text: str, start: int, end: int) -> list[re.Match]:
    """[start, end) 안에서 날짜가 바로 붙은 시험 낱말 ("중간고사는 4월 넷째 주"). 무른 것(_taken_back)은 뺀다. 1·2학기를 함께 말하면 어느 학기인지 몰라 받지 않는다."""
    if re.search(r"1\s?학기", text) and re.search(r"2\s?학기", text):
        return []
    return [match for match in re.finditer(rf"({EXAM}){_EXAM_GAP}(?:{DATE})", text)
            if start <= match.start() and match.end() <= end and not _taken_back(text, match)]


def _exam_dates(text: str, start: int, end: int) -> bool:
    """정기시험 날짜: 두 시험 낱말에 저마다 날짜가 붙어 있다 ("중간고사는 4월 넷째 주, 기말은 미정"은 하나뿐)."""
    keys = {re.sub(r"\s", "", match[1]) for match in _dated_exams(text, start, end)}
    return len(keys) >= 2 and any(keys <= {key, re.sub(r"\s", "", EXAM_PAIRS[key][1]).removesuffix("시험").removesuffix("고사")} for key in keys)          # 한 짝의 두 시험 ("중간"과 "2차"는 아니다)


EXAM_PAIRS = {"중간": ("중간고사", "기말고사"), "기말": ("기말고사", "중간고사"), "1차": ("1차 시험", "2차 시험"), "2차": ("2차 시험", "1차 시험"),
              "첫번째": ("첫 번째 시험", "두 번째 시험"), "두번째": ("두 번째 시험", "첫 번째 시험")}


OTHER_EXAM = {"중간": "기말", "기말": "중간", "1차": r"2\s?차", "2차": r"1\s?차", "첫번째": r"두\s?번째", "두번째": r"첫\s?번째"}


def _one_exam(text: str, start: int, end: int) -> bool:
    """[start, end)에 날짜가 붙은 시험이 하나 있고, 요청 전체에서도 날짜를 말한 시험은 그 하나뿐이다."""
    inside, every = ({re.sub(r"\s", "", match[1]) for match in _dated_exams(text, *span)} for span in ((start, end), (0, len(text))))
    return len(inside) == 1 and inside == every


def _undecided(text: str, other: re.Match) -> bool:
    """다른 시험 낱말에 걸리는 글이 정하지 않았다는 말뿐인가 ("기말은 아직 몰라", "기말고사는 미정"). 없다·날짜는 아니다."""
    left, right, _ = _exam_scope(text, other.start(), other.end())
    scope = text[left:right]
    return bool(re.search(UNSURE, scope)) and not re.search(rf"{NONE_WORDS}|{DATE}", scope)


def one_exam_date(said: str, quote: str = "") -> str:
    """정기시험 날짜를 한 시험만 말했으면 채울 글 ("중간고사 4월 넷째 주, 기말고사 날짜"). 아니면 빈 글 (r51 바134).
    quote를 주면 그 인용이 요청에 글자 그대로 있고 그 안에 날짜가 있을 때만. 두 날짜를 다 말했으면 정기시험 날짜 항목이 덮이므로 빈 글이다."""
    text = normal(said)
    if quote and not (_quoted(said, quote) and _marked(said, quote, _one_exam)):
        return ""
    found = _dated_exams(text, 0, len(text))
    if not _one_exam(text, 0, len(text)):
        return ""
    key = re.sub(r"\s", "", found[0][1])
    this, other = EXAM_PAIRS[key]
    if not all(_undecided(text, other) for other in re.finditer(OTHER_EXAM[key], text)) or re.search(rf"{found[0][1]}\S*만(?![가-힣]*[들드])", text):
        return ""          # 다른 시험을 말했거나("중간고사는 없고 기말고사만") 그 시험뿐이라 했으면 짐작하지 않는다. 다른 시험이 "아직 몰라"뿐이면 그 날짜를 묻는다 (바139)
    date = re.sub(r"\s+", " ", list(re.finditer(DATE, found[0][0]))[-1][0])
    return f"{this} {date}, {other} 날짜"


COUNT = r"(?:문항|문제|개)(?!\s?(?:씩|마다|당))"          # "1개당 5점"은 수가 아니다 (바138 검토)
NONE = (r"(?:없(?:음|어요|습니다|어|다)(?![가-힣])|없고|없으니|없으므로|없으며|안\s?(?:봐요|봅니다|봄|봐|치러요|해요|합니다|함)(?![가-힣])"
        r"|(?:하지|보지|치르지)\s?않(?:아요|습니다|음|아)(?![가-힣]))")          # "없이", "없다가", "없다고", "안 하면", "보지 않을 수"는 아니다
TYPE_END = r"(?=\s?(?:[,.;]|$|으로|로|만|문항|문제|\d))"
ONLY = _sign(rf"(?<![가-힣])(?:전부|모두)\s(?:다\s)?(?:\d\s?지\s?선다\s?)?(?:{ANY_TYPE})\s?(?:형|식)?{TYPE_END}|(?:{ANY_TYPE})\s?(?:형|식)?\s?(?:으로|로)\s?만(?!들)|(?:{ANY_TYPE})\s?(?:형|식)?\s?만\s?(?:으로|출제)")


_COUNT_HEDGE = (rf"{HEDGE}|까\s?(?:해|요|싶|봐|하|\?)|[을할될낼]지(?![가-힣])|가능할|생각\s?중|안팎|가량|넘게|아닌|또는|내지|(?<=[\d개])\s?(?:이나|나)\s?\d"
                r"|에서\s?\d|중에서|이렇게")          # 문항 수를 무르는 말: 망설임·대략·범위·바꿈 ("5개 낼까 해요", "5개 안팎", "4개나 5개", "5개에서 2개로")
_COUNT_SPREAD = r"\s?(?:문항|문제)?\s?(?:도|포함|위주|중심|비중|섞|많|비율|정도|넣)"          # "문제 20개 서술형 위주로"의 20은 서술형 수가 아니다


def _type_count(word: str) -> Mark:
    """그 유형의 수나 그 유형이 없다는 말 (총 문항 수를 정하는 말)."""
    kind = rf"(?:{word})\s?(?:형|식)?"
    bare = r"(?<![\d,]\s)(?<![\d,])\d+(?!\s?[,~-]\s?\d)(?=\s?(?:[,.;]|$)|\s(?:선택|객관|서답|단답|주관|서술|논술))"          # "선택형 10, 단답형 5, 서술형 2": 단위 없는 수는 쉼표·끝·다른 유형 앞에서만 ("4, 5개"의 4는 아니다)
    absent = r"없(?:음|어요|습니다|다)(?![가-힣])|빼\s?(?:고|주세요|줘|주십시오)(?![가-힣])|제외(?:하고|해\s?주세요|해\s?줘)|넣지\s?않(?:아요|습니다|음)(?![가-힣])|안\s?(?:넣어요|내요|넣습니다)"
    particle = r"(?:은|는|이|가|을|를|으로|로)?"
    return _either(_sign(rf"{kind}\s?(?:문항|문제)?\s?{particle}\s?(?:문항|문제)?\s?(?:{N}\s?{COUNT}|{bare})", clause_not="마다", hedge=_COUNT_HEDGE),          # "서술형 문제 5개", "서술형은 문제 5개" (r52 바138)
                   _sign(rf"{N}\s?{COUNT}\s?(?:은|는|을|를)?\s?{kind}", clause_not="마다", hedge=_COUNT_HEDGE, after_not=_COUNT_SPREAD,
                         before_not=rf"(?:{ANY_TYPE})\s?(?:형|식)?\s?(?:문항|문제)?\s?(?:은|는|이|가|으로|로|위주로?)?\s?$"),          # "객관식 (문제) 15개 서술형"의 15는 서술형이 아니다
                   _sign(rf"{kind}\s?(?:문항|문제)?\s?(?:은|는|이|가)?\s?(?:{absent})", hedge=ABSENT_HEDGE))


def _type_mark(word: str) -> Mark:
    """유형 문항 수: 그 유형의 수, 그 유형이 없다는 말, "전부 객관식"·"객관식으로만"처럼 한 유형만 낸다는 말(다른 유형은 0)."""
    return _either(_type_count(word), ONLY)


POINTS_END = r"(?:\s?점|(?=\s?(?:[,.;]|$)))"          # "만점 3명"의 3은 점수가 아니다
_total = _either(_sign(rf"(?:총|전체|모두|전부|합계)\s?{N}\s?(?:문항|문제)(?!\s?(?:씩|마다))"),
                 _sign(rf"{N}\s?(?:문항|문제)(?!\s?(?:씩|마다))|(?:문항|문제)\s?(?:수\s?)?(?:은|는)?\s?{N}\s?개", clause_not=rf"{ANY_TYPE}|마다|마지막|처음"))
_unit_hours = _either(_sign(rf"단원(?:은|는|이|을)?\s?(?:총\s?)?{N}\s?(?:차시|시간)", after_not=r"\s?(?:씩|마다)"),
                      _sign(rf"{N}\s?(?:차시|시간)", before_not=r"학기|학년|주당|매주|일주일|(?<![가-힣])주\s?$|학점|연간|1\s?년|일\s?년|한\s?해|블록|한\s?번에|하루",
                            after_not=r"\s?(?:씩|마다|도|포함|연속)", clause_not=r"블록|실험|평가|방과후|보충|프로젝트|활동|연속"))
NOT_NEEDED_SIGN = {("course-plan", 4): (rf"(?<![가-힣])(?:정기\s?)?(?:시험|고사|지필(?:고사|평가)?)(?:은|는|이|가|도)?\s?{NONE}"
                                        rf"|자유\s?학[기년](?=이라|라서|라|이에요|예요|입니다|이고|이니|인데|이어서|\s?(?:중|기간|이므로))|{ELEMENTARY}",
                                        r"모의|쪽지|서술|논술|듣기|말하기|쓰기|수행|실기|형성|단원\s?평가|퀴즈|실험"),          # 정기시험이 아닌 시험이 없다는 말
                   ("course-plan", 5): (rf"(?:배정|안내|따로|별도|학교)[가-힣\s]{{0,6}}?교육(?:은|는|이|도)?\s?(?:{NONE}|안\s?받|받지\s?않(?:아요|습니다|음))", ""),
                   ("course-plan", 6): (rf"수행\s?(?:평가)?(?:는|은|이|가|도)?\s?{NONE}", "")}
# (번호) -> 항목마다 (note 이름, PART_HINT의 항목 머리, 표지). 표지가 None이면 note로 지나지 못한다(늘 묻는다)
ITEMS: dict[tuple[str, int], tuple[tuple[str, str, Mark | None], ...]] = {
    ("assessment-items", 2): (("총 문항 수", "총", _total), ("선택형 문항 수", "선택형", _type_mark(TYPE_WORDS["선택형"])), ("서답형 문항 수", "서답형", _type_mark(TYPE_WORDS["서답형"])),
                              ("서술형 문항 수", "서술형", _type_mark(TYPE_WORDS["서술형"])),
                              ("배점 또는 총점", "배점", _sign(rf"(?:배점|문항\s?(?:당|마다|별)|각\s?(?:문항|문제)?|한\s?문항(?:에|당)?)\s?(?:은|는|이)?\s?{N}\s?점|{N}\s?점\s?(?:씩|만점|배점)"
                                                         rf"|(?:총점|만점)\s?(?:은|는|이)?\s?{N}{POINTS_END}|총\s?{N}\s?점|{N}\s?점\s?(?:이\s?)?만점", clause_not=ANY_TYPE))),          # 한 유형의 배점은 전체 배점이 아니다
    ("rubric", 2): (("총점", "총점", _sign(rf"(?:총점|만점|합계)\s?(?:은|는|이)?\s?{N}{POINTS_END}|총\s?{N}\s?점|{N}\s?점\s?(?:이\s?)?만점")),
                    ("평가 영역 수", "평가 영역 수", _sign(rf"{N}\s?(?:개\s?)?(?:영역|요소|항목)|(?:영역|요소|항목)\s?(?:은|는|이)?\s?{N}\s?개")),
                    ("영역별 점수", "영역별 점수", _sign(rf"(?:영역|요소|항목)\s?(?:별|마다|당)\s?(?:으로\s?)?{N}\s?점|각\s?(?:영역|요소|항목)\s?(?:은|는|이)?\s?{N}\s?점|(?:영역|요소|항목)[^.,]{{0,6}}{N}\s?점\s?씩")),
                    ("참여하지 않은 학생의 점수", "수행평가에", _sign(rf"(?:미참여|미제출|결시|불참|안\s?낸|참여하지|참여\s?안|제출하지|기본\s?점수?)[^.,]{{0,12}}?{N}\s?점|{N}\s?점[^.,]{{0,4}}기본\s?점"))),
    ("unit-design", 2): (("단원 차시 수", "단원 차시 수", _unit_hours),
                         ("한 학기 차시 기준", "이 교과의", _sign(rf"(?<![\d년])(?<!\d\s)(?<!다음\s)(?<!다음)(?<!지난\s)(?<!지난)(?:한\s?)?학기\s?(?:당|에|는|에는|은|동안)?\s?(?:총\s?)?{N}\s?(?:차시|시간)"
                                                               rf"|{N}\s?학점|주당\s?{N}|(?<![가-힣])주\s?{N}\s?(?:시간|차시|회)|매주\s?{N}\s?(?:시간|차시|회)(?!\s?[은는])|일주일에\s?{N}",
                                                               clause_not=r"활동|실험|프로젝트"))),          # "1학기 68차시"는 뜻이 갈려 묻는다
    ("course-plan", 4): (("정기시험 날짜", "날짜", _exam_dates), ("정기시험 범위", "범위", None)),
    ("course-plan", 5): (("배정 교육", "교육", _sign(EDU, clause_not="수행")), ("교육 시기", "시기", _sign(WHEN, need=EDU, clause_not="수행")),
                         ("교육 시간", "시간", _sign(rf"{N}\s?(?:시간|차시)", need=EDU, clause_not="수행",
                                                    before_not=r"(?:주당|매주|일주일에?|학기|연간)\s?$|(?<!째)(?<!째\s)(?<![가-힣])주\s?$"))),
    ("course-plan", 6): (("수행평가 과제 이름", "과제", _sign(TASKS, need="수행", clause_not=r"교육(?!\s?과정)|안내|공지")),
                         ("수행평가 시기", "시기", _sign(WHEN, need="수행", clause_not=r"교육(?!\s?과정)|안내|공지")))}
# 번호가 아예 필요 없다는 말을 무르는 말: 요청 어디에든 있으면 받지 않는다 (그 시험·교육·때만 없다는 말, 다른 학기, 이번 주, 이후, 전해 들음 등)
BUT_COMMON = (rf"이번\s?주|이후|끝나(?:면|고)|부터는|전에만|만\s?(?:봐|봄|본|치|있|해)|한\s?번|올해\s?(?:부터|새로)|생겼|생긴|다음\s?학기|작년|부담|걱정|수\s?없|아니(?:래|라)|{UNSURE}|{REPORTED}"
              r"|(?<![가-힣\d])[12]\s?학기\s?(?:에|엔|에는|는|은)\s|\d\s?월\s?(?:에|엔|에는|은|는)?\s?(?:시험|고사|지필|수행|교육|만|한\s?번|없)")
NOT_NEEDED_BUT = {("course-plan", 4): rf"{BUT_COMMON}|중간|기말|\d\s?차(?!시)\s?(?:고사|시험|지필|평가|수행)?|첫\s?번째|두\s?번째|시험\s?(?:은|는)?\s?(?:봐|봅|있)|자유\s?학[기년][가-힣]{{0,2}}\s?(?:\d|아니|다음|끝|작년|내년)",
                  ("course-plan", 5): rf"{BUT_COMMON}|{EDU}",
                  ("course-plan", 6): rf"{BUT_COMMON}|중간|기말|\d\s?차(?!시)\s?(?:고사|시험|지필|평가|수행)?|전에|후에"}
ELEMENTARY_BUT = r"(?:초\s?[1-6]|초등|[4-6]\s?학년)\w{0,2}\s?(?:때|에서|과정|내용|수준|부터|복습|연계|을\s?마친|마친|졸업|자녀|딸|아들|둔|이\s?올라)|교사|출신|교생|임용|전근|대학"
SIGN = {"총 문항 수": "총·전체와 수+문항(유형 낱말이 없는 마디)", "선택형 문항 수": "선택형 낱말과 수+문항·개", "서답형 문항 수": "서답형 낱말과 수+문항·개",
        "서술형 문항 수": "서술형 낱말과 수+문항·개", "배점 또는 총점": "배점·문항당·각·만점과 수+점", "총점": "총점·만점과 수+점", "평가 영역 수": "수+개 영역",
        "영역별 점수": "영역별·각 영역과 수+점", "참여하지 않은 학생의 점수": "미참여·미제출·결시와 수+점", "단원 차시 수": "단원과 수+차시(학기·주당 기준이 아닌 것)",
        "한 학기 차시 기준": "한 학기 수+차시·학점·주당", "정기시험 날짜": "두 시험(중간·기말)마다 붙은 날짜", "배정 교육": "OO교육", "교육 시기": "OO교육과 월·째 주",
        "교육 시간": "OO교육과 수+시간", "수행평가 과제 이름": "수행평가와 과제 이름(보고서·발표 등)", "수행평가 시기": "수행평가와 월·째 주"}
SIGN_NOTE = "부정·대략·지난 일·불확실한 말(말고, 아니, 정도, 작년, 아직 등)이 함께 있으면 받지 않음"


def normal(said: str) -> str:
    """띄어쓰기는 하나로, 줄바꿈은 그대로 (줄이 바뀌면 마디도 바뀐다)."""
    return re.sub(r"[^\S\n]+", " ", re.sub(r"[^\S\n]*\n\s*", "\n", said)).strip()


def _places(said: str, quote: str) -> tuple[str, list[tuple[int, int]]]:
    """요청 글(띄어쓰기 하나로)과, 인용이 나오는 자리들. 띄어쓰기와 따옴표는 너그럽게 맞추되, 인용은 낱말 머리에서 시작해야 한다("2학기"의 "학기"는 아니다)."""
    text = normal(said)
    kept = [index for index, char in enumerate(text) if not re.match(rf"[\s{QUOTES}]", char)]
    squeezed, piece = "".join(text[index] for index in kept), flat(quote)
    if not piece:
        return text, []
    found = [(kept[match.start()], kept[match.start() + len(piece) - 1] + 1) for match in re.finditer(re.escape(piece), squeezed)]
    return text, [(start, end) for start, end in found if start == 0 or not re.match(r"[가-힣A-Za-z\d]", text[start - 1])]


def _marked(said: str, quote: str, mark: Mark) -> bool:
    """인용이 요청에 나오는 모든 자리에서 표지가 맞는가."""
    text, places = _places(said, quote)
    return bool(places) and all(mark(text, start, end) for start, end in places)


def flat(text: str) -> str:
    """글자 그대로 견줄 꼴: 띄어쓰기와 따옴표만 너그럽게 본다."""
    return re.sub(rf"[\s{QUOTES}]", "", text)


def item_names(place: tuple[str, int]) -> list[str]:
    return [name for name, _, _ in ITEMS.get(place, ())]


def all_item_names() -> list[str]:
    return list(dict.fromkeys(name for items in ITEMS.values() for name, _, _ in items))


def _quoted(said: str, quote: str) -> bool:
    return len(flat(quote)) >= QUOTE_MIN and flat(quote) in flat(said)


def _needless(place: tuple[str, int], quote: str, said: str = "") -> bool:
    """번호가 아예 필요 없다는 말인가: 인용에 그 말이 있고, 요청 어디에도 무르는 말이 없다. 초등 표시는 요청에 중·고 학년이 없을 때만."""
    sign, other = NOT_NEEDED_SIGN.get(place, ("", ""))
    said = said or quote
    if not sign or not _marked(said, quote, _sign(sign, clause_not=other, hedge=ABSENT_HEDGE)):
        return False
    text = normal(said)
    if re.search(NOT_NEEDED_BUT[place], text):
        return False
    by_level = not _marked(said, quote, _sign(sign.replace(f"|{ELEMENTARY}", ""), clause_not=other, hedge=ABSENT_HEDGE))
    return not (by_level and (re.search(SECONDARY, text) or re.search(ELEMENTARY_BUT, text)))


def _why(said: str, named: list[str], quote: str, place: tuple[str, int], whole_name: str) -> str:
    """받지 않는 까닭. 받으면 빈 글."""
    marks = {name: mark for name, _, mark in ITEMS[place]}
    if len(named) > 1:
        return "이름 여럿을 쉼표로 묶음"
    if not _quoted(said, quote):
        return "요청을 글자 그대로 옮긴 말이 아님(네 글자 넘게)"
    if _needless(place, quote, said):
        return ""
    if named[0] == whole_name:
        return "번호 이름으로는 받지 않음(번호가 필요 없다는 말일 때만). 항목 이름마다 한 줄로 옮김"
    mark = marks[named[0]]
    return "표지를 정할 수 없어 늘 묻는 항목" if not mark else "" if _marked(said, quote, mark) else f"인용에 {SIGN[named[0]]}이(가) 없음({SIGN_NOTE})"


def covered(said: str, notes: list[tuple[str, str]], place: tuple[str, int], whole_name: str) -> tuple[set[str], list[tuple[str, str]]]:
    """그 번호에서 note로 덮은 항목 머리와, 받지 않을 note (이름, 까닭)."""
    keys, refused = set(), []
    heads = {name: key for name, key, _ in ITEMS[place]}
    for given, quote in notes:
        named = [name.strip() for name in given.split(",")]
        mine = [name for name in named if name in heads or name == whole_name]
        if not mine:
            continue
        why = _why(said, named, quote, place, whole_name)
        if why and mine[0] == "정기시험 날짜" and len(named) == 1 and one_exam_date(said, quote):
            continue          # 한 시험 날짜만 옮김: 받되 덮지 않는다. 질문 줄에 그 날짜를 채우고 남은 것을 묻는다 (바134)
        refused += [(mine[0], why)] if why else []
        keys |= set() if why else set(heads.values()) if mine[0] == whole_name or _needless(place, quote, said) else {heads[mine[0]]}
    return keys, refused


def _spans(raw: str) -> list[str]:
    """요청의 이어진 조각들 (마디·줄바꿈·괄호로 끊고, 낱말 열두 개까지), 짧은 것부터. 가려질 조각은 옮길 수 없다."""
    said = re.sub(r"\s+", " ", raw).strip()
    cuts = [0, *(match.end() for match in re.finditer(r"[.,!?]\s?|\n", raw)), len(raw)]
    spans = [re.sub(r"\s+", " ", raw[start:end]).strip(" .,!?") for index, start in enumerate(cuts) for end in cuts[index + 1:]]
    tokens = re.findall(r"[^\s()]+", said)
    spans += [" ".join(tokens[start:start + size]).strip(" .,!?") for size in range(1, QUOTE_WORDS + 1) for start in range(len(tokens) - size + 1)]
    return sorted({span for span in spans if hide_private(span) == span and _quoted(said, span)}, key=lambda span: (len(span), span))


def told_items(raw: str, place: tuple[str, int]) -> dict[str, tuple[str, str]]:
    """요청에 그 항목의 표지가 든 가장 짧은 조각: note 이름 -> (항목 머리, 조각). 번호가 필요 없다는 말이 있으면 {WHOLE: (WHOLE, 조각)}.
    막지 않는 알림과 쓸 명령이 같은 조각을 쓰므로, 그대로 따르면 지난다."""
    spans = _spans(raw)
    needless = next((span for span in spans if _needless(place, span, raw)), "")
    if needless:
        return {WHOLE: (WHOLE, needless.replace('"', "'"))}
    found = {}
    for name, key, mark in ITEMS.get(place, ()):
        quote = next((span for span in spans if mark and _marked(raw, span, mark)), "")
        found |= {name: (key, quote.replace('"', "'"))} if quote else {}
    return found


# 여러 항목 번호의 빠짐 검사 (r50). 파일 수 한도(스킬마다 200개) 때문에 따로 떼지 않는다
REASON = re.compile(r"^(?:-\s+)?([^:：]+)[:：]\s*((?=.*[\w가-힣].*[\w가-힣]).+)$")          # "이름: 까닭" 한 줄. 까닭이 요청의 말과 겹치는지는 answer_said._unproven이 본다


def notes_of(reading: str) -> list[tuple[str, str]]:
    """"요청 풀이" 칸의 (이름, 까닭) 줄들."""
    return [(match[1], match[2]) for match in filter(None, map(REASON.match, map(str.strip, reading.splitlines())))]


def missing_parts(said: str, source: Source, asked: dict[int, str], notes: list[tuple[str, str]], needless: Callable[[int], bool]) -> list[str]:
    """2번부터, 여러 항목으로 된 번호에서 AI가 묻지 않았고 note로도 덮지 않은 항목 (r50, main 결정 2026-12-18): 요청의 낱말로 "교사가 말함"을 짐작하지 않고,
    요청을 글자 그대로 옮긴 항목마다의 --said-note에 그 항목의 표지가 있을 때만 덮는다 (answer_parts.covered). 인용 하나로 번호 전체를 지나지 못한다 (바129)."""
    problems = []
    for place, hints in PART_HINT.items():
        skill, number = place
        if skill != source.skill or number > len(source.ask.items) or number in asked and not asked[number]:
            continue          # 번호 전체를 물었다
        item, original = asked.get(number, ""), source.ask.items[number - 1]
        what, shape = re.split(r"[:(—]", original)[0].strip().rstrip("?"), shape_of(original)
        if not shape or needless(number):
            continue
        done, _ = covered(said, list(notes), place, what)
        names = [name.strip() for name in shape.parts[::2]]
        open_ = [name for name in names for key, hint in hints.items() if name.startswith(key) and key not in done]          # 덮지 않은 항목
        missed = [name for name in open_ if not (item and asked_part(PAREN.sub("", item), name, hint_of(hints, name)))]          # 괄호 속 예시("예: 한 학기 64차시")는 물은 항목이 아니다 (넷째 검토)
        counted = counted_types(said, notes) if place == ("assessment-items", 2) else set()
        missed = settled_parts(said, notes, place, missed)
        types_done = all(any(name.startswith(kind) and (name in open_ and name not in missed or kind in counted) for name in names) for kind in TYPES)          # 물었거나, 수·없음을 말한 유형 ("객관식으로만"은 수가 아니다)
        missed = [name for name in missed if not (name.startswith("총 ") and types_done and place == ("assessment-items", 2))]          # 세 유형의 수를 다 물었거나 덮으면 총 문항 수도 정해진다
        if missed:
            keep = open_ if item else missed
            problems.append(say("said_part", number=number, what=", ".join(PAREN.sub("", name) for name in missed), fixed=whole_form(source, number, keep), name=what,
                                items=", ".join(name for name, _, _ in ITEMS[place]), command=_part_command(said, source, number, keep, place, what)))
    return problems


def settled_parts(said: str, notes: list[tuple[str, str]], place: tuple[str, int], names: list[str]) -> list[str]:
    """받은 note의 수로 정해지는 항목을 뺀 이름들 (바149 A·C): 합이 맞아 0인 유형, 영역 수 × 영역별 점수로 정해진 총점."""
    if place == ("assessment-items", 2):
        zero = zero_types(said, notes)
        return [name for name in names if not any(name.startswith(kind) for kind in zero)]
    if place == ("rubric", 2) and rubric_total(said, notes):
        return [name for name in names if not name.startswith("총점")]
    return names


def refused_notes(said: str, source: Source, notes: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """여러 항목 번호의 note 가운데 받지 않을 것 (이름, 까닭)."""
    places = [place for place in ITEMS if place[0] == source.skill and place[1] <= len(source.ask.items)]
    return [found for place in places for found in covered(said, notes, place, re.split(r"[:(—]", source.ask.items[place[1] - 1])[0].strip().rstrip("?"))[1]]


def hint_of(hints: dict[str, str], name: str) -> str:
    return next(hint for key, hint in hints.items() if name.startswith(key))


def _part_command(said: str, source: Source, number: int, keep: list[str], place: tuple[str, int], what: str) -> tuple[str, tuple[str, ...]]:
    """교사가 요청에서 이미 말했을 때 쓸 꼴: 요청에 표지가 든 조각이 있는 항목은 note로, 나머지는 묻는다. (그 번호의 --ask 꼴 또는 빈 글, note들)."""
    told = told_items(said, place)
    if WHOLE in told:
        return "", (f"{what}: {told[WHOLE][1]}",)
    heads = {key: name for name, key, _ in ITEMS[place]}
    noted = {name: quote for name, (key, quote) in told.items() if any(part.startswith(key) for part in keep)}
    left = [part for part in keep if not any(part.startswith(key) and heads[key] in noted for key in heads)]
    if place == ("assessment-items", 2) and len(counted_types(said, list(noted.items()))) == len(TYPES):
        left = [part for part in left if not part.startswith("총 ")]          # 세 유형의 수·없음을 다 옮기면 총 문항 수도 정해진다 (missing_parts와 같은 규칙)
    left = settled_parts(said, list(noted.items()), place, left)          # 합이 맞아 0인 유형, 곱으로 정해진 총점 (바149 A·C)
    partial = next((span for span in _spans(said) if place == ("course-plan", 4) and "정기시험 날짜" not in noted and one_exam_date(said, span)), "")
    noted |= {"정기시험 날짜": partial.replace('"', "'")} if partial else {}          # 한 시험 날짜: 옮겨도 날짜 항목은 그대로 묻는다 (바134)
    return (whole_form(source, number, left) if left else ""), tuple(f"{name}: {quote}" for name, quote in noted.items())


# 학습지 유형 (r51 바131): 목록(개념 정리·활동지·형성평가·복습) 밖 유형은 학습지 낱말 바로 앞의 이 말만 유형으로 본다 ("다항식 학습지"의 다항식은 단원이다)
OTHER_TYPES = r"익힘\s?문제|익힘|연습\s?문제|연습|문제\s?풀이|풀이|예습|보충|심화|탐구|실험|관찰|오답|받아쓰기|독해|어휘|단어|계산"
SURE_TYPES = r"익힘\s?문제|익힘|연습\s?문제|연습|문제\s?풀이|예습|오답|받아쓰기"          # note 없이도 유형으로 읽는 말. 계산·풀이·관찰·어휘는 단원 이름("식의 계산", "실험 관찰")에, 심화·보충은 학생 수준 항목에 겹친다 (바137 검토)
_SHEET = r"\s?(?:용\s?)?(?:학습지|활동지|프린트|문제지)"
_OTHER_TYPE = rf"(?<![가-힣])(?<!의\s)(?:{OTHER_TYPES})(?={_SHEET})"          # "○○의 계산 학습지"의 계산은 단원 이름이다
_SURE_TYPE = rf"(?<![가-힣])(?<!의\s)(?:{SURE_TYPES})(?={_SHEET})"
# 유형을 무르는 말: 부정·뺌·이미 있음·지난 일·불확실·"~ 같은 거". 쪽수·문항에 붙은 "정도"나 "더·먼저·명"은 유형과 관계없어 HEDGE를 쓰지 않는다 (바137 검토: "익힘 학습지 2쪽 정도로"의 익힘을 버렸다)
TYPE_HEDGE = (rf"{UNSURE}|{REPORTED}|(?<!기)말고|아니|않|안\s?(?:돼|되|됨|하|넣|내)|지\s?말|빼|제외|필요\s?없|없어도|이미|싫|대신|바꿔|바꾸|같은|비슷")
_TYPE_ROUGH = rf"{_SHEET}\s?(?:[은는이가]\s?)?(?:정도|쯤|내외|류|느낌)"          # 유형 낱말에 바로 붙은 대략 ("익힘 학습지 정도")


def _sheet_type_mark(pattern: str) -> Mark:
    return _sign(pattern, hedge=TYPE_HEDGE, after_not=_TYPE_ROUGH)


def said_type(said: str) -> str:
    """요청에서 학습지 낱말 바로 앞에 붙은 목록 밖 유형("익힘 학습지"의 익힘) 하나. 무르는 말이 든 마디("작년엔 익힘 학습지였는데")이거나 둘 이상이면 빈 글 (r51 바137)."""
    text, mark = normal(said), _sheet_type_mark(_SURE_TYPE)
    found = {re.sub(r"\s+", " ", match[0]) for match in re.finditer(_SURE_TYPE, text) if mark(text, match.start(), match.end())}
    return found.pop() if len(found) == 1 else ""


def noted_type(said: str, reason: str, every: list[str]) -> list[str]:
    """--said-note "유형: 까닭"이 가리키는 유형: 까닭에 목록 유형이 하나 있으면 그것, 없으면 까닭과 요청에 함께 있는 목록 밖 유형 하나(요청에 적힌 그대로).
    목록 밖 유형은 무르는 말(말고, 아니, 정도, 작년 등)이 든 마디면 받지 않는다. 정할 수 없으면 빈 목록 (그 note는 받지 않는다)."""
    text, mark = normal(said), _sheet_type_mark(_OTHER_TYPE)
    named = [name for name in every if flat(name) in flat(reason) and _said_plainly(text, name)]          # 요청에 있고 무르지 않은 목록 유형만 ("복습 학습지는 말고"는 아니다)
    found = {re.sub(r"\s+", " ", match[0]) for match in re.finditer(_OTHER_TYPE, text) if flat(match[0]) in flat(reason) and mark(text, match.start(), match.end())}
    if len(named) == 1 and not found:
        return named
    return sorted(found) if len(found) == 1 and not named else []          # 목록 유형과 목록 밖 유형이 함께면("익힘 활동지") 정하지 않고 모두 묻는다


def said_plainly(said: str, name: str) -> bool:
    return _said_plainly(normal(said), name)


def _said_plainly(text: str, name: str) -> bool:
    """목록 유형 이름이 요청에 있고, 그 마디에 무르는 말(말고, 아니, 정도, 작년 등)이 없는 자리가 있는가."""
    mark = _sheet_type_mark(r"\s?".join(map(re.escape, name.replace(" ", ""))))
    return any(mark(text, found.start(), found.end()) for found in re.finditer(r"\s?".join(map(re.escape, name.replace(" ", ""))), text))


# 바149 A·C (r57 문항 1 r9): 받은 note의 수로 정해지는 항목. 수를 읽지 못하는 인용이 하나라도 있으면 정하지 않는다 (지금처럼 묻는다)
_WORD_NUMBERS = {"한": 1, "두": 2, "세": 3, "네": 4, "다섯": 5, "여섯": 6, "일곱": 7, "여덟": 8, "아홉": 9, "열": 10, "스무": 20, "서른": 30}
_VALUE = rf"(?<![~\-]\s)(?<![~\-])({N})"          # "1~4점"의 4는 정한 값이 아니다
_TOTAL_VALUE = rf"{_VALUE}\s?(?:문항|문제)(?!\s?(?:씩|마다))"
_AREA_VALUE = rf"{_VALUE}\s?(?:개\s?)?(?:영역|요소|항목)|(?:영역|요소|항목)\s?(?:은|는|이)?\s?{_VALUE}\s?개"
_POINT_VALUE = rf"{_VALUE}\s?점"


def _type_value(word: str) -> str:
    """유형 낱말에 붙은 수+문항·개 ("5지선다 12개"의 12. 5지선다의 5는 유형 낱말 앞이라 읽지 않는다)."""
    return rf"(?:{word})\s?(?:형|식)?\s?(?:문항|문제)?\s?(?:은|는|이|가|을|를|으로|로)?\s?(?:문항|문제)?\s?{_VALUE}\s?{COUNT}|{_VALUE}\s?{COUNT}\s?(?:은|는|을|를)?\s?(?:{word})"


def _value(quote: str, pattern: str) -> int | None:
    """인용에서 읽은 수 하나. 없거나 서로 다른 수가 둘 이상이면 None."""
    found = {next(group for group in match.groups() if group) for match in re.finditer(pattern, quote)}
    numbers = {int(text) if text.isdigit() else _WORD_NUMBERS.get(text) for text in found}
    return numbers.pop() if len(numbers) == 1 and None not in numbers else None


def _accepted(said: str, notes: list[tuple[str, str]], place: tuple[str, int]) -> dict[str, list[str]]:
    """받는 note의 인용: 항목 이름 -> 인용들."""
    names = item_names(place)
    out: dict[str, list[str]] = {}
    for name, quote in notes:
        if name in names and not _why(said, [name], quote, place, ""):
            out.setdefault(name, []).append(quote)
    return out


def _one_value(quotes: list[str] | None, pattern: str) -> int | None:
    values = {_value(quote, pattern) for quote in quotes or []}
    return values.pop() if len(values) == 1 else None


def zero_types(said: str, notes: list[tuple[str, str]]) -> set[str]:
    """평가문항 2번: 받은 유형별 수의 합이 받은 총 문항 수와 같으면, 말하지 않은 유형은 0이다 ("15문항 … 5지선다 12개, 서술형 3개"의 서답형)."""
    accepted = _accepted(said, notes, ("assessment-items", 2))
    total = _one_value(accepted.get("총 문항 수"), _TOTAL_VALUE)
    counts = {kind: _one_value(accepted[f"{kind} 문항 수"], _type_value(TYPE_WORDS[kind])) for kind in TYPES if f"{kind} 문항 수" in accepted}
    if total is None or not counts or None in counts.values() or sum(counts.values()) != total:
        return set()
    return {kind for kind in TYPES if kind not in counts}


def rubric_total(said: str, notes: list[tuple[str, str]]) -> int | None:
    """수행평가 2번: "M개 영역"과 "각 영역 N점"을 둘 다 받으면 총점은 M×N."""
    accepted = _accepted(said, notes, ("rubric", 2))
    areas, points = _one_value(accepted.get("평가 영역 수"), _AREA_VALUE), _one_value(accepted.get("영역별 점수"), _POINT_VALUE)
    return areas * points if areas and points else None


def counted_types(said: str, notes: list[tuple[str, str]]) -> set[str]:
    """평가문항 2번에서 note의 인용이 그 유형의 수나 없다는 말인 유형. 세 유형이 다 이렇거나 물었을 때만 총 문항 수가 정해진다."""
    kinds = {f"{kind} 문항 수": kind for kind in TYPES}
    return {kinds[name] for name, quote in notes if name in kinds and _quoted(said, quote) and _marked(said, quote, _type_count(TYPE_WORDS[kinds[name]]))}
