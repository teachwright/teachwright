"""교사의 말: 학생이 한 일에서 읽어 낸 역량, 태도, 성장의 말을 근거와 함께 받는다 (answer_record_build.py, answer_revise.py가 부름).

메모에 없는 평가를 모두 막았더니 생기부가 활동 일지처럼 되었다 (2026-12-30 사용자 결정으로 바꿈).
사실로 둘지 표현을 살릴지는 스킬이 장면마다 판단하므로, 개수를 세지 않고 말이 없어도 알리지 않는다. 쓴 말에 근거가 있는지, 근거보다 크지 않은지만 본다. 표준 라이브러리만 쓴다."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from answer_evidence import STUDENT_NAME, Entry, letters
from answer_left_out import _kinds
from answer_memo_lines import TAIL, _is_banned, is_hidden
from answer_askback import Question, link_question
from answer_new_words import lacks_thought, must_be_asked, new_facts, renamed_deeds, unsure_words
from answer_notes import say
from record_check import _JUDGEMENT, MIND, OTHER_PURPOSES, PURPOSE
from record_closing import closing_sentence, is_behavior, without_outlook
from record_context import peer_doubts
from record_lint import AWKWARD_WORDS, sentence_spans

SECTION = "교사의 말"
REWORDED = "바꿔 쓴 말"
TITLE = "**교사의 말과 근거**"
DOUBT_TITLE = "**선생님이 확인할 말**"
LINE = re.compile(r"^(?:-\s*)?(?P<label>학생\s?[A-Z]+\d*(?:\s*,[^:：=]+)?)\s*[:：]\s*(?P<phrase>[^=]+?)\s*=\s*(?P<proof>.+)$")
NOTE = re.compile(r"^- (?P<label>학생[^:\n]+): '(?P<phrase>[^'\n]+)' \(근거: (?P<proof>[^\n]+)\)$", re.M)
JOIN = re.compile(r"\s+\+\s+")
NONE = "없음"
PROOF_MIN = 3                  # 평가어를 뺀 근거의 글자 수. "성실함", "잘함"은 한 일이 아니고 "다 그림"은 한 일이다
PRAISE_ONLY = re.compile(r"(?<![가-힣])(?:아주|매우|정말|참)?\s?(?:잘|열심히|착|좋|훌륭)\s?(?:함|했음|하였음|해\s?줌|하는\s?학생|한\s?학생|음)(?![가-힣])")
# 등급을 매기거나 막연히 추어올리는 말. 교사가 메모에 적었을 때만 쓴다
GRADE = ("탁월", "뛰어", "우수", "훌륭", "최고", "으뜸", "출중", "빼어", "월등", "남다", "두드러", "완벽", "모범", "매우", "대단", "수준 높", "수준이 높")
# 문장 전체에서 볼 때는 학생을 추어올리는 꼴만 본다. "훌륭한 지도자의 조건"은 교과 내용이다
VAGUE_STUDENT = re.compile(r"(?:훌륭|대단|완벽|바람직)(?:함|한\s(?:[가-힣]+(?:적|적인)?\s)?(?:학생|태도|모습|능력|자세|재능|실력))|칭찬할\s만|나무랄")
VAGUE = re.compile(r"훌륭|대단[하한히]|(?<![가-힣])완벽|칭찬할|바람직|본받을|나무랄")
# 사건이나 앞의 부족을 떠올리게 하는 말은 읽어 낸 말이 아니라 새 사실이다
FACTS = re.compile(r"회복|갈등|신뢰(?!도|성)|헌신")
# 늘 그런 사람이라고 말하는 꼴과 때. 한 번 한 일로는 쓰지 못한다
ALWAYS = re.compile(r"(?<![가-힣])(?:늘(?=\s)|항상|언제나|매번|매일|평소|꾸준|한결같|줄곧|끊임없|습관|몸에\s?밴)|학생(?:임|으로)|성품|성격|성향|인성|품성|(?:성장|성숙|발전)(?:함|한\s(?:모습|태도|학생)|하는\s(?:모습|태도|학생)|해\s?[가나]|을\s(?:보|이루))|(?:책임감|배려심|협동심|공감\s?능력|끈기)이\s(?:강|깊|많|투철)")
REPEATED = re.compile(r"매일|매주|매달|매번|(?:날|주|달|해|요일|아침|점심|점심시간|저녁|시간|때|수업|학기)마다|아침이면|늘(?=\s)|항상|꾸준|자주|여러\s?(?:번|차례|날)|(?:\d+|[두세네한]|일|이|삼|사)\s?(?:주|달|개월|학기|년)\s?(?:동안|간|내내|째)|내내|계속|학기\s?동안|(?<!\d)(?!1\s?(?:번|회|차례))\d+\s?(?:번(?!째|\s?문)|회|차례)|[세네]\s?(?:번|차례)|다섯\s?번|때면")
# 교사의 평가로 읽히는 맺음. 근거를 대지 않고 쓰면 알린다
VIEW = re.compile(r"돋보(?!기)|인상적|(?<![가-힣])(?:태도|자세|면모)(?=[가를이의로])|모습[을이]\s(?:보|엿|드러|인상|돋)|(?:힘|감각|안목|마음가짐)[이을]\s(?:보(?!태|탬|탰)|엿|드러|돋|있)|엿보[임이]|(?:[가-힣]{2,}(?:함|심)|(?:성실|창의|책임|주도|적극|자율|계획|사회)성|(?:관찰|집중|이해|표현|분석|탐구|판단|상상|실행|추진|해결)력)이\s(?:돋|드러|엿)")
ALLOWED_IN_WORD = ("바탕으로", "토대로", "관심")          # "기록을 바탕으로 원인을 살피는"은 읽어 낸 말의 일부다
TEACHER_DID = re.compile(r"(?<![가-힣])(?:내가|제가|나는|저는|교사[가는]|(?:담임\s?|교과\s?)?선생님(?:이|은|께서)|담임[이은])\s")
OTHERS_WHO = r"(?<![가-힣])(?:(?:친구|모둠원|조원|부원|급우|후배|선배|동생|다른\s?학생)(?:들)?|짝꿍?|모둠장|조장|반장|부장)[이가]"
OTHER_DID = re.compile(rf"{OTHERS_WHO}\s+(?:(?:먼저|직접|미리|스스로|혼자|다시|모두)\s+)*$")          # 구절 바로 앞의 임자
OTHER_FIRST = re.compile(rf"^{OTHERS_WHO}\s+(.*)$")          # 구절이 다른 학생의 일로 시작함
CLAUSE_TURN = re.compile(r"(?:[는던한운린진친든난면자니데때서])(?=\s)")          # "친구가 어려워하는 문제를 함께 풂": 뒤는 이 학생의 일
STUDENT_TURN = re.compile(r"학생[은이도]|더니|[가-힣]자(?=[\s,])|하니(?=[\s,])|[했었았]는데")          # 교사의 말이나 일 뒤에 학생의 일로 넘어가는 자리
# 근거로 실으면 교사의 답변에 되풀이되는, 기재할 수 없는 값
PRIVATE = re.compile(r"\d+\s?점(?!을?\s?찍)|만점|점수[를가]\s?(?:받|높|낮)|성적|석차|할머니|할아버지|조부모|부모|어머니|아버지|엄마|아빠|이혼|형편|다문화|한부모|새터민|기초\s?생활|이모(?=[와랑가네\s])|고모|삼촌|(?:둘이|혼자|따로)\s?(?:살|산)|상위\s?\d|가정\s?사정|병원|진단")
NOT_DONE = re.compile(r"^[가-힣]{0,3}\s?(?:지(?:는|도|를)?\s?(?:않|못)|(?:못|안)\s?[함했하]|기\s?(?:어려|힘들|싫))|^[을를]?\s?하지(?:는|도)?\s?(?:않|못)|^(?:한|은|던)?\s?적이?\s?없|^[가-힣]{0,2}다가?\s?(?:그만|포기|멈|맒|말았)")
ENDS_UNDONE = re.compile(r"(?:지(?:는|도|를)?\s?(?:않|못)[가-힣]*|(?<![가-힣])[안못]\s?함|적이?\s?없음|그만둠|포기함)$")
RESTRAINT = re.compile(r"이라\s|라서\s|아서\s|어서\s|[고며]\s|대신|때문|까\s?봐")          # "친구들 것이라 손대지 않음"은 까닭이 있어 삼간 일이다
VIEW_END = re.compile(r"(?:돋보임|드러남|엿보임|인상적임|[을를]\s(?:잘\s)?보임|[가-힣]는\s학생임)$")


VALUES = re.compile(r"(?:중요하게|소중하게|소중히|귀하게)\s?(?:여[기긴김겨]|생각)")          # 마음가짐을 말하는 꼴. 활동 이름은 넣지 않는다


@dataclass(frozen=True)
class Reading:
    """문장에 쓴 교사의 말과 그 근거가 된 구절들."""
    label: str
    phrase: str
    proofs: tuple[str, ...]


@dataclass(frozen=True)
class Readings:
    """교사의 말 칸."""
    words: tuple[Reading, ...] = ()

    def of(self, label: str) -> list[str]:
        return [word.phrase for word in self.words if word.label == label]


def _entry_of(label: str, entries: list[Entry]) -> Entry | None:
    exact = [entry for entry in entries if letters(entry.label) == letters(label)]
    student = STUDENT_NAME.match(label)
    same = [entry for entry in entries if student and entry.student == "학생" + student[1]]
    return exact[0] if exact else same[0] if len(same) == 1 else None


def read_words(body: str, entries: list[Entry], evidence: str = "") -> tuple[Readings, list[str]]:
    """칸의 줄: `- 학생A: 문장에 쓴 말 = 근거 구절 + 근거 구절`. 말을 쓰지 않았으면 비우거나 없음."""
    words, problems = [], []
    for line in filter(None, map(str.strip, body.splitlines())):
        if line.strip("- .") == NONE or re.search(rf"[:：]\s*{NONE}(?:\s*=|\s*$)", line):
            continue
        match = LINE.match(line)
        entry = _entry_of(match["label"], entries) if match else None
        if not match or not entry or not letters(match["phrase"]):
            problems.append(say("word_shape", line=line))
        else:
            words.append(Reading(entry.label, match["phrase"].strip(" '\"`."), split_proofs(match["proof"], evidence)))
    return Readings(tuple(words)), problems


def _places(proof: str, evidence: str) -> list[tuple[str, str]]:
    """근거 구절이 든 문장마다 (구절 앞의 글, 뒤의 글). 띄어쓰기와 부호는 다르게 적어도 되지만 한 문장 안에 있어야 한다."""
    pattern = re.compile(r"[\W_]*".join(map(re.escape, letters(proof))))
    sentences = re.split(r"(?<=[가-힣])\.\s*|\n", evidence)
    return [(sentence[:found.start()], sentence[found.end():]) for sentence in sentences for found in pattern.finditer(sentence)]


def _is_others(before: str) -> bool:
    """구절의 임자가 교사나 다른 학생인가. 구절만 잘라 옮기면 누가 했는지 보이지 않는다."""
    told = list(TEACHER_DID.finditer(before))
    mine = bool(told) and bool(re.search(r"학생[은이]\s", before[:told[-1].start()]))          # "학생은 내가 빼 둔 나사를 받아 놓음"은 학생의 일이다
    return bool(told) and not mine and not STUDENT_TURN.search(before[told[-1].end():]) or bool(OTHER_DID.search(before))


# 맺음에 흔히 쓰는 말. 새 사람, 곳, 물건, 한 일이 아니다
CLOSING_WORDS = re.compile(r"곁|찬찬|상황|주변|주위|둘레|실천|보조|손수|오래|시작|벌인|벌여|매듭|작은|귀하|여기|여긴|자리|지키|지켜|움직|행동|몸|고운|고와|곱|마음|공부|연습|학습|배움|일상|생활|교실|학교|부지런|알뜰|살뜰|야무|듬직|조용|한결|늘\\s|나가|나아|옮기|옮겨|해내|스스|기꺼|힘껏|정성|애쓰|눈에|띄|말보다|일까지|끝까지|끝을|빈|제\\s|몫|온전|바르|어디|어느|어떤|누구|무엇|언제")
_WHERE_NEW = re.compile(r"(?:에서|마다)(?:도|는|만|든|든지)?$")
CLOSING_NEW = 2          # 흔한 말을 빼고도 처음 나온 낱말이 이만큼이면 읽어 낸 말이 아니라 새 사실이다


def _in_closing(word: Reading, entries: list[Entry], skill: str) -> bool:
    return len(word.proofs) > 1 and any(entry.label == word.label and is_behavior(entry.label, skill) and word.phrase in closing_sentence(entry.text) for entry in entries)


def _closing_words(word: Reading, evidence: str, given: dict[str, str]) -> list[str]:
    """맺음에 쓴 말 가운데 메모와 초안에 없고 흔한 말도 아닌 것."""
    return [new for new in unsure_words(word.phrase, f"{word.label}\n{evidence}") if not CLOSING_WORDS.match(new) and _clue_of(new, given) in (None, NONE)]


def closing_problems(readings: Readings, entries: list[Entry], evidence: dict[str, str], reworded: str = "", skill: str = "") -> list[str]:
    """맺음에 섞은 새 사실. 성품을 읽은 말은 받지만 처음 나온 곳이나 한 일("대회에서 이름을 떨친")은 근거 둘을 대도 막는다."""
    problems = []
    for word in readings.words:
        new = _closing_words(word, evidence[word.label], _reworded(reworded)) if _in_closing(word, entries, skill) else []
        if len(new) >= CLOSING_NEW or any(map(_WHERE_NEW.search, new)):
            problems.append(say("word_closing", label=word.label, words=", ".join(new)))
    return problems


def closing_doubts(readings: Readings, entries: list[Entry], evidence: dict[str, str], reworded: str = "", skill: str = "") -> list[str]:
    """맺음에 남은 처음 나온 낱말 하나. 막지 않고 선생님에게 보인다."""
    found = [(word, _closing_words(word, evidence[word.label], _reworded(reworded))) for word in readings.words if _in_closing(word, entries, skill)]
    return [f'맺음 문장의 "{", ".join(new)}"은(는) 초안이나 메모에 없던 말입니다. 실제와 다르면 빼 주세요.' for word, new in found if new]


def without_closing(readings: Readings, entries: list[Entry], skill: str = "") -> Readings:
    """행발의 맺음에 쓴 말을 뺀 것. 여러 장면을 묶어 새로 읽은 말이라 메모의 낱말과 하나씩 이을 수 없다. 근거 둘과 크기는 그대로 본다."""
    ends = {entry.label: closing_sentence(entry.text) for entry in entries if is_behavior(entry.label, skill)}
    return Readings(tuple(word for word in readings.words if len(word.proofs) < 2 or word.phrase not in ends.get(word.label, "")))


def whole_closing(readings: Readings, entries: list[Entry], skill: str = "") -> Readings:
    """맺음의 한 토막에 근거를 둘 넘게 댔으면 맺음 문장 전체를 읽어 낸 말로 본다. 나머지 토막을 새 사실로 돌려보내지 않고, 선생님에게도 문장째 보인다."""
    ends = {entry.label: without_outlook(entry.text)[len(entry.text) - len(closing_sentence(entry.text)):].strip(" .") for entry in entries if is_behavior(entry.label, skill) and closing_sentence(entry.text)}
    words = [replace(word, phrase=ends[word.label]) if len(word.proofs) > 1 and word.phrase in ends.get(word.label, "") else word for word in readings.words]
    return Readings(tuple({(word.label, word.phrase): word for word in words}.values()))


def split_proofs(text: str, evidence: str) -> tuple[str, ...]:
    """` + `로 이은 근거들. 식의 더하기("y = x + 1")가 든 한 구절은 나누지 않는다."""
    whole = text.strip(" '\"`")
    return (whole,) if _places(whole, evidence) else tuple(proof.strip(" '\"`") for proof in JOIN.split(text))


def _proof_problem(word: Reading, evidence: str, given: dict[str, str] | None = None) -> str:
    """근거가 그 학생이 한 일로 적혀 있는가."""
    for proof in word.proofs:
        bare = letters(PRAISE_ONLY.sub("", _JUDGEMENT.sub("", proof)))
        places = _places(proof, evidence)
        done = [before for before, after in places if not NOT_DONE.match(after) and not re.search(r"(?<![가-힣])[안못]\s$", before)]
        undone = ENDS_UNDONE.search(proof.strip(" .")) and not RESTRAINT.search(proof)
        if len(bare) < PROOF_MIN or not done or undone:
            return say("word_proof", label=word.label, proof=proof)
        other = OTHER_FIRST.match(proof)
        if TEACHER_DID.search(proof) or (other and not CLAUSE_TURN.search(other[1])) or all(map(_is_others, done)):
            return say("word_teacher", label=word.label, proof=proof)
        if _is_banned(proof) or _kinds(proof) or is_hidden(proof) or PRIVATE.search(proof):
            return say("word_banned", label=word.label, phrase=word.phrase)
    proofs = " ".join(word.proofs)
    tied = [deed for deed in renamed_deeds(word.phrase, proofs, evidence) if _clue_of(deed, given or {}) not in (None, NONE)]
    if hidden := [fact for fact in new_facts(word.phrase, proofs, evidence) if fact not in tied]:
        return say("word_fact", label=word.label, words=", ".join(hidden))
    return ""


def _size_problem(word: Reading, text: str, memo: str) -> str:
    """말이 근거보다 큰가. 교사가 메모에 적은 말은 막지 않는다."""
    plain = letters(memo)
    grown = [name for name in (*GRADE, *FACTS.findall(word.phrase)) if name in word.phrase and letters(name) not in plain]
    grown += [found[0] for found in VAGUE.finditer(word.phrase) if letters(found[0]) not in plain]
    if grown:
        return say("word_grade", label=word.label, word=grown[0])
    always = next((found[0] for found in ALWAYS.finditer(word.phrase) if letters(found[0]) not in plain), "")
    apart = {letters(proof) for proof in word.proofs}
    apart = {one for one in apart if not any(one != other and one in other for other in apart)}
    if always and len(apart) < 2 and not REPEATED.search(" ".join(word.proofs)):
        return say("word_always", label=word.label, word=always.strip())
    return ""


def word_problems(readings: Readings, entries: list[Entry], evidence: dict[str, str], memo: dict[str, str], reworded: str = "") -> list[str]:
    """교사의 말마다 근거와 크기. evidence는 메모(고침이면 초안도), memo는 교사가 직접 적은 글이다."""
    problems, texts = [], {entry.label: entry.text for entry in entries}
    for word in readings.words:
        if word.phrase not in texts[word.label]:
            problems.append(say("word_phrase", label=word.label, phrase=word.phrase))
            continue
        problems += [found for found in (_proof_problem(word, evidence[word.label], _reworded(reworded)), _size_problem(word, texts[word.label], memo[word.label])) if found][:1]
    for entry in entries:
        problems += [say("word_grade", label=entry.label, word=found[0]) for found in VAGUE_STUDENT.finditer(without(entry.text, readings.of(entry.label))) if letters(found[0]) not in letters(memo[entry.label])]
    return problems


def _endings(entry: Entry, phrases: list[str]) -> set[str]:
    """이 글에서 교사의 말을 맺은 꼴. 한 일만 적은 문장("기록함")은 되풀이되어도 자연스러워 보지 않는다."""
    found = set()
    for start, end in sentence_spans(entry.text):
        sentence = entry.text[start:end].strip(" .\n")
        if not letters(sentence) or not (VIEW_END.search(sentence) or any(sentence.endswith(phrase.rstrip(" .")) for phrase in phrases)):
            continue
        found |= {f"~ {sentence.split()[-1]}"} | ({"~하는 등"} if re.search(r"[가-힣]는\s등\s", sentence) else set())
    return found


def ending_notes(entries: list[Entry], readings: Readings) -> list[str]:
    """여러 학생의 교사의 말이 같은 꼴로 맺어진 것. 막지 않고 알리기만 한다. 한 학생이면 보지 않는다."""
    places: dict[str, list[str]] = {}
    students = {entry.label: entry.student for entry in entries}
    for entry in entries:
        for ending in _endings(entry, readings.of(entry.label)):
            places.setdefault(ending, []).append(students[entry.label])
    enough = max(2, len(set(students.values())) // 4)          # 한 반을 다 쓰면 두셋이 겹치는 것은 자연스럽다
    same = {ending: sorted(set(names)) for ending, names in sorted(places.items()) if len(set(names)) >= enough}
    return [say("word_same", found=", ".join(f'"{ending}" ({", ".join(names)})' for ending, names in same.items()))] if same else []


def without(text: str, phrases: list[str]) -> str:
    """교사의 말을 뺀 글. 사실을 견주는 점검은 이 글을 본다."""
    for phrase in phrases:
        text = text.replace(phrase, " ", 1)
    return text


def allowed(result: dict, entry: Entry, phrases: list[str], skill: str = "") -> dict:
    """근거를 댄 교사의 말에 든 평가어, 뜻을 말하는 꼴("~하려는"), 우리말을 뺀 새 점검 결과. 수와 활동 이름은 그대로 막는다."""
    if not phrases:
        return result
    inside, outside = " ".join(phrases), without(entry.text, phrases)
    closing = " ".join(phrase for phrase in phrases if is_behavior(entry.label, skill) and phrase in closing_sentence(entry.text))
    minds = {spot[0] for shape in (MIND, VALUES, _JUDGEMENT) for spot in shape.finditer(closing)}

    def is_word(found: str) -> bool:
        if found not in outside and found in minds:          # "작은 것도 귀하게 여기는": 장면들을 묶어 읽은 맺음
            return True
        return found in inside and found not in outside and bool(_JUDGEMENT.fullmatch(found) or OTHER_PURPOSES.search(found) or PURPOSE.search(found))

    lint = [issue for issue in result["lint"] if not (issue["code"] == "style" and re.fullmatch(AWKWARD_WORDS, issue["word"].strip()) and issue["word"].strip() in inside and issue["word"].strip() not in outside)]
    return {**result, "lint": lint, "unsupported": [found for found in result["unsupported"] or [] if not is_word(found)]}


def _is_told(sentence: str, memo: str) -> bool:
    """교사가 메모에 적은 평가를 옮긴 문장."""
    return any(found in memo for found in _JUDGEMENT.findall(sentence)) or any(found in memo for found in re.findall(r"감각|안목|마음가짐", sentence))


def _was_written(text: str, start: int, end: int, known: str) -> bool:
    """초안에 꾸미는 말까지 그대로 있던 평가("차분한 자세")인가. 문장의 다른 곳을 고쳤다고 근거를 다시 대게 하지 않는다."""
    before = re.search(r"[가-힣]+\s$", text[:start])
    return bool(before) and f"{before[0]}{text[start:end]}" in known


def untold_problems(entries: list[Entry], readings: Readings, known: dict[str, str]) -> list[str]:
    """근거를 대지 않은 교사의 말. known에 있는 평가(메모, 초안)는 교사의 것이다."""
    problems = []
    for entry in entries:
        rest = without(entry.text, readings.of(entry.label))
        left = [found[0] for start, end in sentence_spans(rest) for found in VIEW.finditer(rest[start:end])
                if not _is_told(rest[start:end], known[entry.label]) and not _was_written(rest, start + found.start(), start + found.end(), known[entry.label]) and rest[start:end].strip() not in known[entry.label]]
        problems += [say("word_untold", label=entry.label, words=", ".join(dict.fromkeys(left)))] if left else []
    return problems


def word_notes(readings: Readings) -> list[str]:
    """교사가 맞는지 볼 말과 근거."""
    if not readings.words:
        return []
    lines = [f"- {word.label}: '{word.phrase}' (근거: {' + '.join(word.proofs)})" for word in readings.words]
    return [f"{TITLE}\n학생이 한 일에서 읽어 낸 말입니다. 선생님이 보신 모습과 다르면 빼거나 고쳐 주세요.\n" + "\n".join(lines)]


def _reworded(body: str) -> dict[str, str]:
    """칸의 줄: `- 결을: 나무판에 난 줄무늬`. 대지 못하면 `- 포스터: 없음`."""
    pairs = [re.split(r"\s*[:：=]\s*", line.strip().removeprefix("- "), maxsplit=1) for line in body.splitlines() if line.strip()]
    return {pair[0].strip(" `'\""): pair[1].strip(" `'\".") for pair in pairs if len(pair) == 2}


def _clue_of(word: str, given: dict[str, str]) -> str | None:
    """이 낱말에 댄 메모 구절. "재료의 결을"로 묶거나 조사를 빼고 적어도 되지만, 낱말을 줄이거나 구절을 비우면 대지 않은 것이다."""
    bare = TAIL.sub("", word)
    return next((clue for name, clue in given.items() if clue and any(part == word or TAIL.sub("", part) == bare for part in name.split())), None)


def _is_quoted(clue: str, evidence: str) -> bool:
    """메모에 글자 그대로 있는 구절인가. 두 문장에 걸쳐도 되고, 한 글자면 홀로 선 낱말("해를"의 해)이어야 한다."""
    if len(letters(clue)) > 1:
        return letters(clue) in letters(evidence)
    return bool(clue) and bool(re.search(rf"(?<![가-힣]){re.escape(clue)}(?:을|를|이|가|은|는|의|에|로|와|과|도)?(?![가-힣])", evidence))


def _clues(body: str, readings: Readings, evidence: dict[str, str]) -> list[tuple[Reading, dict[str, str | None]]]:
    """교사의 말마다, 메모에 없는 낱말과 거기에 댄 구절."""
    given, found = _reworded(body), []
    for word in readings.words:
        known = evidence[word.label]
        new = unsure_words(word.phrase, f"{word.label}\n{known}")          # 사람, 곳, 때도 묻는다. 맞다고 답해도 교사가 본다
        deeds = [deed for deed in renamed_deeds(word.phrase, " ".join(word.proofs), known) if _clue_of(deed, given) not in (None, NONE)]
        found.append((word, {one: _clue_of(one, given) for one in [*new, *deeds]}))
    return found


def link_questions(body: str, readings: Readings, evidence: dict[str, str]) -> list[Question]:
    """바꿔 쓴 말로 이은 짝마다 되물을 것. 구절이 메모에 있어도 뜻이 다를 수 있다."""
    found = [(word, {new: clue for new, clue in clues.items() if clue and clue != NONE and _is_quoted(clue, evidence[word.label])}) for word, clues in _clues(body, readings, evidence)]
    return [link_question(word.label, word.phrase, clues) for word, clues in found if clues]


def reworded_problems(body: str, readings: Readings, evidence: dict[str, str]) -> list[str]:
    """메모에 없는 낱말마다 어느 구절을 바꿔 쓴 것인지 댔는가. 대지 못한다고 적은 말은 교사에게 간다."""
    problems = []
    for word, clues in _clues(body, readings, evidence):
        if missing := [new for new, clue in clues.items() if clue is None]:
            problems.append(say("reword_missing", label=word.label, phrase=word.phrase, words=", ".join(missing)))
        wrong = dict.fromkeys(clue for clue in clues.values() if clue and clue != NONE and not _is_quoted(clue, evidence[word.label]))
        problems += [say("reword_clue", label=word.label, clue=clue) for clue in wrong]
    return problems


def doubt_notes(entries: list[Entry], readings: Readings, evidence: dict[str, str], reworded: str = "") -> list[str]:
    """도구도 쓴 쪽도 메모와 잇지 못한 말. 교사가 보고 정한다."""
    given, lines = _reworded(reworded), []
    for word in readings.words:
        new = [found for found in unsure_words(word.phrase, f"{word.label}\n{evidence[word.label]}") if must_be_asked(found, word.phrase) or _clue_of(found, given) in (None, NONE)]
        lines += [f'- {word.label}: "{word.phrase}"의 {", ".join(new)} (메모에 없는 말입니다)'] if new else []
        lines += [f'- {word.label}: "{word.phrase}" (근거로 댄 일에서 이 능력이 읽히는지 보아 주세요)'] if lacks_thought(word.phrase, " ".join(word.proofs)) else []
    # 단서를 되풀이해 싣지 않고 자리만 알린다
    places = [(entry, number, phrase.split()[-1]) for entry in entries for number, (start, end) in enumerate(sentence_spans(entry.text), 1) for phrase in peer_doubts(entry.text[start:end])]
    lines += dict.fromkeys(f"- {entry.label}: 문장 {number}에서 '{person}'을 꾸민 말 (다른 학생이 누구인지 드러나는 말일 수 있습니다)" for entry, number, person in places)
    return [f"{DOUBT_TITLE}\n실제와 다르거나 누구인지 드러나면 그 말을 빼 주세요.\n" + "\n".join(lines)] if lines else []


def saved_words(text: str, label: str, sentence: str, evidence: str) -> list[str]:
    """저장한 답변이 근거와 함께 밝힌 교사의 말. 저장한 뒤 고쳤을 수 있어 근거를 다시 대조한다."""
    words = [Reading(label, found["phrase"], split_proofs(found["proof"], evidence)) for found in NOTE.finditer(text) if letters(found["label"]) == letters(label)]
    return [word.phrase for word in words if word.phrase in sentence and not _proof_problem(word, evidence) and not _size_problem(word, sentence, evidence)]
