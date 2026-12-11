"""근거 사슬 보고서의 글 꺼내기·코드 찾기·데이터 읽기. 표준 라이브러리만 쓴다.

코드 찾기 규칙은 packages/curriculum/src/code-scan.ts 를 옮긴 것이다 (두 벌이 어긋나지 않게
test_evidence_chain.py 가 TS 시험과 같은 예를 쓴다). 문장 비교·성취수준 근거는 옮기지 않는다 (MCP 도구가 한다).
"""

from __future__ import annotations

import json
import re
import unicodedata
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

from make_hwpx_zip import PackageError, read_package, refuse_dtd

MAX_ENTRY_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
MAX_TEXT_BYTES = 4 * 1024 * 1024
TEXT_SUFFIXES = (".txt", ".md")

CODE_PATTERN = re.compile(
    r"(?<![0-9A-Za-z가-힣])\d{1,2}[가-힣]{1,3}(?:\([가-힣]{1,3}\))?(?:[ⅠⅡⅢI]{1,3}|\d)? ?[-‐‑–—−﹣]? ?\d{2}"
    r" ?[-‐‑–—−﹣] ?\d{2}(?!\d)", re.ASCII)   # \d 는 0-9 만 (JS 와 같게)
OPEN_BRACKETS = "[(【〔<〈《「『"
NOT_SUBJECTS = frozenset(["학년", "학기", "반", "번", "차시", "교시", "월", "일", "주", "주차", "쪽", "호", "층", "회", "분",
                          "분기", "장", "절", "단원", "단계", "모둠", "조", "개", "세트", "대", "명", "권", "면", "줄", "번째"])
# 2015 개정 "학년+과목 약칭" (code-scan.ts 의 SUBJECT_PREFIXES_2015 와 같다)
SUBJECT_PREFIXES_2015 = frozenset("""
2국 2수 2바 2슬 2즐 4국 4수 4사 4과 4도 4체 4음 4미 4영 6국 6수 6사 6과 6도 6실 6체 6음 6미 6영
9국 9수 9사 9역 9도 9과 9기가 9정 9체 9음 9미 9영 9한 9환 9보 9진 9독 9프 9스 9중 9일 9러 9아 9베
10국 10수 10영 10통사 10통과 10과탐 10한사
12화작 12독서 12언매 12문학 12실국 12심국 12고전 12수 12미적 12확통 12실수 12기하 12경수 12수과 12기수
12영 12영회 12영독작 12실영 12진영 12영문 12기영 12한지 12세지 12세사 12동사 12경제 12정법 12사문 12생윤 12윤사
12여지 12사탐 12고윤 12물리 12화학 12생과 12지과 12과사 12생활 12융과 12체육 12운건 12스생 12체탐 12음 12음연
12음감 12미 12미창 12미감 12기가 12정보 12농생 12공학 12창경 12가과 12지재 12독 12프 12스 12중 12일 12러 12아
12베 12한문 12철학 12논리 12심리 12교육 12종교 12진로 12보건 12환경 12실경 12논술
""".split())
LEVEL_BY_GRADE = {"2": "elementary", "4": "elementary", "6": "elementary", "9": "middle", "10": "high", "12": "high"}
DEFAULT_NOTICES = ("교육부 고시 제2022-33호", "국가교육위원회 고시 제2024-3호")
JSON_ORIGIN = "저장소 데이터(data/kr/2022 JSON)"
# hwpx 글(hp:t) 안에서 빈칸 구실을 하는 요소 (탭·줄 바꿈·고정 폭 빈칸)
SPACE_ELEMENTS = frozenset(["tab", "lineBreak", "nbSpace", "fwSpace"])
LINE_BREAKS = re.compile(r"\r\n|\r|\n")


class DataError(ValueError):
    """교사에게 그대로 보여 줄 수 있는 실패 (파일을 못 읽음, 데이터가 없음)."""


@dataclass(frozen=True)
class CodeHit:
    code: str       # 보일 코드 (데이터에 있으면 데이터의 꼴, 없으면 [공백 뺀 꼴])
    key: str        # 견주기용 꼴
    line: int       # 1부터
    known: bool


@dataclass(frozen=True)
class Catalog:
    standards: dict[str, list[dict]]   # 견주기용 코드 → 성취기준들 (두 과목이 같은 코드를 쓰면 둘)
    data_prefixes: frozenset[str]
    notices: tuple[str, ...]
    level_sources: dict[str, str] = field(default_factory=dict)
    # complete: 2022 성취기준을 모두 담았나 (아니면 여기 없는 코드를 "없는 코드"라 하지 않고 "확인 필요"로 둔다)
    complete: bool = True
    origin: str = JSON_ORIGIN   # 보고서에 적는 "점검 자료"

    @property
    def prefixes(self) -> frozenset[str]:
        """괄호 없이 붙여 쓴 코드를 받을 약칭: 2022 데이터 약칭과 2015 개정 약칭."""
        return self.data_prefixes | SUBJECT_PREFIXES_2015


def fold_width(text: str) -> str:
    """전각 ASCII 와 전각 공백을 반각으로 (글자 수는 그대로)."""
    return re.sub(r"[！-～　]", lambda m: " " if m.group() == "　" else chr(ord(m.group()) - 0xFEE0), text)


def normalize_code(code: str) -> str:
    folded = unicodedata.normalize("NFKC", code)
    return re.sub(r"[‐‑–—−﹣]", "-", re.sub(r"[\[\]\s]", "", folded)).lower()


def prefix_of(code: str) -> str:
    """코드 머리 "학년+과목 약칭" (괄호·Ⅰ 앞까지). 예: [9과05-01] → 9과"""
    match = re.match(r"\[?([0-9]{1,2}[가-힣]+)", code)
    return match.group(1) if match else ""


def school_level_of(code: str, standards: list[dict] | None) -> str | None:
    if standards:
        return standards[0].get("schoolLevel")
    grade = re.match(r"\[?([0-9]{1,2})", code)
    return LEVEL_BY_GRADE.get(grade.group(1)) if grade else None


def is_2015_prefix(code: str, catalog: Catalog) -> bool:
    """2015 개정 약칭이면서 2022 데이터 약칭이 아닌가."""
    prefix = prefix_of(code)
    return prefix in SUBJECT_PREFIXES_2015 and prefix not in catalog.data_prefixes


def _accepts_unknown(compact: str, raw: str, bracket: str | None, prefixes: frozenset[str]) -> bool:
    if bracket == "[":
        return True
    head = re.match(r"([0-9]{1,2})([가-힣]+)", compact)
    if head is None:
        return False
    if bracket is not None:
        return head.group(2) not in NOT_SUBJECTS
    return raw == compact and head.group(0) in prefixes


def _bracket_before(folded: str, start: int) -> str | None:
    before = start - 1
    while before >= 0 and folded[before] == " ":
        before -= 1
    return folded[before] if before >= 0 and folded[before] in OPEN_BRACKETS else None


def find_codes(lines: list[str], catalog: Catalog) -> list[CodeHit]:
    """줄마다 성취기준 코드 꼴을 찾는다. 데이터에 없는 꼴은 코드 신호가 강할 때만 받는다."""
    hits: list[CodeHit] = []
    prefixes = catalog.prefixes
    for number, line in enumerate(lines, start=1):
        folded = fold_width(line)
        for match in CODE_PATTERN.finditer(folded):
            raw = match.group()
            compact = raw.replace(" ", "")
            key = normalize_code(compact)
            standards = catalog.standards.get(key)
            if standards:
                hits.append(CodeHit(standards[0]["code"], key, number, True))
            elif _accepts_unknown(compact, raw, _bracket_before(folded, match.start()), prefixes):
                hits.append(CodeHit(f"[{compact}]", key, number, False))
    return hits


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _paragraphs(root: ElementTree.Element) -> Iterator[ElementTree.Element]:
    return (element for element in root.iter() if _local(element.tag) == "p")


def _t_text(t: ElementTree.Element) -> str:
    """hp:t 의 글. 탭·줄 바꿈 요소는 빈칸으로 바꾼다 (앞 글자와 코드가 붙어 코드를 놓치지 않게)."""
    parts = [t.text or ""]
    for child in t:
        parts.append(" " if _local(child.tag) in SPACE_ELEMENTS else "".join(child.itertext()))
        parts.append(child.tail or "")
    return "".join(parts)


def _paragraph_text(paragraph: ElementTree.Element) -> str:
    """문단 바로 아래 글(run → t)만 잇는다. 표 칸 안 문단은 따로 한 줄이 된다."""
    return "".join(_t_text(t) for run in paragraph if _local(run.tag) == "run"
                   for t in run if _local(t.tag) == "t")


def _hwpx_lines(path: Path) -> list[str]:
    try:
        _, entries = read_package(path, MAX_ENTRY_BYTES, MAX_TOTAL_BYTES, "한글")
    except (zipfile.BadZipFile, PackageError) as error:
        raise DataError(f"한글(hwpx) 파일로 열 수 없습니다: {path.name} ({error or '형식 오류'})") from error
    sections = sorted((name for name in entries if re.fullmatch(r"Contents/section\d+\.xml", name)),
                      key=lambda name: int(re.sub(r"\D", "", name)))
    if not sections:
        raise DataError(f"본문(section)이 없는 hwpx 입니다: {path.name}")
    lines: list[str] = []
    for name in sections:
        try:
            refuse_dtd(entries[name], name)
            root = ElementTree.fromstring(entries[name])
        except PackageError as error:
            raise DataError(f"hwpx 본문을 읽을 수 없습니다: {path.name} ({error})") from error
        except (ElementTree.ParseError, LookupError, ValueError) as error:
            raise DataError(f"hwpx 본문을 읽을 수 없습니다: {path.name} (XML 형식·인코딩 오류)") from error
        lines.extend(text for text in map(_paragraph_text, _paragraphs(root)) if text.strip())
    return lines


def _text_lines(path: Path) -> list[str]:
    if path.stat().st_size > MAX_TEXT_BYTES:
        raise DataError(f"글 파일이 너무 큽니다(4MB 넘음): {path.name}")
    data = path.read_bytes()
    for encoding in ("utf-8-sig", "cp949"):
        try:
            text = data.decode(encoding)
            # 줄은 \r\n·\r·\n 에서만 나눈다 (TS check_document 와 같은 줄 번호)
            lines = LINE_BREAKS.split(text)
            return lines[:-1] if lines[-1] == "" else lines
        except UnicodeDecodeError:
            continue
    raise DataError(f"글자 인코딩을 알 수 없습니다(UTF-8·CP949 아님): {path.name}")


def read_lines(path: Path) -> list[str]:
    """hwpx 는 문단마다 한 줄, txt·md 는 줄 그대로 돌려준다."""
    path = Path(path)
    if not path.is_file():
        raise DataError(f"파일이 없습니다: {path}")
    suffix = path.suffix.lower()
    if suffix == ".hwpx":
        return _hwpx_lines(path)
    if suffix in TEXT_SUFFIXES:
        return _text_lines(path)
    raise DataError(f"읽을 수 있는 형식은 .hwpx, .txt, .md 입니다: {path.name}")


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise DataError(f"데이터를 읽을 수 없습니다: {path} ({error})") from error


def _level_sources(folder: Path) -> dict[str, str]:
    path = folder / "achievement-levels" / "levels.json"
    if not path.is_file():
        return {}
    sources: dict[str, list[str]] = {}
    for item in _items(_read_json(path), path):
        if item.get("type") == "standardLevels":
            source = item["source"]
            described = f"{source['document']} ({source['publisher']}, {source['year']})"
            found = sources.setdefault(normalize_code(item["standardCode"]), [])
            if described not in found:
                found.append(described)
    return {key: "; ".join(values) for key, values in sources.items()}


def _items(data: object, path: Path) -> list[dict]:
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise DataError(f"데이터 형식이 맞지 않습니다(items 목록이 없음): {path}")
    return items


def load_catalog(folder: Path) -> Catalog:
    """standards.json(필수)·framework.json·achievement-levels/levels.json(선택)을 읽는다."""
    folder = Path(folder)
    standards_path = folder / "standards.json"
    if not standards_path.is_file():
        raise DataError(f"성취기준 데이터(standards.json)가 없습니다: {folder}. "
                        "--data 에 teachwright 저장소의 data/kr/2022 폴더를 주거나 환경 변수 TEACHWRIGHT_DATA 를 정하세요.")
    try:
        standards: dict[str, list[dict]] = {}
        for item in _items(_read_json(standards_path), standards_path):
            if not isinstance(item["code"], str) or not isinstance(item["statement"], str):
                raise TypeError("code·statement")
            item["source"]["document"]  # noqa: B018  (출처가 없는 데이터는 받지 않는다)
            standards.setdefault(normalize_code(item["code"]), []).append(item)
        notices = DEFAULT_NOTICES
        framework_path = folder / "framework.json"
        if framework_path.is_file():
            framework = _read_json(framework_path)
            notices = tuple(notice["id"] for notice in framework.get("notices", [])) or DEFAULT_NOTICES
        level_sources = _level_sources(folder)
    except (KeyError, TypeError, AttributeError) as error:
        raise DataError(f"데이터 형식이 맞지 않습니다: {folder} ({error})") from error
    data_prefixes = frozenset(prefix_of(items[0]["code"]) for items in standards.values()) - {""}
    return Catalog(standards, data_prefixes, notices, level_sources)
