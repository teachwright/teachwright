"""문항마다 적은 성취기준과 근거(base)를 검사하고, 시험 단원과 다른 영역의 성취기준을 알린다. 표준 라이브러리만 쓴다.

    "base": {"code": "[10통과2-01-03]", "text": "성취기준 문장 그대로", "does": "분석", "source": "교과서 45쪽", "gap": "자료와 성취기준이 어긋나는 점"}

- code와 text는 번들 데이터에 있는 그대로여야 한다. 없는 코드나 다른 문장이면 파일을 만들지 않는다.
  데이터에 없는 성취기준(2015 개정 교육과정, 학교가 만든 과목 등)은 text를 "[확인 필요]"로 적는다.
- does는 문항이 학생에게 시키는 일(분석, 비교, 추론…)이다. 성취기준의 서술어와 다르면 알린다.
- source는 받은 자료의 쪽이다. 받은 자료가 없으면 모든 문항에 "받은 자료 없음"으로 적는다. 한 문항이라도 자료의 쪽이 있으면 나머지도 쪽이 있어야 한다.
- gap은 받은 자료와 성취기준이 서로 맞지 않을 때만 적는다. 답변의 "확인 필요"로 간다.

광합성 형성평가에 세포 단원의 [9과02-01]을 적은 일이 있다 (Codex 호환 시험 11차 문제 29, 2026-12-16). 막지는 않는다.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path

CODE = re.compile(r"\[(\d+[^\]\d\s][^\]\s]*?)-?(\d{2}-\d{2,})\]")          # 과목 이름에 수가 든 [10통과2-01-03]도 읽는다
ROW = re.compile(r"^\|\s*(\[\d+[^\]\s]+\d-\d+\])\s*\|\s*(.+?)\s*\|", re.M)
COMMON_WORD = re.compile(r"평가|고사|시험|학기|학년|단원|모의|문항|문제|연습|대단원|중단원|^\d")
HERE = Path(__file__).resolve()
DATA = HERE.parent.parent / "references" / "curriculum" / "2022"
if not DATA.is_dir():                     # 저장소에서는 묶기 전 원본을 읽는다
    DATA = HERE.parents[3] / "shared" / "curriculum" / "2022"
BASE_KEYS = {"code", "text", "does", "source", "gap"}
NOT_PRINTED = {"base", "verdicts", "key", "facts", "judged", "asks"}
SMALL_TEST = re.compile(r"(?:형성|단원|쪽지)\s*(?:평가|시험)")
UNKNOWN, NO_SOURCE = "[확인 필요]", "받은 자료 없음"
PAGE = re.compile(r"\d+\s*(?:[~∼-]\s*\d+\s*)?(?:쪽|면|번 슬라이드)|쪽 없음")
MAX_SHOWN = 3


def _standards(prefix: str, folder: Path) -> dict[str, str]:
    """{코드: 원문}. prefix는 "9과"처럼 학교급과 과목. 같은 코드가 여러 과목에 있으면 글을 이어 붙인다."""
    found: dict[str, str] = {}
    for path in sorted(folder.rglob("*.md")):
        for code, text in ROW.findall(path.read_text(encoding="utf-8")):
            if CODE.fullmatch(code)[1] == prefix:
                found[code] = f"{found[code]} / {text}" if code in found else text
    return found


def _topics(exam: str, subject: str) -> list[str]:
    """시험 이름의 단원 핵심어("광합성 형성평가" → 광합성)."""
    return [word for word in re.findall(r"[가-힣A-Za-z0-9]{2,}", exam) if word != subject and not COMMON_WORD.search(word)]


def standard_notes(written: str, exam: str, subject: str = "", folder: Path = DATA) -> list[str]:
    """written에 적힌 코드의 원문에 핵심어가 하나도 없는데, 같은 과목에 핵심어가 든 성취기준이 있으면 알린다."""
    cited = {found.group(0): found[1] for found in CODE.finditer(written)}
    topics = _topics(exam, subject)
    if not cited or not topics or not folder.is_dir():
        return []
    known: dict[str, str] = {}
    for prefix in sorted(set(cited.values())):
        known.update(_standards(prefix, folder))
    used = [code for code in cited if code in known]
    if not used or any(topic in known[code] for code in used for topic in topics):
        return []
    better = [f"{code} {text.rstrip('.')}" for code, text in known.items() if any(topic in text for topic in topics)]
    if not better:
        return []
    return [f"적은 성취기준({', '.join(used)})의 원문에 이 시험의 핵심어({', '.join(topics)})가 없습니다. 핵심어가 든 성취기준: "
            f"{' / '.join(better[:MAX_SHOWN])}. 이 가운데 문항이 묻는 것을 쓰고, 다른 영역의 성취기준을 일부러 썼으면 답변에 까닭을 밝히세요"]


def _same(text: str) -> str:
    """빈칸, 가운뎃점, 마침표만 다른 문장은 같은 문장이다."""
    return re.sub(r"[\s.·⋅ㆍ․]", "", text)


def _base_problem(base: object, where: str, folder: Path) -> str:
    guide = '"base": {"code": "[성취기준 코드]", "text": "성취기준 문장", "does": "묻는 수행", "source": "교과서 45쪽"}'
    if not isinstance(base, dict) or set(base) - BASE_KEYS or not {"code", "text", "does", "source"} <= set(base):
        return f"{where}: 문항마다 성취기준과 근거를 적어 주세요. {guide}"
    if not all(isinstance(one, str) and one.strip() for one in base.values()):
        return f"{where}: base의 칸은 빈칸 없이 글로 적어 주세요"
    code, text, source = (base[name].strip() for name in ("code", "text", "source"))
    if not (found := CODE.fullmatch(code)):
        return f"{where}: base의 code는 [10통과2-01-03]처럼 대괄호까지 적어 주세요: {code}"
    known = _standards(found[1], folder)
    if code not in known and text != UNKNOWN:
        return (f"{where}: {code}은 성취기준 데이터에 없습니다. references/curriculum-lookup.md대로 다시 찾아 주세요. "
                f'데이터에 없는 교육과정의 것이면 text를 "{UNKNOWN}"로 적습니다')
    if code in known and _same(text) not in [_same(one) for one in known[code].split(" / ")]:
        return f"{where}: {code}의 문장이 데이터와 다릅니다. 데이터의 문장: {known[code]}"
    if source != NO_SOURCE and not PAGE.search(source):
        return f'{where}: base의 source에 받은 자료의 쪽을 적어 주세요 (예: "교과서 45쪽", 쪽 번호가 없는 자료면 "학습지 2번 활동, 쪽 없음"). 받은 자료가 없으면 "{NO_SOURCE}"'
    return ""


def _without_credit(value: object) -> object:
    """그림의 출처(credit)를 뺀 것. 출처는 정답및채점기준에만 찍힌다."""
    if isinstance(value, dict):
        return {key: _without_credit(one) for key, one in value.items() if key != "credit"}
    return [_without_credit(one) for one in value] if isinstance(value, list) else value


def standards_on_paper(items: list[dict], drawn: Callable[[dict], list[str]] = lambda item: []) -> list[str]:
    """문제지에 찍히는 글에 성취기준 코드나 문장이 든 문항. 성취기준은 정답및채점기준과 문항정보표에만 둔다.
    drawn은 파일로 준 그림 속의 글을 읽는 일이다."""
    found = []
    for number, item in enumerate(items, 1):
        shown = {key: _without_credit(value) for key, value in item.items() if key not in NOT_PRINTED}
        printed = json.dumps([shown, drawn(item)], ensure_ascii=False)
        text = str((item.get("base") or {}).get("text", "")) if isinstance(item.get("base"), dict) else ""
        if CODE.search(printed) or (text and text != UNKNOWN and _same(text) in _same(printed)):
            found.append(str(number))
    return found


def needs_bases(head: object, items: list[dict]) -> bool:
    """근거를 꼭 적어야 하는가. 형성평가와 단원평가는 적지 않아도 되고, 한 문항에라도 적었으면 모두 본다."""
    name = str(head.get("exam", "")) if isinstance(head, dict) else ""
    return not SMALL_TEST.search(name) or any("base" in item for item in items)


def check_bases(items: list[dict], folder: Path = DATA) -> None:
    """문항(공통 지문 빼고)마다 base가 바른지. 틀린 곳을 모두 모아 알린다."""
    problems = [problem for number, item in enumerate(items, 1) if (problem := _base_problem(item.get("base"), f"문항 {number}", folder))]
    if not problems:
        without = [str(number) for number, item in enumerate(items, 1) if item["base"]["source"].strip() == NO_SOURCE]
        if without and len(without) < len(items):
            problems.append(f"문항 {', '.join(without)}: 다른 문항은 받은 자료의 쪽을 근거로 적었는데 이 문항은 근거가 없습니다. 받은 자료의 범위에서 다시 내고 쪽을 적어 주세요")
    if problems:
        raise ValueError("\n".join(problems))


def base_notes(items: list[dict], folder: Path = DATA) -> list[str]:
    """막지 않고 알릴 것: 성취기준과 다른 수행, 자료와 성취기준의 어긋남, 확인하지 못한 성취기준."""
    notes = []
    for number, item in enumerate(items, 1):
        if not (base := item.get("base")):
            continue
        does, code, text = base["does"].strip(), base["code"].strip(), base["text"].strip()
        if text == UNKNOWN:
            notes.append(f"[확인 필요] {number}번: {code}의 문장을 성취기준 데이터에서 확인하지 못했습니다")
        elif not any(word in _same(text) for word in re.findall(r"[가-힣]{2,}", does)):
            notes.append(f'{number}번: 묻는 수행을 "{does}"(으)로 적었는데 {code}의 문장에는 그 말이 없습니다("{text}"). 성취기준이 요구하는 일을 묻는지 다시 보세요')
        if base.get("gap"):
            notes.append(f"[확인 필요] {number}번: 받은 자료와 성취기준이 서로 맞지 않습니다. {base['gap'].strip()}")
    return notes


def base_blocks(names: list[str], items: list[dict]) -> list[dict]:
    """정답및채점기준에 넣는 "문항별 성취기준과 근거" 표."""
    if not all(item.get("base") for item in items):
        return []
    rows = [[{"text": name, "align": "center"}, f"{item['base']['code'].strip()} {item['base']['text'].strip()}",
             {"text": item["base"]["does"].strip(), "align": "center"}, {"text": item["base"]["source"].strip(), "align": "center"}]
            for name, item in zip(names, items)]
    return [{"type": "heading", "level": 2, "text": "문항별 성취기준과 근거"},
            {"type": "table", "header": ["문항", "성취기준", "묻는 수행", "근거 자료"], "widths": [2, 12, 3, 4], "rows": rows}]


DRAWN = ("picture", "graph", "figure")
SEEN_SUBJECT = re.compile(r"과학|물리|화학|생명|지구|기술|미술|지리")          # 자료를 눈으로 읽는 것이 성취기준의 큰 부분인 과목


def drawing_notes(items: list[dict], subject: str) -> list[str]:
    """그림을 읽는 과목의 시험에 그림이나 그래프가 하나도 없으면 알린다. 막지는 않는다."""
    scenes = [item["scene"] for item in items if isinstance(item.get("scene"), dict)]
    boards = [one for one in (*(item.get("panel") for item in items), *(scene.get("board") for scene in scenes)) if isinstance(one, dict)]
    if len(items) < 3 or not SEEN_SUBJECT.search(subject) or any(key in one for one in (*items, *boards) for key in DRAWN):
        return []
    return [f"{subject} 시험인데 그림이나 그래프로 묻는 문항이 하나도 없습니다. 실험 장치, 모형, 그래프, 지도처럼 그림으로 물어야 할 내용이 있는지 보고, "
            "있으면 표나 글로 바꿔 쓴 자료를 figure나 graph로 다시 내세요. 풀이에 쓰이지 않는 그림을 꾸밈으로 넣지는 않습니다"]
