"""원격 MCP 의 양식 문서 생성기(JS)가 스킬 스크립트와 어긋나지 않는지 본다.

- forms/<이름>.json 은 스킬의 기본 양식 파일과 같은 항목을 담아야 한다 (양식을 고치면 export 를 다시 돌린다).
- JS 시험(packages/mcp-remote/tests/hwpx-forms.test.ts)이 비교하는 기준 본문·머리 정보는
  make_rubric_form.py·make_lesson_form.py 가 지금 만드는 것과 같아야 한다. 둘이 함께 JS 판 = 파이썬 판을 보장한다.
"""

from __future__ import annotations

import json

import export_hwpx_forms as export


def test_forms_and_fixtures_match_skill_scripts():
    assert export.stale() == [], "python tools/export_hwpx_forms.py 로 양식 JSON·기준 파일을 다시 만드세요"


def test_every_fixture_input_exists_and_covers_both_lesson_layouts():
    layouts = set()
    for _, _, fixtures in export.FORMS.values():
        for name in fixtures:
            spec = json.loads((export.FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
            if "stages" in spec:
                layouts.add(spec.get("layout") or "split")
    assert layouts == {"split", "integrated"}


def test_comparison_ignores_deflate_bytes_but_catches_changed_content():
    import base64  # noqa: PLC0415
    import zlib  # noqa: PLC0415

    path = export.FORMS_OUT / "rubric.json"
    current = json.loads(path.read_text(encoding="utf-8"))
    name = next(key for key, entry in current["entries"].items() if "deflated" in entry)
    raw = zlib.decompress(base64.b64decode(current["entries"][name]["deflated"]), -15)
    packer = zlib.compressobj(1, zlib.DEFLATED, -15)
    other = json.loads(json.dumps(current))
    other["entries"][name]["deflated"] = base64.b64encode(packer.compress(raw) + packer.flush()).decode("ascii")
    assert export.comparable(path, json.dumps(other)) == export.comparable(path, json.dumps(current))
    packer = zlib.compressobj(9, zlib.DEFLATED, -15)
    changed = json.loads(json.dumps(current))
    changed["entries"][name]["deflated"] = base64.b64encode(packer.compress(raw + b" ") + packer.flush()).decode("ascii")
    try:
        export.comparable(path, json.dumps(changed))
    except ValueError:
        pass
    else:
        raise AssertionError("내용이 바뀐 항목을 잡지 못했습니다")
