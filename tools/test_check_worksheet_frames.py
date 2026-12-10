"""개발용 틀·디자인 조합 검사 도구 시험."""
from __future__ import annotations

import check_worksheet_frames as tool


def test_combos_cover_first_variant_all_variants_and_allowed_designs():
    assert tool.combos(["f03"], False, True) == [("f03", "v1", None)]
    assert len(tool.combos(["f03"], True, False)) == len(tool.frame_assets.frame("f03")["variants"])
    with_designs = tool.combos(["f24"], False, True)
    assert ("f24", "v1", None) in with_designs and ("f24", None, "d001") in with_designs
    assert len(with_designs) == 13


def test_sample_content_is_on_schema_and_marks_teacher_answers():
    for long in (False, True):
        content = tool.content_of("f03", long)
        assert tool.convert_frame.check_frame_content.check_frame("f03", content) == []
    assert tool.ANSWER_WORD in str(tool.content_of("f03", True)["blocks"])


def test_run_passes_for_a_plain_frame_and_keeps_files_when_asked(tmp_path, capsys):
    assert tool.main(["--frames", "f03", "--no-designs", "--out", str(tmp_path)]) == 0
    assert "조합 2개 검사 · 실패 0건" in capsys.readouterr().out
    names = sorted(path.name for path in tmp_path.glob("*.hwpx"))
    assert names == ["f03-v1-long-student.hwpx", "f03-v1-long-teacher.hwpx",
                     "f03-v1-mid-student.hwpx", "f03-v1-mid-teacher.hwpx"]


def test_a_design_combo_passes(tmp_path):
    failures, _ = tool.check_one("f24", None, "d003", False, tmp_path)
    assert failures == []


def test_failure_is_reported_with_exit_code_one(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(tool.make_hwpx_check, "validate_package", lambda path: ["깨진 참조"])
    assert tool.main(["--frames", "f03", "--no-designs", "--out", str(tmp_path)]) == 1
    assert "실패: f03-v1-mid-student.hwpx: 깨진 참조" in capsys.readouterr().out


def test_one_page_frames_fit_one_page_at_usual_length_and_manifest_is_written(tmp_path):
    import json
    count, failures, notes = tool.run(["f04", "f14"], False, False, tmp_path, (False,))
    assert (count, failures, notes) == (2, [], [])
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["f04-v1-mid-student"] == {"파일": "f04-v1-mid-student.hwpx", "예상쪽수": 1, "명세해시": "", "틀쪽수": 1}
    assert (tmp_path / "f14-v1-mid-teacher.hwpx").exists()


def test_fullest_samples_of_the_frames_that_used_to_overflow_now_fit(tmp_path):
    count, failures, notes = tool.run(["f02", "f04", "f13", "f14", "f16", "f17"], False, False, tmp_path, (True,))
    assert (count, failures, notes) == (6, [], [])
