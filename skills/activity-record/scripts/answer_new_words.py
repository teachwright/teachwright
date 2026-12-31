"""메모와 초안에 없는 낱말, 수, 때를 찾는다 (answer_revise.py, answer_reading_word.py가 부름). 표준 라이브러리만 쓴다.

교사의 말에 섞인 새 사실은 두 갈래다. 사람, 한 일, 때, 횟수, 결과는 글자로 가릴 수 있어 막는다.
그 밖의 새 낱말은 글자로 가릴 수 없다. 쓴 쪽이 메모의 어느 구절을 바꿔 쓴 것인지 대고, 대지 못한 말만 교사에게 보인다 (answer_reading_word.py)."""
from __future__ import annotations

import re

from answer_memo_lines import COMMON, TAIL, WORD, _stem, _stems
from answer_revise_facts import counts, sound
from record_check import _was_done

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
TEACHER_SELF = re.compile(r"(?<![가-힣])(?:내가|제가|나는|저는|교사)")
# 문장을 잇는 말. 사실이 아니다
JOINING = re.compile(r"(?:과정|통해|통하|바탕|이를|이에|이후|경우|대해|대한|대하|관련|위해|위한|따라|따른|면서|동안|가운데|이어|이때|각각|또한|방식|방법|내용|사용|활용|작성|진행|수행|제시|부분|점|뒤|후|전|중|때|곳|수|것|하여|하였|때문)[가-힣]{0,4}")
VERB_END = re.compile(r"[가-힣](?:함|하|한|해|할|했|됨|되|된|돼|임|인|음|은|을|워|운|움|어|아|여|려|린|림|며|고|는|기|게|낸|냄|내|져|진|짐)")
# 활용하며 받침이 바뀌는 동사: 묻는/물으며, 듣고/들은, 돕고/도우며
TURNED = {"물으": "묻", "물어": "묻", "물은": "묻", "들으": "듣", "들어": "듣", "들은": "듣", "도와": "돕", "도우": "돕", "도운": "돕", "도움": "돕"}

# ── 교사의 말에 섞인 새 사실 ──
PEERS = r"친구|급우|짝|모둠|부원|학급|다른\s?학생|반\s?아이|후배|선배|아이들|다들|(?<![가-힣])애(?=들|[가를한와])"
PEOPLE = {"친구": PEERS, "급우": PEERS, "모둠원": PEERS, "부원": PEERS, "학급원": PEERS, "후배": "후배", "선배": "선배", "동생": "동생|후배", "선생님": "선생|교사", "부모님": "부모", "어르신": "어르신", "주민": "주민", "학부모": "학부모"}
# 남에게 해 준 일. "약도를 건넴"은 도운 것이다. 받은 일, 교사에게 낸 것은 아니다
_GAVE = (r"(?:건네|건넴|건넨|건넸)(?!받)|(?:나눠|나누어|빌려|알려|들어|챙겨|찾아|가르쳐|잡아|일으켜|치워|옮겨|말해|그려|적어|데려다|닦아|주워|고쳐|모아|읽어|풀어|들려|보여|씌워|채워|만들어|맡아|받쳐|[가-힣]해|[세개내매떼펴켜쳐겨려춰워와])\s?(?:줌|주며|주고|주어|준|줬|주었)|"
         r"대신\s(?:[가-힣]+\s){0,3}(?:함|해|들|맡|치|옮|적|나르)|부축|거들|거듦")
_TO_TEACHER = re.compile(r"(?:선생님|교사|담임)(?:께|에게|한테)")
# 한 일의 이름 → 그 이름으로 불러도 되는 일. 돕는 말은 근거로 댄 구절에서만 찾는다
DEEDS = {r"돕|도와|도우|도움": rf"돕|도와|도우|도움|{_GAVE}", r"가르[치쳐친칠침]": r"가르[치쳐친칠침]|(?:알려|설명해|풀어)\s?(?:줌|주|준|줬)", r"안내하": r"안내|알려|약도|데려다|가리켜",
         r"설명하": r"설명|알려\s?(?:줌|주)|말해\s?(?:줌|주)|풀어\s?(?:줌|주|보)", r"설득하": r"설득", r"이끌|이끄": r"이끌|이끄|이끎|사회를\s?(?:맡|보|봄)|진행(?:함|하|을\s?맡)|회의를\s?(?:열|엶)|역할을\s?(?:나누|나눔|정)"}
HELP = next(iter(DEEDS))
# 읽어 낸 말의 꼴이 아닌 "연주하고", "낭송하여"는 따로 한 일이다
JOINED_DEED = re.compile(r"(?<![가-힣])([가-힣]{2})하(?:고|여|며)(?=\s)")
_WHEN = re.compile(r"(?<![가-힣])(?:점심시간|쉬는\s?시간|아침|저녁|방과\s?후|주말|방학|[월화수목금토일]요일|\d{1,2}월|학기\s?초|학기\s?말|체육대회|축제|수학여행|소풍|체험\s?학습|수련회|운동회|합창제|발표회|전시회|박람회)")
_RESULT = re.compile(r"호응|성공|채택|호평|칭찬(?:을|받)|인정(?:을)?\s?받|박수|향상(?!하려|시키려)|높아[졌진져짐]|늘어[났난남]|줄어[든들]|좋아[졌진짐]|나아[졌진짐]|해결(?:함|했|한|해\s?(?:냄|낸|내))|이끌어\s?[내낸냄]|완성(?:함|했|한|해)|변화시[키킨킴]")
_OFTEN = ("번", "회", "차례", "일", "주", "달", "개월", "학기", "년", "시간", "분", "명", "권", "장", "쪽")
# 어떻게 했는지, 어떤 사람인지를 읽어 낸 말. 사람, 물건, 곳, 자료처럼 새 사실이 될 수 있는 이름은 넣지 않는다 ("이웃의 의견을 모아", "안전 도구를 점검함")
_READING = re.compile(r"""(?:태도|자세|마음|모습|면모|면이|면을|안목|감각|시선|관점|생각|판단|이해|탐구|사고력|관찰|집중|분석|추론|추리|해석|비교|견주|견줘|견준|견줄|견줌|가지를|가지로|따지|따져|따진|살피|살펴|살핌|살핀|헤아|챙기|챙겨|챙김|챙긴|꼼꼼|세심|섬세|신중|
차분|침착|성실|책임|배려|존중|공감|협력|협동|협업|주도|적극|능동|자율|꾸준|끈기|끈질|인내|창의|독창|논리|비판|합리|체계|구체|정확|정밀|치밀|면밀|유연|균형|객관|근거|기준|맥락|흐름|관계|관련|연결|이어|넓은|깊이|깊게|찾아|가려|가리|구별|구분|
분명|뚜렷|또렷|명확|능력|역량|솜씨|특성|돋보|드러|엿보|인상|보이|보여|보임|나타|갖추|갖춘|지닌|지니|발휘|원인|까닭|이유|차이|공통|방법|과정|의미|가치|의문|궁금|호기심|관심|흥미|처지|필요|불편|어려움|다른|모두|함께|공동|맡은|맡아|놓치|놓친|지나치|지나쳐|지나친|
서두르|서둘|성급|단정|되짚|돌아보|스스로|먼저|미리|앞서|한발|여러|다양|각각|서로|범위|한계|가능|일관|겸손|솔직|정직|진솔|진지|열정|열의|의지|용기|노력|몰입|친절|다정|따뜻|온화|밝은|차근|담담|묵묵|든든|알아차|알아채|눈여겨|귀담|귀기울|귀를|주의|유심|
사소|빈틈|빠짐|바탕|토대|하나|한층|뜻을|뜻이|힘이|힘을|눈으로|눈높이|측면|주어진|당연|그대로|그치지|머물|멈추|소중|아끼|관객의|독자의|청중의|듣는|보는|않|달라|다르|쉬운|쉽게|넉넉|사람|모르는|나란|어긋|즐거|즐기|즐겨|돌보|돌봄|공정|공평|고민|고려|가늠|짐작|파악|간결|명료|풍부|솔선|양보|경청|격려|이타|애정)""".replace("\n", ""))
# 여러 행동을 한마디로 묶는 동사. 맺음에 오면 새로 한 일이 아니다
_WRAPPING = re.compile(r"(?:정리|정돈|안내|준비|조정|조절|대조|마무리|보완|완성|실천|해결|관리)함$|(?:고침|맞춤|건넴|나눔|보탬|바로잡음|갖춤|이끎|짚음|밝힘|정함|다룸|옮김|바꿈)$")
_WRAPS = ("정리", "정돈", "수정", "보완", "관리", "준비", "완성")          # 메모의 말을 바꿔 쓴 것일 수 있어 막지 않고 구절을 대게 한다
# 생각한 일이 없으면 읽어 낼 수 없는 능력과, 생각한 일이 드러난 근거
_ABILITY = re.compile(r"논리|추론|추리|비판|창의|독창|통찰|(?:분석|탐구|사고)력")
_THOUGHT = re.compile(r"묻|물[음어었]|왜|질문|비교|견[주줌줘준]|까닭|이유|때문|니까|따[지져짐진]|계산|예상|확인|찾|고[치쳐침친]|바[꾸꿔꿈꾼]|설명|제안|주장|근거|기준|분류|나[누눔눠눈]|구[하해함한]|풀|알아|살[피펴핌핀]|관찰|실험|조사|생각|판단|정[하해함한]|골라|고[르른름]")
# 누구에게, 어디서, 언제마다인지는 바꿔 쓴 말로 받지 않는다
_WHERE = re.compile(r"(?:에게|한테|께|에서|마다)(?:도|는|만)?$")
_OBJECT = re.compile(r"(?<![가-힣])([가-힣])(?:을|를|이|가|의)(?=\s)")
_PLAIN_ONE = "그이저제내네일힘말눈뜻틀점곳것몫때수면앞뒤끝손귀길값답글책짝남나"
_MODIFIES = ("신중", "차분", "성실", "꼼꼼", "침착", "섬세", "다정", "친절", "세심", "정확", "유연", "진지", "솔직", "겸손", "공정", "담담", "든든", "뚜렷", "분명", "간결", "치밀", "면밀", "따뜻", "활발", "명확", "세밀", "정직", "묵묵", "의젓", "온화")
_THINKS = ("확인", "고려", "이해", "존중", "배려", "비교", "생각", "관찰", "구별", "구분", "고민", "판단", "이어", "함께", "통제", "공감", "파악", "예상", "분석", "검토", "점검", "추론", "해석", "탐색", "의심", "고심", "가늠", "짐작", "인식", "주목", "집중", "몰입", "노력", "협력", "조율", "연결", "적용", "활용", "종합", "추리", "성찰", "경청", "포착", "중시", "인정", "수용")


_ANY_OBJECT = re.compile(r"도움|부분|내용|방법|순서|길|것|곳|점|이해|연습|공부|활동|준비|일|모둠|회의|친구|짝|후배|선배|사람|부원|조원|급우")


def _new_object(deed: str, phrase: str, evidence: str) -> list[str]:
    """"연필 깎는 방법을 알려 줌"을 "원리를 가르치는"으로 옮긴 것처럼, 같은 일이라도 대상이 바뀐 것."""
    if re.search(deed, evidence):
        return []
    found = re.finditer(rf"([가-힣]+)[을를]\s(?:[가-힣]+\s)?(?:{deed})", phrase)
    return [match[1] for match in found if not _ANY_OBJECT.match(match[1]) and match[1][:2] not in evidence]


def _is_same_deed(deed: str, known: str, proofs: str, evidence: str) -> bool:
    """근거에 다른 이름으로 적힌 같은 일인가."""
    if deed == HELP:
        return bool(re.search(known, proofs)) and not _TO_TEACHER.search(proofs)
    return bool(re.search(known, evidence))


def renamed_deeds(phrase: str, proofs: str, evidence: str) -> list[str]:
    """메모에 그 이름으로 적히지 않은 한 일. 메모의 일을 다른 이름으로 부른 것일 수 있어, 구절을 대면 되묻고 대지 않으면 막는다."""
    spots = [seen.start() for deed, known in DEEDS.items() if (seen := re.search(deed, phrase)) and not re.search(deed, evidence) and not _is_same_deed(deed, known, proofs, evidence)]
    spots += [phrase.index(f"{word}하") for word in ("발표", "제작", "조사") if f"{word}하" in phrase and not _was_done(word, evidence)]
    spots += [match.start() for match in JOINED_DEED.finditer(phrase) if match[1] not in (*_THINKS, *_MODIFIES, *_WRAPS) and not re.fullmatch("|".join(DEEDS), match[1] + "하") and match[1] not in evidence and not _was_done(match[1], evidence)]
    words = [found[0] for spot in sorted(set(spots)) for found in re.finditer(r"[가-힣]+", phrase) if found.start() <= spot < found.end()]
    return list(dict.fromkeys(words))


def new_facts(phrase: str, proofs: str, evidence: str) -> list[str]:
    """교사의 말에 든, 메모나 초안에 없는 것이 분명한 사람, 한 일, 때, 횟수, 결과."""
    close = re.sub(r"\s", "", evidence)
    found = [name for name, known in PEOPLE.items() if re.search(rf"(?<![가-힣]){name}", phrase) and not re.search(known, evidence)]
    renamed = renamed_deeds(phrase, proofs, evidence)
    for deed in DEEDS:          # "어려움을 살펴 도움을 줌"의 어려움은 가르친 내용이 아니다
        found += _new_object(deed, phrase, evidence) if deed != HELP and re.search(deed, phrase) and not any(re.search(deed, word) for word in renamed) else []
    found += renamed
    found += [match[0] for pattern in (_WHEN, _RESULT) for match in pattern.finditer(phrase) if re.sub(r"\s", "", match[0])[:3] not in close]
    known = {(count.number, count.unit) for count in counts(evidence)}
    found += [phrase[count.start:count.end] for count in counts(phrase) if count.unit in _OFTEN and str(count.number) != "1" and (count.number, count.unit) not in known]
    return list(dict.fromkeys(found))


def unsure_words(phrase: str, evidence: str) -> list[str]:
    """읽어 낸 말인지 새 사실인지 글자로 가릴 수 없는 새 낱말. 교사에게 보인다."""
    gave = ["나누", "나눔", "나눠"] if re.search(_GAVE, evidence) else []          # "요령을 정리해 주고"는 나눈 것이다
    named = "|".join([*gave, *(deed for deed in DEEDS if re.search(deed, phrase)), *PEOPLE])          # 다른 이름으로 받은 일("약도를 건넴"을 도움으로)은 다시 묻지 않는다
    found = [word for word in new_words(phrase, evidence) if not _READING.match(word) and not re.match(named, word)]
    last = phrase.split()[-1].strip(" .") if phrase.split() else ""
    found = [word for word in found if not (word == last and _WRAPPING.search(word))]
    found = [word for word in found if not re.fullmatch(r"[가-힣]+(?<!까)지(?:는|도|만)?", word)]          # "채우지 않는"은 하지 않은 일이다
    return list(dict.fromkeys([*found, *(match[0] for match in _OBJECT.finditer(phrase) if match[1] not in _PLAIN_ONE and match[1] not in evidence)]))


_TAUGHT = re.compile(r"((?:[가-힣]+\s)?[가-힣]+[을를])\s(?:[가-힣]+\s)?(?:가르|알려|안내)")


def must_be_asked(word: str, phrase: str) -> bool:
    """메모의 구절을 댔어도 교사가 볼 말: 사람, 곳, 때, 남에게 가르친 내용("매듭"을 가르쳤는데 "안전 규칙"이라고 쓴 것)."""
    return bool(_WHERE.search(word)) or any(word in found[1].split() for found in _TAUGHT.finditer(phrase))


def lacks_thought(phrase: str, proofs: str) -> bool:
    """컵을 닦은 일로 추론력을 말한 것처럼, 근거에 생각한 일이 없는데 능력을 읽어 냈는가."""
    return bool(_ABILITY.search(phrase)) and not _THOUGHT.search(proofs) and not _ABILITY.search(proofs)


def new_words(sentence: str, evidence: str) -> list[str]:
    """초안과 메모에 없는 뜻 있는 낱말."""
    known, close = _stems(evidence), re.sub(r"\s", "", evidence)
    heads, sounds = {stem[0] for stem in known}, {sound(word) for word in WORD.findall(evidence)}
    found = []
    for word in WORD.findall(sentence):
        bare = TAIL.sub("", word)
        if len(bare) < 2 or COMMON.fullmatch(word) or JOINING.fullmatch(word) or _stem(word) in known or bare[:3] in close or sound(bare) in sounds:
            continue
        if TURNED.get(bare[:2], "?") in heads or VERB_END.fullmatch(bare[:2]) and bare[0] in heads:          # "늘리자고"를 "늘려"로 바꾼 것은 같은 말이다
            continue
        if _was_done(bare[:2], evidence) or bare.startswith(("교사", "선생", "권유", "권한", "안내")) and TEACHER_SELF.search(evidence):
            continue
        found.append(word)
    return list(dict.fromkeys(found))


def changed_counts(text: str, evidence: str) -> list[str]:
    """초안과 메모에 없는 수. "두 번"을 "세 번"으로 바꾼 것. "2번"은 "두 번"이다."""
    known = {(count.number, count.unit) for count in counts(evidence)}
    numbers, units = {number for number, _ in known} | set(NUMBER.findall(evidence)), {unit for _, unit in known}
    return [text[count.start:count.end] for count in counts(text)          # 세는 말이 초안에 있으면 그 말에 붙은 수라야 한다
            if (count.number, count.unit) not in known and (count.unit in units or count.number not in numbers)]
