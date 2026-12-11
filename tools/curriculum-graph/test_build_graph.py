"""선수학습 그래프(data/kr/2022/graph/prerequisites.json)와 만드는 스크립트의 시험.

- 저장된 파일이 스크립트로 다시 만든 것과 같다 (재현성).
- 자기 연결·순환이 없고, 모든 간선은 같은 교과(군) 안에서 낮은 학년(군) → 높은 학년(군)이다.
- 근거(공유 핵심어·영역·핵심 아이디어)가 성취기준 원문에 실제로 있다 (표본 아닌 전체 간선).
- 사람 검수(reviewed)는 아직 0건이고, 교과별 개수·비율이 기준 안에 든다.
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_graph as bg  # noqa: E402

GRAPH = json.loads(bg.OUT.read_text(encoding="utf-8"))
STANDARDS = {item["id"]: item for item in json.loads(bg.STANDARDS.read_text(encoding="utf-8"))["items"]}
EDGES = GRAPH["edges"]
# 고아(연결이 하나도 없는) 성취기준 비율 상한과 노드당 평균 간선 수 범위. 설계 문서 "품질 확인" 참고.
MAX_ORPHAN_RATIO = 0.35
MIN_EDGES_PER_NODE, MAX_EDGES_PER_NODE = 0.5, 3.0
QUALITY_SAMPLE = 50
QUALITY_SEED = 71  # 설계 문서 "품질 확인" 2차 판정 표본 (1차는 seed 7, 40개)
# 1차(규칙 1판) 표본에서 틀렸다고 판정한 연결. 2판 규칙에서는 모두 없어야 한다.
FIRST_ROUND_WRONG = [
    ("[9수01-09]", "[12미적Ⅱ-03-01]"), ("[10공수2-02-04]", "[12직수04-02]"), ("[9수03-12]", "[12직수03-02]"),
    ("[9수03-12]", "[12직수03-01]"), ("[9수02-03]", "[12경수02-06]"), ("[9수02-03]", "[10공수1-01-02]"),
]


def squash(text: str) -> str:
    return "".join(text.split())


def test_saved_graph_matches_script_output():
    assert bg.render(bg.build(bg.read_standards())) == bg.OUT.read_text(encoding="utf-8")


def test_same_input_gives_same_output_regardless_of_order():
    standards = bg.read_standards()
    shuffled = standards[:]
    random.Random(3).shuffle(shuffled)
    assert bg.render(bg.build(shuffled)) == bg.render(bg.build(standards))


def test_header_and_counts():
    assert GRAPH["kind"] == "prerequisiteGraph" and GRAPH["frameworkId"] == "k-curriculum-2022"
    assert set(GRAPH["methods"]) == {"auto", "needs_review", "reviewed"}
    assert "수학" in GRAPH["subjectGroups"]
    for group, counts in GRAPH["counts"].items():
        mine = [edge for edge in EDGES if STANDARDS[edge["to"]]["subjectGroup"] == group]
        methods = Counter(edge["method"] for edge in mine)
        assert counts["edges"] == len(mine)
        assert counts["nodes"] == sum(1 for item in STANDARDS.values() if item["subjectGroup"] == group)
        assert (counts["auto"], counts["needs_review"], counts["reviewed"]) == (methods["auto"], methods["needs_review"], 0)


def test_edges_point_forward_within_a_subject_group():
    seen = set()
    for edge in EDGES:
        source, target = STANDARDS[edge["from"]], STANDARDS[edge["to"]]
        assert edge["from"] != edge["to"]
        assert source["subjectGroup"] == target["subjectGroup"]
        assert bg.level_of(source["gradeGroup"], source["category"]) < bg.level_of(target["gradeGroup"], target["category"])
        assert edge["relation"] == "prerequisite" and edge["method"] in {"auto", "needs_review"}
        assert 0 < edge["confidence"] <= 1
        assert (edge["from"], edge["to"]) not in seen
        seen.add((edge["from"], edge["to"]))


def test_no_cycles():
    graph = defaultdict(list)
    indegree = Counter()
    for edge in EDGES:
        graph[edge["from"]].append(edge["to"])
        indegree[edge["to"]] += 1
    nodes = set(graph) | set(indegree)
    queue = [node for node in nodes if indegree[node] == 0]
    visited = 0
    while queue:
        node = queue.pop()
        visited += 1
        for nxt in graph[node]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
    assert visited == len(nodes)


def test_every_evidence_is_in_the_official_text():
    for edge in EDGES:
        source, target = STANDARDS[edge["from"]], STANDARDS[edge["to"]]
        kinds = Counter(item["type"] for item in edge["evidence"])
        assert kinds["shared_term"] >= 1 and kinds["grade_order"] == 1
        for item in edge["evidence"]:
            if item["type"] == "shared_term":
                assert item["text"] in squash(source["statement"]) and item["text"] in squash(target["statement"]), edge
            elif item["type"] == "same_area":
                assert item["text"] == source["area"] == target["area"]
            elif item["type"] == "shared_core_idea":
                assert item["text"] in source["coreIdeaIds"] and item["text"] in target["coreIdeaIds"]
            elif item["type"] == "caution":
                assert item["text"].startswith(bg.DIFFERENT_QUANTITY), edge
                before, after = item["text"].removeprefix(bg.DIFFERENT_QUANTITY).split(" → ")
                assert all(word in squash(source["statement"]) for word in before.split("·"))
                assert all(word in squash(target["statement"]) for word in after.split("·"))
            else:
                expected = [bg.level_label(item["gradeGroup"], item["category"]) for item in (source, target)]
                assert item["text"] == " → ".join(expected)


def test_auto_edges_need_same_domain_evidence():
    for edge in (edge for edge in EDGES if edge["method"] == "auto"):
        assert any(item["type"] in {"same_area", "shared_core_idea"} for item in edge["evidence"]), edge


def test_auto_edges_are_short_and_multi_term():
    """auto 는 바로 다음 학년(군)끼리, 공유 낱말 둘 이상."""
    for edge in (edge for edge in EDGES if edge["method"] == "auto"):
        source, target = STANDARDS[edge["from"]], STANDARDS[edge["to"]]
        gap = bg.level_of(target["gradeGroup"], target["category"]) - bg.level_of(source["gradeGroup"], source["category"])
        assert gap <= bg.AUTO_MAX_GRADE_GAP, edge
        assert sum(item["type"] == "shared_term" for item in edge["evidence"]) >= bg.AUTO_MIN_TERMS, edge


# 길이의 덧셈과 뺄셈 → 시간·들이·무게의 덧셈과 뺄셈: 측정 대상(양)이 달라 auto 가 아니다 (조율 세션 결정).
DIFFERENT_QUANTITY_EDGES = {
    ("[2수03-13]", "[4수03-14]"): "길이 → 시간",
    ("[2수03-13]", "[4수03-19]"): "길이 → 들이",
    ("[2수03-13]", "[4수03-23]"): "길이 → 무게",
}


def test_different_measured_quantities_are_not_auto():
    by_pair = {(edge["from"], edge["to"]): edge for edge in EDGES}
    for pair, quantities in DIFFERENT_QUANTITY_EDGES.items():
        edge = by_pair[pair]
        assert edge["method"] == "needs_review", pair
        assert {"type": "caution", "text": bg.DIFFERENT_QUANTITY + quantities} in edge["evidence"], pair
    for edge in (edge for edge in EDGES if edge["method"] == "auto"):
        assert all(item["type"] != "caution" for item in edge["evidence"]), edge


def test_first_round_wrong_edges_are_gone():
    pairs = {(edge["from"], edge["to"]) for edge in EDGES}
    assert not pairs & set(FIRST_ROUND_WRONG)


def test_random_quality_sample_has_checkable_evidence():
    """설계 문서의 사람 판정 표본과 같은 표본 (seed 71, 50개). 근거 낱말이 두 원문에 다 있는지 자동으로 다시 본다."""
    sample = random.Random(QUALITY_SEED).sample(EDGES, QUALITY_SAMPLE)
    for edge in sample:
        terms = [item["text"] for item in edge["evidence"] if item["type"] == "shared_term"]
        assert all(term in squash(STANDARDS[edge["from"]]["statement"]) for term in terms)
        assert all(term in squash(STANDARDS[edge["to"]]["statement"]) for term in terms)


@pytest.mark.parametrize("group", GRAPH["subjectGroups"])
def test_orphan_ratio_and_density(group):
    nodes = {key for key, item in STANDARDS.items() if item["subjectGroup"] == group}
    mine = [edge for edge in EDGES if edge["to"] in nodes]
    touched = {edge["from"] for edge in mine} | {edge["to"] for edge in mine}
    assert len(nodes - touched) / len(nodes) <= MAX_ORPHAN_RATIO
    assert MIN_EDGES_PER_NODE <= len(mine) / len(nodes) <= MAX_EDGES_PER_NODE


@pytest.mark.parametrize(("token", "expected"), [
    ("분수와", "분수"), ("이차방정식의", "이차방정식"), ("넓이를", "넓이"), ("각도를", "각도"),
    ("수를", None), ("각을", None), ("이해하고", None), ("나타낼", None), ("1mm와", None), ("설명", None),
])
def test_stem(token, expected):
    assert bg.stem(token) == expected


def test_compound_terms_need_one_whole_word():
    a = bg.Standard("a", "a", "미지수가 2개인 연립방정식을 풀 수 있다.", "수학", "수학", "x", "중1-3", frozenset())
    b = bg.Standard("b", "b", "지수법칙을 이해할 수 있다.", "수학", "수학", "y", "고공통", frozenset())
    c = bg.Standard("c", "c", "연립방정식의 해를 구할 수 있다.", "수학", "수학", "y", "고공통", frozenset())
    terms = {item.id: bg.terms_of(item.statement) for item in (a, b, c)}
    idf = {"지수": 3.0, "미지수": 3.0, "지수법칙": 3.0, "연립방정식": 3.0, "방정식": 2.0}
    assert bg.shared_terms(a, b, terms, idf) == ()
    assert bg.shared_terms(a, c, terms, idf) == ("연립방정식",)


def standard(code: str, statement: str, grade: str, area: str = "x", ideas: tuple[str, ...] = (), category: str = "") -> bg.Standard:
    return bg.Standard(code, code, statement, "수학", "수학", area, grade, frozenset(ideas), category)


def index_of(*items: bg.Standard) -> bg.Index:
    terms = {item.id: bg.terms_of(item.statement) for item in items}
    return terms, {term: 4.0 for words in terms.values() for term in words}


def test_compound_head_counts_only_within_the_same_domain():
    """우리말 합성어는 뒤가 중심어다: 분수 ↔ 단위분수 는 같은 영역이면 잇고, 영역이 다르면 버린다."""
    early = standard("a", "단위분수와 진분수를 안다.", "초3-4", "수와 연산", ("ci:1",))
    late = standard("b", "분수를 약분한다.", "초5-6", "수와 연산", ("ci:1",))
    other = standard("c", "분수를 약분한다.", "초5-6", "도형과 측정", ("ci:9",))
    assert bg.candidate(early, late, index_of(early, late, other)) is not None
    assert bg.candidate(early, other, index_of(early, late, other)) is None


def test_compound_front_part_is_not_evidence():
    """최대 ↔ 최대공약수 처럼 앞쪽으로만 겹치면 뜻이 달라지므로 같은 영역이어도 버린다."""
    early = standard("a", "최대공약수를 구한다.", "중1-3", "수와 연산", ("ci:1",))
    late = standard("b", "최대값을 탐구한다. 최대 를 구한다.", "고공통", "수와 연산", ("ci:1",))
    assert bg.candidate(early, late, index_of(early, late)) is None


def test_single_common_word_does_not_skip_grades():
    """드물지 않은 낱말 하나만 겹치면 바로 다음 학년(군)끼리만 잇는다."""
    early = standard("a", "길이를 잰다.", "초1-2", "도형과 측정", ("ci:1",))
    next_ = standard("b", "길이를 비교한다.", "초3-4", "도형과 측정", ("ci:1",))
    far = standard("c", "길이를 비교한다.", "중1-3", "도형과 측정", ("ci:1",))
    assert bg.candidate(early, next_, index_of(early, next_, far)) is not None
    assert bg.candidate(early, far, index_of(early, next_, far)) is None


def test_area_name_word_bridges_areas():
    """영역 이름이 바뀌는 곳(중학교 → 고등학교)에서는 영역 이름에 든 드문 낱말(확률)을 강한 근거로 본다."""
    middle = standard("a", "확률을 구한다.", "중1-3", "자료와 가능성", ("ci:1",))
    high = standard("b", "확률을 설명한다.", "고선택", "확률", category="일반선택")
    unrelated = standard("c", "확률을 설명한다.", "고선택", "통계", category="일반선택")
    assert bg.candidate(middle, high, index_of(middle, high, unrelated)) is not None
    assert bg.candidate(middle, unrelated, index_of(middle, high, unrelated)) is None


def test_high_school_electives_have_two_levels():
    assert bg.level_of("고선택", "일반선택") < bg.level_of("고선택", "진로선택") == bg.level_of("고선택", "융합선택")
    assert bg.level_of("고공통", "공통") < bg.level_of("고선택", "일반선택")
    assert bg.level_label("고선택", "진로선택") == "고선택(진로선택)" and bg.level_label("중1-3", "공통") == "중1-3"


def test_measured_quantity_rule():
    """같은 양이거나 한쪽에 양이 없으면 caution 없음. 양이 서로 다르면 caution 이 붙고 auto 가 아니다."""
    length = standard("a", "길이의 덧셈과 뺄셈을 할 수 있다.", "초1-2", "도형과 측정", ("ci:1",))
    weight = standard("b", "무게의 덧셈과 뺄셈을 할 수 있다.", "초3-4", "도형과 측정", ("ci:1",))
    length2 = standard("c", "길이의 덧셈과 뺄셈을 할 수 있다.", "초3-4", "도형과 측정", ("ci:1",))
    index = index_of(length, weight, length2)
    different = bg.candidate(length, weight, index)
    same = bg.candidate(length, length2, index)
    assert bg.quantity_caution(different) == bg.DIFFERENT_QUANTITY + "길이 → 무게"
    assert bg.method_of(different) == "needs_review" and bg.method_of(same) == "auto"
    assert bg.quantity_caution(same) is None
