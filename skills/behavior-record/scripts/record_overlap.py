"""학생 사이 문장 겹침 검사 (R8 겹침 판정을 돕는다).

학생들의 글 목록만 받는다. 이름, 학번, 파일 경로는 받지 않으며 결과에서도 학생을 '글 1, 글 2'처럼 순서로만 부른다.
찾는 것:
    same     문장 전체가 같다 (R8 '수정')
    similar  같은 어절이 7개 이상 이어진다, 또는 낱말 몇 개만 바꾼 복사 붙여넣기식 문장이다
             (글자 두 개씩 묶어 견준 닮은 정도 0.72 이상, 띄어쓰기를 뺀 20자 이상 문장만) (R8 '주의'~'수정')
    ending   문장 끝 세 어절이 같다 (끝 문장의 평가어·전망 되풀이, R8 '주의')
활동 이름처럼 모두가 같이 써도 되는 말은 --ignore 로 빼고, 날짜 (2026.06.05.) 꼴은 늘 뺀다.
기준 수치는 공식 기준이 아니라 이 도구가 확인할 곳을 찾는 기준이다. 자리(start, end)는 문장 안 글자 위치다.

사용법:
    python record_overlap.py 여러명.txt                      # '---' 줄로 학생 구분
    python record_overlap.py --ignore "학급 자치 회의" 여러명.txt
    python record_overlap.py --json 글목록.json              # ["글1", "글2", ...] 또는 {"texts": [...], "ignore": [...]}
종료 코드: 0 겹침 없음, 1 겹침 있음, 2 읽기 실패·글이 둘 미만.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter

from neis_bytes import decode_text, read_text, split_entries

DATE = re.compile(r"\(\d{4}\.\d{2}\.\d{2}\.(?:\s*[-~]\s*\d{4}\.\d{2}\.\d{2}\.)?\)")
MIN_RUN = 7          # 같은 어절이 이만큼 이어지면 겹침
NEAR = 0.72          # 글자 두 개씩 묶어 견준 닮은 정도(다이스 계수)
NEAR_MIN = 20        # 띄어쓰기를 뺀 글자가 이보다 짧은 문장은 닮은 정도를 견주지 않음
ENDING_WORDS = 3     # 끝 어절 몇 개가 같으면 끝맺음 겹침
MIN_IGNORE = 2       # 이보다 짧은 뺄 말은 쓰지 않음
TOKEN = re.compile(r"[^\s.,!?]+")
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")
KIND_LABELS = {"same": "같은 문장", "similar": "닮은 표현", "ending": "같은 끝맺음"}


def _ignored_spans(text: str, ignore: list[str]) -> list[tuple[int, int]]:
    spans = [(m.start(), m.end()) for m in DATE.finditer(text)]
    for phrase in ignore:
        at = text.find(phrase)
        while at >= 0:
            spans.append((at, at + len(phrase)))
            at = text.find(phrase, at + len(phrase))
    return spans


def _bigrams(text: str) -> tuple[Counter, int]:
    compact = re.sub(r"\s+", "", text)
    return Counter(compact[i:i + 2] for i in range(len(compact) - 1)), max(0, len(compact) - 1)


def dice(a: tuple[Counter, int], b: tuple[Counter, int]) -> float:
    """두 글의 두 글자 묶음이 겹치는 정도 (0~1)."""
    if not a[1] or not b[1]:
        return 0.0
    left, right = a[0], b[0]
    hit = sum(min(left[gram], right[gram]) for gram in left.keys() & right.keys())
    return 2 * hit / (a[1] + b[1])


def _sentences(entry: int, text: str, ignore: list[str]) -> list[dict]:
    found = []
    for index, line in enumerate(part for part in SENTENCE_BREAK.split(text.strip()) if part):
        spans = _ignored_spans(line, ignore)
        tokens = []
        for k, match in enumerate(TOKEN.finditer(line)):
            free = not any(match.start() < y and match.end() > x for x, y in spans)
            # 뺄 말 안의 어절은 학생마다 다른 표시로 바꿔 이어지는 겹침을 끊는다
            word = match.group() if free else f"\0{entry}:{index}:{k}"
            tokens.append({"word": word, "start": match.start(), "end": match.end()})
        plain = line
        for x, y in sorted(spans, reverse=True):
            plain = plain[:x] + " " + plain[y:]
        if tokens:
            words = [token["word"] for token in tokens]
            positions: dict[str, list[int]] = {}
            for at, word in enumerate(words):
                positions.setdefault(word, []).append(at)
            # words·positions·same 은 문장 짝마다 다시 만들지 않으려고 미리 만들어 둔다
            found.append({"entry": entry, "sentence": index, "text": line, "tokens": tokens, "words": words,
                          "positions": positions, "same": _same_text(line), "plain": plain,
                          "grams": _bigrams(plain), "plain_len": len(re.sub(r"\s+", "", plain))})
    return found


class _Groups:
    def __init__(self) -> None:
        self.groups: dict[str, dict] = {}
        self._seen: dict[str, set[tuple]] = {}   # 묶음마다 이미 넣은 자리 (목록을 훑지 않고 겹침을 거른다)

    def add(self, kind: str, phrase: str, items: list[dict]) -> None:
        key = f"{kind}:{phrase}"
        group = self.groups.setdefault(key, {"kind": kind, "phrase": phrase, "items": []})
        seen = self._seen.setdefault(key, set())
        for item in items:
            mark = (item["entry"], item["sentence"], item["start"], item["end"])
            if mark not in seen:
                seen.add(mark)
                group["items"].append(item)

    def has(self, kind: str, phrase: str) -> bool:
        return f"{kind}:{phrase}" in self.groups


def _item(s: dict, first: int, last: int) -> dict:
    return {"entry": s["entry"], "sentence": s["sentence"] + 1,
            "start": s["tokens"][first]["start"], "end": s["tokens"][last]["end"]}


def _whole(s: dict) -> dict:
    return {"entry": s["entry"], "sentence": s["sentence"] + 1, "start": 0, "end": len(s["text"])}


def _same_text(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).strip())


def _runs(a: dict, b: dict, min_run: int) -> list[tuple[int, int, int]]:
    """두 문장에서 min_run 어절 이상 이어지는 같은 줄 (a 시작, b 시작, 길이). 같은 어절이 있는 자리에서만 시작해 본다."""
    aw, bw, positions = a["words"], b["words"], b["positions"]
    runs = []
    for x, word in enumerate(aw):
        for y in positions.get(word, ()):
            if x and y and aw[x - 1] == bw[y - 1]:
                continue   # 더 앞에서 시작한 같은 줄의 일부
            n = 1
            while x + n < len(aw) and y + n < len(bw) and aw[x + n] == bw[y + n]:
                n += 1
            if n >= min_run:
                runs.append((x, y, n))
    return runs


def _maybe_near(a: dict, b: dict) -> bool:
    """닮은 정도가 NEAR 를 넘을 수 있는지 길이만으로 먼저 본다 (다이스 계수는 짧은 쪽 길이의 두 배 / 합을 넘지 못한다)."""
    la, lb = a["grams"][1], b["grams"][1]
    return la + lb > 0 and 2 * min(la, lb) >= NEAR * (la + lb)


def _near(a: dict, b: dict, cache: dict[tuple[str, str], bool]) -> bool:
    """닮은 정도가 NEAR 이상인지. 같은 두 글은 한 번만 견준다 (한 학생 글에 같은 문장이 되풀이될 때)."""
    key = (a["plain"], b["plain"])
    if key not in cache:
        cache[key] = _maybe_near(a, b) and dice(a["grams"], b["grams"]) >= NEAR
    return cache[key]


def _compare(a: dict, b: dict, groups: _Groups, min_run: int, near_copy: bool,
             near_cache: dict[tuple[str, str], bool] | None = None) -> None:
    aw, bw = a["words"], b["words"]
    if a["same"] == b["same"]:
        groups.add("same", a["text"], [_whole(a), _whole(b)])
    for x, y, n in _runs(a, b, min_run):
        groups.add("similar", " ".join(aw[x:x + n]), [_item(a, x, x + n - 1), _item(b, y, y + n - 1)])
    if (near_copy and a["plain_len"] >= NEAR_MIN and b["plain_len"] >= NEAR_MIN
            and not groups.has("same", a["text"]) and _near(a, b, {} if near_cache is None else near_cache)):
        groups.add("similar", a["text"], [_whole(a), _whole(b)])
    tail = ENDING_WORDS
    if len(aw) >= tail and len(bw) >= tail and aw[-tail:] == bw[-tail:]:
        groups.add("ending", " ".join(aw[-tail:]),
                   [_item(a, len(aw) - tail, len(aw) - 1), _item(b, len(bw) - tail, len(bw) - 1)])


def overlap(texts: list[str], ignore: list[str] | None = None, min_run: int = MIN_RUN,
            near_copy: bool = True) -> dict:
    """학생 글 목록(순서가 곧 글 번호)의 겹침. {"summary": {...}, "groups": [...]}."""
    phrases = sorted({p.strip() for p in ignore or [] if len(p.strip()) >= MIN_IGNORE}, key=len, reverse=True)
    min_run = min_run if isinstance(min_run, int) and min_run > 1 else MIN_RUN
    sentences = [s for number, text in enumerate(texts, 1) for s in _sentences(number, str(text or ""), phrases)]
    groups = _Groups()
    near_cache: dict[tuple[str, str], bool] = {}
    for i, a in enumerate(sentences):
        for b in sentences[i + 1:]:
            if a["entry"] != b["entry"]:
                _compare(a, b, groups, min_run, near_copy, near_cache)
    found = list(groups.groups.values())
    summary = {kind: sum(1 for g in found if g["kind"] == kind) for kind in KIND_LABELS}
    return {"summary": summary, "groups": found}


def format_report(result: dict) -> str:
    if not result["groups"]:
        return "학생 사이 겹침 없음"
    s = result["summary"]
    lines = [f"같은 문장 {s['same']}건, 닮은 표현 {s['similar']}건, 같은 끝맺음 {s['ending']}건"]
    for group in result["groups"]:
        places = ", ".join(f"글 {i['entry']}의 {i['sentence']}번째 문장" for i in group["items"])
        phrase = group["phrase"].replace("\0", "")
        lines.append(f"- {KIND_LABELS[group['kind']]}: {places}: '{phrase}'")
    return "\n".join(lines)


def _load(args: argparse.Namespace) -> tuple[list[str], list[str]]:
    text = read_text(args.file) if args.file else decode_text(sys.stdin.buffer.read())
    if not args.json:
        return split_entries(text), []
    data = json.loads(text)
    if isinstance(data, dict):
        return [str(t) for t in data.get("texts", [])], [str(p) for p in data.get("ignore", [])]
    return [str(t) for t in data], []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="학생 사이 문장 겹침 검사 (글 목록만 받음)")
    parser.add_argument("file", nargs="?", help="'---' 줄로 학생을 나눈 텍스트 파일, --json이면 JSON (없으면 표준입력)")
    parser.add_argument("--ignore", action="append", default=[], help="겹쳐도 되는 말 (활동 이름 등). 여러 번 쓸 수 있음")
    parser.add_argument("--min-run", type=int, default=MIN_RUN, help=f"이어지는 같은 어절 수 기준 (기본 {MIN_RUN})")
    parser.add_argument("--no-near-copy", action="store_true", help="낱말만 바꾼 닮은 문장은 찾지 않음")
    parser.add_argument("--json", action="store_true", help="입력과 출력을 JSON으로")
    args = parser.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        texts, ignore = _load(args)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        sys.stdout.write(f"글을 읽을 수 없음: {error}\n")
        return 2
    if len([t for t in texts if t.strip()]) < 2:
        sys.stdout.write("견줄 글이 둘 이상 필요함\n")
        return 2
    result = overlap(texts, ignore + args.ignore, args.min_run, not args.no_near_copy)
    if args.json:
        sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=1).replace("\\u0000", "") + "\n")
    else:
        sys.stdout.write(format_report(result) + "\n")
    return 1 if result["groups"] else 0


if __name__ == "__main__":
    sys.exit(main())
