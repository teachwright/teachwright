"""서답형이 든 시험지에 선생님 확인 안내가 늘 붙고, 학생용에는 나오지 않는다 (2026-12-24)."""
import json
import re
import zipfile
from pathlib import Path

import pytest

import make_exam  # 먼저 불러야 저장소에서 shared/scripts를 찾는다
import fill_exam
import make_answer
import make_exam_plain
import make_hwpx
from answer_document import file_checks
from answer_reading import read_units
from test_make_exam import ITEM, KEY, WRITTEN, exam, write
from written_notice import NOTICE_END, UNNUMBERED, written_notice

SECOND = {**WRITTEN, "stem": "실험에서 물의 온도를 같게 한 이유를 쓰시오."}
KEY_OF_TWO = [*KEY, {"type": "heading", "level": 2, "text": "서답형 2 채점 기준"}, {"type": "paragraph", "text": "예시 답안: 온도도 영향을 준다."}]
CHOICE_ONLY = {"items": [{**ITEM, "points": 100}], "key": None}
WRITTEN_ONLY = {"items": [{**WRITTEN, "points": 100}]}
MIXED = {"items": [ITEM, {**WRITTEN, "points": 20}, {**SECOND, "points": 20}], "key": KEY_OF_TWO}
PLAIN_CHOICE = {"stem": "옳은 것은?", "points": 5, "choices": ["가나", "다라", "마바"], "answer": 1, "answer_text": "가나"}
PLAIN_WRITTEN = {"stem": "까닭을 쓰시오.", "points": 5, "answer": "빛이 필요하다."}


def package_text(path):
    """본문뿐 아니라 미리 보기 글까지 파일 안의 모든 글."""
    with zipfile.ZipFile(path) as archive:
        return "\n".join(re.sub(r"<[^>]+>", "", archive.read(name).decode("utf-8", "ignore")) for name in archive.namelist() if name.endswith((".xml", ".txt", ".hpf")))


def test_sentence_names_the_numbers_and_is_empty_without_them():
    assert written_notice([1, 2]) == f"서답형 1, 2번은 {NOTICE_END}"
    assert written_notice([11, 12], "") == f"서답형 문항인 11, 12번은 {NOTICE_END}"
    assert written_notice([]) == ""


@pytest.mark.parametrize("change, numbers", [(WRITTEN_ONLY, "1"), (MIXED, "1, 2"), (CHOICE_ONLY, "")])
def test_school_form_puts_it_in_the_key_and_the_answer_only(tmp_path, capsys, change, numbers):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(**change)), str(out)]) == 0
    said, key = capsys.readouterr().out, package_text(out / make_exam.KEY)
    told = f"서답형 {numbers}번은 {NOTICE_END}"
    assert (told in key and f"확인 필요: {told}\n" in said) if numbers else (NOTICE_END not in key and NOTICE_END not in said)
    assert make_exam.main([write(tmp_path, exam(**change)), str(tmp_path / "미리"), "--check"]) == 0
    assert (NOTICE_END in capsys.readouterr().out) is bool(numbers)
    for name in (make_exam.STUDENT, make_exam.TEACHER):          # 원안지도 양식의 틀을 그대로 둔다
        assert NOTICE_END not in package_text(out / name)


def test_spec_cannot_remove_or_change_it(tmp_path, capsys):
    """안내를 끄거나 바꾸는 칸이 없다: 모르는 칸은 거절하고, judged로 넘겨도 그대로 붙는다."""
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(written_notice=False)), str(out)]) == 1 and not out.exists()
    capsys.readouterr()
    judged = {"0000": f"해당 없음: {NOTICE_END}"}
    make_exam.main([write(tmp_path, exam(judged=judged)), str(out)])
    if not out.exists():          # 쓰이지 않은 judged를 거절해도 안내 없는 파일은 나오지 않는다
        assert make_exam.main([write(tmp_path, exam(judged={})), str(out)]) == 0
    assert f"서답형 1번은 {NOTICE_END}" in capsys.readouterr().out and NOTICE_END in package_text(out / make_exam.KEY)


@pytest.mark.parametrize("change, expected", [(MIXED, True), (CHOICE_ONLY, False)])
@pytest.mark.parametrize("student", [False, True])
def test_single_school_form_file_only_says_it(tmp_path, capsys, change, expected, student):
    """정답 쪽이 없는 fill_exam.py는 도구 응답에만 적는다."""
    target = tmp_path / ("문제지_학생용.hwpx" if student else "문제지_원안지.hwpx")
    assert fill_exam.main([str(make_exam.DEFAULT_FORM), write(tmp_path, exam(**change)), str(target), *["--student"] * student]) == 0
    assert (NOTICE_END in capsys.readouterr().out) is expected and NOTICE_END not in package_text(target)


def changed_form(tmp_path, new):
    """기본 양식의 서답형 번호 "서답형 1."만 다른 꼴로 바꾼 양식."""
    target = tmp_path / "양식.hwpx"
    with zipfile.ZipFile(make_exam.DEFAULT_FORM) as old, zipfile.ZipFile(target, "w") as made:
        for info in old.infolist():
            data = old.read(info)
            if info.filename == "Contents/section0.xml":
                text = data.decode("utf-8")
                assert text.count("서답형 1.") == 1
                data = text.replace("서답형 1.", new).encode("utf-8")
            made.writestr(info, data)
    return target


@pytest.mark.parametrize("label, printed, told", [
    ("[서답형 1]", ["[서답형 1]", "[서답형 2]"], "서답형 1, 2번은"), ("[서술형 1]", ["[서술형 1]", "[서술형 2]"], "서술형 1, 2번은"),
    ("서술형 1.", ["서술형 1.", "서술형 2."], "서술형 1, 2번은"), ("7.", ["2. ", "3. "], "서답형 문항인 2, 3번은")])
def test_numbers_are_the_ones_printed_on_the_paper(tmp_path, capsys, label, printed, told):
    """양식마다 서답형을 세는 법이 다르다. 안내의 번호는 시험지에 찍힌 번호와 같아야 한다."""
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(**MIXED)), str(out), "--form", str(changed_form(tmp_path, label))]) == 0
    assert f"확인 필요: {told} {NOTICE_END}\n" in capsys.readouterr().out
    assert re.search(rf"(?<![\[\w]){told} {NOTICE_END}", package_text(out / make_exam.KEY))
    paper = [text for _, text in read_units(out / make_exam.STUDENT)]
    assert all(any(text.strip().startswith(start) and item["stem"] in text for text in paper) for start, item in zip(printed, (WRITTEN, SECOND)))


@pytest.mark.parametrize("items, numbers", [([PLAIN_WRITTEN], "1"), ([PLAIN_WRITTEN, PLAIN_CHOICE, PLAIN_WRITTEN], "1, 2"), ([PLAIN_CHOICE], "")])
def test_plain_exam_puts_it_in_the_answers_and_the_tool_output(tmp_path, capsys, items, numbers):
    source, paper, answers = tmp_path / "문항.json", tmp_path / "문제지_학생용.hwpx", tmp_path / "정답및해설.hwpx"
    source.write_text(json.dumps({"title": "정기시험", "subject": "과학", "items": items}, ensure_ascii=False), encoding="utf-8")
    told = f"서답형 {numbers}번은 {NOTICE_END}"
    for target, flags in ((paper, []), (answers, ["--answers"])):
        assert make_exam_plain.main([str(source), str(target), *flags]) == 0
        said = capsys.readouterr().out
        assert f"확인 필요: {told}" in said if numbers else NOTICE_END not in said
    assert NOTICE_END not in package_text(paper)
    assert told in package_text(answers) if numbers else NOTICE_END not in package_text(answers)


def finished_answer(tmp_path, capsys, paths, check=None):
    """make_answer.py까지 돌린 완성본."""
    files = "\n".join(f"- `{path.name}`" for path in paths)
    sections = {"종류": "결과", "용도": "단원평가", "요청": "중1 과학 단원평가", "기본값": "- 배점: 도구 기본값", "본문": f"**만든 파일**\n{files}"}
    places = [place.number for place in make_answer.scan_files(paths)[0]]
    checks = [f"- 비워 둔 값 (자리 {number})" for number in places] + ([f"- {check}"] if check else [])
    sections |= {"확인 필요": "\n".join(checks)} if checks else {}
    draft = tmp_path / "답변.txt"
    draft.write_text("\n".join(f"== {name} ==\n{text}" for name, text in sections.items()), encoding="utf-8")
    capsys.readouterr()
    code = make_answer.main([str(draft), "--skill", "assessment-items", "--today", "2026-05-12", "--files", *map(str, paths)])
    said = capsys.readouterr().out
    assert code == 0, said
    return said.split(make_answer.END)[0]  # 뒤에는 답의 첫 줄과 마지막 줄을 한 번 더 알린다


@pytest.mark.parametrize("names", [[make_exam.STUDENT, make_exam.KEY], [make_exam.STUDENT], [make_exam.TEACHER]])
@pytest.mark.parametrize("own", [None, f"서답형 1, 2번은 {NOTICE_END}"])
def test_finished_answer_has_it_once(tmp_path, capsys, names, own):
    """정답 파일 없이 문제지만 주거나, AI가 빠뜨리거나 그대로 옮겨도 완성본에 한 번만 나온다."""
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(**MIXED)), str(out)]) == 0
    said = finished_answer(tmp_path, capsys, [out / name for name in names], own)
    assert said.count("드러나지 않는지") == 1 and f"- [확인 필요] 서답형 1, 2번은 {NOTICE_END}" in said


def test_finished_answer_of_choice_only_has_none(tmp_path, capsys):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(**CHOICE_ONLY)), str(out)]) == 0
    assert NOTICE_END not in finished_answer(tmp_path, capsys, [out / make_exam.STUDENT, out / make_exam.KEY])


def texts_file(path, *texts):
    make_hwpx.build_hwpx({"title": "시험", "blocks": [{"type": "paragraph", "text": text} for text in texts]}, path)
    return path


@pytest.mark.parametrize("change", [MIXED, WRITTEN_ONLY])
@pytest.mark.parametrize("name", [make_exam.STUDENT, make_exam.TEACHER])
def test_unreadable_numbers_get_the_sentence_without_numbers(tmp_path, capsys, change, name):
    """서답형을 선택형에 이어 세는 양식은 문제지만으로 번호를 가를 수 없다. 번호 없는 문장이 완성본에 한 번 나온다."""
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(**change)), str(out), "--form", str(changed_form(tmp_path, "7."))]) == 0
    said = finished_answer(tmp_path, capsys, [out / name])
    assert said.count("드러나지 않는지") == 1 and f"- [확인 필요] {UNNUMBERED}" in said
    moved = f"서답형 문항인 2, 3번은 {NOTICE_END}"          # AI가 도구 응답의 번호 있는 줄을 옮겼으면 그 줄만 남는다
    said = finished_answer(tmp_path, capsys, [out / name], moved)
    assert said.count("드러나지 않는지") == 1 and moved in said


@pytest.mark.parametrize("texts, expected", [
    (["1. 고르시오.", "<서술형 1> 까닭을 쓰시오."], (UNNUMBERED,)),
    (["1. 고르시오.", "서답형", "2. 까닭을 쓰시오."], (UNNUMBERED,)),
    (["선택형 1문항, 서답형 2문항", "[서답형 1] 쓰시오.", "3. 쓰시오."], (UNNUMBERED,)),          # 하나만 읽힘: 빠진 번호를 숨기지 않는다
    (["선택형 1문항, 서답형 0문항", "서답형은 답안지의 정해진 칸에 쓰시오.", "1. 고르시오."], ()),
    (["1. 고르시오.", "2. 까닭을 쓰시오."], ())])          # 서답형이라는 표시가 없으면 선택형만 있는 시험과 가를 수 없다
def test_what_the_paper_shows_decides_the_sentence(tmp_path, texts, expected):
    assert file_checks("assessment-items", [texts_file(tmp_path / "문제지_학생용.hwpx", *texts)]) == expected


def test_hand_written_paper_and_other_skills(tmp_path):
    """make_hwpx.py로 직접 짠 문제지("[서답형 1] …")도 번호를 읽는다. 다른 스킬의 파일에는 붙이지 않는다."""
    paper = tmp_path / "문제지_학생용.hwpx"
    texts_file(paper, "1. 고르시오.", "[서답형 1] 쓰시오.", "[서답형 2] 쓰시오.")
    assert file_checks("assessment-items", [paper]) == (f"서답형 1, 2번은 {NOTICE_END}",)
    assert file_checks("worksheet", [paper]) == ()


def test_remote_sentence_is_the_same():
    source = (Path(__file__).resolve().parents[3] / "packages/mcp-remote/src/hwpx/exam.ts").read_text(encoding="utf-8")
    assert NOTICE_END in source
