"""자료 틀의 도형 번호 (Codex 검토, 2026-12-30). 틀의 모양은 test_fill_exam_scene.py가 본다."""
import re

import pytest

from test_fill_exam_media import item
from test_fill_exam_talk import made


@pytest.mark.parametrize("count", [1, 2, 3, 4])
def test_every_note_has_its_own_pin(tmp_path, count):
    """압정 하나를 옆 쪽지에 그대로 베껴, 같은 번호의 도형이 두 벌 들어갔다."""
    xml = made(tmp_path, item(panel={"kind": "게시판", "parts": [[f"쪽지 {at}", "글"] for at in range(count)]}))[0]
    numbers = re.findall(r'\binstid="(\d+)"', xml)
    assert len(numbers) >= 3 * count and len(numbers) == len(set(numbers))
