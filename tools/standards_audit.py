"""성취기준(data/kr/2022/standards.json) 전수 점검과 글자 바로잡기.

    python tools/standards_audit.py            # 다섯 가지 점검을 전수로 돌려 표로 보인다 (문제가 있으면 종료 코드 1)
    python tools/standards_audit.py --fix      # 아래 바로잡기를 적용해 standards.json, subjects.json, framework.json 을 다시 쓴다
    python tools/standards_audit.py --fix --check   # 쓰지 않고, 이미 바로잡혀 있는지만 본다 (아니면 1)

점검 다섯 가지 (전수, 5,167행 모두)
  1. 중복: 같은 id, 같은 코드+같은 과목. (같은 코드가 다른 과목에 쓰인 것은 따로 세고, id 가 `코드|과목` 꼴인지 본다)
  2. 깨진 글자: U+FFFD, 제어 문자, 이상한 공백, 전각 영숫자, 한글 자모 분리, HWP 변환 흔적, 중국어 간체,
     가운뎃점 종류 섞임(⋅ · ･ ‧ ㆍ …), 곧은 따옴표, 문장 사이 띄어쓰기 빠짐
  3. 빈 필드: 필수 필드가 없거나 비었음. 영역(area)·해설(explanation)은 null 이 허용되는 곳(외국어·국제 계열 고시 원문에는
     영역 문단과 해설 절이 없다)만 허용하고, 같은 영역 번호 안에서 일부만 비면 문제로 본다
  4. 코드 형식: 모양, 학년 숫자와 학년군, 과목 안의 약칭·모양 일치, 영역·번호의 이어짐
  5. 과목명 불일치: subjects.json·성취수준·그래프·핵심 아이디어·교수⋅학습 및 평가가 가리키는 과목이 이 파일과 맞는지

한 번에 읽는 입력은 data/kr/2022 아래의 우리 데이터뿐이다 (표준 라이브러리만 쓴다).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "kr" / "2022"

FIELDS = ("code", "statement", "explanation", "area", "subject", "subjectGroup", "gradeGroup", "category")
REQUIRED = ("id", "type", "code", "statement", "schoolLevel", "gradeGroup", "subjectGroup", "subject", "subjectId", "category")
GRADE_DIGIT = {"초등학교 1~2학년": "2", "초등학교 3~4학년": "4", "초등학교 5~6학년": "6", "중학교 1~3학년": "9", "고등학교 공통 과목": "10", "고등학교 선택 과목": "12"}
LEVEL_OF_GRADE_GROUP = {"초": "elementary", "중": "middle", "고": "high"}
FOREIGN_BOOKS = ("별책23(2015-74호)", "별책24(2024-1호)")  # 고시 원문에 영역 문단·해설 절이 없는 별책
# 고시 원문에 '(1) 영역' 문단이 없는 과목 (별책 5·16·17)
SUBJECTS_WITHOUT_AREAS = frozenset({
    "high:국어:독서 토론과 글쓰기",
    "high:국어:독서와 작문",
    "high:국어:매체 의사소통",
    "high:국어:문학",
    "high:국어:문학과 영상",
    "high:국어:언어생활 탐구",
    "high:국어:주제 탐구 독서",
    "high:국어:직무 의사소통",
    "high:국어:화법과 언어",
    "high:영어:미디어 영어",
    "high:영어:세계 문화와 영어",
    "high:영어:실생활 영어 회화",
    "high:영어:영미 문학 읽기",
    "high:영어:직무 영어",
    "high:제2외국어:독일어 회화",
    "high:제2외국어:독일어권 문화",
    "high:제2외국어:러시아 문화",
    "high:제2외국어:러시아어 회화",
    "high:제2외국어:베트남 문화",
    "high:제2외국어:베트남어 회화",
    "high:제2외국어:스페인어 회화",
    "high:제2외국어:스페인어권 문화",
    "high:제2외국어:아랍 문화",
    "high:제2외국어:아랍어 회화",
    "high:제2외국어:일본 문화",
    "high:제2외국어:일본어 회화",
    "high:제2외국어:중국 문화",
    "high:제2외국어:중국어 회화",
    "high:제2외국어:프랑스어 회화",
    "high:제2외국어:프랑스어권 문화",
    "high:한문:언어생활과 한자",
    "high:한문:한문 고전 읽기",
})
CODE_SHAPE = re.compile(r"^\[(\d{1,2})([가-힣]+(?:\([가-힣]+\))?)([ⅠⅡ]?)(-?)(\d{1,2}-)?(\d{2})-(\d{2})\]$")
MIDDLE_DOTS = "·･‧․⸱・ㆍ"  # 표준으로 삼는 ⋅(U+22C5) 말고 섞여 있던 가운뎃점
STANDARD_DOT = "⋅"
# 가운뎃점을 ⋅ 로 맞추는 글. 영역 이름(area)은 핵심 아이디어의 영역 이름과 글자로 이어져 있어, 과목명(기술·가정)과 함께 그대로 둔다.
DOT_FIELDS = ("statement", "explanation")
# 원문(고시)이 과목 안에서 1번이 아닌 영역 번호로 시작한다 (원문 그대로)
NUMBERING_FROM_SOURCE = {
    "high:외국어 계열:심화 영어 독해Ⅰ": "영역 번호 03 하나", "high:외국어 계열:심화 영어 독해Ⅱ": "영역 번호 03 하나",
    "high:외국어 계열:심화 영어 작문Ⅰ": "영역 번호 04 하나", "high:외국어 계열:심화 영어 작문Ⅱ": "영역 번호 04 하나",
}
# 과목 하나에 약칭이 둘인 것 (고시 원문이 역사·지리 약칭을 따로 쓴다)
TWO_ABBREVIATIONS = {"middle:사회:사회"}
# 흔한 중국어 간체 전용 글자 (일본어·한자 정자와 겹치지 않는 것만)
SIMPLIFIED = set("们这个为么时说过对开发现车东门问间长电见观书买卖听读写马鸟鱼鸡龙齿气处务习总产业专义乐")
HWP_TRACES = re.compile(r"[\x0b\x1f​‌‍﻿  ]|\[그림[^\]]*\]|\[표 ?\d*\]|<\s*/?\s*(?:img|br|p)\s*>")
# 앞부분에 있던 [코드]가 지워져 조사(은·는·의…)로 시작하는 해설. 원문(NCIC 고시 별책)과 글자 단위로 대조해 모두 되살렸다(EXPLANATION_PREFIXES). 다시 생기면 시험이 막는다.
# "이 "(관형사)는 정상 문장의 첫말이라 뺀다
DANGLING_START = re.compile(r"^(?:에서는|에서|에는|으로|까지|에|은|는|을|를|가|의|과|와|로|도|만)(?= )")
KNOWN_DANGLING_START = 0
PREFIXES_FILE = Path(__file__).resolve().parent / "standards_explanation_prefixes.json"

# 바로잡기 목록 (고시 원문의 글자 오류. tools/national-standards/extract.py 도 fix_text 로 같은 목록을 쓴다)
TEXT_FIXES = (  # (바꿀 글, 바꾼 글) 해설에만 적용. 글자 그대로 바꾼다
    ("과학2'에", "과학2’에"),
    ("과학2'과", "과학2’과"),
    ("의미한다.예)", "의미한다. 예)"),
    (" ＊은 다영역 고전 표시(이하 동일)", ""),
)
_DOT = re.compile(rf"(?<=[가-힣])[{re.escape(MIDDLE_DOTS)}]\s?(?=[가-힣])")


def load(name: str, data: Path = DATA) -> dict:
    return json.loads((data / name).read_text(encoding="utf-8"))


def fix_text(text: str | None) -> str | None:
    """가운뎃점을 ⋅ 하나로 맞추고, 목록에 있는 글자 오류를 바로잡는다."""
    if text is None:
        return None
    text = _DOT.sub(STANDARD_DOT, text)
    for wrong, right in TEXT_FIXES:
        text = text.replace(wrong, right)
    return text


def load_prefixes(path: Path = PREFIXES_FILE) -> dict[str, dict[str, str]]:
    """해설 id -> {문단 번호: 고시 원문에서 확인한 앞의 [코드] 부분}."""
    return json.loads(path.read_text(encoding="utf-8"))["prefixes"]


def restore_prefixes(text: str | None, prefixes: dict[str, str]) -> str | None:
    """조사로 시작하는 문단 앞에 원문의 [코드]를 붙인다. 이미 붙어 있으면 그대로 둔다."""
    if not text or not prefixes:
        return text
    paragraphs = text.split("\n")
    for index, prefix in prefixes.items():
        if int(index) < len(paragraphs) and DANGLING_START.match(paragraphs[int(index)]):
            paragraphs[int(index)] = prefix + paragraphs[int(index)]
    return "\n".join(paragraphs)


def fixed_standards(items: list[dict], prefixes: dict[str, dict[str, str]] | None = None) -> list[dict]:
    """바로잡은 새 목록 (원래 목록은 건드리지 않는다)."""
    prefixes = load_prefixes() if prefixes is None else prefixes
    out = []
    for item in items:
        explanation = restore_prefixes(fix_text(item["explanation"]), prefixes.get(item["id"], {}))
        out.append({**item, "statement": fix_text(item["statement"]), "explanation": explanation})
    return out


def areas_of(items: list[dict], subject_id: str) -> list[dict]:
    counts: dict[str | None, int] = {}
    for item in items:
        if item["subjectId"] == subject_id:
            counts[item["area"]] = counts.get(item["area"], 0) + 1
    return [{"name": name, "standardCount": count} for name, count in counts.items()]


# ---------------------------------------------------------------- 점검

Issues = dict[str, list[str]]


def check_duplicates(items: list[dict]) -> tuple[Issues, dict]:
    issues: Issues = defaultdict(list)
    for key, count in Counter(item["id"] for item in items).items():
        if count > 1:
            issues["같은 id 가 둘 이상"].append(key)
    for key, count in Counter((item["code"], item["subjectId"]) for item in items).items():
        if count > 1:
            issues["같은 코드가 같은 과목에 둘 이상"].append(f"{key[0]}|{key[1]}")
    by_code: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        by_code[item["code"]].append(item)
    shared = {code: rows for code, rows in by_code.items() if len(rows) > 1}
    for code, rows in by_code.items():
        for row in rows:
            want = f"{code}|{row['subject']}" if len(rows) > 1 else code
            if row["id"] != want:
                issues["id 가 코드(또는 코드|과목) 꼴이 아님"].append(row["id"])
    info = {"서로 다른 코드": len(by_code), "다른 과목과 코드를 나눠 쓰는 코드": len(shared), "그 행 수": sum(len(rows) for rows in shared.values())}
    return issues, info


def _char_problems(text: str, allow_newline: bool, dots: bool) -> list[str]:
    found = []
    for ch in sorted(set(text)):
        code = ord(ch)
        category = unicodedata.category(ch)
        if ch == "�":
            found.append("U+FFFD")
        elif ch == "\n" and allow_newline:
            continue
        elif category in ("Cc", "Cf", "Cs", "Co", "Cn"):
            found.append(f"제어 문자 U+{code:04X}")
        elif category == "Zs" and ch != " ":
            found.append(f"이상한 공백 U+{code:04X}")
        elif 0xFF01 <= code <= 0xFF5E:
            found.append(f"전각 글자 {ch}")
        elif 0x1100 <= code <= 0x11FF or 0xA960 <= code <= 0xA97F or 0xD7B0 <= code <= 0xD7FF:
            found.append(f"분리된 한글 자모 U+{code:04X}")
        elif ch in SIMPLIFIED:
            found.append(f"중국어 간체 {ch}")
        elif dots and ch in MIDDLE_DOTS:
            found.append(f"가운뎃점 종류 섞임 U+{code:04X}")
        elif ch == "'" or ch == '"':
            found.append("곧은 따옴표")
    if text != unicodedata.normalize("NFC", text):
        found.append("NFC 아님")
    if re.search(r"  |^\s|\s$", text):
        found.append("겹친·앞뒤 공백")
    if HWP_TRACES.search(text):
        found.append("HWP 변환 흔적")
    if re.search(r"[가-힣]\.[가-힣]", text):
        found.append("문장 사이 띄어쓰기 빠짐")
    if re.search(r"＊은 다영역", text):
        found.append("쪽 아래 설명 섞임")
    return found


def check_broken_text(items: list[dict]) -> Issues:
    issues: Issues = defaultdict(list)
    for item in items:
        for field in FIELDS:
            text = item[field]
            if text is None:
                continue
            for problem in _char_problems(text, allow_newline=field == "explanation", dots=field in DOT_FIELDS):
                issues[problem].append(f"{item['id']}.{field}")
        if "\n" in item["statement"]:
            issues["성취기준 문장에 줄바꿈"].append(item["id"])
    return issues


def check_empty(items: list[dict]) -> Issues:
    issues: Issues = defaultdict(list)
    domains: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for item in items:
        for field in REQUIRED:
            if not isinstance(item.get(field), str) or not item[field].strip():
                issues[f"필수 필드 {field} 가 비었거나 문자열이 아님"].append(item["id"])
        for field in ("area", "explanation"):
            value = item.get(field)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                issues[f"{field} 가 빈 문자열(null 이어야 함)"].append(item["id"])
        if not isinstance(item.get("coreIdeaIds"), list):
            issues["coreIdeaIds 가 목록이 아님"].append(item["id"])
        if item.get("area") is None and item["source"]["book"] not in FOREIGN_BOOKS and item["subjectId"] not in SUBJECTS_WITHOUT_AREAS:
            issues["영역이 null 인데 원문에 영역이 없는 과목이 아님"].append(item["id"])
        domains[(item["subjectId"], re.sub(r"\d{2}\]$", "", item["code"]))].append(item)
    for (subject_id, domain), rows in domains.items():
        if len({row["area"] is None for row in rows}) > 1:
            issues["같은 영역 번호 안에서 영역이 일부만 비어 있음"].append(f"{subject_id} {domain}")
        if len({row["area"] for row in rows if row["area"] is not None}) > 1:
            issues["같은 영역 번호가 영역 이름 둘 이상에 걸침"].append(f"{subject_id} {domain}")
    return issues


def check_codes(items: list[dict]) -> Issues:
    issues: Issues = defaultdict(list)
    by_subject: dict[str, list[tuple[dict, re.Match]]] = defaultdict(list)
    for item in items:
        match = CODE_SHAPE.match(item["code"])
        if match is None:
            issues["코드 모양이 [학년 약칭 (Ⅰ·Ⅱ) (하이픈) 영역-번호] 가 아님"].append(item["id"])
            continue
        by_subject[item["subjectId"]].append((item, match))
        if match.group(1) != GRADE_DIGIT.get(item["gradeGroup"]):
            issues["코드의 학년 숫자가 학년군과 다름"].append(item["id"])
        if LEVEL_OF_GRADE_GROUP.get(item["gradeGroup"][:1]) != item["schoolLevel"]:
            issues["학년군이 학교급과 다름"].append(item["id"])
    for subject_id, rows in by_subject.items():
        abbreviations = {match.group(2) for _, match in rows}
        if len(abbreviations) > 1 and subject_id not in TWO_ABBREVIATIONS:
            issues["한 과목 안에서 과목 약칭이 여러 개"].append(f"{subject_id}: {sorted(abbreviations)}")
        shapes = {(match.group(3), match.group(4), bool(match.group(5))) for _, match in rows}
        if len(shapes) > 1:
            issues["한 과목 안에서 코드 모양(Ⅰ·Ⅱ, 하이픈, 번호 단계)이 섞임"].append(subject_id)
        # 영역 번호는 1 부터 빠짐없이, 영역 안 번호도 1 부터 빠짐없이 (원문이 다른 것은 NUMBERING_FROM_SOURCE)
        grouped: dict[str, dict[int, list[int]]] = defaultdict(lambda: defaultdict(list))
        for item, match in rows:
            grouped[match.group(1) + match.group(2) + match.group(3) + (match.group(5) or "")][int(match.group(6))].append(int(match.group(7)))
        for key, numbers in grouped.items():
            ordered = sorted(numbers)
            if ordered != list(range(1, len(ordered) + 1)) and subject_id not in NUMBERING_FROM_SOURCE:
                issues["영역 번호가 1 부터 이어지지 않음"].append(f"{subject_id} {key}: {ordered}")
            for domain, seq in numbers.items():
                if sorted(seq) != list(range(1, len(seq) + 1)):
                    issues["영역 안 번호가 1 부터 이어지지 않음"].append(f"{subject_id} {key} {domain:02d}: {sorted(seq)}")
    return issues


def check_subject_names(items: list[dict], data: Path = DATA) -> tuple[Issues, dict]:
    issues: Issues = defaultdict(list)
    subjects = {s["id"]: s for s in load("subjects.json", data)["items"]}
    counts = Counter(item["subjectId"] for item in items)
    for item in items:
        expected = f"{item['schoolLevel']}:{item['subjectGroup']}:{item['subject']}"
        if item["subjectId"] != expected:
            issues["subjectId 가 학교급:교과군:과목 꼴과 다름"].append(item["id"])
        subject = subjects.get(item["subjectId"])
        if subject is None:
            issues["subjects.json 에 없는 과목"].append(item["id"])
            continue
        for field, other in (("subject", "name"), ("schoolLevel", "schoolLevel"), ("subjectGroup", "subjectGroup")):
            if item[field] != subject[other]:
                issues[f"subjects.json 의 {other} 와 다름"].append(item["id"])
        if item["gradeGroup"] not in subject["gradeGroups"] or item["category"] not in subject["categories"]:
            issues["subjects.json 의 학년군·구분에 없음"].append(item["id"])
    for subject_id, subject in subjects.items():
        if counts[subject_id] != subject["standardCount"]:
            issues["subjects.json 의 standardCount 가 다름"].append(subject_id)
        if subject["areas"] != areas_of(items, subject_id):
            issues["subjects.json 의 영역 목록이 다름"].append(subject_id)
    simple: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    for subject in subjects.values():
        simple[(subject["schoolLevel"], subject["subjectGroup"], re.sub(rf"[\s{re.escape(MIDDLE_DOTS)}{STANDARD_DOT}]", "", subject["name"]))].add(subject["name"])
    for key, names in simple.items():
        if len(names) > 1:
            issues["같은 과목이 띄어쓰기·가운뎃점만 달라 이름이 둘"].append(f"{key[0]}:{key[1]} {sorted(names)}")
    known_codes = {(item["code"], item["subjectId"]) for item in items}
    code_subjects = defaultdict(set)
    for item in items:
        code_subjects[item["code"]].add(item["subject"])
    levels = load("achievement-levels/levels.json", data)["items"]
    for entry in levels:
        if entry["subjectId"] not in subjects:
            issues["성취수준이 없는 과목을 가리킴"].append(entry["id"])
        elif entry["type"] == "standardLevels" and (entry["standardCode"], entry["subjectId"]) not in known_codes:
            issues["성취수준의 코드가 그 과목에 없음"].append(entry["id"])
    for kind in ("teaching-assessment", "core-ideas"):
        for entry in load(f"{kind}.json", data)["items"]:
            for subject_id in entry["subjectIds"]:
                if subject_id not in subjects:
                    issues[f"{kind} 가 없는 과목을 가리킴"].append(f"{entry['id']} {subject_id}")
    graph = load("graph/prerequisites.json", data)
    for edge in graph["edges"] + graph["crossSubjectEdges"]:
        for end in (edge["from"], edge["to"]):
            code, _, name = end.partition("|")
            if code not in code_subjects:
                issues["그래프가 없는 코드를 가리킴"].append(end)
            elif len(code_subjects[code]) > 1 and name == "":
                issues["그래프에서 과목이 둘인 코드에 과목명이 없음"].append(end)
            elif name and name not in code_subjects[code]:
                issues["그래프의 `코드|과목명` 이 데이터와 다름"].append(end)
    framework = load("framework.json", data)
    if framework["counts"]["areas"] != sum(len(s["areas"]) for s in subjects.values()):
        issues["framework.json 의 영역 수가 다름"].append("counts.areas")
    return issues, {"과목": len(subjects)}


def check_dangling_start(items: list[dict]) -> list[str]:
    return [item["id"] for item in items if item["explanation"] and DANGLING_START.match(item["explanation"])]


def run_checks(items: list[dict], data: Path = DATA) -> dict[str, tuple[Issues, dict]]:
    duplicates = check_duplicates(items)
    names = check_subject_names(items, data)
    return {
        "중복": duplicates,
        "깨진 글자": (check_broken_text(items), {}),
        "빈 필드": (check_empty(items), {}),
        "코드 형식": (check_codes(items), {}),
        "과목명 불일치": names,
    }


def rows_of(issues: Issues) -> int:
    """문제가 있는 성취기준 행 수 ('코드.필드' 꼴은 코드까지만 센다)."""
    ids = {spot.rsplit(".", 1)[0] if spot.rsplit(".", 1)[-1] in FIELDS else spot for spots in issues.values() for spot in spots}
    return len(ids)


def report(items: list[dict], results: dict[str, tuple[Issues, dict]]) -> int:
    total = len(items)
    bad = 0
    print(f"성취기준 {total:,}행 전수 점검\n")
    print("| 검사 | 대상 행 | 문제 행 | 문제 곳 | 종류 |\n|---|---:|---:|---:|---:|")
    for name, (issues, _) in results.items():
        spots = sum(len(v) for v in issues.values())
        bad += spots
        print(f"| {name} | {total:,} | {rows_of(issues):,} | {spots:,} | {len(issues)} |")
    for name, (issues, info) in results.items():
        for kind, spots in issues.items():
            print(f"\n[{name}] {kind}: {len(spots):,}곳 예) {', '.join(spots[:3])}")
        if info:
            print(f"\n[{name}] 참고 {info}")
    dangling = check_dangling_start(items)
    print(f"\n알려진 남은 문제: 앞의 [코드]가 지워져 조사로 시작하는 해설 {len(dangling)}개 (기대 {KNOWN_DANGLING_START})")
    return 1 if bad or len(dangling) != KNOWN_DANGLING_START else 0


# ---------------------------------------------------------------- 바로잡기

def _lines(kind: str, items: list[dict]) -> str:
    head = json.dumps({"schemaVersion": 1, "frameworkId": "kr-2022", "kind": kind, "count": len(items)}, ensure_ascii=False, separators=(",", ":"))[:-1]
    return f'{head},"items":[\n' + ",\n".join(json.dumps(item, ensure_ascii=False, separators=(",", ":")) for item in items) + "\n]}\n"


def build_outputs(data: Path = DATA) -> dict[str, str]:
    standards = load("standards.json", data)
    items = fixed_standards(standards["items"])
    subjects = load("subjects.json", data)["items"]
    new_subjects = [{**s, "areas": areas_of(items, s["id"])} for s in subjects]
    framework = load("framework.json", data)
    framework["counts"]["areas"] = sum(len(s["areas"]) for s in new_subjects)
    return {
        "standards.json": _lines("standards", items),
        "subjects.json": _lines("subjects", new_subjects),
        "framework.json": json.dumps(framework, ensure_ascii=False, indent=2) + "\n",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fix", action="store_true", help="바로잡기를 적용해 데이터 파일을 다시 쓴다")
    parser.add_argument("--check", action="store_true", help="--fix 와 함께: 쓰지 않고 이미 바로잡혀 있는지만 본다")
    parser.add_argument("--data", type=Path, default=DATA, help="data/kr/2022 폴더")
    args = parser.parse_args(argv)
    if args.fix:
        outputs = build_outputs(args.data)
        different = [name for name, text in outputs.items() if (args.data / name).read_text(encoding="utf-8") != text]
        if args.check:
            print("바로잡을 곳이 있습니다: " + ", ".join(different) if different else "이미 바로잡혀 있습니다.")
            return 1 if different else 0
        for name in different:
            (args.data / name).write_text(outputs[name], encoding="utf-8", newline="\n")
        print("다시 쓴 파일: " + (", ".join(different) or "없음"))
        return 0
    items = load("standards.json", args.data)["items"]
    return report(items, run_checks(items, args.data))


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
