"""문장 점검(record_lint.py)이 쓰는 뜻 가르기: 걸린 말이 배우는 내용인가, 학생의 사정이나 부족인가. 표준 라이브러리만 쓴다.

"건강", "최상", "실패" 같은 낱말은 수업에서 배운 내용에도 나온다. 낱말은 자리만 찾고, 무엇에 대한 말인지는 그 낱말이 든 절에서 본다."""
from __future__ import annotations

import re

from record_context import _CLAUSE, _IN_WORK, COPIED, PERSON

_WHO = rf"(?:{PERSON}(?:들)?|본인|자신|자기|스스로|이\s학생|부모|어머니|아버지|할머니|할아버지|동생|누나|언니|오빠|형|가족)"
# ── 몸과 병: 사람에게 붙은 것인가 ──
_CONDITION = re.compile(
    r"건강\s?(?:문제|상태|이상|사정|악화|상의)(?:로|가|이|를|을|\s)|건강상|(?:질병|질환|장애|건강)\s?(?:때문|탓)|건강(?:이|을|은)?\s(?:[가-힣]+\s)?(?:나빠|나쁘|나쁜|좋지|안\s좋|악화|회복|되찾|잃|상해|상하|해쳐|챙기|돌보느라)|"
    r"(?:질병|질환|장애|병)(?:을|를|이|가|으로|로)\s(?:[가-힣]+\s)?(?:앓|겪|있|가진|가지|안고|극복|이겨|이기|딛|얻|결석|조퇴|입원|쉬|빠지|치료|투병|불편|고생|힘들|[^.,]*(?:받|다니|다녀|쉬|못|지내)[가-힣]*\s(?:[가-힣]+\s)?" + PERSON + r")|"
    r"진단(?:을|서를|서)?\s?(?:받|제출)|진단(?:으로|에\s따라|\s?(?:뒤|후|이후))|결석|조퇴|보건실|통원|입원|퇴원|투병|요양|복용|약을\s(?:먹|챙)|수술|재활|완치|병력|앓")
# 사람이 문장의 임자로 나오면 배우는 말이 함께 있어도 그 사람의 사정일 수 있다 (새 문장 묶음7). "친구들에게", "모둠원과"는 함께 한 사람이다
_OWNED = re.compile(rf"(?<![가-힣]){_WHO}(?:의|이|가|은|는)\s")
_FOR_OTHERS = re.compile(r"(?:이용자|사용자|환자|주민|시민|노인|어르신|어린이|청소년|사람|장애인)(?:들)?(?:을|를|의|이|가|에게)")
_LESSON = re.compile(r"교육|수업|예방|캠페인|조사|탐구|분석|연구|토의|토론|발표|보고서|글로|글을|포스터|표어|카드\s?뉴스|안내|설계|제안|기획|구상|제작|게임|모형|모의|실험|책|읽고|자료|주제|정리|강연|특강|보건|의학|의료|생명|정책|제도|설명|생태|영향|설문|프로그램|학습|통계|비교|개념|원리|이해|개발|역할|직업|장치|기술|이수|소개|과제")
_OFFICIAL = re.compile(r"학교\s?밖\s?교육(?:\s?\((?:교육청|대학|지역사회기관|기업)\)|\s?기관|을\s통해|에서|으로|의\s|과정|\s|$)|장애\s?인식\s?개선|장애\s?이해\s?교육")
# "질병 이름", "장애 인권", "건강 주간", "질병을 다룬 전시": 뒤의 이름을 꾸미거나 다룬 것이다
_NAMED = re.compile(r"^(?:건강|질병|장애|진단)(?:[을를]\s(?:다룬|돌보는|지키는|유지하는)\s|에\s(?:미치는|주는|끼치는|해로운|좋은)\s|\s(?!문제|상태|이상|사정|악화|상의|관리|회복|결과|증세|증상|정도|있|없|탓|때문|덕|상)[가-힣]{2,})")
_CHECKED = re.compile(r"^진단(?:함|하[고며여는]|하였|한\s|해\s)")          # "고장 난 자리를 진단함": 살펴 알아냄
_BODY_WORDS = re.compile(r"건강|질병|진단|장애")


_MADE_UP_HOME = re.compile(r"(?:가상의|주인공의|등장인물의|인물의|소설\s속|작품\s속)\s(?:[가-힣]+\s)?(?:집안|가정|집)\s*(?:사정|형편)$")


# 배우는 말이 함께 있어도 이 말이 있으면 누군가의 실제 사정이다 (새 문장 묶음8). 놓치면 되돌릴 수 없으므로 막는 쪽에 둔다
_PRIVATE = re.compile(r"(?<![가-힣])(?:내|나의|제|자기|본인|자신|우리\s(?:집|반|가족|동네)|지금\s집|실제로)(?=[의가이은는\s])|이름이\s적힌|주소|병명|판정|처방|치료|투약|복용|주사|인슐린|수첩|영수증|내역|(?:검사|검진|진료)\s?(?:결과|기록|일정)|혈당|혈압|당뇨|"
                      r"매달|매일|날마다|지난달|지난주|작년|침실|보호자|끼니|학력|유형을\s밝|공개함|털어놓|고백")
# 틀이 분명해 묻지 않아도 되는 배움: "건강에 미치는 영향", "건강을 지키는 습관", "질병과 위생"
_CLEAR = re.compile(r"^(?:건강|질병|장애)(?:에|과|와)?\s(?:[가-힣]+\s){0,2}?(?:미치는|주는|끼치는|해로운|좋은|영향|예방|변수|연구|교육)|^(?:건강|질병|장애)(?:을|를)\s(?:지키|바라보|유지|예방|다룬|일으키)|^건강한\s(?:몸|생활|삶|식|사회)|^(?:질병|장애)(?:과|와|,)\s|^질병\s(?:같은|등)|^진단(?:함|하)")


# "건강", "질병"이라고 쓰지 않은 몸의 사정. 배우는 내용에도 나오므로 막지 않고 되묻는다
_SICK = re.compile(r"질환|수술|검진|발작|증후군|알레르기|두드러기|천식|부정맥|뇌전증|재활(?!용)|통원|투병|후유증|(?:청력|시력|혈액|신장|심장|발달|심리|지능)\s?(?:[가-힣]+\s)?검사|검사\s(?:수치|결과)[^.]{0,12}(?:기준|정상)|(?:자신|본인|자기)의\s(?:[가-힣]+\s)?(?:몸|상태|증상|통증)")


def body_asked(sentence: str) -> bool:
    """배우는 내용으로 보고 두었지만 누군가의 사정일 수도 있어 글 쓰는 쪽에 되물을 문장인가."""
    spots = [found for found in _BODY_WORDS.finditer(sentence) if is_lesson(sentence, *found.span())]
    if _SICK.search(sentence):
        return True
    official = [found.span() for found in _OFFICIAL.finditer(sentence)]
    return any(not _CLEAR.match(sentence[found.start():]) and not any(start <= found.start() < end for start, end in official) for found in spots)


def _is_other_patient(sentence: str, at: int) -> bool:
    """"환자가 복용하는 약"처럼 같은 절에 배우는 내용 속 사람이 있는가. 앞 절의 "환자의 이야기를 읽고"는 뒤 절의 임자가 아니다."""
    return bool(_FOR_OTHERS.search(_CLAUSE.split(sentence[:at])[-1])) and not re.search(rf"(?<![가-힣]){PERSON}", sentence)


def is_lesson(sentence: str, start: int, end: int) -> bool:
    """기재 금지 낱말이 배우는 내용이나 공식 활동의 이름인가. 이 학생이나 다른 사람의 몸, 병이면 아니다."""
    if any(found.start() <= start < found.end() for found in _OFFICIAL.finditer(sentence)):
        return True
    if _MADE_UP_HOME.search(sentence[:end]) and _IN_WORK.search(sentence):
        return True
    if not _BODY_WORDS.match(sentence, start):
        return False
    if _CHECKED.match(sentence[start:]):
        return True
    if _PRIVATE.search(sentence):
        return False
    if _OWNED.search(sentence) or any(not _is_other_patient(sentence, found.start()) for found in _CONDITION.finditer(sentence)):
        return False
    return bool( _NAMED.match(sentence[start:]) or _LESSON.search(sentence))


# ── 실패, 잘못, 혼자: 이 학생의 부족인가 ──
_SELF = re.compile(r"자기|자신(?!감)|본인|스스로의")
_TOPIC_FAILURE = re.compile(r"^실패\s?(?:요인|원인|확률|가능성|사례|비용|조건|이유|까닭|장면|지점|기록|유형|양상|현상|신호)|^실패(?:할\s|하면|하는\s(?:경우|까닭|이유|원인|과정|조건|비율|확률))|^실패한\s(?:정책|사업|실험\s사례|사례|제품|개혁|혁명|기업|탐사|발사|작품|까닭|원인)")
_STUDY = r"(?:분석|조사|탐구|설명|정리|비교|발표|파악|추론|탐색|토론|소개|이해|제시|구분|계산|예측|검토|서술|해석|지적|시연|살피|살펴|살핌|찾|보여|알림|안내)"
_BECAME = re.compile(rf"^게\s?되었(?:음을|다는\s|던\s|는지|으며\s그)[^.]*(?:{_STUDY}|확인|보임)")
_OWN_MIND = re.compile(r"관심|흥미|자신감|깨닫|느끼|알게|이해하게|좋아하게|발표하게|참여하게")
_ANYONE = re.compile(r"(?:인간|사람|생물|개체|동물|식물|세포|국가|나라|주인공|인물|누구|노인|어르신|가구|주민|이용자|기계|로봇)[가-힣]*\s[^.]*$")
_LIVES_ALONE = re.compile(r"^혼자(?:서)?\s(?:사는|살아|지내는|생활하는|남겨진)\s?(?:노인|어르신|가구|이웃|주민|갈\s수)")
# "반납기가 잘못 읽은 번호", "표시판의 화살표가 잘못 붙은 곳": 학생이 한 일이나 만든 것이 아닌 물건의 잘못이다
_THING_WRONG = re.compile(rf"(?:^|\s)(?!{_WHO}|[가-힣]*(?:풀이|계산|답|식|과정|단계|순서|발표|보고서|과제|실험|기록|단위|결과|부분|곳|것|점|내용|글|문장|학생|친구|모둠원?|설계|모형|작품))[가-힣]{{2,}}[이가]\s$")
_OUTSIDER = re.compile(r"^혼자(?:서)?\s(?:[가-힣]+\s){0,3}?[가-힣]*[는은던한된진간난린친킨운]\s(?:어린이|배우|노인|어르신|여행객|여행자|승객|관객|환자|이용자|이용객|손님|고객|주인공|인물|시민|주민|보행자|운전자|가구|사람|동물|새끼)")
_GAVE_WRONG = re.compile(r"^오답을\s(?:[가-힣]+\s)?(?:낸|내[고며어]|냈|적은|적어|쓴|반복)")
_QUIZ = re.compile(r"퀴즈|화면|버튼|예시\s답안|선지|단추|누르|눌러")
_WRONG_INPUT = re.compile(r"^잘못(?:된|\s입력)[^.]{0,6}(?:입력|값|명령|데이터|번호|주소|형식|신호|접근|요청|비밀번호)")
_PROGRAM = re.compile(r"코드|코딩|프로그램|알고리즘|입력|함수|조건문|반복문|앱|시스템|센서|로봇|회로")
PLAIN_OWN = re.compile(r"보고서|발표\s?자료|과제|답안|풀이|검산")
_HELPED = re.compile(rf"(?<![가-힣])(?:멘티|{PERSON})(?:들)?(?:의|가|이|에게|와|과|은|는|\s)")
_WHY_WRONG = re.compile(r"^오답(?:의|이|\s)?\s?(?:[가-힣]+\s)?(?:원인|이유|까닭|유형|보기|선지|풀이|문제|지)")


def is_lesson_lack(sentence: str, start: int, end: int, before: str = "") -> bool:
    """부정 서술로 걸린 말이 배우는 내용, 만든 것의 기능, 남을 도운 일인가."""
    tail, head = sentence[start:], sentence[:start]
    word = sentence[start:end]
    if word.startswith("실패"):
        return bool(_TOPIC_FAILURE.match(tail)) and not _SELF.search(sentence)
    if word.startswith("잘못"):
        return bool(_WRONG_INPUT.match(tail) and _PROGRAM.search(sentence) or _THING_WRONG.search(head) and not PLAIN_OWN.search(sentence)) and not _SELF.search(sentence) and not re.search(rf"(?<![가-힣])(?:{_WHO})(?:이|가|의)\s", head)
    if word.startswith("오답"):
        helped = _HELPED.search(sentence) or re.search(r"멘토로|멘티", before)
        return bool(_WHY_WRONG.match(tail) and helped or _QUIZ.search(sentence) and not _GAVE_WRONG.match(tail)) and not _SELF.search(sentence)
    if word.startswith("혼자"):
        return bool(_LIVES_ALONE.match(tail) or _OUTSIDER.match(tail) or _ANYONE.search(head)) and not re.search(rf"(?<![가-힣]){PERSON}", sentence)
    if word.startswith("게 되었"):
        return bool(_BECAME.match(tail)) and not _OWN_MIND.search(head) and not _SELF.search(sentence)
    return False


# ── 앞날을 점친 맺음 ──
_WILL = "".join(chr(0xAC00 + 28 * number + 8) for number in range(399))          # 받침이 ㄹ인 글자: 될, 줄, 이룰, 펼칠
FUTURE = re.compile(
    r"기대됨|기대되는|발전이\s*기대|앞으로가\s*기대|바람직한\s*성장이|앞날이\s(?:[가-힣]+\s)?(?:그려|밝|기다|촉망)[가-힣]*|"
    rf"(?=[{_WILL}])(?!를|줄\s아|을\s(?!것|(?:학생|사람|인재|재목|일꾼|주역|지도자)임)).\s(?:것임|(?!줄\s|수\s|만한\s)(?:[가-힣]+\s)?(?:학생|사람|인재|재목|일꾼|주역|지도자)(?:임|이라\s[가-힣]+)|전망임|것으로\s(?:기대|보|예상|믿|여겨|전망|판단)[가-힣]*|것이라\s(?:믿|기대|확신)[가-힣]*)(?=\s*(?:\.|$))|"
    rf"[{_WILL}]\s(?:[가-힣]+\s)?(?:잠재력|가능성|자질|재능|소질|역량)(?:이|을|도)?\s(?:[가-힣]+\s)?(?:큼|엿보임|충분함|풍부함|있음|보임|무궁무진함|갖춤|지님|넉넉함|높음|기대됨)(?=\s*(?:\.|$))|"
    rf"[{_WILL}]\s(?:[가-힣]+\s)?바탕이\s(?:탄탄|충분|넉넉|단단)[가-힣]*(?=\s*(?:\.|$))|"
    rf"리라\s(?:봄|믿음|믿어짐|기대함|여김|확신함)(?=\s*(?:\.|$))|(?=[{_WILL}])(?![을를]\s).\s(?:[가-힣]+\s)?(?:주역|인재|재목|사람|인물|지도자|모습)(?:으로|이)\s(?:주목됨|촉망됨|그려짐|보임|손색없음|손색이\s없음)(?=\s*(?:\.|$))")
_ABOUT_THING = re.compile(r"(?<![가-힣])(?!이\s)[가-힣]{2,}(?:이|가|은|(?<![하되르리기내주쓰보지있없이오가드키])는)\s[^.]*$")          # 임자가 따로 있으면 탐구한 것의 앞날이다
_LATER = re.compile(r"(?<![가-힣])(?:앞으로|장차|훗날|언젠가|머지않아|장래|미래[에의]|앞날|시간이\s흐르면|(?:사회|세상)에\s나가|어느\s(?:곳|현장|자리)|어디(?:에|서))")


def future_spots(sentence: str) -> list[tuple[int, int]]:
    """이 학생의 앞날을 점친 말. "산업이 커질 가능성이 있음"처럼 탐구한 것의 앞날은 둔다."""
    return [match.span() for match in FUTURE.finditer(sentence) if match[0].startswith("기대") or _LATER.search(sentence) or not _ABOUT_THING.search(sentence[:match.start()])]


# ── 활동이나 직업의 뜻을 풀이한 말 ──
_PATH = re.compile(r"진로|희망|지망|장래|(?<![가-힣])꿈|관심|꿈꾸|분야|계열|직업|전공|직무|업무|(?<![가-힣])[가-힣]{1,8}(?:교사|공무원|간호사|의사|기사|디자이너|연구원|개발자|건축가|작가|요리사|군인|경찰|소방관|기자|변호사|엔지니어|설계자|관리사|지도자)")
_WITH = r"[와과](?:도|는)?\s(?:[가-힣]+(?:게|히|이|로|접|잘|도)?\s){0,3}?"
GLOSS = re.compile(
    rf"(?:{_WITH}(?:맞닿아\s있|맞닿|이어지|이어져\s있|연결되|연결되어\s있|통하|통함|닿아\s있|맞물려\s있|어울리|어우러지|이어짐|연결됨|직결됨|맞닿음|어울림|어우러짐|상통함|관련됨|관련이\s(?:깊|있)|관계가\s(?:깊|있)|접점이\s(?:많|있|크))[가-힣]*(?:\s(?:활동|주제|분야|경험|일|내용|과정|시간)임)?|"
    r"(?:에|에게|에서|에서도|에게도)\s(?:[가-힣]+\s){0,4}?(?:직결됨|맞닿아\s있음|가까이\s닿아\s있음|필요한\s(?:[가-힣]+\s)?(?:소양|자질|역량|태도|자세|덕목|능력|강점|배움|바탕|과정)(?:임|이기도\s함)|(?:바탕|밑거름|토대|자산|발판|도움|기초)(?:이|가)\s됨)|"
    r"(?:의미\s?(?:있는|가\s있는|가\s깊은|가\s큰)\s(?:주제|활동|내용|경험|일|시간|과정)임|의미가\s(?:있음|깊음|큼)|맥을\s같이\s?함|맥이\s닿음|(?:일맥)?상통함|부합함|(?:꿈|진로|희망|분야)에(?:도)?\s(?:맞)?닿아\s있음)|"
    r"(?:분야|영역|직업|활동|기회|계기|출발점|밑바탕|바탕|기초|첫걸음)(?:임|이기도\s함|(?:이|가)\s되는\s(?:주제|활동|내용)(?:임|이기도\s함)|(?:이|가)\s됨))(?=\s*(?:\.|$))")
# 학생이 스스로 이은 일: "…과 이어진다고 설명함", "…을 연결함"은 끝이 다르므로 걸리지 않는다
_FOUND_BY = re.compile(r"(?:조사|비교|측정|설문|분석|실험|면담|관찰)(?:한|하여|해|하며|에서|로)\s[^.]*(?:로|으로)\s(?:이어짐|연결됨)")


def gloss_spots(sentence: str) -> list[tuple[int, int]]:
    """학생이 한 일 없이 활동이나 직업의 뜻을 진로에 이어 풀이한 문장."""
    match = GLOSS.search(sentence)
    if not match or not _PATH.search(sentence) or _FOUND_BY.search(sentence):
        return []
    return [match.span()]


# 진로나 앞날의 말이 든 문장이 한 일로 끝나지 않으면 되묻는다. 풀이와 덕담의 맺음은 끝이 없어 늘어놓지 않고, 흔한 "한 일"의 끝만 묻지 않는다
_DONE = re.compile(
    r"(?:(?:탐구|조사|분석|정리|설명|발표|제안|제시|작성|제작|설계|수행|참여|이수|선정|설정|구성|구상|기획|계획|비교|검토|파악|확인|이해|해석|표현|완성|활용|적용|실천|실시|운영|진행|경험|토론|토의|주장|강조|수집|기록|관찰|질문|연결|구체화|체계화|검증|도출|"
    r"개발|구현|관리|준비|점검|수립|탐색|접|체험|복습|발휘|추론|예측|측정|선별|수용|서술|안내|지원|소개|마련|지도|해결|완료|공유|보완|수정|연습|구분|분류|고찰|고안|산출|유추|이야기|표시|실험|계산|분담|확장|상담|면담|교환|전달|경청|존중|집중|보충|배정|생각|기여)함|"
    r"세움|정함|만듦|읽음|들음|씀|찾음|찾아냄|살펴봄|살핌|알아봄|나눔|다룸|익힘|배움|맡음|이끎|도움|챙김|그림|풀어냄|옮김|담음|고름|모음|넓힘|이어\s감|거침|삼음|둠|밝힘|바꿈|물음|높임|발전시킴|해냄)(?=\s*(?:\.|$))")
_AIM = re.compile(r"진로|희망|지망|장래|(?<![가-힣])꿈|관심|직업|전공|의\s길(?=[과을이에로]\s)|(?:적임자|인재|재목|주역|일꾼|주인공|지도자)(?:로|으로|이|임)")


# "품은 꿈을 가꾸어 감", "관심을 보임"처럼 무엇을 어찌했다고 끝나면 학생이 한 일이나 드러난 모습이다. "의미를 지님", "믿음을 줌"은 아니다
_LINKED = r"(?!지님|줌|가짐|띰|타고남|내다봄|나타냄|이룸|같이|떠올리|떠올림|부여함|있음|없음|큼|통함|닿음|듯함|만함|어려움|쉬움|[가-힣]*(?<![보쓰모울높들줄붙])임(?=\s*(?:\.|$)))"
_DID = re.compile(rf"[을를도]\s(?:{_LINKED}[가-힣]*[가-힣](?<![는던])\s){{0,2}}?{_LINKED}[가-힣]+(?=\s*(?:\.|$))")


# "정원은 계절을 담는 그릇이라는 해석이 …", "편지 배달의 뜻은 … 있어 …": 학생이 아니라 활동을 임자로 세우고 뜻을 매긴 문장
_DEFINED = re.compile(r"^(?:[^\s.,]+\s){0,3}?(?![^\s]*(?:에서|에게|때|학기|에|로|학생)[은는]\s)[가-힣]+(?:은|는|이|가|와|과)\s[^.]*(?:이라는\s(?:점|데|해석|뜻|면)|라는\s(?:점|데|해석|면)|[가-힣](?:이니|이므로|이라면|이어서|여서|인\s만큼|이기에|기에|이자)\s|데\s있(?:어|으니|으므로|기에)|사이에는\s)")
TOLD_BY = re.compile(r"(?:설명|발표|주장|강조|제시|제안|서술|결론|의견|정리|분석|토론|파악|탐구|조사|표현|확인|비교|작성|기획|설계|찾)[가-힣]*\s*\.?$")          # 뜻을 매긴 것이 학생이라고 밝힌 끝
_GUESS = re.compile(r"(?:듯함|만함|생각됨|판단됨|여겨짐|믿어짐|예감이\s[가-힣]+|눈에\s선함|점쳐짐|기대해\s봄|기대를\s모음|예상함|(?:여지|가능성|잠재력)[가이]\s(?:큼|충분함|엿보임)|(?:닿아|닮아|이어져|연결되어|맞물려)\s있음|(?<![를을]\s)연결됨)(?=\s*(?:\.|$))|(?<![가-힣])이\s학생(?:이|의|은|에게)")


def meaning_asked(sentence: str) -> bool:
    """학생이 한 일인지 되물을 문장인가. 바로 막은 문장은 묻지 않는다."""
    if future_spots(sentence) or gloss_spots(sentence):
        return False
    if _DEFINED.search(sentence.strip()) and not TOLD_BY.search(sentence) or _GUESS.search(sentence):
        return True
    if _DONE.search(sentence.strip()) or _DID.search(sentence.strip()) and not _LATER.search(sentence):
        return False
    return bool(_LATER.search(sentence) or _AIM.search(sentence))


def is_quoted(text: str, start: int) -> bool:
    """주제 이름, 광고 문구처럼 따옴표로 옮긴 말. 학생의 모습을 말한 것이 아니다."""
    return any(match.start() < start < match.end() for match in COPIED.finditer(text))
