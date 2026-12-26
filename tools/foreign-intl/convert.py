"""외국어·국제 계열 선택 과목 교육과정 원문(HWPX)에서 성취기준을 뽑아 tools/foreign-intl/standards.json 을 만든다.

쓰는 곳: tools/foreign-intl/README.md 의 "다시 만드는 법". 결과 파일은 packages/curriculum/scripts/build-kr-data.mjs 의
--extra 입력(기본값)이 되어 data/kr/2022/standards.json 에 합쳐진다. 표준 라이브러리만 쓴다.

    python -I tools/foreign-intl/convert.py --input <폴더>           # 만들고 검사
    python -I tools/foreign-intl/convert.py --input <폴더> --check   # 저장된 파일과 같은지만

입력 폴더에는 sources.json 의 첨부 번호로 이름 붙인 `<attNo>.hwpx`(hwp_to_hwpx.ps1 로 바꾼 것)가 있어야 한다.
같은 이름의 `<attNo>.hwp` 가 함께 있으면 sha256 도 확인한다.

읽는 규칙
- 과목 절: 문단 전체가 sources.json 의 과목 이름이고, 다음 글 있는 문단이 '1. 성격' 또는 '1. 목표'인 곳 (목차는 건너뛴다).
- 과목 절 안에서 '나. 성취기준' 문단부터 '3.'·'4.'로 시작하는 교수·학습 문단 앞까지를 읽는다.
- '(1) 듣기' 같은 문단은 영역 이름이다. 영역 문단이 없는 과목은 영역이 없다(null).
- 문단이나 표 칸 글을 성취기준 코드로 나눠, 코드 뒤 글을 다음 코드 앞까지 성취기준 문장으로 본다. 영역 설명 문단은 버린다.
- 과목 하나의 코드는 앞자리(예: 12독회Ⅰ-)가 모두 같아야 한다. 원문 오기는 sources.json 의 codeFixes 로만 고친다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "achievement-levels"))
from hwpx_blocks import Paragraph, Table, read_blocks  # noqa: E402

DEFAULT_MANIFEST = HERE / "sources.json"
DEFAULT_OUT = HERE / "standards.json"
SCHEMA_VERSION = 1

CODE_RE = re.compile(r"\[\s*(12[^\[\]]{1,12}?\d{2}\s*-\s*\d{2})\s*\]")
CODE_TAIL_RE = re.compile(r"(\d{2})-(\d{2})$")
SECTION_START_RE = re.compile(r"^1\.\s*(성격|목표)")
STANDARDS_START_RE = re.compile(r"^나\.\s*성취기준\s*$")
STANDARDS_END_RE = re.compile(r"^[34]\.\s*교수")
AREA_RE = re.compile(r"^\((\d+)\)\s*(\S.*?)\s*$")


@dataclass
class Found:
    subject: str
    code: str
    statement: str
    area: str | None
    area_number: int | None


@dataclass
class Parsed:
    standards: list = field(default_factory=list)
    subjects_seen: list = field(default_factory=list)


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def block_texts(blocks: list) -> list[tuple[str, bool]]:
    """(글, 문단인가). 표는 칸마다 한 글로 펼친다."""
    out: list[tuple[str, bool]] = []
    for block in blocks:
        if isinstance(block, Paragraph):
            out.append((block.text, True))
        elif isinstance(block, Table):
            out.extend((cell.text, False) for cell in block.cells)
    return out


def split_standards(text: str) -> list[tuple[str, str]]:
    """'[코드] 문장 [코드] 문장' → [(코드, 문장)]. 코드 안 공백은 지운다."""
    matches = list(CODE_RE.finditer(text))
    pairs = []
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        pairs.append((re.sub(r"\s+", "", match.group(1)), clean(text[match.end():end])))
    return pairs


def code_prefix(code: str) -> str:
    return CODE_TAIL_RE.sub("", code)


def parse(blocks: list, names: set[str]) -> Parsed:
    texts = block_texts(blocks)
    result = Parsed()
    subject = None
    reading = False
    area: tuple[int, str] | None = None
    for index, (raw, is_paragraph) in enumerate(texts):
        text = clean(raw)
        if not text:
            continue
        if is_paragraph and text in names:
            following = next((clean(t) for t, p in texts[index + 1:] if p and clean(t)), "")
            if SECTION_START_RE.match(following):
                subject, reading, area = text, False, None
                result.subjects_seen.append(text)
                continue
        if subject is None:
            continue
        if is_paragraph and STANDARDS_START_RE.match(text):
            reading = True
            continue
        if not reading:
            continue
        if is_paragraph and STANDARDS_END_RE.match(text):
            reading = False
            continue
        if is_paragraph and (m := AREA_RE.match(text)) and not CODE_RE.search(text):
            area = (int(m.group(1)), m.group(2))
            continue
        for code, statement in split_standards(raw):
            result.standards.append(Found(subject, code, statement, area[1] if area else None, area[0] if area else None))
    return result


def apply_code_fixes(found: list[Found], fixes: list[dict]) -> list[int]:
    used = [0] * len(fixes)
    for item in found:
        for k, fix in enumerate(fixes):
            if item.subject == fix["subject"] and item.code.startswith(fix["from"]):
                item.code = fix["to"] + item.code[len(fix["from"]):]
                used[k] += 1
    return used


def check_subject(subject: str, items: list[Found], problems: list[str]) -> None:
    prefixes = sorted({code_prefix(i.code) for i in items})
    if len(prefixes) != 1:
        problems.append(f"{subject}: 코드 앞자리가 하나가 아님 {prefixes}")
    codes = [i.code for i in items]
    if len(set(codes)) != len(codes):
        problems.append(f"{subject}: 과목 안에서 코드가 겹침")
    for item in items:
        if not item.statement:
            problems.append(f"{item.code}: 성취기준 문장이 비어 있음")
        number = int(CODE_TAIL_RE.search(item.code).group(1))
        if item.area_number is not None and number != item.area_number:
            problems.append(f"{item.code}: 영역 번호({item.area_number})와 코드의 영역 번호가 다름")


def row(item: Found, doc: dict, category: str) -> dict:
    return {
        "code": f"[{item.code}]",
        "school_level": "고등학교",
        "grade_group": "고등학교 선택 과목",
        "subject_group": doc["subjectGroup"],
        "subject": item.subject,
        "area": item.area,
        "content": item.statement,
        "explanation": None,
        "curriculum_category": category,
        "source_book": doc["book"],
        "source_doc": doc["document"],
    }


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def convert_document(input_dir: Path, doc: dict, category: str, report: dict) -> list[dict]:
    hwpx = input_dir / f"{doc['attNo']}.hwpx"
    if not hwpx.is_file():
        report["errors"].append(f"입력 파일이 없음: {hwpx.name}")
        return []
    hwp = input_dir / f"{doc['attNo']}.hwp"
    if hwp.is_file() and sha256_of(hwp) != doc["sha256"]:
        report["errors"].append(f"{hwp.name}: sha256 이 sources.json 과 다름")
    wanted, excluded = doc["subjects"], doc["excludedSubjects"]
    parsed = parse(read_blocks(str(hwpx)), set(wanted) | set(excluded))
    used = apply_code_fixes(parsed.standards, doc["codeFixes"])
    for fix, count in zip(doc["codeFixes"], used):
        report["codeFixes"].append({"document": doc["id"], "subject": fix["subject"], "from": fix["from"], "to": fix["to"], "applied": count})
        if count == 0:
            report["errors"].append(f"{doc['id']}: 쓰이지 않은 코드 고침 {fix['from']} → {fix['to']}")
    for name in wanted + excluded:
        seen = parsed.subjects_seen.count(name)
        if seen != 1:
            report["errors"].append(f"{doc['id']}: 과목 절 '{name}'을 {seen}번 찾음")
    rows = []
    for name in wanted:
        items = [i for i in parsed.standards if i.subject == name]
        if not items:
            report["errors"].append(f"{name}: 성취기준이 없음")
            continue
        check_subject(name, items, report["errors"])
        rows.extend(row(i, doc, category) for i in items)
        report["subjects"].append({"document": doc["id"], "subject": name, "standards": len(items), "areas": len({i.area for i in items})})
    report["excludedStandards"] += sum(1 for i in parsed.standards if i.subject in excluded)
    return rows


def convert(input_dir: Path, manifest: dict) -> tuple[list[dict], dict]:
    report = {"errors": [], "codeFixes": [], "subjects": [], "excludedStandards": 0}
    rows: list[dict] = []
    for doc in manifest["documents"]:
        rows.extend(convert_document(input_dir, doc, manifest["category"], report))
    codes = [r["code"] for r in rows]
    report["errors"].extend(f"코드가 겹침: {c}" for c in sorted({c for c in codes if codes.count(c) > 1}))
    return rows, report


def render(rows: list[dict], manifest: dict) -> str:
    sources = [
        {key: doc[key] for key in ("id", "notice", "noticeDate", "book", "document", "attNo", "fileName", "sha256", "ncicPath")}
        for doc in manifest["documents"]
    ]
    head = {
        "schemaVersion": SCHEMA_VERSION,
        "kind": "extraStandards",
        "description": manifest["description"],
        "basis": manifest["basis"],
        "sources": sources,
        "codeFixes": [{"document": doc["id"], **fix} for doc in manifest["documents"] for fix in doc["codeFixes"]],
        "count": len(rows),
    }
    text = json.dumps(head, ensure_ascii=False, indent=2)[:-2]
    body = ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
    return f'{text},\n  "rows": [\n{body}\n]}}\n'


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="외국어·국제 계열 교육과정 HWPX → standards.json")
    parser.add_argument("--input", required=True, type=Path, help="<attNo>.hwpx 가 있는 폴더")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--check", action="store_true", help="쓰지 않고 저장된 파일과 같은지만 본다")
    args = parser.parse_args(argv)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    rows, report = convert(args.input, manifest)
    for line in report["subjects"]:
        print(f"{line['subject']}: 성취기준 {line['standards']}개, 영역 {line['areas']}개")
    print(f"성취기준 {len(rows)}개, 과목 {len(report['subjects'])}개, 들여오지 않은 과목의 성취기준 {report['excludedStandards']}개")
    for fix in report["codeFixes"]:
        print(f"코드 고침 {fix['subject']}: {fix['from']} → {fix['to']} ({fix['applied']}곳)")
    if report["errors"]:
        print(f"\n문제 {len(report['errors'])}건:")
        for error in report["errors"][:40]:
            print(f"- {error}")
        return 1
    text = render(rows, manifest)
    if args.check:
        same = args.out.is_file() and args.out.read_text(encoding="utf-8") == text
        print("저장된 파일과 같습니다." if same else f"저장된 파일과 다릅니다: {args.out}")
        return 0 if same else 1
    args.out.write_text(text, encoding="utf-8", newline="\n")
    print(f"쓰기: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
