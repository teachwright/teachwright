"""선지별 판정, 서술형 자료 상자, 입력 오류 글, 머리 값 맞춤 (Codex 호환 시험 6차, 2026-12-15)."""
import json
import re
import zipfile
from pathlib import Path

import pytest

import fill_exam
from fill_exam_spec import _validate, verdict_notes
from fill_hwpx import FillError
from make_hwpx_save import input_error
from test_fill_exam_pairs import with_clues

FORM = Path(__file__).resolve().parents[2] / "skills/assessment-items/assets/exam_form.hwpx"
PAIR = {"type": "short_table", "stem": "광합성에 필요한 물질과 생성되는 기체를 바르게 짝 지은 것은?", "points": 2,
        "choices": ["물과 산소", "질소와 산소", "포도당과 물", "산소와 이산화 탄소", "이산화 탄소와 산소"], "order_by": "길이", "answer": 5}
REASONS = ["오답: 물 - 원료임", "오답: 질소 - 원료가 아님", "오답: 포도당 - 생성물임", "오답: 산소 - 생성물임", "정답"]


def check(**extra):
    return _validate({"items": [{**PAIR, **extra}]})


def words(path: Path) -> str:
    xml = zipfile.ZipFile(path).read("Contents/section0.xml").decode("utf-8")
    return "".join(re.findall(r"<hp:t>(.*?)</hp:t>", xml, re.S))


def run(tmp_path, capsys, spec, *flags):
    source, out = tmp_path / "지시.json", tmp_path / "원안지.hwpx"
    source.write_text(json.dumps(with_clues({"head": {"school": "○○고등학교", "exam": "시험", "grade": 1, "subject": "과학"}, **spec}), ensure_ascii=False), encoding="utf-8")
    return fill_exam.main([str(FORM), str(source), str(out), *flags]), out, capsys.readouterr().out


def test_verdicts_must_leave_exactly_one_answer():
    check(verdicts=REASONS)
    with pytest.raises(FillError, match="정답인 선지가 2개"):
        check(verdicts=["정답", *REASONS[1:]])
    with pytest.raises(FillError, match="정답인 선지가 0개"):
        check(verdicts=[*REASONS[:4], "오답: 산소 - 다름"])
    with pytest.raises(FillError, match="answer는 5번"):
        check(verdicts=["정답", *REASONS[1:4], "오답: 산소 - 다름"])
    for bad in (REASONS[:4], ["오답", *REASONS[1:]], ["모름", *REASONS[1:]]):
        with pytest.raises(FillError, match="선지 순서대로 5개"):
            check(verdicts=bad)


def test_wrong_side_of_a_pair_is_named_first():
    """6차 2번 문항의 실제 해설("물은 원료이지만 산소는 생성물이다")은 틀린 쪽을 말하지 못한다."""
    with pytest.raises(FillError, match="틀린 쪽을 먼저"):
        check(verdicts=["오답: 원료와 생성물이 섞임", *REASONS[1:]])


def test_missing_verdicts_are_only_noted():
    _, named = _validate({"items": [PAIR, {"type": "written", "stem": "가", "points": 2}, {**PAIR, "verdicts": REASONS}]})
    assert len(verdict_notes(named)) == 1 and verdict_notes(named)[0].startswith("문항 1: 선지별 판정이 없습니다")


def test_verdicts_are_not_printed_on_the_paper(tmp_path, capsys):
    code, out, text = run(tmp_path, capsys, {"items": [{**PAIR, "verdicts": REASONS}]}, "--student")
    assert code == 0 and "판정이 없습니다" not in text and "원료가 아님" not in words(out) and "오답" not in words(out)


def test_written_item_takes_a_data_box_before_the_answer_box(tmp_path, capsys):
    item = {"type": "written", "stem": "까닭을 서술하시오.", "points": 4, "box": ["<자료>", "잎의 일부만 빛을 받게 하였다."]}
    code, out, _ = run(tmp_path, capsys, {"items": [{**PAIR, "verdicts": REASONS}, item]})
    assert code == 0
    xml = zipfile.ZipFile(out).read("Contents/section0.xml").decode("utf-8")
    after = xml[xml.index("까닭을"):]
    assert "잎의 일부만" in after and after.count("<hp:tbl ") >= 2      # 자료 상자와 답 쓰는 상자


def test_input_error_says_what_is_allowed_and_to_run_again(tmp_path, capsys):
    code, out, text = run(tmp_path, capsys, {"items": [{"type": "written", "stem": "가", "points": 2, "bogi": ["ㄱ"]}]})
    assert code == 1 and not out.exists()
    assert text.startswith("입력 오류: 문항 1: 모르는 항목 bogi. 쓸 수 있는 항목: base, box, points, stem, type")
    assert "같은 명령을 다시 실행" in text
    assert input_error("파일 오류: 잠김") == "파일 오류: 잠김" and input_error(KeyError("blocks")).startswith("입력 오류: 'blocks' 값이 필요함")


def test_left_placeholders_follow_the_head_table(tmp_path, capsys):
    """머리 표에 과학·제1학년이 있는데 꼬리말에 "제0학년 공통 <000>"이 남았다 (6차 1번째)."""
    fills = [{"table": 1, "row": 3, "col": 3, "text": "과학"}, {"table": 1, "row": 3, "col": 6, "text": "제1학년"}]
    out = tmp_path / "원안지.hwpx"        # 명령줄은 기본 양식에 head를 요구하므로 함수로 부른다
    text = " ".join(fill_exam.fill_exam(FORM, {"fills": fills, "items": [{**PAIR, "verdicts": REASONS}]}, out).notes)
    assert "제0학년" not in words(out) and "000>" not in words(out) and "'제1학년'(으)로 바꿨습니다" in text


def test_form_listing_names_the_answer_box(capsys):
    assert fill_exam.main(["--inspect", str(FORM)]) == 0
    assert "답 쓰는 상자" in capsys.readouterr().out


def test_every_school_blank_follows_the_school_level(tmp_path, capsys):
    """꼬리말의 00고등학교와 저작권 문구의 ○○고등학교를 함께 맞춘다."""
    fills = [{"table": 1, "row": 3, "col": 6, "text": "중학교 1학년"}]
    out = tmp_path / "원안지.hwpx"
    fill_exam.fill_exam(FORM, {"fills": fills, "items": [{**PAIR, "verdicts": REASONS}]}, out)
    assert "고등학교" not in words(out) and words(out).count("○○중학교") == 2
