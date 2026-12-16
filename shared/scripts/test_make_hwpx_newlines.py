"""줄바꿈 대신 들어온 글자 "\n" 을 진짜 줄바꿈으로 바꾸는지 (서버 시험과 같은 자료)."""
import json
import zipfile
from pathlib import Path

import pytest

import make_exam_plain
import make_hwpx
from make_hwpx_text import real_newlines

CASES = json.loads((Path(__file__).resolve().parents[2] / "packages/mcp-remote/tests/fixtures/hwpx-newlines.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_typed_newline(case):
    assert real_newlines({"a": [case["input"], 3, None]}) == {"a": [case["output"], 3, None]}


@pytest.mark.parametrize("module, spec", [
    (make_hwpx, {"blocks": [{"type": "paragraph", "text": "첫 줄\\n둘째 줄"}, {"type": "table", "rows": [["첫 줄\\n둘째 줄"]]}]}),
    (make_exam_plain, {"title": "평가", "subject": "과학", "items": [{"stem": "첫 줄\\n둘째 줄", "points": 4, "box": ["첫 줄\\n둘째 줄"]}]})])
def test_command_line_files_have_no_typed_newline(tmp_path, module, spec):
    source, target = tmp_path / "a.json", tmp_path / "a.hwpx"
    source.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    assert module.main([str(source), str(target)]) == 0
    with zipfile.ZipFile(target) as archive:
        section = archive.read("Contents/section0.xml").decode("utf-8")
    assert "둘째 줄" in section and "＼n" not in section
