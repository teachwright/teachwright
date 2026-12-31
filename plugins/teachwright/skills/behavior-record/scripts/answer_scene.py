"""문장을 쓰기 전에 채우는 '뼈대' 칸을 본다 (answer_record_build.py가 부름). 표준 라이브러리만 쓴다.

문장을 먼저 쓰고 빠진 줄을 나중에 알리니, 담당이 뺀 까닭만 지어 적고 넘어갔다 (2026-12-30 새 학생 31~78, 네 바퀴).
중심 장면을 메모 구절로 먼저 채우고, 채운 칸은 문장에 있어야 통과한다. 빼려면 정해 둔 갈래에서 고른다."""
from __future__ import annotations

import re
from typing import NamedTuple

from answer_evidence import Entry, _in_memo, table_rows
from answer_memo_lines import CLAUSE, COMMON, QUOTES, WHO_UNKNOWN, WHY, WORD, _memo_lines, _own_memo, _plain, _stem, _stems, all_lines, is_hidden, TAIL
from answer_notes import say
from record_context import PEER_TRAIT
from record_lint import lint

SECTION_NAME = "뼈대"
LINES_NAME = "쓰지 않은 메모"
MAX_SHOWN = 3
STUCK, JUDGED, DID, RESULT = "막힘", "판단", "한 일", "결과"
CELLS = (STUCK, JUDGED, DID, RESULT)
STUDENT, TEACHER, GROUP, UNKNOWN = "학생", "교사", "모둠", "모름"
WHO = (STUDENT, TEACHER, GROUP, UNKNOWN)
REQUIRED = True          # 다른 것을 보는 옛 시험만 끈다 (conftest.py)
ASIDE, TEACHER_WORK, REWORDED, FEELING = "다른 장면", "교사의 일", "문장에 풀어 씀", "소감이나 다짐"
OTHERS = r"(?<![가-힣])(?:친구|짝(?![수지])|모둠원|조원|후배|선배|동생|(?:한|그|다른)\s아이(?!디어)|다른\s?학생|부원|옆\s?반|학생\s?[A-Z])"
HEALTH = re.compile(r"병원|건강|아파|아프|아픔|다[쳐친침]|부상|몸살|감기|독감|코로나|확진|입원|수술|깁스|골절|두통|복통|배탈|장염|눈병|비염|천식|빈혈|우울|생리통|통증|알레르기|멀미|몸이\s?(?:나[을아으]|안\s?좋|불편|약)|약을\s?(?:먹|복용)")
# 빼는 갈래와, 구절이 그 갈래인지 알아보는 말. 여기 없는 까닭으로는 빼지 못한다
KINDS = {
    "성적": r"\d{2,3}\s?점|만점|점수|성적|등급|석차|시험(?!관|\s?삼|\s?재배)|평가에서",
    "학교 밖 활동": r"학원|집에서|집에|교외|대회|공모전|학교\s?밖|방과\s?후|주말|과외|대학|자격증|봉사|수상|상장",
    "개인 사정": r"부모|엄마|아빠|어머니|아버지|가정|집안|가족|동생|형편|상담|이혼|전학|다문화|장애(?!물)|" + HEALTH.pattern,
    "다른 학생의 사정": rf"{OTHERS}[^.\n]{{0,30}}(?:아파|아프|못|안\s|않|늦|빠[지진져짐]|때문|결석|사정|울|넘어|잊|다[투퉜]|싸[우웠]|틀[렸림]|전학|느린|느려|어려|실수|혼자|부족|힘들|잃|서툴)|(?:아픈|느린|늦은|어려워하는|결석한|잦은|전학\s?온)\s{OTHERS}|{PEER_TRAIT.pattern}",
    "학생에게 해가 되는 내용": r"지각|결석|다툼|다퉜|다툰|싸[우웠움]|사과|화해|거짓|욕(?:을|설|하)|꾸중|혼[나났]|산만|엉망|지저분|덜렁|떠[들드]|게으|늦[게었음]|말수|혼자|짜증|화를|초조|불안|긴장|틀[렸림]|실수|안\s(?:냄|해\s?옴|함)|못\s?(?:냄|해\s?옴)|잊|졸[았음]|자주\s빠",
    "전해 들은 일": r"말로는|들었|들음|하더라|라더라|다더라|한다는데|전해|확인(?:은|하지)?\s?(?:안|못|않)",
}
LINE_KINDS = (*KINDS, ASIDE, TEACHER_WORK, REWORDED, FEELING)
FELT = re.compile(r"재미|재밌|뿌듯|좋았|좋다|느[꼈낌]|기[뻤쁘]|다짐|뻔했|열심히|노력|신기|즐거|보람|웃으며|힘들")
TEACHER_SIGN = re.compile(r"교사|선생님|연수|공지|일정|행정|관리실|교무실|가정통신문|출석부|서명란|안내(?:함|했|해)|권(?:함|했|하|유)|설명\s?대신|[보하쓰]라고\s?(?:함|했)|게\s(?:함|했)|되물|(?<![가-힣])내가\s|시범|바꿔\s?줌|점검|고장")
HEALTH_REASON = "메모에 적힌 까닭 가운데 건강에 관한 것은 뺐습니다."
# 막히거나 궁금했던 점일 수 있는 대목. '막힘' 칸이 비었는데 메모에 이 말이 있으면 알린다
OBSTACLE = re.compile(r"못\s?(?:찾|풀|읽|맞|정)|(?:안|거의\s안|하나도\s안)\s(?:되|돼|됨|바뀌|바뀜|보이|보여|보인|맞|녹|나오|나와|움직|켜)|자꾸|빠져|겹[쳐치침]|헷갈|모르겠|막[혔혀힘]|취소|궁금|걱정|"
                      r"아닌\s것\s같|이상하|이상해|튀[어었는]|고르지\s않|(?:적|작|크|많)게\s나[와오]|이유를\s(?:물|질문)|왜\s|모자[라랐란]|부족[해하한]|싸늘|냉담|시큰둥|반응이\s?(?:없|적|약)|않(?:아서|자|는다고)|밋밋")
TEACHER_DID = re.compile(r"[보하]라고|라고\s?(?:권|안내)|권(?:함|했|하니|하자|해)|(?:교사|선생님|내)(?:가|는|이|은)?\s?[:：]?\s[^.]{0,40}(?:제안|권|안내|되물)|보게\s(?:함|했)|시범")
ASKED_BY_TEACHER = re.compile(r"[\"”]\s?(?:하고\s)?(?:했|물었|권했|말했|시켰|해\s?봤)더니|(?:권|물어보|시키|시켜\s?보|물어\s?보)았?[했았었]?더니")          # "-았더니"의 임자는 메모를 쓴 교사다
STUDENT_SUBJECT = re.compile(r"학생\s?[A-Z]?(?:이|은|는|가)\s|(?:모둠원|조원|짝|친구|선배|후배|부원|동생)[가-힣]{0,3}(?:에게|한테|가\s|이\s|들이\s)")          # 권유나 물음 앞에 있으면 학생이 한 말이다
TEACHER_SUBJECT = re.compile(r"(?:교사|선생님)[이가은는]\s|(?<![가-힣])내가\s")
TOLD_GROUP = re.compile(r"모둠|조원|부원|함께|같이|친구|짝|학급|반\s|회의|공동|협력|협의|동아리|팀")
TOLD_TEACHER = re.compile(r"교사|선생님|안내|권유|권한|조언|지도(?=[를]?\s?받|에\s따|(?:로|\s)?\s?아래|함|하[였시])")
SPEAKS = re.compile(r"권[하함유]|물[어으음]|묻|질문|제안")
STILL_STUCK = re.compile(r"빠[지진져뜨]|않|못|안\s|없|[적작크많]게|겹|헷갈|막[히혔혀힘]|취소|튀|모르|자꾸|되풀이|이유|왜|원인|때문|궁금|걱정|이상|밋밋|단조|다르|달라|어렵|아니|모자|부족|짧|좁|싸늘|냉담|시큰둥|적자|적은|적어|약하|약한")
# 까닭을 말한 구절의 끝. "수정해서"처럼 차례를 잇는 말은 앞 낱말이 문장에 있으면 지나간다
REASON_END = re.compile(r"(?:서|니까|는데|은데|길래|때문에|나와|[가-힣]자)$")
PLAIN_END = re.compile(r"^(?:해|돼|와|가|봐|써|이래|그래)서$|(?:하|쓰|보|두|넣|만들|바꾸|옮기|정하)자$")
TEACHER_STOCK = re.compile(r"교사의\s(?:안내|권유|조언|지도)에\s(?:따라|따른)")
DECIDED = r"[가-힣]{0,2}\s(?:[가-힣]+\s)?(?:바꾸|바꿔|바꾼|바꿈|정하|정해|정한|정함|고르|골라|고른|제안|쓰자|쓰기로)"          # 누가 정했는지 모르는 일을 이 학생의 결정으로 쓴 말
# 임자가 없어도 이 학생의 일로 볼 수 없는 줄
OTHER_DOER = re.compile(r"같이|함께|모둠|조별|우리|채택|통과|교사|선생님|친구|짝|부원|나왔|의견|누가|누구|누군|아마")
DECIDES = re.compile(r"자고|바꾸|바꾼|정한|고른|제안")
ASKS_WHO = re.compile(r"누가|누구|사람이|이\s학생(?:인가|이\s)|학생이\s(?:직접|스스로|한)")
PLACE = re.compile(r"^(?:문장\s?)?(\d{1,2}(?:\s?,\s?(?:문장\s?)?\d{1,2})*)$")
DROPPED = re.compile(r"^뺌\s?[:：]\s?(.+)$")
ASKED = re.compile(r"^물음\s?(\d)\s?(?:,|→|->)\s?문장\s?(\d+)$")
EMPTY = ("", "없음", "-", "빈칸")
VAGUE = re.compile(r"(?:이\s?밖|그\s?밖|다른|또)[가-힣]*\s(?:[가-힣]+\s){0,3}(?:장면|활동|자리|사례|모습)|더\s?(?:있|쓸|보탤)|(?:일|행동|장면|활동)(?:이|도)\s?있(?:었|나|는|으)")
SEVERAL = re.compile(r"같은\s?문장|문장이\s?같|겹치|겹침|학생\s?[B-Z]|학생마다")
# 빈칸이 아니라 기재할 수 있는지, 학교 기준이 무엇인지 확인하는 줄
RULE_CHECK = re.compile(r"학교\s?(?:계획|교육|기준|안|밖|행사)|교육계획|교과\s|수업(?:에서|\s?중|\s?활동)|날짜|연도|종료일|시작일|언제|학년|학기|글자\s?수|분량|참여(?:했|\s?여부|한\s?것)|이수|시상|수상|성취기준|역량|근거|자료|가명|기간|결석|심의|관찰")


class Cell(NamedTuple):
    name: str
    phrase: str
    who: str
    place: str


def _meaning(text: str) -> list[str]:
    return [word for word in WORD.findall(text) if not COMMON.fullmatch(word) and _stem(word)]


def is_told(phrase: str, text: str) -> bool:
    """구절의 뜻이 글에 있는가. 풀어 쓰면 낱말이 바뀌므로 다 있기를 바라지 않는다."""
    words, used = {_stem(word) for word in _meaning(phrase)}, _stems(text)
    return len(words & used) >= (1 if len(words) < 4 else 2) if words else True


def _core(phrase: str) -> set[str]:
    """구절의 뜻을 가르는 말. "보며"의 '보'처럼 한 글자만 남는 말은 다른 말이 있으면 세지 않는다 (새 학생 74)."""
    words = {_stem(word) for word in _meaning(phrase)}
    return {word for word in words if len(word) > 1} or words


def _is_blurred(cell: Cell, told: str) -> bool:
    """막힌 대목의 낱말은 있는데 무엇이 막혔는지는 사라진 글. "나열하면 빠진다"를 "나열하는 방법을 질문함"으로 적었다 (되짚기 71)."""
    return cell.name == STUCK and bool(OBSTACLE.search(cell.phrase)) and not STILL_STUCK.search(told)


def lost_reason(phrase: str, told: str) -> str:
    """문장에서 사라졌거나 흐려진 까닭. "시간이 모자라서"를 "시간에 맞추어"로 적으면 왜 바꿨는지 알 수 없다 (새 학생 83)."""
    heads = {word[0] for word in WORD.findall(told)}
    start = 0
    for match in CLAUSE.finditer(phrase + " "):
        clause, start = phrase[start:match.end()].strip(" ,"), match.end()
        last = clause.split()[-1]
        if REASON_END.search(last) and not PLAIN_END.search(last) and not HEALTH.search(clause) and last[0] not in heads and not STILL_STUCK.search(told):
            return clause
    return ""


def fits_kind(phrase: str, kind: str, text: str = "") -> bool:
    """구절이 정말 그 갈래인가. text는 문장."""
    if kind in KINDS:
        return bool(re.search(KINDS[kind], phrase)) or kind != "학생에게 해가 되는 내용" and any(issue["code"] == "prohibited" for issue in lint(phrase))
    if kind == FEELING:
        return bool(FELT.search(phrase))          # 막힌 일을 말한 소감("처음엔 실패인 줄 알았다")도 소감이다
    if kind == TEACHER_WORK:
        return bool(TEACHER_SIGN.search(phrase))
    if kind == REWORDED:          # 막히거나 궁금했던 대목은 뼈대 칸에 적어 쓴 곳을 밝힌다
        return not OBSTACLE.search(phrase) and is_told(phrase, text)
    if kind == ASIDE:          # 중심 장면과 같은 것을 두고 막힌 일은 곁가지가 아니다
        return not (OBSTACLE.search(phrase) and any(_stem(word) in _stems(text) for word in _meaning(phrase)))
    return False


def by_teacher(line: str, sign: re.Pattern) -> re.Match | None:
    """교사가 권하거나 물은 대목. 그 앞에 학생이 임자로 나오면 학생이 한 일이다."""
    found = sign.search(line)
    if not found:
        return None
    ends = [max((match.end() for match in who.finditer(line[:found.end()])), default=0) for who in (STUDENT_SUBJECT, TEACHER_SUBJECT)]          # 가까운 임자가 그 말을 한 사람이다
    return found if ends[0] <= ends[1] else None


def read_lines(items: list[str], memo: str, students: list[tuple[str, str]]) -> tuple[list[tuple[str, str]], list[str]]:
    """'쓰지 않은 메모' 칸의 "구절: 갈래". (바른 줄, 틀린 줄의 구절). students는 학생마다의 (메모, 문장). 남의 문장과는 견주지 않는다."""
    good, wrong = [], []
    for item in items:
        phrase, _, kind = (item.rpartition(":") if ":" in item else (item, "", ""))
        phrase, kind = phrase.strip(" '\"“”`"), kind.strip()
        text = " ".join(text for own, text in students if _plain(phrase) in _plain(own))
        is_right = _plain(phrase) and _plain(phrase) in _plain(memo) and (fits_kind(phrase, kind, text) or bool(WHO_UNKNOWN.search(phrase)))          # 교사가 모른다고 적은 줄은 갈래를 따지지 않는다
        (good if is_right else wrong).append((phrase, kind) if is_right else phrase)
    return good, wrong


def shown_lines(rows: list[tuple[str, str]]) -> list[str]:
    """답변의 뺀 내용에 덧붙이는 곁가지. 옮겨 적으면 안 되는 구절은 싣지 않는다."""
    shown = [phrase for phrase, kind in rows if kind == ASIDE and not WHO_UNKNOWN.search(phrase) and not is_hidden(phrase) and not any(re.search(sign, phrase) for sign in KINDS.values())]
    first = sorted(shown, key=lambda phrase: not WHY.search(phrase))[:MAX_SHOWN]          # 곁가지가 길게 늘어서면 교사가 볼 것이 묻힌다
    return [f'메모의 "{QUOTES.sub("", phrase)}": 중심 장면과 이어지지 않아 뺌' for phrase in first]


def health_reason(rows: list[tuple[str, str]], cells: list[list[Cell]]) -> list[str]:
    """건강 이야기라 뺀 까닭. 무엇이 아팠는지는 적지 않고, 까닭을 뺐다는 것만 교사에게 알린다 (새 학생 87)."""
    dropped = [phrase for phrase, _ in rows] + [cell.phrase for own in cells for cell in own]
    return [HEALTH_REASON] if any(HEALTH.search(clause[0]) for phrase in dropped for clause in re.finditer(r"[^,.]*?(?:서|니까|는데|때문에|[가-힣]자)(?=[\s,.]|$)", phrase)) else []


def read_cells(body: str, entries: list[Entry]) -> tuple[list[list[Cell]], list[str]]:
    """(학생마다의 칸, 읽지 못한 줄). 머리줄이 없으면 첫 학생의 것이다."""
    unread: list[str] = []
    lines: list[list[str]] = [[] for _ in entries]
    place = 0
    for line in body.splitlines():
        bare = line.strip(" *#:\t")
        if not bare or bare.startswith("|"):
            if place >= 0:
                lines[place].append(line)
        elif not re.match(r"\[.+\]$|학생\s?[A-Z]", bare):
            unread.append(bare)
        else:
            name = _plain(bare)
            place = next((index for index, entry in enumerate(entries) if _plain(entry.label) == name),
                         next((index for index, entry in enumerate(entries) if _plain(entry.label).startswith(name)), -1))
            unread += [bare] if place < 0 else []
    found = []
    for own in lines:
        rows = [row for row in table_rows("\n".join(own)) if row[0] != "칸"]
        found.append([Cell(row[0], QUOTES.sub("", row[1]).strip(" '"), row[2], row[3]) if len(row) == 4 else Cell(row[0], "", "", "?") for row in rows])
    return found, unread


def _sentences(text: str) -> list[str]:
    return [piece for piece in re.split(r"(?<=[가-힣]\.)\s+", re.sub(r"\[확인 필요\]", "", text).strip()) if piece]


def _filled_problems(cell: Cell, own: str, sentences: list[str], where: dict) -> list[str]:
    """메모 구절로 채운 칸."""
    text = " ".join(sentences)
    if not _in_memo(cell.phrase, QUOTES.sub("", own)):
        return [say("scene_not_memo", phrase=cell.phrase, **where)]
    if cell.who not in WHO:
        return [say("scene_who", phrase=cell.phrase, names=", ".join(WHO), **where)]
    line = next((line for line in _memo_lines(own) if _plain(cell.phrase) in _plain(line)), "")
    asked = by_teacher(line, ASKED_BY_TEACHER)
    said = line[:asked.start()] if asked else ""          # "연습에서 '해 볼래?' 했더니"에서 교사의 말은 따옴표 안이다
    if cell.who == STUDENT and asked and _plain(cell.phrase) in _plain(re.split(r"[\"“]", said)[-1]):
        return [say("scene_teacher_said", phrase=cell.phrase, **where)]
    dropped, placed, question = DROPPED.match(cell.place), PLACE.match(cell.place), ASKED.match(cell.place)
    if dropped:
        kind = dropped[1].strip()
        return [] if kind in KINDS and fits_kind(cell.phrase, kind) else [say("scene_kind", phrase=cell.phrase, kinds=", ".join(KINDS), **where)]
    if cell.who == UNKNOWN:
        if problem := _unknown_problem(cell, own):
            return [say(problem, phrase=cell.phrase, **where)]
        words = _core(cell.phrase)
        return [] if question and len(words & _stems(text)) * 3 < len(words) * 2 else [say("scene_unknown", phrase=cell.phrase, **where)]
    numbers = [int(number) for number in re.findall(r"\d+", placed[1])] if placed else []
    if not numbers or max(numbers) > len(sentences) or min(numbers) < 1:
        return [say("scene_place", phrase=cell.phrase, count=len(sentences), **where)]
    told = " ".join(sentences[number - 1] for number in numbers)
    if not is_told(cell.phrase, told) or _is_blurred(cell, told):
        return [say("scene_unused", phrase=cell.phrase, place=cell.place, kinds=", ".join(KINDS), **where)]
    if cell.who == TEACHER and not TOLD_TEACHER.search(told):
        return [say("scene_teacher", phrase=cell.phrase, **where)]
    if cell.who == GROUP and not TOLD_GROUP.search(told):
        return [say("scene_group", phrase=cell.phrase, **where)]
    reason = lost_reason(cell.phrase, told) if cell.name in (STUCK, JUDGED) else ""
    return [say("scene_reason", phrase=reason, place=cell.place, **where)] if reason else []


def _unknown_problem(cell: Cell, own: str) -> str:
    """'모름'으로 둘 수 없는 칸. 교사가 이미 모른다고 적은 곁가지는 되묻지 않고, 임자를 적지 않은 줄은 이 학생의 일이다 (새 학생 81~87)."""
    lines = all_lines(own)
    place = next((index for index, line in enumerate(lines) if _plain(cell.phrase) in _plain(line)), -1)
    if place < 0:
        return ""
    if WHO_UNKNOWN.search(lines[place]):
        return "scene_known_unknown" if cell.name == DID else ""
    near = " ".join(lines[max(0, place - 1):place + 1])
    return "" if OTHER_DOER.search(near) or by_teacher(lines[place], ASKED_BY_TEACHER) or by_teacher(lines[place], TEACHER_DID) else "scene_not_unknown"


def _unclear_problems(own: str, sentences: list[str], where: dict) -> list[str]:
    """교사가 누가 했는지 모른다고 적은 일을 이 학생이 한 일로 쓴 문장."""
    found = []
    for line in filter(WHO_UNKNOWN.search, all_lines(own)):
        deed = re.split(r"누(?:가|구|군)|사람", line)[0]
        words, things = _core(deed), [TAIL.sub("", word) for word in WORD.findall(deed)[:1]] if DECIDES.search(deed) else []
        same = len(words) > 1 and any(len(words & _stems(sentence)) * 3 >= len(words) * 2 for sentence in sentences)
        if same or any(len(thing) > 1 and re.search(re.escape(thing) + DECIDED, sentence) for thing in things for sentence in sentences):
            found.append(say("scene_unclear", phrase=QUOTES.sub("", line), **where))
    return found


def _known_unknown_questions(memo: str, checks: list[str]) -> list[str]:
    """교사가 모른다고 적은 일의 임자를 되묻는 물음 (새 학생 93)."""
    known = [(line, _core(re.split(r"누(?:가|구|군)|사람", line)[0])) for line in filter(WHO_UNKNOWN.search, all_lines(memo))]
    return [say("scene_known_unknown", label=f"확인 필요 {number}번", phrase=QUOTES.sub("", line)) for number, item in enumerate(checks, 1) if ASKS_WHO.search(item)
            for line, words in known if words & _stems(item)]


def _teacher_problems(own: str, sentences: list[str], where: dict) -> list[str]:
    """교사가 권하거나 물은 일을 학생이 스스로 한 일처럼 쓴 문장 (새 학생 78)."""
    found = []
    for line in _memo_lines(own):
        asked, did = by_teacher(line, ASKED_BY_TEACHER), by_teacher(line, TEACHER_DID)
        deed = {_stem(word) for word in _meaning(line[:did.end()] if did else line)}
        for sentence in sentences if asked or did else []:
            shared = deed & _stems(sentence)
            is_same = asked and SPEAKS.search(sentence) and shared or did and len(shared) * 2 >= len(deed) and len(shared) > 1
            if is_same and not TOLD_TEACHER.search(sentence):
                found.append(say("scene_teacher", phrase=QUOTES.sub("", line), **where))
                break
    return found


def _hidden_obstacles(own: str, cells: list[Cell], dropped: list[str]) -> list[str]:
    """'막힘'을 비웠는데 메모에 있는 막히거나 궁금했던 대목."""
    if any(cell.name == STUCK and cell.phrase not in EMPTY for cell in cells):
        return []
    known = [_plain(phrase) for phrase in [*dropped, *(cell.phrase for cell in cells)] if _plain(phrase)]
    return [line for line in _memo_lines(own) if OBSTACLE.search(line) and not any(phrase in _plain(line) or _plain(line) in phrase for phrase in known)]


def _asked_problems(cells: list[list[Cell]], counts: list[int], checks: list[str]) -> list[str]:
    """물음은 빈칸이나 누가 한 일인지 모르는 칸에서만 나온다."""
    linked, problems = set(), []
    for own, count in zip(cells, counts):
        for match in filter(None, (ASKED.match(cell.place) for cell in own)):
            number, sentence = int(match[1]), int(match[2])
            if not 1 <= number <= len(checks) or not 1 <= sentence <= count:
                problems.append(say("scene_ask_place", place=match[0]))
            linked.add(number)
    vague = [str(number) for number, item in enumerate(checks, 1) if VAGUE.search(item) and not SEVERAL.search(item)]
    loose = [str(number) for number, item in enumerate(checks, 1)
             if item != "없음" and number not in linked and str(number) not in vague and not RULE_CHECK.search(item) and not SEVERAL.search(item)]
    return problems + ([say("scene_vague", numbers=", ".join(vague))] if vague else []) + ([say("scene_loose", numbers=", ".join(loose))] if loose else [])


def scene_problems(body: str, entries: list[Entry], memo: str, checks: list[str], dropped: list[str], names: dict[str, str]) -> list[str]:
    """뼈대 칸의 문제. dropped는 '쓰지 않은 메모'에 적은 구절들."""
    if not body.strip():
        return [say("scene_missing")] if REQUIRED else []
    blocks, unread = read_cells(body, entries)
    problems = [say("scene_unread", lines="; ".join(unread))] if unread else []
    texts = [_sentences(entry.text) for entry in entries]
    for entry, cells, sentences in zip(entries, blocks, texts):
        where, own = {"label": entry.label}, _own_memo(memo, entry.label, names)
        if not any(cell.phrase not in EMPTY for cell in cells):
            problems.append(say("scene_empty", **where))
            continue
        for cell in cells:
            if cell.name not in CELLS or cell.place == "?":
                problems.append(say("scene_shape", name=cell.name, cells=", ".join(CELLS), **where))
            elif cell.phrase not in EMPTY:
                problems += _filled_problems(cell, own, sentences, where)
            elif cell.place not in EMPTY and not ASKED.match(cell.place):
                problems.append(say("scene_blank", name=cell.name, **where))
        problems += _teacher_problems(own, sentences, where) + _unclear_problems(own, sentences, where)
        hidden = _hidden_obstacles(own, cells, dropped)
        problems += [say("scene_hidden", phrases="; ".join(hidden), **where)] if hidden else []
    stock = sum(len(TEACHER_STOCK.findall(entry.text)) for entry in entries)
    problems += [say("scene_stock", count=stock)] if stock > 1 else []
    return list(dict.fromkeys(problems + _known_unknown_questions(memo, checks) + _asked_problems(blocks, [len(text) for text in texts], checks)))
