"""문장 점검(record_lint.py)이 쓰는 앞뒤 살피기: 다른 학생을 짐작하게 하는 말인가, 달라진 것이 실험 값이나 자료인가. 표준 라이브러리만 쓴다.

막는 것은 누구인지 좁혀지는 몸, 건강, 이력, 형편, 성격, 성취의 말이 다른 학생에게 붙은 것이다. "친구들", "모둠원", "질문한 친구"는 둔다."""
from __future__ import annotations

import re

NEAR = 200          # 마침표 없이 긴 글에서도 앞뒤 이만큼만 본다
PERSON = r"(?:(?:다른\s|옆\s?반\s|같은\s?반\s|반\s)?(?:친구|급우|학우|학생|아이|애|짝꿍|짝|모둠원|조원|팀원|부원|후배|선배|동급생))"
_BODY = (r"(?:키|몸집|체구|덩치)(?:가|이|도)?\s(?:[가-힣]+\s)?(?:작은|큰|왜소한)|왜소한|통통한|뚱뚱한|마른|안경(?:을)?\s?(?:쓴|낀)|휠체어(?:를)?\s?(?:탄|타는)|목발(?:을)?\s?(?:짚은|짚는)|(?:보청기|안대|보행기|보호대)(?:를)?\s?(?:낀|한|쓴|쓰는|끼는|차는|하고\s다니는)|(?:깁스|붕대|보조기|교정기)(?:를|을)?\s?(?:한|하는|감은|찬|푼|풀은)|"
         r"(?:눈|귀|다리|팔|몸|손|발|발목|손목|허리|거동|시력)(?:이|가|을|를)?\s(?:[가-힣]+\s)?(?:불편한|다친|좋은|나쁜|들리는|아픈|약한|부러진|삔)|장애(?:가|를)?\s?(?:있는|가진)|다친|아픈|아팠던|알레르기가?\s?있는|입원한|건강이\s[가-힣\s]{0,6}(?:나쁜|좋은|약한)")
_PAST = (r"전학\s?(?:온|간|올|갈)|(?:외국|해외|시골|지방|북한|다른\s?(?:나라|학교|지역|도시)|(?:베트남|중국|일본|필리핀|몽골|러시아|미국|태국|캄보디아|우즈베키스탄|네팔|인도|인도네시아|캐나다|호주|독일|프랑스|영국|대만|미얀마|방글라데시|파키스탄|스리랑카|카자흐스탄|우크라이나))에서\s(?:[가-힣]+\s)?(?:온|돌아온)|[가-힣]{2,}에서\s(?:[가-힣]+\s)?(?:살다\s?온|이사\s?온|자란)|다문화\s?(?:가정의?)?|탈북|한부모\s?(?:가정의?)?|형편이\s[가-힣\s]{0,6}(?:어려운|힘든)|"
         r"(?:한국말|한국어|우리말|말)(?:이|가|을|를)?\s?(?:[가-힣]+\s)?(?:서툰|서투른|낯선|느린|어눌한|못하는)|부모님이\s[가-힣\s]{1,10}(?:신|한|온|안)")
_NATURE = (r"(?:성적|점수|실력|기초|이해력|학력)(?:이|가)?\s?(?:낮은|높은|나쁜|부족한|떨어지는|약한)|느린|서툰|서투른|부족한|뒤처진|뒤처지는|조용한|소극적인|내성적인|소심한|산만한|말수(?:가)?\s?(?:적은|없는)|말이\s?(?:없는|적은)|수줍은|"
           r"외톨이인?|따돌림(?:을)?\s?(?:받|당하)(?:는|던|은|한)|겉도는|[가-힣]+곤\s하(?:는|던)|소외된|소외되는|혼자(?:서)?\s(?:[가-힣]+\s)?(?:있는|있던|지내는|지내던|먹는|먹던|남은|앉은|앉아\s있는|앉아\s있던|노는)|어울리지\s?못하는|힘들어하는|적응하지\s?못하는|자주\s(?:늦는|빠지는|결석하는)|유일한|유일하게\s[^,.]{1,30}[은는던한]|수술(?:을)?\s[^,.]{1,20}[은는던한]|(?:귀|눈)(?:가|이)\s(?:[가-힣]+\s)?(?:들리지|보이지)\s않는|만점을\s받은|\d+점을\s받은|말을\s(?:거의\s|잘\s)?(?:하지\s않는|안\s하는|못\s하는)|지원(?:을\s)?받는|결석한|결석이\s?잦은")
_TRAIT = rf"(?<![가-힣])(?:{_BODY}|{_PAST}|{_NATURE})"
_TAIL = r"(?:들)?(?=[이가은는을를의도과와]?(?![가-힣])|에게|한테|께|까지|부터|처럼|이랑|랑)"
PEER_TRAIT = re.compile(rf"{_TRAIT}\s(?:[0-9]학년\s|우리\s?반\s)?{PERSON}{_TAIL}|"
                        rf"(?<![가-힣]){PERSON}(?:들)?(?:이|가|은|는|의)\s(?:[가-힣]+\s)?(?:키가\s(?:작[아은]|커|큰)|(?:다리|팔|손|발|발목|손목|허리)(?:를|을|이|가)\s(?:다[쳐친치]|불편|부러|아[파프])|몸이\s(?:불편|아[파프]|안\s좋)|전학\s?(?:와|왔|온)|한국[말어](?:이|가|를)?\s(?:서[툴투]|못|잘\s?못)|아[파프][서자고])")
# 학생이 한 일의 상대가 아니라 배우는 내용이거나 만든 것을 쓸 사람이다. 가릴 수 없으므로 교사에게 묻는다
_IN_WORK = re.compile(r"(?:소설|작품|영화|드라마|동화|시|기사|책|이야기|희곡|만화)(?:\s?속|에서|에\s(?:나오|나온|등장|실린|그려진)|의)|주인공|등장\s?인물")
_STUDIED = re.compile(r"^[^.]{0,30}(?:나오는|등장|실태|조사|설문)")
_SCORE = re.compile(r"\d+점|만점|성적|점수")          # 점수는 어떤 문장에서도 배우는 내용이 아니다
_FOR_ALL = re.compile(r"^[가-힣]{0,2}(?:을|를)\s위(?:한|해|하여)\s[^.]*(?:설계|제작|만들|제안|고안|구상|조사|발표)")
# 이 말만으로는 누구인지 드러나지 않는 상대: 그 자리에서 한 일로 부른 친구
_SCENE = (r"(?:같은|다른|함께|옆|여러|모든|묻|물어|물은|질문|말|이야기|의견|부탁|요청|청한|맡|하는|한|했던|만[드든]|만들|찾|발표|참여|쓰|쓴|쓸|읽|듣|들은|보는|보던|본|나온|온|돌아온|오는|기다리|지나|준비|연습|풀[던이려]?|푸는|푼|풀린|"
          r"정하|고르|나누|도착|낸|선(?=\s)|서|맞은|마주|이어|어떤|그런|이런|그리|그린|앉|되는|된|사용|이용|돕|도운|있는|있던)")
_HOME = re.compile(rf"(?<![가-힣])((?:동생|부모님|할머니|할아버지|조부모|어머니|아버지|가족|집안|집에|병원|치료|약을|상담|학원)[가-힣]*\s(?:[가-힣]+\s){{0,4}}?[가-힣]*([가-힣])\s{PERSON}{_TAIL})")          # 가정이나 치료의 사정
# 그 자리의 일이 아니라 오래가는 모습, 몸, 형편, 이력, 성취를 가리키는 말. 꾸미는 말 안에 있으면 누구인지 좁혀진다
_LIFE = (r"집(?!중|단|계|필|합|결|약|착|념|요|게)|가족|부모|엄마|아빠|어머니|아버지|할머니|할아버지|동생|형|누나|언니|오빠|가게|이사|분교|고향|나라|외국|해외|시설|"
                      r"몸|손가락|손목|발목|다리|팔(?=[이을에])|귀(?=[가를에])(?!를\s(?:기울|열))|눈(?=[이에])(?!에\s(?:띄|맞)|이\s마주)|시력|청력|피부|얼굴|머리|이마|목발|키(?=[가도])|체격|목소리가|말투|사투리|억양|흉터|점이|안경|보청기|교정|휠체어|깁스|"
                      r"병|질환|질병|장애|증후|폭력|신고|출신|성격|[안못]\s하는|수술|치료|약을|주사|알레르기|천식|당뇨|두통|진단|입원|퇴원|재활|보건실|상담|"
                      r"대회|선수|대표|회장|부회장|급수|자격증|금메달|은메달|상을|[1-9]등|일등|꼴찌|점수|성적|만점|등급|국가대표|영재|합격|장학|"
                      r"종교|교회|성당|절에|채식|돼지고기|급식비|지원금|학원비|아르바이트")
_LASTING = re.compile(r"(?<![가-힣])(?:혼자|홀로|매번|늘(?=\s)|항상|자주|평소|원래|워낙|유독|유난히|좀처럼|거의|잘\s|매일|날마다|아직|(?<!가장\s)오래|오랫동안|(?<!가장\s)지난|작년|올해|올봄|올여름|올가을|재작년|방학|어릴|어려서|태어|처음부터|줄곧|유일|반에서|학급에서|학년에서|학교에서|교실에서\s유일|전교|"
                      r"\d+(?:년|개월|학기)|[두세네]\s?(?:해|달)|일\s?년|한\s?학기|"
                      rf"{_LIFE})")
_STOPS = re.compile(r"[가-힣]+(?:고(?!\s있)|며|하여|해|면서|자|도록|에게|한테|께)\s|[,.\n]\s?")          # 여기서 꾸미는 말이 새로 시작한다
_BEFORE = re.compile(rf"(?<=[가-힣])\s{PERSON}(?!들){_TAIL}")
_FROM = re.compile(rf"(?<![가-힣])((?![가-힣]*(?:실|교실|반|모둠|조|운동장|복도|도서관|강당|무대|자리|매점|체육관|현관|밖|곳|층|동아리|회의)에서)[가-힣]{{2,6}}에서\s(?:돌아)?(온)\s{PERSON}(?!들){_TAIL})")          # 지역인지 방금 다녀온 곳인지 모른다
_PLACE = re.compile(rf"(?<![가-힣])((?:[1-6]학년\s)?신입\s{PERSON}|(?:전교|학급|동아리)\s?(?:회장|부회장|부장|반장)\s(?:친구|학생|선배))")


def _lasting(text: str) -> list[tuple[int, int]]:
    """사람을 꾸미는 말 안에 오래가는 모습이나 이력이 든 자리. "공을 놓친 친구"는 그 자리의 일이다."""
    found = []
    for person in _BEFORE.finditer(text):
        first = max(0, person.start() - NEAR)
        first = max([first, *(stop.end() for stop in _STOPS.finditer(text, first, person.start()))])
        words = text[first:person.start()]
        if words and _describes(words[-1]) and (cue := _LASTING.search(words)):
            found.append((first + cue.start(), person.end()))
    return found


def _describes(syllable: str) -> bool:
    """"없는", "큰", "느린"처럼 꾸미는 말로 끝나는가 (받침 ㄴ)."""
    return (ord(syllable) - 0xAC00) % 28 == 4


def _is_topic(text: str, start: int, end: int, at: int, person_end: int) -> bool:
    if _SCORE.search(text[at:person_end]):
        return False
    # 짝에게 "소설을 건넴"의 짝은 소설 속 사람이 아니다. "소설 속 …", "작품에 나오는 …", "…가 나오는 소설"만 배우는 내용이다
    return bool(_IN_WORK.search(text[start:person_end]) or _STUDIED.match(text[person_end:end]) or _FOR_ALL.match(text[person_end:end]))


def _sentence_of(text: str, at: int) -> tuple[int, int]:
    ends = [found.end() for found in re.finditer(r"(?<=[가-힣])\.(?=\s|$)|\n", text)]
    return max([end for end in ends if end <= at], default=0), min([end for end in ends if end > at], default=len(text))


def peer_traits(text: str) -> list[tuple[int, int]]:
    """다른 학생이 누구인지 짐작하게 하는 말의 자리."""
    return [(found.start(), found.end()) for found in PEER_TRAIT.finditer(text) if not _is_topic(text, *_sentence_of(text, found.start()), found.start(), found.end())]


def peer_doubts(text: str) -> list[str]:
    """누구인지 드러날 수도 있어 교사가 볼 말. 배우는 내용에 나온 말도 여기로 온다."""
    sure = peer_traits(text)
    found = [(match.start(), match.end()) for pattern in (PEER_TRAIT, _PLACE) for match in pattern.finditer(text)]
    found += _lasting(text)
    found += [(match.start(), match.end()) for pattern in (_HOME, _FROM) for match in pattern.finditer(text) if _describes(match[2])]
    left = [(start, end) for start, end in sorted(set(found)) if not any(first < end and start < last for first, last in sure)]
    return list(dict.fromkeys(text[start:end] for start, end in left if not any(first <= start and end <= last and (first, last) != (start, end) for first, last in left)))


_LIFE_CUE = re.compile(rf"(?<![가-힣])(?:{_LIFE})")
# 친구가 임자가 되어 그 사정을 말하는 꼴: "짝은 …", "친구가 …이라", "친구가 …함. 그 친구에게"
_PEER_TOLD = re.compile(rf"(?<![가-힣]){PERSON}(?:[은는]\s|[이가]\s[^,.]*(?:이라|라서|아서|어서|여서|인데)[\s,])")
_THAT_PEER = re.compile(rf"(?<![가-힣])(?:그|이|해당)\s{PERSON}")
_PEER_NAMED = re.compile(rf"(?<![가-힣])(?!학생\s(?:전문가|자치|회의|대표|참여|중심)){PERSON}{_TAIL}")
_MANY = re.compile(rf"^(?:(?!(?<![가-힣]){PERSON}(?!들)[이가은는의에과와을를]).)*(?<![가-힣]){PERSON}들(?:(?!(?<![가-힣]){PERSON}(?!들)[이가은는의에과와을를]).)*$")          # "친구들", "학생들"만 나온 문장은 한 사람을 좁히지 않는다
_ONE_SCENE = re.compile(rf"{_SCENE}[가-힣]*")


_BETWEEN = re.compile(r"(?:\s(?:우리|같은|다른|반|옆|한|두|세|몇|여러|뒷줄|앞줄|옆줄|뒷자리|앞자리|옆자리|[1-6]학년|[가-힣]*\s?반))+$")          # 꾸미는 말과 사람 사이에 드는 말
_TOPIC_MARK = re.compile(r"(?:에서|에게|에|로|으로|로서|과|와|까지|부터|때|이|그|저)는$|(?<![작같높많적좋앉읽받맡남얻넣놓찾입겪잃싶낮깊얕넓좁짧젊늙밝맑굵얇붙묶씻닦볶섞꺾깎없있않참숨뽑집접굶옮닮삶젖찢맺잊늦갖묻걷듣업웃])은$")          # "때는", "장점은": 꾸미는 말이 아니다
_OBJECT = re.compile(r"[가-힣]+[을를]\s")
# 누구에게나 있을 수 있는 그 자리의 처지. 오래가는 사정(_LASTING)이 함께 있으면 묻는다
_ONLY_NEED = re.compile(r"(?:필요한|필요로\s하는|곁에\s있는|옆에\s(?:있는|앉은)|가까이\s있는|처음\s(?:만난|보는)|많은|싶은|싶어\s하는|궁금한|궁금해하는|지친|바쁜|고마운|함께\s[가-힣]+는|"
                        r"(?:준비|공부|연습|발표|정리|청소|질문|복습|참여|활동|작업|이동|운동|조사|신청|도전|응원|대기|고민|부탁|요청)하(?:는|던)|기다리는|찾는|찾아온|맡은|모인|남은|묻는|듣는|앉은|서\s있는|지나가는|들고\s있는)$")


_JUST_NOW = re.compile(r"(?<![가-힣])(?:방금|막|지금|오늘|이번에|조금\s전|그날|그때)\s[^.,]*$")          # 그 자리의 일이라고 밝힌 말


def _is_short(before: str) -> bool:
    """꾸미는 말이 짧은가. "선천적으로 한 손을 펴기 어려워 … 손이 필요한 친구"는 길게 사정을 밝힌 말이다."""
    words = _CLAUSE.split(before)[-1].split()
    return len(words) <= SHORT_CLAUSE and "마다" not in " ".join(words)


SHORT_CLAUSE = 4


def _after_object(words: str) -> str:
    """"색종이를 오려 모둠 친구"의 "색종이를"처럼 다른 동작에 붙은 앞말을 뗀다. "악기를 배우는 친구"의 "악기를"은 꾸미는 말 안에 있어 둔다."""
    last = [found.end() for found in _OBJECT.finditer(words)]
    return words if not last or any(_describes(word[-1]) for word in words[last[-1]:].split()) else words[last[-1]:]


def _modifies(words: str) -> bool:
    """꾸미는 말이 바로 뒤의 사람에게 붙었는가. "낭독극에서는 친구", "대사는 그림으로 옮겨 친구"는 아니다."""
    bare = _BETWEEN.sub("", f" {words.strip()}").strip()
    return bool(bare) and _describes(bare[-1]) and not _TOPIC_MARK.search(bare)


def peer_places(sentence: str) -> list[str]:
    """글을 쓴 쪽에 되물을, 다른 학생을 꾸민 말. "질문한 친구"처럼 한 낱말로 그 자리의 일을 말한 것은 묻지 않는다."""
    sure = peer_traits(sentence)
    found = []
    for person in _BEFORE.finditer(sentence):
        near = max(0, person.start() - NEAR)
        first = max([near, *(stop.end() for stop in _STOPS.finditer(sentence, near, person.start() + 1))])          # "묻곤 하며 친구의": 꾸미는 말이 앞에서 끝남
        words = _after_object(sentence[first:person.start()])
        first = person.start() - len(words)
        if not _modifies(words) or (_ONLY_NEED.search(words) and _is_short(sentence[near:person.start()]) or _JUST_NOW.search(sentence[near:person.start()])) and not _LASTING.search(words) or any(start < person.end() and person.start() < end for start, end in sure):
            continue
        if " " in words or not _ONE_SCENE.fullmatch(words):
            found.append(sentence[first:person.end()])
    if not found and not sure and _PEER_NAMED.search(sentence) and (_LIFE_CUE.search(sentence) or _PEER_TOLD.search(sentence)) and not _MANY.search(sentence):
        return [sentence.strip()]          # 꾸민 말이 아니라 앞뒤 절에서 사정을 밝혔을 수 있다
    return list(dict.fromkeys(found))


def points_back(sentence: str) -> bool:
    """"그 친구에게": 앞 문장에서 밝힌 사람이다."""
    return bool(_THAT_PEER.search(sentence))


def peer_spots(text: str) -> list[tuple[int, int]]:
    """표에서 가려야 할, 다른 학생을 설명한 말의 자리."""
    return sorted({*peer_traits(text), *((found.start(), found.end()) for found in _PLACE.finditer(text))})


def peer_hidden(text: str, instead: str) -> str:
    """다른 학생을 설명한 말을 가린 글. 문장에서 뺀 단서가 표로 다시 나오지 않게 한다."""
    for start, end in reversed(peer_spots(text)):
        text = f"{text[:start]}{instead}{text[end:]}"
    return text


# ── 달라진 것이 실험 값이나 자료인가 ──
_VALUE = (r"(?:값|편차|오차|온도|농도|부피|무게|질량|길이|높이|깊이|너비|넓이|면적|두께|속도|속력|가속도|압력|전류|전압|저항|전력|밝기|조도|소음|기울기|밀도|비중|산도|습도|염도|pH|진폭|진동수|주파수|파장|에너지|마찰력|부력|장력|세기|반응\s?속도|용해도|"
          r"(?<=\s)수|(?:거품|기포|침전물|앙금|흔들림|떨림|발자국|새싹|세포|개체|입자)(?:의\s?(?:수|양|크기))?|개체\s?수|인구|가구|수요|공급|물가|가격|매출|소득|수출|수입|강수량|기온|수위|해수면|유속|유량|배율|[가-힣]+(?:량|율|률))")
_LAB = re.compile(r"실험|측정|관찰|관측|그래프|자료|통계|도표|표에|표로|표의|조건|변인|용액|시료|비커|시험관|농도|온도|기포|전류|식물|잎|화분|씨앗|값|평균|재어|재며|재고|재니|잰|잼|설문|조사|회로|코드|프로그램|센서|기록한|\d\s?(?:초|도|cm|mm|m|g|kg|mL|L|%)(?![가-힣]{2})|수치|결정|사진|관측|눈금|간격|일사량|그림자|스크린|전구|모래|지면|이용|기록에서|직사각형|삼각형|도형|함수|문서|물의|빛|소리")
_HUMAN = re.compile(r"베[껴끼낀]|지각(?!\s?변)|결석|조퇴|빼먹|포기|잊|까먹|미완성|놓[치쳤친]|헤매|헷갈|멈추|중단|그만|서두|버릇[이은도]\s|비워\s?둔|빈칸|두고\s(?:오|온|다니)|빠뜨|확인하지\s않|결과\s?처리|실수|다툼|다투|싸[우움]|떠[드들]|잡담|졸|조는|엎드|게임|휴대|핸드폰|스마트폰|짜증|(?<![가-힣])화를|오답|틀[리린렸]|과제|숙제|꾸중|갈등|말수|발표|발언|질문|독서|읽는|공부|학습|자습|집중|참여|연습|훈련|성적|점수|등급|등수|순위|대화|자신감|자신의|본인|"
                    r"협력|수면|잠(?!시|깐|기|열|재|정)|(?<=에\s)빠지|(?<=자주\s)빠지|(?<![가-힣])(?:늦|미루|안\s|못\s)|자리를|정답|기억|이해|노력|용돈|체중|몸무게|키가")
_DATA_HEAD = re.compile(rf"(?:.*\s|.*[가-힣]|^)(?:{_VALUE})(?:이|가|은|는|도|만)\s(?P<between>(?:[^\s,.]+\s){{0,8}})$")          # 가장 가까운 임자를 본다
# 사람을 말하는 문장이면 자료가 함께 나와도 학생의 모습일 수 있다
_PERSONAL = re.compile(r"친구|짝(?=[과이은의을])|모둠원|급우|표정|태도|모습|목소리|자세|도움|혼자|실패|조용|(?<!낱)말이|(?<!낱)말을|말하|웃|(?<![가-힣])(?:울(?=[고며었음])|우는)|망설|주저|눈치|긴장|불안|부끄|손을\s(?:드|들)|짧아진\s인내|스스로|어려워|힘들|싫|두려|걱정|부담|장난|딴|놓치|놓쳤|자주|여전히|예전|(?<!기\s)전보다|갈수록\s(?:차분|밝)|습관|버릇")
_CLAUSE = re.compile(r",\s?|(?<=[고며여자면])\s|(?<=[가-힣](?<!에)서)\s")
# "자주 숙제를 늦게 냈으나", "번번이 차례를 놓쳤지만": 되풀이하던 모습을 뒤집는 말
_PAST_END = "".join(chr(0xAC00 + 28 * number + 20) for number in range(399))          # 받침이 ㅆ인 글자
FORMER_HABIT = re.compile(rf"(?<![가-힣])(?:자주|늘|항상|매번|종종|번번이|걸핏하면|예전에는|전에는)\s[^.,\n]{{0,40}}?([가-힣]*[{_PAST_END}](?:으나|지만))")
CHANGED_WORD = re.compile(r"(?:줄어든|줄었|줄어듦|줄어들었|줄어 ?감|늘어남|늘어난|늘자|늘어 ?감|[았었였](?:으나|지만))")


# 학생이 한 일을 세는 말. "보고서를 베껴 쓰는 빈도", "빈칸으로 내는 날"은 값이 아니라 버릇이다. "기포가 걷히는 시간"처럼 임자가 따로 있으면 값이다
_DEED_COUNT = re.compile(r"(?P<deed>(?:[^\s,.]+\s){0,4}[가-힣]*[는던])\s(?:일|적|경우|횟수|빈도|버릇|날|때|시간|습관|양|비율|정도)(?:이|가|은|는|도)?(?:\s|$)")
_OWN_SUBJECT = re.compile(r"[가-힣]+[이가]\s")
_MEASURE = re.compile(r"[짧길높낮많적크작넓좁같컸]|두꺼|얇|가벼|무거|빨[랐라]|느[렸리]|늘|줄")          # "짧았으나", "많았으나"
_NEXT_NAME = re.compile(r"(?:\s[^\s,.]*[^\s,.을를이가은는에의로](?=\s))*(?:\s[^\s,.]+)?")          # 뒤따르는 이름 하나. "줄어든 인구를 정리해 발표함"의 "발표"는 보지 않는다
_FORMER = re.compile(r"예전에|[가-힣]던\s(?:모습|태도|버릇|습관)")          # "손을 놓던 모습의 변화"
_ABLE = re.compile(r"성공률|명중률|득점률")          # 사람의 솜씨일 수도 기계의 값일 수도 있다


def _is_habit(words: str) -> bool:
    deed = _DEED_COUNT.search(words)
    return bool(deed) and not _OWN_SUBJECT.search(deed["deed"])


def is_data_change(text: str, start: int, end: int) -> bool:
    """값이나 자료가 달라졌다는 말인가. 무엇이 달라졌는지(임자와 그 꾸밈말)를 먼저 보고, 드러나지 않을 때만 문장의 다른 말을 본다."""
    word = text[start:end]
    if not CHANGED_WORD.fullmatch(word):
        return False
    first, last = _sentence_of(text, start)
    first, last = max(first, start - NEAR), min(last, end + NEAR)
    before = text[first:start]
    clause = _CLAUSE.split(re.sub(r"[가-힣]+$", "", before))[-1]          # "높았으나"의 "높"은 임자가 아니다
    changed_next = word in ("늘어난", "줄어든")
    after = _NEXT_NAME.match(text[end:last])[0] if changed_next else ""          # "줄어든 미완성 작품 수"
    if _HUMAN.search(clause) or _HUMAN.search(after) or _is_habit(clause + " ") or _is_habit(after + " "):
        return False
    if _ABLE.search(clause + after):
        return bool(re.search(r"기계|장치|로봇|프로그램|모형|제품|부품|발사|발아|기기|표|그래프|통계", before + after)) and not _PERSONAL.search(text[first:last])
    if _PERSONAL.search(before) or _PERSONAL.search(after) or _FORMER.search(text[first:last]):
        return False
    head = _DATA_HEAD.match(clause)
    if changed_next or (head and not re.search(r"[가-힣]{2,}[이가]\s", head["between"])):          # 값의 이름이 바로 임자다
        return True
    if word.endswith(("으나", "지만")) and not _MEASURE.search(text[max(first, start - 2):end - 2]):
        return False
    return bool(_LAB.search(text[first:last])) and not _HUMAN.search(before)


# "남는 우유가 8개에서 2개로 줄었": 물건의 수가 달라진 결과는 학생의 부족이 아니다 (2026-12-30 전후 비교). 횟수·점수·분은 지각이나 성적일 수 있어 두지 않는다
_AMOUNT = r"\d[\d,.]*\s?(?:개|권|장|자루|그릇|병|팩|봉지|상자|킬로그램|그램|리터|kg|g|L)(?:쯤|정도)?"
# "평균 청소 시간이 22분에서 14분으로 줄었": 일을 하는 데 걸린 시간도 결과다 (새 학생 46)
_TIME = r"\d[\d,.]*\s?(?:초|분|시간)"
AMOUNT_CHANGE = re.compile(rf"(?:{_AMOUNT}에서\s(?:하루\s)?{_AMOUNT}|(?:청소|대기|걸리는|걸린|기다리는|정리|작업)\s?시간[이은]\s(?:[가-힣]+\s)?{_TIME}에서\s{_TIME})(?:으로|로|까지)\s$")
PEOPLE_GREW = re.compile(r"(?:참여|읽|찾|쓰|보|동참|함께)[가-힣]*(?:\s가)?는?\s(?:학생|친구|사람|부원)(?:들)?(?:이|의 수가)\s$|참여\s?(?:인원|학생|자)(?:이|가)\s$")          # "포스터를 읽는 학생이 늘어남"은 활동의 결과다 (새 학생 94)


# ── 되물을 달라짐: 꼴을 가리지 않고 찾는다 ──
_VERB = (r"(?:줄|늘)(?:어(?![지놓서뜨])[가-힣]*|었[가-힣]*|고|며|면서|던|음|게)|(?:감소|증가)(?:하|함|한|했|해|하였)[가-힣]*|드물(?:어(?!지|져|졌|진|짐)[가-힣]*|었[가-힣]*|고|게)|(?:사라|없어|뜸해|드물어|짧아)(?:지|져|졌|진|짐)[가-힣]*")
_CHANGE = re.compile(rf"(?<![가-힣])(?:{_VERB}|요즘(?:은|에는)?|이제는?)(?=[\s,.]|$)|(?<=[이가은는도로]\s)(?:줄|늘)자(?=[\s,])|(?<=[을를]\s)줄(?:여|이|임|인|였)[가-힣]*|[가-힣]*(?:[높낮많적작길짧넓좁][았었]|컸)(?:으나|지만)")          # "높았으나": 값도 성적도 될 수 있다
# 사람의 행동일 수 없는 값. 되묻는 일을 줄일 뿐이고, 여기 없으면 물어본다
_PLAIN_VALUE = re.compile(r"(?:^|\s)(?:[가-힣]+의\s)?(?:온도|농도|부피|무게|질량|압력|전류|전압|저항|밝기|기온|강수량|수위|인구|물가|매출|수출|수입|진폭|파장)(?:이|가|은|는|도)\s(?:[가-힣]+\s)?$")
_ADNOMINAL = re.compile(r"[가-힣]*[는던]\s|[가-힣]*(?:한|된|은|ㄴ)\s(?=[가-힣]+\s(?:수|횟수|시간|일|양))")


COPIED = re.compile(r"(?<![가-힣A-Za-z])['‘\"“][^'’\"”\n]{2,80}['’\"”]")          # 주제 이름이나 광고 문구
_NAMED_AFTER = re.compile(r"\s있는(?:\s것[은이])?(?:\s[^\s,.]+){1,4}")          # "늘고 있는 것은 외곽 노선의 운행 횟수": 달라진 것이 뒤에 온다


# 자료, 원리, 제안한 방안 속의 변화. 앞 절에 사람의 버릇이나 성적이 있으면 묻는다
_TOPIC_NOUN = re.compile(r"(?:관계|원리|경향|과정|이유|원인|까닭|현상|사례|방안|방법|효과|문제|정책|기술|구조|장치|활동|주제|결과|추세|모습의\s변화|변화|영향|조건|기능|제품|캠페인|계획|대책|전략)(?:를|을|이|가|로|으로|에|의|와|과|임|\s|$)")
_TOLD_OF = re.compile(r"다는\s(?:의견|견해|주장|결론)을\s|(?:다고|라고|음을|점을|는지를?|[을를])\s(?:[가-힣]+\s)?(?:주장|설명|분석|지적|발표|제안|제시|기획|구상|조사|탐구|정리|확인|비교|해석|추론|예측|설계|파악|도출|보고|강조|소개|계산|도식화|표현|검토|밝힘|밝혀|살핌|살펴)|"
                      r"(?:결론|의견|가설|결과|방안|주제|사례|보고서)[을를]\s")
_MOVED_BY = re.compile(r"(?:거리|길이|높이|시간|간격|면적|용량|개수|비용|배출량|사용량|이용자|노선|좌석)(?:이|가|은|는)\s(?:약\s)?\d[\d.,]*\s?[^\s\d]{1,5}\s$")
_SPENT = re.compile(r"(?<!걸리)[가-힣]*[는던한친린운온난진]\s(?:시간|날|횟수|일|경우|적)[이가은는]?\s*$")          # "허비한 시간이": 학생이 보낸 시간일 수 있다
_OWN_WAY = re.compile(r"습관|버릇|태도|점수|성적|실수|지각|결석|말수|자신감|집중력|(?<!전자\s)(?<!에너지\s)잠을|잠이|(?<![가-힣])(?:자신|본인|스스로|평소|예전|요즘|이제)")


# "사라지는 시점을 비교함", "줄어든다는 방안을 냄", "늘어난다고 표시함": 달라짐이 뒤의 이름이나 인용 안에 들어 있다
_INSIDE = re.compile(r"^(?:다고|다는|음을|는지|지)\s[^.]*$|^\s(?:[가-힣]+\s){0,2}?(?:시점|구간|순서|모습|양상|속도|정도|시기|까닭|이유|원리|과정|현상|관계|사례|방안|방법|장치|구조|기능|제품|비율|폭|범위|지역|부분|자리)(?:을|를|이|가|에|의|로|으로|과|와)\s")
_FINDS = re.compile(r"(?:비교|표시|배열|냄|내놓|내어|그려|그림|촬영|측정|관찰|찾|분석|조사|설명|정리|짬|계산|발표|제안|제시|기록|예측|나타내|나타냄|구분|확인|소개|구상|설계|추론|표현|살펴|살핌)")


def _is_studied(sentence: str, match: re.Match, clause: str) -> bool:
    """달라졌다는 말이 배우는 내용이나 제안한 방안 안에 있는가."""
    if match[0].startswith(("요즘", "이제")) or _NAMED_AFTER.match(sentence, match.end()) or _HUMAN.search(clause) or _OWN_WAY.search(clause) or _is_habit(clause + " "):
        return False
    if _SPENT.search(clause):
        return False
    if _MOVED_BY.search(sentence[max(0, match.start() - NEAR):match.start()]):
        return True
    rest = sentence[match.start():match.end() + NEAR]
    word, after = match[0], sentence[match.end():match.end() + NEAR]
    quoted = re.search(r"(?:다고|다는|음을|는지|지)$", word)
    named = _describes(word[-1]) and _INSIDE.match(after) or re.match(r"[줄늘]고$", word) and re.match(r"\s(?:다시\s)?(?:느는|늘어나는|주는|줄어드는)\s(?:순서|모습|과정|시기|까닭|이유|현상)", after)
    if (quoted or named) and _FINDS.search(after) and not _PERSONAL.search(sentence):
        return True
    return bool(_TOLD_OF.search(rest)) and bool(_TOPIC_NOUN.search(rest) or re.search(r"다고|라고|음을|점을|다는\s(?:의견|견해|주장|결론)", rest)) and not re.search(r"자신의|본인의|스스로\s(?:돌아|점검)|버릇|습관|지각|결석|성적|말수", rest)


def changes(sentence: str) -> list[tuple[int, int, int]]:
    """되물을 (글의 처음, 달라졌다는 말의 처음, 끝). 분명한 값의 변화는 뺀다."""
    found = []
    quoted = [found.span() for found in COPIED.finditer(sentence)]
    for match in _CHANGE.finditer(sentence):
        if any(start < match.start() < end for start, end in quoted):
            continue
        before = sentence[:match.start()]
        clause = _CLAUSE.split(before)[-1]
        if _is_studied(sentence, match, clause[-NEAR:]):
            continue
        plain = _PLAIN_VALUE.search(clause) and not _ADNOMINAL.search(clause) and not _HUMAN.search(sentence) and not _PERSONAL.search(sentence)
        if plain or _is_known_amount(before):
            continue
        end = match.end() + (len(_NEXT_NAME.match(sentence[match.end():])[0]) if _describes(match[0][-1]) else 0)          # "줄어든 미완성 작품 수"
        if after := _NAMED_AFTER.match(sentence, match.end()):
            end = after.end()
        found.append((max(0, match.start() - NEAR), match.start(), end))
    return found


def without_changes(text: str, issues: list[dict], sure: bool = False) -> list[dict]:
    """되묻기가 맡은 달라짐을 뺀 점검 결과. sure면 학생의 모습이 분명한 것은 남긴다 (되물을 수 없는, 저장한 답변)."""
    spots = [match.span() for match in _CHANGE.finditer(text) if not (sure and is_student_change(text, *match.span()))]
    return [issue for issue in issues if issue["code"] != "negative" or issue.get("kind") or not any(start <= issue["start"] < end for start, end in spots)]


def _is_known_amount(before: str) -> bool:
    """"청소 시간이 20분에서 10분으로", "포스터를 읽는 학생이"는 활동의 결과다."""
    return bool(AMOUNT_CHANGE.search(before) or PEOPLE_GREW.search(before))


def is_student_change(sentence: str, start: int, end: int) -> bool:
    """이 학생의 버릇이나 모습이 달라졌다는 말로 읽히는가."""
    clause = _CLAUSE.split(sentence[:start])[-1]
    around = clause + " " + sentence[end:end + NEAR].split(",")[0] if _describes(sentence[start:end][-1]) else clause + " "
    return bool(_HUMAN.search(around) or _PERSONAL.search(clause) or _is_habit(around))


def other_owner(sentence: str, owner: str, at: int) -> bool:
    """문장이 그 임자의 일이라고 밝혔는가. "빈도가"처럼 세는 말은 임자가 아니다. "나오는 거품 수"의 "거품 수"는 무엇의 수인지 밝힌 말이다."""
    whose, _, _ = owner.partition("의 ")
    if whose != owner and owner in sentence[:at]:          # "전국 중학생의 결석률"처럼 누구의 것인지 함께 적은 답
        return True
    clause = _CLAUSE.split(sentence[:at])[-1]
    counted = re.fullmatch(r"([가-힣]+)\s[가-힣]+", owner)
    if counted and not _describes(counted[1][-1]) and not _HUMAN.search(clause) and not _PERSONAL.search(clause) and re.search(rf"{re.escape(owner)}[이가은는도]\s(?:[가-힣]+\s)?$", clause):
        return True
    found = re.search(rf"{re.escape(owner)}(?:들)?(?:의|이|가|은|는|에서)\s", sentence[:at])
    return bool(found) and bool(sentence[found.end():at].strip())
