"""지시 하나로 원안지·학생용·정답을 함께 만들기 (Codex 호환 시험 9차 문제 17·20·23·24, 2026-12-15)."""
import json
import re
import zipfile

import pytest

import make_exam  # 먼저 불러야 저장소에서 shared/scripts를 찾는다
import fill_exam
import make_hwpx
from fill_exam_order import choice_order_notes

HEAD = {"school": "○○중학교", "year": 2026, "exam": "광합성 형성평가", "grade": 1, "subject": "과학"}
CHOICES = ["빛이 세지면 기포 수가 늘 줄어든다.", "빛이 4 이상이면 속도가 같다.", "기포는 질소이다.", "빛이 없어도 기포 수는 같다.", "물이 없다."]
ITEM = {"type": "combo_table", "stem": "옳은 것은?", "points": 60, "answer": 2, "layout": "5x1", "choices": CHOICES,
        "verdicts": ["오답: 줄지 않았다", "정답: 4와 5가 같다", "오답: 산소이다", "오답: 빛이 없으면 0이다", "오답: 물에서 했다"]}
WRITTEN = {"type": "written", "stem": "까닭을 쓰시오.", "points": 40}
KEY = [{"type": "heading", "level": 2, "text": "서답형 1 채점 기준"}, {"type": "paragraph", "text": "예시 답안: 빛이 필요하다."}]
INFO = {"header": ["문항", "유형", "내용 영역", "성취기준", "행동 영역", "난이도", "배점", "정답"],
        "rows": [["1", "선택형", "빛", "[9과12-01]", "분석", "보통", "60", ""], ["서답형 1", "서술형", "빛", "[9과12-01]", "탐구", "보통", "40", "별첨"]]}


def write(folder, spec, name="지시.json"):
    (folder / name).write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    return str(folder / name)


def exam(**change):
    spec = {"head": HEAD, "items": [ITEM, WRITTEN], "key": KEY, **change}
    return {key: value for key, value in spec.items() if value is not None}


def xml(path):
    return zipfile.ZipFile(path).read("Contents/section0.xml").decode("utf-8")


def words(path):
    return "".join(re.findall(r"<hp:t>(.*?)</hp:t>", xml(path), re.S))


def test_one_command_makes_teacher_student_and_key_files(tmp_path, capsys):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(info=INFO)), str(out)]) == 0
    said = capsys.readouterr().out
    assert sorted(path.name for path in out.iterdir()) == sorted([make_exam.TEACHER, make_exam.STUDENT, make_exam.KEY, make_exam.INFO])
    assert "markpen" in xml(out / make_exam.TEACHER) and "markpen" not in xml(out / make_exam.STUDENT)
    assert "나눠 주지 않습니다" in said and "구조 검사 통과" in said
    key, paper = words(out / make_exam.KEY), words(out / make_exam.STUDENT)
    order = sorted(CHOICES, key=paper.index)
    for mark, choice in zip("①②③④⑤", order):
        assert mark + " " + ITEM["verdicts"][CHOICES.index(choice)] in key
    answer = "①②③④⑤"[order.index(CHOICES[1])]
    assert f"1번 정답 {answer}" in key and answer in words(out / make_exam.INFO) and "별첨" in words(out / make_exam.INFO)
    assert "60점" in key and "40점" in key and "100점" in key and "예시 답안" in key


def test_check_leaves_no_file(tmp_path, capsys):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam()), str(out), "--check"]) == 0
    assert not out.exists() and "아직 만들지 않음" in capsys.readouterr().out


@pytest.mark.parametrize("change, message", [
    ({"key": None}, "서답형 1문항의 채점 기준"), ({"head": None}, "head로 채워야"), ({"key": "글"}, "목록이어야"),
    ({"items": [{key: value for key, value in ITEM.items() if key != "verdicts"}, WRITTEN]}, "verdicts가 없어"),
    ({"key": [*KEY, {"type": "paragraph", "text": "1번 정답 ②. ① 줄지 않았다."}]}, "선택형 1번의 해설이 있음"),
    ({"items": [{**ITEM, "answer": 3}, WRITTEN]}, "answer는 3번"), ({"key": [{"type": "없음"}]}, "")])
def test_any_problem_leaves_nothing_behind(tmp_path, capsys, change, message):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(**change)), str(out)]) == 1
    said = capsys.readouterr().out
    assert message in said and "하나도 만들지 않았습니다" in said and [path.name for path in tmp_path.iterdir()] == ["지시.json"]


def test_own_files_are_replaced_in_the_same_folder(tmp_path):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam()), str(out)]) == 0
    assert make_exam.main([write(tmp_path, exam(items=[ITEM, {**WRITTEN, "stem": "새 발문을 쓰시오."}])), str(out)]) == 0
    assert "새 발문" in words(out / make_exam.STUDENT) and "새 발문" in words(out / make_exam.TEACHER)


@pytest.mark.parametrize("name", [make_exam.TEACHER, make_exam.STUDENT, make_exam.KEY])
def test_files_saved_by_a_teacher_are_not_replaced(tmp_path, capsys, name):
    source, out = write(tmp_path, exam()), tmp_path / "결과"
    assert make_exam.main([source, str(out)]) == 0
    with zipfile.ZipFile(out / name) as archive:
        entries = {info: archive.read(info) for info in archive.infolist()}
    with zipfile.ZipFile(out / name, "w") as archive:
        for info, data in entries.items():
            archive.writestr(info, re.sub(rb'("lastsaveby" content="text">)[^<]*', rb"\1someone", data))
    before = {path.name: path.read_bytes() for path in out.iterdir()}
    assert make_exam.main([source, str(out)]) == 1 and "덮어쓰지 않음" in capsys.readouterr().out
    assert {path.name: path.read_bytes() for path in out.iterdir()} == before


def test_failed_replacement_restores_the_old_files(tmp_path, monkeypatch):
    out, real, calls = tmp_path / "결과", open, []
    assert make_exam.main([write(tmp_path, exam()), str(out)]) == 0
    before = {path.name: path.read_bytes() for path in out.iterdir()}

    def failing(path, mode="r", *rest, **options):
        calls.append(path) if mode == "wb" else None
        if len(calls) == 3:
            raise PermissionError(13, "잠김", str(path))
        return real(path, mode, *rest, **options)

    monkeypatch.setattr(make_exam, "open", failing, raising=False)
    assert make_exam.main([write(tmp_path, exam(items=[ITEM, {**WRITTEN, "stem": "새 발문을 쓰시오."}])), str(out)]) == 1
    assert {path.name: path.read_bytes() for path in out.iterdir()} == before


def test_old_info_table_is_not_left_beside_a_new_exam(tmp_path, capsys):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(info=INFO)), str(out)]) == 0
    assert make_exam.main([write(tmp_path, exam()), str(out)]) == 1 and "info를 함께" in capsys.readouterr().out


def test_exam_of_choices_only_and_of_written_only(tmp_path):
    assert make_exam.main([write(tmp_path, exam(items=[{**ITEM, "points": 100}], key=None)), str(tmp_path / "가")]) == 0
    assert make_exam.main([write(tmp_path, exam(items=[{**WRITTEN, "points": 100}])), str(tmp_path / "나")]) == 0


def test_usage_and_school_form(tmp_path, capsys):
    assert make_exam.main([]) == 2 and "--check" in capsys.readouterr().out
    assert make_exam.main([write(tmp_path, exam()), str(tmp_path / "가"), "--form", str(tmp_path / "없음.hwpx")]) == 1
    assert make_exam.main([write(tmp_path, exam()), str(tmp_path / "나"), "--form", str(make_exam.DEFAULT_FORM)]) == 0


def test_marked_paper_needs_a_teacher_name(tmp_path, capsys):
    """정답이 표시된 파일만 "시험지.hwpx"로 나온 일 (문제 24)."""
    source, form = write(tmp_path, exam()), str(make_exam.DEFAULT_FORM)
    assert fill_exam.main([form, source, str(tmp_path / "시험지.hwpx")]) == 1 and "--student를 붙이고" in capsys.readouterr().out
    assert fill_exam.main([form, source, str(tmp_path / "시험지.hwpx"), "--student"]) == 0
    assert fill_exam.main([form, source, str(tmp_path / "시험지_원안지.hwpx")]) == 0 and "형광펜 표시 있음" in capsys.readouterr().out


def test_default_form_without_head_is_refused(tmp_path, capsys):
    source = write(tmp_path, exam(head=None))
    assert fill_exam.main([str(make_exam.DEFAULT_FORM), source, str(tmp_path / "원안지.hwpx")]) == 1 and '"head"' in capsys.readouterr().out


def test_hand_written_choice_explanations_are_refused(tmp_path, capsys):
    """정답 번호는 맞는데 ③과 ④의 까닭만 바뀐 해설은 번호로 잡을 수 없다 (문제 17, 9차 1번째)."""
    write(tmp_path, exam())
    table = {"type": "table", "header": ["문항", "정답"], "rows": [["1", "④"]]}
    hand = [table, {"type": "heading", "text": "1번 정답 ④"}, {"type": "paragraph", "text": "① 물에서 했다."}]
    source = write(tmp_path, {"blocks": hand}, "정답.json")
    assert make_hwpx.main([source, str(tmp_path / "정답.hwpx")]) == 1 and "exam_explain" in capsys.readouterr().out
    source = write(tmp_path, {"blocks": [table, {"type": "exam_explain", "exam": "지시.json"}]}, "정답.json")
    assert make_hwpx.main([source, str(tmp_path / "정답.hwpx")]) == 0


def test_items_with_the_same_answer_are_noted():
    long = {**ITEM, "choices": ["물", "흙", "불", "쇠", "빛을 받은 잎에서 녹말이 만들어진다"], "answer": 5}
    named = [(f"문항 {number}", long) for number in (1, 2, 3, 4, 5)]
    notes = " ".join(choice_order_notes(named))
    assert "분포가 고르지 않음(①0 ②0 ③0 ④0 ⑤5)" in notes and "문항 1, 문항 2, 문항 3, 문항 4, 문항 5: 정답 선지가 가장 깁니다" in notes
    even = [(f"문항 {number}", {**ITEM, "choices": ["가나", "다라", "마바", "사아", "자차"], "answer": number}) for number in (1, 2, 3)]
    assert choice_order_notes(even) == []


def test_info_rows_must_cover_every_choice_item(tmp_path, capsys):
    """번호가 어긋난 줄의 정답 칸이 조용히 비는 것을 막는다."""
    rows = [["가", *INFO["rows"][0][1:]], INFO["rows"][1]]
    assert make_exam.main([write(tmp_path, exam(info={**INFO, "rows": rows})), str(tmp_path / "가")]) == 1
    assert "선택형 1번 줄이 없음" in capsys.readouterr().out


def test_short_answer_table_in_key_is_left_alone(tmp_path):
    table = {"type": "table", "header": ["문항", "정답"], "rows": [["1", "엽록체"]]}
    assert make_exam.main([write(tmp_path, exam(key=[*KEY, table])), str(tmp_path / "가")]) == 0
    assert "엽록체" in words(tmp_path / "가" / make_exam.KEY)


# ---------------------------------------------------------------- 코드 검토에서 재현된 문제 (2026-12-15)

def test_failure_while_writing_leaves_nothing(tmp_path, monkeypatch, capsys):
    """둘째 파일에서 멈추면 정답이 표시된 원안지만 남던 일."""
    real, calls = open, []

    def failing(path, mode="r", *rest, **options):
        calls.append(path) if mode == "xb" else None
        if len(calls) == 3:
            raise PermissionError(13, "잠김", str(path))
        return real(path, mode, *rest, **options)

    monkeypatch.setattr(make_exam, "open", failing, raising=False)
    assert make_exam.main([write(tmp_path, exam()), str(tmp_path / "가" / "나")]) == 1
    assert calls[-1].name == make_exam.TEACHER and "하나도 만들지 않았습니다" in capsys.readouterr().out
    assert [path.name for path in tmp_path.iterdir()] == ["지시.json"]


def test_folder_is_made_with_its_parents_and_check_sees_changed_files(tmp_path, capsys):
    source, out = write(tmp_path, exam()), tmp_path / "가" / "나"
    assert make_exam.main([source, str(out)]) == 0
    (out / make_exam.STUDENT).write_bytes(b"changed")
    assert make_exam.main([source, str(out), "--check"]) == 1 and "덮어쓰지 않음" in capsys.readouterr().out


def test_info_keeps_the_written_row_numbered_one(tmp_path):
    rows = [INFO["rows"][0], ["1", *INFO["rows"][1][1:]]]
    assert make_exam.main([write(tmp_path, exam(info={**INFO, "rows": rows})), str(tmp_path / "가")]) == 0
    text = words(tmp_path / "가" / make_exam.INFO)
    assert "별첨" in text and text.count("④") == 1


@pytest.mark.parametrize("names, code", [(("문항 번호", "정답"), 0), (("번호", "답"), 0), (("순서", "맞는 것"), 1)])
def test_info_header_names(tmp_path, names, code):
    """머리가 "문항 번호"면 손으로 적은 옛 번호가 그대로 나오던 일."""
    rows = [[*INFO["rows"][0][:-1], "②"], INFO["rows"][1]]
    header = [names[0], *INFO["header"][1:-1], names[1]]
    assert make_exam.main([write(tmp_path, exam(info={"header": header, "rows": rows})), str(tmp_path / "가")]) == code
    if code == 0:
        text = words(tmp_path / "가" / make_exam.INFO)
        assert "④" in text and "②" not in text


@pytest.mark.parametrize("title", ["선택형 1번 정답 ②", "문항 1 정답 ②", "[1번] 정답: ②", "1번 (②)", "1번 해설"])
@pytest.mark.parametrize("kind", ["heading", "paragraph"])
def test_hand_written_titles_are_seen(tmp_path, capsys, title, kind):
    key = [{"type": kind, "text": title}, {"type": "paragraph", "text": "① 줄지 않았다. ② 4와 5가 같다."}, *KEY]
    assert make_exam.main([write(tmp_path, exam(key=key)), str(tmp_path / "가")]) == 1
    assert "선택형 1번의 해설이 있음" in capsys.readouterr().out


def test_explanation_table_is_seen(tmp_path):
    key = [{"type": "table", "header": ["문항", "해설"], "rows": [["1", "① 줄지 않았다."]]}, *KEY]
    assert make_exam.main([write(tmp_path, exam(key=key)), str(tmp_path / "가")]) == 1


@pytest.mark.parametrize("key", [
    [{"type": "heading", "text": "1. 서답형 채점 기준"}, {"type": "paragraph", "text": "정답: ① 이산화 탄소 ② 산소"}],
    [{"type": "heading", "level": 2, "text": "서답형 채점 기준"}, {"type": "heading", "level": 3, "text": "1번"}, {"type": "paragraph", "text": "① 물 ② 산소"}],
    [{"type": "heading", "text": "서답형 정답"}, {"type": "table", "header": ["문항", "정답", "배점"], "rows": [["1", "① 이산화 탄소 ② 산소", "40"]]}]])
def test_blanks_of_written_items_are_not_choices(tmp_path, key):
    assert make_exam.main([write(tmp_path, exam(key=key)), str(tmp_path / "가")]) == 0


def test_written_only_exam_can_have_an_info_table(tmp_path):
    spec = exam(items=[{**WRITTEN, "points": 100}], info={**INFO, "rows": INFO["rows"][1:]})
    assert make_exam.main([write(tmp_path, spec), str(tmp_path / "가")]) == 0


def test_written_before_choice_says_how_to_fix(tmp_path, capsys):
    assert make_exam.main([write(tmp_path, exam(items=[WRITTEN, ITEM])), str(tmp_path / "가")]) == 1
    assert "선택형을 모두 적은 뒤 서답형" in capsys.readouterr().out


@pytest.mark.parametrize("head, title", [({"exam": "1학기말고사"}, "1학기 기말고사"), ({"exam": "2학기 중간고사"}, "2학기 중간고사"),
                                         ({"exam": "2026학년도 ○학기 중간고사"}, "○학기 중간고사"), ({"exam": "학기말 시험"}, "○학기 학기말 시험")])
def test_term_written_in_the_exam_name_is_used(tmp_path, head, title):
    assert make_exam.main([write(tmp_path, exam(head={**HEAD, **head})), str(tmp_path / "가")]) == 0
    assert f"2026학년도 {title}" in words(tmp_path / "가" / make_exam.STUDENT)


@pytest.mark.parametrize("head, message", [({}, "school, exam, grade, subject"), ({**HEAD, "school": ""}, "빠진 값: school"),
                                           ({**HEAD, "term": 2, "exam": "1학기 중간고사"}, "하나로 맞춰")])
def test_head_must_have_the_basic_values(tmp_path, capsys, head, message):
    assert make_exam.main([write(tmp_path, exam(head=head)), str(tmp_path / "가")]) == 1
    assert message in capsys.readouterr().out


def test_another_exam_in_the_folder_does_not_block_a_key(tmp_path):
    """가형 지시가 옆에 있을 뿐인 나형의 해설."""
    write(tmp_path, exam(), "가형.json")
    blocks = [{"type": "heading", "text": "1번 정답 ①"}, {"type": "paragraph", "text": "② 산소이다."}]
    assert make_hwpx.main([write(tmp_path, {"blocks": blocks}, "나형_정답.json"), str(tmp_path / "나형.hwpx")]) == 0


def test_hand_explanation_beside_an_exam_block_is_refused(tmp_path, capsys):
    write(tmp_path, exam())
    blocks = [{"type": "exam_table", "exam": "지시.json"}, {"type": "heading", "text": "1번 해설"}, {"type": "paragraph", "text": "① 물에서 했다."}]
    assert make_hwpx.main([write(tmp_path, {"blocks": blocks}, "정답.json"), str(tmp_path / "정답.hwpx")]) == 1
    assert "exam_explain" in capsys.readouterr().out
