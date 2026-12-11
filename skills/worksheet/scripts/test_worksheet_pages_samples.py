"""쪽 수 어림 대조 샘플(Q4): 한글 없이도 어림값이 기록(testdata/pages/expected.json)과 같은지 본다.
실측 쪽 수는 한글 2024 로 잰 값(2026-12-11)이며, 다시 재는 법은 testdata/worksheet_page_samples.py 머리말과 docs/research/worksheet-pages.md."""
import json
from pathlib import Path

import pytest

import make_worksheet
from make_worksheet_base import activity_flow, activity_row_heights, keep_chain, paragraph_lines
from make_worksheet_pages import flow, page_frame

FIXTURES = Path(__file__).with_name("testdata") / "pages"
EXPECTED = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
# 어림이 한글 실측보다 모자란 것으로 알려진 샘플(원인: docs/research/worksheet-pages.md). 줄어들면 이 목록에서 뺀다.
KNOWN_UNDER: set[str] = set()            # 2026-12-11 b5b: 연속 문단 덩어리·문단 줄바꿈 폭을 고쳐 0개
BASELINE_MATCH = 31                      # 31개 가운데 어림 = 실측인 개수(기준선). 나빠지면 실패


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


# 아래는 b5b(2026-12-11) 쪽 계산 규칙 단위 시험. 값의 근거는 docs/research/worksheet-pages.md "고친 것"
SENTENCE = "학생A와 학생B가 ○○중학교 과학실에서 같은 실험을 하고 결과를 표에 정리한 뒤 느낀 점을 이야기했다."


def _para(text: str, keep: bool = True) -> dict:
    return {"type": "paragraph", "text": text, "keep_with_next": keep}


def test_keep_chain_counts_whole_run_only_at_its_start():
    blocks = [_para("가"), _para("나"), _para("다", keep=False), _para("라", keep=False)]
    unit = lambda block: [10.0]               # noqa: E731 - 부품마다 10px
    assert keep_chain(blocks, 0, unit) == 30.0   # 가·나 + 덩어리 뒤 첫 부품(다)의 첫 단위
    assert keep_chain(blocks, 1, unit) == 0.0    # 덩어리 중간
    assert keep_chain(blocks, 3, unit) == 0.0    # keep_with_next 가 없는 부품


def test_long_keep_run_moves_to_next_page_even_when_longer_than_a_page():
    head = {"type": "table", "widths": [100], "rows": [[{"text": "머리"}]]}
    blocks = [head, *(_para(f"{i}. {SENTENCE}") for i in range(1, 61))]
    loose = [head, *(_para(f"{i}. {SENTENCE}", keep=False) for i in range(1, 61))]
    assert activity_flow(blocks)[0] == activity_flow(loose)[0] + 1   # 1쪽에는 머리 표만 남는다(한글 실측과 같은 모양)


def test_paragraph_lines_follow_hangul_measured_widths():
    assert paragraph_lines({"text": f"99. {SENTENCE}"}, 698, 10) == 1    # 51.00em ≤ 본문 51.02em
    assert paragraph_lines({"text": f"100. {SENTENCE}"}, 698, 10) == 2   # 51.55em
    assert paragraph_lines({"text": f"1. {SENTENCE}\n2. {SENTENCE}"}, 698, 10) == 2
    assert paragraph_lines({"text": f"1. {SENTENCE}", "ratio": 120}, 698, 10) == 2


def test_fit_counts_last_cell_line_without_line_spacing():
    block = {"type": "table", "widths": [100], "rows": [[{"text": "제목", "size": 16.8, "pad_px": [6, 6, 2, 2]}]]}
    loose, fit = activity_row_heights(block, accurate=True), activity_row_heights(block, accurate=True, fit=True)
    assert round(fit[0], 1) == 26.4                        # 실측 26.4px = 글자 22.4 + 안쪽 여백 4
    assert round(loose[0] - fit[0], 1) == round(16.8 * 96 / 72 * 0.3, 1)   # 줄 간격 130% 의 남는 30%
