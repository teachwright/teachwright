"""성취기준 전수 점검(standards_audit.py)의 시험.

실제 데이터 5,167행 전체가 다섯 가지 점검을 모두 통과해야 하고(다시 생기면 이 시험이 막는다),
점검 함수가 일부러 깨 넣은 입력을 실제로 잡는지도 본다 (점검이 아무것도 못 잡는 채 통과하는 것을 막는다).
"""
from __future__ import annotations

import copy
import json
import re
import shutil
from pathlib import Path

import pytest

import standards_audit as audit

ITEMS = audit.load("standards.json")["items"]


def row(**changes):
    base = copy.deepcopy(next(i for i in ITEMS if i["code"] == "[9과01-01]"))
    base.update(changes)
    return base


# ---------------------------------------------------------------- 실제 데이터 전수

def test_all_rows_counted():
    assert len(ITEMS) == 5167


@pytest.mark.parametrize("name", ["중복", "깨진 글자", "빈 필드", "코드 형식", "과목명 불일치"])
def test_every_row_passes_each_check(name):
    issues, _ = audit.run_checks(ITEMS)[name]
    assert {kind: spots[:5] for kind, spots in issues.items()} == {}


def test_shared_codes_use_code_pipe_subject_ids():
    _, info = audit.check_duplicates(ITEMS)
    assert info["다른 과목과 코드를 나눠 쓰는 코드"] == 11
    assert all("|" in i["id"] for i in ITEMS if sum(1 for j in ITEMS if j["code"] == i["code"]) > 1)


def test_no_dangling_start_explanations_remain():
    # 앞의 [코드]가 지워진 해설은 고시 원문과 대조해 모두 되살렸다. 새로 생기면 이 시험이 막는다.
    assert audit.KNOWN_DANGLING_START == 0
    assert audit.check_dangling_start(ITEMS) == []


def test_explanation_prefix_table_matches_the_data():
    table = audit.load_prefixes()
    by_id = {i["id"]: i for i in ITEMS}
    assert len(table) == 322
    for id_, paragraphs in table.items():
        text = by_id[id_]["explanation"].split("\n")
        for index, prefix in paragraphs.items():
            assert text[int(index)].startswith(prefix), id_
            assert re.fullmatch(r"\[[^\]]+\](?:(?:, |와 )\[[^\]]+\])*", prefix), id_
        assert by_id[id_]["code"] in paragraphs["0"], id_


def test_dangling_check_covers_wide_particles_but_not_determiner():
    for text in ("에서 ‘공동체’의 범위", "에서는 가", "으로 가", "까지 간다", "도 있다", "만 있다"):
        assert audit.DANGLING_START.match(text), text
    for text in ("이 성취기준은 ", "[2바02-01]에서 ", "에서의 활동", "도덕적 판단"):
        assert not audit.DANGLING_START.match(text), text


def test_restore_prefixes_is_idempotent_and_leaves_other_text_alone():
    dangling = "은 무대음향의 범위를 정한다.\n는 둘째 문단이다."
    once = audit.restore_prefixes(dangling, {"0": "[12무대03-01]", "1": "[12무대03-02]"})
    assert once == "[12무대03-01]은 무대음향의 범위를 정한다.\n[12무대03-02]는 둘째 문단이다."
    assert audit.restore_prefixes(once, {"0": "[12무대03-01]", "1": "[12무대03-02]"}) == once
    assert audit.restore_prefixes("그대로", {}) == "그대로"
    assert audit.restore_prefixes(None, {"0": "[x]"}) is None
    assert audit.restore_prefixes("은 가", {"5": "[x]"}) == "은 가"


def test_report_exit_code_is_zero_for_real_data(capsys):
    assert audit.report(ITEMS, audit.run_checks(ITEMS)) == 0
    assert "5,167" in capsys.readouterr().out


def test_fix_is_already_applied_to_saved_files():
    outputs = audit.build_outputs()
    for name, text in outputs.items():
        assert (audit.DATA / name).read_text(encoding="utf-8") == text, f"{name}: python tools/standards_audit.py --fix 가 필요합니다"
    assert audit.main(["--fix", "--check"]) == 0


def test_main_without_fix_passes(capsys):
    assert audit.main([]) == 0


# ---------------------------------------------------------------- 점검이 실제로 잡는지

def test_duplicates_detected():
    items = [row(), row(), row(id="[9과01-01]|다른", subject="다른")]
    issues, _ = audit.check_duplicates(items)
    assert "같은 id 가 둘 이상" in issues
    assert "같은 코드가 같은 과목에 둘 이상" in issues
    assert "id 가 코드(또는 코드|과목) 꼴이 아님" in issues


@pytest.mark.parametrize("bad, expected", [
    ("깨진�글", "U+FFFD"),
    ("제어\x07문자", "제어 문자 U+0007"),
    ("이상한 공백", "이상한 공백 U+00A0"),
    ("전각Ａ글자", "전각 글자 Ａ"),
    ("자모하분리", "분리된 한글 자모 U+1112"),
    ("간체们", "중국어 간체 们"),
    ("가운뎃점 탐구·실험", "가운뎃점 종류 섞임 U+00B7"),
    ("곧은 'ab'", "곧은 따옴표"),
    ("끝났다.다음 문장", "문장 사이 띄어쓰기 빠짐"),
    ("겹친  공백", "겹친·앞뒤 공백"),
    ("그림 [그림 1] 흔적", "HWP 변환 흔적"),
    ("cafe\u0301", "NFC 아님"),
    ("끝이다 ＊은 다영역 고전 표시", "쪽 아래 설명 섞임"),
])
def test_broken_text_detected(bad, expected):
    issues = audit.check_broken_text([row(statement=bad)])
    assert expected in issues, issues


def test_standard_dot_and_newline_in_explanation_are_allowed():
    items = [row(statement="탐구⋅실험을 한다.", explanation="첫 줄\n둘째 줄")]
    assert audit.check_broken_text(items) == {}
    assert "성취기준 문장에 줄바꿈" in audit.check_broken_text([row(statement="가\n나")])


def test_empty_fields_detected():
    items = [row(statement="  ", explanation="", coreIdeaIds=None, area=None)]
    issues = audit.check_empty(items)
    assert "필수 필드 statement 가 비었거나 문자열이 아님" in issues
    assert "explanation 가 빈 문자열(null 이어야 함)" in issues
    assert "coreIdeaIds 가 목록이 아님" in issues
    assert "영역이 null 인데 원문에 영역이 없는 과목이 아님" in issues


def test_null_area_allowed_for_foreign_books_only_when_whole_domain():
    base = row(area=None, explanation=None)
    base["source"] = {"book": audit.FOREIGN_BOOKS[0]}
    assert audit.check_empty([base]) == {}
    mixed = [base, {**base, "id": "x", "code": "[9과01-02]", "area": "힘"}]
    assert "같은 영역 번호 안에서 영역이 일부만 비어 있음" in audit.check_empty(mixed)
    two = [{**base, "area": "가"}, {**base, "id": "y", "code": "[9과01-02]", "area": "나"}]
    assert "같은 영역 번호가 영역 이름 둘 이상에 걸침" in audit.check_empty(two)


def test_code_format_detected():
    items = [
        row(code="9과01-01", id="9과01-01"),
        row(code="[4과01-01]"),          # 학년 숫자가 학년군(중학교 1~3학년 → 9)과 다름
        row(code="[9과01-01]", gradeGroup="초등학교 3~4학년"),  # 학년군이 학교급과 다름
    ]
    issues = audit.check_codes(items)
    assert "코드 모양이 [학년 약칭 (Ⅰ·Ⅱ) (하이픈) 영역-번호] 가 아님" in issues
    assert "코드의 학년 숫자가 학년군과 다름" in issues
    assert "학년군이 학교급과 다름" in issues


def test_code_consistency_inside_subject_detected():
    items = [
        row(code="[9과01-01]"),
        row(code="[9물01-02]", id="[9물01-02]"),       # 약칭이 다름
        row(code="[9과Ⅰ03-01]", id="[9과Ⅰ03-01]"),     # 모양이 다름, 영역 번호가 건너뜀
        row(code="[9과01-03]", id="[9과01-03]"),         # 영역 안 번호가 건너뜀
    ]
    issues = audit.check_codes(items)
    assert "한 과목 안에서 과목 약칭이 여러 개" in issues
    assert "한 과목 안에서 코드 모양(Ⅰ·Ⅱ, 하이픈, 번호 단계)이 섞임" in issues
    assert "영역 안 번호가 1 부터 이어지지 않음" in issues


def test_domain_numbering_gap_detected():
    items = [row(code="[9과01-01]"), row(code="[9과03-01]", id="[9과03-01]")]
    assert "영역 번호가 1 부터 이어지지 않음" in audit.check_codes(items)


def test_subject_name_mismatch_detected():
    items = [row(subject="다른 이름"), row(subjectId="middle:과학:없는 과목", id="z"), row(schoolLevel="high", id="w")]
    issues, _ = audit.check_subject_names(items)
    assert "subjectId 가 학교급:교과군:과목 꼴과 다름" in issues
    assert "subjects.json 에 없는 과목" in issues
    assert "subjects.json 의 name 와 다름" in issues
    assert "subjects.json 의 학년군·구분에 없음" in audit.check_subject_names([row(category="없는구분")])[0]
    assert "subjects.json 의 standardCount 가 다름" in issues
    assert "subjects.json 의 영역 목록이 다름" in issues


def test_cross_file_subject_references_detected(tmp_path):
    data = tmp_path / "2022"
    shutil.copytree(audit.DATA, data)
    levels = json.loads((data / "achievement-levels" / "levels.json").read_text(encoding="utf-8"))
    levels["items"][0]["subjectId"] = "high:없는:과목"
    levels["items"][1]["standardCode"] = "[9없01-01]"
    (data / "achievement-levels" / "levels.json").write_text(json.dumps(levels, ensure_ascii=False), encoding="utf-8")
    ta = json.loads((data / "teaching-assessment.json").read_text(encoding="utf-8"))
    ta["items"][0]["subjectIds"] = ["high:없는:과목"]
    (data / "teaching-assessment.json").write_text(json.dumps(ta, ensure_ascii=False), encoding="utf-8")
    graph = json.loads((data / "graph" / "prerequisites.json").read_text(encoding="utf-8"))
    graph["edges"][0]["from"] = "[9없01-01]"
    graph["edges"][1]["from"] = "[12심독01-01]"          # 과목이 둘인 코드에 과목명이 없음
    graph["edges"][2]["from"] = "[12심독01-01]|없는 과목"  # 과목명이 데이터와 다름
    (data / "graph" / "prerequisites.json").write_text(json.dumps(graph, ensure_ascii=False), encoding="utf-8")
    framework = json.loads((data / "framework.json").read_text(encoding="utf-8"))
    framework["counts"]["areas"] += 1
    (data / "framework.json").write_text(json.dumps(framework, ensure_ascii=False), encoding="utf-8")
    issues, _ = audit.check_subject_names(ITEMS, data)
    for kind in ("성취수준이 없는 과목을 가리킴", "성취수준의 코드가 그 과목에 없음", "teaching-assessment 가 없는 과목을 가리킴",
                 "그래프가 없는 코드를 가리킴", "그래프에서 과목이 둘인 코드에 과목명이 없음", "그래프의 `코드|과목명` 이 데이터와 다름",
                 "framework.json 의 영역 수가 다름"):
        assert kind in issues, kind


def test_same_subject_two_spellings_detected(tmp_path):
    data = tmp_path / "2022"
    shutil.copytree(audit.DATA, data)
    subjects = json.loads((data / "subjects.json").read_text(encoding="utf-8"))
    clone = {**subjects["items"][0], "id": "elementary:과학:과 학", "name": "과 학"}
    subjects["items"].append(clone)
    (data / "subjects.json").write_text(json.dumps(subjects, ensure_ascii=False), encoding="utf-8")
    issues, _ = audit.check_subject_names(ITEMS, data)
    assert "같은 과목이 띄어쓰기·가운뎃점만 달라 이름이 둘" in issues


# ---------------------------------------------------------------- 바로잡기

@pytest.mark.parametrize("before, after", [
    ("탐구·실험", "탐구⋅실험"), ("탐구･실험", "탐구⋅실험"), ("탐구‧실험", "탐구⋅실험"), ("설계ㆍ 수행", "설계⋅수행"),
    ("‘통합과학2'에서", "‘통합과학2’에서"), ("의미한다.예) A", "의미한다. 예) A"),
    ("초점을 둔다. ＊은 다영역 고전 표시(이하 동일)", "초점을 둔다."),
    ("a·b 곱", "a·b 곱"),      # 한글이 아닌 곳의 점(곱셈)은 그대로
])
def test_fix_text(before, after):
    assert audit.fix_text(before) == after


def test_fix_text_none_and_idempotent():
    assert audit.fix_text(None) is None
    once = audit.fix_text("탐구·실험과 설계ㆍ 수행")
    assert audit.fix_text(once) == once


def test_fixed_standards_does_not_mutate_and_leaves_missing_area():
    broken = row(subjectId="high:제2외국어:스페인어권 문화", code="[12스문01-01]", area=None, statement="가·나")
    snapshot = copy.deepcopy(broken)
    [fixed] = audit.fixed_standards([broken])
    assert broken == snapshot
    assert fixed["area"] is None  # 원문에 영역이 없는 과목은 채우지 않는다
    assert fixed["statement"] == "가⋅나"


def test_fix_writes_and_check_detects(tmp_path, capsys):
    data = tmp_path / "2022"
    shutil.copytree(audit.DATA, data)
    path = data / "standards.json"
    broken = json.loads(path.read_text(encoding="utf-8"))
    broken["items"][0]["statement"] = "가·나 다."
    path.write_text(audit._lines("standards", broken["items"]), encoding="utf-8")
    assert audit.main(["--fix", "--check", "--data", str(data)]) == 1
    assert "standards.json" in capsys.readouterr().out
    assert audit.main(["--fix", "--data", str(data)]) == 0
    assert audit.main(["--fix", "--check", "--data", str(data)]) == 0
    assert json.loads(path.read_text(encoding="utf-8"))["items"][0]["statement"] == "가⋅나 다."


def test_report_fails_when_problems_exist(capsys):
    items = [row(statement="깨진�.")]
    assert audit.report(items, audit.run_checks(items)) == 1
    assert "깨진 글자" in capsys.readouterr().out


def test_rows_of_counts_rows_not_spots():
    assert audit.rows_of({"a": ["[9과01-01].statement", "[9과01-01].explanation", "[9과01-02].area"]}) == 2
    assert audit.rows_of({"a": ["high:과목", "high:과목"]}) == 1
