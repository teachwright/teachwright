"""교사의 요청 문장(--said)과 물을 항목을 견준다 (answer_build.py가 부름). 표준 라이브러리만 쓴다.

도구가 교사의 말을 모르면 AI가 잘못 옮겨도 알 수 없다: 말한 "공개수업 여부"를 다시 묻고, "시험 문제"를 정기시험으로 정했다 (2026-12-18).
막는 근거로는 확실한 꼴만 쓴다. 그래도 잘못 막히면 "요청 풀이" 칸에 "쪽수: 교과서 쪽수를 말함"처럼 까닭을 적어 지나간다.
교사가 나중에 한 말은 요청 문장에 이어 적게 한다."""

from __future__ import annotations

import datetime
import re

from answer_items import asked_part, whole_form, file_names, LAST_PAREN, PAGES, PAREN, SEPARATOR, shape_of, TYPE_LABEL, chosen_types, label_of, told_form, type_line, types_of, without_label
from answer_notes import say
from answer_parts import LEFT_TO_AI, PART_HINT as _PART_HINT, REASON, TYPES as _TYPES, all_item_names, missing_parts, normal as lined_text, noted_type, notes_of, refused_notes, said_plainly, said_type
from answer_rules import bare, words
from answer_private import private_kinds
from answer_sources import YEAR_ASK_MONTHS, Source

TODAY_SAID = re.compile(r"\d{4}년\s?\d{1,2}월\s?\d{1,2}일")
SAID, READING, MAX_SAID = "요청", "요청 풀이", 400
ASK_YEAR, TOLD_YEAR = "묻기", "교사가 말함:"
UNKNOWN = "모름"
NO_CREDIT_HERE = "학점: 초·중학교에 없어 함께 뺌"
IF_ANY = "있으면 알려 주세요"
WHOLE_COUNT = "총 ○문항 = "
USE_ITEM = "용도(형성평가·단원평가·정기시험)"
SLIDES = ("class-slides", 2)
FOUND_FOR_YOU = "찾아 드립니다"                     # 성취기준에 붙은 괄호. 성취기준을 빼면 함께 뺀다
NOTED = ("받은 파일", "단원", "유형", "쪽수", "슬라이드 수", "문항 수", "용도", "학년도")          # 낱말 표에 이름이 없는 항목

# ── "이미 말했다"고 볼 수 있는 꼴 ──
# 두 갈래다. …_TOLD는 막는 근거라 확실한 꼴만 둔다. …_HINT와 …_SAID는 "말했을 수도 있다"는 꼴이라 넓게 두고, 이것이 하나도 없을 때만 막는다.
# 낱말 하나로 정하지 않는다: "교과서 45쪽", "사진 5장", "단원 5개 중 3단원", "기말고사 수준"은 분량, 학년, 용도를 말한 것이 아니다 (2026-12-18 검토).
# 다른 자료를 함께 말한 요청. 수와 학년도와 용도가 그 자료의 것일 수 있어 막는 근거로 쓰지 않는다
OTHER_THING = re.compile(r"참고|기출|수능|모의|처럼|같은|비슷|수준|고쳐|바꿔|바꾸|바뀌|바뀔|줄여|변형|기존|지난|저번|작년|이전|올린|첨부|바탕|파일|있는데|있던|아직|개정|때\s?배[운웠]|교육과정")
OLD_THING = re.compile(r"(?:지난|기존|저번|작년|이전|올린|첨부)[^,.]{0,8}$")
OTHER_PAGES = re.compile(r"실험\s?관찰|국어\s?활동|수학\s?익힘|워크북|문제집|지도서|활동책|색종이|포스트잇|도화지|스티커|준비물|\d\s?(?:장|쪽)\s?[,와과]\s?\d{1,2}\s?(?:장|쪽)|(?<![가-힣])(?:글|시)(?:[을를은이]?\s)|(?<![가-힣])시[.,]?$|교과서|익힘|본문|지문|소설|동화|기사|책|사진|그림|영상|카드|원고|단원\s?\d(?!\d|\s?(?:차시|/))|모둠")
ASKING = r"(?:만들어\s?(?:줘|주|줄|달)|만들기|필요(?!\s?(?:없|는\s?없))|부탁|제작|뽑아|작성|해\s?(?:줘|주)|주세요|이?요(?![가-힣])|[.,!?]|$)"


ASKING_VERB = ASKING.replace("|[.,!?]|$", "")
# 아직 정하지 못했거나 물어봐 달라는 말. 이 말이 있으면 그 값을 말한 것으로 보지 않는다
UNDECIDED = re.compile(r"고민|미정|아직|모르|몰라|못\s?정|안\s?정|정하지|나중에|다음에\s?알려|의논|상의|물어|여쭤|[가-힣][할될줄일]지|[있없좋을]을지|까\s?말까|수도\s?있|\s또는\s|처음이라|어떤\s?게|인지(?!도)|추천|골라|정해\s?(?:줘|주|달)|예정")


def _clear(mark: str, *vetoes: re.Pattern, flags: int = 0):
    """그 꼴이 있고, 다른 자료를 가리킬 수 있는 말은 없는가."""
    shape = re.compile(mark, flags)
    return lambda said: bool(shape.search(said)) and not any(veto.search(said) for veto in vetoes)


def _decided(mark: str, *vetoes: re.Pattern, flags: int = 0, near: re.Pattern | None = None):
    """_clear와 같고, 정하지 못했다는 말이 있으면 말한 것으로 보지 않는다. near는 그 꼴이 든 마디에 있을 때만 막는 말이다
    ("교과서 올렸어요. 학습지 1~2장"의 교과서는 학습지의 쪽수를 가리지 않는다)."""
    told = _clear(mark, UNDECIDED, *vetoes, flags=flags)
    if near is None:
        return told
    shape = re.compile(mark, flags)
    return lambda said: told(said) and any(not near.search(re.split(r"[.!?\n]", said[:found.start()])[-1] + found.group()) for found in shape.finditer(said))


# 값(총점, 차시, 학급 수)은 그 구절을 끝까지 읽을 수 있을 때만 교사가 말한 값으로 본다. "내용 20점 만점", "옆 반 선생님은 3개 반", "5차시는 실험으로"처럼
# 모르는 낱말이 곁에 있으면 일부나 남의 값일 수 있다. 낱말을 하나씩 막으면 새 사연마다 물을 항목이 사라졌다 (2026-12-18 새 검토)
_END = r"(?:이랑|랑|하고|으로|로|에|을|를|은|는|이|가|의|요|야|이야|이에요|예요|입니다|이고|이며|임|짜리|쯤)"
_CALM = (r"(?:총|총점|만점|합계|약|딱|저는|제가|전|맡은|맡아요|맡았어요|맡고|있어요|있습니다|맡습니다|가르쳐요|가르칩니다|학급|반|분량|정도|내외|안팎|이내|주당|일주일|수업|시수|시간|단원|차시|수|문항|문제|할게요|해요|하려고요|하면|돼요|됩니다|입니다|예요|이에요|"
         r"해줘|해|줘|주세요|만들어줘|만들어|만들어주세요|설계해줘|설계해|설계|짜줘|짜|작성해줘|작성해|출제해줘|출제해|내|내줘|뽑아줘|뽑아|부탁해|부탁해요|부탁드려요|부탁드립니다|좀|그리고|올해|내년|이번|담임|담임인데)")


def _calm(token: str) -> bool:
    """값의 곁에 있어도 그 값이 전체의 값임을 흐리지 않는 낱말인가."""
    if re.fullmatch(r"['\"‘“][^'\"‘’“”]{1,20}['\"’”]", token):          # 따옴표로 묶은 단원 이름
        return True
    return bool(re.fullmatch(rf"(?:{GRADE}|{SUBJECT}|{_THING}|계획|표|진도|수행|평가|수행\s?평가|채점\s?기준표?|채점|영역|것|들어가요|들어갑니다|들어가고|계획서?|기준표?|지도안|고사|시험|중간|기말|중간고사|기말고사|정기시험|설계서?|\d+\S{{0,6}}|{_CALM}){_END}*", token, re.I))


def _value(mark: str, *vetoes: re.Pattern, sure_shape: bool = False):
    """값이 하나이고, 그 구절을 끝까지 읽을 수 있거나 만들 것을 부탁하는 구절에서 값의 앞뒤 낱말을 읽을 수 있는가.
    sure_shape는 꼴만으로 값이 분명한 것("3/8차시")이라, 만들 것과 같은 구절이면 앞 낱말(단원 이름)을 보지 않는다."""
    decided, shape = _decided(mark, *vetoes), re.compile(mark)

    def check(said: str) -> bool:
        if not decided(said) or len({re.sub(r"\s", "", found.group()) for found in shape.finditer(said)}) != 1:
            return False
        for clause in re.split(r"[.,!?;]+(?:\s|$)", said):
            for found in shape.finditer(clause):
                before, after = clause[:found.start()].split(), re.sub(r"^\S*", "", clause[found.end():]).split()
                near = [*before[-1:], *after[:1]]
                if all(map(_calm, [*before, *after])) or re.search(_THING, clause, re.I) and (all(map(_calm, near)) or after[:1] == ["단원"] or sure_shape and all(map(_calm, after[:1]))):
                    return True
        return False
    return check


# ── 목록으로 묻는 항목 ──
LEVEL = r"(?:(?<![가-힣\d])[초중고][1-6](?![\d가개명권차번분월단과주]|학년도)|(?:초등|중|고등)(?:학교)?\s?[1-6]\s?학년(?!도)|(?<![\d대])(?<!대\s)[4-6]\s?학년(?!도))(?!\s?(?:때|에서|과정|내용|수준|부터|복습|을\s?마친|졸업|자녀|딸|아들|을\s?둔|이\s?올라))"          # "초6 복습", "초5 딸을 둔", "사범대 4학년"은 만들 것의 학년이 아니다 (r49 B1 다섯째 검토)
GRADE = rf"(?:{LEVEL}|(?<!\d)[1-6]\s?학년(?!도|\s?(?:때|에서|과정|내용|수준|부터)))"
SUBJECT = (r"(?:국어|수학|영어|과학|사회|역사|한국사|세계사|도덕|음악|미술|체육|한문|실과|기술[·\s]?가정|정보|보건|물리학?|화학|생명과학|지구과학|문학|미적분|기하|"
           r"통합과학|통합사회|공통국어|공통수학|공통영어|확률과\s?통계|일본어|중국어)[12ⅠⅡ]?(?![가-힣\d])(?!\s*(?:윤리|통신|교육|대회|축제|행사|감상|정서|보호|줄넘기|탐방|체험|캠프|동아리|치료|적응|봉사|연극|놀이|상담|한마당|상자|신문|잡지|도서|퀴즈\s?대회))")
WITH_SUBJECT = rf"{GRADE}\s*(?:[12]\s?학기\s*)?['\"‘“]?{SUBJECT}"
WHOLE_TOTAL = re.compile(r"영역\s?마다|영역별|각\s|씩|당\s|점\s?중(?![1-3](?!\d)|학)|또는|하나|지필|안\s?정")
_SCHOOL = re.compile(r"초등|중학|고등|(?<![가-힣])(?:초|중|고)(?=\s)")
_ONE_GRADE = re.compile(r"[1-6](?=\s?학년)|(?<=[초중고])[1-6](?!\d)")


def _single(check):
    """학년을 하나만 말했을 때만. "중3인데 중2 과학", "초3~4학년군"은 어느 학년 것인지 알 수 없다."""
    return lambda said: check(said) and len(set(_ONE_GRADE.findall(said))) == 1 and "학년군" not in said


_LEVEL, _GRADE = _single(_clear(LEVEL)), _single(_clear(GRADE))
_THING = r"(?:학습지|활동지|프린트|진도\s?(?:계획|표)|교과\s?진도|평가\s?계획|지도안|수업안|단원\s?(?:설계|평가)|수업\s?(?:PPT|피피티)|PPT|피피티|문제|문항|시험지|채점\s?기준)"
_NEAR, _SUBJECTS = re.compile(WITH_SUBJECT), re.compile(SUBJECT)
_BEFORE_THING = re.compile(rf"{SUBJECT}\s*{_THING}", re.I)


def _subject_said(said: str) -> bool:
    """"중2 과학"이거나, 과목이 하나뿐이면서 만들 것에 바로 붙은 꼴 ("수학 진도계획. 중3")."""
    return bool(_NEAR.search(said)) or bool(_BEFORE_THING.search(said)) and len(set(_SUBJECTS.findall(said))) == 1 and not OTHER_THING.search(said)


# "3학년 수학"은 초·중·고를 알 수 없다. 학교급까지 말했을 때만 학년을 말한 것으로 본다
# 중·고에서 "중2 담임"은 맡은 반의 학년이지 수업하는 학년이 아닐 수 있다 (초등 담임은 자기 반을 가르친다)
_HOMEROOM = re.compile(r"(?<![가-힣])(?:중|고|중학교|고등학교)\s?[1-3]\s?(?:학년)?\s?(?:\d{1,2}\s?반\s?)?담임")
TOLD = {"학년": lambda said: not _HOMEROOM.search(said) and (_LEVEL(said) or bool(_SCHOOL.search(said)) and _GRADE(said)), "학교급": _single(_clear(LEVEL)), "교과": _subject_said, "과목": _subject_said,
        "맡은 학급": _value(r"(?<![\d~\-])\d{1,2}\s?개\s?(?:반|학급)(?!\s?중)", OTHER_THING),
        "학기": _value(r"(?<!\d)[12]\s?학기", OTHER_THING), "학점": _value(r"(?<!\d)\d\s?학점", OTHER_THING),
        "차시": _value(r"(?<!\d)\d{1,2}\s?/\s?\d{1,2}\s?차시|\d\s?차시\s?중\s?(?:첫|\d)", OTHER_THING, sure_shape=True),
        "총점": _value(r"총점[은는이]?\s*\d|(?<!\d)\d{1,3}\s?점\s?만점|만점\s*\d|총\s?\d{2,3}\s?점", OTHER_THING, WHOLE_TOTAL),
        "성취기준": _decided(r"\[\d{1,2}[^\[\]\s]{1,8}\d{2}-\d{2}\]", OTHER_THING),
        "평가 영역 수": _decided(r"(?<![\d~\-])\d\s?개\s?(?:영역|요소|평가\s?요소)(?!\s?(?:중|마다|씩))|영역[은는이]?\s?\d\s?개", OTHER_THING)}
NO_CREDIT = _clear(r"(?<![가-힣\d])[초중][1-6](?![\d가개명권차번분월단과주])|초등|중학|(?<!\d)[4-6]\s?학년(?!도|\s?때)", re.compile(r"고등|(?<![가-힣])고\s?[1-3]"))
# 단원 설계의 "10차시"는 단원의 차시 수다. 한 학기 차시나 몇 번째 차시가 아닐 때만 본다
UNIT_HOURS, UNIT_HOURS_TOLD = ("unit-design", 2), _value(r"(?<![\d/~\-제])(?:[4-9]|[1-3]\d)\s?차시(?!\s?(?:중|부터|까지|째|쯤|정도|/))", OTHER_THING, re.compile(r"주당|시수|일주일|매주|(?<![가-힣])주\s?\d|주에"))
TERM_HOURS = re.compile(r"(?<!\d)(?<!\d\s)(?:학기|1년|일\s?년|학년)\s?(?:에|동안|기준|전체|총)?\s?(?:으로\s?)?\d{1,3}\s?(?:차시|시간)|\d{1,3}\s?(?:차시|시간)\s?(?:짜리\s?)?(?:한\s?)?학기")          # "한 학기 68차시"는 교과의 한 학기 차시 기준이다
TERM_LABEL = "이 교과의 한 학기 차시 기준"
# 통째로 묻는 항목: (스킬, 번호) -> (이름, 이미 말한 꼴)
MEDIA_TOLD = r"(?:(?:유튜브|영상|동영상|사진|인터넷\s?자료)(?:이나|나|랑|와|과)?\s?)+(?:자료\s?)?(?:도|은|는)?\s?(?:추천|제안|찾아|골라|필요\s?없|빼|없이|안\s?넣)[^\s,.!?]*(?:\s?(?:넣어|줘|주세요|주시면)[^\s,.!?]*)?"
LEVELS_TOLD = r"기초\s?[·,/와]\s?기본\s?[·,/와]\s?심화|수준별\s?(?:로\s?)?(?:나눠|나누어|따로)|(?:같은|한)\s?쪽\s?(?:에\s?)?도전\s?과제"
WHOLE_TOLD = {("class-slides", 4): ("나눠 줄 파일", _decided(r"^(?!.*(?:학습지|활동지|프린트|유인물|준비물|안내문)).*(?:학생|아이)(?:들)?(?:에게|한테)\s?나눠\s?줄\s?(?:(?:(?:[초중고]\d|\d학년|수학|국어|영어|과학|사회|역사|한국사|도덕)\s)*(?:PPT|피피티|슬라이드|파일)(?!\s?(?:말|은\s?따))|(?:거|것)(?:예요|이에요|야|이야|입니다|임|라)?\s*(?:[.,!]|$))", flags=re.I)),
              ("worksheet", 3): ("학생 수준 차이", _decided(LEVELS_TOLD, OTHER_THING)),
              ("class-slides", 3): ("인터넷 자료 제안", _clear(MEDIA_TOLD, OTHER_THING)),
              ("assessment-items", 2): ("문항 구성", lambda said: _all_items_told(said)),
              ("course-plan", 3): ("주당 시수", _value(r"(?:주당|일주일에?|(?<![가-힣])(?<!째 )주)\s?\d{1,2}\s?(?:시간|차시|시수)"))}

AREA_PART, AREA_LEFT = "평가 영역 수와 영역별 점수", "영역별 점수"
WHOLE_ONLY = {("class-slides", 4), ("course-plan", 3)}
_ALL_ONE_TYPE = re.compile(r"(?:전부|모두|다)\s?(?:\d\s?지\s?선다\s?)?(?:객관식|선택형|서술형|서답형|주관식|\d\s?지\s?선다)")          # "10문항, 전부 5지선다 객관식"은 구성을 다 말한 것이다
_POINTS_TOLD = re.compile(r"(?:각|문항당|한\s?문항에?)\s?\d{1,2}\s?점|총점\s?\d|\d{2,3}\s?점\s?만점")
_ONE_COUNT = re.compile(r"(?<![\d~\-])(\d{1,3})\s?(?:문항|문제)(?![당씩마])")


def _all_items_told(said: str) -> bool:
    """문항 수가 하나이고, 모든 문항의 유형과 배점을 말했는가 ("10문항, 전부 5지선다 객관식, 각 10점")."""
    counts = {found[1] for found in _ONE_COUNT.finditer(said)}
    return len(counts) == 1 and not OTHER_THING.search(said) and not UNDECIDED.search(said) and bool(_ALL_ONE_TYPE.search(said)) and bool(_POINTS_TOLD.search(said))

# ── 단원 이름 ──
_QUOTE = r"['\"‘“]([^'\"’”]{2,30})['\"’”]"
# "단원 정리", "새로운 단원", "여러 단원"의 앞말은 단원 이름이 아니다
_NOT_A_NAME = re.compile(r"(?:은|는|운|른|던|한|된|될|할|울|린|진|든|인|째|별|의|고사|시험|평가|학기|학년|이번|다음|지난|여러|모든|해당|전체|마지막|교과서?|중|대|소|각|매|새|그|이|저|같이|관련|수업|학습|복습|정리|도입|범위|서|고|로|게|며|면|에|을|를|과|와|통합|융합|프로젝트|주제)$")
# 따옴표에 유형이나 할 일을 적은 것("개념 정리", "빈칸 채우기")은 단원 이름이 아니다
_A_TASK = re.compile(r"정리|활동|형성|평가|복습|빈칸|채우기|퀴즈|문제|시험|대회|프로젝트|토의|토론|보고서|만들기|쓰기|읽기|말하기|발표|기록|관찰|학습지|안내|주제|수업|기본|심화|도전|수준|책|글|시$")
_WORKS = re.compile(r"국어|영어|문학|음악|미술|한문|도덕")          # 따옴표 안이 작품 이름일 수 있는 과목
_QUOTED_UNIT = re.compile(rf"{_QUOTE}\s*단원|단원\s*[:은는]?\s*{_QUOTE}")
_AFTER_SUBJECT = re.compile(rf"({WITH_SUBJECT})\s*{_QUOTE}")
# 무엇을 배우는지가 아니라 어떤 단원인지, 어떻게 가르치는지를 말하는 낱말. 이것을 단원 이름으로 읽으면 단원을 묻지 못하게 된다
_A_KIND = re.compile(r"(?:개념|기본|기초|심화|보통|일반|핵심|필수|선택|중요|추천|대표|주요|나머지|신규|초임|담임|기말|중간|방학|개학|내일|모레|진도|검정|국정|인정|탐구|활동|실험|실습|체험|놀이|게임|모둠|협력|협동|토의|토론|발표|질문|문제|해결|"
                     r"역량|학생|학습자|교사|이해|과정|성취기준|교육과정|평가|수업|디지털|온라인|원격|블렌디드|백워드|에듀테크|스마트|코딩|융합|통합|연계|집중|자율|자유|창의|흥미|재미|기반|중심|주도|위주|활용|적용|맞춤|참여|나눔|아무|어떤|무슨|어느|"
                     r"이런|저런|그런|하나|둘|셋|넷|다섯|여섯|양식|형식|예시|샘플|견본|초안|완성|정식|간단|자세|용|형|식|짜리)+")
_PLAIN_UNIT = re.compile(r"(?<![가-힣\d])((?:[가-힣]{1,8}(?:의|와|과)\s)?[가-힣]{2,})\s단원(?![가-힣]*(?:별|명|마다))")          # "물질의 구성 단원"은 이름 전체를 짚는다


def _unit_said(said: str) -> bool:
    """요청에 단원 이름이 분명한 꼴로 있는가: "'지구계' 단원"."""
    return not UNDECIDED.search(said) and not OTHER_THING.search(said) and bool(_QUOTED_UNIT.search(said))


def _unit_maybe(said: str) -> str:
    """단원 이름일 수 있는 말: "자석 단원"의 자석, "중2 과학 '물질의 구성'"의 따옴표 안. 없으면 빈 글.

    "지금 단원", "'거꾸로 교실'"도 같은 꼴이라 글자로는 가를 수 없다. 이것을 단원으로 정했더니 단원을 묻지 못하게 했다 (2026-12-18 새 검토)."""
    if UNDECIDED.search(said) or OTHER_THING.search(said) or _unit_said(said):
        return ""
    after = _AFTER_SUBJECT.search(said)
    if after and not _WORKS.search(after[1]) and not _A_TASK.search(after[2]):
        return after[2]
    plain = [match[1] for match in _PLAIN_UNIT.finditer(said)]
    return next((name for name in plain if not _NOT_A_NAME.search(name) and not (" " in name and _NOT_A_NAME.search(name.split()[0][:-1])) and not _WHEN.fullmatch(name) and not _A_KIND.fullmatch(name) and not _is_plain(name) and not name.endswith("칠") and not _SUBJECTS.fullmatch(name) and not re.search(GRADE, name)), "")


_WHEN = re.compile(r"다음\s?주|이번\s?주|지난\s?주|요번|담|저번|내일|모레|오늘|금주|차주|다음\s?달|이번\s?달")          # 때를 가리키는 말은 단원 이름이 아니다
UNIT_ITEMS = ("단원", "단원명", "단원 또는 주제")
TOLD |= {name: _unit_said for name in UNIT_ITEMS}
_SCHOOL_HINT = re.compile(r"\d|학년|초등|중학|고등|(?<![가-힣])[초중고](?![가-힣])|유치|특수|[초중고]딩|[일이삼]\s?학년")
# 단원 이름일 수 없는 낱말. 요청의 모든 낱말이 여기에 들 때만 요청에 단원이 없는 것이 확실하다. 모르는 낱말("힘", "광합성")이 하나라도 있으면 단원일 수 있다
_PLAIN_PARTS = [re.compile(part, re.I) for part in (GRADE, SUBJECT, _THING, r"\d+")]
_PLAIN_STEMS = tuple("""학습지 활동지 평가지 형평지 형성 평가 개념 정리 복습 요약 슬라이드 파워포인트 단원 차시 설계서 설계 수업용 수업 자료 세안 약안 선생님 안녕하세요 우리 반 애들 아이들 학생들 학생
초등학교 초등 중학교 고등학교 학교 학년 학기 올해 내년 이번에 이번 다음 오늘 내일 모레 날짜 한 두 세 네 장 쪽 하나 개 좀 빨리 급해요 급해 쓸 쓰는 할 것 거 용 만들었는데 만들기 만들어 만들 작성 부탁 필요 제작 주세요 줄래요 줄래 줘요 줘 주면 주실
해 돼 되 있어 없어 짜 진도 계획서 계획 표 시험지 시험 문제 문항 채점 기준표 기준 수행 중간 기말 고사 정기 출제 내 양식 저는 제가""".split())
_PLAIN_ENDS = ("이랑 랑 하고 으로 로 에서 에게 한테 에 을 를 은 는 이 가 와 과 도 만 의 요 야 이야 이에요 예요 입니다 합니다 드려요 드립니다 해요 이면 면 면서 짜리").split()
_POLITE = re.compile(r"(?:만들어|짜|해|내|뽑아|작성해|설계해|출제해)?\s?(?:주실|줄|주시면|할)\s?수\s?있\S*|(?:주|되)시겠\S*")


def _is_plain(token: str) -> bool:
    """단원 이름일 수 없는 낱말인가. 한 글자씩 앞으로 가며 읽어, 같은 말이 길게 이어져도 바로 끝난다 (되풀이 정규식은 몇 분이 걸렸다)."""
    reached, ended = {0}, set()
    for start in range(len(token)):
        if start in reached:
            ends = {found.end() for found in (part.match(token, start) for part in _PLAIN_PARTS) if found}
            if token[start].isdigit():          # "3단원", "2쪽"
                last = re.compile(r"\d+").match(token, start).end()
                ends |= {min(len(token), last + more) for more in range(4)}
            reached |= ends | {start + len(stem) for stem in _PLAIN_STEMS if token.startswith(stem, start)}
        if start and start in reached | ended:
            ended |= {start + len(end) for end in _PLAIN_ENDS if token.startswith(end, start)}
    return len(token) in reached | ended


def _all_plain(said: str) -> bool:
    """요청에 단원 이름일 수 있는 낱말이 하나도 없는가."""
    return all(map(_is_plain, re.findall(r"[\w·]+", _POLITE.sub(" ", TODAY_SAID.sub(" ", said)))))


# ── "있으면 알려 주세요" 줄 ──
_IF_ANY = {"세안": re.compile(r"(?<![가-힣])(?:세안|약안)(?:으로|이야|이고|[.,]|\s*지도안|\s*$)"), "공개수업": re.compile(r"공개\s?수업|수업\s?공개"), "학습 환경": re.compile(r"학습\s?환경"),
               "성취기준": re.compile(r"\[\d{1,2}[^\[\]\s]{1,8}\d{2}-\d{2}\]"), "수행과제": re.compile(r"수행\s?과제(?:는|은|로)\s(?!.*(?:추천|제안|없|모르|못|안\s?정|미정|고민|좋을|같이|정하|생각))"),
               "강조할 점": re.compile(r"강조할\s?점|프로젝트\s?(?:수업|학습|형|로)|교과\s?융합|융합\s?수업")}
_NO_NEED = re.compile(r"처럼|지난|저번|작년|때\s|(?<![가-힣])(?:안|못)\s?[하할해합]|않|빼|말고|아니")
_DENIED = r"\s?(?:은|는|이|가|도)?\s?(?:아니|아님|없[어음고다]|안\s?(?:해|함|합|하))"          # "공개수업 아니에요"도 답한 것이다 (r48 넷째 검토 A14)


def _told_or_denied(mark: re.Pattern):
    told, denied = _decided(mark.pattern, _NO_NEED), re.compile(rf"(?:{mark.pattern}){_DENIED}")
    return lambda said: told(said) or bool(denied.search(said))


IF_ANY_TOLD = {name: _told_or_denied(mark) if name == "공개수업" else _decided(mark.pattern, _NO_NEED) for name, mark in _IF_ANY.items()}          # "프로젝트 수업은 안 해요"는 강조할 점을 답한 것이 아니다. 공개수업만 "아니"가 답이다

# ── 문항의 용도 ──
EXAM = "정기시험"
USE_SAID = {EXAM: re.compile(r"중간|기말|정기|지필|고사|내신"), "형성평가": re.compile(r"형성|쪽지|퀴즈|확인|수시|복습|연습"), "단원평가": re.compile(r"단원|단평")}
USE_MARKS = {EXAM: "중간, 기말, 정기, 지필, 고사, 내신", "형성평가": "형성, 쪽지, 퀴즈, 수시", "단원평가": "단원, 단평"}
_FOR_IT = rf"\s*(?:용\s?)?(?:시험\s?)?(?:문제|문항|시험지|원안|출제|\d{{1,3}}\s?(?:문항|문제)|{ASKING_VERB})"          # "다음 주가 기말고사야"는 용도를 말한 것이 아니다
_NOT_IT = re.compile(r"대비|전에|앞두|이후|끝나|(?<!기)말고|아니")
USE_TOLD = {EXAM: _clear(rf"(?:(?:중간|기말|정기)\s?고사|정기\s?시험|지필\s?(?:평가|고사)){_FOR_IT}", OTHER_THING, _NOT_IT),
            "형성평가": _clear(rf"형성\s?평가{_FOR_IT}", OTHER_THING, _NOT_IT), "단원평가": _clear(rf"단원\s?평가{_FOR_IT}", OTHER_THING, _NOT_IT)}
RUBRIC_USE_TOLD = {"평가계획": re.compile(r"평가\s?계획"), "채점기준표": re.compile(r"채점\s?기준|루브릭")}

# ── 유형, 쪽수, 장수, 문항 수 ──
TYPE_SAID = {"개념 정리": re.compile(r"개념|정리|요약|빈칸"), "활동지": re.compile(r"활동"), "형성평가": re.compile(r"형성|형평|평가|퀴즈|쪽지|확인"), "복습": re.compile(r"복습|되짚|다시\s?보")}
_PAPER = r"(?:학습지|활동지|프린트|자료)"
_ABOUT = r"(?:\s?(?:정도|이내|내외|안팎|분량))?"
_COUNT = r"(?:(?:\d{1,2}\s?[~\-]\s?)?\d{1,2}|(?<![가-힣])(?:한두|두세|서너|한|두|세|네))\s?(?:쪽|장|페이지)"
_PAGES = rf"{_COUNT}(?:짜리)?{_ABOUT}(?:으로|로)?"
TYPE_ORDER = rf"(?:용|형|지)?(?:\s*{_PAPER})?(?:\s*{_PAGES})?(?:\s*(?:하나|좀|을|를|으로|로))*\s*{ASKING}"
_FEW = r"(?:(?<![\d~\-,.])(?:[1-9]\s?[~\-]\s?)?(?:[1-9]|10)|(?<![가-힣])[한두세네])\s?(?:쪽|장|페이지)"
# "2쪽짜리 글 읽고 푸는 학습지"의 2쪽은 글의 쪽수다. "짜리" 뒤에 학습지를 꾸미는 말만 올 때 학습지의 쪽수로 본다
_SHEET = rf"(?:로|으로)?\s*(?:(?:개념|정리|활동|형성|평가|복습|요약|간단한|쉬운|용|{SUBJECT})\s*){{0,4}}(?:{_PAPER}|{ASKING})"
AMOUNT_BEFORE = re.compile(r"(?:학습지|활동지|평가지|복습지|분량|자료)\s?(?:는|은|를|을)?\s*$")          # "학습지 2~3쪽"은 학습지의 쪽수다
PAGE_RANGE = re.compile(r"(?:p\.?|P\.?)\s?\d{1,3}\s?[~\-]\s?\d{1,3}|\d{1,3}\s?(?:쪽|p)?\s?[~\-]\s?\d{1,3}\s?(?:쪽|페이지|p(?![a-z]))|\d{1,3}\s?(?:쪽|페이지)\s?(?:부터|까지|에서)", re.I)          # 교과서 쪽 범위: "45~52쪽"

# 일부의 장수·쪽수: "처음 5슬라이드는 복습으로", "그중 형성평가 부분은 1쪽으로", "뒤에 1쪽짜리 활동지 붙여서", "퀴즈 슬라이드 5장 포함"
PART_OF = re.compile(r"처음|마지막|맨\s?(?:앞|뒤)|앞부분|뒷부분|(?<![가-힣])(?:앞|뒤|중간)에|포함|그\s?중|부분|붙여|덧붙|추가로|\d\s?(?:장|슬라이드|쪽|페이지)[은는에](?![가-힣]{2,}\s?(?:만들|해|부탁|필요))")
_TWO_PAGES = re.compile(r"안\s?되면|넘으면|모자라면|부족하면|아니면")          # "1쪽으로 안 되면 2쪽으로"
_NOT_CHAPTER = r"(?:(?<![\d~\-,.])[1-4]\s?(?:쪽|페이지)|(?<![가-힣])[한두세네]\s?(?:쪽|장|페이지))"          # "과학 4장 활동지"의 4장은 교과서의 장일 수 있다
PAGES_TOLD = _decided(rf"{_FEW}짜리{_SHEET}|{_FEW}{_ABOUT}(?:으로|로)\s*{ASKING}|(?:{_PAPER}|개념\s?정리|형성\s?평가|복습)[은는을를로]?\s*(?:A4\s?)?{_FEW}{_ABOUT}\s*{ASKING}|{_NOT_CHAPTER}\s*(?:(?:개념\s?정리|형성\s?평가|복습|{SUBJECT})\s*)?{_PAPER}|(?:줘|주세요|부탁해)[.,!]?\s*{_FEW}{_ABOUT}[.!]?$", OTHER_THING, _TWO_PAGES, PART_OF, near=OTHER_PAGES)
PAGES_HINT = re.compile(r"쪽(?!지)|\d\s?장|(?:한|두|세|네|다섯|여섯)\s?장|장짜리|페이지|\d\s?p|한\s?면|\d\s?면|면짜리|분량|A4|앞뒤|양면|짧|간단|길게", re.I)
_MANY = r"(?<![\d~\-,.])(?:\d{1,2}\s?[~\-]\s?)?(?:[5-9]|[1-9]\d)\s?(?:장|슬라이드)"
_SLIDE_CHAPTER = re.compile(rf"{SUBJECT}\s[1-9]\s?장(?!짜리|\s?(?:정도|내외|안팎|분량))|(?:당|마다)\s\d|따로")          # "통합과학 6장으로"는 교과서의 장일 수 있고, "한 주제당 5장"은 전체가 아니다
SLIDES_TOLD = _decided(rf"{_MANY}짜리|{_MANY}{_ABOUT}(?:으로|로)\s*(?:PPT|피피티|{ASKING})|(?:PPT|피피티|슬라이드)[은는을를]?\s*{_MANY}|(?:줘|주세요|부탁해)[.,!]?\s*{_MANY}{_ABOUT}[.!]?$|(?<!\d)\d{{1,2}}\s?슬라이드", OTHER_THING, OTHER_PAGES, re.compile(r"학습지|활동지|프린트|양식"), _SLIDE_CHAPTER, PART_OF, flags=re.I)
SLIDES_HINT = re.compile(r"\d\s?(?:장|쪽|페이지|p(?![a-z])|슬라이드)|(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|스무|스물|서른|마흔|쉰)\s?장|\d\s?매|슬라이드\s?수|분량|짧|간단|길게", re.I)
ITEM_COUNT = _value(r"(?<![\d~\-가-힣])\d{1,3}(?:\s?문항|문제)(?![당씩마])")
PART_COUNT = re.compile(r"넘|미만|까지|사이|선택|서답|서술|논술|단답|객관|주관|선다|포함|이상|어려운|쉬운|심화|꼭|넣어|참고|기출|변형|기존|지난|작년")

# 파일을 올렸을 수 있는 말. 하나도 없을 때만 "받음"이 틀렸다고 본다
UPLOADED = re.compile(r"올[렸린려릴림]|올라|첨부|업로드|보냄|보내요|캡[처쳐]|찍어|파일|보[냈내낸]|드[렸린]|드릴|줬|주었|(?<![기수표조])준\s|[가-힣]\s?있(?:어|음|는|습)|받은|받았|이\s?(?:양식|지도안|교과서|자료|템플릿|내용|학습지)|여기|함께|넣었|붙[였여임]|양식|템플릿|교과서|지도안[을를로에이]|\.\w{2,5}|pdf|hwp|ppt[xX]", re.I)

# 파일 이름이 있어도 올렸다는 말이 아닌 구절: "양식은 나중에 드릴게요", "천재 교과서 써요"
NOT_YET = re.compile(r"[^.,!?]*(?:나중에|이따|줄게|줄께|드릴께|주겠|보내\s?줄|올려\s?줄|곧\s?(?:올|보내)|드릴게|드리겠|올릴게|보낼게|보내\s?드릴|없어|없음|없습|없는데|아직)[^.,!?]*|[가-힣]*교과서[을를는은]?\s?(?:쓰|써|씁|사용)\S*")

# ── 학년도 ──
REVISED = re.compile(r"(?:20)?\d\d\s?년?\s?개정")          # "2022 개정 교육과정"은 학년도가 아니다
YEAR_NEAR = r"(?:(?:이번|다음|올해|내년|새)\s?학년도|내년\s?[12]\s?학기|올해\s?2\s?학기|내년에?\s?(?:쓸|사용할|수업할|가르칠))"
YEAR_MARK = re.compile(r"학년도|(?<!\d)\d{2}\s?년(?!\s?(?:전|동안|차|간|째|생))|(?<!\d)20[2-4]\d(?!\d)|\d{4}\s?년|올해|올\s|금년|내년|작년|지난해|이번\s?학년|다음\s?학년|새\s?학[년기]|신학기")


def named_unit(said: str) -> frozenset[str]:
    """요청에 단원 이름이 분명히 있으면 "단원". "범위"라고만 줄인 것을 읽을 때 쓴다."""
    return frozenset(["단원"] if _unit_said(said) else [])


def said_shape(text: str) -> list[str]:
    """요청 문장 칸이 비었거나 너무 길거나 개인정보가 든 것."""
    if len(re.findall(r"[가-힣]", text)) < 2 or text.strip().strip('"') == "교사의 요청 문장":
        return [say("said_missing")]
    problems = [say("said_long", limit=MAX_SAID)] if len(text) > MAX_SAID else []
    return problems + [say("said_private", kind=kind) for kind in private_kinds(text, False)]


def _notes(names: list[str]) -> str:
    """알림에 적는 "요청 풀이"의 꼴. 알린 항목을 하나도 빠뜨리지 않는다."""
    return " ".join(f'"{name}: 까닭"' for name in names)


def number_names(source: Source) -> list[str]:
    """번호 전체를 빠뜨렸는지 보는 번호의 이름 ("학생에게 나눠 줄 파일인가요"). 교사가 낱말 표에 없는 말로 답했으면 이 이름으로 까닭을 적는다."""
    return [re.split(r"[:(—]", original)[0].strip().rstrip("?") for number, original in enumerate(source.ask.items, 1) if (source.skill, number) in _NUMBER_HINT]


def _readings(sections: dict[str, str], types: list[str], more: tuple[str, ...] = ()) -> tuple[set[str], list[str]]:
    """"요청 풀이" 칸에 까닭을 적은 항목들과, 읽지 못한 줄의 알림. 유형의 이름("복습")으로 적어도 "유형"으로 읽는다."""
    lines = [line.strip() for line in sections.get(READING, "").splitlines() if line.strip()]
    found = [REASON.match(line) for line in lines]
    given = [[name.strip() for name in match[1].split(",")] if match else [] for match in found]
    known = [*TOLD, *_ITEM_HINT, *all_item_names(), *IF_ANY_TOLD, *NOTED, *(name for name, _ in WHOLE_TOLD.values()), *types, *more, "범위", "파일"]
    problems = [say("said_reading", line=line, names=", ".join(dict.fromkeys(known))) for line, names in zip(lines, given) if not names or set(names) - set(known)]
    found = {"유형" if name in types else name for names in given for name in names}
    return found | (set(UNIT_ITEMS) if found & set(UNIT_ITEMS) else set()), problems


# 어느 요청에나 있는 말은 그 항목을 말했다는 증거가 아니다: "단원: 한국사", "학년: 만들어"
NOT_PROOF = re.compile(rf"(?:{GRADE}|{SUBJECT}|{_THING}|만들|주[세실]|줘|부탁|해\s?[줘주])")


VALUE_NAMES = {"쪽수", "슬라이드 수", "차시", "총점", "맡은 학급", "학기", "학점", "문항 수", "평가 영역 수", "주당 시수", "단원 차시 수"}
VALUE_TOKEN = re.compile(r"(?:\d{1,3}\s?(?:/\s?\d{1,3}\s?)?|(?<![가-힣])(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉|열)\s?)(?:학점|장|쪽|면|차시|점|개|반|학급|학기|문항|문제|시간|시수|영역)")


def _value_proof(reason: str, said: str) -> set[str]:
    """까닭과 요청에 함께 있는 "수+단위"."""
    space = lambda text: {re.sub(r"\s", "", found) for found in VALUE_TOKEN.findall(text)}
    return space(reason) & space(said)


REASON_STOP = {"요청", "교사", "말함", "학습지", "지도안", "자료", "수업", *TOLD}          # 까닭에 있어도 증거가 아닌 말



def _unproven(said: str, sections: dict[str, str], names: set[str]) -> set[str]:
    """까닭에 요청의 말이 하나도 없는 항목. 까닭만 적으면 물을 것이 빠진 채 나가므로, 묻지 않으려면 교사가 말한 곳을 대야 한다."""
    heard, weak = set().union(*map(bare, words(said))), set()
    for match in filter(None, map(REASON.match, map(str.strip, sections.get(READING, "").splitlines()))):
        told = {one for word in words(match[2]) for one in bare(word)} - REASON_STOP
        told -= {one for word in words(match[2]) if NOT_PROOF.match(word) for one in bare(word)}
        given = {name.strip() for name in match[1].split(",")}
        proof = told & heard or {word for word in told if len(word) >= 3 and any(one.startswith(word) for one in heard)} if not given & VALUE_NAMES else _value_proof(match[2], said)          # 값 항목은 요청의 "15장", "두 쪽"처럼 수와 단위를 대야 한다. 단원 이름으로는 안 된다 (r48 넷째 검토 A12). "자유학기"는 "자유학기라"의 말이다
        weak |= set() if proof else given
    return {name for name in names if name in weak} | (set(UNIT_ITEMS) if weak & set(UNIT_ITEMS) else set())


def _head_and_paren(text: str) -> tuple[str, str]:
    head, paren = LAST_PAREN.match(text).groups()
    return head, f" {paren}" if paren else ""


def item_name(part: str) -> str:
    """목록의 한 항목 -> 견줄 이름. "단원 차시 수와 한 학기 기준"처럼 낱말이 섞인 항목은 이름이 되지 않는다."""
    part = part.strip()
    return "총점" if part == "배점 또는 총점" else "용도" if part.startswith("용도") else part


def _parts(text: str) -> list[str]:
    return [item_name(part) for part in SEPARATOR.split(_head_and_paren(text)[0])[::2]]


def _without(text: str, told: list[str]) -> str:
    """쉼표와 가운뎃점으로 이은 목록에서 이미 말한 항목을 뺀 글. 다 빠지면 빈 글."""
    head, paren = _head_and_paren(text)
    parts = SEPARATOR.split(head)
    kept = [index for index in range(0, len(parts), 2) if item_name(parts[index]) not in told]
    if not kept:
        return ""
    line = parts[kept[0]]
    for before, index in zip(kept, kept[1:]):
        line += (parts[index - 1] if index == before + 2 else ", ") + parts[index]
    return line + ("" if "성취기준" in told and FOUND_FOR_YOU in paren else paren)


def _again(number: int, what: list[str], fixed: str, names: list[str] | None = None) -> list[str]:
    """이미 말한 것을 다시 묻는 질문의 알림. 고친 꼴에서 뺀 것은 what에 모두 적는다."""
    dropped = ["학점" if name == NO_CREDIT_HERE else name for name in what]          # 고친 꼴에서 뺄 항목의 이름
    told, notes = ", ".join(name for name in what if name != NO_CREDIT_HERE) or "학교급", _notes(names or dropped)          # 학점만 뺄 때는 교사가 말한 학교급이 까닭이다
    also = f". {NO_CREDIT_HERE}" if NO_CREDIT_HERE in what else ""
    if what == [NO_CREDIT_HERE] and fixed:          # 학점만 뺄 때: AI가 묻지 않은 학교급을 "이미 말한 것"으로 짚지 않는다 (r48 넷째 검토 A13)
        return [say("said_no_credit", number=number, fixed=f"{number}: {fixed}", dropped=["학점"])]
    return [say("said_again", number=number, what=told, also=also, fixed=f"{number}: {fixed}", notes=notes, dropped=dropped) if fixed
            else say("said_all", number=number, what=told, also=also, notes=notes, dropped=dropped)]


def _item_problems(said: str, number: int, item: str, original: str, skip: set[str], known_use: bool = False) -> list[str]:
    """목록으로 묻는 항목에서 이미 말한 항목."""
    body = without_label(item, original)
    told = [name for name in _parts(body) if name in TOLD and name not in skip and TOLD[name](said)]
    maybe = _unit_maybe(said) if {*_parts(body)} & {*UNIT_ITEMS} and not skip & {*UNIT_ITEMS} else ""
    which = [say("said_unit", number=number, word=maybe)] if maybe else []
    told += ["용도"] if known_use and "용도" in _parts(body) else []
    counted = WHOLE_COUNT in body and "문항 수" not in skip and ITEM_COUNT(said) and not PART_COUNT.search(said) and not UNDECIDED.search(said)
    no_credit = [NO_CREDIT_HERE] if NO_CREDIT(said) and "학점" in _parts(body) and "학점" not in [*told, *skip] and not {"학교급", "학년"} & skip else []          # 학교급을 말하지 않았다고 적었으면 학점을 뺄 까닭도 없다
    area = AREA_PART in body and "평가 영역 수" not in skip and TOLD["평가 영역 수"](said)          # "3개 영역"이면 영역별 점수만 남긴다
    if not told and not counted and not no_credit and not area:
        return which
    drop = [*told, "학점"] if no_credit else told
    body = body.replace(AREA_PART, AREA_LEFT) if area else body
    rest = _without(body.replace(WHOLE_COUNT, "") if counted else body, drop)
    rest = told_form(rest, item, original) if rest else rest
    names = (["문항 수"] if counted else []) + told + (["평가 영역 수"] if area else [])
    return which + _again(number, names + no_credit, f"{label_of(original)}: {rest}" if rest and label_of(original) else rest, names)


def _told_types(said: str, types: list[str]) -> list[str]:
    """만들어 달라고 한 유형. 목록 유형을 하나만 말했고 "활동지 만들어 줘"처럼 부탁하는 말에 붙었을 때, 아니면 학습지 바로 앞의 목록 밖 유형("익힘 학습지") 하나.
    목록 밖 유형은 note가 없어도 요청에서 읽는다: AI가 note를 쓰지 않으면 기본값 "개념 정리"가 나갔다 (r51 바137). 둘이 함께면 정하지 않는다."""
    other = said_type(said)
    if other and any(said_plainly(said, name) for name in types):          # "개념 정리랑 익힘 학습지", "복습용 익힘 학습지": 섞이면 정하지 않는다
        return []
    return _listed_types(said, types) or ([other] if other else [])


def _unlisted(told: list[str], every: list[str]) -> list[str]:
    """note가 유형을 정하지 못할 때 남기는 요청의 유형: 목록 밖 유형("익힘")만. note를 쓰면 기본값 목록이 나가는 길을 막는다 (바137 검토).
    목록 유형은 note가 "말한 것이 아님"을 알리는 길이라 남기지 않는다 ("6학년 수학익힘 34, 35쪽 활동지"의 활동지)."""
    return told if len(told) == 1 and told[0] not in every else []


def said_types(said: str, original: str) -> list[str]:
    """요청에서 읽은 학습지 유형 (알림의 고친 꼴에 쓴다)."""
    return _told_types(re.sub(r"\s+", " ", said).strip(), types_of(original))


def _listed_types(said: str, types: list[str]) -> list[str]:
    if sum(bool(mark.search(said)) for mark in TYPE_SAID.values()) != 1:
        return []
    for name in types:
        shape = name.replace(" ", r"\s?").replace("형성평가", r"형성\s?평가").replace(r"개념\s?정리", r"개념\s?(?:정리|학습)")
        for match in re.finditer(rf"(?<![가-힣]){shape}{TYPE_ORDER}", said):
            if not OLD_THING.search(said[:match.start()]):
                return [name]
    return []


def _reason(sections: dict[str, str], name: str) -> str:
    return next((why for given, why in notes_of(sections.get(READING, "")) if name in [one.strip() for one in given.split(",")]), "")


def noted_types(said: str, source: Source, sections: dict[str, str], skip: set[str]) -> tuple[str, ...]:
    """학습지 "유형" note가 가리키는 유형 (r51 바131: 받은 note의 유형은 완성본에 채운다). note가 없거나 정할 수 없으면 빈 묶음:
    "유형: 지난 시간 이야기임"처럼 교사가 유형을 말하지 않았다는 note도 있으므로 받지 않는 것이 아니라 모든 유형을 묻는다."""
    every = [name for original in source.ask.items if label_of(original) == TYPE_LABEL for name in types_of(original)]
    return tuple(noted_type(said, _reason(sections, "유형"), every)) if "유형" in skip and every else ()


def _type_problems(said: str, number: int, item: str | None, original: str, skip: set[str], noted: tuple[str, ...] = ()) -> list[str]:
    """학습지의 유형과 분량: 말한 유형이나 쪽수를 다시 묻거나, 말하지 않은 것을 빠뜨리거나, 다른 유형으로 바꾼 것. noted는 받은 "유형" note의 유형이다."""
    every = types_of(original)
    told = _told_types(said, every)
    told = (list(noted) or _unlisted(told, every)) if "유형" in skip else told
    knows_pages = "쪽수" not in skip and PAGES_TOLD(said)
    asked = _head_and_paren(item or "")[0]
    chosen = [name for name in every if name in asked]
    guessed = [name for name in chosen if not TYPE_SAID[name].search(said)] if len(chosen) < len(every) else []
    kept = told or (chosen if len(chosen) < len(every) and not guessed else [])          # AI가 요청에서 읽은 유형. 모두 되물으면 이미 말한 것을 다시 묻는다
    right = type_line(kept, every, not knows_pages)
    shown = f"{number}: {right}" if right and (kept or knows_pages) else str(number)
    if guessed:
        return [say("said_type", number=number, what=", ".join(guessed), fixed=f"{number}: {type_line(told, every, True)}" if told else str(number), dropped=guessed)]
    again = ([f"유형: {told[0]}"] if set(chosen) - set(told) and told else []) + (["쪽수"] if knows_pages and PAGES in asked else [])
    if again:
        return _again(number, again, right, [name.partition(":")[0] for name in again])
    no_type = not chosen and not told and "유형" not in skip and not any(mark.search(said) for mark in TYPE_SAID.values())
    no_pages = PAGES not in asked and not knows_pages and "쪽수" not in skip and not PAGES_HINT.search(said)
    missed = (["유형"] if no_type else []) + (["쪽수"] if no_pages else [])
    return _missed(number, ", ".join(missed), shown, missed) if missed and not LEFT_TO_AI.search(said) else []


def resolve_type(plain: str, original: str, sections: dict[str, str]) -> str:
    """유형이 보이지 않는 줄인 글("분량: 몇 쪽", "유형")을 요청과 합쳐 읽은 바른 글. 뜻이 하나로 정해지지 않으면 빈 글.

    바른 뜻으로 적은 줄을 유형이 없다고 되돌려 보내는 일이 가장 잦았다 (학습지 2, 2026-12-18)."""
    said, every = re.sub(r"\s+", " ", sections.get(SAID, "")).strip(), types_of(original)
    head = _head_and_paren(plain)[0]
    known = set(words(original)) | {"유형", "분량", "종류", "쪽수", "장수", "몇", "쪽", "장", "페이지", "학습지", "수"}
    reasons = {name.strip("- "): why for name, _, why in (line.partition(":") for line in sections.get(READING, "").splitlines())}
    skip = set(reasons)
    told = _told_types(said, every)
    if "유형" in skip:          # 까닭에 적은 유형("유형: 활동지")이나 요청의 목록 밖 유형("익힘")이 하나면 그것이다 (바131). 모르면 모든 유형을 묻는다
        told = noted_type(said, reasons["유형"], every) or _unlisted(told, every)
    names_told = bool(told) and all(re.sub(r"\s", "", name) in re.sub(r"\s", "", head) for name in told)          # "유형과 분량: 익힘, 몇 쪽"은 유형을 묻지 않는다
    if any(not bare(word) & (known | {one for word in words(" ".join(told)) for one in bare(word)}) for word in words(head)):
        return ""
    here = chosen_types(head, every)
    both = re.sub(r"\s", "", head).strip(":") in ("유형과분량", "유형분량", "유형,분량", "유형·분량", "분량과유형")
    asks_type = bool(re.search(r"유형|종류", head)) and not both and not names_told
    asks_pages = both or bool(re.search(r"쪽|장|분량|페이지", head.removeprefix(TYPE_LABEL)))
    if not said:
        return original if both else ""
    open_to_ai = bool(LEFT_TO_AI.search(said))
    type_unclear = not told and any(mark.search(said) for mark in TYPE_SAID.values()) and "유형" not in skip
    if here and here != told or not here and not asks_type and not both and (type_unclear or open_to_ai and not told):
        return ""
    if not asks_pages and not PAGES_TOLD(said) and (PAGES_HINT.search(said) or open_to_ai):
        return ""
    return type_line([] if asks_type or not told else told, every, asks_pages or not PAGES_TOLD(said))


# 번호마다, 이 말이 요청에 하나라도 있으면 교사가 말했을 수 있다고 본다. 하나도 없을 때만 빠뜨린 것으로 알린다
_NUMBER_HINT = {("worksheet", 3): r"수준|기초|기본|심화|도전|따로|통일|한\s?가지|똑같|같은\s?것", ("assessment-items", 2): r"\d\s?(?:문항|문제|점)|객관|주관|서술|서답|선택|배점|총점|문항\s?수", ("assessment-items", 3): r"양식",
                ("rubric", 2): r"(?<!채)점|영역", ("rubric", 3): r"양식", ("lesson-plan", 2): r"차시|\d\s?/", ("lesson-plan", 3): r"^(?=.*(?:양식|서식))(?=.*(?:교과서|교재))", ("unit-design", 2): r"차시|시수|시간", ("unit-design", 3): r"^(?=.*(?:양식|서식))(?=.*(?:교과서|교재))",
                ("class-slides", 3): r"인터넷|영상|사진|자료", ("class-slides", 4): r"나눠|나누|배포|공유|학생용|교사용|화면용|수업할\s?때만|저만|혼자", ("course-plan", 2): r"일정", ("course-plan", 3): r"주당|시수|시간|일주일|차시|주\s?\d", ("course-plan", 4): r"시험|고사|중간|기말|지필",
                ("course-plan", 5): r"교육(?!\s?과정)", ("course-plan", 6): r"수행", ("course-plan", 7): r"양식|작년|계획서"}
_ITEM_HINT = {"차시": r"차시|\d\s?/\s?\d|\d\s?시간|단원\s?(?:전체|정리|마무리)|복습", "출제 범위": r"범위|단원(?!\s?평가)|\d\s?[~\-]|까지|부터|\d\s?(?:장|과(?![가-힣]))", "학기": r"학기|올해|내년|1년|일\s?년|연간|한\s?해", "맡은 학급": r"담임|(?<![가-힣])반|학급|\d\s?(?:개\s?)?반", "과제": r"과제|발표|보고서|실험|글쓰기|포스터|프로젝트", "성취기준": r"성취\s?기준|\[\d{1,2}[가-힣]", "학점": r"학점|중학|(?<![가-힣])중\s?[1-3]|초등|(?<![가-힣])초\s?[1-6]|[4-6]\s?학년"}


_ELEMENTARY = re.compile(r"초등|(?<![가-힣])초\s?[1-6]|(?<![\d중고])[4-6]\s?학년(?!도)|담임")
_SECONDARY = re.compile(r"(?<![가-힣])[중고]\s?[1-3](?!\d)|중학|고등")          # "고1 담임"은 초등이 아니다 (r49 B1 검토)


def _elementary(said: str) -> bool:
    found = _ELEMENTARY.search(said)
    return bool(found and (found[0].startswith("초") or not _SECONDARY.search(said)))


def _missed(number: int, what: str, fixed: str, names: list[str]) -> list[str]:
    """빠뜨린 항목의 알림. names는 까닭을 적어 지나갈 수 있는 항목이다. 요청에 없는 것이 확실하면 지나갈 길 대신 교사의 말을 더 옮기게 한다."""
    return [say("said_missed", number=number, what=what, fixed=fixed, how=f", 이미 말한 항목은 --said-note {_notes(names)} 꼴로 더함 (까닭에 요청에서 그것을 말한 부분을 옮김)" if names else "")]


def _has_unit(said: str) -> bool:
    """단원을 이름이나 번호로 말했을 수 있는가: 따옴표 안의 말, "자료와 정보 단원", "3단원"."""
    inside = re.sub(WITH_SUBJECT, " ", said)
    named = [found[1] for found in re.finditer(r"([가-힣]{2,})\s단원", inside)]
    return bool(re.search(_QUOTE, said) or any(not _NOT_A_NAME.search(name) and not _SCHOOL_HINT.search(name) for name in named) or re.search(r"\d\s?(?:단원|장|과(?![가-힣]))|\d\s?번째", said))


def _unsaid(said: str) -> set[str]:
    """요청에 없는 것이 확실한 항목. 학기와 학급, 학년은 쓰는 말이 정해져 있고, 교과와 단원과 과제는 요청의 낱말을 모두 알 때만 없다고 할 수 있다."""
    absent = {name for name, hint in _ITEM_HINT.items() if not re.search(hint, said)}
    if not _all_plain(said):
        return absent & {"학기", "맡은 학급", "성취기준", "학점"} | (set() if _SCHOOL_HINT.search(said) else {"학년", "학교급"})
    absent |= set() if _SCHOOL_HINT.search(said) else {"학년", "학교급"}
    absent |= set() if _SUBJECTS.search(said) else {"교과", "과목"}
    return absent | (set() if _has_unit(said) else set(UNIT_ITEMS))


def _missing_first(said: str, source: Source, item: str | None, skip: set[str]) -> list[str]:
    """1번에서 묻지 않았는데 요청에도 없는 것이 확실한 항목."""
    original = source.ask.items[0]
    here, unsaid = _parts(without_label(item, original)) if item else [], _unsaid(said)
    missed = [name for name in _parts(original) if name in unsaid and name not in here and not (name in UNIT_ITEMS and name in skip)]
    if not missed:
        return []
    drop = [name for name in _parts(original) if name not in [*missed, *here] and (item or name in TOLD and TOLD[name](said) or name == "용도" or name == "학점" and NO_CREDIT(said))]          # 1번을 통째로 뺐으면 말한 것만 뺀다
    return _missed(1, ", ".join(missed), f"1: {told_form(_without(original, drop), item or '', original)}" if drop else "1", [name for name in missed if name in UNIT_ITEMS])


def _no_exam(said: str, use: str) -> bool:
    """정기시험 양식을 물을 까닭이 없는가. 초등학교에는 정기시험이 없고, 시험이 끝났다고 말했을 수도 있다."""
    return use in ("형성평가", "단원평가") or use != EXAM and bool(_elementary(said) or re.search(r"끝났|끝난|끝나고|마쳤|마친", said))


_FREE_TERM = re.compile(r"자유\s?(?:학기|학년)(?!\s?(?:아니|말고|끝|뒤|다음))")          # 자유학기에는 지필 정기시험이 없다
def _sure_needless(said: str, source: Source, number: int, use: str) -> bool:
    """여러 항목 번호를 건너뛸 수 있는가 (B1). 낱말 짐작으로는 건너뛰지 않는다: 초등의 정기시험도, "나머지는 알아서"도 요청을 옮긴 --said-note로 지나간다
    (독립 검토 다섯 번: 초등·맡김 판단을 좁힐 때마다 "초6 복습", "초5 딸을 둔 교사", "배점은 꼭 확인 부탁드려요. 나머지는 알아서" 같은 이웃 꼴이 새었다)."""
    return (source.skill, number) != ("course-plan", 4) and _needless(said, source, number, use)


def _needless(said: str, source: Source, number: int, use: str) -> bool:
    """요청으로 보아 물을 까닭이 없는 번호인가."""
    place = (source.skill, number)
    return bool(use == "평가계획" and number == 3 or place == ("course-plan", 4) and (_elementary(said) or _FREE_TERM.search(said)) or place == ("assessment-items", 3) and _no_exam(said, use))


def _missing_numbers(said: str, source: Source, asked: dict[int, str], use: str, skip: set[str] = frozenset()) -> list[str]:
    """통째로 빠진 번호. 요청에 그 번호가 묻는 것을 말했을 수 있는 낱말이 하나도 없을 때만 알린다. 교사가 낱말 표에 없는 말로 답했으면 --said-note로 지나간다."""
    problems = []
    for number, original in enumerate(source.ask.items, 1):
        hint = _NUMBER_HINT.get((source.skill, number))
        needless = _needless(said, source, number, use)
        what = re.split(r"[:(—]", original)[0].strip().rstrip("?")
        if hint and (source.skill, number) not in _PART_HINT and number not in asked and not needless and not re.search(hint, said) and what not in skip:
            sent_book = (source.skill, number) in FORM_ITEMS and _book_sent(said)          # 올린 교과서는 "받음"으로 담는다
            problems += _missed(number, what, f"{number}: 교과서 받음" if sent_book else str(number), [what])
    return problems


# 올렸다고 말한 파일을 다시 묻는 것: 같은 마디에 파일 이름과 올렸다는 말이 함께 있을 때만 본다
SENT = re.compile(r"올[렸린]|올려\s?(?:요|드|놨|뒀)|첨부|업로드|보[냈낸]|보내요|보냄|넣었|드렸|드려요")          # 올렸다는 분명한 말
_FILE_WORDS = {"양식": r"양식|서식", "교과서": r"교과서|교재", "학사일정": r"학사\s?일정", "템플릿": r"템플릿"}


BOOK_TALK = re.compile(r"(?:교과서|교재)\s?(?:해당\s?쪽\s?|단원\s?)?(?:PDF|pdf|파일|사진)?\s?[은는을를이가도]?\s?(?:(?:다\s?)?(?:올[려렸린리]|첨부|보내|보냈|드[려렸]|없|있)[^\s,.!?]*)?")


FORM_TALK = r"(?:학교\s?)?(?:PPT\s?|피피티\s?|학습지\s?|시험지\s?|활동지\s?)?(?:템플릿|양식|서식)\s?(?:파일)?[은는을를이가도]?\s?(?:(?:다\s?)?(?:올[려렸린리]|첨부|보내|보냈|드[려렸]|있|없)[^\s,.!?]*|(?:첨부한|올린)\s?(?:걸로|것으로))?"
GATE_FREE = re.compile(rf"{MEDIA_TOLD}|{LEVELS_TOLD}|{FORM_TALK}|{BOOK_TALK.pattern}")


def _open_gate(said: str) -> bool:
    """맡김, 올린 파일, 아직 정하지 않음, 다른 자료를 말하지 않아 빠진 번호를 따질 수 있는가."""
    things = re.sub(rf"{_THING}[을를이도]?", " ", said)          # "지도안을 만들어 줘"의 지도안은 올린 파일이 아니다
    return not LEFT_TO_AI.search(said) and not UPLOADED.search(things) and not UNDECIDED.search(said) and not OTHER_THING.search(things)


FORM_ITEMS = {("lesson-plan", 3), ("unit-design", 3)}          # 학교 양식과 교과서를 함께 묻는 번호


def _book_sent(said: str) -> bool:
    """교사가 교과서 파일을 올렸다고 분명히 말했는가."""
    return any(SENT.search(clause) and re.search(_FILE_WORDS["교과서"], clause) for clause in re.split(r"[.!?\n]", NOT_YET.sub(" ", said)))


def _file_again(said: str, asked: dict[int, str]) -> list[str]:
    """요청에 올렸다고 한 파일을 다시 묻는 번호."""
    clauses = [clause for clause in re.split(r"[.!?\n]", NOT_YET.sub(" ", said)) if SENT.search(clause)]
    problems = []
    for number, item in asked.items():
        if number == 1:          # 1번의 괄호는 "있으면 함께 올려 주세요"라는 안내다. 올렸다고 한 파일만 "받음"으로 뺀다
            names = file_names(item or "")
            sent = [name for name in names for word, mark in _FILE_WORDS.items() if word in name and any(re.search(mark, clause) for clause in clauses)]
            if sent:
                base = PAREN.sub("", item or "").strip()
                problems.append(say("said_file_again", number=1, what=", ".join(sent), fixed=f"1: {base}, " + ", ".join(f"{name} 받음" for name in sent), dropped=sent))
            continue
        sent = [word for word, mark in _FILE_WORDS.items() if word in (item or "") and "받음" not in (item or "") and any(re.search(mark, clause) for clause in clauses)]
        if sent:
            problems.append(say("said_file_again", number=number, what=", ".join(sent), fixed=f"{number}: " + ", ".join(f"{word} 받음" for word in sent), dropped=sent))
    return problems


def _file_problems(said: str, claimed: dict[int, str], sections: dict[str, str]) -> list[str]:
    """올렸다는 말이 없는데 "받음"이라고 적은 것."""
    named = re.search(r"받은 파일\s*[:：].*\w\.[A-Za-z]{2,5}", sections.get(READING, ""))
    if not claimed or named or UPLOADED.search(NOT_YET.sub(" ", said)):
        return []
    return [say("said_file", number=number, fixed=form) if number else say("said_file_other") for number, form in claimed.items()]


def _slide_problems(said: str, number: int, item: str | None, skip: set[str]) -> list[str]:
    if "슬라이드 수" in skip:
        return []
    if item and SLIDES_TOLD(said):
        return _again(number, ["슬라이드 수"], "")
    missed = item is None and not SLIDES_HINT.search(said) and not LEFT_TO_AI.search(said)
    return _missed(number, "슬라이드 수", str(number), ["슬라이드 수"]) if missed else []


def _use_problems(said: str, use: str, source: Source, asked: dict[int, str], skip: set[str]) -> list[str]:
    """문항의 용도: 말하지 않은 용도로 정했거나, 말한 용도를 다시 묻는 것."""
    if source.skill == "rubric" and use and "용도" not in skip:          # 수행평가: 평가계획과 채점기준표 가운데 하나만 분명히 말했는데 다른 쪽으로 정함
        sure = [name for name, mark in RUBRIC_USE_TOLD.items() if mark.search(NOT_YET.sub(" ", said))]
        return [say("said_use_other", use=use, told=sure[0])] if len(sure) == 1 and sure[0] != use else []
    if source.skill != "assessment-items" or not use:
        return []
    if use == UNKNOWN:
        sure = [name for name in USE_TOLD if USE_TOLD[name](said)] if "용도" not in skip else []
        return [say("said_use_told", use=sure[0])] if len(sure) == 1 and sum(bool(mark.search(said)) for mark in USE_SAID.values()) == 1 else []
    sure = [name for name in USE_TOLD if USE_TOLD[name](said)]
    if len(sure) == 1 and sure[0] != use and "용도" not in skip:          # "기말고사 문제 … 쉬운 개념 확인 문제도"를 형성평가로 정하면 보안 안내가 빠진다
        return [say("said_use_other", use=use, told=sure[0])]
    if USE_SAID[use].search(said):
        return []
    original = source.ask.items[0]
    here = _parts(asked.get(1) or (original if 1 in asked else ""))          # 1번에 다른 잘못이 있으면 물으려던 항목을 줄이지 않는다
    known = [name for name in here if name in TOLD and TOLD[name](said)]
    unsaid = _unsaid(said)          # 요청에 없는 것이 확실한 항목은 AI가 빠뜨렸어도 남긴다 (r48 넷째 검토)
    whole = 1 not in asked and bool(unsaid & set(_parts(original)))          # 1번을 통째로 뺐는데 빠진 것이 확실한 항목이 있으면 1번 전체에서 말한 것만 뺀다 (빠뜨림 알림과 같은 꼴)
    told_all = {name for name in _parts(original) if name in TOLD and TOLD[name](said)}
    drop = [name for name in _parts(original) if name != "용도" and (name in told_all or not whole and name not in here and name not in unsaid)]
    fixed = told_form(_without(original, drop), asked.get(1, ""), original)
    return [say("said_use", use=use, marks=USE_MARKS[use], fixed=f"1: {fixed}", told=f". 교사가 이미 말한 것은 뺌({', '.join(known)})" if known else "", dropped=known)]


def _year_problems(said: str, told: str, source: Source, today: datetime.date, skip: set[str]) -> list[str]:
    if today.month not in YEAR_ASK_MONTHS:
        return []
    years = dict.fromkeys(re.findall(r"\d{4}", source.year_question(today)))
    short = "|".join(year[2:] for year in years)          # "27학년도"
    named = {found.group(): found for found in re.finditer(rf"(?<!\d)(?:(?:{'|'.join(years)})\s?(?:학년도|년\s?[12]\s?학기|년(?!\s?\d))|(?:{short})\s?학년도)(?!\s?(?:말고|아니|가\s?아니))|{YEAR_NEAR}(?!\s?(?:말고|아니|가\s?아니))", said)}
    clear = next(iter(named.values())) if len(named) == 1 else None
    clear = clear if not clear or today.month in (11, 12) or "학기" not in clear.group() and "내년" not in clear.group() else None          # 1~2월의 "내년"은 어느 해인지 갈린다
    if told == ASK_YEAR and clear and "학년도" not in skip and not OTHER_THING.search(said):
        return [say("said_year_told", year=clear.group())]
    made_up = told.startswith(TOLD_YEAR) and not YEAR_MARK.search(REVISED.sub("", TODAY_SAID.sub("", said)) + " ")
    return [say("said_year_new")] if made_up else []


def _if_any_problems(said: str, tail: list[str], skip: set[str]) -> list[str]:
    line = next((line for line in tail if line.startswith(IF_ANY)), "")
    body = line.removeprefix(IF_ANY).lstrip(": ")
    parts = re.split(r",\s*(?![^()]*\))", body) if body else []
    told = {word: part for word, mark in IF_ANY_TOLD.items() for part in parts if word not in skip and part.startswith(word) and mark(said)}
    rest = ", ".join(part for part in parts if part not in told.values())
    return [say("said_if_any", what=", ".join(told), fixed=rest or "없음", notes=_notes(list(told)), dropped=list(told))] if told else []


def _one_item(said: str, source: Source, number: int, item: str | None, skip: set[str], known_use: bool, noted: tuple[str, ...] = ()) -> list[str]:
    if (source.skill, number) in _PART_HINT:          # 여러 항목 번호는 짐작으로 막지 않는다 (B1, main 결정 2026-12-18). 짐작은 told_hints가 막지 않는 알림으로 낸다
        return []
    return _told_parts(said, source, number, item, skip, known_use, noted)


def _told_parts(said: str, source: Source, number: int, item: str | None, skip: set[str], known_use: bool, noted: tuple[str, ...] = ()) -> list[str]:
    """요청의 낱말로 보아 교사가 이미 말한 것을 다시 묻는 질문 (said_again 등)."""
    original, place = source.ask.items[number - 1], (source.skill, number)
    if label_of(original) == TYPE_LABEL:
        return _type_problems(said, number, item, original, skip, noted)
    if place == SLIDES:
        return _slide_problems(said, number, item, skip)
    if place == UNIT_HOURS and item:
        return _unit_hours(said, number, item, skip)
    if place in WHOLE_TOLD:
        name, mark = WHOLE_TOLD[place]
        shape = shape_of(original)
        whole = [item_name(PAREN.sub("", part)) for part in shape.parts[::2]] if shape else [name]          # 꼴 항목은 그 부분 이름을 모두 뺀다
        if item and name not in skip and mark(said):
            return _again(number, whole, "", [name])
        if place in WHOLE_ONLY:          # 통째로만 묻는 항목
            return []
    return _item_problems(said, number, item, original, skip, known_use) if item else []


def _unit_hours(said: str, number: int, item: str, skip: set[str]) -> list[str]:
    """단원 설계 2번: 단원 차시 수와 한 학기 차시 기준을 따로 읽는다. "학기"가 있다고 단원 차시 수까지 버리지 않는다."""
    unit = item.startswith("단원 차시 수") and "차시" not in skip and UNIT_HOURS_TOLD(TERM_HOURS.sub(" ", said))
    term = "학기 차시 기준" in item and TERM_LABEL not in skip and "학기" not in skip and bool(TERM_HOURS.search(said))
    rest = item.partition("와 ")[2] if item.startswith("단원 차시 수") else ""
    if unit and (term or not rest):
        return _again(number, ["단원 차시 수", *([TERM_LABEL] if term else [])], "", ["차시", *(["학기"] if term else [])])
    if unit:
        return _again(number, ["단원 차시 수"], rest, ["차시"])
    if term:
        first = item.partition("와 ")[0] if rest else ""
        return _again(number, [TERM_LABEL], first, ["학기"]) if first else _again(number, [TERM_LABEL], "", ["학기"])
    return []


def _with_first(problems: list[str], missed: list[str], source: Source, asked: dict[int, str], said: str) -> list[str]:
    """1번에 말한 것을 다시 묻는 잘못과 빠뜨린 것이 함께 있으면 고친 꼴 하나로 알린다."""
    again = [problem for problem in problems if problem.given.get("number") == 1 and problem.key in ("said_again", "said_all")]
    if not missed or not again:
        return problems + missed
    original = source.ask.items[0]
    here = set(_parts(without_label(asked.get(1, ""), original))) | set(missed[0].given["what"].split(", "))
    drop = [name for name in _parts(original) if name not in here or name in again[0].given["dropped"]]
    return [problem for problem in problems if problem not in again] + [say("said_missed", **{**missed[0].given, "fixed": f"1: {told_form(_without(original, drop), asked.get(1, ''), original)}", "how": f". 이미 말한 것은 뺌({', '.join(again[0].given['dropped'])})" + missed[0].given["how"], "dropped": again[0].given["dropped"]})]


def said_problems(source: Source, sections: dict[str, str], today: datetime.date, asked: dict[int, str], use: str, tail: list[str], claimed: dict[int, str]) -> list[str]:
    """요청 문장과 어긋난 질문. 까닭만 적고 묻지 않은 항목은 까닭이 요청의 말일 때만 둔다."""
    given = (source, sections, today, asked, use, tail, claimed)
    problems = _said_problems(*given, frozenset())
    if not sections.get(READING, "").strip():
        return problems
    said = sections.get(SAID, "")
    weak = _unproven(said, sections, {*TOLD, *_ITEM_HINT, *UNIT_ITEMS, "유형", "쪽수", "슬라이드 수", "범위", *number_names(source)})
    return problems + [problem for problem in _said_problems(*given, weak) if problem.key in ("said_missed", "said_part", "said_item_note", "said_no_credit") and problem not in problems] if weak else problems


def _said_problems(source: Source, sections: dict[str, str], today: datetime.date, asked: dict[int, str], use: str, tail: list[str], claimed: dict[int, str], weak: frozenset[str] | set[str]) -> list[str]:
    """요청 문장과 어긋난 질문. weak는 까닭을 받지 않을 항목, asked는 답변에 나갈 항목 (원본 번호 -> 글), tail은 항목 뒤의 줄, claimed는 받은 파일이 있다고 적은 번호다."""
    said = re.sub(r"\s+", " ", sections.get(SAID, "")).strip()
    shape_problems = said_shape(said)
    skip, problems = _readings(sections, [name for original in source.ask.items if label_of(original) == TYPE_LABEL for name in types_of(original)], tuple(number_names(source)))
    skip -= weak
    notes = notes_of(sections.get(READING, ""))
    lined = lined_text(sections.get(SAID, ""))          # 여러 항목 번호의 표지는 줄이 바뀌면 마디도 바뀌는 글로 본다 (알림과 같은 글)
    refused = [say("said_item_note", name=name, why=why) for name, why in refused_notes(lined, source, notes)]
    parts = missing_parts(lined, source, asked, notes, lambda number: number not in asked and _sure_needless(said, source, number, use))          # "나머지는 알아서"도 짐작하지 않는다: 요청을 옮긴 note로 지난다 (r49 B1 넷째 검토)          # 여러 항목 번호는 요청 꼴·파일·다른 자료와 상관없이 늘 본다 (B1). 파일에 있으면 그 말을 옮긴다
    if shape_problems:
        return shape_problems + parts
    problems += refused + _use_problems(said, use, source, asked, skip)
    files = _file_problems(said, claimed, sections) or ([] if {"받은 파일", "파일"} & skip else _file_again(said, asked))
    if not files:
        return _after_files(said, source, sections, asked, use, skip, problems, today, tail) + parts
    held = {problem.given.get("number") for problem in files} | {None} | ({1} if any(problem.key == "said_file_other" for problem in files) else set())          # 교과서를 올리지 않았으면 "범위 대신 1번"이 1번 알림을 겸한다          # 파일 알림과 다른 번호의 알림은 한 회에 함께 낸다. 같은 번호와 번호 없는 알림은 파일부터 바로잡은 뒤에 (고친 꼴이 둘로 갈리지 않게, r49 B1 다섯째 검토)
    later = [problem for problem in _after_files(said, source, sections, asked, use, skip, problems, today, tail) if problem not in problems and problem.given.get("number") not in held]
    return problems + files + later + parts


def _after_files(said: str, source: Source, sections: dict[str, str], asked: dict[int, str], use: str, skip: set[str], problems: list[str], today: datetime.date, tail: list[str]) -> list[str]:
    """파일 알림 다음에 견주는 것(쪽 범위, 번호마다 말한 것, 단원·차시, 빠진 번호, 학년도, 있으면)을 앞 알림 뒤에 붙인 목록."""
    problems = list(problems)
    told_pages = PAGE_RANGE.search(said)
    told_pages = told_pages if told_pages and not {"범위", "쪽수"} & skip and not AMOUNT_BEFORE.search(said[:told_pages.start()]) else None
    if told_pages and any(line.strip().startswith("범위") for line in sections.get("질문", "").splitlines()):
        problems.append(say("said_range", what=told_pages.group()))
    keys, noted = {problem.key for problem in problems}, noted_types(said, source, sections, skip)
    for number in range(1, len(source.ask.items) + 1):
        if number > 1 or "said_use" not in keys:          # 용도를 고친 꼴이 1번을 이미 알린다
            problems += _one_item(said, source, number, asked.get(number), skip, "said_use_told" in keys, noted)
    if _open_gate(GATE_FREE.sub(" ", said)):          # 영상 추천처럼 이해한 말, 교과서·양식·템플릿을 올린 말은 단원·차시를 대신하지 않는다 (r48 넷째 검토)
        if asked.get(1, " ") and "said_use" not in keys and not any(problem.given.get("number") == 1 and problem.key not in ("said_again", "said_all") for problem in problems):          # 빈 글은 다른 알림이 나가는 줄이다. 용도 알림의 1번 꼴이 빠진 항목도 담는다
            problems = _with_first(problems, _missing_first(said, source, asked.get(1), skip), source, asked, said)
        problems += _missing_numbers(said, source, asked, use, skip)
    return problems + _year_problems(said, sections.get("학년도", "").strip(), source, today, skip) + _if_any_problems(said, tail, skip)
