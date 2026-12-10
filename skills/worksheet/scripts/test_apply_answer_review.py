"""정답 검토 반영 규칙 시험."""
from __future__ import annotations

import copy
import json

import pytest

import apply_answer_review as review
import frame_assets
from test_convert_frame import content_of

DOC = {"title": "광합성", "activities": [{"title": "확인", "parts": [
    {"kind": "choice", "text": "광합성이 일어나는 곳은?", "options": ["엽록체", "뿌리털"], "answer": 2,
     "explain": "빛을 받는 곳이다."},
    {"kind": "lines", "text": "까닭을 쓰시오.", "answer": "빛이 필요하기 때문이다.", "points": ["빛", "양분"]},
    {"kind": "text", "text": "문제 글"}]}]}


def test_paths_cover_answer_keys_only():
    paths = review.answer_paths(DOC)
    assert paths == ["activities.0.parts.0.answer", "activities.0.parts.0.explain", "activities.0.parts.1.answer",
                     "activities.0.parts.1.points.0", "activities.0.parts.1.points.1"]


def test_fix_changes_answer_and_keeps_input_untouched():
    before = copy.deepcopy(DOC)
    result, fixed, doubtful = review.apply_review(DOC, {"fixes": [
        {"path": "activities.0.parts.0.answer", "value": 1, "why": "엽록체가 1번"}]})
    assert DOC == before and doubtful == []
    assert result["activities"][0]["parts"][0]["answer"] == 1
    assert fixed == [{"path": "activities.0.parts.0.answer", "from": 2, "to": 1, "why": "엽록체가 1번"}]


@pytest.mark.parametrize("fix", [
    {"path": "activities.0.parts.0.text", "value": "바꾼 문제"},            # 학생용 글
    {"path": "activities.0.parts.0.options.0", "value": "바꾼 보기"},       # 보기
    {"path": "title", "value": "바꾼 제목"},
    {"path": "activities.0.parts.0.answer", "value": "1"},                   # 종류가 다름
    {"path": "activities.0.parts.0.answer", "value": True},
    {"path": "activities.0.parts.1.answer", "value": "   "},                 # 빈 글
    {"path": "activities.0.parts.1.answer", "value": ["목록"]},
    {"path": "activities.0.parts.0.answer", "value": 2},                     # 바뀐 것 없음
    {"path": "activities.0.parts.9.answer", "value": 1},                     # 없는 자리
    {"path": "activities.0.parts.1.points.5", "value": "없음"},
    {"value": 1}, "글", None,
])
def test_fix_outside_the_rules_is_ignored(fix):
    result, fixed, _ = review.apply_review(DOC, {"fixes": [fix]})
    assert result == DOC and fixed == []


def test_doubtful_marks_text_answers_once_and_lists_number_answers():
    marks = {"doubtful": [{"path": "activities.0.parts.1.answer", "why": "자료에 없음"},
                          {"path": "activities.0.parts.0.answer"}, {"path": "activities.0.parts.2.text"}]}
    result, _, doubtful = review.apply_review(DOC, marks)
    parts = result["activities"][0]["parts"]
    assert parts[1]["answer"] == "빛이 필요하기 때문이다. [확인 필요]" and parts[0]["answer"] == 2
    assert parts[2]["text"] == "문제 글" and len(doubtful) == 2
    again, _, _ = review.apply_review(result, marks)
    assert again["activities"][0]["parts"][1]["answer"].count("[확인 필요]") == 1


def test_lists_are_capped_and_reasons_are_cut():
    fixes = [{"path": "activities.0.parts.1.points.0", "value": f"낱말{i}", "why": "까" * 200} for i in range(60)]
    _, fixed, _ = review.apply_review(DOC, {"fixes": fixes})
    assert len(fixed) == review.LIST_MAX and len(fixed[0]["why"]) == review.WHY_MAX
    assert review.apply_review(DOC, "글")[0] == DOC and review.apply_review(DOC, {"fixes": "글"})[0] == DOC


def frame_content():
    content = content_of("f03")
    content["blocks"]["practice"]["answers"] = ["정답"]
    return content


def test_frame_content_keeps_original_when_fix_breaks_the_schema():
    content = frame_content()
    path = "blocks.practice.answers.0"
    assert path in review.answer_paths(content)
    good, notes = review.review_content(content, {"fixes": [{"path": path, "value": "새 정답", "why": "자료"}]}, "f03")
    assert good["blocks"]["practice"]["answers"] == ["새 정답"] and "고침" in notes[0] and "(자료)" in notes[0]
    limit = frame_assets.schema("f03")["properties"]["blocks"]["properties"]["practice"]["properties"]["answers"]
    too_long = "가" * (limit["items"]["maxLength"] + 1)
    kept, notes = review.review_content(content, {"fixes": [{"path": path, "value": too_long}]}, "f03")
    assert kept == content and "넣지 못했습니다" in notes[0]


def test_cli_lists_paths_and_writes_result(tmp_path, capsys):
    source = tmp_path / "doc.json"
    source.write_text(json.dumps(DOC, ensure_ascii=False), encoding="utf-8")
    assert review.main([str(source), "--paths"]) == 0
    listed = capsys.readouterr().out
    assert "activities.0.parts.0.answer\t2" in listed and "문제 글" not in listed
    answers = tmp_path / "review.json"
    answers.write_text(json.dumps({"fixes": [{"path": "activities.0.parts.0.answer", "value": 1}],
                                   "doubtful": [{"path": "activities.0.parts.1.answer"}]}), encoding="utf-8")
    out = tmp_path / "fixed.json"
    assert review.main([str(source), str(answers), "--out", str(out)]) == 0
    fixed = json.loads(out.read_text(encoding="utf-8"))
    assert fixed["activities"][0]["parts"][0]["answer"] == 1
    assert "정답 확인 필요" in capsys.readouterr().err
    assert review.main([str(tmp_path / "none.json"), str(answers), "--out", str(out)]) == 1
    with pytest.raises(SystemExit):
        review.main([str(source)])
