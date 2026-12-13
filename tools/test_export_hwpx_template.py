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
    # 미리 줄인 바이트는 zlib 판마다 다를 수 있어 풀어낸 내용으로 비교한다 (CI: 리눅스·파이썬 3.11)
    assert export.up_to_date(), "python tools/export_hwpx_template.py 로 template.json 을 다시 만드세요"


def test_comparison_ignores_deflate_bytes_but_not_content():
    import base64  # noqa: PLC0415
    import zlib  # noqa: PLC0415

    current = json.loads(export.OUT.read_text(encoding="utf-8"))
    name = next(key for key, entry in current["entries"].items() if "deflated" in entry)
    raw = zlib.decompress(base64.b64decode(current["entries"][name]["deflated"]), -15)
    # 다른 압축 수준으로 줄여도(바이트는 다름) 같은 것으로 본다
    packer = zlib.compressobj(1, zlib.DEFLATED, -15)
    other = dict(current)
    other["entries"] = {**current["entries"], name: {**current["entries"][name],
                        "deflated": base64.b64encode(packer.compress(raw) + packer.flush()).decode("ascii")}}
    assert export.comparable(json.dumps(other)) == export.comparable(json.dumps(current))
    # 내용이 바뀌면 CRC 가 맞지 않아 잡힌다
    packer = zlib.compressobj(9, zlib.DEFLATED, -15)
    changed = dict(other)
    changed["entries"] = {**other["entries"], name: {**other["entries"][name],
                          "deflated": base64.b64encode(packer.compress(raw + b" ") + packer.flush()).decode("ascii")}}
    try:
        export.comparable(json.dumps(changed))
    except ValueError:
        pass
    else:
        raise AssertionError("내용이 바뀐 항목을 잡지 못했습니다")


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
