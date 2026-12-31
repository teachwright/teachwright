"""수행평가 세부 계획(기본 양식) 생성기 시험."""
import itertools
import re
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared" / "scripts"))
from make_hwpx import validate_package  # noqa: E402

from make_rubric_form import DEFAULT_NOTES, FormError, _scale, build, main  # noqa: E402

TASK = {
    "title": "1. 생활 속 명제 발표하기",
    "standards": ["[10공수2-02-04] 명제와 조건의 뜻을 안다.", "~", "[10공수2-02-06] 역과 대우를 이해한다."],
    "methods": ["구술·발표", "기타(관찰)"],
    "areas": [{"name": "명제 발표", "elements": [
        {"name": "명제 판별", "levels": [["세 개를 구별함.", 10], ["두 개를 구별함.", 8], ["한 개를 구별함.", 6], ["구별하지 못함.", 4]]},
        {"name": "역과 대우", "levels": [["역과 대우를 씀.", 10], ["하나만 씀.", 7], ["쓰지 못함.", 4]]},
        {"name": "발표", "levels": [["근거를 들어 답함.", 10], ["근거 없이 답함.", 7]]}]}],
    "base": [["미참여(기본점수)", "○ [확인 필요]"], ["장기 미인정 결시(기본점수의 -1)", "○ [확인 필요]"]],
}


def section(path: Path) -> str:
    with zipfile.ZipFile(path) as package:
        return package.read("Contents/section0.xml").decode("utf-8")


def texts(xml: str) -> str:
    return "".join(re.findall(r"<hp:t>([^<]*)</hp:t>", xml.replace("<hp:fwSpace/>", " ")))


def make(tmp_path: Path, spec: dict) -> str:
    out = tmp_path / "out.hwpx"
    build(spec, out)
    assert not validate_package(out)
    return section(out)


def test_rows_follow_elements_and_levels(tmp_path):
    xml = make(tmp_path, TASK)
    table = re.search(r"<hp:tbl .*?</hp:tbl>", xml, re.S).group(0)
    # 성취기준 + 평가 방법 + 머리행 + 수준 9행 + 기본점수 2행 + 유의사항 2행
    assert re.search(r'rowCnt="(\d+)"', table).group(1) == str(3 + 9 + 2 + 2)
    assert table.count("<hp:tr>") == 16
    rows = [int(r) for r in re.findall(r'rowAddr="(\d+)"', table)]
    assert sorted(set(rows)) == list(range(16))
    spans = dict(re.findall(r'<hp:t>([^<]*)</hp:t>.*?<hp:cellSpan colSpan="\d+" rowSpan="(\d+)"', table, re.S))
    assert spans.get("명제 판별") == "4" and spans.get("역과 대우") == "3" and spans.get("발표") == "2"


def test_texts_points_and_scale(tmp_path):
    words = texts(make(tmp_path, TASK))
    assert "1. 생활 속 명제 발표하기" in words
    assert "(30점)" in words and "(10점)" in words
    assert "■구술·발표" in words and "■기타(관찰)" in words and "□서술·논술" in words
    assert "30, 2827, 2625, 24" in words             # 평가 척도: 나올 수 있는 합 전부. 칸을 넘쳐 한 줄에 둘씩
    assert DEFAULT_NOTES[0] in words
    assert "근현대" not in words and "전시실" not in words                # 양식의 옛 글이 남지 않는다


def test_area_and_scale_span_all_level_rows(tmp_path):
    table = re.search(r"<hp:tbl .*?</hp:tbl>", make(tmp_path, TASK), re.S).group(0)
    area = re.search(r"<hp:t>명제 발표</hp:t>.*?rowSpan=\"(\d+)\"", table, re.S).group(1)
    assert area == "9"


def test_feedback_rows_come_only_when_given(tmp_path):
    # 3차 평가: 중·고 채점기준표에도 가장 낮은 단계 학생의 피드백 줄을 둔다 (지도안 평가 계획표의 "피드백(하)")
    plain = make(tmp_path, TASK)
    assert "피드백 계획" not in texts(plain)                     # 주지 않으면 이전과 같은 표
    element = {**TASK["areas"][0]["elements"][0], "feedback": "명제와 조건의 예를 한 쌍씩 견주어 다시 고르게 함"}
    task = {**TASK, "areas": [{"name": "명제 발표", "elements": [element, *TASK["areas"][0]["elements"][1:]]}]}
    out = tmp_path / "feedback.hwpx"
    build(task, out)
    assert not validate_package(out)
    xml = section(out)
    table = re.search(r"<hp:tbl .*?</hp:tbl>", xml, re.S).group(0)
    assert re.search(r'rowCnt="(\d+)"', table).group(1) == str(3 + 9 + 2 + 2 + 2)
    assert sorted({int(r) for r in re.findall(r'rowAddr="(\d+)"', table)}) == list(range(18))
    words = texts(xml)
    assert "피드백 계획" in words and "명제 판별: 명제와 조건의 예를 한 쌍씩 견주어 다시 고르게 함" in words
    assert words.index("피드백 계획") < words.index("학생 유의사항")
    assert "역과 대우:" not in words                              # 피드백이 없는 요소는 줄을 만들지 않는다


@pytest.mark.parametrize("value", ["", "  ", 3])
def test_empty_feedback_is_refused(tmp_path, value):
    element = {**TASK["areas"][0]["elements"][0], "feedback": value}
    with pytest.raises(FormError, match="피드백"):
        build({**TASK, "areas": [{"name": "명제 발표", "elements": [element]}]}, tmp_path / "out.hwpx")


def test_several_tasks_and_no_base_rows(tmp_path):
    second = {**TASK, "title": "2. 둘째 과제", "base": [], "notes": []}
    xml = make(tmp_path, {"tasks": [TASK, second]})
    assert xml.count("<hp:tbl ") == 2 and xml.count("<hp:secPr") == 1
    assert "2. 둘째 과제" in texts(xml)


@pytest.mark.parametrize("bad, message", [
    ({"methods": ["관찰"]}, "평가 방법"),
    ({"areas": []}, "areas"),
    ({"areas": [{"name": "가", "elements": [{"name": "나", "levels": [["글", -1]]}]}]}, "점수"),
    ({"title": ""}, "제목"),
])
def test_bad_input_is_refused_in_korean(tmp_path, bad, message):
    with pytest.raises(FormError, match=message):
        build({**TASK, **bad}, tmp_path / "out.hwpx")


def test_does_not_overwrite(tmp_path, capsys):
    spec = tmp_path / "in.json"
    spec.write_text(__import__("json").dumps(TASK, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "out.hwpx"
    assert main([str(spec), str(out)]) == 0
    assert main([str(spec), str(out)]) == 1
    assert "덮어쓰지 않음" in capsys.readouterr().out


def test_control_characters_are_removed_not_written(tmp_path):
    task = {**TASK, "title": "1. 제\u0001목", "standards": ["[10공수2-02-04] 명제\u000b와 조건"],
            "areas": [{"name": "명제\u0002 발표", "elements": [{"name": "판\u000c별", "levels": [["구\u0001별함.", 10]]}]}],
            "notes": ["유의\u0001사항"]}
    xml = make(tmp_path, task)                     # make는 validate_package 통과까지 본다
    assert not re.search("[\x00-\x08\x0b\x0c\x0e-\x1f]", xml)
    words = texts(xml)
    for word in ("1. 제목", "명제와 조건", "명제 발표", "판별", "구별함.", "유의사항"):
        assert word in words


def test_bom_json_is_read(tmp_path):
    spec = tmp_path / "in.json"
    spec.write_text(__import__("json").dumps(TASK, ensure_ascii=False), encoding="utf-8-sig")
    out = tmp_path / "out.hwpx"
    assert main([str(spec), str(out)]) == 0
    assert not validate_package(out)


def test_failed_check_leaves_no_file(tmp_path, monkeypatch):
    import make_rubric_form
    monkeypatch.setattr(make_rubric_form, "validate_package", lambda path: ["가짜 문제"])
    with pytest.raises(FormError, match="가짜 문제"):
        build(TASK, tmp_path / "out.hwpx")
    assert list(tmp_path.iterdir()) == []


def _task(*levels_per_element, scale=None):
    return {"scale": scale, "areas": [{"name": "가", "elements": [
        {"name": f"요소{i}", "levels": [["", score] for score in scores]} for i, scores in enumerate(levels_per_element)]}]}


def test_scale_lists_each_reachable_total_when_few():
    # 나올 수 있는 합만 적는다 (1점 간격이 아니다): 10+5, 10+3, 6+5, 6+3
    assert _scale(_task([10, 6], [5, 3])) == ["15", "13", "11", "9"]


def _reachable(*levels_per_element):
    """코드와 따로 센 나올 수 있는 합 (모든 고르기를 하나씩 더함)."""
    return sorted({round(sum(pick), 4) for pick in itertools.product(*levels_per_element)}, reverse=True)


@pytest.mark.parametrize("levels", [
    [[10, 8, 6, 5]] * 3,                                                  # 30점: 29, 27점은 나올 수 없다
    [[40, 35, 30, 25, 20], [40, 35, 30, 25, 20], [20, 18, 16, 14, 12]],   # 100점
    [[10, 0]] * 10,
    [[8, 6, 4], [12, 9.5, 7], [10, 8]],                                   # 소수
    [[0.1, 0], [0.2, 0], [0.3, 0]],                                       # 0.1+0.2와 0.3은 같은 점수
])
def test_scale_is_exactly_the_reachable_totals(levels):
    """나올 수 있는 합만, 큰 것부터, 하나도 빼거나 구간으로 묶지 않는다 (2026-12-26 사용자 결정)."""
    assert [float(value) for value in _scale(_task(*levels))] == _reachable(*levels)


def test_thirty_point_scale_skips_totals_nobody_can_get():
    assert _scale(_task(*[[10, 8, 6, 5]] * 3)) == [
        "30", "28", "26", "25", "24", "23", "22", "21", "20", "19", "18", "17", "16", "15"]


def test_school_scale_is_kept_and_impossible_scores_are_told(tmp_path):
    assert _scale(_task([10, 5], scale=[10, "9~6", 5])) == ["10", "9~6", "5"]
    long = list(range(100, 19, -2))
    assert _scale(_task([20, 16, 12, 8, 4], scale=long)) == [str(value) for value in long]
    task = {**_full(30, 1), "scale": [30, 29, 28, 27]}
    notices = build(task, tmp_path / "x.hwpx")
    assert any("나올 수 없는 점수가 있음: 29, 27." in line for line in notices)
    assert not any("나올 수 없는" in line for line in build(_full(30, 1), tmp_path / "y.hwpx"))


def _full(total, areas):
    """만점 total, 평가 영역 areas개인 과제."""
    levels = {30: [[10, 8, 6, 5]] * 3, 100: [[40, 32, 24, 20], [35, 28, 21, 18], [25, 20, 15, 12]]}[total]
    elements = [{"name": f"요소{i}", "levels": [[f"기준 {score}", score] for score in scores]} for i, scores in enumerate(levels)]
    parts = [elements[i:i + 1] for i in range(areas - 1)] + [elements[areas - 1:]]
    return {"title": "1. 과제", "standards": ["[9과12-01] 문장"], "methods": ["서술·논술"],
            "areas": [{"name": f"영역{i}", "elements": part} for i, part in enumerate(parts)], "base": [["미참여", "2"]]}


def _tcs(xml):
    return re.findall(r"<hp:tc .*?</hp:tc>", re.search(r"<hp:tbl .*?</hp:tbl>", xml, re.S).group(0), re.S)


def _border(path, tc):
    header = zipfile.ZipFile(path).read("Contents/header.xml").decode("utf-8")
    number = re.search(r'borderFillIDRef="(\d+)"', tc).group(1)
    fill = re.search(rf'<hh:borderFill id="{number}".*?</hh:borderFill>', header, re.S).group(0)
    return {side: re.search(rf'<hh:{side}Border type="(\w+)" width="([^"]+)"', fill).groups()
            for side in ("top", "left", "bottom")}


@pytest.mark.parametrize("total", [30, 100])
@pytest.mark.parametrize("areas", [1, 2, 3])
def test_only_the_first_area_has_the_double_top_line(tmp_path, total, areas):
    """둘째 영역부터는 옆 칸처럼 위쪽이 한 줄이고, 왼쪽 바깥 선은 굵다."""
    out = tmp_path / "x.hwpx"
    assert build(_full(total, areas), out) == [f"'1. 과제' 만점: {total}점. 선생님이 만점을 말하지 않았으면 이 만점이 맞는지 답변에서 묻는다"]
    assert not validate_package(out)
    cells = [next(tc for tc in _tcs(section(out)) if f">영역{i}<" in tc) for i in range(areas)]
    borders = [_border(out, tc) for tc in cells]
    assert borders[0]["top"][0] == "DOUBLE_SLIM"
    assert all(border["top"] == ("SOLID", "0.12 mm") for border in borders[1:])
    assert all(border["left"] == ("SOLID", "0.4 mm") for border in borders)


@pytest.mark.parametrize("extra", [{"notes": []}, {"notes": [], "base": []}, {}])
def test_the_last_row_closes_the_table_with_the_outer_line(tmp_path, extra):
    out = tmp_path / "x.hwpx"
    build({**_full(30, 2), **extra}, out)
    assert not validate_package(out)
    tcs = _tcs(section(out))
    ends = [(int(re.search(r'rowAddr="(\d+)"', tc).group(1)) + int(re.search(r'rowSpan="(\d+)"', tc).group(1)), tc) for tc in tcs]
    last = [tc for end, tc in ends if end == max(end for end, _ in ends)]
    assert last and all(_border(out, tc)["bottom"] == ("SOLID", "0.4 mm") for tc in last)


def test_school_scale_still_works_when_totals_are_too_many_to_count(tmp_path):
    """학교 척도를 주면 합이 400가지를 넘어도 만든다. 파일만 남기고 오류로 끝나지 않는다."""
    odd = [[20, 16.3, 12.1, 8.7, 4.9], [20, 15.8, 11.6, 7.3, 3.2], [20, 17.1, 13.4, 9.2, 5.5],
           [20, 14.9, 10.7, 6.1, 2.4], [20, 18.2, 12.9, 8.3, 1.6]]
    task = {**_full(30, 1), "scale": [100, 90, 80], "areas": [{"name": "가", "elements": [
        {"name": f"요소{i}", "levels": [[f"기준 {s}", s] for s in scores]} for i, scores in enumerate(odd)]}]}
    notices = build(task, tmp_path / "x.hwpx")
    assert "만점: 100점" in notices[0] and "확인하지 못함" in notices[1]
    with pytest.raises(FormError, match="'scale'로 직접"):
        build({**task, "scale": None}, tmp_path / "y.hwpx")
    assert not (tmp_path / "y.hwpx").exists()


def test_a_crowded_scale_cell_puts_several_scores_on_a_line(tmp_path):
    """100점: 합이 39가지라 한 줄에 하나씩은 칸을 넘친다. 한 줄에 여러 점수를 적고 빠뜨리지 않는다."""
    out = tmp_path / "x.hwpx"
    build(_full(100, 1), out)
    cell = next(tc for tc in _tcs(section(out)) if ">100, 95<" in tc)
    lines = re.findall(r"<hp:t>([^<]*)</hp:t>", cell)
    values = ", ".join(lines).split(", ")
    assert [float(value) for value in values] == _reachable([40, 32, 24, 20], [35, 28, 21, 18], [25, 20, 15, 12])
    assert any(">100점<" in tc and ">영역0<" in tc for tc in _tcs(section(out)))          # "(100점)"은 좁은 칸에서 "점)"만 넘어간다


def test_scale_refuses_when_totals_explode():
    odd = [[round(level + element * 0.013 + level * level * 0.0007, 4) for level in range(10)] for element in range(4)]
    with pytest.raises(FormError, match="'scale'로 직접"):
        _scale(_task(*odd))


# ---------------------------------------------------------------- 초등: 점수 없이 단계 이름

STAGE_TASK = {
    "title": "1. 전기 회로 꾸미기", "standards": ["[6과15-01] 전기 회로의 특징을 말할 수 있다."], "methods": ["실험·실습"],
    "areas": [{"name": "전기 회로 꾸미기", "elements": [
        {"name": "회로 설계", "levels": [["길을 화살표로 나타냄.", "잘함"], ["길을 그림.", "보통"], ["부품만 그림.", "노력 요함"]]},
        {"name": "회로 설명", "levels": [["두 가지를 말함.", "잘함"], ["한 가지를 말함.", "보통"], ["말하지 못함.", "노력 요함"]]}]}],
}


def test_stage_names_replace_every_score(tmp_path):
    """단계 이름으로 주면 점수·만점·배점 글이 표에 하나도 없다 (2026-12-15 품질 평가 rubric #4)."""
    xml = make(tmp_path, STAGE_TASK)
    cells = re.findall(r"<hp:t>([^<]*)</hp:t>", re.search(r"<hp:tbl .*?</hp:tbl>", xml, re.S).group(0))
    assert not [c for c in cells if re.fullmatch(r"[\d~.]+", c) or re.search(r"\d점|배점", c)]
    assert "채점 기준" in cells
    assert cells.count("잘함") == 3 and cells.count("노력 요함") == 3       # 요소 둘 + 평가 척도 칸 하나


def test_stage_names_and_scores_do_not_mix(tmp_path):
    mixed = {**STAGE_TASK, "areas": [{"name": "가", "elements": [{"name": "나", "levels": [["다", "잘함"], ["라", 2]]}]}]}
    with pytest.raises(FormError, match="단계 이름과 점수를 섞"):
        build(mixed, tmp_path / "x.hwpx")


def test_absent_score_above_the_lowest_and_missing_scale_scores_are_told(tmp_path):
    """미참여 12점이 만점 10점보다 높고, 줄 수 있는 6점이 척도에 없어도 말이 없었다 (Codex, 2026-12-30)."""
    task = {"title": "발표", "areas": [{"name": "내용", "elements": [{"name": "근거", "levels": [["충분", 10], ["일부", 6], ["없음", 4]]}]}]}
    said = "\n".join(build({**task, "base": [["미참여 학생", "12점"]], "scale": [10, 4]}, tmp_path / "x.hwpx"))
    assert "12점(가장 낮은 합 4점)" in said and "척도에 없는 점수가 있음: 6." in said
    said = "\n".join(build({**task, "base": [["미참여 학생", "3점"]], "scale": ["10~4"]}, tmp_path / "y.hwpx"))
    assert "미참여" not in said and "없는 점수" not in said


def test_the_timing_row_appears_only_when_given(tmp_path):
    base = {"title": "1. 발표하기", "standards": ["[10공수2-02-04] 명제"], "methods": ["구술·발표"],
            "areas": [{"name": "발표", "elements": [{"name": "설명", "levels": [["정확히 설명함", 10], ["일부 설명함", 5]]}]}]}
    rows = {}
    for name, spec in (("없음", base), ("있음", {**base, "timing": "5월 3주"}), ("빈칸", {**base, "timing": " "})):
        out = tmp_path / f"{name}.hwpx"
        build(spec, out)
        with zipfile.ZipFile(out) as archive:
            xml = archive.read("Contents/section0.xml").decode("utf-8")
        found = re.findall(r"<hp:tr>.*?</hp:tr>", xml, re.S)
        assert f'rowCnt="{len(found)}"' in xml
        assert [int(re.search(r'rowAddr="(\d+)"', row).group(1)) for row in found] == list(range(len(found)))
        rows[name] = len(found), "평가 시기" in xml, "5월 3주" in xml
    assert rows["있음"] == (rows["없음"][0] + 1, True, True)
    assert rows["빈칸"] == rows["없음"] and rows["없음"][1:] == (False, False)
    with pytest.raises(FormError, match="timing"):
        build({**base, "timing": 5}, tmp_path / "x.hwpx")
