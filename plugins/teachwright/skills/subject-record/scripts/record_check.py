"""학생부 초안 한 번에 점검: 바이트(neis_bytes), 문장 점검(record_lint), 메모 대조.

에이전트가 SKILL.md를 깨진 글자로 읽어도 핵심 규칙이 지켜지도록 규칙을 이 스크립트가 직접 검사한다
(2026-12-11 Codex 시험: 바이트를 안 셈, 책임 안내 없음, 메모에 없는 평가어, 중국어 간체 섞임).
- 바이트: NEIS 계산(neis_bytes.py)으로 세고, 한도를 넘으면 실패로 본다.
- 문장 점검: record_lint.py의 금지 소재·부정 서술·형식·한자 섞임을 모두 본다.
- 메모 대조: 초안의 평가어·역량어, 숫자·날짜·기간, 활동 낱말, 목적·이유, 속마음이 교사 메모에 없거나 평가 기준에만 있는 행동이면
  '메모에 없는 말'로 알린다. 학생이 여럿이면 그 학생의 줄과 함께한 줄, 이름표 없는 공통 메모하고만 견준다 (record_memo.py).
- 학생 글 대조: 메모에 든 학생의 글(독후감, 소감문 등)에서 깨달음·느낌·다짐을 어미만 바꿔 옮기면 실패로 본다.
- 답변은 make_answer.py가 이 점검(check_entry)을 불러 통과한 문장으로만 만든다.
출력은 UTF-8이다. 결과 줄 맨 앞의 RESULT: 는 깨진 화면에서도 읽히도록 ASCII로 쓴다.

사용법:
    python record_check.py --item 세특 --memo 메모.txt 초안.txt
    python record_check.py --item 행특 --split --memo 메모.txt 여러명.txt     # '---' 줄로 학생 구분
    python record_check.py --item 창체 --limit 700 --memo 메모.txt 초안.txt   # 한도를 직접 줄 때
    python record_check.py --item 세특 --no-limit --memo 메모.txt 초안.txt    # 초등학교(글자 수 제한 없음)
    python record_check.py --item 행특 --no-memo 교사문장.txt                  # 교사가 쓴 문장 점검만 할 때
--item 은 세특·창체·행특 (영문 subject·activity·behavior 도 됨).
종료 코드: 0 통과, 1 고칠 곳 있음, 2 읽기 실패·기록 없음·메모 없음.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache

from neis_bytes import _format as format_bytes
from neis_bytes import _positive_int, check, decode_text, read_text, split_entries
from record_lint import format_report, lint
from record_memo import has_result, memo_of, same_aim, split_criterion

# 항목별 기본 글자 수 한도 (2026학년도 중·고). 창체는 영역마다 다르면 --limit 으로 준다
ITEMS = {"세특": 500, "창체": 500, "행특": 300}
ITEM_ALIASES = {"subject": "세특", "activity": "창체", "behavior": "행특",
                "교과세특": "세특", "세부능력": "세특", "창의적체험활동": "창체", "행동특성": "행특", "행발": "행특"}

# 답변은 make_answer.py가 조립한다. 틀을 내고 [ ] 자리를 채우게 했더니 자리와 문구가 되풀이해 어긋났다 (전체 평가 5~9회차, 2026-12-17)
NEXT = "답변은 직접 쓰지 않고 scripts/make_answer.py로 만든다 (references/record-check-scripts.md 0장)"

# 메모에 근거가 있어야 쓰는 평가어·역량어의 줄기. 초안에 있는데 메모에 없으면 알린다 (공통 규칙 1장 지어내지 않기)
JUDGEMENT_STEMS = (
    "역량", "능력", "의사소통", "소통", "성실", "적극", "원만", "차분", "배려", "책임감", "리더십", "주도", "열정",
    "꼼꼼", "탁월", "뛰어", "돋보", "우수", "협력", "협동", "공감", "경청", "창의", "논리", "비판적", "탐구심",
    "호기심", "끈기", "인내", "성장", "회복", "신뢰", "모범", "사고력", "이해력", "표현력", "분석력", "통찰",
    "존중", "솔선", "헌신", "성숙", "자신감", "진지", "핵심", "과학적", "체계적", "주체적", "자기주도", "공동체",
    "갈등", "입장", "인성", "품성", "태도", "집중력", "판단력", "해결력", "실행력", "관찰력", "능숙", "침착", "세심",
)
# 다른 낱말의 조각은 평가어가 아니다: "부원만으로", "뛰어넘는", "입장 순서", "형태도", "제주도" (독립 검토 A9·B3)
_STEM_SHAPES = {"원만": "(?<![가-힣])원만", "뛰어": "뛰어(?![넘다가오놀])", "입장": r"입장(?!\s?(?:순서|권|식|료)|하)", "태도": "(?<![형상생실])태도", "돋보": "돋보(?!기)", "주도": "(?<!제)주도"}
_JUDGEMENT = re.compile("|".join(_STEM_SHAPES.get(stem, stem) for stem in sorted(JUDGEMENT_STEMS, key=len, reverse=True)))
# 행특 세부 63줄이 교사의 평가를 이렇게 바꾸어 쓰라고 한다: 조용함 → 차분함 (2026-12-30 새 학생 68)
REWORDED = {"차분": re.compile(r"조용(?!한\s(?!학생|성격|편|태도|아이|모습|목소리))|말(?:은|이|수(?:가|는)?)\s?적")}
_NOT_PROOF = re.compile(r"제주도|[형상생실]태도|확인\s?내|의식주")
# 활동 낱말과 탐구 용어 (바151 r57 세특 17): 문장에 있으면 메모에 같은 뜻의 말이 있어야 한다. 평가어·숫자만 보아 "조작 변인과 통제 변인을
# 구분하여 정리하는", "실험 설계를 발표"가 지나갔다. 메모를 바꿔 쓴 말("만들었어" → 제작)은 근거 말로 받는다. 낱말 -> 메모의 근거 말
MEMO_FACT_WORDS = {
    r"설계(?:를|을|하|함|했|한|안|도)": r"설계|계획|짰|짜서|짜고|(?<![가-힣])짠\s|짜는|세워|세웠|세움|구상|고안",          # "실험 설계의 변인 통제표"는 꾸미는 말이라 두지 않는다
    r"보고서": r"보고서|리포트",
    # 근거 있는 일 뒤에 덧붙이기 쉬운 활동 (Codex 코드 리뷰: "표로 정리하고 학급 앞에서 발표함")
    r"발표(?:하|함|했|한|를)": r"발표|설명|소개|말함|말했|이야기|얘기|보여|공유|나눔", r"토론(?:하|함|했|한|을|에서)": r"토론|토의|회의|찬성|반대|의논|이야기|얘기",
    r"제안(?:하|함|했|한)": r"제안|자고|건의|의견|하자|꺼[냄냈]|되지\s?않|어때|말함|말했|볼까|[냄냈낸]",
    r"조사(?:를|을|하|함|했|한|하여)": r"조사|찾아|찾았|찾음|찾은|알아보|알아봤|알아봄|검색|뒤지|뒤져|뒤짐|뒤진",
    r"제작": r"제작|만들|만듦|만든|만드|그렸|그려|그림|그리",
    r"면담|인터뷰": r"면담|인터뷰",
    r"설문": r"설문",
    r"측정": r"측정|재고|재어|재면서|재며|재는|재서|재\s?(?:보|봤)|(?<![가-힣])잰|쟀|잼",
    r"캠페인": r"캠페인",
    r"포스터": r"포스터",
    r"동영상|영상": r"영상|비디오",
    r"모형": r"모형|모델",
    r"신문": r"신문",
    r"그래프": r"그래프",
    r"프레젠테이션|PPT": r"프레젠테이션|PPT|ppt|슬라이드|발표\s?자료",
    r"시연": r"시연|보여",
    r"실습": r"실습",
    r"멘토|멘티": r"멘토|멘티",
    r"조작\s?변인": r"조작", r"통제\s?변인": r"통제\s?변인",          # "변인 통제표"는 통제 변인을 정리했다는 근거가 아니다 (채점이 더한 내용으로 봄)
    r"종속\s?변인": r"종속", r"독립\s?변인": r"독립",
    r"가설": r"가설", r"대조군|대조\s?실험": r"대조", r"실험군": r"실험군",
    # 메모에 없는 목적·동기와 과정 (바155 r58 창체 19 r9: "알아보기 위해", "조사를 준비함", "조사표로 정리한 결과")
    r"관심을\s?(?:갖|가지|가져|두|기울)|흥미를\s?(?:갖|가지|가져|느)": r"관심|흥미|좋아|궁금|호기심",
    r"궁금(?:하|해|증)|호기심": r"궁금|호기심|알고\s?싶|왜",
    # 속마음, 기간·습관, 결과 (2026-12-22 독립 검토 A6·A7). 메모에 비슷한 말이 있으면 쓴다
    r"(?:소중|중요|필요|가치)(?:함|성)?[을를]\s?(?:알|인식|깨닫|깨달|느끼|느껴|이해)": r"소중|중요|필요|가치",
    r"(?:관심|흥미|의욕|열의|애착)[을를이가]\s?(?:보이|보임|보여|보인|많|높|드러)": r"관심|흥미|의욕|열의|애착|좋아|재미|즐|질문|물어|물었|궁금",
    r"좋아하|좋아함|즐기|즐김|즐겨|아끼는|아끼며": r"좋아|즐|아끼|재미|재밌|신나", r"싶은\s?마음": r"싶", r"책임을\s?다": r"책임|끝까지|빠짐없|빠지지",
    r"꾸준": r"꾸준|빠진\s?적\s?없|월부터|하루도|처음|이제|매주|매일|매번|매달|늘\s|항상|계속|지속|빠짐없|빠지지|마다|내내|끝까지|동안",
    r"매주|매일|매번|수업마다": r"매주|매일|매번|마다|매\s|늘\s|항상|하루도|주\s?\d", r"빠짐없이": r"빠짐없|빠지지|모두|다\s|매주|매일|마다",
    r"한\s?학기\s?동안|한\s?해\s?동안|1년\s?(?:간|동안)": r"학기|[1일]\s?년|한\s?해|내내",
    r"기여(?:하|함|한|했)": r"기여|도움|도와|도왔|돕|덕분", r"칭찬을?\s?(?:받|들)": r"칭찬", r"습득": r"습득|익히|익혔|익혀|배우|배움|배운|배웠|배워|익힘|익힌|외웠|외워",
    r"동기로|계기로": r"동기|계기",
    # 바156 r59b: 이유도 메모에 있어야 한다. "정리해서 보여 줌"의 "해서"는 차례인지 이유인지 글자로 알 수 없어 근거로 받는다
    r"때문(?:에|이|으로)?|덕분에|(?:이유|까닭)(?:로|으로|에서)|탓에|[가-힣]므로":
        r"때문|이유|까닭|원인|왜|탓|덕분|니까|길래|므로|로\s?인해|[해아어여라워려져와돼커]서[\s,]|(?:커|작아|낮아|높아|많아|적어|없어|있어|달라)[\s,]",
    r"(?:정해진|(?<!공)정한)\s(?:절차|순서|규칙|방법)": r"정해진|절차|순서|규칙|방법",          # sub 검토 6 (행특 18 r4·r7)
    # 무슨 절차인지 말하지 않은 "절차에 따라"도 따로 정한 절차가 있다는 말이다 (r68 행특 18 r1). "투표로 정하는 절차에 따라"는 메모의 투표를 가리킨다
    # "투표 절차", "투표로 정하는 회의 절차", 앞말을 받는 "이러한 절차"도 무슨 절차인지 말한 것이다. 차례나 설명서를 적은 메모도 근거다 (sub 검토 r69)
    r"(?<![가-힣]는\s)(?<![가-힣]는\s[가-힣]{2}\s)(?<!투표\s)(?<!다수결\s)(?<!이\s)(?<!그\s)(?<!이러한\s)(?<!이런\s)절차에\s?따라":
        r"절차|순서|규칙|방법|단계|차례|순으로|(?:법|서)대로|먼저|그\s?다음|수칙|설명서",
    r"(?:중요하게|소중하게|소중히|귀하게)\s?(?:여[기긴김겨]|생각)|(?<![집공대도수관])중시|중요시|우선시|가치를\s?(?:두|둔|둠)": r"중요|소중|귀하|(?<![집공대도수관])중시|우선|가치",          # 학생의 속마음 (sub 검토, 행특 18 r61 r4, r63 r8)
    r"신경(?:을)?\s?(?:쓰|써|씀)|염두에\s?(?:두|둔|둠)": r"신경|염두", r"기꺼이|진심으로": r"기꺼이|진심|먼저\s?(?:나서|하겠)",
    r"준비": r"준비|챙기|챙겨|챙겼|마련",          # "조사표를 만들어 조사를 준비함"의 준비는 메모에 없는 과정이다 (main, 바155)
    # "두 가지로 나누어 정리함", "한 줄로 정리함", "독후감으로 정리함". "기록·작성"은 근거가 아니다: 메모 맨 앞의 요청("창체 기록 써 줘")에 든다
    r"정리": r"정리|정돈|요약|간추|분류|모아|모았|묶어|나누|나눴|나눔|구분|한\s?줄|(?<![가-힣])표로|독후감|감상문|소감문|보고서|적었",
    r"분석": r"분석|따져|따지|따짐|따진|비교",
    r"검토|점검": r"검토|점검|살펴|살피|살핌|살핀|훑|따져|따지|따짐|따진|확인|검산|찾아|고쳤|고쳐",          # "검산하며 풀이를 점검함" (메모: 검산하면서 잘못된 곳을 찾아 고쳤어)
}
# 마음을 가리키는 이름씨에 "갖다·느끼다"가 붙은 말. 그 이름씨가 메모에 있어야 쓴다 (바163). "뜻을 모아"는 한 일이다
MIND = re.compile(r"(마음|의지|신념|소신|믿음|자부심|자긍심|보람|애착|애정|사명감|의식|열망|열의|의욕|즐거움|기쁨|뿌듯함)(?:을|를|이|가)?\s?(?:갖|가지|가진|가짐|가져|지니|지닌|지님|품|담아|담은|느끼|느낀|느낌|느껴|다지|다짐|드러내|드러냄|담긴)")
_ACTION = re.compile(r"(?<![가-힣])(?!필요|중요|가능|다양|적절|정확|충분|간단|유창|적합)([가-힣]{2,}?)(?:하[고며여는기]|할|한다|함)")          # "필요하고"는 행동이 아니다
_THING = re.compile(r"([가-힣]{2,}?)[을를]\s([가-힣])")          # "노래를 부를": 하다로 끝나지 않는 행동은 대상과 첫 글자로 본다
_HEARD = r"[을를]?\s?(?:듣|들은|들었|보고|읽)"          # "교사의 설명을 들은 뒤"는 학생이 설명한 것이 아니다
PURPOSE = re.compile(r"([가-힣]+?)(?:하)?기\s?위(?:해|하여|한)")
# "유지하기 위한"을 막자 "같게 두도록"으로 바꿔 지나갔다 (바156 r59b 세특 17 r7, 행특 18의 "비교할 수 있도록/있게")
PEOPLE = r"(?:(?:친구|급우|학생|조원|부원|모둠원|구성원)들?(?:이|가|을|를|에게|도)|모두가|누구나)\s"
OTHER_PURPOSES = re.compile(
    r"[가-힣]+\s수\s?있(?:도록|게끔|게(?!\s?(?:되|됨|된|됐|돼)))|[가-힣]+(?:도록|게끔)|[가-힣]+려고|(?<![가-힣])(?!우려|고려|배려|격려|어려|간추려|들려|눈여)[가-힣]*[하으우리기지보키누쓰들추]려\s"
    r"|[가-힣]+려는\s(?:뜻|목적|마음|생각|의도|취지)|[가-힣]+자는\s(?:뜻|취지)|[가-힣]+\s차원에서|[가-힣]+고\s싶어|목적(?:으로|에서)|(?<![가-힣])(?!(?:보고|사고|신고|참고|투고)자)[가-힣]+고자(?![가-힣])|[가-힣]+[을를]\s(?:목표로|위한)|[가-힣]*[하되이]기에\s(?!좋|알맞|적|쉽|충분|앞)|[가-힣]*(?!기)[가-힣]\s위(?:해|하여)"
    r"|[가-힣]+기\s(?:쉽|좋|편하)게|" + PEOPLE + r"(?:[가-힣]+\s){0,4}?[가-힣]*(?:하|보|알|느끼)게\s?(?:하|함|했|도우|도움)")
# 때나 상태를 말하는 "~도록": "밤늦도록", "쉬는 시간이 되도록", "길이가 같도록"
NOT_PURPOSE = re.compile(r"(?:시간|밤|저녁|아침|때|끝|달|날)[이가]?\s되도록|(?<![가-힣])되도록\s(?:빨리|많이|자주|오래)|[가-힣]*(?:늦|새|저물|넘|오래|깊|같)도록|(?<![가-힣])지도록")
PURPOSE_PROOF = re.compile(
    r"위해|위하여|위한|(?:쉽게|편하게)\s[가-힣]+게\s|려고|려\s?(?:함|하|했)|(?<![보사신참투])고자(?![가-힣])|목적(?![지어격])|길\s?바라|자고\s|싶어|싶다|싶었|[가-힣]도록|게끔|수\s?있게(?!\s?(?:되|됨|된|됐|돼))"
    r"|(?:하|으|오|보|말|쓰|가|주|기|리|지|치|우)라고|[하으우리기지주]려\s|(?:안|못)\s[가-힣]+게\s|(?:지\s?않|보이)게\s|보게\s(?!했|하|됐|되)|기\s?(?:쉽|좋|편하)게|" + PEOPLE + r"(?:[가-힣]+\s){0,4}?[가-힣]+게\s?(?:하|함|해|했)")
# "실험 조건을 정리한 변인 통제표"처럼 메모에 있는 문서를 꾸미는 "정리"는 그 문서가 무엇인지 옮긴 말이다
DESCRIBING = re.compile(r"정리(?:한|하는|된)\s((?:\S+\s)?\S*?(?:표|지|서|판))")
AIM_WORDS = 5          # "누구나 책을 쉽게 찾을 수 있도록"의 낱말까지 본다
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_SPACES = re.compile(r"\s+")
# 메모의 날짜는 꼴이 여러 가지고 문장의 날짜는 '2026.06.05.' 하나다. 글자가 아니라 날짜로 견준다 (2026-12-17 코드 검토)
_MEMO_DATES = (re.compile(r"(?:(\d{4})\s*년\s*)?(\d{1,2})\s*월\s*(\d{1,2})\s*일(?:\s*[~\-–]\s*(\d{1,2})\s*일)?"),
               re.compile(r"(?<!\d)(\d{4})\s*[.\-/]\s*(\d{1,2})\s*[.\-/]\s*(\d{1,2})(?!\d)"),
               re.compile(r"(?<![\d./])()(\d{1,2})/(\d{1,2})(?![\d/])"),
               re.compile(r"(?<![\d.])(\d{2})\s*\.\s*(\d{1,2})\s*\.\s*(\d{1,2})(?!\d)"),          # "26.6.5"
               re.compile(r"(?<![\d.])()(\d{1,2})\.\s*(\d{1,2})\.(?!\s*\d)"))          # "6. 5."
_DRAFT_DATE = re.compile(r"(?<!\d)(\d{4})\.(\d{2})\.(\d{2})(?!\d)")

# 메모 속 학생의 글: '나는'으로 말하거나 독후감·소감문 같은 이름표 뒤에 있고, '~다', '~요'로 끝나는 문장.
# 교사가 '~함.'으로 적은 메모는 그대로 써도 된다. '저는', '제가'는 교사가 자기를 가리키는 말이기도 해서 이름표가 있을 때만 본다
_FIRST_PERSON = re.compile(r"(?<![가-힣])(?:나는|내가|나도|나의|나를|나에게)(?![가-힣])")
_ESSAY_LABEL = re.compile(r"^[^:\n]{0,20}(?:독후감|감상문|소감문?|자기\s*평가서?|성찰문?|느낀\s*점)[^:\]\n]{0,10}[:\]]")
_SENTENCE = re.compile(r"[^.!?\n]+[.!?]?")
# 막는 것은 학생의 생각(깨달음, 느낌, 다짐)뿐이다. 읽은 책, 탐구 주제, 한 일은 학생부에 쓸 사실이라 그대로 두어야 한다.
# 처음에는 학생 글을 모두 막아, 책 제목과 탐구 주제를 바르게 쓴 문장까지 걸렸다 (2026-12-17)
_THOUGHT = re.compile(r"알았|알게|깨달|깨닫|느꼈|느끼|느껴|배웠|배우게|생각(?:했|하게|이\s*들)|고\s*싶|다짐|겠다|겠습|겠어")
# "나는"도 이름표도 없는 학생 글의 말끝. 막지 않고 판단을 묻는다
_OWN_VOICE = re.compile(r"(?:싶다|싶어졌다|싶어요|겠다|겠어요|느꼈다|느꼈어요|깨달았다|알게\s?되었다|알게\s?됐다|생각이\s?들었다|생각했다|다짐했다|배웠다)\s*[.!]?\s*$")
_DID = re.compile(r"(?:읽|보|듣|만들|쓰|하)(?:고|며|면서)\s|(?:해서|하여|해)\s|(?:은|한|든|쓴|본)\s*(?:뒤|후|다음)에?\s|[을를]\s*통해\s")
_QUOTED = re.compile(r"'[^'\n]+'|\"[^\"\n]+\"|‘[^’\n]+’|“[^”\n]+”|『[^』\n]+』|「[^」\n]+」|《[^》\n]+》|〈[^〉\n]+〉|<[^>\n]+>")
_THOUGHT_TAIL = re.compile(r"(?:(?:것|점|사실)[을이])?(?:" + _THOUGHT.pattern.replace(r"\s*", "") + ").*$")
COPIED_MIN = 12     # 띄어쓰기를 뺀 글자 수. 주제어 몇 낱말이 겹치는 것은 알리지 않는다
REWORDED_SHARE = 0.6    # 이어지지 않아도 생각 문장의 이만큼이 초안에 있으면 막지 않고 알린다


def normalize_item(value: str) -> str:
    """항목 이름을 세특·창체·행특 가운데 하나로. 모르는 이름이면 ArgumentTypeError."""
    name = ITEM_ALIASES.get(value.strip().lower(), ITEM_ALIASES.get(value.strip(), value.strip()))
    if name not in ITEMS:
        raise argparse.ArgumentTypeError(f"--item 은 세특, 창체, 행특 가운데 하나입니다: {value!r}")
    return name


def _squeeze(text: str) -> str:
    return _SPACES.sub("", unicodedata.normalize("NFC", text))


@lru_cache(maxsize=64)          # 학생마다 같은 메모를 다시 읽지 않는다 (넷째 검토 M6)
def _memo_dates(memo: str) -> frozenset[tuple[int | None, int, int]]:
    """메모의 날짜 (연도, 월, 일). 연도를 적지 않았으면 None."""
    found = set()
    for pattern in _MEMO_DATES:
        for year, month, *days in (match.groups() for match in pattern.finditer(memo)):
            year = (int(year) + 2000 if len(year) == 2 else int(year)) if year else None
            found |= {(year, int(month), int(day)) for day in days if day and 1 <= int(month) <= 12 and 1 <= int(day) <= 31}
    return frozenset(found)


def _unsupported_dates(draft: str, memo: str) -> list[str]:
    """메모에 없는 날짜. 메모에 '6월 5일'만 있으면 연도가 메모의 다른 곳에 있어야 한다 (예: 2026학년도)."""
    known, found = _memo_dates(memo), []
    for match in _DRAFT_DATE.finditer(draft):
        year, month, day = map(int, match.groups())
        if (year, month, day) not in known and not ((None, month, day) in known and year in _memo_years(memo, month)):
            found.append(match.group())
    return found


SCHOOL_YEAR_START = 3          # 학년도는 3월에 시작한다. 2026학년도의 1~2월은 2027년이다


def _memo_years(memo: str, month: int) -> set[int]:
    """메모에 적힌 해. "2026학년도"는 1~2월이면 2027년이다 (넷째 검토 M2: 연도 글자가 메모 어디에 있는지만 보았다)."""
    years = set()
    for found in re.finditer(r"(?<!\d)(\d{4})(?!\d)(\s*학년도)?", memo):
        years.add(int(found[1]) + (1 if found[2] and month < SCHOOL_YEAR_START else 0))
    return years


_COUNTS = {"첫": 1, "열한": 11, "열두": 12, "열세": 13, "열네": 14, "열다섯": 15, "스무": 20, "서른": 30, "마흔": 40, "쉰": 50, "일": 1, "삼": 3, "사": 4, "오": 5, "육": 6, "칠": 7, "팔": 8, "십": 10, "한": 1, "두": 2, "세": 3, "네": 4, "다섯": 5, "여섯": 6, "일곱": 7, "여덟": 8, "아홉": 9, "열": 10}
_COUNTED = re.compile(rf"(?<![가-힣])({'|'.join(sorted(_COUNTS, key=len, reverse=True))})\s?(?:번|차례|회|개|명|가지|시간|쪽|단계|주|달|편|권|년|장|곳|분|모둠|팀|문제)")
_GRADE = re.compile(r"\d+(?=\s?(?:학년|학기|반(?=에서|에게|의|이|은|을|과|에|까지|부터|[^가-힣]|$)))")


@lru_cache(maxsize=256)
def _memo_numbers(memo: str) -> tuple[frozenset[str], frozenset[str]]:
    """(메모의 수, 학년·학기·반의 수). "2학년 3반"은 "주 3회"의 근거가 아니고, "세 번"은 "3회"의 근거다."""
    plain = _NUMBER.findall(_GRADE.sub(" ", memo)) + [str(_COUNTS[word]) for word in _COUNTED.findall(memo)]
    return frozenset(plain) | {number.replace(",", "") for number in plain}, frozenset(_GRADE.findall(memo))


def _unsupported_numbers(draft: str, memo: str) -> list[str]:
    """숫자는 메모의 숫자 한 덩어리와 같아야 한다. "12명"의 "2", 날짜 "2026.05.12"의 "5"는 근거가 아니다 (넷째 검토 M1)."""
    numbers, grades = _memo_numbers(memo)
    draft = _DRAFT_DATE.sub(" ", draft)
    return [n for n in _GRADE.findall(draft) if n not in numbers | grades] + [n for n in _NUMBER.findall(_GRADE.sub(" ", draft)) if n not in numbers and n.replace(",", "") not in numbers]


def unsupported_words(draft: str, memo: str) -> list[str]:
    """초안의 평가어·역량어와 숫자 가운데 메모에서 찾지 못한 것 (처음 나온 순서대로 한 번씩).

    띄어쓰기는 무시하고 찾는다. 날짜(2026.06.05.)는 메모에 다른 꼴로 적혀 있어도 같은 날이면 된다."""
    memo = unicodedata.normalize("NFC", memo)
    memo_plain = _squeeze(_NOT_PROOF.sub(" ", memo))
    told = memo if has_result(memo) else split_criterion(memo)[1]          # 평가 기준에만 있는 말은 한 일의 근거가 아니다
    draft = unicodedata.normalize("NFC", draft)
    found = [m.group() for m in _JUDGEMENT.finditer(draft) if m.group() not in memo_plain and not (m.group() in REWORDED and REWORDED[m.group()].search(memo))]
    found += [m.group() for word, proof in MEMO_FACT_WORDS.items() for m in [re.search(word, _described_removed(draft, memo) if word == "정리" else draft)]
              if m and not re.search(proof, told) and not re.search(word, told)]          # 메모에 없는 활동·탐구 용어 (바151), 과정 낱말 (바155)
    found += [m.group() for m in MIND.finditer(_QUOTED.sub(" ", draft)) if m.group(1) not in _NOT_PROOF.sub(" ", memo)]
    found += _criterion_as_deed(draft, memo)
    found += _unsupported_purposes(draft, memo)
    found += _unsupported_dates(draft, unicodedata.normalize("NFC", memo))
    found += _unsupported_numbers(draft, memo)
    return list(dict.fromkeys(found))


def _was_done(action: str, deeds: str) -> bool:
    proofs = [proof for word, proof in MEMO_FACT_WORDS.items() if re.match(word, f"{action}하")]          # "재면서"는 측정한 것이다
    return action in deeds or any(re.search(proof, deeds) for proof in proofs)


@lru_cache(maxsize=256)          # 학생마다 같은 메모를 다시 읽지 않는다
def _criterion_only(memo: str) -> tuple[tuple[str, ...], tuple[tuple[str, str], ...]]:
    """평가 기준에만 있고 학생이 했다는 말은 없는 (행동들, (대상, 행동의 첫 글자)들). 교사가 평가 결과를 주었으면 없다."""
    if has_result(memo):
        return (), ()
    parts, deeds = split_criterion(memo)
    deeds = re.sub(r"[가-힣]{2,}" + _HEARD, " ", deeds)
    actions = {action for part in parts for action in _ACTION.findall(part) if not _was_done(action, deeds)}
    things = {(thing, verb) for part in parts for thing, verb in _THING.findall(_ACTION.sub(" ", part))
              if not (thing in deeds and re.search(rf"(?<![가-힣]){verb}", deeds))}
    return tuple(sorted(actions)), tuple(sorted(things))


def _criterion_as_deed(draft: str, memo: str) -> list[str]:
    """평가 기준에만 있는 행동("원리를 설명하고", "설명과 검산 과제")을 학생이 한 일이나 활동 이름처럼 옮긴 말 (바164, r63 세특 1 r2)."""
    actions, things = _criterion_only(memo)
    found = [action for action in actions if re.search(rf"{action}(?:[을를]\s?)?(?:하|할|한|함|해|했)|{action}(?:[과와,]\s?[가-힣]+)?\s(?:과제|활동|문제)", draft)]
    found += [match.group() for thing, verb in things for match in [re.search(rf"{thing}[을를]\s{verb}[가-힣]*", draft)] if match]
    return [f"{one}(평가 기준에만 있고 학생이 했다는 말은 없음)" for one in found]


def _described_removed(draft: str, memo: str) -> str:
    return DESCRIBING.sub(lambda m: " " if _SPACES.sub("", m.group(1)) in _SPACES.sub("", memo) else m.group(), draft)


@lru_cache(maxsize=256)
def _told_aims(memo: str) -> tuple[str, ...]:
    """메모에서 목적을 적은 문장. 책 제목의 "위한", "밤늦도록"은 목적이 아니다."""
    lines = re.split(r"[.!?\n]", NOT_PURPOSE.sub(" ", _QUOTED.sub(" ", memo)))          # 목적의 말까지만: "안전을 위해 장갑을 끼고 결과를 적음"의 결과는 목적이 아니다
    return tuple(one[:last.end()] for one in lines for last in [*PURPOSE_PROOF.finditer(one)][-1:])


def _is_letting(word: str, memo: str) -> bool:
    """메모의 "가져가게 함"을 옮긴 "가져가도록". "~게 하다"와 "~도록 하다"는 같은 말이라 새로 지어낸 목적이 아니다."""
    verb = re.fullmatch(r"([가-힣]{2,})도록", word)
    return bool(verb and re.search(rf"(?<![가-힣]){verb[1]}게\s?(?:함|하[고며여였는]|한|해|했)", memo))


def _unsupported_purposes(draft: str, memo: str) -> list[str]:
    """메모에 없는 목적 ("식물을 알아보기 위해"). 목적의 낱말이 메모에 있으면("조사하기 위한 조사표", "변인을 통제하기 위한 변인 통제표")
    메모를 옮긴 말이다 (바155 r58 창체 19 r9). 다른 말꼴("~도록", "~할 수 있게", "~려고")은 메모에 같은 일의 목적이 있을 때만 쓴다 (바156, 독립 검토 A4)."""
    aims, plain = _told_aims(memo), NOT_PURPOSE.sub(" ", _QUOTED.sub(" ", draft))
    others = [(m.group().strip(), m.end()) for m in OTHER_PURPOSES.finditer(plain)
              if not (m.group().endswith("위한") and re.split(r"[을를]\s", m.group())[0] in memo)]          # 메모의 "장애인 안내 지도"를 옮긴 "장애인을 위한"
    others += [(m.group(), m.end()) for m in PURPOSE.finditer(plain) if not (len(m.group(1)) > 1 and m.group(1) in memo)]
    return [word for word, end in others if word not in memo and not _is_letting(word, memo) and not same_aim(" ".join(re.split(r"[.!?]", plain[:end])[-1].split()[-AIM_WORDS:]), aims)]


def student_thoughts(memo: str, unsure: bool = False) -> list[str]:
    """메모에서 학생의 생각을 적은 부분. unsure면 "나는"도 이름표도 없지만 말끝이 학생의 말로 보이는 것만 (교사가 적은 말일 수 있다). '책을 읽고', '조사하면서'처럼 한 일을 적은 앞부분은 뺀다."""
    found = []
    for line in unicodedata.normalize("NFC", memo).splitlines():
        label = _ESSAY_LABEL.match(line)
        for sentence in _SENTENCE.findall(line[label.end():] if label else line):
            thought = _THOUGHT.search(sentence)
            sure = bool(label or _FIRST_PERSON.search(sentence))
            if not thought or not sentence.rstrip(" .!?").endswith(("다", "요")) or sure == unsure or unsure and not _OWN_VOICE.search(sentence):
                continue
            did = [match.end() for match in _DID.finditer(sentence, 0, thought.start())]
            found.append(sentence[did[-1] if did else 0:])
    return found


def copied_student_text(draft: str, memo: str) -> dict[str, list[str]]:
    """학생의 생각을 옮긴 초안의 부분. blocked: COPIED_MIN자 이상 이어서 같다. noticed: 낱말만 조금 바꾼 듯하다.

    띄어쓰기와 따옴표 안의 제목은 빼고 견주며, 찾은 말은 초안의 모양대로 돌려준다."""
    draft = unicodedata.normalize("NFC", draft)
    hidden = _QUOTED.sub(lambda match: "\0" * len(match.group()), draft)
    places = [index for index, char in enumerate(hidden) if not char.isspace()]
    plain = "".join(hidden[index] for index in places)
    found = {"blocked": [], "noticed": []}
    unsure = student_thoughts(memo, unsure=True)
    for thought in [*student_thoughts(memo), *unsure]:
        is_sure = thought not in unsure
        thought = _squeeze(_QUOTED.sub("\1", thought))
        same = SequenceMatcher(None, plain, thought, autojunk=False).find_longest_match()
        core = _THOUGHT_TAIL.sub("", re.sub(r"^(?:그래서)?(?:나는|나도|내가|저는|저도|제가)", "", thought))
        blocks = SequenceMatcher(None, plain, core, autojunk=False).get_matching_blocks()
        shared = sum(block.size for block in blocks if block.size > 1)
        if same.size >= COPIED_MIN and is_sure:
            found["blocked"].append(draft[places[same.a]:places[same.a + same.size - 1] + 1])
        elif same.size >= COPIED_MIN or shared >= max(COPIED_MIN, REWORDED_SHARE * len(core)):
            found["noticed"].append(core)
    return {key: list(dict.fromkeys(words)) for key, words in found.items()}


def check_entry(text: str, memo: str | None, limit: int | None, limit_bytes: int | None, label: str = "") -> dict:
    """학생 한 명의 초안 점검 결과: bytes(neis_bytes.check), lint(record_lint.lint), unsupported(메모에 없는 말),
    copied(학생의 생각을 옮긴 말). label("학생A, 국어 세특")을 주면 그 학생의 메모와 공통 메모하고만 견준다."""
    memo = memo_of(memo, label) if memo is not None else None
    result = {"bytes": check(text, limit, limit_bytes), "lint": lint(text),
              "unsupported": unsupported_words(text, memo) if memo is not None else None,
              "copied": copied_student_text(text, memo) if memo is not None else {"blocked": [], "noticed": []}}
    result["ok"] = (result["bytes"]["ok"] is not False and not result["lint"] and not result["unsupported"]
                    and not result["copied"]["blocked"])
    return result


def _entry_lines(index: int, result: dict) -> list[str]:
    lines = [format_bytes(index, result["bytes"])]
    lint_report = format_report([result["lint"]]).splitlines()
    lines.append("  문장 점검: " + lint_report[0].split("] ", 1)[1])
    lines += ["  " + line for line in lint_report[1:]]
    if result["unsupported"] is None:
        lines.append("  메모 대조: 건너뜀 (--no-memo)")
    elif result["unsupported"]:
        words = ", ".join(f"'{word}'" for word in result["unsupported"])
        lines.append(f"  메모 대조: 메모에 없는 말 {words}. 메모에 근거 문장이 없으면 빼거나 메모에 있는 사실로 바꿔 주세요. "
                     "목적이나 이유는 다른 말꼴(~도록, ~위해, ~려고)로 바꾸지 말고 뺍니다. 속마음(중시, 보람, 관심)은 본 행동만 남깁니다. "
                     "평가 기준은 학생이 한 일이 아니니 활동 이름만 쓰고, 그 행동을 보았는지는 확인 필요에서 묻습니다.")
    else:
        lines.append("  메모 대조: 통과")
    if result["copied"]["blocked"]:
        words = ", ".join(f"'{word}'" for word in result["copied"]["blocked"])
        lines.append(f"  학생 글 대조: 학생의 생각을 그대로 옮긴 말 {words}. 어미만 바꾼 것도 옮긴 것입니다. 글의 주제를 몇 낱말로 줄여 "
                     "쓰거나 그 문장을 빼 주세요. 책 제목, 탐구 주제, 학생이 한 일은 바꾸지 않습니다.")
    for thought in result["copied"]["noticed"]:
        lines.append(f"  학생 글 대조(알림): 학생의 생각 '{thought}'와 비슷한 말이 있습니다. 낱말만 바꿔 옮긴 것이면 주제만 남기고, "
                     "학생이 한 일이면 그대로 두세요.")
    return lines


def format_result(item: str, results: list[dict], memo_given: bool) -> str:
    lines = [f"== 학생부 초안 점검 ({item}) =="]
    for index, result in enumerate(results, start=1):
        lines += _entry_lines(index, result)
    failed = sum(not result["ok"] for result in results)
    if failed:
        lines.append(f"RESULT: FIX ({failed}/{len(results)}) 고칠 곳이 있습니다. 고친 뒤 이 명령을 다시 돌리고, "
                     "통과한 글만 교사에게 냅니다. 글자 수와 바이트는 직접 세지 말고 이 출력을 씁니다.")
    else:
        lines.append(f"RESULT: PASS ({len(results)}/{len(results)}) 통과")
    if not memo_given:
        lines.append("※ 메모 대조를 건너뛰었습니다. 새로 쓴 초안이면 --memo 메모.txt 로 다시 돌리세요.")
    lines.append(NEXT)
    return "\n".join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="학생부 초안 한 번에 점검 (바이트, 문장 점검, 메모 대조)")
    parser.add_argument("file", help="초안 텍스트 파일")
    parser.add_argument("--item", required=True, type=normalize_item, help="세특, 창체, 행특")
    memo = parser.add_mutually_exclusive_group(required=True)
    memo.add_argument("--memo", help="교사가 준 메모·근거 자료를 저장한 텍스트 파일")
    memo.add_argument("--no-memo", action="store_true", help="교사가 쓴 문장 점검만 할 때 (메모 대조를 건너뜀)")
    limits = parser.add_mutually_exclusive_group()
    limits.add_argument("--limit", type=_positive_int, help="글자 수 한도 (기본: 세특·창체 500, 행특 300)")
    limits.add_argument("--limit-bytes", type=_positive_int, help="바이트 한도 (NEIS 화면 값을 그대로 쓸 때)")
    limits.add_argument("--no-limit", action="store_true", help="초등학교처럼 글자 수 제한이 없을 때")
    parser.add_argument("--split", action="store_true", help="'---' 줄로 여러 학생의 글 구분")
    return parser


def main(argv: list[str] | None = None) -> int:
    """명령줄 진입점. 종료 코드: 0 통과, 1 고칠 곳 있음, 2 읽기 실패·기록 없음."""
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = _parser().parse_args(argv)
    try:
        text = read_text(args.file)
        memo = read_text(args.memo) if args.memo else None
    except (OSError, UnicodeDecodeError) as error:
        sys.stdout.write(f"RESULT: ERROR 파일을 읽을 수 없음: {error}\n")
        return 2
    if memo is not None and not memo.strip():
        sys.stdout.write("RESULT: ERROR 메모 파일이 비어 있음. 교사가 준 메모를 그대로 저장해 주세요.\n")
        return 2
    entries = split_entries(text) if args.split else ([text.strip()] if text.strip() else [])
    if not entries:
        sys.stdout.write("RESULT: ERROR 확인할 기록이 없음\n")
        return 2
    limit = None if args.no_limit or args.limit_bytes else (args.limit or ITEMS[args.item])
    results = [check_entry(entry, memo, limit, args.limit_bytes) for entry in entries]
    sys.stdout.write(format_result(args.item, results, memo is not None) + "\n")
    return 0 if all(result["ok"] for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
