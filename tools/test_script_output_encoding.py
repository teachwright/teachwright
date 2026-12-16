"""실행용 스크립트는 어느 컴퓨터에서나 UTF-8로 알린다 (Codex 호환 시험 문제 8, 2026-12-15).

한글 윈도의 파이썬 기본 출력은 cp949라, 맞추지 않으면 AI 도구가 '확인 필요' 알림을 깨진 글자로 받는다.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = sorted(path for pattern in ("shared/scripts/*.py", "skills/*/scripts/*.py") for path in ROOT.glob(pattern)
                 if not path.name.startswith("test_") and 'if __name__ == "__main__"' in path.read_text(encoding="utf-8"))
PROBE = """
import runpy, sys
path = sys.argv.pop(1); sys.argv[0] = path; sys.path[0:1] = [path.rsplit('/', 1)[0], sys.argv.pop(1)]
try:
    runpy.run_path(path, run_name='__main__')
except SystemExit:
    pass
sys.stderr.buffer.write(f'\\n{sys.stdout.encoding} {sys.stderr.encoding}'.encode('ascii'))
"""


def _env() -> dict:
    """cp949 컴퓨터 흉내. 리눅스에서도 같은 조건이 되게 기본 출력 인코딩을 못 박는다."""
    kept = {name: value for name, value in os.environ.items() if name != "PYTHONUTF8"}
    return {**kept, "PYTHONIOENCODING": "cp949"}


def _run(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *map(str, args)], env=_env(), stdin=subprocess.DEVNULL, capture_output=True, timeout=60)


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda path: path.relative_to(ROOT).as_posix())
def test_stdout_and_stderr_are_utf8(script):
    result = _run("-c", PROBE, script.as_posix(), (ROOT / "shared" / "scripts").as_posix())
    assert result.stderr.rsplit(b"\n", 1)[-1].decode("ascii").lower() == "utf-8 utf-8", result.stderr.decode("utf-8", "replace")[-500:]
    (result.stdout + result.stderr).decode("utf-8")


def test_worksheet_warning_is_readable(tmp_path):
    """문제가 된 그 알림: 학생용에 빈칸 답이 보이면 '확인 필요'를 읽을 수 있는 글로 낸다."""
    source = tmp_path / "in.json"
    source.write_text(json.dumps({"title": "광합성", "blocks": [
        {"kind": "para", "text": "식물은 빛에너지를 쓴다."},
        {"kind": "question", "no": 1, "text": "식물은 [[빛에너지]]를 이용한다."}]}, ensure_ascii=False), encoding="utf-8")
    result = _run(ROOT / "skills/worksheet/scripts/make_worksheet.py", source, tmp_path / "out.hwpx")
    shown = (result.stdout + result.stderr).decode("utf-8")
    assert any(word in shown for word in ("확인", "오류", "못함")), shown
