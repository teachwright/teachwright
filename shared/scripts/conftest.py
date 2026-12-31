"""시험 공용 설정. 뼈대 칸(answer_scene.py)은 2026-12-30에 꼭 채우게 했다. LEGACY의 시험은 다른 것을 보므로 칸이 없어도 받는다.
새 시험 파일은 저절로 칸을 요구한다."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import answer_scene  # noqa: E402

LEGACY = {"test_answer_pages_r54", "test_answer_record_r78", "test_make_answer", "test_make_answer_certain", "test_make_answer_guides", "test_make_answer_input",
          "test_make_answer_privacy", "test_make_answer_r55", "test_make_answer_review", "test_record_review4"}


@pytest.fixture(autouse=True)
def scene_optional(monkeypatch, request):
    if request.module.__name__ in LEGACY and "scene_required" not in request.keywords:
        monkeypatch.setattr(answer_scene, "REQUIRED", False)


def pytest_configure(config):
    config.addinivalue_line("markers", "scene_required: LEGACY 파일 안에서도 뼈대 칸을 꼭 요구하는 시험")
