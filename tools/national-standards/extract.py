"""2022 개정 교육과정 고시 별책 원문(HWPX)에서 초·중·고 모든 과목의 성취기준을 뽑아 standards.json 을 만든다.

쓰는 곳: tools/national-standards/README.md 의 "다시 만드는 법". 결과는 packages/curriculum/scripts/build-kr-data.mjs 의 입력이다.
외국어·국제 계열(2015 개정 별책23·24)은 tools/foreign-intl/convert.py 가 맡는다. 표준 라이브러리만 쓴다.

    python -I tools/national-standards/extract.py --input <폴더>            # 만들기
    python -I tools/national-standards/extract.py --input <폴더> --check    # 쓰지 않고, 저장된 파일과 같은지만

입력 폴더에는 sources.json 의 id 로 이름 붙인 `<id>.hwpx` 가 있어야 한다 (hwp_to_hwpx.ps1 로 바꾼 것).

읽는 규칙
- '나. 성취기준' 문단부터 '3. 교수⋅학습 및 평가' 문단 앞까지를 읽는다. 그 안의 '(1) 이름'이 영역이다.
- 성취기준 문장: 표 칸의 문단이 코드로 시작하는 것. 코드 없는 다음 문단은 앞 문장에 잇는다.
- 해설: '성취기준 해설' 아래 문단. '[코드, 코드∼번호]'처럼 묶은 표기는 그 코드 모두의 해설이다. 코드 바로 뒤에 조사가 붙으면('[4사02-01]은') 원문 문단을
  그대로 두고, 아니면 앞의 코드만 뗀다. 코드 없는 문단은 바로 앞 해설에 잇는다. 앞 해설이 없으면 영역 전체 설명(areaNotes)으로 따로 둔다.
- 고려 사항: '성취기준 적용 시 고려 사항' 아래 문단과 표 글을 영역마다 모은다.
- 과목은 코드 앞부분(예: 9과)으로 정한다. 과목 목록과 앞부분은 sources.json 에 있고, 목록에 없는 코드가 나오면 오류다.
- 수식은 equations.json 의 글로 바꾼다. 목록에 없는 수식이 나오면 오류다. 원문 오기는 sources.json 의 fixes 로만 고친다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "achievement-levels"))
sys.path.insert(0, str(HERE.parent))
from hwpx_blocks import Paragraph, read_blocks  # noqa: E402
from standards_audit import fix_text  # noqa: E402

DEFAULT_MANIFEST = HERE / "sources.json"
DEFAULT_EQUATIONS = HERE / "equations.json"
DEFAULT_OUT = HERE / "standards.json"
SCHEMA_VERSION = 1
WORKERS = 4

STANDARDS_START = re.compile(r"^나\. ?성취기준$")
STANDARDS_END = re.compile(r"^(?:3\. ?교수|가\. ?내용 ?체계$)")  # 통합과학2 처럼 한 과목 안에서 내용 체계가 다시 나오기도 한다
SUBJECT_START = re.compile(r"^1\. ?성격")
AREA = re.compile(r"^\((\d+)\) ?(\S.*)$")
EXPLANATION_HEAD = re.compile(r"^\(가\) ?(?:영역 ?)?성취기준 ?해설$")
CONSIDERATION_HEAD = re.compile(r"^\((?:나|\d+)\) ?(?:영역 ?)?성취기준 ?적용 ?시 ?고려 ?사항$")
ACTIVITIES_HEAD = "<탐구 활동>"
SUBHEAD = re.compile("^[\U000f0000-\U0010ffff]")  # 수학과 표 안의 '󰊲 평면도형' 같은 묶음 제목 (한글 전용 글자로 된 번호)
NOTHING = re.compile(r"^<?없음>?$")
GROUP_HEAD = re.compile(r"^(?:\[(?:초등학교|중학교)[^\]]*\]|<[^>]+>)$")
ONE_CODE = r"\d{1,2}[가-힣]+(?:\([가-힣]+\))?[ⅠⅡ\d]?-?(?:\d{1,2}-)?\d{2}-\d{2}"
# 표기 하나: [9체02-01, 04, 07], [12유전03-04∼05], [9생일05-01/02/04]
MARKER = re.compile(rf"\[\s*({ONE_CODE}(?:\s*[,/∼~]\s*(?:{ONE_CODE}|\d{{2}}))*)\s*\]")
JOINER = re.compile(r"\s*(,|[∼~]|와|과|및)?\s*(?=\[)")  # 해설 앞에 코드 표기가 여럿일 때 그 사이의 말
PRIVATE_USE = re.compile(r"[\ue000-\uf8ff\U000f0000-\U0010ffff]")  # 한글 전용 글자. 다른 기기에서는 깨져 보인다
BROKEN_CODE = re.compile(r"\[[^\]]*\d-\d")  # 코드처럼 보이는데 MARKER 로 읽히지 않는 문단 앞부분 (표기 오기)
SPACED_CODE = re.compile(r"\[(\d{1,2}[가-힣]+) (\d{2}-\d{2})\]")  # '[12진로 01-01]' → '[12진로01-01]'
AREA_WIDE = "이 영역"  # 코드 없이 이렇게 시작하는 해설 문단은 영역 전체의 설명이다
PARTICLE = re.compile(r"^(?:에서는|에서|에는|으로|까지|에|은|는|을|를|의|과|와|로|도|만)(?=\s)")
EQUATION = re.compile("⟪(.*?)⟫")
# 한글 글꼴에만 있는 글자(사용자 영역) → 같은 모양의 표준 글자
HANGUL_FONT_MARKS = str.maketrans({"\U000f0854": "『", "\U000f0855": "』"})
# 선택 구분이 적힌 제목: '선택 중심 교육과정 – 일반 선택 과목 …', '진로 선택 과목 - 육상', '융합 선택 – 중국 문화', '공통 교육과정 - 생활 독일어'
CATEGORY_HEAD = re.compile(r"(공통 교육과정|공통 과목|(?:일반|진로|융합) 선택)(?: 과목)?(?= ?[–-]|$)")
CATEGORIES = {"공통 교육과정": "공통", "공통 과목": "공통", "일반 선택": "일반선택", "진로 선택": "진로선택", "융합 선택": "융합선택"}
SCHOOL_OF_PREFIX = {"2": ("초등학교", "초등학교 1~2학년"), "4": ("초등학교", "초등학교 3~4학년"), "6": ("초등학교", "초등학교 5~6학년"), "9": ("중학교", "중학교 1~3학년"), "10": ("고등학교", "고등학교 공통 과목"), "12": ("고등학교", "고등학교 선택 과목")}
MIDDLE_ELECTIVE_BOOKS = {"book16", "book17", "book18"}  # 총론의 중학교 선택 교과: 한문, 환경, 생활 외국어, 보건, 진로와 직업
HEADING_LOOKBACK, HEADING_MAX = 40, 120
RANGE_MARKS = "∼~"


@dataclass
class Standard:
    code: str
    statement: str
    area: str | None
    book: str
    explanation: list[str] = field(default_factory=list)


@dataclass
class Area:
    book: str
    number: int | None
    name: str | None
    group: str | None
    headings: list[str] = field(default_factory=list)  # 과목이 시작하는 '1. 성격' 앞의 제목 문단들
    category: str | None = None
    codes: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    considerations: list[str] = field(default_factory=list)


class Extractor:
    def __init__(self, equations: dict[str, str], fixes: list[dict]):
        self.equations, self.fixes = equations, fixes
        self.used_fixes: set[int] = set()
        self.problems: list[str] = []

    def clean(self, text: str, book: str) -> str:
        def equation(match: re.Match) -> str:
            key = re.sub(r"[`\s]+", "", match.group(1))
            if key not in self.equations:
                self.problems.append(f"{book}: 목록에 없는 수식 {match.group(1)!r}")
                return match.group(0)
            return self.equations[key]

        text = re.sub(r"\s+", " ", EQUATION.sub(equation, text)).strip().translate(HANGUL_FONT_MARKS)
        text = SPACED_CODE.sub(r"[\1\2]", text).replace("] ,", "],")
        for index, fix in enumerate(self.fixes):
            if book in fix["books"] and fix["from"] in text:
                text = text.replace(fix["from"], fix["to"])
                self.used_fixes.add(index)
        return fix_text(text)


def expand(marker: str) -> list[str]:
    """'9체02-01, 04, 07' → 세 코드. '∼' 는 사이의 번호를 모두 넣는다."""
    parts = re.split(r"\s*([,/∼~])\s*", marker.strip())
    codes = [parts[0]]
    for mark, part in zip(parts[1::2], parts[2::2]):
        code = part if "-" in part else codes[-1][:-2] + part
        if mark in RANGE_MARKS and code[:-2] == codes[-1][:-2]:
            codes += [f"{code[:-2]}{n:02d}" for n in range(int(codes[-1][-2:]) + 1, int(code[-2:]))]
        codes.append(code)
    return codes


def leading_codes(text: str) -> tuple[list[str], str]:
    """문단 앞의 코드 표기와 나머지 글. 조사가 바로 붙으면('[4사02-01]은') 문단을 그대로 돌려준다."""
    marker = MARKER.match(text)
    if not marker:
        return [], text
    codes, end = expand(marker.group(1)), marker.end()
    while (joiner := JOINER.match(text, end)) and (following := MARKER.match(text, joiner.end())):
        if not joiner.group(1) and PARTICLE.match(text[following.end():]):
            break  # '[9보02-01] [9보01-04]에서 학습한 …': 뒤의 코드는 해설 본문이다
        if joiner.group(1) in tuple(RANGE_MARKS):
            codes += expand(f"{codes[-1]}∼{following.group(1)}")[1:]
        else:
            codes += expand(following.group(1))
        end = following.end()
    rest = text[end:]
    return list(dict.fromkeys(codes)), text if PARTICLE.match(rest) else rest.strip()


def read_book(book: str, blocks: list, tool: Extractor) -> tuple[list[Standard], list[Area], list[str]]:
    standards: list[Standard] = []
    areas: list[Area] = []
    log: list[str] = []
    seen: dict[str, Standard] = {}
    headings, recent, category = [], [], None
    reading, mode, group, last = False, "standards", None, []

    def area_now() -> Area:
        if not areas:
            areas.append(Area(book, None, None, group, headings, category))
        return areas[-1]

    def add_statements(paragraphs: list[str]) -> None:
        current: Standard | None = None
        for index, text in enumerate(paragraphs):
            if SUBHEAD.match(text):
                continue
            if text == ACTIVITIES_HEAD:  # 과학과: 성취기준 아래의 탐구 활동 목록은 성취기준 문장이 아니다
                tool.problems += [f"{book}: 탐구 활동 뒤에 성취기준이 나옴 {p[:40]}" for p in paragraphs[index:] if MARKER.match(p)]
                break
            codes, rest = leading_codes(text)
            if len(codes) > 1 or (not codes and BROKEN_CODE.match(text)):
                tool.problems.append(f"{book}: 성취기준 문장의 코드를 읽을 수 없음 {text[:40]}")
            elif codes:
                current = Standard(codes[0], rest, area_now().name, book)
                if codes[0] in seen:
                    tool.problems.append(f"{book}: 코드가 두 번 나옴 {codes[0]}")
                seen[codes[0]] = current
                standards.append(current)
                area_now().codes.append(codes[0])
            elif current and current.statement.endswith("."):
                log.append(f"{book} {current.code}: 문장 뒤의 묶음 제목은 뺌: {text[:60]}")
            elif current:
                current.statement = f"{current.statement} {text}"
                log.append(f"{book} {current.code}: 문장이 다음 문단으로 이어짐: {text[:60]}")

    for block in blocks:
        if not isinstance(block, Paragraph):
            if not reading:
                continue
            paragraphs = [t for cell in block.cells for p in cell.paragraphs if (t := tool.clean(p, book))]
            if mode == "standards":
                if any(MARKER.match(p) for p in paragraphs):
                    add_statements(paragraphs)
                elif paragraphs:
                    log.append(f"{book} {area_now().name}: 성취기준 자리의 다른 표 {' '.join(paragraphs)[:60]}")
            elif mode == "considerations":
                area_now().considerations += paragraphs
            else:
                log.append(f"{book} {area_now().name}: 해설 안의 표 {' '.join(paragraphs)[:60]}")
            continue
        text = tool.clean(block.text, book)
        if SUBJECT_START.match(text):
            headings = recent[-HEADING_LOOKBACK:]
        elif text and len(text) <= HEADING_MAX and not text.endswith(".") and not text.startswith("["):
            if heads := CATEGORY_HEAD.findall(text):
                category = CATEGORIES[heads[-1]]
            recent = [*recent[-HEADING_LOOKBACK:], text]
        if STANDARDS_START.match(text):
            reading, mode, group, last = True, "standards", None, []
            areas.append(Area(book, None, None, None, headings, category))
            continue
        if STANDARDS_END.match(text) or SUBJECT_START.match(text):
            reading = False
        if not reading or not text:
            continue
        if GROUP_HEAD.match(text) and not NOTHING.match(text):
            group, mode, last = text.strip("[]<>"), "standards", []
        elif EXPLANATION_HEAD.match(text):
            mode, last = "explanation", []
        elif CONSIDERATION_HEAD.match(text):
            mode = "considerations"
        elif match := AREA.match(text):
            areas.append(Area(book, int(match.group(1)), match.group(2), group, headings, category))
            mode, last = "standards", []
        elif NOTHING.match(text):
            continue
        elif mode == "explanation":
            codes, rest = leading_codes(text)
            if not codes and BROKEN_CODE.match(text):
                tool.problems.append(f"{book}: 해설의 코드를 읽을 수 없음 {text[:40]}")
            if codes:
                last = codes
            elif text.startswith(AREA_WIDE):
                last = []
            for code in last:
                if code in seen:
                    if code not in area_now().codes:
                        tool.problems.append(f"{book}: {area_now().name} 해설의 코드가 다른 영역의 것 {code}")
                    if codes and seen[code].explanation:
                        log.append(f"{book}: 해설이 두 번 나옴 {code}: {rest[:40]}")
                    seen[code].explanation.append(rest)
                else:
                    tool.problems.append(f"{book}: 해설의 코드가 성취기준에 없음 {code}")
            if not last:
                area_now().notes.append(text)
            elif not codes:
                log.append(f"{book} {last}: 해설이 다음 문단으로 이어짐: {text[:60]}")
        elif mode == "considerations":
            area_now().considerations.append(text)
        elif MARKER.match(text):
            add_statements([text])
        else:
            log.append(f"{book} {area_now().name}: 분류하지 않은 문단 {text[:80]}")
    tool.problems += [f"{book}: {item.code}에 모르는 한글 전용 글자" for item in standards if PRIVATE_USE.search(f"{item.statement}{item.explanation}")]
    tool.problems += [f"{book}: 성취기준이 없는 영역 ({area.number}) {area.name}" for area in areas if area.number and not area.codes]
    return standards, [area for area in areas if area.codes], log


def subject_of(code: str, subjects: list[dict]) -> dict | None:
    """코드가 속한 과목 (앞부분이 가장 길게 맞는 것). 앞부분 바로 뒤는 번호나 하이픈이어야 한다."""
    found = [s for s in subjects if code.startswith(s["prefix"]) and re.match(r"-?\d", code[len(s["prefix"]):])]
    return max(found, key=lambda s: len(s["prefix"]), default=None)


def squash(text: str) -> str:
    return re.sub(r"[\s⋅·・ㆍ]", "", text)


def check_subject(subject: dict, area: Area, document: dict) -> list[str]:
    """과목 표의 제목과 선택 구분이 원문의 제목 문단과 맞는지 본다."""
    where, problems = f"{subject['book']} {subject['prefix']}", []
    if subject["title"] and not any(re.fullmatch(rf"(?:.*[–-])?{re.escape(squash(subject['title']))}", squash(h)) for h in area.headings):
        problems.append(f"{where}: 원문 제목이 {subject['title']!r} 가 아님 {area.headings[-2:]}")
    if subject["prefix"][0] == "9" and subject["book"] in MIDDLE_ELECTIVE_BOOKS:
        category = "선택"
    elif subject["prefix"][0] in "2469":  # 초·중학교 교과는 '공통 교육과정'이다. 구분 제목이 없는 별책도 있다
        category = area.category or "공통"
    else:
        category = area.category
    if category != subject["category"]:
        problems.append(f"{where}: 원문의 구분은 {category}, 과목 표는 {subject['category']}")
    return problems


def to_row(item: Standard, subject: dict, document: dict) -> dict:
    school, grade = SCHOOL_OF_PREFIX[re.match(r"\d+", item.code).group(0)]
    return {
        "code": f"[{item.code}]", "school_level": school, "grade_group": grade, "subject_group": subject["group"], "subject": subject["name"],
        "area": item.area, "content": item.statement if item.statement.endswith(".") else f"{item.statement}.", "explanation": "\n".join(item.explanation) or None,
        "curriculum_category": subject["category"], "source_book": document["book"], "source_doc": document["document"],
    }


def read_document(job: tuple[str, dict, dict, list[dict], list[dict]]) -> tuple[list[dict], list[dict], list[str], list[str], set[int]]:
    """별책 하나를 읽어 (성취기준 행, 영역, 문제, 기록, 쓴 오기 번호)로 돌려준다."""
    path, equations, document, subjects, fixes = job
    tool = Extractor(equations, fixes)
    standards, areas, log = read_book(document["id"], read_blocks(path), tool)
    own = [s for s in subjects if s["book"] == document["id"]]
    rows = [to_row(item, subject, document) for item in standards if (subject := subject_of(item.code, own))]
    unknown = [item.code for item in standards if not subject_of(item.code, subjects)]
    problems = [*tool.problems, *(f"{document['id']}: 과목 표에 없는 코드 {code}" for code in unknown)]
    kept = []
    for area in areas:
        subject = subject_of(area.codes[0], own)
        if not subject:
            continue
        problems += [text for text in check_subject(subject, area, document) if text not in problems]
        kept.append({
            "source_book": document["book"], "subject_group": subject["group"], "subject": subject["name"], "group": area.group,
            "number": area.number, "area": area.name, "firstCode": f"[{area.codes[0]}]", "lastCode": f"[{area.codes[-1]}]",
            "notes": area.notes, "considerations": area.considerations,
        })
    return rows, kept, problems, log, tool.used_fixes


def extract(folder: Path, manifest: dict, equations: dict) -> tuple[dict, list[str], list[str]]:
    jobs = [(str(folder / f"{d['id']}.hwpx"), equations, d, manifest["subjects"], manifest["fixes"]) for d in manifest["documents"]]
    with ProcessPoolExecutor(max_workers=min(WORKERS, len(jobs))) as pool:
        results = list(pool.map(read_document, jobs))
    rows = [row for result in results for row in result[0]]
    problems = [text for result in results for text in result[2]]
    used = set().union(*(result[4] for result in results))
    problems += [f"쓰이지 않은 오기 고침: {fix['from']}" for index, fix in enumerate(manifest["fixes"]) if index not in used]
    read = {(row["source_book"], row["subject_group"], row["subject"]) for row in rows}
    books = {d["id"]: d["book"] for d in manifest["documents"]}
    problems += [f"성취기준을 하나도 못 뽑은 과목: {s['name']}" for s in manifest["subjects"] if (books[s["book"]], s["group"], s["name"]) not in read]
    data = {
        "schemaVersion": SCHEMA_VERSION, "kind": "nationalStandards", "origin": manifest["origin"], "noticeDate": manifest["noticeDate"],
        "count": len(rows), "sources": manifest["documents"], "codeFixes": manifest["fixes"], "rows": rows,
        "areas": [area for result in results for area in result[1]],
    }
    return data, problems, [text for result in results for text in result[3]]


def render(data: dict) -> str:
    """행 하나가 한 줄이 되게 쓴다."""
    parts = []
    for key, value in data.items():
        if isinstance(value, list):
            parts.append(f"{json.dumps(key)}: [\n" + ",\n".join(json.dumps(item, ensure_ascii=False) for item in value) + "\n]")
        else:
            parts.append(f"{json.dumps(key)}: {json.dumps(value, ensure_ascii=False)}")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="고시 별책 원문(HWPX)에서 성취기준을 뽑는다")
    parser.add_argument("--input", type=Path, required=True, help="<id>.hwpx 가 든 폴더")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--check", action="store_true", help="쓰지 않고 저장된 파일과 같은지만 본다")
    parser.add_argument("--log", action="store_true", help="읽으면서 판단한 자리(이어진 문단, 뺀 표)를 모두 보인다")
    args = parser.parse_args(argv)
    manifest = json.loads(DEFAULT_MANIFEST.read_text(encoding="utf-8"))
    missing = [d["id"] for d in manifest["documents"] if not (args.input / f"{d['id']}.hwpx").is_file()]
    if missing:
        print(f"원문 파일이 없습니다: {', '.join(missing)}", file=sys.stderr)
        return 1
    data, problems, log = extract(args.input, manifest, json.loads(DEFAULT_EQUATIONS.read_text(encoding="utf-8")))
    explained = sum(1 for row in data["rows"] if row["explanation"])
    print(f"성취기준 {data['count']}개, 해설 있음 {explained}개, 영역 {len(data['areas'])}개, 고려 사항 문단 {sum(len(a['considerations']) for a in data['areas'])}개")
    for line in log if args.log else []:
        print(f"- {line}")
    if problems:
        print(f"문제 {len(problems)}건:", *problems, sep="\n- ")
        return 1
    text = render(data)
    if args.check:
        same = args.out.is_file() and args.out.read_text(encoding="utf-8") == text
        print("저장된 파일과 같습니다." if same else "저장된 파일과 다릅니다.")
        return 0 if same else 1
    args.out.write_text(text, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
