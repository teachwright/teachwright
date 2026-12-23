"""학생부 문장 점검기: 기재 금지 소재, 부정 서술, 속마음 맺음, 어색한 말, 형식 문제, 한자·외국 문자를 찾는다.

글을 고치지 않고 문제 목록만 낸다. 찾은 낱말은 '확인할 곳'이다. 내용 단원(예: 물 부족 문제)처럼
문맥상 괜찮은 경우도 걸릴 수 있으므로 마지막 판단은 교사와 `record-common-rules.md`가 한다.
규칙의 근거: `record-common-rules.md` 3장(부정 서술)·7장(문체), `record-guide.md` 1장(기재 금지),
`record-korean-style.md`(어색한 말). 학생 이름은 다루지 않는다(가명 글만 넣는다).

사용법:
    python record_lint.py 기록.txt
    python record_lint.py --split 여러명.txt          # '---' 줄로 학생 구분
    python record_lint.py --json < 기록.txt           # 문제 목록을 JSON으로
종료 코드: 0 문제 없음, 1 문제 있음, 2 읽기 실패·기록 없음.
"""

from __future__ import annotations

import argparse
import bisect
import json
import re
import sys
import unicodedata

from neis_bytes import decode_text, read_text, split_entries

# ── 기재 금지이거나 쓰지 않는 소재 (record-guide.md 1장, record-common-rules.md 2장·5장) ──
# (종류, 정규식). 종류만 알리고 구체 값은 되풀이하지 않는다는 규칙(공통 규칙 4장)에 맞춰 종류 이름을 함께 낸다
PROHIBITED_KINDS = (
    # 상의 이름과 등수도 수상이다. "상장 기업", "세종대왕 동상", "국내 1위 기업", "우승열패"는 아니다 (넷째 검토 H3)
    ("대회·수상", r"수상|대회|공모전|표창|우승(?!열패)|입상|(?<!올림픽 )(?<!올림픽)메달(?!\s?(?:수(?![가-힣])|집계|순위|개수))|올림피아드|해커톤|상장(?!\s?(?:기업|회사|주식|폐지|사(?![가-힣])|된|되|하))|"
                 r"(?<![가-힣])(?:금|은|동|장려|최우수|우수|특별|대)상(?=을\s?(?:받|수상|차지|획득)|\s?(?:수상|획득))|"
                 r"\d{1,2}\s?위(?:를|에|로)?\s?(?:차지|입상|기록|달성|올라|오르)|[1-3]\s?등(?:을|으로)?\s?(?:차지|입상|수상|했|함|하여|한)"),
    ("학교 밖 활동", r"방과\s?후\s?(?:학교|수업|교실|활동|프로그램|강좌|과정)|방과후|(?<!대)학원|교외|학교\s*밖|K-?MOOC|KOCW|과외(?!\s?(?:시간|활동))|사교육(?!비)|교환\s?학생"),
    ("가정·부모", r"가정\s*(?:형편|사정)|가정사|부모|아버지|어머니|가족|(?<![가-힣])(?:엄마|아빠)(?!\s?(?:곰|닭|오리|돼지|고양이|펭귄|새(?!로|롭|해|벽)))|기초\s?생활\s?수급|수급자|차상위|한부모"),
    # 교과 내용 낱말은 뺀다: 질병과 병원체, 감염성 질병, 질병의 예방, 병원체·병원균
    ("건강·상담(창체 진로 상담은 예외)", r"건강|(?<!감염성 )질병(?!\s*[과와]\s*병원체|의\s*(?:원인|예방|종류|전파|감염)|\s*예방)|"
                                       r"진단|장애(?!물)|병원(?![체균]|\s*(?:실습|견학|체험))|상담|면담|"
                                       r"정신과\s?(?:진료|치료|약)|우울(?:감|증)|(?<!대)(?<!경제 )(?<!금융 )공황|느린\s?학습자|경계선\s?지능|ADHD"),
    # 별의 겉보기 등급·절대 등급은 지구과학 내용이다
    ("성적·등급", r"(?<!정)성적|(?<!겉보기 )(?<!겉보기)(?<!절대 )(?<!절대)등급|석차|모의고사|전국연합|기초\s?학력\s?미달|학습\s?부진"),
    ("봉사활동", r"봉사\s?활동"),
    ("영재교육 기관", r"영재\s?교육"),
    ("학교폭력", r"학교\s?폭력|학폭|따돌림|왕따"),
    ("장학금", r"장학금|장학생"),
    ("어학·인증시험·자격증", r"공인\s?어학|(?i:TOEIC|TOEFL|TEPS|HSK|JLPT|DELF|DALF|DELE)|토익|토플|텝스|한자\s?능력|인증\s?시험|자격증"),
    ("논문·출판·특허", r"논문|학회|출간|특허|실용신안"),
    ("해외 활동", r"어학\s?연수|해외\s*(?:봉사|연수|활동)"),
)

# ── 부정 서술: 이전의 부족, 실패, 사건, 다른 학생의 부족을 짐작하게 하는 말 (공통 규칙 3장) ──
# 성격 단정, 부족한 모습. '혼자서 실험을 설계함'처럼 혼자 해낸 활동은 뺀다
SOLO_WORK = r"(?:실험|탐구|조사|설계|해결|분석|제작|정리|완성|작성|연구|풀|만들|읽|공부)"
CHARACTER_WORDS = (r"산만|이기적|부족(?:함|했|하여|해서|한\s*(?:모습|점|부분|편|상태))|말수가\s*적|"
                   r"혼자(?!서\s+(?:[가-힣]+[을를]\s+)?" + SOLO_WORK + ")")
# 앞의 사건을 떠올리게 하는 말. 지구과학의 지각(변동·구조 등)은 뺀다
INCIDENT_WORDS = (r"지각(?!\s*(?:변동|운동|판|구조|평형|열류|과\s*맨틀|의\s*(?:구성|변동|구조|운동|두께|성분)|을\s*이루))|"
                  r"지적받|사과하|사과함|사과를\s*(?:받|전)")
REVERSAL_WORDS = (r"늘어남|늘어난|늘자|줄었|줄어듦|다툼|다투|했으나|했지만|지키지 않|지키지 못|어색해하|"
                  r"어려워하|헷갈려|저조|아쉬운|활동임\.|대부분의 과제|썼음|아직 말이|실수 후|"
                  # "떨었으나", "편이었으나", "잦았으나": 앞의 모습을 뒤집는 꼴 (넷째 검토 M3)
                  # 교과 서술("서양 문물을 받아들였으나 … 한계를 분석함", "노동 환경이 개선되는 과정을 조사함")은 학생의 모습이 아니다 (r55)
                  rf"(?:[었았였]으나|[었았였]지만)(?![^.\n]{{0,40}}(?:과정|원인|까닭|배경|한계|사실|이유|사례|방안|영향)[을를]\s?(?:분석|조사|설명|탐구|정리|비교|발표|파악|이해|추론|탐색))|모습에서\s?벗어나|(?:소극적|내성적|수동적|부정적)[^.]{0,10}벗어나|(?<!경기 )(?<!경기)(?<!수출 )(?<!판매 )(?<!투자 )(?<!소비 )(?<!실적 )부진|뒤처지|뒤떨어지")
CHANGE_WORDS = (r"좋아짐|좋아졌|정확해짐|정확해졌|향상됨|향상되었|향상시|신장됨|늘어 ?감|늘려 감|줄어들었|줄어 ?감|"
                rf"개선되(?![^.\n]{{0,40}}(?:과정|원인|까닭|배경|한계|사실|이유|사례|방안|영향)[을를]\s?(?:분석|조사|설명|탐구|정리|비교|발표|파악|이해|추론|탐색))|개선됨|나아짐|나아졌|나아지|달라진\s?모습|모습이\s?달라|자신감이\s?(?:생|붙|늘)")
FAILURE_WORDS = (r"처음에는|처음엔|처음 설계한|첫 실험에서|예상과 달|(?<!시장 )(?<!시장)(?<!정부 )(?<!정부)실패|서툴|서툰|치우친 것을 발견|"
                 r"달라지는 점을 발견|지 않자|두 번 다시|도움을 받|질문을 받은 뒤|하게 됨|게 되었")
NEGATIVE_FORM = r"빠뜨리지 않|한 번도|미루지 않|넘기지 않|늦지 않|거르지 않|어기지 않"   # 부정문으로 쓴 성실함
EVENT_WORDS = r"갈등(?!\s*(?:구조|양상|관계))|전학 온|화해|막힌 친구|소외된|이 낮은 (?:팀원|친구|모둠원)"          # 사건, 다른 학생의 단서
# 자기 풀이를 고쳤다는 말은 풀이가 틀렸었다는 뜻이다 (전체 평가 6회차 세특 1: "풀이를 스스로 점검하고 수정함")
# 고친 것이 풀이일 때만 막는다. 풀이와 "수정" 사이에 다른 목적어("축의 간격을", "보고서를")가 있으면 그것을 고친 일이다 (2026-12-17 검토)
OWN_SOLUTION = r"(?:(?<!뜻)풀이|검산|답안|계산|(?<![가-힣])답(?=[을를의\s])|(?<!모둠 )(?<!모둠)과제)(?:\s*(?:과정|단계|결과|방법|식|내용))?"      # 과제: 바148 main 결정
# "풀이의 단계를", "풀이의 잘못된 곳을"처럼 풀이의 한 부분을 고친 것도 풀이를 고친 일이다 (바140)
SOLUTION_PART = r"(?:의\s(?:[가-힣]+\s)?(?:곳|부분|단계|과정|순서|일부|식|값|결과))?"
FIX_VERB = r"(?:수정|보완|정정)(?!하도록)(?:함|하|한|해|했)|고치|고쳐|고침|고친|고쳤|바로잡"
SOLUTION_FIX = (rf"(?<!친구의 )(?<!모둠원의 ){OWN_SOLUTION}{SOLUTION_PART}[을를](?:(?![가-힣]+[을를]\s)[^.\n]){{0,40}}(?:{FIX_VERB})|"
                rf"수정(?:한|된|\s보완한)\s*{OWN_SOLUTION}(?!\s*(?:영상|자료))|"
                # "자기 풀이에서 단계를 수정하여", "계산 과정에서 값을 보완하여": 풀이 안의 것을 고친 일도 풀이를 고친 일이다 (바148 r56 세특 1 r8)
                rf"(?<!친구의 )(?<!모둠원의 ){OWN_SOLUTION}{SOLUTION_PART}에서\s[^.\n]{{0,40}}?(?:{FIX_VERB})")
NEGATIVE = "|".join((CHARACTER_WORDS, INCIDENT_WORDS, REVERSAL_WORDS, CHANGE_WORDS, FAILURE_WORDS,
                     NEGATIVE_FORM, EVENT_WORDS))

# ── 고치기 전의 잘못을 드러내는 말 (공통 규칙 3장 "고친 일", 바140 r53 세특 1) ──
# "고침"을 막자 AI가 "잘못된 곳을 찾아 수정함"으로 낱말만 바꾸었다. 잘못을 가리키는 말은 고친 낱말과 상관없이 막는다.
# 실수(實數)는 수학 내용이라 행동이 붙을 때만 본다. 바깥 자료의 잘못("기사 속 잘못된 정보", "통계 자료의 오류")과 오류의 종류(논리적 오류)는 둔다
# 같은 뜻의 말도 함께 본다 (main r54 지시): 미흡·미비·누락·오개념·오타·오탈자·결함, 헷갈림·혼동·빠뜨림의 활용형
ERROR_WORDS = re.compile(r"잘못(?!\s?알려진)|오류|틀(?:린|림|렸|려|리)|오답|착오|미흡|미비(?:함|하|한|했|점|한\s)|누락|오개념|오타|오탈자|(?<![가-힣])결함|"
                         r"헷갈|혼동(?:하|한|했|함|을|된|되)|빠뜨(?:린|림|렸|려|리)|"
                         r"실수(?=하|한|했|함|를\s?(?:줄|찾|발견|고|바로|반복|확인|점검|하)|가\s?(?:있|잦|많|나|생|없)|\s?없이|\s?없도록)")
# 고칠 대상을 가리키는 말: "고칠 곳", "수정할 부분", "맞지 않는 곳" (바148 r56 세특 1 r8, main 결정). 틀린·잘못된 곳은 ERROR_WORDS가 본다.
# 친구·다른 모둠의 글에 고칠 점을 찾아 주는 활동과 바깥 자료("기사 속 맞지 않는 부분")는 둔다
FIX_TARGET = re.compile(r"(?:고칠|고쳐야\s?할|수정할|수정해야\s?할|보완할|보완해야\s?할|맞지\s?않는)\s?(?:곳|부분|점(?![검수차])|데(?!이))")
PEER_WORK = re.compile(r"친구|모둠원|다른\s?(?:모둠|조|학생|팀)|동료|상대|짝(?![가-힣])")
ALWAYS_PRIOR = re.compile(rf"정정(?:함|하|한|해|했)|{SOLUTION_FIX}")
OUTSIDE_FIX = re.compile(r"바로잡")          # 바깥 자료의 잘못을 바로잡는 활동("띄어쓰기 오류를 바로잡는 국어 활동")은 둔다 (코드 검토 r54)
OWN_MARK = re.compile(r"자기|자신|스스로|본인")
MATERIAL = (r"자료|기사|뉴스|정보|주장|광고|통계|그래프|도표|사례|논증|논리|추론|문헌|보도|댓글|게시물|영상|교과서|속설|통념|상식|"
            r"설문|번역기|인공지능|챗봇|지도|지문|역사\s?왜곡|문법|맞춤법|띄어쓰기|측정|인물|소설|작품|문장")
# "자료 정리에서 누락"처럼 조사 없이 다른 낱말이 이어지면 학생 자신의 일이다
OUTSIDE_BEFORE = re.compile(rf"(?:{MATERIAL})(?:(?:의|에|에서|\s?속(?:의)?|에\s?(?:담긴|나타난|숨은|있는))\s?(?:[가-힣]+\s)?|\s?)$")
OUTSIDE_AFTER = re.compile(r"^(?:된|한)?\s?(?:정보|주장|통념|상식|믿음|인식|보도|뉴스|기사|광고|속설|개념)")
# 배우는 내용인 잘못: "헷갈리기 쉬운 글자", "기록 업무에서 실수를 줄이는 방법", 코딩의 "오류 목록", "코드의 논리 오류" (스킬 예문)
CONTENT_ERROR_AFTER = re.compile(r"^(?:리?기\s?쉬운|[을를]\s?줄이는\s?(?:방법|요령|전략)|\s?(?:목록|메시지|처리|유형))")
# 정보 교과의 디버깅("오류를 찾아 수정함")은 배우는 내용이다. 코드·알고리즘을 말하는 문장의 '오류'만 둔다
CODING = re.compile(r"코드|코딩|프로그램|알고리즘|순서도|디버깅|버그|반복문|조건문|함수")
CONTENT_ERROR_BEFORE = re.compile(r"(?:코드|프로그램|컴파일|실행)(?:의|에서)?\s?(?:논리\s?)?$")
OUTSIDE_FIX_HEAD = re.compile(rf"(?:{MATERIAL})(?:의|에서|\s?속의?)?\s?(?:오류|오개념|(?:잘못|틀린)\S*\s?[가-힣]+)[을를]\s?$")      # "띄어쓰기 오류를 바로잡는"
OWN_MADE = re.compile(rf"(?:발표|보고서|탐구|실험|활동|모둠|제작한|만든|작성한|정리한)\s?(?:{MATERIAL})")      # "발표 자료의 오타"는 학생이 만든 자료다
FALLACY = re.compile(r"(?:논리|인과|일반화|흑백|순환|귀납|연역|표본|통계|합성|분할|권위|감정|허수아비)(?:적|의)?\s?$")
KINDS_OF_ERROR = re.compile(r"^(?:의\s?(?:유형|종류|개념|뜻)|\s?가능성)")
PRIOR_KIND = "고치기 전의 잘못"
PRIOR_MESSAGE = ("고치기 전의 잘못을 드러내는 말입니다(잘못, 오류, 틀림, 실수, 미흡, 누락, 오개념, 헷갈림, 고침, 바로잡음, 풀이·계산·답을 수정함 등). "
                 "'수정함', '보완함'으로 낱말만 바꾸어도 틀렸었다는 뜻이 남습니다. 학생이 점검한 행동과 확인한 결과로 써 주세요 "
                 "(예: 검산 과정에서 풀이 단계를 점검하여 나눗셈 결과를 확인함).")
FIX_STYLE = re.compile(r"고(?:쳐|침|친|쳤)")
FIX_STYLE_MESSAGE = ("'고침'은 학생부에서 어색한 말입니다. 글·설계·발표 자료를 의견에 따라 다듬은 일이면 '수정함'으로 쓰고, "
                     "풀이·계산·답의 잘못을 고친 일이면 '수정함', '보완함'으로 바꾸지 말고 점검하여 확인한 일로 써 주세요.")

# ── 어색한 말 (공통 규칙 7장, record-korean-style.md): 교사 기록 928문장에 드문 말, 의도로 맺는 말 ──
AWKWARD_WORDS = r"까닭|짚|이어 감|이어 가며|넓혀|나누어 맡|고쳐|고침|고친|찾아 읽|따져|되짚"
INTENT_WORDS = (r"해냄|해내[는고며면]|해 냄|따짐|[가-힣] 감[.,]|[가-힣] 가는 학생|(?<![힘애음])씀[.,]|(?<![힘애음])씀$|"          # "힘씀", "애씀", "마음씀"은 둔다
                r"하려 함|하려고 함|려고 함\.|려 함\.")
UNSUPPORTED_WORDS = (r"신뢰를 얻|읽어 ?내|풀어 ?내|다듬|해 나가|해 가며|나가며|늘림|높임|떠받치|완성도를 높|"
                     r"보완해|빠진 핵심|·")                                    # 가운뎃점은 바이트 확인이 안 된다
STYLE = "|".join((AWKWARD_WORDS, INTENT_WORDS, UNSUPPORTED_WORDS))

# ── 속마음으로 맺는 문장 (2026-12-09 사용자 지시, 세 학생부 항목 모두) ──
INNER = re.compile(r"(?:느낌|생각함|생각해\s*봄|다짐함|배움|알게\s*됨|이해함)(?=\s*(?:[.!?]|$))")
# ── 끝 문장의 덕담, 근거 없는 평가어, 최상급, 성격으로 여는 문장 ──
WISH = re.compile(r"기대됨|발전이\s*기대|기대되는|앞으로가\s*기대|바람직한\s*성장이")
EVALUATION = re.compile(r"성실|착함|친절|배려심|책임감|모범|원만|우수|협동심|적극적")
ACTION = re.compile(r"정리|설명|제안|발표|만들|나누|점검|맡아|맡음|수행|안내|기록|배정|실천|질문|연습|경청")
MAX_BARE_EVALUATIONS = 2   # 행동 없이 평가어가 이보다 많으면 알린다
TRAIT_START = re.compile(r"^(?:매우\s*|항상\s*)?(?:성실|착한|친절|책임감|모범적|원만|적극적|배려심|밝고|차분한|"
                         r"성격이|품성이|인성이|모든\s*면에서)")
SUPERLATIVE = re.compile(r"탁월|독보적|최고|최상|누구보다|신망이\s*두터")
# ── 시점 표현: 새로 맡은 역할이나 넓힌 활동에만 쓴다 (공통 규칙 3장) ──
TIME_WORD = re.compile(r"(?:[12]학기|학기 (?:말|후반)|활동 후반|\d+월)(?:에는|부터)")
NEW_ROLE = re.compile(r"맡|까지 확장|범위를 확대|새로")
# ── 형식: 줄바꿈, 특수문자, 번호 매기기 (공통 규칙 7장·8장) ──
ALLOWED_MARKS = set(" .,()-·")   # 가운뎃점은 STYLE이 따로 알린다
NUMBERING = re.compile(r"(?:^|\s)\d+[.)]\s")
# 부호마다 바꿀 말. 한 문장의 같은 갈래 부호는 한 번만 알린다 (넷째 검토 L2: "『』"가 글자마다 두 번 나오고 바꿀 길이 없었음)
MARK_FIXES = (("%％‰", "'%'는 '퍼센트'로 씀"), (":：", "'1:1'처럼 비율이면 '1 대 1'로, 그 밖에는 부호를 빼고 풀어 씀"),
              ("『』「」《》〈〉<>", "책·작품 제목은 부호를 빼고 제목만 씀"), ("\"'“”‘’", "따옴표를 빼고 씀"),
              ("~～", "'부터 …까지'로 풀어 씀"), ("/", "'와', '또는'으로 풀어 씀"))
# ── 한자·외국 문자 (2026-12-11 Codex 시험: 행특에 중국어 간체 "积极"이 섞임) ──
# 학생부 문장은 한글로 쓴다. 한국 한자(KS X 1001, CP949에 있음)와 그 밖의 한자(중국어 간체 등)를 나누어 알린다
HAN_RANGES = ((0x2E80, 0x2FDF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0x20000, 0x3134F))
HANGUL_LETTER_RANGES = ((0x1100, 0x11FF), (0x3130, 0x318F), (0xA960, 0xA97F), (0xAC00, 0xD7A3), (0xD7B0, 0xD7FF))
KANA_RANGES = ((0x3040, 0x30FF), (0x31F0, 0x31FF), (0xFF66, 0xFF9F))
NON_KOREAN_HAN = "중국어 간체 등 한국 한자가 아닌 글자"
CHECK_NOTE = re.compile(r"\s*\[[^\[\]\n]{0,20}확인 필요\]")      # 모르는 값의 자리 (공통 규칙 6장·7장). 특수문자로 보지 않는다
# ── 날짜는 '발표(2026.03.02.)'로 쓴다 (공통 규칙 7장). 3월 2일, 2026. 3. 2., 2026-03-02는 고친다 ──
DATE_FORM = re.compile(r"(?:\d{4}년\s*)?\d{1,2}월\s*\d{1,2}일|\d{4}\.\s+\d{1,2}\.(?:\s*\d{1,2}\.?)?|\d{4}\.(?:\d\.\d{1,2}|\d\d\.\d(?!\d))|"
                       r"\d{4}[-/]\d{1,2}[-/]\d{1,2}")
SENTENCE_BREAK = re.compile(r"(?<=[.!?])(?<!\d{4}\.\d{2}\.\d{2}\.)\s+")          # 문장 앞의 날짜 "2026.06.05. "에서는 나누지 않는다

MESSAGES = {
    "prohibited": "기재 금지이거나 쓰지 않는 소재일 수 있습니다. 종류를 확인하고 빼 주세요.",
    "negative": "부정적 서술이나 이전의 부족, 사건을 짐작하게 하는 말입니다. 학생이 한 일과 지금의 모습으로 써 주세요.",
    "style": "학생부에서 어색한 말이나 의도로 맺는 말입니다. 한자어 동사 + '함'으로 바꿔 주세요.",
    "inner": "'느낌, 생각함, 다짐함, 배움, 알게 됨, 이해함' 같은 속마음 끝맺음 대신 학생이 한 행동으로 맺어 주세요.",
    "wish": "끝 문장의 덕담을 장면에서 드러난 특성으로 바꿔 주세요.",
    "evaluations": "평가어 나열 대신 관찰한 구체 장면을 써 주세요.",
    "trait_start": "성격 단정으로 시작합니다. 관찰 근거로 여는지 확인해 주세요.",
    "superlative": "최상급 표현을 관찰한 행동과 기간으로 바꿔 주세요.",
    "time": "시점 표현이 그 전의 부족을 짐작하게 합니다. 새로 맡은 역할이나 넓힌 활동일 때만 써 주세요.",
    "format": "줄바꿈, 특수문자, 번호 매기기를 빼고 한 문단으로 써 주세요.",
    "date": "날짜는 '발표(2026.03.02.)'처럼 내용 뒤 괄호에 연도 4자리, 월·일 2자리로 써 주세요. 연도를 모르면 날짜를 빼고 확인 필요에 적어 주세요.",
    "foreign": "한자나 외국 글자가 섞였습니다. 학생부 문장은 한글로 써 주세요(이름·용어도 한글로).",
}
LABELS = {"prohibited": "기재 금지 소재", "negative": "부정 서술", "style": "어색한 말", "inner": "속마음 맺음",
          "wish": "덕담 맺음", "evaluations": "평가어 나열", "trait_start": "성격으로 시작", "superlative": "최상급",
          "time": "시점 표현", "format": "형식", "date": "날짜 표기", "foreign": "한자·외국 문자"}

_PROHIBITED = tuple((kind, re.compile(pattern)) for kind, pattern in PROHIBITED_KINDS)
_NEGATIVE = re.compile(NEGATIVE)
_STYLE = re.compile(STYLE)


class Spans(list):
    """문장 자리 목록과, 문장 번호를 이분 탐색으로 찾기 위한 시작 자리 목록."""

    def __init__(self, spans: list[tuple[int, int]]) -> None:
        super().__init__(spans)
        self.starts = [a for a, _ in spans]


def sentence_spans(text: str) -> Spans:
    """문장마다 (시작, 끝) 자리. 마침표 뒤에 띄어쓰기가 있어야 나누므로 날짜 (2026.03.01.)는 나뉘지 않는다."""
    spans, start = [], 0
    for match in SENTENCE_BREAK.finditer(text):
        spans.append((start, match.start()))
        start = match.end()
    if start < len(text):
        spans.append((start, len(text)))
    return Spans(spans)


def _sentence_number(start: int, spans: list[tuple[int, int]]) -> int:
    """start 가 든 문장의 번호 (1부터). 문장 사이 빈칸이면 마지막 문장 번호. 문장마다 훑지 않고 이분 탐색한다."""
    starts = spans.starts if isinstance(spans, Spans) else [a for a, _ in spans]
    index = bisect.bisect_right(starts, start) - 1
    if index >= 0:
        a, b = spans[index]
        if start < max(b, a + 1):
            return index + 1
    return len(spans)


def _issue(code: str, text: str, start: int, end: int, spans: list[tuple[int, int]], kind: str = "") -> dict:
    sentence = _sentence_number(start, spans)
    issue = {"code": code, "label": LABELS[code], "word": text[start:end], "sentence": sentence,
             "start": start, "end": end, "message": MESSAGES[code]}
    if kind:
        issue["kind"] = kind
    return issue


def _outside_error(text: str, start: int, end: int, sentence: tuple[int, int]) -> bool:
    """바깥 자료의 잘못이나 오류의 종류를 말하는가 ("기사 속 잘못된 정보", "논리적 오류의 유형"). 자기·스스로가 든 문장은 아니다."""
    head, tail = text[sentence[0]:start], text[end:sentence[1]]
    if text[start:end] == "바로잡" and OUTSIDE_FIX_HEAD.search(head) and not OWN_MARK.search(text, *sentence):
        return True
    if CONTENT_ERROR_AFTER.match(tail) or CONTENT_ERROR_BEFORE.search(head):
        return True
    if text[start:end] == "오류" and CODING.search(text, *sentence):
        return True
    if OWN_MARK.search(text, *sentence) or OWN_MADE.search(head):
        return False
    return bool(OUTSIDE_BEFORE.search(head) or OUTSIDE_AFTER.match(tail) or FALLACY.search(head) or KINDS_OF_ERROR.match(tail))


def _prior_issues(text: str, spans: list[tuple[int, int]]) -> list[dict]:
    """고치기 전의 잘못을 드러내는 말 (바140). 잘못을 가리키는 말과, 풀이·계산·답을 고친 말."""
    found = [(m.start(), m.end()) for m in ALWAYS_PRIOR.finditer(text)]
    for match in [*ERROR_WORDS.finditer(text), *OUTSIDE_FIX.finditer(text)]:
        sentence = spans[_sentence_number(match.start(), spans) - 1] if spans else (0, len(text))
        if not _outside_error(text, match.start(), match.end(), sentence):
            found.append((match.start(), match.end()))
    for match in FIX_TARGET.finditer(text):
        sentence = spans[_sentence_number(match.start(), spans) - 1] if spans else (0, len(text))
        if not PEER_WORK.search(text, sentence[0], match.start()) and not _outside_error(text, match.start(), match.end(), sentence):
            found.append((match.start(), match.end()))
    return [{**_issue("negative", text, start, end, spans, PRIOR_KIND), "message": PRIOR_MESSAGE} for start, end in sorted(set(found))]


def _style_issues(text: str, spans: list[tuple[int, int]], prior: list[dict]) -> list[dict]:
    """어색한 말. 잘못을 고친 문장의 "고침"은 따로 알리지 않는다: '한자어 동사 + 함'으로 바꾸라 하면 "수정함"이 된다 (바140)."""
    sentences = {issue["sentence"] for issue in prior}
    issues = []
    for match in _STYLE.finditer(text):
        issue = _issue("style", text, match.start(), match.end(), spans)
        if FIX_STYLE.fullmatch(match.group()):
            if issue["sentence"] in sentences:
                continue
            issue = {**issue, "message": FIX_STYLE_MESSAGE}
        issues.append(issue)
    return issues


def _word_issues(text: str, spans: list[tuple[int, int]]) -> list[dict]:
    issues = []
    for kind, pattern in _PROHIBITED:
        issues += [_issue("prohibited", text, m.start(), m.end(), spans, kind) for m in pattern.finditer(text)]
    prior = _prior_issues(text, spans)
    issues += prior + _style_issues(text, spans, prior)
    for code, pattern in (("negative", _NEGATIVE), ("inner", INNER), ("superlative", SUPERLATIVE), ("date", DATE_FORM)):
        issues += [_issue(code, text, m.start(), m.end(), spans) for m in pattern.finditer(text)]
    return issues


def _sentence_issues(text: str, spans: list[tuple[int, int]]) -> list[dict]:
    issues = []
    for start, end in spans:
        part = text[start:end]
        time = TIME_WORD.search(part)
        if time and not NEW_ROLE.search(part[time.end():]) and "1학기에" not in part:
            issues.append(_issue("time", text, start + time.start(), start + time.end(), spans))
    if spans:
        start, end = spans[-1]
        wish = WISH.search(text, start, end)
        if wish:
            issues.append(_issue("wish", text, wish.start(), wish.end(), spans))
    return issues


def _in(code: int, ranges: tuple[tuple[int, int], ...]) -> bool:
    return any(low <= code <= high for low, high in ranges)


def foreign_kind(ch: str) -> str | None:
    """한글·영문 밖의 글자 종류. 한글, 영문(ASCII), 숫자, 기호면 None."""
    code = ord(ch)
    if code < 0x80 or _in(code, HANGUL_LETTER_RANGES):
        return None
    if _in(code, HAN_RANGES):
        try:
            ch.encode("cp949")      # 한국 한자(KS X 1001)는 CP949에 있고, 중국어 간체·일본 신자체는 대개 없다
        except UnicodeEncodeError:
            return NON_KOREAN_HAN
        return "한자"
    if _in(code, KANA_RANGES):
        return "일본 문자"
    if unicodedata.category(ch)[0] == "L":
        return "외국 문자"
    return None


def _foreign_issues(text: str, spans: list[tuple[int, int]]) -> list[dict]:
    """이어진 한자·외국 글자를 한 덩어리로 알린다 (예: '积极' 한 건)."""
    kinds = [foreign_kind(ch) for ch in text]
    issues, index = [], 0
    while index < len(text):
        if kinds[index] is None:
            index += 1
            continue
        end = index
        while end < len(text) and kinds[end] is not None:
            end += 1
        run = kinds[index:end]
        kind = NON_KOREAN_HAN if NON_KOREAN_HAN in run else run[0]   # 간체가 하나라도 있으면 간체로 알린다
        issues.append(_issue("foreign", text, index, end, spans, kind))
        index = end
    return issues


def _whole_issues(text: str, spans: list[tuple[int, int]]) -> list[dict]:
    issues = []
    evaluations = list(EVALUATION.finditer(text))
    if len(evaluations) > MAX_BARE_EVALUATIONS and not ACTION.search(text):
        issues.append(_issue("evaluations", text, evaluations[0].start(), evaluations[-1].end(), spans))
    trait = TRAIT_START.search(text)
    if trait:
        issues.append(_issue("trait_start", text, trait.start(), trait.end(), spans))
    notes = {index for match in CHECK_NOTE.finditer(text) for index in range(*match.span())}
    seen = set()
    for index, ch in enumerate(text):
        if index in notes or ch in ALLOWED_MARKS or unicodedata.category(ch)[0] in "LM" or unicodedata.category(ch) == "Nd":
            continue
        family = next((fix for marks, fix in MARK_FIXES if ch in marks), "")
        place = (_sentence_number(index, spans), family or ch)
        if place in seen:
            continue
        seen.add(place)
        issue = _issue("format", text, index, index + 1, spans)
        issues.append({**issue, "message": f"{issue['message']} {family}." if family else issue["message"]})
    issues += [_issue("format", text, m.start(), m.end(), spans) for m in NUMBERING.finditer(text)]
    return issues


def lint(text: str) -> list[dict]:
    """학생 한 명의 글에서 찾은 문제 목록 (자리 순). 글은 앞뒤 공백을 지우고 완성형으로 맞춘 뒤 본다."""
    text = unicodedata.normalize("NFC", text.replace("\r\n", "\n")).strip()
    spans = sentence_spans(text)
    issues = (_word_issues(text, spans) + _sentence_issues(text, spans) + _whole_issues(text, spans)
              + _foreign_issues(text, spans))
    return sorted(issues, key=lambda issue: (issue["start"], issue["code"]))


def _shown(word: str) -> str:
    return "".join(ch if ch.isprintable() and not ch.isspace() or ch == " " else f"U+{ord(ch):04X}" for ch in word)


def format_report(results: list[list[dict]]) -> str:
    lines = []
    for number, issues in enumerate(results, 1):
        if not issues:
            lines.append(f"[{number}] 문제 없음")
            continue
        lines.append(f"[{number}] 확인할 곳 {len(issues)}개")
        for issue in issues:
            kind = f"({issue['kind']}) " if "kind" in issue else ""
            lines.append(f"  - {issue['sentence']}번째 문장 '{_shown(issue['word'])}' {issue['label']}: "
                         f"{kind}{issue['message']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="학생부 문장 점검 (금지 소재, 부정 서술, 속마음 맺음, 형식)")
    parser.add_argument("file", nargs="?", help="텍스트 파일 (없으면 표준입력)")
    parser.add_argument("--split", action="store_true", help="'---' 줄로 여러 학생의 글 구분")
    parser.add_argument("--json", action="store_true", help="문제 목록을 JSON으로 출력")
    args = parser.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        text = read_text(args.file) if args.file else decode_text(sys.stdin.buffer.read())
    except (OSError, UnicodeDecodeError) as error:
        sys.stdout.write(f"파일을 읽을 수 없음: {error}\n")
        return 2
    entries = split_entries(text) if args.split else ([text] if text.strip() else [])
    if not entries:
        sys.stdout.write("확인할 기록이 없음\n")
        return 2
    results = [lint(entry) for entry in entries]
    if args.json:
        payload = [{"entry": number, "issues": issues} for number, issues in enumerate(results, 1)]
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=1) + "\n")
    else:
        sys.stdout.write(format_report(results) + "\n")
    return 1 if any(results) else 0


if __name__ == "__main__":
    sys.exit(main())
