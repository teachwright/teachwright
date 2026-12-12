"""docs/gallery 양식 갤러리: 모든 묶음이 실리고, 그림이 있고, 전체 10MB 안인지."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / "docs" / "gallery"
PAGE = GALLERY / "README.md"
MAX_BYTES = 10 * 1024 * 1024
WS_SCRIPTS = ROOT / "skills" / "worksheet" / "scripts"


def page() -> str:
    return PAGE.read_text(encoding="utf-8")


def image_paths() -> list[str]:
    return re.findall(r'<img src="([^"]+)"', page())


def test_every_image_exists_and_total_is_under_10mb():
    paths = image_paths()
    assert paths, "갤러리에 그림이 없습니다"
    assert [p for p in paths if not (GALLERY / p).is_file()] == []
    files = [f for f in (GALLERY / "img").rglob("*") if f.is_file()]
    assert sum(f.stat().st_size for f in files) <= MAX_BYTES
    assert {f.relative_to(GALLERY).as_posix() for f in files} == set(paths), "쓰이지 않는 그림이 있습니다"


def test_worksheet_frames_and_designs_are_all_listed():
    sys.path[:0] = [str(WS_SCRIPTS), str(ROOT / "shared" / "scripts")]
    try:
        import frame_assets
        import frame_design
        import frame_design4
    finally:
        del sys.path[:2]
    text = page()
    for frame in frame_assets.catalog()["frames"]:
        assert f"**{frame['name']}**" in text and f"img/frames/{frame['id']}.webp" in text
    for design in frame_design.designs():
        assert f"**{design['name']}**" in text and f"img/designs/{design['id']}.webp" in text
    if frame_design4.available():
        for design in frame_design4.designs():
            assert f"img/d4/{design['id']}.webp" in text


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js 없음")
def test_every_slide_design_group_is_listed():
    script = "import('./packages/slides/src/designs.js').then(m => console.log(JSON.stringify(m.listDesigns())))"
    out = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True,
                         encoding="utf-8", check=True).stdout
    groups = {d["id"] if d.get("builtin") else d["family"] for d in json.loads(out)}
    assert len(groups) == 108
    text = page()
    assert all(f"img/slides/{group}.webp" in text for group in groups)


def test_page_has_request_examples_and_is_linked_from_readme_and_quick_start():
    assert page().count("요청 예시") >= 4
    for doc in (ROOT / "README.md", ROOT / "docs" / "guide" / "quick-start.md", ROOT / "docs" / "guide" / "install.md"):
        body = doc.read_text(encoding="utf-8")
        assert "양식 고르기" in body and "gallery/README.md" in body, doc


def test_skills_tell_the_used_template_and_three_candidates():
    """교사가 양식을 말하지 않았을 때 결과 끝 안내, "어떤 양식 있어?" 답, 갤러리 주소가 두 스킬 규칙에 있는지."""
    url = "docs/gallery/README.md"
    slides = (ROOT / "skills" / "class-slides" / "references" / "visual-design.md").read_text(encoding="utf-8")
    frames = (ROOT / "skills" / "worksheet" / "references" / "frames.md").read_text(encoding="utf-8")
    for text, used in ((slides, "이번에 쓴 디자인:"), (frames, "이번에 쓴 양식:")):
        assert used in text and "다른" in text and text.count("- <이름 ") == 3
        assert "어떤 양식 있어?" in text and url in text
    assert "--count 4" in slides and "--pick-design" in frames
    assert "14절" in (ROOT / "skills" / "class-slides" / "SKILL.md").read_text(encoding="utf-8")
    assert "양식 알려 주기" in (ROOT / "skills" / "worksheet" / "SKILL.md").read_text(encoding="utf-8")
