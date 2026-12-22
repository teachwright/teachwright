"""r51 (main 지시 2026-12-20, 처리표 바130~바135): r50 AI 평가에서 나온 문제를 도구가 막거나 채우게 한다.

- 바130: 요청에서 교사가 말한 평가 영역 수·총점(바129 항목 규칙으로 읽은 값)과 만든 채점기준표의 값이 다르면 막는다.
- 바131: 학습지 --said-note "유형: …"를 받았으면 완성본의 유형과 분량에 교사가 말한 유형을 채운다(목록 밖 유형도). 기본값 "개념 정리"는 나오지 않는다.

r50에서는 이 파일의 시험이 실패한다. 이름과 요청은 모두 지어낸 것이다."""

import json
import re
import shlex
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import make_answer
from test_make_answer import answer, run  # noqa: F401  (run은 pytest 도구)

FORM_TOOL = Path(__file__).resolve().parents[2] / "skills" / "rubric" / "scripts" / "make_rubric_form.py"
LEVELS = [["기준을 모두 지킴", 10], ["기준을 일부 지킴", 7], ["기준을 지키지 못함", 4]]


def rubric_file(folder: Path, areas: list[list[str]], points: int = 10) -> Path:
    """기본 양식 채점기준표: areas는 영역마다 요소 이름 목록. 요소 만점은 points."""
    levels = [[text, round(score * points / 10)] for text, score in LEVELS]
    spec = {"title": "1. 주제 표현 작품 제작하기", "standards": ["[9미02-01] 주제를 탐구하여 표현을 계획할 수 있다."], "methods": ["실험·실습"],
            "areas": [{"name": f"영역{index}", "elements": [{"name": name, "levels": levels} for name in names]} for index, names in enumerate(areas, 1)], "base": []}
    (folder / "기준표.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    made = folder / "채점기준표.hwpx"
    done = subprocess.run([sys.executable, str(FORM_TOOL), str(folder / "기준표.json"), str(made)], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stdout + done.stderr
    return made


def result(run, made: Path, said: str):  # noqa: F811
    sections = {"종류": "결과", "요청": said, "기본값": "- 과제: 주제 표현 작품 제작", "본문": "**만든 파일**\n- `채점기준표.hwpx`"}
    return run("rubric", sections, "--files", made)


# ── 바130: 말한 영역 수·총점과 파일 ──

SAID_3_30 = "중1 미술 수행평가 채점기준표, 3개 영역으로 나눠서 30점 만점"


def test_r50_case_one_area_three_elements_is_blocked(run, tmp_path):  # noqa: F811
    """r50 새 요청 3 r2: "3개 영역"을 영역 1개(요소 3개)로 바꾼 파일은 막고, 고칠 말을 준다."""
    made = rubric_file(tmp_path, [["표현 계획", "조형 표현", "성찰"]])
    code, out = result(run, made, SAID_3_30)
    assert code == 1 and make_answer.BEGIN not in out, out
    assert "평가 영역 수" in out and "3개 영역" in out and "1개" in out, out


def test_three_areas_as_said_passes(run, tmp_path):  # noqa: F811
    made = rubric_file(tmp_path, [["표현 계획"], ["조형 표현"], ["성찰"]])
    code, out = result(run, made, SAID_3_30)
    assert code == 0, out


def test_total_points_different_from_said_is_blocked(run, tmp_path):  # noqa: F811
    made = rubric_file(tmp_path, [["표현 계획"], ["조형 표현"], ["성찰"]], points=20)          # 60점
    code, out = result(run, made, SAID_3_30)
    assert code == 1 and "총점" in out and "30점 만점" in out and "60점" in out, out


@pytest.mark.parametrize("said", ["중1 미술 수행평가 채점기준표, 3개 영역 정도로 나눠서", "중1 미술 수행평가 채점기준표, 작년엔 3개 영역이었는데 알아서",
                                  "중1 미술 수행평가 채점기준표, 3개 영역은 말고 알아서", "중1 미술 수행평가 채점기준표 만들어 줘"])
def test_unsure_or_unsaid_area_count_is_not_compared(run, tmp_path, said):  # noqa: F811
    """바129 항목 규칙: 대략·지난 일·부정이 함께 있거나 말하지 않았으면 견주지 않는다."""
    made = rubric_file(tmp_path, [["표현 계획", "조형 표현"]])
    code, out = result(run, made, said)
    assert "평가 영역 수" not in out, out


def test_said_elements_are_compared_with_elements(run, tmp_path):  # noqa: F811
    """"평가 요소 3개"는 요소 수와 견준다 (영역 1개에 요소 3개는 맞다)."""
    said = "중1 미술 수행평가 채점기준표, 요소는 3개"
    assert result(run, rubric_file(tmp_path, [["표현 계획", "조형 표현", "성찰"]]), said)[0] == 0
    other = tmp_path / "b"
    other.mkdir()
    code, out = result(run, rubric_file(other, [["표현 계획", "조형 표현"]]), said)
    assert code == 1 and "평가 요소" in out, out


def test_file_without_area_column_is_not_guessed(run, tmp_path):  # noqa: F811
    """평가 영역 칸을 찾을 수 없는 파일(학교 양식 등)은 짐작해서 막지 않는다."""
    from test_make_answer import hwpx
    made = hwpx(tmp_path / "채점기준표.hwpx", "수행평가 세부 계획", "과제: 주제 표현")
    code, out = result(run, made, SAID_3_30)
    assert "평가 영역 수" not in out, out


# 독립 검토(r51)에서 찾은 오탐: 바르게 만든 파일을 막지 않는다

def table_file(path: Path, rows: list[tuple[int, int, int, str]], inner: str = "") -> Path:
    """rows는 (열, 줄, 열 너비, 글). inner는 첫 요소 칸 안에 넣을 표 (hwpx처럼 subList가 칸 주소보다 앞)."""
    lines: dict[int, list[str]] = {}
    for column, row, span, text in rows:
        nested = inner if text == "요소1" else ""
        lines.setdefault(row, []).append(f'<hp:tc><hp:subList><hp:p><hp:run><hp:t>{text}</hp:t>{nested}</hp:run></hp:p></hp:subList>'
                                         f'<hp:cellAddr colAddr="{column}" rowAddr="{row}"/><hp:cellSpan colSpan="{span}" rowSpan="1"/></hp:tc>')
    body = "".join(f"<hp:tr>{''.join(cells)}</hp:tr>" for _, cells in sorted(lines.items()))
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("Contents/section0.xml", f'<hs:sec xmlns:hs="s" xmlns:hp="p"><hp:p><hp:run><hp:tbl>{body}</hp:tbl></hp:run></hp:p></hs:sec>')
    return path


HEAD = [(0, 0, 1, "평가 영역"), (1, 0, 1, "평가 요소")]
THREE_BY_TWO = HEAD + [(0, row, 1, f"영역{row}(10점)") for row in (1, 2, 3)] + [(1, row, 1, f"요소{row}") for row in (1, 2, 3)]


@pytest.mark.parametrize("said", ["중1 미술 수행평가 채점기준표, 3개 영역으로 하고 각 영역에 평가 요소 2개씩 넣어 주세요",
                                  "중1 미술 수행평가 채점기준표 3개 영역(각 영역 2개 요소), 총점 30점",
                                  "중1 미술 수행평가 채점기준표, 영역은 3개로 하고 요소는 영역마다 2개"])
def test_per_area_element_count_is_not_the_total(run, tmp_path, said):  # noqa: F811
    made = table_file(tmp_path / "채점기준표.hwpx", THREE_BY_TWO)
    code, out = result(run, made, said)
    assert code == 0, out


@pytest.mark.parametrize("rows", [
    [(0, 0, 2, "평가 영역"), (2, 0, 1, "채점 기준")] + [(column, row, 1, text) for row in (1, 2, 3) for column, text in ((0, f"영역{row}(10점)"), (1, "10"), (2, "기준"))],
    THREE_BY_TWO + [(0, 4, 1, "합계(30점)")],
    [(0, 0, 1, "평가 영역"), (1, 0, 1, "평가 요소"), (0, 1, 1, "(배점)")] + [(0, row, 1, f"영역{row}(10점)") for row in (2, 3, 4)] + [(1, row, 1, f"요소{row}") for row in (2, 3, 4)]])
def test_school_form_shapes_are_not_misread(run, tmp_path, rows):  # noqa: F811
    """머리 칸이 두 열에 걸침(읽지 않음), 같은 열의 합계 줄, 머리 둘째 줄의 "(배점)"."""
    code, out = result(run, table_file(tmp_path / "채점기준표.hwpx", rows), SAID_3_30)
    assert code == 0, out


@pytest.mark.parametrize("said", ["중1 미술 수행평가 채점기준표. 4개 영역으로. 아니다, 3개 영역으로 해 줘",
                                  "중1 미술 수행평가 두 개 만들어 줘. 발표는 4개 영역, 보고서는 3개 영역"])
def test_two_said_values_are_not_compared(run, tmp_path, said):  # noqa: F811
    code, out = result(run, table_file(tmp_path / "채점기준표.hwpx", THREE_BY_TWO[:2] + [(0, 1, 1, "영역1(30점)"), (1, 1, 1, "요소1")]), said)
    assert code == 0, out


def test_nested_table_does_not_move_cells(run, tmp_path):  # noqa: F811
    inner = '<hp:tbl><hp:tr><hp:tc><hp:cellAddr colAddr="0" rowAddr="0"/><hp:cellSpan colSpan="1" rowSpan="1"/><hp:subList><hp:p><hp:run><hp:t>메모</hp:t></hp:run></hp:p></hp:subList></hp:tc></hp:tr></hp:tbl>'
    made = table_file(tmp_path / "채점기준표.hwpx", THREE_BY_TWO, inner)
    code, out = result(run, made, "중1 미술 수행평가 채점기준표, 3개 영역, 요소는 3개, 30점 만점")
    assert code == 0, out


def test_said_elements_without_element_column_or_two_files_are_not_compared(run, tmp_path):  # noqa: F811
    areas_only = table_file(tmp_path / "채점기준표.hwpx", [(0, 0, 1, "평가 영역")] + [(0, row, 1, f"영역{row}(10점)") for row in (1, 2, 3)])
    code, out = result(run, areas_only, "중1 미술 수행평가 채점기준표, 요소는 4개, 30점 만점")
    assert code == 0, out
    other = table_file(tmp_path / "평가계획.hwpx", HEAD + [(0, 1, 1, "영역1(30점)"), (1, 1, 1, "요소1")])
    sections = {"종류": "결과", "요청": SAID_3_30, "기본값": "- 과제: 주제 표현 작품 제작", "본문": "**만든 파일**\n- `채점기준표.hwpx`\n- `평가계획.hwpx`"}
    code, out = run("rubric", sections, "--files", areas_only, other)
    assert code == 0, out


# ── 바131: 학습지 유형 ──

WORKSHEET_SAID = "고1 수학 다항식 연산 익힘 학습지, 문제는 15개 정도"
TYPE_NOTE = "유형: '익힘 학습지, 문제는 15개 정도'라고 말함"


def worksheet(run, said, *asks, notes=(TYPE_NOTE,)):  # noqa: F811
    note_options = [part for note in notes for part in ("--said-note", note)]
    return run("worksheet", None, "--said", said, "--ask", *asks, *note_options)


@pytest.mark.parametrize("second", ["2: 쪽수 (기본: 1~2쪽)", "2: 몇 쪽", "2: 분량", "2: 유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)"])
def test_noted_other_type_is_filled_not_the_default(run, second):  # noqa: F811
    """r50 새 요청 8: 받은 유형 note의 유형(목록 밖 "익힘")을 채우고, 쪽수만 묻는다. "개념 정리"는 나오지 않는다."""
    code, out = worksheet(run, WORKSHEET_SAID, "1: 차시, 교과서 쪽", second, "3")
    assert code == 0, out
    text = answer(out)
    assert "유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)" in text, text
    assert "개념 정리" not in text, text


def test_asking_every_type_after_noting_one_is_sent_back_with_the_filled_form(run):  # noqa: F811
    code, out = worksheet(run, WORKSHEET_SAID, "1: 차시, 교과서 쪽", "2", "3")
    assert code == 1, out
    assert "유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)" in out, out
    code, out = worksheet(run, WORKSHEET_SAID, "1: 차시, 교과서 쪽", "2: 유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)", "3")
    assert code == 0, out


def test_noted_listed_type_is_filled(run):  # noqa: F811
    code, out = worksheet(run, "고1 수학 다항식 복습 학습지, 문제는 15개 정도", "1: 차시, 교과서 쪽", "2: 몇 쪽", "3", notes=("유형: '복습 학습지'라고 말함",))
    assert code == 0, out
    assert "유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)" in answer(out), out


@pytest.mark.parametrize("said, note", [("고1 수학 다항식 학습지, 문제는 15개 정도", "유형: '고1 수학 다항식 학습지'라고 말함"),
                                        ("고1 수학 다항식 익힘 학습지는 말고, 문제는 15개 정도", "유형: '익힘 학습지는 말고'라고 말함")])
def test_type_note_without_a_said_type_asks_every_type(run, said, note):  # noqa: F811
    """유형 낱말이 없거나 무르는 말과 함께인 인용은 유형을 채우지 않고 모든 유형을 묻는다 ("유형" note는 교사가 말하지 않았다는 까닭으로도 쓴다)."""
    code, out = worksheet(run, said, "1: 차시, 교과서 쪽", "2: 몇 쪽", "3", notes=(note,))
    assert code == 0, out
    text = answer(out)
    assert "유형과 분량: 개념 정리 / 활동지 / 형성평가 / 복습, 몇 쪽" in text and "익힘," not in text, text


def test_note_saying_unsaid_does_not_hide_a_plain_said_type(run):  # noqa: F811
    """바137에서 뜻을 바꿈 (r51 처음에는 모든 유형을 물었다): 요청에 "익힘 학습지"가 그대로 있으면 "정하지 않았음" note가 있어도 요청의 유형을 채운다 (main 방향: note가 있든 없든 요청에서 찾는다)."""
    code, out = worksheet(run, "고1 수학 다항식 익힘 학습지, 문제는 15개 정도", "1: 차시, 교과서 쪽", "2: 몇 쪽", "3", notes=("유형: 교사가 유형을 정하지 않았음",))
    assert code == 0 and "유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)" in answer(out), out


# ── 바133: 문서에 적은 첫 질문 명령은 실제 도구가 받는다 ──

ROOT = Path(__file__).resolve().parents[2]
DOC_COMMAND = re.compile(r"^\s*python scripts/make_answer\.py (--skill .*?--ask .*?)(?:\s+#.*)?$", re.M)
DOCS = [*sorted(ROOT.glob("skills/*/SKILL.md")), *sorted(ROOT.glob("skills/*/references/*.md")), *sorted(ROOT.glob("shared/*.md"))]
DOC_COMMANDS = [(doc.relative_to(ROOT).as_posix(), found) for doc in DOCS for found in DOC_COMMAND.findall(doc.read_text(encoding="utf-8"))]


def test_every_skill_has_a_doc_command():
    assert len(DOC_COMMANDS) >= 20 and {path.split("/")[1] for path, _ in DOC_COMMANDS if path.startswith("skills/")} == {path.name for path in (ROOT / "skills").iterdir() if (path / "SKILL.md").is_file()}


@pytest.mark.parametrize("doc, command", DOC_COMMANDS)
def test_doc_command_passes_the_real_tool(doc, command, capsys):
    """r50 새 요청 6: 진도계획 초등 예시의 note가 늘 막혀 AI가 한 번씩 되돌려졌다. 문서 예시는 고치지 않고 그대로 돌려 PASS여야 한다 (학년도를 묻는 12월)."""
    code = make_answer.main([*shlex.split(command), "--today", "2026-12-20"])
    out = capsys.readouterr().out
    assert code == 0 and "RESULT: PASS" in out, f"{doc}: {command}\n{out}"


def test_elementary_example_quotes_its_own_request(capsys):
    """예시의 note 인용은 예시의 --said 안의 말이다. 다른 요청에 옮기면 도구가 막고 그 요청의 말로 쓴 명령을 알린다."""
    line = next(command for doc, command in DOC_COMMANDS if doc.endswith("course-plan/SKILL.md") and "--said-note" in command)
    args = shlex.split(line)
    said, note = args[args.index("--said") + 1], args[args.index("--said-note") + 1]
    assert note.split(": ", 1)[1] in said
    other = [*args[:args.index("--said") + 1], "초등학교 3학년 국어 진도계획", *args[args.index("--said") + 2:]]
    code = make_answer.main([*other, "--today", "2026-12-20"])
    out = capsys.readouterr().out
    assert code == 1 and "요청을 글자 그대로 옮긴 말이 아님" in out and '--said-note "정기시험 날짜와 범위: 초등학교"' in out, out


# ── 바134: 진도계획 정기시험 날짜를 한 시험만 말했으면 채우고 남은 것만 묻는다 ──

ONE_EXAM_SAID = "중1 수학 1학기 진도계획 만들어 줘. 중간고사는 4월 넷째 주야"
FILLED_EXAM = "정기시험 날짜와 범위: 중간고사 4월 넷째 주, 기말고사 날짜, 범위"


def course_plan(run, said, *asks, notes=()):  # noqa: F811
    note_options = [part for note in notes for part in ("--said-note", note)]
    return run("course-plan", None, "--said", said, "--ask", *asks, *note_options)


@pytest.mark.parametrize("asks, notes", [(("1: 맡은 학급", "2,3,4,5,6,7"), ()),
                                         (("1: 맡은 학급", "2,3,4,5,6,7"), ("정기시험 날짜: 중간고사는 4월 넷째 주야",)),
                                         (("1: 맡은 학급", "2,3", "4: 날짜, 범위", "5,6,7"), ())])
def test_one_said_exam_date_is_filled_and_the_rest_asked(run, asks, notes):  # noqa: F811
    """r50 새 요청 5: 질문이 "정기시험 날짜와 범위 (정했으면)" 그대로라 말한 중간고사 날짜도 다시 묻는 꼴이었다. note는 받지 않아 AI가 세 번 고쳐 돌렸다."""
    code, out = course_plan(run, ONE_EXAM_SAID, *asks, notes=notes)
    assert code == 0, out
    assert FILLED_EXAM in answer(out) and "정기시험 날짜와 범위 (정했으면)" not in answer(out)


@pytest.mark.parametrize("said", ["중1 수학 1학기 진도계획 만들어 줘. 중간고사는 4월 넷째 주쯤일 거야",
                                  "중1 수학 1학기 진도계획 만들어 줘. 작년엔 중간고사가 4월 넷째 주였어",
                                  "중1 수학 1학기 진도계획 만들어 줘. 중간고사는 아직 몰라",
                                  "중1 수학 1학기 진도계획 만들어 줘"])
def test_unsure_or_unsaid_exam_date_is_not_filled(run, said):  # noqa: F811
    code, out = course_plan(run, said, "1: 맡은 학급", "2,3,4,5,6,7")
    assert code == 0, out
    assert "정기시험 날짜와 범위 (정했으면)" in answer(out) and "기말고사 날짜" not in answer(out)


def test_two_said_exam_dates_still_ask_the_range(run):  # noqa: F811
    said = "중1 수학 1학기 진도계획 만들어 줘. 중간고사는 4월 넷째 주, 기말고사는 7월 첫째 주야"
    code, out = course_plan(run, said, "1: 맡은 학급", "2,3", "4: 범위", "5,6,7", notes=("정기시험 날짜: 중간고사는 4월 넷째 주, 기말고사는 7월 첫째 주야",))
    assert code == 0 and "범위" in answer(out) and "기말고사 날짜" not in answer(out), out


def test_skipping_four_with_one_exam_date_is_sent_back(run):  # noqa: F811
    code, out = course_plan(run, ONE_EXAM_SAID, "1: 맡은 학급", "2,3,5,6,7", notes=("정기시험 날짜: 중간고사는 4월 넷째 주야",))
    assert code == 1 and "4번" in out, out


# 독립 검토(r51): 목록 유형도 요청에 무르지 않고 있어야 채우고, 고친 꼴은 따르면 지난다

@pytest.mark.parametrize("said, note", [("고1 수학 다항식 복습 학습지는 말고, 문제는 15개 정도", "유형: '복습 학습지는 말고'라고 말함"),
                                        ("고1 수학 다항식 학습지, 복습은 아니고, 문제는 15개 정도", "유형: '복습은 아니고'라고 말함"),
                                        ("고1 수학 다항식 학습지, 문제는 15개 정도", "유형: 교사가 말하지 않아 활동지로 정함"),
                                        ("고1 수학 다항식 익힘 활동지, 문제는 15개 정도", "유형: 익힘 활동지라고 말함")])
def test_retracted_unsaid_or_mixed_type_is_not_filled(run, said, note):  # noqa: F811
    code, out = worksheet(run, said, "1: 차시, 교과서 쪽", "2", "3", notes=(note,))
    if code == 1:          # 고친 꼴을 알리면 그대로 따라 지나야 한다
        fixed = re.search(r'고친 질문 전체: --ask (.+?) \(다른', out)
        assert fixed, out
        code, out = worksheet(run, said, *shlex.split(fixed[1]), notes=(note,))
    assert code == 0, out
    assert "개념 정리 / 활동지 / 형성평가 / 복습" in answer(out), out


@pytest.mark.parametrize("tail", ["중간고사는 4월 넷째 주, 아직 확정은 아니야", "중간고사는 4월 넷째 주야. 아 그거 말고 5월 첫째 주", "기말고사 범위는 4월에 배운 데까지",
                                  "중간고사 범위는 3월부터 4월까지", "중간고사는 없고 기말고사만 7월 첫째 주", "중간고사 끝나고 5월 둘째 주부터 새 단원",
                                  "기말고사 대비는 6월 넷째 주", "중간고사는 4월 넷째 주로 잡혔대"])          # "…, 기말은 미정"은 r52 바139에서 채우는 쪽으로 바뀜 (test_make_answer_r52)
def test_exam_date_not_said_plainly_is_not_filled(run, tail):  # noqa: F811
    """독립 검토(r51): 시험 날짜가 아닌 날짜, 다음 마디에서 무른 말, 전해 들은 말, 다른 시험을 함께 말한 요청은 채우지 않는다."""
    code, out = course_plan(run, f"중1 수학 1학기 진도계획 만들어 줘. {tail}", "1: 맡은 학급", "2,3,4,5,6,7")
    assert code == 0, out
    assert "정기시험 날짜와 범위 (정했으면)" in answer(out), out


@pytest.mark.parametrize("tail, filled", [("기말고사는 7월 첫째 주야", "기말고사 7월 첫째 주, 중간고사 날짜"), ("중간고사 일정은 4월 28일", "중간고사 4월 28일, 기말고사 날짜"),
                                          ("1차 지필은 4월 넷째 주", "1차 시험 4월 넷째 주, 2차 시험 날짜")])
def test_plain_exam_date_forms_are_filled(run, tail, filled):  # noqa: F811
    code, out = course_plan(run, f"중1 수학 1학기 진도계획 만들어 줘. {tail}", "1: 맡은 학급", "2,3,4,5,6,7")
    assert code == 0 and f"정기시험 날짜와 범위: {filled}, 범위" in answer(out), out


def test_told_file_module_is_bundled_only_with_rubric():
    """r51 묶음 확인: importlib로 부르면 빌드가 따라가지 못해 rubric 묶음에서도 빠졌다. 수행평가 묶음에만 들어가야 한다."""
    sys.path.insert(0, str(ROOT / "tools"))
    import build
    for skill in ("rubric", "worksheet", "class-slides", "course-plan"):
        deps, _ = build.collect_dependencies(ROOT, ROOT / "skills" / skill)          # 슬라이드 엔진 파일은 패키지로 들어와 여기서는 오류로 나온다
        assert ("scripts/answer_told_file.py" in deps) == (skill == "rubric"), skill


# ── 바137 (r51 새 요청 평가): note가 없어도 요청의 목록 밖 유형("익힘 학습지")을 읽는다 ──

IKHIM = "중1 수학 정수와 유리수 익힘 학습지 만들어 줘"


@pytest.mark.parametrize("second", ["2: 분량: 몇 쪽 (기본: 1~2쪽)", "2: 쪽수", "2: 유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)"])
def test_said_other_type_is_filled_without_a_note(run, second):  # noqa: F811
    """r51 새 요청 평가 학습지 3: AI가 note를 쓰지 않아 3번 모두 기본값 "개념 정리" 목록이 나갔다."""
    code, out = worksheet(run, IKHIM, "1: 차시", second, "3", notes=())
    assert code == 0, out
    assert "유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)" in answer(out) and "개념 정리" not in answer(out)
    assert "익힘" not in out.split(make_answer.BEGIN)[0], "단원 후보의 모르는 말에 유형 말을 넣지 않는다"


@pytest.mark.parametrize("second", ["2", "2: 분량: 몇 쪽, 문항 수 (기본: 1~2쪽)", "2: 학습지 종류 이것저것"])
def test_asking_every_type_or_unread_form_is_sent_to_the_said_type(run, second):  # noqa: F811
    """번호 전체를 묻거나 유형을 읽지 못한 꼴이면 기본값 목록 대신 요청의 유형을 적은 고친 꼴로 되돌리고, 따르면 지난다 (r51 r3: "2번은 유형을 읽지 못함 … --ask "2"")."""
    code, out = worksheet(run, IKHIM, "1: 차시", second, "3", notes=())
    assert code == 1 and '"2: 유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)"' in out, out
    code, out = worksheet(run, IKHIM, "1: 차시", "2: 유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)", "3", notes=())
    assert code == 0 and "개념 정리" not in answer(out), out


@pytest.mark.parametrize("said, filled", [("중1 수학 정수와 유리수 연습 문제 학습지 만들어 줘", "연습 문제"), ("중2 과학 물질의 구성 익힘 문제 학습지", "익힘 문제"),
                                          ("중1 수학 정수와 유리수 익힘 말고 개념 정리 학습지 만들어 줘", "개념 정리")])
def test_similar_requests_fill_the_type_the_teacher_wants(run, said, filled):  # noqa: F811
    code, out = worksheet(run, said, "1: 차시", "2: 쪽수", "3", notes=())
    assert code == 0, out
    assert f"유형과 분량: {filled}, 몇 쪽" in answer(out) and ("익힘" not in answer(out) or "익힘" in filled), out


@pytest.mark.parametrize("said", ["중1 수학 정수와 유리수 학습지 만들어 줘. 작년엔 익힘 학습지였는데", "중1 수학 정수와 유리수 학습지, 익힘 학습지 정도로",
                                  "중1 수학 정수와 유리수 익힘 활동지 만들어 줘"])
def test_unsure_past_or_mixed_type_still_asks_every_type(run, said):  # noqa: F811
    code, out = worksheet(run, said, "1: 차시", "2", "3", notes=())
    assert code == 0, out
    assert "개념 정리 / 활동지 / 형성평가 / 복습" in answer(out) and "익힘, 몇 쪽" not in answer(out), out


# 바137 독립 검토: 무르는 말·단원 이름·대략·note 물러나기·섞임
BASE137 = "중1 수학 정수와 유리수 학습지 만들어 줘"
LIST = "개념 정리 / 활동지 / 형성평가 / 복습, 몇 쪽"


@pytest.mark.parametrize("said", [f"{BASE137}, 익힘 학습지는 빼고", f"{BASE137}. 익힘 학습지는 빼 줘", f"{BASE137}, 익힘 학습지 필요 없어",
                                  f"{BASE137}, 익힘 학습지 제외", f"{BASE137}, 익힘 학습지는 이미 있어", f"{BASE137}, 익힘 학습지 같은 거",
                                  "중2 수학 식의 계산 학습지 만들어 줘", "중1 수학 정수와 유리수의 계산 학습지 만들어 줘", "중3 수학 이차방정식의 풀이 학습지 만들어 줘",
                                  "중1 수학 일차방정식의 풀이 학습지 만들어 줘", "중1 수학 정수와 유리수 심화 학습지 만들어 줘",
                                  "중1 수학 정수와 유리수 개념 정리랑 익힘 학습지 만들어 줘", "중1 수학 정수와 유리수 복습용 익힘 학습지 만들어 줘"])
@pytest.mark.parametrize("second", ["2", "2: 쪽수"])
def test_taken_back_unit_or_mixed_type_is_not_filled(run, said, second):  # noqa: F811
    """뺀 유형·단원 이름(○○의 계산)·수준 말(심화)·목록 유형과 섞인 말은 유형으로 채우지 않는다. 고친 꼴을 따르면 모든 유형을 묻는다."""
    code, out = worksheet(run, said, "1: 차시", second, "3", notes=())
    if code == 1:
        code, out = worksheet(run, said, "1: 차시", "2", "3", notes=())
    assert code == 0, out
    assert LIST in answer(out), out


@pytest.mark.parametrize("tail", ["2쪽 정도로", "한 2쪽쯤", "문제 15개 정도로 만들어 줘", "하나 더 만들어 줘", "먼저 만들어 줘", "만들어 줘 우리 반 30명", "다음 학기에 쓸 거야", "만들어 줘, 2쪽 정도"])
def test_rough_pages_beside_the_type_keep_the_type(run, tail):  # noqa: F811
    """쪽수·문항의 대략이나 유형과 관계없는 말이 같은 마디에 있어도 익힘을 읽는다. 바르게 적은 줄을 막지 않는다."""
    said = f"중1 수학 정수와 유리수 익힘 학습지 {tail}"
    code, out = worksheet(run, said, "1: 차시", "2: 유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)", "3", notes=())
    assert code == 0 and "유형과 분량: 익힘, 몇 쪽" in answer(out), out
    code, out = worksheet(run, said, "1: 차시", "2", "3", notes=())
    assert code == 1 and '"2: 유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)"' in out, out


@pytest.mark.parametrize("second", ["2", "2: 쪽수"])
def test_note_that_settles_nothing_falls_back_to_the_request_either_way(run, second):  # noqa: F811
    """note "정하지 않았음"과 번호만 쓴 꼴도 요청의 익힘으로 되돌린다 (묻는 꼴에 따라 결과가 갈리지 않는다)."""
    code, out = worksheet(run, IKHIM, "1: 차시", second, "3", notes=("유형: 교사가 유형을 정하지 않았음",))
    if code == 1:
        assert '"2: 유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)"' in out, out
        code, out = worksheet(run, IKHIM, "1: 차시", "2: 유형과 분량: 익힘, 몇 쪽 (기본: 1~2쪽)", "3", notes=("유형: 교사가 유형을 정하지 않았음",))
    assert code == 0 and "유형과 분량: 익힘, 몇 쪽" in answer(out), out


@pytest.mark.parametrize("said", ["중1 수학 정수와 유리수 익힘 학습지 만들어 줘. 작년엔 개념 정리였어", "중1 수학 정수와 유리수 익힘용 학습지", "중1 수학 정수와 유리수 익힘학습지"])
def test_plain_other_type_with_taken_back_list_type_is_filled(run, said):  # noqa: F811
    code, out = worksheet(run, said, "1: 차시", "2: 쪽수", "3", notes=())
    assert code == 0 and "유형과 분량: 익힘, 몇 쪽" in answer(out), out
