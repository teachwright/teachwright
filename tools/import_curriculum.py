"""data/kr/2022 의 JSON(유일한 원천)에서 스킬이 읽는 교육과정 마크다운을 만든다.

입력: data/kr/2022/standards.json, core-ideas.json (Teachwright 형식, 만든 곳: packages/curriculum/scripts/build-kr-data.mjs)
      data/kr/2022/markdown/core-ideas-headers.json (핵심 아이디어 파일마다 맨 위에 붙는 설명 줄)
      data/kr/2022/teaching-assessment.json (교수⋅학습 및 평가, 처음 만든 곳: tools/convert_teaching_assessment.py)
      data/kr/2022/markdown/teaching-assessment-headers.json (교수⋅학습 및 평가 파일마다 맨 위에 붙는 설명 줄)
출력: shared/curriculum/2022/{elementary,middle,high}/<e|m|h><번호 3자리>.md, 2022/INDEX.md, core-ideas/<교과>.md,
      teaching-assessment/<교과>.md
      (파일 이름은 ASCII만 쓴다. claude.ai 스킬 업로드가 한글·괄호·+ 가 든 경로를 거부한다.
       교과군·과목 이름은 INDEX.md 표에 있다.)
content-elements/ 는 JSON에 없으므로 만들지도 지우지도 않는다.
teaching-assessment.json 이 없는 데이터 폴더에서는 teaching-assessment/ 도 만들지도 지우지도 않는다.

사용법:
    python tools/import_curriculum.py            # md 를 다시 쓴다
    python tools/import_curriculum.py --check    # 쓰지 않고, 저장된 md 와 바이트까지 같은지만 본다 (다르면 1)
    python tools/import_curriculum.py --data <data/kr/2022 폴더> --root <shared/curriculum 폴더>
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ROOT = REPO_ROOT / "shared" / "curriculum"
DEFAULT_DATA = REPO_ROOT / "data" / "kr" / "2022"
HEADERS_FILE = Path("markdown") / "core-ideas-headers.json"
TEACHING_FILE = "teaching-assessment.json"
TEACHING_HEADERS_FILE = Path("markdown") / "teaching-assessment-headers.json"
CONSIDERATIONS_HEADING = "### 영역별 성취기준 적용 시 고려 사항"
TEACHING_HEADING = "### 교수⋅학습 및 평가"
TEACHING_GROUPS = ("teachingLearning", "assessment")  # 가. 교수⋅학습, 나. 평가 (md 에 나오는 순서)
SOURCE = ("데이터: Teachwright Curriculum Atlas (교육부 고시 원문 기반) (CC BY 4.0) / "
          "원문: 교육부 고시 제2022-33호 및 국가교육위원회 고시 제2024-3호 (국가교육과정정보센터)")
# 외국어·국제 계열 선택 과목은 다른 고시의 별책이라 별책 표기에 고시 번호가 붙는다 (예: 별책23(2015-74호)).
TRACK_SOURCE = ("원문: {document} (국가교육과정정보센터). 2022 개정 총론(국가교육위원회 고시 제2024-3호)이 "
                "외국어·국제 계열 선택 과목에 이 원문을 쓰도록 정했다")
INDEX_TRACK_NOTE = ("교과군 '외국어 계열'·'국제 계열'은 교육부 고시 제2015-74호 [별책23]과 "
                    "국가교육위원회 고시 제2024-1호 [별책24] 원문에서 옮겼다 (총론에 따름)")
LEVEL_NAMES = {"elementary": "초등학교", "middle": "중학교", "high": "고등학교"}
STANDARD_FIELDS = ("code", "statement", "schoolLevel", "subjectGroup", "subject")  # 문자열이어야 한다
OPTIONAL_FIELDS = ("gradeGroup", "category", "area", "explanation")  # 문자열 또는 null
# 같은 학교급·교과군의 과목을 한 파일에 이 크기(UTF-8 바이트)까지 담는다. 과목마다 한 파일이면 327개라
# claude.ai 스킬 제한(200개)을 넘는다. 한 과목은 쪼개지 않는다. 40KB 에서 외국어·국제 계열 59과목을 더하자 70개가 되어
# 파일이 가장 많은 스킬(class-slides)이 200개를 넘었으므로 48KB 로 올려 66개로 맞췄다 (2026-12-11)
MAX_FILE_BYTES = 48 * 1024
# 별책 15 하나에 함께 실린 초1~2 교과는 교과(군) 이름이 달라도 한 파일에 담는다 (파일 수 상한 때문)
INTEGRATED_GROUPS = ("바른 생활", "슬기로운 생활", "즐거운 생활")
AMENDMENT_NOTE = ("초1~2 '즐거운 생활'은 국가교육위원회 고시 제2026-1호로 같은 코드에 새 문장이 정해졌지만 "
                  "2028. 3. 1.부터 적용된다. 이 데이터는 현재 적용되는 문장이다.")
GENERATED = re.compile(r"[emh]\d{3}\.md")


def table_cell(text: str) -> str:
    """표 칸 안의 | 와 줄바꿈이 마크다운 표를 깨지 않게 한다."""
    return " ".join(text.splitlines()).replace("|", "\\|")


def file_name(level: str, number: int) -> str:
    """학교급 첫 글자와 학교급 안 순번으로 만든 ASCII 파일 이름 (예: middle 5번째 → m005.md)."""
    return f"{level[0]}{number:03d}.md"


def file_group(group: str) -> str:
    """같은 파일에 담을 묶음 이름. 보통은 교과(군) 그대로다."""
    return INTEGRATED_GROUPS[0] if group in INTEGRATED_GROUPS else group


def load_items(path: Path, kind: str) -> list[dict]:
    """Teachwright 모음 파일({kind, items: [...]})의 항목을 읽는다."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("kind") != kind or not isinstance(data.get("items"), list):
        raise ValueError(f"{path.name}: kind 가 '{kind}' 인 모음 파일이 아님")
    if not all(isinstance(item, dict) for item in data["items"]):
        raise ValueError(f"{path.name}: items 는 객체 목록이어야 함")
    return data["items"]


def _check_standard(item: dict) -> None:
    where = item.get("id") if isinstance(item.get("id"), str) else "id 없음"
    for key in STANDARD_FIELDS:
        if not isinstance(item.get(key), str):
            raise ValueError(f"{where}: '{key}' 값이 없거나 문자열이 아님")
    for key in OPTIONAL_FIELDS:
        if not isinstance(item.get(key) or "", str):
            raise ValueError(f"{where}: '{key}' 값이 문자열이 아님")
    if item["schoolLevel"] not in LEVEL_NAMES:
        raise ValueError(f"{where}: 'schoolLevel' 값을 모름 ({item['schoolLevel']})")


def group_standards(items: list[dict]) -> dict[tuple[str, str, str], list[dict]]:
    """(학교급, 교과군, 과목)마다 성취기준을 원래 순서대로 묶는다."""
    groups: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for item in items:
        _check_standard(item)
        groups[(item["schoolLevel"], item["subjectGroup"], item["subject"])].append(item)
    return dict(groups)


def source_line(items: list[dict]) -> str:
    """과목 파일의 출처 줄. 별책 표기에 고시 번호가 붙은 과목은 그 원문을 적는다."""
    source = items[0].get("source") or {}
    if "(" in str(source.get("book", "")) and source.get("document"):
        return TRACK_SOURCE.format(document=source["document"])
    return SOURCE


def render_subject(level: str, subject_group: str, subject: str, items: list[dict]) -> str:
    grades = ", ".join(sorted({r.get("gradeGroup") or "" for r in items} - {""}))
    categories = ", ".join(sorted({r.get("category") or "" for r in items} - {""}))
    lines = [f"# 2022 개정 / {LEVEL_NAMES[level]} / {subject_group} / {subject}", "",
             f"- 학년(군): {grades}", f"- 구분: {categories}", f"- 성취기준 수: {len(items)}", f"- {source_line(items)}", ""]
    areas: dict[str, list[dict]] = defaultdict(list)
    for item in items:  # 원래 순서를 지키며 영역별로 묶는다
        areas[item.get("area") or "영역 없음"].append(item)
    for area, rows in areas.items():
        lines += [f"## {area}", "", "| 코드 | 성취기준 |", "|---|---|"]
        lines += [f"| {table_cell(r['code'])} | {table_cell(r['statement'])} |" for r in rows]
        notes = [r for r in rows if r.get("explanation")]
        if notes:
            lines += ["", "### 성취기준 해설", ""]
            lines += [f"- **{r['code']}** {r['explanation']}" for r in notes]
        lines.append("")
    return "\n".join(lines)


def render_index(entries: list[tuple[str, str, str, str, int]]) -> str:
    lines = ["# 2022 개정 교육과정 성취기준 색인", "", f"- {SOURCE}", f"- {INDEX_TRACK_NOTE}", f"- 참고: {AMENDMENT_NOTE}", "",
             "학교급과 교과로 파일을 찾은 뒤 그 파일만 연다.", ""]
    for level in LEVEL_NAMES:
        lines += [f"## {LEVEL_NAMES[level]}", "", "| 교과군 | 과목 | 파일 | 성취기준 수 |", "|---|---|---|---|"]
        lines += [f"| {table_cell(group)} | {table_cell(subject)} | {level}/{name} | {count} |"
                  for lv, group, subject, name, count in entries if lv == level]
        lines.append("")
    return "\n".join(lines)


def render_standards(items: list[dict]) -> dict[str, str]:
    """성취기준 → {'2022/middle/m001.md': 내용, ..., '2022/INDEX.md': 색인}."""
    entries = []
    pages: dict[str, list[str]] = {}  # '학교급/파일 이름' → 과목 페이지들
    numbers: dict[str, int] = defaultdict(int)
    previous: tuple[str, str] | None = None
    for (level, group, subject), rows in sorted(group_standards(items).items(), key=lambda entry: (entry[0][0], file_group(entry[0][1]), entry[0])):
        page = render_subject(level, group, subject, rows)
        current = pages.get(f"{level}/{file_name(level, numbers[level])}") if numbers[level] else None
        used = len("\n".join(current).encode("utf-8")) if current else 0
        if previous != (level, file_group(group)) or current is None or used + len(page.encode("utf-8")) + 1 > MAX_FILE_BYTES:
            numbers[level] += 1
        name = file_name(level, numbers[level])
        pages.setdefault(f"{level}/{name}", []).append(page)
        entries.append((level, group, subject, name, len(rows)))
        previous = (level, file_group(group))
    if not entries:
        raise ValueError("성취기준이 하나도 없음")
    outputs = {f"2022/{path}": "\n".join(subject_pages) for path, subject_pages in pages.items()}
    outputs["2022/INDEX.md"] = render_index(entries)
    return outputs


def _core_idea_slug(item: dict) -> str:
    file = (item.get("source") or {}).get("file")
    match = re.fullmatch(r"core-ideas/([a-z-]+)\.md", file) if isinstance(file, str) else None
    if not match or not isinstance(item.get("statement"), str) or not isinstance(item.get("subjectTitle"), str):
        raise ValueError(f"{item.get('id', 'id 없음')}: source.file, statement, subjectTitle 을 읽을 수 없음")
    return match.group(1)


def _book(item: dict) -> str:
    return str(item["source"].get("book") or "").removeprefix("별책")


def _subject_note(first: dict, default_book: str, has_domains: bool) -> str | None:
    """과목 제목 아래 괄호 줄: 영역이 없으면 원문 쪽, 파일의 기본 별책과 다르면 별책 번호."""
    page = None if has_domains else first["source"].get("page")
    parts = [f"원문 {page}쪽"] if page is not None else []
    if _book(first) != default_book:
        parts.append(f"별책 {_book(first)}")
    return f"({', '.join(parts)})" if parts else None


def render_core_idea_file(slug: str, items: list[dict], header: list[str]) -> str:
    match = next((re.search(r"\[별책 (\d+)\]", line) for line in header if line.startswith("- 출처:")), None)
    if not match:
        raise ValueError(f"core-ideas/{slug}.md 머리말의 '- 출처:' 줄에서 별책 번호를 찾지 못함")
    lines = [*header, ""]
    subjects: list[list[dict]] = []
    for item in items:  # 과목 제목이 바뀔 때마다 새 과목
        if not subjects or subjects[-1][0]["subjectTitle"] != item["subjectTitle"]:
            subjects.append([])
        subjects[-1].append(item)
    for rows in subjects:
        has_domains = any(r.get("domain") for r in rows)
        lines += [f"## {rows[0]['subjectTitle']}", ""]
        note = _subject_note(rows[0], match.group(1), has_domains)
        if note:
            lines += [note, ""]
        domain = None
        for index, row in enumerate(rows):
            if has_domains and row.get("domain") != domain:
                domain = row.get("domain")
                page = row["source"].get("page")
                lines += [f"### {domain}{f' (원문 {page}쪽)' if page is not None else ''}", ""]
            lines.append(f"- {row['statement']}")
            last = index == len(rows) - 1
            if last or (has_domains and rows[index + 1].get("domain") != domain):
                lines.append("")
    return "\n".join(lines)


def render_core_ideas(items: list[dict], headers: dict[str, list[str]]) -> dict[str, str]:
    """핵심 아이디어 → {'core-ideas/<교과>.md': 내용}. 파일 순서와 문장 순서는 JSON 순서를 따른다."""
    by_file: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        by_file[_core_idea_slug(item)].append(item)
    missing = sorted(set(by_file) ^ set(headers))
    if missing:
        raise ValueError(f"핵심 아이디어 머리말과 데이터의 교과 파일이 맞지 않음: {', '.join(missing)}")
    return {f"core-ideas/{slug}.md": render_core_idea_file(slug, rows, headers[slug]) for slug, rows in by_file.items()}


def _text_lines(value: object, where: str) -> list[str]:
    """한 줄짜리 글자열 목록인지 본다. 빈 줄이나 줄바꿈이 든 값은 md 를 원문과 다르게 만든다."""
    if not isinstance(value, list) or not all(isinstance(line, str) and line and "\n" not in line and "\r" not in line
                                              for line in value):
        raise ValueError(f"{where}: 비어 있지 않은 한 줄짜리 글자열 목록이어야 함")
    return value


def _teaching_slug(item: dict) -> str:
    file = (item.get("source") or {}).get("file")
    match = re.fullmatch(r"teaching-assessment/([a-z-]+)\.md", file) if isinstance(file, str) else None
    if not match or not isinstance(item.get("subjectTitle"), str) or not item["subjectTitle"]:
        raise ValueError(f"{item.get('id', 'id 없음')}: source.file, subjectTitle 을 읽을 수 없음")
    return match.group(1)


def _consideration_lines(area: object, where: str) -> list[str]:
    """영역 하나: '#### (n) 영역 이름 [첫 코드]~[끝 코드]' 제목과 문단들."""
    if not isinstance(area, dict) or not all(isinstance(area.get(key), str) and area[key]
                                             for key in ("area", "firstCode", "lastCode")):
        raise ValueError(f"{where}: 고려 사항에 area, firstCode, lastCode 가 있어야 함")
    number = area.get("number")
    if number is not None and (not isinstance(number, int) or isinstance(number, bool)):
        raise ValueError(f"{where}: 고려 사항의 number 는 정수 또는 null 이어야 함")
    prefix = "" if number is None else f"({number}) "
    return [f"#### {prefix}{area['area']} {area['firstCode']}~{area['lastCode']}", "",
            *_text_lines(area.get("paragraphs"), where), ""]


def _group_lines(group: object, where: str) -> list[str]:
    """'가. 교수⋅학습' 같은 묶음: 제목, 소제목 앞의 문단, 소제목((1) 방향, (2) 방법)과 그 문단들."""
    if group is None:
        return []
    if not isinstance(group, dict) or not isinstance(group.get("sections"), list):
        raise ValueError(f"{where}: 묶음에 heading, paragraphs, sections 가 있어야 함")
    lines = _text_lines([group.get("heading"), *_text_lines(group.get("paragraphs"), where)], where)
    for section in group["sections"]:
        if not isinstance(section, dict):
            raise ValueError(f"{where}: sections 는 객체 목록이어야 함")
        lines += _text_lines([section.get("heading"), *_text_lines(section.get("paragraphs"), where)], where)
    return lines


def render_teaching_subject(item: dict) -> list[str]:
    """과목 하나의 줄들. 원문 줄을 그대로 쓰고, 빈 줄은 제목 앞뒤에만 둔다."""
    where = str(item.get("id", "id 없음"))
    lines = [f"## {item['subjectTitle']}", ""]
    considerations = item.get("considerations")
    if not isinstance(considerations, list):
        raise ValueError(f"{where}: considerations 는 목록이어야 함")
    if considerations:
        lines += [CONSIDERATIONS_HEADING, ""]
        for area in considerations:
            lines += _consideration_lines(area, where)
    lines += [TEACHING_HEADING, ""]
    for key in TEACHING_GROUPS:
        lines += _group_lines(item.get(key), where)
    return [*lines, *_text_lines(item.get("trailing"), where), ""]


def render_teaching_assessment(items: list[dict], headers: dict[str, list[str]]) -> dict[str, str]:
    """교수⋅학습 및 평가 → {'teaching-assessment/<교과>.md': 내용}. 파일 순서와 과목 순서는 JSON 순서를 따른다."""
    by_file: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        by_file[_teaching_slug(item)].append(item)
    missing = sorted(set(by_file) ^ set(headers))
    if missing:
        raise ValueError(f"교수⋅학습 및 평가 머리말과 데이터의 교과 파일이 맞지 않음: {', '.join(missing)}")
    outputs = {}
    for slug, rows in by_file.items():
        lines = [*headers[slug], ""]
        for row in rows:
            lines += render_teaching_subject(row)
        outputs[f"teaching-assessment/{slug}.md"] = "\n".join(lines)
    return outputs


def _load_headers(path: Path, name: Path) -> dict[str, list[str]]:
    headers = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(headers, dict) or not all(isinstance(v, list) for v in headers.values()):
        raise ValueError(f"{name.as_posix()}: 교과 파일 이름 → 줄 목록 꼴이어야 함")
    return headers


def build_outputs(data_dir: Path = DEFAULT_DATA) -> dict[str, str]:
    """JSON 원천에서 만들 md 전체 (shared/curriculum 기준 상대 경로 → 내용)."""
    headers = _load_headers(data_dir / HEADERS_FILE, HEADERS_FILE)
    outputs = render_standards(load_items(data_dir / "standards.json", "standards"))
    outputs.update(render_core_ideas(load_items(data_dir / "core-ideas.json", "coreIdeas"), headers))
    if (data_dir / TEACHING_FILE).is_file():  # 선택 묶음: 없으면 teaching-assessment/ 를 건드리지 않는다
        teaching_headers = _load_headers(data_dir / TEACHING_HEADERS_FILE, TEACHING_HEADERS_FILE)
        outputs.update(render_teaching_assessment(load_items(data_dir / TEACHING_FILE, "teachingAssessment"), teaching_headers))
    return outputs


def _stale_files(outputs: dict[str, str], root: Path) -> list[Path]:
    """지난번에 만든 파일 중 이번에는 없는 것 (예: m012.md). 손으로 둔 다른 파일은 건드리지 않는다."""
    found = [path for level in LEVEL_NAMES for path in (root / "2022" / level).glob("*.md") if GENERATED.fullmatch(path.name)]
    found += list((root / "core-ideas").glob("*.md"))
    if any(path.startswith("teaching-assessment/") for path in outputs):
        found += list((root / "teaching-assessment").glob("*.md"))
    return [path for path in found if path.relative_to(root).as_posix() not in outputs]


def differences(outputs: dict[str, str], root: Path) -> list[str]:
    """저장된 md 와 바이트까지 다른 파일 (없는 파일, 남은 옛 파일 포함)."""
    different = [path for path, text in sorted(outputs.items())
                 if not (root / path).is_file() or (root / path).read_bytes() != text.encode("utf-8")]
    return different + [f"{path.relative_to(root).as_posix()} (남은 옛 파일)" for path in _stale_files(outputs, root)]


def write_outputs(outputs: dict[str, str], root: Path) -> None:
    for stale in _stale_files(outputs, root):
        stale.unlink()
    for path, text in outputs.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))  # 줄바꿈은 운영체제와 상관없이 LF


def main(argv: list[str] | None = None, root: Path = DEFAULT_ROOT) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="import_curriculum.py", description="data/kr JSON → shared/curriculum md")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="data/kr/2022 폴더")
    parser.add_argument("--root", type=Path, default=root, help="shared/curriculum 폴더")
    parser.add_argument("--check", action="store_true", help="쓰지 않고 저장된 md 와 같은지만 본다")
    try:
        args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as exit_:
        return int(exit_.code or 0)
    try:
        outputs = build_outputs(args.data)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:  # JSONDecodeError 는 ValueError
        sys.stdout.write(f"입력 오류: {args.data} 를 처리할 수 없음 ({type(error).__name__}: {error})\n")
        return 1
    if args.check:
        different = differences(outputs, args.root)
        if different:
            sys.stdout.write("JSON 원천과 md 가 다릅니다. `python tools/import_curriculum.py` 로 다시 만드세요.\n")
            sys.stdout.write("".join(f"- {path}\n" for path in different))
            return 1
        sys.stdout.write(f"같음: md {len(outputs)}개가 JSON 원천과 바이트까지 같습니다.\n")
        return 0
    write_outputs(outputs, args.root)
    sys.stdout.write(f"완료: md {len(outputs)}개를 썼습니다 ({args.root}).\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
