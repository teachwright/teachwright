"""쪽 수 어림 대조 샘플(Q4): 한글 없이도 어림값이 기록(testdata/pages/expected.json)과 같은지 본다.
실측 쪽 수는 한글 2024 로 잰 값(2026-12-11)이며, 다시 재는 법은 testdata/worksheet_page_samples.py 머리말과 docs/research/worksheet-pages.md."""
import json
from pathlib import Path

import pytest

import make_worksheet
from make_worksheet_base import activity_flow
from make_worksheet_pages import flow, page_frame

FIXTURES = Path(__file__).with_name("testdata") / "pages"
EXPECTED = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
# 어림이 한글 실측보다 모자란 것으로 알려진 샘플(원인: docs/research/worksheet-pages.md). 줄어들면 이 목록에서 뺀다.
KNOWN_UNDER = {"free-text-x-52", "free-text-x-58", "free-text-x-64", "free-text-x-90", "free-text-x-130"}
BASELINE_MATCH = 26                      # 31개 가운데 어림 = 실측인 개수(기준선). 나빠지면 실패


def _doc(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_estimate_matches_record(name):
    spec = make_worksheet.build_spec(_doc(name))
    capacity, side, gen4 = page_frame(_doc(name).get("theme") or {})
    assert flow(spec["blocks"], capacity, side, gen4)[0] == EXPECTED[name]["어림"]
    assert activity_flow(spec["blocks"])[0] == EXPECTED[name]["옛어림"]


def test_sample_set_covers_variants_and_sizes():
    assert len(EXPECTED) >= 15
    names = set(EXPECTED)
    assert any("-v9-" in n for n in names) and any("-v17-" in n for n in names) and any("-d00" in n for n in names)
    assert any(n.endswith("-mid") for n in names) and any(n.endswith("-long") for n in names)
    assert {row["어림"] for row in EXPECTED.values()} >= {1, 2, 3}


def test_recorded_real_pages_match_baseline():
    matched = {n for n, row in EXPECTED.items() if row["어림"] == row["실측"]}
    assert len(matched) >= BASELINE_MATCH
    assert set(EXPECTED) - matched <= KNOWN_UNDER
    assert all(row["어림"] <= row["실측"] for row in EXPECTED.values()), "어림이 실측보다 큰(여유 있는) 샘플은 없었음"


def test_frame_samples_fit_frame_pages():
    for name, row in EXPECTED.items():
        if row["틀쪽수"]:
            assert row["실측"] <= row["틀쪽수"], name
