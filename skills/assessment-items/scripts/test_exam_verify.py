"""정답을 해설과 따로 계산해 견주는 검산 (make_exam.py --verify, 2026-12-27)."""
import json
import os
import subprocess
import sys
import zipfile
from fractions import Fraction
from pathlib import Path

import pytest

import make_exam  # 먼저 불러야 저장소에서 shared/scripts를 찾는다
import exam_verify
from fill_exam_spec import _validate
from fill_hwpx import FillError
from test_make_exam import ITEM, KEY, exam, write

EXAMPLE = Path(__file__).resolve().parents[1] / "references" / "verify_example.py"
HEADER = "import sys\nfrom exam_verify import check, graph_values, num, table_values\n"
PASS = HEADER + "def q1(item):\n    limit = num(item['facts']['한계'])\n    return [False, limit == 4, False, False, False]\nsys.exit(check({1: q1}))\n"
FACTS = {"한계": 4, "비밀 표시": "문제지에찍히면안되는글"}


def spec_with(**change):
    return exam(items=[{**ITEM, "points": 100, "facts": FACTS, **change}], key=None)


def make(tmp_path, checker, spec=None, *more, name="검산.py"):
    source = write(tmp_path, spec or spec_with())
    if checker is not None:
        (tmp_path / name).write_text(checker, encoding="utf-8")
    out = tmp_path / "결과"
    given = ["--verify", str(tmp_path / name)] if checker is not None else []
    return make_exam.main([source, str(out), *given, *more]), out


# ---------------------------------------------------------------- 파일을 만들지 말지

def test_files_are_made_when_the_check_passes(tmp_path, capsys):
    code, out = make(tmp_path, PASS)
    said = capsys.readouterr().out
    assert code == 0, said
    assert (out / make_exam.TEACHER).exists() and "1번 맞음" in said


@pytest.mark.parametrize("body, told", [
    ("import sys\nprint('까닭: 값이 다름')\nsys.exit(1)", "까닭: 값이 다름"),
    ("print('여기까지')\nraise RuntimeError('터짐')", "터짐"),
    ("print(1", "SyntaxError"),
    ("pass", "견준 결과가 없"),
    ("print('괜찮음')", "견준 결과가 없"),
    (PASS.replace("== 4", "== 5").replace("sys.exit(check({1: q1}))", "check({1: q1})"), "1번 틀림"),
    (PASS.replace("== 4", "== 5").replace("sys.exit(check({1: q1}))", "check({1: q1})\nprint('가' * 300000)"), "통과하지 못했"),
    ("import sys\nprint('가' * 300000)\nprint('끝의 까닭')\nsys.exit(1)", "끝의 까닭"),
    (PASS.replace("== 4", "== 5"), "1번 틀림"),
])
def test_nothing_is_left_when_the_check_fails(tmp_path, capsys, body, told):
    code, out = make(tmp_path, body)
    said = capsys.readouterr().out
    assert code == 1 and told in said and "파일을 하나도 만들지 않았습니다" in said
    assert not out.exists() and sorted(one.name for one in tmp_path.iterdir()) == ["검산.py", "지시.json"]


def test_a_failed_check_keeps_the_files_made_before(tmp_path):
    assert make(tmp_path, PASS)[0] == 0
    before = {one.name: one.read_bytes() for one in (tmp_path / "결과").iterdir()}
    assert make(tmp_path, "raise SystemExit(3)")[0] == 1
    assert {one.name: one.read_bytes() for one in (tmp_path / "결과").iterdir()} == before


def test_the_preview_also_runs_the_check(tmp_path, capsys):
    assert make(tmp_path, PASS, None, "--check")[0] == 0
    assert "1번 맞음" in capsys.readouterr().out
    assert make(tmp_path, PASS.replace("== 4", "== 5"), None, "--check")[0] == 1


@pytest.mark.parametrize("where, told", [("없음.py", "없습니다"), ("../밖.py", "같은 폴더"), ("검산.txt", ".py"), ("폴더.py", "없습니다")])
def test_other_paths_are_refused_without_running(tmp_path, capsys, where, told):
    folder = tmp_path / "안"
    folder.mkdir()
    (folder / "폴더.py").mkdir()
    for path in (tmp_path / "밖.py", folder / "검산.txt"):
        path.write_text("open('돌았음', 'w')", encoding="utf-8")
    assert make_exam.main([write(folder, spec_with()), str(folder / "결과"), "--verify", str(folder / where)]) == 1
    assert told in capsys.readouterr().out
    assert not (folder / "결과").exists() and not list(tmp_path.rglob("돌았음"))


def test_a_link_to_the_outside_is_refused(tmp_path, capsys):
    folder = tmp_path / "안"
    folder.mkdir()
    (tmp_path / "밖.py").write_text(PASS, encoding="utf-8")
    try:
        os.symlink(tmp_path / "밖.py", folder / "검산.py")
    except OSError:
        pytest.skip("이 컴퓨터에서는 링크를 만들 수 없음")
    assert make_exam.main([write(folder, spec_with()), str(folder / "결과"), "--verify", str(folder / "검산.py")]) == 1
    assert "같은 폴더" in capsys.readouterr().out


def test_a_checker_in_a_folder_below_is_allowed(tmp_path):
    (tmp_path / "검산").mkdir()
    assert make(tmp_path, PASS, name="검산/일회.py")[0] == 0


@pytest.mark.parametrize("body", [
    "import time\nprint('시작', flush=True)\ntime.sleep(60)",
    "import subprocess, sys\nprint('시작', flush=True)\nsubprocess.run([sys.executable, '-c', 'import time; time.sleep(60)'])",
])
def test_a_check_that_does_not_end_is_stopped(tmp_path, capsys, monkeypatch, body):
    monkeypatch.setattr(exam_verify, "TIME_LIMIT", 2)
    code, out = make(tmp_path, body)
    said = capsys.readouterr().out
    assert code == 1 and "2초" in said and "시작" in said and not out.exists()


def test_too_much_output_is_stopped(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(exam_verify, "MAX_WRITTEN", 1_000_000)
    code, out = make(tmp_path, "while True:\n    print('가' * 1000)")
    said = capsys.readouterr().out
    assert code == 1 and "너무 많" in said and len(said) < 50_000 and not out.exists()


def test_the_output_of_the_check_is_set_apart(tmp_path, capsys):
    make(tmp_path, PASS.replace("import sys", "import sys\nprint('완료: 다른 말\\x1b[31m')", 1))
    said = capsys.readouterr().out
    assert "  | 완료: 다른 말" in said and "\x1b" not in said


def test_a_file_saved_by_the_teacher_during_the_check_is_kept(tmp_path, capsys):
    assert make(tmp_path, PASS)[0] == 0
    student = tmp_path / "결과" / make_exam.STUDENT
    code, _ = make(tmp_path, PASS.replace("import sys", f"import sys\nopen({str(student)!r}, 'wb').write(b'saved')", 1))
    assert code == 1 and student.read_bytes() == b"saved"


@pytest.mark.parametrize("body", [
    "import sys\nopen(sys.argv[1], 'a', encoding='utf-8').write(' ')\nprint('끝')", "import os, sys\nos.remove(sys.argv[1])\nprint('끝')"])
def test_a_check_that_changes_the_order_file_is_refused(tmp_path, capsys, body):
    code, out = make(tmp_path, body)
    assert code == 1 and "지시 파일" in capsys.readouterr().out and not out.exists()


def test_the_check_runs_apart_from_the_secrets_and_modules_around_it(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("MY_SECRET_TOKEN", "숨긴값")
    (tmp_path / "json.py").write_text("raise RuntimeError('옆 파일을 읽음')", encoding="utf-8")
    code, _ = make(tmp_path, PASS.replace("import sys", "import json, os, sys\nprint('비밀', os.environ.get('MY_SECRET_TOKEN'))", 1))
    said = capsys.readouterr().out
    assert code == 0 and "비밀 None" in said
    assert not list(tmp_path.rglob("__pycache__"))


def test_usage_is_shown_when_the_path_is_missing(tmp_path, capsys):
    assert make_exam.main([write(tmp_path, spec_with()), str(tmp_path / "결과"), "--verify"]) == 2
    assert "--verify" in capsys.readouterr().out


# ---------------------------------------------------------------- facts 칸

def everything(path):
    with zipfile.ZipFile(path) as archive:
        return {name: make_exam.METADATA.sub(b"", archive.read(name)) for name in archive.namelist()}          # 만든 때는 초마다 다르다


def test_facts_are_not_printed_and_only_told_about(tmp_path, capsys):
    (tmp_path / "가").mkdir()
    (tmp_path / "나").mkdir()
    code, out = make(tmp_path / "가", None)
    said = capsys.readouterr().out
    assert code == 0 and "1번에 facts가" in said and "--verify" in said
    plain = exam(items=[{**ITEM, "points": 100}], key=None)
    assert make(tmp_path / "나", None, plain)[0] == 0
    assert "facts가" not in capsys.readouterr().out
    for path in out.iterdir():
        inside = everything(path)
        assert inside == everything(tmp_path / "나" / "결과" / path.name)
        assert not any("문제지에찍히면안되는글".encode() in one for one in inside.values())


def test_facts_do_not_change_the_marks_of_old_judgements(tmp_path):
    two = [{**ITEM, "points": 50}, {**ITEM, "points": 50, "stem": "빛에 대한 설명으로 옳은 것은?"}]
    told = [make_exam._pairs_of(exam(items=items, key=None)) for items in (two, [{**two[0], "facts": FACTS}, two[1]])]
    assert told[0] and told[0] == told[1]


@pytest.mark.parametrize("facts, told", [([1], "facts"), ({}, "facts"), ("4", "facts"), ({"graph": {}}, "다시 적지"), ({"table": {}}, "다시 적지")])
def test_wrong_facts_are_refused(facts, told):
    with pytest.raises(FillError, match=told):
        _validate(spec_with(facts=facts))


# ---------------------------------------------------------------- 견주기

BOGI = {"type": "combo_table", "stem": "옳은 것만을 <보기>에서 있는 대로 고른 것은?", "points": 100, "bogi": ["가", "나", "다"], "answer": 3,
        "choices": ["ㄱ", "ㄴ", "ㄱ, ㄷ", "ㄴ, ㄷ", "ㄱ, ㄴ, ㄷ"], "verdicts": {"ㄱ": "맞음: 가", "ㄴ": "틀림: 나", "ㄷ": "맞음: 다"}}


def compare(tmp_path, capsys, items, models, concepts=None):
    path = tmp_path / "지시.json"
    path.write_text(json.dumps({"items": items}, ensure_ascii=False), encoding="utf-8")
    code = exam_verify.check(models, concepts or {}, path)
    return code, capsys.readouterr().out


def test_statements_are_compared_with_verdicts_and_answer(tmp_path, capsys):
    code, said = compare(tmp_path, capsys, [BOGI], {1: lambda item: {"ㄱ": True, "ㄴ": False, "ㄷ": True}})
    assert code == 0 and "1번 맞음" in said
    code, said = compare(tmp_path, capsys, [BOGI], {1: lambda item: {"ㄱ": True, "ㄴ": True, "ㄷ": True}})
    assert code == 1 and "ㄴ" in said and "1번 틀림" in said
    wrong = {**BOGI, "answer": 1}
    code, said = compare(tmp_path, capsys, [wrong], {1: lambda item: {"ㄱ": True, "ㄴ": False, "ㄷ": True}})
    assert code == 1 and "answer" in said


TRUTH = {1: lambda item: {"ㄱ": True, "ㄴ": False, "ㄷ": True}}


@pytest.mark.parametrize("stem, right, opposite", [
    ("옳지 않은 것만을 <보기>에서 있는 대로 고른 것은?", 2, 3),
    ("<보기>에서 틀린 것을 모두 고른 것은?", 2, 3),
    ("적절하지 않은 것만을 고른 것은?", 2, 3),
    ("잘못 놓은 전류계를 고친 회로에 대한 설명으로 옳은 것만을 고른 것은?", 3, 2),
    ("해당하는 것만을 고른 것은?", 3, 2),
    ("물에 녹는 물질인 것만을 고른 것은?", 3, 2),
    ("옳지 않은 것만을 <보기>에서 있는 대로 바르게 고른 것은?", 2, 3),
    ("틀린 것을 모두 옳게 고른 것은?", 2, 3),
    ("적절하지 못한 것만을 알맞게 묶은 것은?", 2, 3),
    ("사실이 아닌 것만을 고른 것은?", 2, 3),
    ("거짓인 것만을 고른 것은?", 2, 3),
    ("옳다고 볼 수 없는 것만을 고른 것은?", 2, 3),
    ("옳은 것이 아닌 것만을 고른 것은?", 2, 3),
    ("옳은 것만을 고른 것은? (단, 눈금을 잘못 읽은 경우는 없다.)", 3, 2),
    ("실험 결과를 잘못 해석한 학생에게 해 줄 말로 적절한 것만을 고른 것은?", 3, 2),
])
@pytest.mark.parametrize("told", [True, False])
def test_only_the_asked_side_is_the_answer(tmp_path, capsys, stem, right, opposite, told):
    item = {**BOGI, "stem": stem} if told else {key: one for key, one in {**BOGI, "stem": stem}.items() if key != "verdicts"}
    assert compare(tmp_path, capsys, [{**item, "answer": right}], TRUTH)[0] == 0
    assert compare(tmp_path, capsys, [{**item, "answer": opposite}], TRUTH)[0] == 1


def test_an_unclear_side_is_not_guessed(tmp_path, capsys):
    item = {**BOGI, "stem": "이 설명에 해당하지 않는 것만을 고른 것은?"}
    for answer in (2, 3):
        code, said = compare(tmp_path, capsys, [{**item, "answer": answer}], TRUTH)
        assert code == 1 and "묻는 쪽" in said
    only = {**item, "choices": ["ㄱ", "ㄴ", "ㄷ", "ㄴ, ㄷ", "ㄱ, ㄴ, ㄷ"], "answer": 2}
    # 한쪽 선지만 있어도 받지 않는다. 바른 선지를 빠뜨린 문항일 수 있다 (Codex 검토, 2026-12-30)
    assert compare(tmp_path, capsys, [only], TRUTH)[0] == 1
    assert compare(tmp_path, capsys, [{**only, "asks": "틀림"}], TRUTH)[0] == 0
    assert compare(tmp_path, capsys, [{**only, "asks": "맞음"}], TRUTH)[0] == 1


@pytest.mark.parametrize("text", ["4의 역수", "5의 배수", "4의", "지하 5층", "3 g 감소", "5 kg 줄어듦", "손실 5원", "4 m의 절반", "4 m의 두 배", "3분의 일"])
def test_words_that_change_the_number_are_not_read_as_the_number(text):
    with pytest.raises(ValueError, match="수 하나로"):
        exam_verify.num(text)


@pytest.mark.parametrize("text, value", [("감소량 3 g", 3), ("3개의", 3), ("시속 30 km의", 30), ("의자 4개", 4), ("지하수 5 L", 5), ("손실률 5%", 5), ("3개의 사과", 3)])
def test_numbers_with_a_plain_ending_are_still_read(text, value):
    assert exam_verify.num(text) == value


@pytest.mark.parametrize("told", [True, False])
@pytest.mark.parametrize("choices", [["A, B, C", "A, C, B", "B, A, C", "B, C, A", "C, B, A"], ["(가)", "(나)", "(다)", "(가), (나)", "(나), (다)"]])
def test_choices_that_are_judged_whole_take_a_list(tmp_path, capsys, told, choices):
    """차례나 구간을 고르는 선지는 이름마다 맞고 틀림이 없다."""
    item = {**ITEM, "stem": "빠른 것부터 차례대로 나열한 것은?", "choices": choices}
    if not told:
        if choices[0] == "(가)":
            pytest.skip("verdicts가 없으면 묶어 고르는 문항과 가를 수 없음")
        del item["verdicts"]
    assert compare(tmp_path, capsys, [item], {1: lambda item: [False, True, False, False, False]})[0] == 0
    assert compare(tmp_path, capsys, [item], {1: lambda item: [True, False, False, False, False]})[0] == 1


PEOPLE = {**{key: one for key, one in BOGI.items() if key != "bogi"}, "choices": ["갑", "을", "갑, 을", "을, 병", "갑, 병"], "answer": 3,
          "verdicts": {"갑": "맞음: 가", "을": "맞음: 나", "병": "틀림: 다"}}


@pytest.mark.parametrize("told", [True, False])
def test_people_are_told_by_name_only(tmp_path, capsys, told):
    item = PEOPLE if told else {key: one for key, one in PEOPLE.items() if key != "verdicts"}
    assert compare(tmp_path, capsys, [item], {1: lambda item: {"갑": True, "을": True, "병": False}})[0] == 0
    code, said = compare(tmp_path, capsys, [item], {1: lambda item: [True, False, True]})
    assert code == 1 and "이름" in said


def test_a_statement_missing_from_the_choices_still_counts(tmp_path, capsys):
    item = {**{key: one for key, one in BOGI.items() if key != "bogi"}, "verdicts": {**BOGI["verdicts"], "ㄹ": "틀림: 라"}}
    truth = {"ㄱ": True, "ㄴ": False, "ㄷ": True}
    assert compare(tmp_path, capsys, [item], {1: lambda item: {**truth, "ㄹ": False}})[0] == 0
    assert compare(tmp_path, capsys, [item], {1: lambda item: {**truth, "ㄹ": True}})[0] == 1
    assert compare(tmp_path, capsys, [item], {1: lambda item: truth})[0] == 1


def test_grid_and_four_choice_items_are_compared(tmp_path, capsys):
    grid = {"type": "grid_table", "stem": "옳은 것은?", "head": ["", "가", "나"], "rows": [["①", "1", "2"], ["②", "2", "1"], ["③", "3", "1"], ["④", "4", "1"]], "answer": 2}
    four = {**ITEM, "choices": ITEM["choices"][:4], "verdicts": ITEM["verdicts"][:4]}
    for item in (grid, four):
        assert compare(tmp_path, capsys, [item], {1: lambda item: [False, True, False, False]})[0] == 0
        assert compare(tmp_path, capsys, [item], {1: lambda item: [False, False, True, False]})[0] == 1


def test_the_result_shows_the_choice_itself(tmp_path, capsys):
    """도구가 선지를 옮기면 시험지의 번호가 지시 파일과 다르다."""
    said = compare(tmp_path, capsys, [ITEM], {1: lambda item: [False, True, False, False, False]})[1]
    assert ITEM["choices"][1] in said and "지시 파일" in said


def test_a_negative_stem_uses_the_same_truth_values(tmp_path, capsys):
    item = {**BOGI, "stem": "옳지 않은 것만을 <보기>에서 있는 대로 고른 것은?", "answer": 2}
    assert compare(tmp_path, capsys, [item], {1: lambda item: {"ㄱ": True, "ㄴ": False, "ㄷ": True}})[0] == 0


def test_a_concept_is_shown_apart_from_the_calculated(tmp_path, capsys):
    code, said = compare(tmp_path, capsys, [BOGI], {1: lambda item: {"ㄱ": True, "ㄴ": False}}, {1: {"ㄷ": (True, "정의이다")}})
    line = next(one for one in said.splitlines() if "ㄷ" in one)
    assert code == 0 and "개념 판정(계산 아님)" in line and "정의이다" in line


@pytest.mark.parametrize("models, concepts, told", [
    ({}, {}, "검산 함수"),
    ({1: lambda item: {"ㄱ": True, "ㄴ": False}}, {}, "ㄷ"),
    ({1: lambda item: {"ㄱ": True, "ㄴ": False, "ㄷ": True, "ㄹ": True}}, {}, "ㄹ"),
    ({1: lambda item: {"ㄱ": True, "ㄴ": False, "ㄷ": 1}}, {}, "True나 False"),
    ({1: lambda item: {}}, {1: {"ㄱ": (True, "가"), "ㄴ": (False, "나"), "ㄷ": (True, "다")}}, "계산한 것이 없"),
    ({1: lambda item: {"ㄱ": True, "ㄴ": False, "ㄷ": True}}, {1: {"ㄷ": (True, "다")}}, "두 번"),
    ({1: lambda item: {"ㄱ": True, "ㄴ": False}}, {1: {"ㄷ": (True, " ")}}, "까닭"),
    ({1: lambda item: {"ㄱ": True, "ㄴ": False}}, {1: {"ㄷ": True}}, "까닭"),
    ({2: lambda item: {}}, {}, "2번"),
    ({1: lambda item: {"ㄱ": True, "ㄴ": False, "ㄷ": True}}, {4: {"ㄷ": (True, "다")}}, "4번"),
    ({1: lambda item: item["answer"]}, {}, "answer"),
    ({1: lambda item: item["verdicts"]}, {}, "verdicts"),
    ({1: lambda item: 1 / 0}, {}, "ZeroDivisionError"),
    ({1: lambda item: None}, {}, "1번 틀림"),
    ({1: lambda item: item["facts없음"]}, {}, "이름이 없"),
    ({"1": lambda item: {}}, {}, "따옴표 없는"),
])
def test_what_is_not_a_real_check_fails(tmp_path, capsys, models, concepts, told):
    code, said = compare(tmp_path, capsys, [BOGI], models, concepts)
    assert code == 1 and told in said


def test_an_item_with_facts_needs_a_check(tmp_path, capsys):
    good = {1: lambda item: {"ㄱ": True, "ㄴ": False, "ㄷ": True}}
    code, said = compare(tmp_path, capsys, [BOGI, {**ITEM, "facts": FACTS}], good)
    assert code == 1 and "2번" in said
    code, said = compare(tmp_path, capsys, [BOGI, ITEM], good)
    assert code == 0 and "검산하지 않은 문항: 2번" in said


@pytest.mark.parametrize("found, told", [([False, True, True, False, False], "2개"), ([False] * 5, "0개"), ([False, True], "개수"), ([True, False, False, False, False], "1번")])
def test_choices_need_exactly_the_marked_answer(tmp_path, capsys, found, told):
    code, said = compare(tmp_path, capsys, [ITEM], {1: lambda item: found})
    assert code == 1 and told in said


def test_choices_can_leave_some_to_concepts(tmp_path, capsys):
    code, said = compare(tmp_path, capsys, [ITEM], {1: lambda item: [False, True, None, False, False]}, {1: {3: (False, "기포는 산소")}})
    assert code == 0 and "③" in said and "계산 아님" in said


def test_passages_are_not_counted(tmp_path, capsys):
    passage = {"type": "passage", "count": 1, "lead": "읽고 답하시오.", "paragraphs": ["글"]}
    assert compare(tmp_path, capsys, [passage, ITEM], {1: lambda item: [False, True, False, False, False]})[0] == 0


# ---------------------------------------------------------------- 자료 읽기

@pytest.mark.parametrize("text, value", [
    ("1,200원", 1200), ("-0.5", Fraction(-1, 2)), ("−3 ℃", -3), ("{{2/3}}", Fraction(2, 3)), ("{{1 7/12}}", Fraction(19, 12)), ("시속 30 km", 30),
    ("5 m²", 5), (0.1, Fraction(1, 10)), (7, 7), (1e-07, Fraction(1, 10 ** 7)), ("-{{2/3}}", Fraction(-2, 3)), ("\u2013 5", -5), ("\uff0d5", -5), ("약 -3", -3),
    ("1,234,567.5", Fraction(2469135, 2)), ("-1 1/2", Fraction(-3, 2)), ("12 km/h", 12), ("20 Ω", 20), ("25 °C", 25), ("5배이다.", 5), ("0.1 A", Fraction(1, 10)), ("50%", 50), ("550 nm", 550), ("3 μm", 3), ("2 kΩ", 2), ("760 mmHg", 760), ("5 ppm", 5), ("5 eV", 5), ("3 cc", 3), ("5 mg/dL", 5), ("25%p", 25), ("+5", 5),
    ("5 ㎝", 5), ("4.2 J/(kg·℃)", Fraction(21, 5)), ("9.8 m/s²", Fraction(49, 5)), ("7 g/cm³", 7), ("5 제곱미터", 5),
    ("약 {{3 over 4}}배", Fraction(3, 4)),
])
def test_numbers_are_read_exactly(text, value):
    assert exam_verify.num(text) == value


@pytest.mark.parametrize("text", ["없음", "3과 5", "{{sqrt 2}}", "2√3", "20π", "1.5×10³", "2^3", "10³", "10⁵ Pa", "2⁻¹", "5만 명", "3천 원", "1.2억", "3½", "x-3", "영하 5 ℃", "기원전 300년", "1,2", "(1,2)", "3,45", "2x", "2a", "|−3|", "∛8",
                                  "5!", "sin 30°", "log 2", "3 이상", "5 m 이상", "5배 이상", "5명 미만", "루트 2", "3의 제곱", "10의 세제곱", "빼기 5", "절댓값 -3", "1 000", "3-5", "1:2", "H2O 3 g", "{{2x}}", "{{pi over 2}}", "2^{3}", None, True, float("nan"), "{{1/0}}"])
def test_what_is_not_one_number_is_refused(text):
    with pytest.raises(ValueError):
        exam_verify.num(text)


def test_a_long_text_is_refused_quickly():
    with pytest.raises(ValueError):
        exam_verify.num("3" + "가 나다" * 5000 + "!")
    with pytest.raises(ValueError):
        exam_verify.num("가" + " " * 100_000 + "x")


def test_graph_and_table_values_are_read_from_the_paper():
    bars = {"kind": "막대", "x": {"name": "해", "items": [2015, "2025"]}, "y": {"name": "수", "unit": "명"}, "series": [{"name": "가", "values": [0.1, 3]}]}
    assert exam_verify.graph_values(bars) == {"가": {"2015": Fraction(1, 10), "2025": 3}}
    dots = {"kind": "산점도", "x": {"name": "a", "unit": ""}, "y": {"name": "b", "unit": ""}, "series": [{"points": [[1, 2.5]]}]}
    assert exam_verify.graph_values(dots) == {"": [(1, Fraction(5, 2))]}
    table = {"head": ["구분", "**2 V**"], "rows": [["A", "0.1"], ["B", 0.2]]}
    assert exam_verify.table_values(table) == {"A": {"2 V": "0.1"}, "B": {"2 V": "0.2"}}
    for text in ("{{sqrt 2}}", "{{2x}}", "{{log 2}}", "{{pi over 2}}", "{{sin 30}}"):
        with pytest.raises(ValueError):
            exam_verify.num(exam_verify.table_values({"head": ["구분", "값"], "rows": [["A", text]]})["A"]["값"])
    assert exam_verify.num(exam_verify.table_values({"head": ["구분", "값"], "rows": [["A", "**{{1/2}}**"]]})["A"]["값"]) == Fraction(1, 2)
    with pytest.raises(ValueError, match="두 번"):
        exam_verify.table_values({"head": ["구분", "값"], "rows": [["A", "1"], ["A", "2"]]})


# ---------------------------------------------------------------- 본보기

def example_items():
    names = {"__name__": "example"}
    exec(compile(EXAMPLE.read_text(encoding="utf-8"), str(EXAMPLE), "exec"), names)
    return names["ITEMS"]


def test_the_example_passes_and_makes_files(tmp_path, capsys):
    code, out = make(tmp_path, EXAMPLE.read_text(encoding="utf-8"), exam(items=example_items(), key=None))
    said = capsys.readouterr().out
    assert code == 0, said
    assert "1번 맞음" in said and "3번 맞음" in said and "개념 판정(계산 아님)" in said and out.exists()


@pytest.mark.parametrize("at", [0, 1, 2])
def test_the_example_catches_a_wrong_answer(tmp_path, at):
    items = example_items()
    for wrong in range(1, 6):
        changed = [{**item, "answer": wrong} if number == at else item for number, item in enumerate(items)]
        source = write(tmp_path, exam(items=changed, key=None))
        if wrong == items[at]["answer"]:
            continue
        env = {**os.environ, "PYTHONPATH": str(EXAMPLE.parents[1] / "scripts"), "PYTHONUTF8": "1"}
        assert subprocess.run([sys.executable, str(EXAMPLE), source], env=env, capture_output=True).returncode == 1


@pytest.mark.parametrize("at, change", [
    (0, lambda item: item["table"]["rows"][0].__setitem__(1, "0.4")),
    (1, lambda item: item["graph"]["series"][1]["values"].__setitem__(1, 30)),
    (2, lambda item: item["facts"].__setitem__("공차", 6)),
    (2, lambda item: item.__setitem__("stem", item["stem"].replace("공차가 4", "공차가 5"))),
])
def test_the_example_catches_changed_material(tmp_path, capsys, at, change):
    items = json.loads(json.dumps(example_items()))
    change(items[at])
    code, _ = make(tmp_path, EXAMPLE.read_text(encoding="utf-8"), exam(items=items, key=None))
    assert code == 1 and f"{at + 1}번 틀림" in capsys.readouterr().out


@pytest.mark.parametrize("text", ["6 나누기 둘", "5에서 하나를 뺀 값", "3 곱하기 셋", "2 더하기 하나", "7과 둘"])
def test_sums_in_words_are_not_read_as_the_first_number(text):
    with pytest.raises(ValueError):
        exam_verify.num(text)


@pytest.mark.parametrize("text, value", [("사과 6개", 6), ("30명이 참여", 30), ("열량 20 kcal", 20)])
def test_plain_amounts_are_still_read(text, value):
    assert exam_verify.num(text) == value
