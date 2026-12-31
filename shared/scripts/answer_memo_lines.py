"""메모 줄 가운데 문장에도 물음에도 뺀 내용에도 없는 대목을 찾는다 (answer_record_build.py가 부름). 표준 라이브러리만 쓴다.

"왜 했는지를 빠뜨리지 않는다"는 규칙이 있는데도 세 바퀴 내내 까닭이 되는 구절이 소리 없이 빠졌다 (2026-12-30 새 학생 31 "기포가 너무 적게 나와").
뼈대 칸에 넣지 않은 나머지 줄을 본다. 빼는 갈래는 answer_scene.py가 정한다."""
from __future__ import annotations

import re
import unicodedata
from typing import NamedTuple

from answer_evidence import other_lines
from record_lint import lint
from record_memo import _CRITERION_LABEL as CRITERION, memo_of

MIN_RUN = 3                  # 잇달아 쓰이지 않은 낱말이 이만큼이면 알린다
MIN_LINE_SHARE = 0.6         # 짧은 줄은 낱말의 이만큼이 쓰이지 않았으면 알린다
MAX_TOLD = 20
QUOTES = re.compile(r"[\"“”]")
STEM = 2
WORD = re.compile(r"[가-힣A-Za-z0-9.]*[가-힣A-Za-z0-9]")
# 뜻을 가르지 않는 말. 바꿔 쓰거나 덜어도 사실이 빠진 것이 아니다
COMMON = re.compile(r"(?:학생[A-Z]*\d*|[A-Z]|[초중고][1-6]|본인|자기|우리|이거|그거|이것|그것|처음|나중|직접|스스로|먼저|다시|같이|함께|계속|정말|아주|매우|너무|조금|그래서|그리고|그런데|하지만|"
                    r"활동|수업|시간|있|없|했|한다|함|하고|하자|하는|해서|하며|됨|되|봄|보고|라고|이라고|것|때|중|및|등|더|잘|또|각|좀)[가-힣]{0,2}")
TAIL = re.compile(r"(?<=[가-힣A-Za-z0-9])(?:이라고|라고|에서는|에서|에게|으로|부터|까지|처럼|보다|마다|이나|하고|은|는|이|가|을|를|의|에|도|만|와|과|로|게|음|어|아|고|던|며|자|기|서|면)$")
# 교사가 누가 했는지 모른다고 스스로 적은 줄 (새 학생 81, 83, 87)
WHO_UNKNOWN = re.compile(r"누(?:가|구|군)[^.\n]{0,15}(?:모르|모름|안\s|못|않|불분명|확실|메모에\s?없|기록에\s?없)|사람이\s(?:메모|기록)에\s?없")
UNKNOWN = re.compile(r"(?:아직|따로)?\s?(?:모름|못\s?(?:봄|보았|봤)|안\s?(?:물|봄|봤)|묻지\s?않|물어보지\s?않|세지\s?않|확인\s?(?:못|안)|본\s?적\s?없|적지\s?않)")
HEADING = re.compile(r"^\s*(?:#|(?:교과\s?)?(?:세특|자율|동아리|진로|봉사|행동특성|행특|창체)[^.]{0,30}(?:초|중|고)\s?[1-6]|\[[^\]]*\]\s*$|학생\s?[A-Z]+\d*\s*[:：]?\s*$|교사\s?답\s*[:：]?\s*$)")
# 까닭이나 판단일 수 있는 대목. 먼저 보인다
WHY = re.compile(r"나와|나오|않아|없어|많아|적어|달라|[해아어여워려돼켜겨쳐져혀커]서|때문|이유|까닭|[가-힣]니까|보고|듣고|읽고|궁금|왜|판단|결론|생각|고민|말함|말했|\"|“|대신|바꾸|바꿔|제안|하자|자고")
HIDDEN = ("prohibited", "negative")
# 전해 들은 말, 남의 사정, 성격의 부족. 문장 점검에 걸리지 않아도 답변에 옮겨 적지 않는다
SENSITIVE = re.compile(r"선생님[^.\n]{0,30}(?:말로|말씀|하셨|전함|전해|들음)|(?:친구|짝|모둠원|조원|동생)[^.\n]{0,20}(?:때문|아파|아프|빠[지짐져]|늦|못|안\s)|"
                       r"말수|힘들|아프|아파|지친|피곤|졸|떠들|투덜|귀찮|주의를|꾸중|혼나|혼남|집(?:이|에서|안)|식구|형편")
# 까닭을 말하고 끝나는 구절의 끝말: "기포가 너무 적게 나와", "글씨가 작아서", "줄이 끊기자"
CLAUSE = re.compile(r"(?:나와|[가-힣](?:아|어|여|해|워|려|돼|라|켜|겨|쳐|져|혀|와|커|나)서|[가-힣](?:니까|는데|은데|길래)|때문에|[가-힣]자|보고|듣고|읽고|알고|알아채고|깨닫고|발견하고)(?=[\s,])")
MIN_CLAUSE = 2
# "다음 날 봐도 거의 안 녹음": 뜻대로 되지 않은 결과는 낱말이 짧아도 방법을 바꾼 까닭이다 (새 학생 41)
FELL_SHORT = re.compile(r"(?:거의|하나도|전혀)\s(?:[가-힣]+\s)?(?:안|못)\s[가-힣]+|(?:거의|하나도|전혀)\s[가-힣]+지\s않")
SHORT_TOLD = re.compile(r"거의|지\s?않|못")
SAME = {"까닭": "원인", "이유": "원인"}          # 문장 점검이 "까닭"을 막아 바꿔 쓴다 (새 학생 67)
# "여섯 개만 함": 준비한 것보다 적게 한 범위. 빠지면 다 한 것처럼 읽힌다 (새 학생 65)
ONLY = re.compile(r"(?:\d+|한|두|세|네|다섯|여섯|일곱|여덟|아홉|열)\s?(?:개|번|명|문제|쪽|가지)만(?=\s)")
MIN_MEANING = 3              # "질문 3회", "고1 수학"처럼 뜻 있는 낱말이 이보다 적은 토막은 알리지 않는다


class Missed(NamedTuple):
    """쓰이지 않은 대목. phrase는 메모 글 그대로."""
    phrase: str
    line: str
    is_why: bool


def _stem(word: str) -> str:
    bare = TAIL.sub("", word)
    return SAME.get(bare[:STEM], bare[:STEM])


def _stems(text: str) -> frozenset[str]:
    return frozenset(filter(None, map(_stem, WORD.findall(unicodedata.normalize("NFC", text)))))


def _is_used(word: str, used: frozenset[str]) -> bool:
    return bool(COMMON.fullmatch(word)) or _stem(word) in used


def _longest_run(words: list[re.Match], used: frozenset[str]) -> tuple[int, int, int]:
    """(뜻 있는 낱말 수, 시작, 끝). 흔한 말은 이어 주기만 하고 세지 않는다."""
    best, count, start, end = (0, 0, 0), 0, 0, 0
    for match in words:
        if COMMON.fullmatch(match.group()):
            continue
        if _stem(match.group()) in used:
            count = 0
            continue
        start = match.start() if not count else start
        count, end = count + (len(TAIL.sub("", match.group())) > 1), match.end()          # "두 명이", "둘 다"는 세지 않는다
        best = max(best, (count, start, end), key=lambda run: run[0])
    return best


def _reason_clause(line: str, used: frozenset[str]) -> str:
    """쓰이지 않은 까닭 구절. 물음이나 문장에 옆 낱말이 있어도 까닭 자체가 빠졌으면 알린다 (새 학생 31)."""
    start = 0
    for match in CLAUSE.finditer(line):
        clause = line[start:match.end()].strip(" ,")
        start = match.end()
        meaning = [word for word in WORD.findall(clause) if not COMMON.fullmatch(word)]
        unused = [word for word in meaning if not _is_used(word, used)]
        if len(unused) >= MIN_CLAUSE and len(unused) * 2 >= len(meaning):
            return clause
    return ""


def _missed_in(line: str, used: frozenset[str], text: str, written: frozenset[str]) -> Missed | None:
    """used는 물음까지 넣은 낱말, written은 물음을 뺀 낱말. 까닭은 물음에만 있으면 빠진 것으로 본다."""
    if (short := FELL_SHORT.search(line)) and not SHORT_TOLD.search(text):
        return Missed(short.group(), line, True)
    if (only := ONLY.search(line + " ")) and not re.search(only[0][:-1].replace(" ", r"\s?"), text):
        return Missed(only[0], line, True)
    words = list(WORD.finditer(line))
    meaning = [word for word in words if not COMMON.fullmatch(word.group())]
    if sum(len(TAIL.sub("", word.group())) > 1 for word in meaning) < MIN_MEANING:
        return None
    unused = [word for word in meaning if not _is_used(word.group(), used)]
    count, start, end = _longest_run(words, used)
    if len(unused) >= MIN_LINE_SHARE * len(meaning) and len(unused) > 1:
        phrase = line
    elif count >= MIN_RUN:
        phrase = line[start:end]
    elif clause := _reason_clause(line, written):
        return Missed(clause, line, True)
    else:
        return None
    return Missed(phrase.strip(), line, bool(WHY.search(phrase)))


def _memo_lines(memo: str) -> list[str]:
    """문장에 쓰였는지 볼 줄. 교사가 모른다고 적은 줄은 뺀다."""
    return [piece for piece in all_lines(memo) if not UNKNOWN.search(piece) and not WHO_UNKNOWN.search(piece)]


def all_lines(memo: str) -> list[str]:
    lines = [re.sub(r"^\s*(?:(?:[-*•]|\d{1,2}[.)])\s*|(?:학생\s?[A-Z]+\d*|교사\s?답)\s*[:：]\s*)+", "", line).strip() for line in unicodedata.normalize("NFC", memo).splitlines()]
    pieces = [piece.strip() for line in lines if not HEADING.match(line) and not CRITERION.search(line)
              for piece in re.split(r"\s/\s|(?<=[가-힣]\.)\s+", line)]
    return [piece for piece in pieces if piece]


def _is_banned(phrase: str) -> bool:
    """기재 금지 내용. 부정적으로 보이는 말은 저절로 넘기지 않는다: 활동이 뜻대로 되지 않은 상황은 부족이 아니라 까닭이다 (새 학생 31)."""
    return any(issue["code"] == "prohibited" for issue in lint(phrase))


def is_hidden(phrase: str) -> bool:
    """기재할 수 없거나 부정적으로 읽히는 구절. 답변에 그대로 다시 적지 않는다 (공통 규칙 4장)."""
    return bool(SENSITIVE.search(phrase)) or any(issue["code"] in HIDDEN for issue in lint(phrase))


def _own_memo(memo: str, label: str, names: dict[str, str]) -> str:
    """이 학생의 줄과 함께한 줄."""
    student = re.match(r"학생\s?[A-Z]+\d*", label.strip())
    own = other_lines(memo, re.sub(r"\s", "", student.group()), names)[1] if student else memo
    if not student:
        return memo_of(own, label)
    mark = re.sub(r"\D*?(?=[A-Z])", "", student.group(), count=1)
    others = re.compile(rf"(?:^|(?<=[.\n]))[ \t]*학생\s?(?!{mark}(?![A-Z\d]))[A-Z]+\d*(?:[은는이가]|\s*[:：])[^.\n]*\.?", re.M)          # "학생B는 …" 토막
    return others.sub(lambda found: found[0] if re.search(rf"학생\s?{mark}(?![A-Z\d])", found[0]) else "", memo_of(own, label))


def missed(memo: str, sentences: list[tuple[str, str]], told: str, left_out: bool, names: dict[str, str] | None = None, asked: str = "") -> list[Missed]:
    """sentences는 (이름표, 문장). told는 '쓰지 않은 메모'의 글, asked는 물음. left_out은 뺀 내용을 종류로 알렸는가."""
    found: list[Missed] = []
    memos = [_memo_lines(_own_memo(memo, label, names or {})) for label, _ in sentences]
    whole = "\n".join([told, *(text for _, text in sentences)])
    everyone = _stems(f"{whole}\n{asked}")          # 함께 쓰는 줄은 한 학생에게만 쓰였어도 쓰인 것이다
    for (_, text), own in zip(sentences, memos):
        mine = _stems(f"{text}\n{told}\n{asked}")
        lines = []
        for line in own:
            shared = sum(line in other for other in memos) > 1
            said = whole if shared else f"{text}\n{told}"
            one = _missed_in(line, everyone if shared else mine, said, _stems(said))
            lines += [one] if one else []
        found += [one for one in lines if one not in found and not (left_out and _is_banned(one.line))]
    return sorted(found, key=lambda one: not one.is_why)[:MAX_TOLD]


def _plain(text: str) -> str:
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFC", text))
