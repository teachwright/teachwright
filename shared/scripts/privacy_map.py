"""명단으로 실명을 가명(학생A)으로 바꾸고, 결과 글의 가명을 다시 실명으로 되돌린다.

교사 PC 작업 폴더에서만 쓴다. 명단(실명과 가명 대조표)과 실명이 든 글은 대화에 올리지 않는다.
에이전트는 파일 경로만 넘기고 명단, 원문, 되돌린 파일을 열지 않는다. 그래서 이 스크립트는
실명을 화면에 찍지 않는다: 찾은 곳은 종류와 줄·칸 번호만 알리고, 되돌린 글은 -o 파일로만 쓴다.

명단 파일 (UTF-8 또는 메모장 기본 인코딩, 쉼표나 탭으로 구분, '#' 줄과 '이름,가명' 머리줄은 건너뜀):
    홍길동,학생A
    김철수,학생B
    남궁민수,학생C,민수     # 셋째 칸(선택): 글에서 부르는 이름. 주면 성을 뺀 이름 대신 이것을 바꾼다
가명은 '학생A', '학생AB'처럼 '학생' + 영문 대문자로 쓴다.

처리 방식:
    - 긴 이름부터 바꾼다. 성을 뺀 이름(길동)도 바꾼다. 네 글자 이름이 두 글자 성(남궁·제갈·선우·황보 등)으로
      시작하면 두 글자를 성으로 뗀다. 세 글자 이름은 한 글자 성으로 본다 (다르면 셋째 칸에 부르는 이름을 적는다).
    - 세 글자 이상 실명 전체(성+이름)는 앞뒤에 무엇이 오든 늘 바꾼다. 두 글자 실명(이수)은 낱말과 겹치기 쉬워
      성을 뺀 이름과 같은 경계 규칙을 쓴다. 성과 이름 사이에 빈칸이 있는 꼴(홍 길동은)도 낱말 경계이면 실명으로 바꾼다.
    - 성을 뺀 이름·부르는 이름은 뒤 글자가 조사·'이다'의 꼴(이·가·은·는·을·를·로·라·예요·였·다·네 등)이거나
      한글이 아닐 때만 바꾼다. 이름 뒤에 다른 한글이 이어지면(하늘색, 전진함, 학점을 이수함) 낱말의 일부일 수 있어 바꾸지 않고 '확인 필요'로 알린다.
      성을 뺀 이름 앞 글자가 한글이면(밤하늘) 낱말의 일부로 보고 알리지도 않는다.
    - 짧은 조사(나·다·도·만·야·아·같이)는 뒤가 한글이 아니거나 겹쳐 붙는 조사(은·는·을·를·의·도·이·요)일 때만 조사로 본다
      (하늘다람쥐·하늘나라는 알리기만). 흔한 낱말 이름 뒤 '같이'(한결같이)도 알리기만 한다.
      줄임말 인(이는)·일(이를)은 받침 있는 이름 뒤에서 다음 글자가 한글이 아닐 때만 바꾼다(하늘인 발표, 하늘일정은 알림).
    - 흔한 낱말과 겹치는 이름(보람, 하늘 등)은 바꾸되 check 에서 '흔한 낱말과 겹침'으로 따로 알린다.
    - 성을 뺀 이름으로 바꾼 가명 뒤에는 보이지 않는 표시(U+2060 WORD JOINER)를 붙인다. 되돌릴 때 이 표시가 있으면
      성 없이 원래 글자로 돌아온다 ("보람을 느낌"이 "이보람을 느낌"으로 바뀌지 않게).
    - 성을 뺀 이름이 두 학생에게 같으면 누구인지 정할 수 없으므로 '[이름 확인 필요]'로 가린다.
    - 주민등록번호, 전화번호, 학번(앞뒤에 '학번·반·번'이 있는 5~6자리 수)도 가린다. 이것들은 되돌리지 않는다.

사용법:
    python privacy_map.py check --roster 명단.csv 글.txt                     # 남은 실명·번호의 종류와 자리만
    python privacy_map.py hide --roster 명단.csv 글.txt -o 가명글.txt
    # -o 없이 hide 하면 가명 글을 화면에 내되, '확인 필요' 이름이 남아 있으면 화면에 내지 않고 종료 코드 1
    python privacy_map.py restore --roster 명단.csv 가명글.txt -o 실명글.txt  # -o 필수, 화면에 실명을 찍지 않음
종료 코드: 0 성공(check는 찾은 것 없음), 1 check에서 찾음·hide 뒤에도 남음·restore 에서 못 되돌린 가명, 2 입력 오류.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

from neis_bytes import decode_text, read_text

WJ = "⁠"                     # 보이지 않는 표시: 성을 뺀 이름에서 온 가명
PSEUDO = re.compile(r"^학생[A-Z]+$")
PSEUDO_IN_TEXT = re.compile(r"학생[A-Z]+" + WJ + "?")
HANGUL = re.compile(r"[가-힣]")
MIN_SHORT_NAME = 2                # 성을 뺀 이름이 이보다 짧으면(한 글자) 바꾸지 않음
MIN_ALWAYS_NAME = 3               # 이 길이 이상의 실명 전체는 앞뒤 글자와 상관없이 늘 바꿈 (두 글자 실명 '이수'는 '이수함'과 겹침)
AMBIGUOUS = "[이름 확인 필요]"
MASKS = {"phone": "[전화번호 가림]", "stuno": "[학번 가림]", "rrn": "[주민번호 가림]", "ambiguous": AMBIGUOUS}
KIND_LABELS = {"name": "실명", "short": "성을 뺀 이름", "ambiguous": "여러 학생과 같은 이름",
               "common": "흔한 낱말과 겹치는 이름(바꿈, 확인 필요)", "unsure": "낱말 안의 이름 꼴(바꾸지 않음, 확인 필요)",
               "rrn": "주민등록번호", "phone": "전화번호", "stuno": "학번"}
NUMBER_PATTERNS = (
    # 가운데 공백은 몇 칸까지만 본다 (\s* 를 겹쳐 쓰면 긴 공백에서 시간이 제곱으로 는다)
    ("rrn", re.compile(r"(?<!\d)\d{6}[ \t]{0,3}-?[ \t]{0,3}[1-8]\d{6}(?!\d)")),
    ("phone", re.compile(r"(?<!\d)(?:01[016789]|02|0[3-6][1-5]|070)[- .]?\d{3,4}[- .]?\d{4}(?!\d)")),
    ("stuno", re.compile(r"(?<!\d)\d{5,6}(?!\d)")),
)
STUNO_CONTEXT = re.compile(r"학번|학생\s*번호|반|번")
STUNO_BEFORE, STUNO_AFTER = 18, 12   # 학번 앞뒤로 이만큼의 글자에서 '학번·반·번'을 찾는다
HEADER_WORDS = {"이름", "실명", "name", "성명"}
COMPOUND_SURNAMES = {"남궁", "제갈", "선우", "황보", "독고", "사공", "서문", "동방", "을지", "어금", "망절", "소봉", "장곡"}
# 성을 뺀 이름 뒤에 오면 이름으로 보는 말 (조사, 서술격 '이다'의 꼴, 부르는 말). 앞부분이 맞으면 된다
# (이 → 이가·이는·이에요·이었다·이다, 로 → 로서·로써, 라 → 라는·라고, 께 → 께서, 입 → 입니다).
PARTICLES = ("이", "가", "은", "는", "을", "를", "의", "와", "과", "에", "도", "만", "랑", "하고", "아", "야", "께",
             "한테", "더러", "처럼", "같이", "보다", "마저", "조차", "부터", "까지", "나", "님", "씨", "군", "양",
             "로", "으로", "라", "예요", "였", "네", "다", "입")
# 낱말 첫 글자와 우연히 맞기 쉬운 짧은 조사: 뒤가 한글이 아니거나 또 다른 조사일 때만 조사로 본다 (하늘다람쥐, 하늘도서관)
STRICT_PARTICLES = frozenset({"나", "다", "도", "만", "야", "아", "같이"})
CONTRACTED_PARTICLES = ("인", "일")   # '이는'·'이를'의 줄임. 받침 있는 이름 뒤에서만
# 짧은 조사 뒤에 겹쳐 붙는 조사 (철수만은, 철수도요). '라'처럼 낱말을 잇기 쉬운 것은 뺀다 (하늘나라)
STACKED_PARTICLES = ("은", "는", "을", "를", "의", "도", "이", "요")
# 흔한 낱말과 겹쳐 바꾼 곳을 확인해야 하는 이름 (성을 뺀 꼴 또는 부르는 이름)
COMMON_WORD_NAMES = {"하늘", "보람", "전진", "이수", "사랑", "소망", "기쁨", "나라", "바다", "가람", "마루", "슬기", "한결",
                     "한별", "아름", "다운", "은혜", "지혜", "진실", "우주", "미래", "희망", "평화", "정의", "수정", "소리",
                     "노을", "구름", "새봄", "하나", "한울", "누리", "다솜", "단비", "빛나", "미소", "진주", "보배", "영광",
                     "승리", "성실", "용기", "자유", "행복", "은총", "우람", "나래", "동산", "사과", "보석", "한빛", "가을",
                     "여름", "겨울", "이슬", "새롬", "초롱", "샘", "온유", "현명", "정직", "충만", "인내"}
# 되돌릴 때 알아보지 못하는 가명 꼴: '학생 A', '학생a', 전각 '학생Ａ' (명단에 있는 가명과 맞는 것만 센다)
MALFORMED_PSEUDO = re.compile(r"학생(?:\s+[A-Za-zＡ-Ｚａ-ｚ]+|[a-zＡ-Ｚａ-ｚ][A-Za-zＡ-Ｚａ-ｚ]*|[A-Z]+[a-zＡ-Ｚａ-ｚ][A-Za-zＡ-Ｚａ-ｚ]*)")


class RosterError(ValueError):
    """명단 파일 오류. 메시지에 이름을 넣지 않는다."""


def short_name(name: str) -> str:
    """성을 뺀 이름. 네 글자 이상이고 두 글자 성으로 시작하면 두 글자를 뗀다."""
    if len(name) >= 4 and name[:2] in COMPOUND_SURNAMES:
        return name[2:]
    return name[1:]


def called_name(entry: tuple) -> str:
    """글에서 부르는 이름: 명단 셋째 칸이 있으면 그것, 없으면 성을 뺀 이름."""
    return entry[2] if len(entry) > 2 else short_name(entry[0])


def load_roster(text: str) -> list[tuple]:
    """명단 글을 (실명, 가명) 또는 (실명, 가명, 부르는 이름) 목록으로. 오류 메시지는 줄 번호만 알린다."""
    roster, names, pseudos = [], set(), set()
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        cells = [cell.strip() for cell in re.split(r"[,\t]", line)]
        if len(cells) < 2 or not cells[0] or not cells[1]:
            raise RosterError(f"명단 {number}번째 줄: '실명,가명' 두 칸이 필요합니다")
        if not roster and cells[0].lower() in HEADER_WORDS:
            continue
        name, pseudo = cells[0], cells[1]
        called = cells[2] if len(cells) > 2 else ""
        if not PSEUDO.match(pseudo):
            raise RosterError(f"명단 {number}번째 줄: 가명은 '학생A'처럼 '학생' + 영문 대문자로 써 주세요")
        if called and (len(called) < MIN_SHORT_NAME or not HANGUL.match(called)):
            raise RosterError(f"명단 {number}번째 줄: 셋째 칸(부르는 이름)은 두 글자 이상 한글로 써 주세요")
        if name in names:
            raise RosterError(f"명단 {number}번째 줄: 앞줄과 같은 실명이 있습니다. 동명이인은 글에서 누구인지 가릴 수 없으니 "
                              "한 사람만 명단에 두고, 두 학생의 글은 파일을 나눠 따로 바꿔 주세요")
        if pseudo in pseudos:
            raise RosterError(f"명단 {number}번째 줄: 앞줄과 같은 가명이 있습니다. 학생마다 다른 가명을 써 주세요")
        names.add(name)
        pseudos.add(pseudo)
        roster.append((name, pseudo, called) if called else (name, pseudo))
    if not roster:
        raise RosterError("명단에 학생이 없습니다")
    return roster


def _name_table(roster: list[tuple]) -> list[tuple[str, str, str]]:
    """(찾을 말, 바꿀 말, 종류) 목록. 긴 말부터."""
    table = {entry[0]: (entry[1], "name") for entry in roster}
    shorts: dict[str, list[str]] = {}
    for entry in roster:
        short = called_name(entry)
        if len(short) >= MIN_SHORT_NAME and short not in table:
            shorts.setdefault(short, []).append(entry[1])
    for short, pseudos in shorts.items():
        if len(pseudos) > 1:
            table[short] = (AMBIGUOUS, "ambiguous")
        else:
            table[short] = (pseudos[0] + WJ, "common" if short in COMMON_WORD_NAMES else "short")
    return sorted(((k, v, kind) for k, (v, kind) in table.items()), key=lambda row: -len(row[0]))


def _spaced_names(roster: list[tuple]) -> list[tuple[re.Pattern, str]]:
    """성과 이름 사이에 빈칸이 있는 실명 꼴(홍 길동, 남궁 민수)과 바꿀 가명."""
    rows = []
    for entry in roster:
        given = short_name(entry[0])
        surname = entry[0][:len(entry[0]) - len(given)]
        if surname and len(given) >= MIN_SHORT_NAME:
            rows.append((re.compile(re.escape(surname) + r"[ \t]{1,3}" + re.escape(given)), entry[1]))
    return rows


def _boundary_after(text: str, at: int) -> bool:
    """at 자리가 글 끝, 한글이 아닌 글자, 또는 겹쳐 붙는 조사의 시작인지."""
    return at >= len(text) or not HANGUL.match(text[at]) or text.startswith(STACKED_PARTICLES, at)


def _has_final_consonant(word: str) -> bool:
    """마지막 글자에 받침이 있는지 (한글 음절만)."""
    last = word[-1:]
    return bool(HANGUL.match(last)) and (ord(last) - 0xAC00) % 28 != 0


def _particle_fits(text: str, end: int, particle: str, word: str) -> bool:
    """이름 word 뒤 end 자리의 particle 을 조사로 볼지. 짧은 조사는 낱말 첫 글자와 우연히 맞기 쉬워 뒤를 더 본다."""
    if particle == "같이" and word in COMMON_WORD_NAMES:
        return False                       # 한결같이·하나같이: 한 낱말일 수 있어 알리기만 한다
    if particle in STRICT_PARTICLES:
        return _boundary_after(text, end + len(particle))
    return True


def _ends_word(text: str, end: int, word: str = "") -> bool:
    """이름 word 뒤가 낱말의 끝인지: 글 끝, 한글이 아닌 글자, 조사·부르는 말."""
    if end >= len(text) or not HANGUL.match(text[end]):
        return True
    if any(text.startswith(p, end) and _particle_fits(text, end, p, word) for p in PARTICLES):
        return True
    # 줄임말 인(이는)·일(이를): 받침 있는 이름 뒤에서 다음 글자가 한글이 아닐 때만 (하늘일정·하늘인사는 낱말)
    if text[end] in CONTRACTED_PARTICLES and _has_final_consonant(word):
        return end + 1 >= len(text) or not HANGUL.match(text[end + 1])
    return False


def scan(text: str, roster: list[tuple[str, str]]) -> list[dict]:
    """글에서 실명과 번호의 자리. [{"type", "index", "length", "replace"}] (자리 순)."""
    hits: list[dict] = []
    taken: list[tuple[int, int]] = []

    def add(kind: str, index: int, length: int, replace: str) -> None:
        if any(index < b and index + length > a for a, b in taken):
            return
        hits.append({"type": kind, "index": index, "length": length, "replace": replace})
        taken.append((index, index + length))

    for pattern, replace in _spaced_names(roster):
        for match in pattern.finditer(text):   # 빈칸 꼴은 낱말 경계일 때만 ('이 수정함'처럼 띄어 쓴 낱말 제외)
            before = text[match.start() - 1] if match.start() else ""
            if not HANGUL.match(before) and _ends_word(text, match.end(), match.group()):
                add("name", match.start(), len(match.group()), replace)
    for word, replace, kind in _name_table(roster):
        at = text.find(word)
        while at != -1:
            starts_word = not HANGUL.match(text[at - 1] if at else "")
            always = kind == "name" and len(word) >= MIN_ALWAYS_NAME   # 세 글자 이상 실명 전체는 늘 바꾼다
            if always or (starts_word and _ends_word(text, at + len(word), word)):
                add(kind, at, len(word), replace)
            elif starts_word or kind == "name":
                add("unsure", at, len(word), text[at:at + len(word)])   # 바꾸지 않고 알리기만 한다
            at = text.find(word, at + len(word))
    for kind, pattern in NUMBER_PATTERNS:
        for match in pattern.finditer(text):
            around = text[max(0, match.start() - STUNO_BEFORE):match.end() + STUNO_AFTER]
            if kind == "stuno" and not STUNO_CONTEXT.search(around):
                continue
            add(kind, match.start(), len(match.group()), MASKS[kind])
    return sorted(hits, key=lambda hit: hit["index"])


def pseudonymize(text: str, roster: list[tuple[str, str]]) -> str:
    for hit in reversed(scan(text, roster)):
        if hit["type"] == "unsure":
            continue
        text = text[:hit["index"]] + hit["replace"] + text[hit["index"] + hit["length"]:]
    return text


def restore(text: str, roster: list[tuple]) -> str:
    """가명을 실명으로. 보이지 않는 표시가 붙은 가명은 부르는 이름(성을 뺀 이름)으로 돌린다. 명단에 없는 가명은 그대로."""
    entries = {entry[1]: entry for entry in roster}

    def back(match: re.Match) -> str:
        found = match.group()
        pseudo = found.rstrip(WJ)
        if pseudo not in entries:
            return found
        return called_name(entries[pseudo]) if found.endswith(WJ) else entries[pseudo][0]

    return PSEUDO_IN_TEXT.sub(back, text)


def restore_counts(text: str, roster: list[tuple]) -> dict[str, int]:
    """되돌리기 전 글의 가명 수: 표시가 붙은 것(marked), 표시 없이 실명 전체로 돌릴 것(unmarked),
    명단의 가명인데 꼴이 바뀌어 되돌리지 못하는 것(malformed: '학생 A', '학생a', 전각 '학생Ａ')."""
    pseudos = {entry[1] for entry in roster}
    found = [match.group() for match in PSEUDO_IN_TEXT.finditer(text) if match.group().rstrip(WJ) in pseudos]
    malformed = 0
    for match in MALFORMED_PSEUDO.finditer(text):
        if unicodedata.normalize("NFKC", re.sub(r"\s+", "", match.group())).upper() in pseudos:
            malformed += 1
    marked = sum(1 for item in found if item.endswith(WJ))
    return {"marked": marked, "unmarked": len(found) - marked, "malformed": malformed}


def _where(text: str, index: int) -> str:
    line = text.count("\n", 0, index) + 1
    column = index - (text.rfind("\n", 0, index) + 1) + 1
    return f"{line}줄 {column}칸"


def report(text: str, hits: list[dict]) -> str:
    """찾은 것의 종류와 자리만 (찾은 글자는 쓰지 않는다)."""
    if not hits:
        return "실명·번호를 찾지 못함 (명단에 없는 이름, 별명, 사진 속 이름은 이 도구가 찾지 못합니다)"
    lines = [f"찾은 것 {len(hits)}곳"]
    lines += [f"- {KIND_LABELS[hit['type']]}: {_where(text, hit['index'])}" for hit in hits]
    return "\n".join(lines)


def _counts(hits: list[dict]) -> str:
    totals: dict[str, int] = {}
    for hit in hits:
        totals[KIND_LABELS[hit["type"]]] = totals.get(KIND_LABELS[hit["type"]], 0) + 1
    return ", ".join(f"{kind} {count}곳" for kind, count in totals.items()) or "바꾼 곳 없음"


def _write(path: str, text: str) -> None:
    """원문의 줄바꿈을 그대로 쓴다 (Windows에서 \r\n이 겹치지 않게)."""
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def run(args: argparse.Namespace) -> int:
    roster = load_roster(read_text(args.roster))
    text = read_text(args.file) if args.file else decode_text(sys.stdin.buffer.read())
    if args.command == "check":
        hits = scan(text, roster)
        sys.stdout.write(report(text, hits) + "\n")
        return 1 if hits else 0
    if args.command == "hide":
        hits = scan(text, roster)
        hidden = pseudonymize(text, roster)
        left = scan(hidden, roster)
        if args.output:
            _write(args.output, hidden)
            sys.stdout.write(f"가명 글을 저장함: {_counts(hits)}\n")
        elif any(hit["type"] == "unsure" for hit in left):
            sys.stdout.write("'확인 필요' 이름이 남아 있어 가명 글을 화면에 내지 않음. "
                             "-o 가명글.txt 로 저장한 뒤 교사가 남은 곳을 고쳐 주세요:\n" + report(hidden, left) + "\n")
            return 1
        else:
            sys.stdout.write(hidden)
        if left:
            sys.stdout.write("바꾼 뒤에도 남은 곳이 있음:\n" + report(hidden, left) + "\n")
            return 1
        return 0
    restored = restore(text, roster)
    counts = restore_counts(text, roster)
    _write(args.output, restored)
    sys.stdout.write(f"실명 글을 저장함: 가명 {counts['marked'] + counts['unmarked']}곳을 되돌림 "
                     f"(부르는 이름으로 {counts['marked']}곳, 실명 전체로 {counts['unmarked']}곳). "
                     "조사(은/는, 이/가, 을/를)는 직접 확인해 주세요\n")
    if counts["unmarked"]:
        sys.stdout.write("표시 없이 되돌린 가명은 실명 전체(성 포함)로 바뀌었습니다. 원문이 성 없는 이름이었다면 고쳐 주세요\n")
    if counts["malformed"]:
        sys.stdout.write(f"꼴이 바뀐 가명('학생 A', '학생a' 등) {counts['malformed']}곳은 되돌리지 못했습니다. 직접 고쳐 주세요\n")
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="명단으로 실명↔가명 바꾸기 (교사 PC에서만)")
    parser.add_argument("command", choices=("check", "hide", "restore"), help="check 찾기, hide 가명으로, restore 실명으로")
    parser.add_argument("file", nargs="?", help="글 파일 (없으면 표준입력)")
    parser.add_argument("--roster", required=True, help="명단 파일 (실명,가명)")
    parser.add_argument("-o", "--output", help="결과 파일. restore는 꼭 필요함")
    # 'check --roster 명단 글.txt'처럼 옵션 뒤에 오는 file 도 받는다 (Python 3.11·3.12의 parse_args는 이를 거부함)
    args = parser.parse_intermixed_args(argv)

    if args.command == "restore" and not args.output:
        sys.stdout.write("restore는 -o 결과 파일이 필요합니다 (실명을 화면에 찍지 않기 위해)\n")
        return 2
    if args.output and Path(args.output).resolve() in {Path(p).resolve() for p in (args.roster, args.file) if p}:
        sys.stdout.write("결과 파일은 명단이나 입력 파일과 달라야 합니다\n")
        return 2
    try:
        return run(args)
    except RosterError as error:
        sys.stdout.write(f"{error}\n")
        return 2
    except (OSError, UnicodeDecodeError) as error:
        sys.stdout.write(f"파일을 읽거나 쓸 수 없음: {type(error).__name__}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
