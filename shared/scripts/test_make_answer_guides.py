"""안내문에 적은 make_answer.py의 입력 예시와 명령, 근거 표 양식이 실제로 통과하는지 본다.

안내문의 예를 그대로 따라 쓰면 도구가 막는 일이 있었다 (코드 검토, 2026-12-17)."""

import re
import shlex
from pathlib import Path

import pytest

import make_answer
from test_make_answer import answer, hwpx
from test_answer_askback import reply, run_twice

ROOT = next(folder for folder in Path(__file__).resolve().parents if (folder / "skills").is_dir())
GUIDES = sorted([*ROOT.glob("shared/**/*.md"), *ROOT.glob("skills/**/*.md")])
DRAFTS = [(path.name, text) for path in GUIDES for text in re.findall(r"```\w*\n(== 종류 ==\n.*?)```", path.read_text(encoding="utf-8"), re.S)]
COMMANDS = sorted({line.partition("#")[0].strip() for path in GUIDES for line in re.findall(r"python scripts/make_answer\.py [^`\n]*", path.read_text(encoding="utf-8"))})
DETAILS = [(skill, ROOT / f"skills/{skill}/references/{skill}-details.md") for skill in ("activity-record", "behavior-record", "subject-record")]
WORK = "토론 자료를 표로 정리함"


def told_memo(name):
    """안내문에 적은 메모 예."""
    return re.search(r"예: `(학생A: [^`]+)`", (ROOT / "shared" / name).read_text(encoding="utf-8"))[1]


def play(tmp_path, capsys, skill, draft, memo="", files=()):
    (tmp_path / "답변.txt").write_text(draft, encoding="utf-8")
    (tmp_path / "메모.txt").write_text(memo, encoding="utf-8")
    code = make_answer.main(["--skill", skill, str(tmp_path / "답변.txt"), "--today", "2026-05-12",
                             *(["--memo", str(tmp_path / "메모.txt")] if memo else []), *(["--files", *map(str, files)] if files else [])])
    return code, capsys.readouterr().out


def test_every_draft_example_is_known():
    assert [name for name, _ in DRAFTS] == ["answer-order.md", "record-check-scripts.md", "record-revise.md", *["SKILL.md"] * 3]


def test_no_sentence_example_in_each_record_skill_passes(tmp_path, capsys):
    """학생부 세 스킬의 1절에 적은 글 파일 본보기."""
    drafts = [draft for name, draft in DRAFTS if name == "SKILL.md"]
    for skill, draft in zip(("activity-record", "behavior-record", "subject-record"), drafts):
        code, out = play(tmp_path, capsys, skill, draft, "독후감: 나는 이 책을 읽고 많은 것을 알았다.")
        assert code == 0, out


def test_document_example_passes(tmp_path, capsys):
    made = hwpx(tmp_path / "채점기준표.hwpx", "기본점수 ○점")
    code, out = play(tmp_path, capsys, "rubric", dict(DRAFTS)["answer-order.md"], files=[made])
    assert code == 0, out


def test_record_example_passes(tmp_path, capsys):
    example = dict(DRAFTS)["record-check-scripts.md"]
    _, out = play(tmp_path, capsys, "subject-record", example, told_memo("record-check-scripts.md"))
    code, out = play(tmp_path, capsys, "subject-record", f"{example}\n{reply(out)}", told_memo("record-check-scripts.md"))
    assert code == 0, out


def test_revise_example_passes(tmp_path, capsys):
    (tmp_path / "초안.txt").write_text("관찰 결과를 표로 정리하는 활동을 진행함을 통해 차이를 설명함. 매우 훌륭한 학생임.", encoding="utf-8")
    (tmp_path / "답변.txt").write_text(dict(DRAFTS)["record-revise.md"], encoding="utf-8")
    _, code, out = run_twice(["--skill", "subject-record", str(tmp_path / "답변.txt"), "--old", str(tmp_path / "초안.txt")], tmp_path / "답변.txt", capsys)
    assert code == 0, out


@pytest.mark.parametrize("command", COMMANDS)
def test_commands_have_the_right_shape(command):
    """파일은 없으므로 꼴만 본다. 값 자리를 적은 명령(<스킬>)은 실제 값으로 바꿔 본다."""
    args = make_answer._parser().parse_args(shlex.split(command.replace("<스킬>", "rubric"))[2:])
    make_answer._check_options(args)


def forms(path):
    """(한두 명의 근거 표, 세 명부터의 근거 표) 양식."""
    text = path.read_text(encoding="utf-8")
    return [re.search(rf"^ *\| {first} \|.*근거 자료.*\n(?: *\|.*\n)+", text, re.M)[0] for first in ("문장", "학생")]


def phrases(table):
    return ". ".join(re.findall(r"\(([^()]+)\)", table))


def side_of(table):
    """양식의 자리 글("메모 구절을 글자 그대로")은 사실이 아니라 문장에 쓰지 않는다."""
    return "".join(f"- {phrase}: 다른 장면\n" for phrase in dict.fromkeys(re.findall(r"\(([^()]+)\)", table)))


@pytest.mark.parametrize("skill, path", DETAILS)
def test_evidence_table_forms_pass(skill, path, tmp_path, capsys):
    few, many = forms(path)
    base = "== 종류 ==\n결과\n== 받은 자료 ==\n교사 메모, 학생 결과물\n== 확인 필요 ==\n- 근거가 없는 문장의 자료\n- 세 학생의 문장이 같습니다. 학생마다 다른 장면을 알려 주세요\n== 쓰지 않은 메모 ==\n"          # 메모가 같으면 묻는다 (R8)
    text = f"{WORK}. 도형의 성질을 그림으로 설명함. 자료의 단위를 하나씩 확인함."
    code, out = play(tmp_path, capsys, skill, f"{base}{side_of(few)}== 문장 ==\n[학생A]\n{text}\n== 근거 표 ==\n{few}", f"학생A: {text} {phrases(few)}")
    assert code == 0, out
    row = next(line for line in many.splitlines() if "학생A" in line)
    table = many + "\n".join(row.replace("학생A", student) for student in ("학생B", "학생C"))
    sentences = "\n".join(f"[학생{name}]\n{text}" for name in "ABC")
    memo = "\n".join(f"학생{name}: {text} {phrases(many)}" for name in "ABC")
    code, out = play(tmp_path, capsys, skill, f"{base}{side_of(many)}== 문장 ==\n{sentences}\n== 근거 표 ==\n{table}", memo)
    assert code == 0, out


def test_good_example_of_the_examples_file_passes(tmp_path, capsys):
    text = (ROOT / "shared/record-examples.md").read_text(encoding="utf-8")
    found = re.search(r"\*\*좋은 예 \(새로 쓴 것.*?\n> (?P<sentence>.+)\n\n교사 메모\(가상\): (?P<memo>.+)\n\n(?P<table>(?:\|.*\n)+)", text)
    draft = (f"== 종류 ==\n결과\n== 받은 자료 ==\n교사 메모\n== 문장 ==\n[학생A, 공통국어2 세특]\n{found['sentence']}\n"
             f"== 근거 표 ==\n{found['table']}== 확인 필요 ==\n- 평가한 날짜")
    code, out = play(tmp_path, capsys, "subject-record", draft, "학생A: " + found["memo"])
    assert code == 0, out
    assert found["sentence"] in answer(out)


def test_tool_in_another_skill_folder_names_the_right_place(tmp_path, monkeypatch):
    """지도안 폴더의 도구로 학습지 질문을 만들면 그 폴더의 문구가 나온다. 막고 바른 자리를 알린다 (r47 재검토 11)."""
    import answer_sources
    for name in ("lesson-plan", "worksheet"):
        (tmp_path / name / "scripts").mkdir(parents=True)
        (tmp_path / name / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
    monkeypatch.setattr(answer_sources, "HERE", tmp_path / "lesson-plan" / "scripts")
    with pytest.raises(answer_sources.SourceError, match="lesson-plan 폴더의 것임") as told:
        answer_sources.load_source("worksheet")
    assert str(tmp_path / "worksheet" / "scripts" / "make_answer.py") in str(told.value)
