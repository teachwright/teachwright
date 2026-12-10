"""shared/curriculum/teaching-assessment/*.md → data/kr/2022/teaching-assessment.json (처음 한 번 쓰는 변환기).

교수⋅학습 및 평가는 처음에 md 로만 있었다. 이 변환기가 그 md 를 읽어 JSON 원천을 만들었고,
이제는 JSON 이 원천이고 md 는 tools/import_curriculum.py 가 만드는 생성물이다.
원문 한글 파일에서 md 를 새로 뽑았을 때만 다시 돌린다 (평소에는 JSON 을 고치고 import_curriculum.py 를 돌린다).

하는 일:
- md 를 과목 → 영역별 고려 사항 / 교수⋅학습(방향, 방법) / 평가(방향, 방법)로 나눈다. 원문 줄은 한 글자도 고치지 않는다.
- 과목 제목과 영역의 첫·끝 성취기준 코드로 subjects.json 의 과목 id 를 잇는다 (기계적인 연결, origin: interpretation).
- 만든 JSON 에서 md 를 다시 만들어 읽은 md 와 바이트까지 같은지(줄바꿈은 LF 기준) 확인한 뒤에만 쓴다.

사용법:
    python tools/convert_teaching_assessment.py            # JSON 과 머리말 파일을 쓴다
    python tools/convert_teaching_assessment.py --check    # 쓰지 않고, 저장된 JSON 과 같은지만 본다 (다르면 1)
    python tools/convert_teaching_assessment.py --md <teaching-assessment 폴더> --data <data/kr/2022 폴더>
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

from import_curriculum import (CONSIDERATIONS_HEADING, DEFAULT_DATA, DEFAULT_ROOT, TEACHING_FILE, TEACHING_HEADERS_FILE,
                               TEACHING_HEADING, load_items, render_teaching_assessment)

FRAMEWORK_ID = "kr-2022"
NOTICE = "교육부 고시 제2022-33호"
AREA_HEADING = re.compile(r"(?:\((\d+)\) )?(.+) (\[[^\[\]]+\])~(\[[^\[\]]+\])")
GROUP_HEADING = re.compile(r"[가-힣]\. ")
SECTION_HEADING = re.compile(r"\(\d+\)\s")
# 소제목이 방향인지 방법인지. 가운뎃점 글자와 '의'가 과목마다 다르다 (교수⋅학습의 방향, 교수･학습 방향, 평가의 방법 …)
SECTION_KIND = re.compile(r"\(\d+\)\s+(?:교수.학습|평가)(?:의)?\s*(방향|방법)")
KINDS = {"방향": "direction", "방법": "method"}
LINK_NOTE = ("과목 제목과 영역의 첫·끝 성취기준 코드로 과목을 이은 것이다. 고시가 정한 연결이 아니다. "
             "subjectLink 는 근거다: name+codes(이름과 코드가 모두 맞음), codes(적어도 한 과목을 코드만으로 이음), "
             "name(영역이 없어 이름만), none(잇지 못함).")


def _squash(text: str) -> str:
    return re.sub(r"[\s⋅·･ㆍ∙•.,]", "", unicodedata.normalize("NFC", text))


def _name_parts(name: str) -> set[str]:
    """과목 이름의 비교용 꼴: '공통수학1, 공통수학2'와 '공통영어1·2'는 나누고, 괄호 설명은 뗀 것도 넣는다."""
    parts: set[str] = set()
    for part in name.split(", "):
        numbered = re.fullmatch(r"(.*?)(\d)·(\d)", part)
        for one in ([numbered[1] + numbered[2], numbered[1] + numbered[3]] if numbered else [part]):
            parts |= {_squash(one), _squash(re.sub(r"\(.*\)$", "", one))}
    return parts


def _title_levels(qualifier: str | None) -> set[str] | None:
    """과목 제목의 괄호가 가리키는 학교급. 가리지 않으면 None."""
    if not qualifier:
        return None
    levels = {level for level, word in (("elementary", "초"), ("middle", "중학교")) if word in qualifier}
    return levels or None


def _candidates(title: str, considerations: list[dict], subjects: list[dict],
                subjects_by_code: dict[str, set[str]]) -> tuple[set[str], set[str], set[str]]:
    """(이름이 맞는 과목, 영역의 첫·끝 코드가 든 과목, 어느 영역의 첫·끝 코드가 모두 든 과목)."""
    match = re.fullmatch(r"(.*?)\s*\(([^()]*)\)", title)
    levels = _title_levels(match[2] if match else None)
    wanted = {_squash(name) for name in (match[1] if match else title).split(", ")}
    by_name = {subject["id"] for subject in subjects
               if (levels is None or subject["schoolLevel"] in levels) and wanted & _name_parts(subject["name"])}
    by_codes: set[str] = set()
    whole_area: set[str] = set()
    for area in considerations:
        first, last = (subjects_by_code.get(area[key], set()) for key in ("firstCode", "lastCode"))
        by_codes |= first | last
        whole_area |= first & last
    return by_name, by_codes, whole_area


def link_subjects(parsed: list[dict], subjects: list[dict], subjects_by_code: dict[str, set[str]]) -> list[tuple[list[str], str]]:
    """원문 과목마다 subjects.json 의 과목 id 를 찾는다. 과목마다 (id 목록, 근거)를 돌려준다.

    1) 이름과 코드가 모두 맞는 과목을 잇는다 (코드가 없는 과목은 이름만으로).
    2) 그렇게 어디에도 이어지지 않은 과목은, 어느 영역의 첫·끝 코드가 모두 그 과목 것일 때 코드만으로 잇는다.
       (원문 제목 '영어 I'과 데이터의 '영어Ⅰ', '실과 (초등학교)' 아래에 함께 실린 중학교 기술·가정 영역 등.)
       한 코드가 두 과목에 쓰인 경우(심화 독일어 등)는 1)에서 제 과목에 이어지므로 여기서 다른 과목에 붙지 않는다.
    """
    candidates = [_candidates(item["subjectTitle"], item["considerations"], subjects, subjects_by_code) for item in parsed]
    chosen = [(by_name & by_codes) if by_codes else by_name for by_name, by_codes, _ in candidates]
    taken = set().union(*chosen)
    links = []
    for first, (_, by_codes, whole_area) in zip(chosen, candidates):
        extra = whole_area - taken
        taken |= extra  # 코드만으로 이은 과목도 한 원문 과목에만 붙인다
        basis = "codes" if extra else ("name+codes" if by_codes else "name") if first else "none"
        links.append(([subject["id"] for subject in subjects if subject["id"] in first | extra], basis))
    return links


def _split_blocks(text: str, marker: str) -> tuple[str, list[tuple[str, str]]]:
    """'## 제목' 같은 줄로 글을 나눈다. (첫 제목 앞의 글, [(제목, 그 아래 글)])."""
    pieces = re.split(rf"(?m)^{re.escape(marker)} ", text)
    blocks = []
    for piece in pieces[1:]:
        heading, _, body = piece.partition("\n")
        blocks.append((heading, body))
    return pieces[0], blocks


def _body_lines(body: str, where: str) -> list[str]:
    """제목 아래 글의 줄들. 제목 뒤 빈 줄 하나와 끝의 빈 줄을 뺀 나머지에는 빈 줄이 없어야 한다."""
    lines = body.strip("\n").split("\n")
    if not body.startswith("\n") or not all(lines):
        raise ValueError(f"{where}: 제목 아래에 빈 줄 하나와 빈 줄 없는 본문이 와야 함")
    return lines


def parse_considerations(body: str, where: str) -> list[dict]:
    before, areas = _split_blocks(body, "####")
    if before.strip("\n") or not areas:
        raise ValueError(f"{where}: 고려 사항 절이 '#### 영역' 제목으로 시작하지 않음")
    found = []
    for heading, text in areas:
        match = AREA_HEADING.fullmatch(heading)
        if not match:
            raise ValueError(f"{where}: 영역 제목을 읽을 수 없음 ({heading})")
        found.append({"number": int(match[1]) if match[1] else None, "area": match[2], "firstCode": match[3],
                      "lastCode": match[4], "paragraphs": _body_lines(text, f"{where} / {heading}")})
    return found


def parse_teaching(body: str, where: str) -> dict:
    """'### 교수⋅학습 및 평가' 아래를 가. 교수⋅학습 / 나. 평가 / 그 뒤에 딸려 온 줄(trailing)로 나눈다."""
    groups: list[dict] = []
    trailing: list[str] = []
    for line in _body_lines(body, where):
        if trailing or (GROUP_HEADING.match(line) and len(groups) == 2):
            trailing.append(line)  # 평가 뒤에 또 '가. …'가 오면 원문의 다른 절이 딸려 온 것이다
        elif GROUP_HEADING.match(line):
            groups.append({"heading": line, "paragraphs": [], "sections": []})
        elif not groups:
            raise ValueError(f"{where}: '가. 교수⋅학습' 앞에 글이 있음 ({line[:30]})")
        elif SECTION_HEADING.match(line):
            kind = SECTION_KIND.match(line)
            groups[-1]["sections"].append({"kind": KINDS[kind[1]] if kind else "other", "heading": line, "paragraphs": []})
        else:
            target = groups[-1]["sections"][-1] if groups[-1]["sections"] else groups[-1]
            target["paragraphs"].append(line)
    if len(groups) != 2 or not groups[0]["heading"].startswith("가. ") or not groups[1]["heading"].startswith("나. "):
        raise ValueError(f"{where}: '가. 교수⋅학습'과 '나. 평가'를 찾지 못함")
    return {"teachingLearning": groups[0], "assessment": groups[1], "trailing": trailing}


def parse_subject(title: str, body: str, where: str) -> dict:
    before, sections = _split_blocks(body, "###")
    names = [f"### {heading}" for heading, _ in sections]
    if before != "\n" or names not in ([CONSIDERATIONS_HEADING, TEACHING_HEADING], [TEACHING_HEADING]):
        raise ValueError(f"{where}: 과목 아래 절 구성을 읽을 수 없음 ({', '.join(names)})")
    considerations = parse_considerations(sections[0][1].removeprefix("\n"), where) if len(sections) == 2 else []
    return {"subjectTitle": title, "considerations": considerations, **parse_teaching(sections[-1][1], where)}


def parse_file(text: str, slug: str) -> tuple[list[str], str, list[dict]]:
    """md 파일 하나 → (머리말 줄, 별책, 과목들)."""
    before, subjects = _split_blocks(text, "##")
    header = before.split("\n")
    book = next((re.search(r"\[별책 (\d+)\]", line) for line in header if line.startswith("- 출처:")), None)
    if header[-2:] != ["", ""] or not book or not subjects:
        raise ValueError(f"{slug}.md: 머리말('- 출처: … [별책 n]')과 과목 제목을 읽을 수 없음")
    return header[:-2], f"별책{book[1]}", [parse_subject(title, body, f"{slug}.md / {title}") for title, body in subjects]


def convert(md_dir: Path, data_dir: Path) -> tuple[list[dict], dict[str, list[str]], dict[str, str]]:
    """md 폴더 → (JSON 항목, 머리말, 읽은 md 글). 과목 id 연결에 subjects.json, standards.json 을 읽는다."""
    subjects = load_items(data_dir / "subjects.json", "subjects")
    subjects_by_code: dict[str, set[str]] = {}
    for standard in load_items(data_dir / "standards.json", "standards"):
        subjects_by_code.setdefault(standard["code"], set()).add(standard["subjectId"])
    found, headers, texts = [], {}, {}
    for path in sorted(md_dir.glob("*.md")):
        slug = path.stem
        # 줄바꿈은 LF 로 본다 (.gitattributes 가 LF 로 고정한다. Windows 작업 폴더에는 CRLF 로 풀려 있을 수 있다)
        texts[f"teaching-assessment/{slug}.md"] = text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
        headers[slug], book, parsed = parse_file(text, slug)
        found += [(f"ta:{slug}:{number:03d}", slug, book, subject) for number, subject in enumerate(parsed, start=1)]
    if not found:
        raise ValueError(f"{md_dir}: md 파일이 없음")
    links = link_subjects([subject for *_, subject in found], subjects, subjects_by_code)
    items = [{"id": item_id, "type": "teachingAssessment", "subjectTitle": subject["subjectTitle"],
              "subjectIds": subject_ids, "subjectLink": basis, "considerations": subject["considerations"],
              "teachingLearning": subject["teachingLearning"], "assessment": subject["assessment"],
              "trailing": subject["trailing"], "curriculumVersion": "2022",
              "source": {"book": book, "document": None, "file": f"teaching-assessment/{slug}.md"},
              "origin": "official", "reviewed": False}
             for (item_id, slug, book, subject), (subject_ids, basis) in zip(found, links)]
    return items, headers, texts


def serialize(items: list[dict]) -> str:
    """항목 하나가 한 줄이 되게 쓴다 (다른 모음 파일과 같은 꼴). 고친 곳이 diff 에서 한 줄로 보인다."""
    dump = lambda value: json.dumps(value, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    head = {"schemaVersion": 1, "frameworkId": FRAMEWORK_ID, "kind": "teachingAssessment", "count": len(items),
            "notice": NOTICE,
            "derivedLinks": [{"field": "teachingAssessment.subjectIds", "origin": "interpretation", "reviewed": False,
                              "method": LINK_NOTE}]}
    return f"{dump(head)[:-1]},\"items\":[\n" + ",\n".join(dump(item) for item in items) + "\n]}\n"


def link_report(items: list[dict], subjects: list[dict]) -> list[str]:
    """과목 연결 결과: 근거별 개수, 잇지 못한 원문 과목, 교수⋅학습 및 평가가 없는 과목."""
    counts = {basis: sum(item["subjectLink"] == basis for item in items) for basis in ("name+codes", "codes", "name", "none")}
    linked = {subject_id for item in items for subject_id in item["subjectIds"]}
    lines = [f"과목 {len(items)}개: " + ", ".join(f"{basis} {count}" for basis, count in counts.items())]
    lines += [f"- 잇지 못함: {item['id']} {item['subjectTitle']}" for item in items if not item["subjectIds"]]
    lines += [f"- 코드나 이름 하나로만 이음({item['subjectLink']}): {item['id']} {item['subjectTitle']} → {', '.join(item['subjectIds'])}"
              for item in items if item["subjectLink"] in ("codes", "name")]
    missing = [subject["id"] for subject in subjects if subject["id"] not in linked]
    lines.append(f"교수⋅학습 및 평가가 이어지지 않은 과목 {len(missing)}개 (전체 {len(subjects)}개): {', '.join(missing) or '없음'}")
    return lines


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="convert_teaching_assessment.py", description="teaching-assessment md → JSON")
    parser.add_argument("--md", type=Path, default=DEFAULT_ROOT / "teaching-assessment", help="teaching-assessment md 폴더")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="data/kr/2022 폴더")
    parser.add_argument("--check", action="store_true", help="쓰지 않고 저장된 JSON 과 같은지만 본다")
    try:
        args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as exit_:
        return int(exit_.code or 0)
    try:
        items, headers, texts = convert(args.md, args.data)
        rendered = render_teaching_assessment(json.loads(serialize(items))["items"], headers)
        subjects = load_items(args.data / "subjects.json", "subjects")
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.stdout.write(f"입력 오류: {args.md} 를 처리할 수 없음 ({type(error).__name__}: {error})\n")
        return 1
    different = sorted(path for path, text in texts.items() if rendered.get(path) != text)
    if different:
        sys.stdout.write("왕복(md → JSON → md) 결과가 읽은 md 와 다릅니다. 쓰지 않습니다.\n" + "".join(f"- {path}\n" for path in different))
        return 1
    outputs = {args.data / TEACHING_FILE: serialize(items),
               args.data / TEACHING_HEADERS_FILE: json.dumps(headers, ensure_ascii=False, indent=2) + "\n"}
    sys.stdout.write("".join(f"{line}\n" for line in link_report(items, subjects)))
    if args.check:
        stale = [path.name for path, text in outputs.items() if not path.is_file() or path.read_bytes() != text.encode("utf-8")]
        sys.stdout.write(f"다름: {', '.join(stale)}\n" if stale else f"같음: 왕복 {len(texts)}개 파일이 바이트까지 같고 저장된 JSON 과도 같습니다.\n")
        return 1 if stale else 0
    for path, text in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    sys.stdout.write(f"완료: 과목 {len(items)}개, 파일 {len(texts)}개. 왕복이 바이트까지 같습니다 ({args.data / TEACHING_FILE}).\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
