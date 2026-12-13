"""원격 hwpx 생성기(JS)가 파이썬 생성기와 어긋나지 않는지 본다.

- template.json 은 make_hwpx.py 로 다시 뽑은 것과 같아야 한다 (서식을 고치면 export 를 다시 돌린다).
- JS 시험(packages/mcp-remote/tests/hwpx.test.ts)이 비교하는 기준 본문은 make_hwpx.py 가 지금 만드는 본문과 같아야 한다.
  둘이 함께 JS 판 = 파이썬 판을 보장한다.
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import export_hwpx_template as export

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "packages" / "mcp-remote" / "tests" / "fixtures"


def test_template_matches_python_generator():
    assert export.OUT.read_text(encoding="utf-8") == export.render(), \
        "python tools/export_hwpx_template.py 로 template.json 을 다시 만드세요"


def test_js_fixture_matches_python_section():
    sys.path.insert(0, str(export.SCRIPTS))
    import make_hwpx as mh  # noqa: PLC0415

    spec = json.loads((FIXTURES / "hwpx-worksheet.json").read_text(encoding="utf-8"))
    with zipfile.ZipFile(mh.SKELETON) as archive:
        header = archive.read("Contents/header.xml").decode("utf-8")
        skeleton_section = archive.read("Contents/section0.xml").decode("utf-8")
    _, styles = mh.prepare_header(header, spec)
    section, preview = mh.build_section(spec, styles, skeleton_section)
    assert section == (FIXTURES / "hwpx-worksheet.section0.xml").read_text(encoding="utf-8")
    # 줄바꿈은 저장소 설정(autocrlf)에 따라 바뀔 수 있어 맞춰 비교한다
    assert (preview + "\r\n").replace("\r\n", "\n") == (FIXTURES / "hwpx-worksheet.preview.txt").read_text(encoding="utf-8")
