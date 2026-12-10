"""NCIC 성취수준 자료(HWPX)를 data/kr/2022/achievement-levels/levels.json 으로 바꾼다.

쓰는 곳: tools/achievement-levels/README.md 의 "다시 만드는 법" 3단계. 표준 라이브러리만 쓴다.

    python -I tools/achievement-levels/convert.py --input <hwpx 폴더>            # 만들고 검사
    python -I tools/achievement-levels/convert.py --input <hwpx 폴더> --check    # 저장된 파일과 같은지만

입력 폴더에는 hwp_to_hwpx.ps1 이 만든 `<게시물 번호>_<서버 파일 이름>.hwpx` 파일이 있어야 한다.
읽는 규칙
- 장(Ⅲ, Ⅳ ...) 안에서 '1 성취기준별 성취수준', '2 영역별 성취수준' 머리표 뒤의 표만 읽는다.
- 표 안에서 글이 A~E 한 글자인 칸을 수준 칸으로 보고, 오른쪽 칸을 진술문(또는 범주 + 진술문)으로 읽는다.
- 수준 칸 왼쪽 칸에 성취기준 코드가 있으면 성취기준별 성취수준, 없으면 영역별 성취수준이다.
- 과목 id 는 제목이 아니라 성취기준 코드로 standards.json 에서 찾는다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hwpx_blocks import Paragraph, Table, read_blocks  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA = ROOT / "data" / "kr" / "2022"
DEFAULT_OUT = DEFAULT_DATA / "achievement-levels" / "levels.json"
DEFAULT_MANIFEST = Path(__file__).resolve().parent / "sources.json"
POST_URL = "https://ncic.re.kr/bbs/standard/view/{post}.do"

# A~E, 또는 이수(P) 한 수준만 두는 과목(교양, 보건 등의 영역별 성취수준)
LEVEL_RE = re.compile(r"^[A-EP]$")
# [10한사1-01-01](공통과목), [12세사01-01](선택과목) 두 꼴. 끝의 '영역 두 자리-차례 두 자리'를 나눠 읽는다.
CODE_RE = re.compile(r"\[([0-9]{1,2}[^\[\]\s|]*?[0-9]{2}-[0-9]{2})\]")
CODE_TAIL_RE = re.compile(r"-?([0-9]{2})-([0-9]{2})$")
# 장 제목: 'Ⅲ한국사1 성취수준', 'ⅩⅠ실생활 영어 회화 성취수준', 'Ⅳ. 통합사회 2 성취수준', '(1) 이해 영역Ⅲ공통영어1 성취수준', 'Ⅹ영어Ⅱ 성취수준'.
# 문단 끝에서 찾는다(뒤에 '(1) 영역 이름'이 붙기도 한다). 장 번호는 Ⅲ~Ⅻ 또는 XI·XⅢ 같은 라틴 섞인 꼴(두 글자 이상), 과목 이름은 30자 이하(목차 문단을 거르려고). 이름 안의 Ⅰ·Ⅱ 는 허용.
CHAPTER_RE = re.compile(
    r"(?:[\u2162-\u216b][\u2160-\u216b]*|(?<![A-Za-z])[XVI][XVI\u2160-\u216b]{1,4})\.?\s*"
    r"([^\u2162-\u216b\s][^\u2162-\u216b]{0,29}?)\s*성취수준(?:\s*(\([0-9]+\)\s*.+?))?\s*$"
)
# 쪽 머리글 글귀. 장 제목 문단에 붙어 나오므로 장 제목을 찾기 전에 지운다.
PAGE_HEADER_RE = re.compile(r"2022 개정 교육과정에 따른\s*고등학교 [^\u2162-\u216b]{1,40}?성취수준")
# '성취수준' 없이 장 번호와 과목 이름만 있는 문단 (도덕과: 'Ⅲ현대사회와 윤리'). 문단 전체가 이 꼴일 때만.
CHAPTER_SHORT_RE = re.compile(r"^[\u2162-\u216b][\u2160-\u216b]*\.?\s*([^\u2162-\u216b\s(][^\u2162-\u216b]{0,29}?)\s*$")
# 원문 코드에 라틴 글자로 쓴 로마 숫자 ([12영II-01-01] → [12영Ⅱ-01-01])
LATIN_ROMAN_RE = re.compile(r"(?<=[가-힣])(III|II|IV|I|V)(?=[-0-9])")
LATIN_ROMAN = {"I": "Ⅰ", "II": "Ⅱ", "III": "Ⅲ", "IV": "Ⅳ", "V": "Ⅴ"}
AREA_PARA_RE = re.compile(r"^\(([0-9]+)\)\s*(.+?)\s*$")
CATEGORIES = {"지식이해": "지식·이해", "과정기능": "과정·기능", "가치태도": "가치·태도"}
SECTION_STANDARD = "성취기준별 성취수준"
SECTION_AREA = "영역별 성취수준"
SCALES = ("ABCDE", "ABC", "P")


def category_of(text: str) -> str | None:
    """'지식･이해', '지식ㆍ이해' 같은 범주 이름을 '지식·이해' 꼴로 맞춘다. 범주가 아니면 None."""
    return CATEGORIES.get(re.sub(r"[\s·･ㆍ‧∙.]", "", text))


def squash(text: str) -> str:
    """대조용: 공백을 모두 지운 글."""
    return re.sub(r"\s+", "", text)


def code_prefix(code: str) -> str:
    """코드에서 영역·차례를 뺀 앞자리 (10한사1-01-01 → 10한사1, 12세사01-01 → 12세사)."""
    return CODE_TAIL_RE.sub("", code)


def code_area_number(code: str) -> int:
    return int(CODE_TAIL_RE.search(code).group(1))


@dataclass
class RawStandard:
    code: str
    standard_text: str
    chapter: str | None
    levels: list = field(default_factory=list)


@dataclass
class RawArea:
    chapter: str | None
    label: str | None
    index: int
    prefixes: tuple
    levels: list = field(default_factory=list)


@dataclass
class ParseResult:
    standards: list = field(default_factory=list)
    areas: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    code_fixes: list = field(default_factory=list)


@dataclass
class _State:
    chapter: str | None = None
    mode: str | None = None
    area_label: str | None = None
    area_count: int = 0
    prefixes: set = field(default_factory=set)


def _level_rows(table: Table, cell) -> list[tuple[str | None, str]]:
    """수준 칸 하나에 딸린 (범주, 진술문) 목록."""
    right = table.at(cell.row, cell.col + cell.col_span)
    if right is None:
        return []
    if category_of(right.text) is None:
        return [(None, right.text)]
    rows = []
    for r in range(cell.row, cell.row + cell.row_span):
        cat = table.at(r, cell.col + cell.col_span)
        statement = table.at(r, cell.col + cell.col_span + 1)
        if cat is not None and statement is not None:
            rows.append((category_of(cat.text), statement.text))
    return rows


def _left_of(table: Table, cell):
    return table.at(cell.row, cell.col - 1) if cell.col > 0 else None


def fix_code(code: str) -> str:
    return LATIN_ROMAN_RE.sub(lambda m: LATIN_ROMAN[m.group(1)], code)


def _continues(previous, chapter: str | None, letter: str) -> bool:
    """쪽 나눔으로 갈라진 표의 뒷부분인가: 같은 장의 바로 앞 항목이 이 수준보다 앞 수준에서 끝났다."""
    return previous is not None and previous.chapter == chapter and bool(previous.levels) and letter > previous.levels[-1]["level"]


def _standard_table(table: Table, state: _State, result: ParseResult) -> None:
    by_code: dict[str, RawStandard] = {}
    for cell in table.cells:
        if not LEVEL_RE.match(cell.text):
            continue
        left = _left_of(table, cell)
        match = CODE_RE.search(left.text) if left is not None else None
        last = result.standards[-1] if result.standards else None
        if match is None:
            if left is None and _continues(last, state.chapter, cell.text):
                for _category, statement in _level_rows(table, cell):
                    last.levels.append({"level": cell.text, "statement": statement})
                continue
            result.problems.append(f"코드 없는 성취기준별 수준 칸: {state.chapter} {cell.text}")
            continue
        code = f"[{fix_code(match.group(1))}]"
        raw = by_code.get(code)
        if raw is None and last is not None and last.code == code and _continues(last, state.chapter, cell.text):
            raw = by_code[code] = last
        if raw is None:
            raw = RawStandard(code, left.text[match.end():].strip(), state.chapter)
            by_code[code] = raw
            result.standards.append(raw)
            if code != match.group(0):
                result.code_fixes.append({"source": match.group(0), "fixed": code})
            state.prefixes.add(code_prefix(code[1:-1]))
        for _category, statement in _level_rows(table, cell):
            raw.levels.append({"level": cell.text, "statement": statement})


def _clean_area_label(label: str | None, chapter: str | None) -> str | None:
    if label is None:
        return None
    label = re.sub(r"^\([0-9]+\)\s*", "", label.strip())  # '(1) 컴퓨팅 시스템' → '컴퓨팅 시스템'
    return label or None


def _strip_chapter(label: str | None, chapter: str | None, ref_areas: set) -> str | None:
    """'공통영어2 이해' 처럼 영역 칸에 과목 이름이 붙은 경우, 떼어야 성취기준 데이터의 영역 이름과 맞을 때만 뗀다."""
    if label is None or not chapter or not label.startswith(chapter + " "):
        return label
    names = {squash(a) for a in ref_areas if a}
    stripped = label[len(chapter):].strip()
    return stripped if squash(label) not in names and squash(stripped) in names else label


def _area_table(table: Table, state: _State, result: ParseResult) -> None:
    """영역 칸은 위치가 아니라 이름 글자로 묶는다(쪽 나눔으로 한 영역 칸이 둘로 끊긴 표가 있다)."""
    by_label: dict = {}
    for cell in table.cells:
        if not LEVEL_RE.match(cell.text):
            continue
        left = _left_of(table, cell)
        label = _clean_area_label(left.text, state.chapter) if left is not None else None
        raw = by_label.get(label)
        last = result.areas[-1] if result.areas else None
        if raw is None and _continues(last, state.chapter, cell.text) and label in (None, last.label):
            raw = by_label[label] = last
        if raw is None:
            state.area_count += 1
            raw = RawArea(
                chapter=state.chapter,
                label=label if label is not None else _clean_area_label(state.area_label, state.chapter),
                index=state.area_count,
                prefixes=tuple(sorted(state.prefixes)),
            )
            by_label[label] = raw
            result.areas.append(raw)
        for category, statement in _level_rows(table, cell):
            raw.levels.append({"level": cell.text, "category": category, "statement": statement})


def _on_paragraph(text: str, state: _State) -> None:
    plain = PAGE_HEADER_RE.sub("", text).strip()
    chapter = CHAPTER_RE.search(plain) or CHAPTER_SHORT_RE.match(plain)
    if chapter:
        name = chapter.group(1).strip()
        if name != state.chapter:
            state.chapter, state.mode, state.area_count, state.prefixes = name, None, 0, set()
        if chapter.re is CHAPTER_RE and chapter.group(2):
            state.area_label = AREA_PARA_RE.match(chapter.group(2)).group(2)
        return
    area = AREA_PARA_RE.match(text.strip())
    if area:
        state.area_label = area.group(2)


def parse_blocks(blocks: list) -> ParseResult:
    """펼친 문단·표 목록에서 성취기준별·영역별 성취수준을 뽑는다."""
    result = ParseResult()
    state = _State()
    for block in blocks:
        if isinstance(block, Paragraph):
            _on_paragraph(block.text, state)
            continue
        if block.rows == 1 and block.cols == 2:
            label = block.cells[-1].text.strip() if block.cells else ""
            state.mode = {SECTION_STANDARD: "standard", SECTION_AREA: "area"}.get(label)
            state.area_label = None
            continue
        if state.chapter is None or state.mode is None:
            continue
        if state.mode == "standard":
            _standard_table(block, state, result)
        else:
            _area_table(block, state, result)
    return result


# ---------------------------------------------------------------- 기준 데이터


@dataclass(frozen=True)
class Reference:
    standards: dict  # code -> list of standard items
    subject_ids: frozenset


def load_reference(data_dir: Path) -> Reference:
    standards: dict = {}
    for item in json.loads((data_dir / "standards.json").read_text(encoding="utf-8"))["items"]:
        standards.setdefault(item["code"], []).append(item)
    subjects = json.loads((data_dir / "subjects.json").read_text(encoding="utf-8"))["items"]
    return Reference(standards, frozenset(s["id"] for s in subjects))


def _source_ref(source: dict, publisher: str) -> dict:
    return {
        "id": source["id"],
        "document": source["document"],
        "url": POST_URL.format(post=source["post"]),
        "publisher": publisher,
        "year": source["year"],
    }


def _scale(letters: list[str]) -> str:
    return "".join(dict.fromkeys(letters))


def match_standard(raw: RawStandard, matches: list[dict]) -> dict | None:
    """코드가 두 과목에 쓰이면(예: [12심독01-01]) 장 제목의 과목 이름, 그다음 문장으로 가린다."""
    if len(matches) <= 1:
        return matches[0] if matches else None
    for key, want in (("subject", raw.chapter or ""), ("statement", raw.standard_text)):
        hits = [m for m in matches if squash(m.get(key, "")) == squash(want)]
        if len(hits) == 1:
            return hits[0]
    return None


def build_items(parsed: ParseResult, source: dict, publisher: str, ref: Reference, report: dict) -> list[dict]:
    """한 문서의 뽑은 결과를 항목으로 만들고, 어긋난 점을 report 에 적는다."""
    src = _source_ref(source, publisher)
    items: list[dict] = []
    subject_of_prefix: dict[str, str] = {}
    for raw in parsed.standards:
        matches = ref.standards.get(raw.code, [])
        std = match_standard(raw, matches)
        if std is None:
            report["errors"].append(f"{raw.code}: standards.json 에 {len(matches)}개 있음 ({raw.chapter})")
            continue
        subject_of_prefix[code_prefix(raw.code[1:-1])] = std["subjectId"]
        scale = _scale([lv["level"] for lv in raw.levels])
        if scale not in SCALES or len(raw.levels) != len(scale):
            report["errors"].append(f"{raw.code}: 수준 차례가 이상함 ({''.join(lv['level'] for lv in raw.levels)})")
        if squash(raw.standard_text) != squash(std["statement"]):
            report["standardTextDiffs"].append({"code": raw.code, "source": raw.standard_text, "standards.json": std["statement"]})
        items.append({
            "id": f"al:{std.get('id', raw.code)}",
            "type": "standardLevels",
            "standardCode": raw.code,
            "subjectId": std["subjectId"],
            "sourceSubject": raw.chapter,
            "levelScale": scale,
            "levels": raw.levels,
            "curriculumVersion": "2022",
            "source": src,
            "origin": "official",
            "reviewed": False,
        })
    for raw in parsed.areas:
        items.extend(_area_item(raw, src, ref, subject_of_prefix, report))
    return items


def _area_item(raw: RawArea, src: dict, ref: Reference, subject_of_prefix: dict, report: dict) -> list[dict]:
    subjects = {subject_of_prefix.get(p) for p in raw.prefixes} - {None}
    subject_id = next(iter(subjects)) if len(subjects) == 1 else None
    # 코드 앞자리가 두 과목에 쓰이면(예: 12스생 = 스포츠 생활, 스페인어권 문화) 이 과목의 성취기준만 잇는다
    rows = [
        row for code, found in ref.standards.items()
        if code_prefix(code[1:-1]) in raw.prefixes and code_area_number(code[1:-1]) == raw.index
        for row in found if row["subjectId"] == subject_id
    ]
    if not rows:
        report["errors"].append(f"영역별 성취수준 {raw.chapter} ({raw.index}) {raw.label}: 과목이나 성취기준을 잇지 못함")
        return []
    codes = sorted({row["code"] for row in rows})
    ref_areas = {row["area"] for row in rows}
    raw.label = _strip_chapter(raw.label, raw.chapter, ref_areas)
    if raw.label is None or squash(raw.label) not in {squash(a) for a in ref_areas if a}:
        report["areaNameDiffs"].append({"chapter": raw.chapter, "index": raw.index, "source": raw.label, "standards.json": sorted(a for a in ref_areas if a)})
    letters = [lv["level"] for lv in raw.levels]
    scale = _scale(letters)
    if scale not in SCALES:
        report["errors"].append(f"영역별 성취수준 {raw.chapter} ({raw.index}): 수준 차례가 이상함 ({scale})")
    area_id = f"al:area:{'+'.join(raw.prefixes)}-{raw.index:02d}"
    if any(len(ref.standards[code]) > 1 for code in codes):  # 코드가 두 과목에 쓰이면 standards.json 처럼 '|과목' 을 붙인다
        area_id += "|" + rows[0]["subject"]
    return [{
        "id": area_id,
        "type": "areaLevels",
        "subjectId": subject_id,
        "sourceSubject": raw.chapter,
        "area": raw.label,
        "areaIndex": raw.index,
        "standardCodes": codes,
        "levelScale": scale,
        "levels": raw.levels,
        "curriculumVersion": "2022",
        "source": src,
        "origin": "official",
        "reviewed": False,
    }]


def find_missing(items: list[dict], ref: Reference) -> list[str]:
    """다룬 (코드 앞자리, 과목)에 속하는데 성취기준별 성취수준이 없는 성취기준 id."""
    std_items = [i for i in items if i["type"] == "standardLevels"]
    have = {i["id"][3:] for i in std_items}
    covered = {(code_prefix(i["standardCode"][1:-1]), i["subjectId"]) for i in std_items}
    return sorted(
        row.get("id", code)
        for code, rows in ref.standards.items()
        for row in rows
        if (code_prefix(code[1:-1]), row["subjectId"]) in covered and row.get("id", code) not in have
    )


def apply_text_fixes(blocks: list, fixes: list[dict]) -> tuple[list, list[int]]:
    """sources.json 의 textFixes(원문 오탈자 고침)를 문단·칸 글에 적용한다. 고침마다 적용한 횟수를 돌려준다."""
    used = [0] * len(fixes)

    def fix(text: str) -> str:
        for k, f in enumerate(fixes):
            if f["from"] in text:
                used[k] += text.count(f["from"])
                text = text.replace(f["from"], f["to"])
        return text

    out = []
    for block in blocks:
        if isinstance(block, Paragraph):
            out.append(Paragraph(fix(block.text)))
        else:
            cells = tuple(replace(c, paragraphs=tuple(fix(t) for t in c.paragraphs)) for c in block.cells)
            out.append(replace(block, cells=cells))
    return out, used


def new_report() -> dict:
    return {"errors": [], "problems": [], "codeFixes": [], "textFixes": [], "standardTextDiffs": [], "areaNameDiffs": [], "missing": [], "documents": []}


def convert(input_dir: Path, manifest: dict, ref: Reference) -> tuple[list[dict], dict]:
    report = new_report()
    items: list[dict] = []
    for source in manifest["sources"]:
        path = input_dir / f"{source['post']}_{Path(source['fileName']).stem}.hwpx"
        if not path.is_file():
            report["errors"].append(f"입력 파일이 없음: {path.name}")
            continue
        fixes = source.get("textFixes", [])
        blocks, used = apply_text_fixes(read_blocks(str(path)), fixes) if fixes else (read_blocks(str(path)), [])
        for f, n in zip(fixes, used):
            report["textFixes"].append({"source": source["id"], **f, "applied": n})
            if n == 0:
                report["errors"].append(f"{source['id']}: 원문 고침이 쓰이지 않음: {f['from']}")
        parsed = parse_blocks(blocks)
        report["problems"].extend(f"{source['id']}: {p}" for p in parsed.problems)
        report["codeFixes"].extend({"source": source["id"], **f} for f in parsed.code_fixes)
        doc_items = build_items(parsed, source, manifest["publisher"], ref, report)
        report["documents"].append({
            "id": source["id"],
            "standardLevels": sum(i["type"] == "standardLevels" for i in doc_items),
            "areaLevels": sum(i["type"] == "areaLevels" for i in doc_items),
        })
        items.extend(doc_items)
    ids = [i["id"] for i in items]
    report["errors"].extend(f"id 가 겹침: {d}" for d in sorted({x for x in ids if ids.count(x) > 1}))
    report["errors"].extend(f"{i['id']}: subjects.json 에 없는 과목 {i['subjectId']}" for i in items if i["subjectId"] not in ref.subject_ids)
    report["missing"] = find_missing(items, ref)
    return items, report


def counts(items: list[dict]) -> dict:
    return {
        "standardLevels": sum(i["type"] == "standardLevels" for i in items),
        "areaLevels": sum(i["type"] == "areaLevels" for i in items),
        "statements": sum(len(i["levels"]) for i in items),
        "subjects": len({i["subjectId"] for i in items}),
    }


def render(items: list[dict], manifest: dict) -> str:
    """다른 모음 파일처럼 머리 부분 + 항목 한 줄씩."""
    head = {
        "schemaVersion": 1,
        "frameworkId": "kr-2022",
        "kind": "achievementLevels",
        "license": {
            "name": "공공누리 제2유형(출처표시-상업적 이용금지) — 조사상 추정, README.md 참고",
            "url": "https://www.kogl.or.kr/info/license.do",
            "attribution": f"{manifest['publisher']}, 2022 개정 교육과정에 따른 성취수준 ({manifest['distributor']} 성취수준 게시판 {manifest['board']})",
        },
        "sources": [
            {**_source_ref(s, manifest["publisher"]), "attachment": s["attachment"], "sha256": s["sha256"], "postedDate": s["postedDate"]}
            for s in manifest["sources"]
        ],
        "counts": counts(items),
        "count": len(items),
    }
    lines = [json.dumps(head, ensure_ascii=False)[:-1] + ',"items":[']
    lines.append(",\n".join(json.dumps(i, ensure_ascii=False, separators=(",", ":")) for i in items))
    lines.append("]}")
    return "\n".join(lines) + "\n"


def summary(items: list[dict], report: dict) -> str:
    c = counts(items)
    out = [
        f"과목 {c['subjects']}, 성취기준별 {c['standardLevels']}, 영역별 {c['areaLevels']}, 진술문 {c['statements']}",
        f"오류 {len(report['errors'])}, 빠진 성취기준 {len(report['missing'])}, 성취기준 문장 차이 {len(report['standardTextDiffs'])}, 영역 이름 차이 {len(report['areaNameDiffs'])}",
    ]
    out.extend(f"  오류: {e}" for e in report["errors"][:20])
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NCIC 성취수준 HWPX → levels.json")
    parser.add_argument("--input", required=True, type=Path, help="hwp_to_hwpx.ps1 이 만든 hwpx 폴더")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="standards.json, subjects.json 이 있는 폴더")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--report", type=Path, help="검사 결과 JSON 을 쓸 곳")
    parser.add_argument("--check", action="store_true", help="쓰지 않고 저장된 파일과 같은지만 본다")
    args = parser.parse_args(argv)

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    items, report = convert(args.input, manifest, load_reference(args.data))
    print(summary(items, report))
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    if report["errors"]:
        print("오류가 있어 파일을 쓰지 않습니다.")
        return 1
    text = render(items, manifest)
    if args.check:
        same = args.out.is_file() and args.out.read_text(encoding="utf-8") == text
        print("저장된 파일과 같음" if same else "저장된 파일과 다름")
        return 0 if same else 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"썼음: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
