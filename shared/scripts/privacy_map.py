"""명단으로 실명을 가명(학생A)으로 바꾸고, 결과 글의 가명을 다시 실명으로 되돌린다.

교사 PC 작업 폴더에서만 쓴다. 명단(실명과 가명 대조표)과 실명이 든 글은 대화에 올리지 않는다.
에이전트는 파일 경로만 넘기고 명단, 원문, 되돌린 파일을 열지 않는다. 그래서 이 스크립트는
실명을 화면에 찍지 않는다: 찾은 곳은 종류와 줄·칸 번호만 알리고, 되돌린 글은 -o 파일로만 쓴다.

명단 파일 (UTF-8 또는 메모장 기본 인코딩, 쉼표나 탭으로 구분, '#' 줄과 '이름,가명' 머리줄은 건너뜀):
    홍길동,학생A
    김철수,학생B
가명은 '학생A', '학생AB'처럼 '학생' + 영문 대문자로 쓴다.

처리 방식:
    - 긴 이름부터 바꾼다. 성을 뺀 이름(길동)도 바꾸되, 앞 글자가 한글이면 낱말의 일부로 보고 두지 않는다(우리나라).
    - 성을 뺀 이름으로 바꾼 가명 뒤에는 보이지 않는 표시(U+2060 WORD JOINER)를 붙인다. 되돌릴 때 이 표시가 있으면
      성 없이 원래 글자로 돌아온다 ("보람을 느낌"이 "이보람을 느낌"으로 바뀌지 않게).
    - 성을 뺀 이름이 두 학생에게 같으면 누구인지 정할 수 없으므로 '[이름 확인 필요]'로 가린다.
    - 주민등록번호, 전화번호, 학번(앞뒤에 '학번·반·번'이 있는 5~6자리 수)도 가린다. 이것들은 되돌리지 않는다.

사용법:
    python privacy_map.py check --roster 명단.csv 글.txt                     # 남은 실명·번호의 종류와 자리만
    python privacy_map.py hide --roster 명단.csv 글.txt -o 가명글.txt
    python privacy_map.py restore --roster 명단.csv 가명글.txt -o 실명글.txt  # -o 필수, 화면에 실명을 찍지 않음
종료 코드: 0 성공(check는 찾은 것 없음), 1 check에서 찾음·hide 뒤에도 남음, 2 입력 오류.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from neis_bytes import decode_text, read_text

WJ = "⁠"                     # 보이지 않는 표시: 성을 뺀 이름에서 온 가명
PSEUDO = re.compile(r"^학생[A-Z]+$")
PSEUDO_IN_TEXT = re.compile(r"학생[A-Z]+" + WJ + "?")
HANGUL = re.compile(r"[가-힣]")
MIN_SHORT_NAME = 2                # 성을 뺀 이름이 이보다 짧으면(한 글자) 바꾸지 않음
AMBIGUOUS = "[이름 확인 필요]"
MASKS = {"phone": "[전화번호 가림]", "stuno": "[학번 가림]", "rrn": "[주민번호 가림]", "ambiguous": AMBIGUOUS}
KIND_LABELS = {"name": "실명", "short": "성을 뺀 이름", "ambiguous": "여러 학생과 같은 이름",
               "rrn": "주민등록번호", "phone": "전화번호", "stuno": "학번"}
NUMBER_PATTERNS = (
    ("rrn", re.compile(r"(?<!\d)\d{6}\s*[- ]?\s*[1-8]\d{6}(?!\d)")),
    ("phone", re.compile(r"(?<!\d)(?:01[016789]|02|0[3-6][1-5]|070)[- .]?\d{3,4}[- .]?\d{4}(?!\d)")),
    ("stuno", re.compile(r"(?<!\d)\d{5,6}(?!\d)")),
)
STUNO_CONTEXT = re.compile(r"학번|학생\s*번호|반|번")
STUNO_BEFORE, STUNO_AFTER = 18, 12   # 학번 앞뒤로 이만큼의 글자에서 '학번·반·번'을 찾는다
HEADER_WORDS = {"이름", "실명", "name", "성명"}


class RosterError(ValueError):
    """명단 파일 오류. 메시지에 이름을 넣지 않는다."""


def short_name(name: str) -> str:
    return name[1:]


def load_roster(text: str) -> list[tuple[str, str]]:
    """명단 글을 (실명, 가명) 목록으로. 오류 메시지는 줄 번호만 알린다."""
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
        if not PSEUDO.match(pseudo):
            raise RosterError(f"명단 {number}번째 줄: 가명은 '학생A'처럼 '학생' + 영문 대문자로 써 주세요")
        if name in names or pseudo in pseudos:
            raise RosterError(f"명단 {number}번째 줄: 앞줄과 같은 실명이나 가명이 있습니다")
        names.add(name)
        pseudos.add(pseudo)
        roster.append((name, pseudo))
    if not roster:
        raise RosterError("명단에 학생이 없습니다")
    return roster


def _name_table(roster: list[tuple[str, str]]) -> list[tuple[str, str, str]]:
    """(찾을 말, 바꿀 말, 종류) 목록. 긴 말부터."""
    table = {name: (pseudo, "name") for name, pseudo in roster}
    shorts: dict[str, list[str]] = {}
    for name, pseudo in roster:
        short = short_name(name)
        if len(short) >= MIN_SHORT_NAME and short not in table:
            shorts.setdefault(short, []).append(pseudo)
    for short, pseudos in shorts.items():
        table[short] = (pseudos[0] + WJ, "short") if len(pseudos) == 1 else (AMBIGUOUS, "ambiguous")
    return sorted(((k, v, kind) for k, (v, kind) in table.items()), key=lambda row: -len(row[0]))


def scan(text: str, roster: list[tuple[str, str]]) -> list[dict]:
    """글에서 실명과 번호의 자리. [{"type", "index", "length", "replace"}] (자리 순)."""
    hits: list[dict] = []
    taken: list[tuple[int, int]] = []

    def add(kind: str, index: int, length: int, replace: str) -> None:
        if any(index < b and index + length > a for a, b in taken):
            return
        hits.append({"type": kind, "index": index, "length": length, "replace": replace})
        taken.append((index, index + length))

    for word, replace, kind in _name_table(roster):
        at = text.find(word)
        while at != -1:
            if kind == "name" or not HANGUL.match(text[at - 1] if at else ""):
                add(kind, at, len(word), replace)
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
        text = text[:hit["index"]] + hit["replace"] + text[hit["index"] + hit["length"]:]
    return text


def restore(text: str, roster: list[tuple[str, str]]) -> str:
    """가명을 실명으로. 보이지 않는 표시가 붙은 가명은 성을 뺀 이름으로 돌린다. 명단에 없는 가명은 그대로."""
    full = {pseudo: name for name, pseudo in roster}

    def back(match: re.Match) -> str:
        found = match.group()
        pseudo = found.rstrip(WJ)
        if pseudo not in full:
            return found
        return short_name(full[pseudo]) if found.endswith(WJ) else full[pseudo]

    return PSEUDO_IN_TEXT.sub(back, text)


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
        else:
            sys.stdout.write(hidden)
        if left:
            sys.stdout.write("바꾼 뒤에도 남은 곳이 있음:\n" + report(hidden, left) + "\n")
            return 1
        return 0
    restored = restore(text, roster)
    count = len(PSEUDO_IN_TEXT.findall(text))
    _write(args.output, restored)
    sys.stdout.write(f"실명 글을 저장함: 가명 {count}곳을 확인함. 조사(은/는, 이/가, 을/를)는 직접 확인해 주세요\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="명단으로 실명↔가명 바꾸기 (교사 PC에서만)")
    parser.add_argument("command", choices=("check", "hide", "restore"), help="check 찾기, hide 가명으로, restore 실명으로")
    parser.add_argument("file", nargs="?", help="글 파일 (없으면 표준입력)")
    parser.add_argument("--roster", required=True, help="명단 파일 (실명,가명)")
    parser.add_argument("-o", "--output", help="결과 파일. restore는 꼭 필요함")
    args = parser.parse_args(argv)

    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")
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
