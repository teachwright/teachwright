"""선수학습 그래프(data/kr/2022/graph/prerequisites.json)와 만드는 스크립트의 시험.

- 저장된 파일이 스크립트로 다시 만든 것과 같다 (재현성).
- 자기 연결·순환이 없고, 모든 간선은 같은 교과(군) 안에서 낮은 학년(군) → 높은 학년(군)이다.
- 근거(공유 핵심어·영역·핵심 아이디어)가 성취기준 원문에 실제로 있다 (표본 아닌 전체 간선).
- 사람 검수(reviewed)는 아직 0건이고, 교과별 개수·비율이 기준 안에 든다.
- 교과(군)별 규칙(GROUP_RULES): 표본 판정에서 틀렸던 연결이 없고, 맞다고 본 연결이 있다.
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
# 교과(군)별 (고아 비율 상한, 노드당 평균 간선 수 하한). 고아 = 연결이 하나도 없는 성취기준. 설계 문서 "교과별 기록" 참고.
# 수학 밖의 교과(군)는 낱말 근거가 약한 연결을 버리는 쪽으로 규칙을 잡아 고아가 많다 (억지로 잇지 않는다).
QUALITY_BOUNDS = {
    "수학": (0.35, 0.5),
    "과학": (0.60, 0.35),
    "국어": (0.75, 0.2),
    "영어": (0.65, 0.4),
    "사회": (0.60, 0.3),
}
MAX_EDGES_PER_NODE = 3.0
# 교과(군)별 (간선 수, auto 수). 규칙이나 성취기준 데이터를 바꾸면 여기와 설계 문서의 표를 함께 고친다.
EXPECTED_COUNTS = {
    "수학": (364, 38),
    "과학": (205, 0),
    "국어": (57, 4),
    "영어": (135, 30),
    "사회": (160, 0),
}
# 표본을 읽어 맞다고 본 연결 (선수, 후속, 근거 낱말).
KNOWN_GOOD = {
    "과학": ("[4과13-01]", "[9과07-04]", "위상변화"),
    "국어": ("[9국04-06]", "[10공국2-04-02]", "맞춤법"),
    "영어": ("[4영02-02]", "[6영02-03]", "알파벳"),
    "사회": ("[6사03-01]", "[9사(일사)06-01]", "헌법"),
}
# 규칙을 고치는 동안 표본에서 틀렸다고 본 연결. 최종 규칙에서는 없어야 한다.
KNOWN_WRONG = {
    "과학": [("[12물리01-01]", "[12반응01-05]"), ("[10통과2-01-02]", "[12지구03-03]"), ("[12물리02-04]", "[12유전03-03]")],
    "국어": [("[12독작01-15]", "[12직의01-02]"), ("[10공국1-02-02]", "[12문영01-07]")],
    "영어": [("[9영02-09]", "[10공영1-02-05]"), ("[4영01-07]", "[6영01-10]")],
    "사회": [("[9역11-01]", "[12법사02-03]"), ("[4사08-02]", "[12법사01-02]"), ("[6사07-01]", "[9역10-01]")],
}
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
    assert GRAPH["subjectGroups"] == list(bg.SUBJECT_GROUPS) == list(EXPECTED_COUNTS)
    assert GRAPH["rulesVersion"] == bg.RULES_VERSION == 3
    assert {group: (counts["edges"], counts["auto"]) for group, counts in GRAPH["counts"].items()} == EXPECTED_COUNTS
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
    max_orphan_ratio, min_edges_per_node = QUALITY_BOUNDS[group]
    assert len(nodes - touched) / len(nodes) <= max_orphan_ratio
    assert min_edges_per_node <= len(mine) / len(nodes) <= MAX_EDGES_PER_NODE


def test_every_added_group_has_its_own_rules():
    """수학은 2판 규칙 그대로, 더한 교과(군)는 모두 따로 둔 규칙(흔한 말 목록 등)이 있다."""
    assert set(bg.GROUP_RULES) == set(bg.SUBJECT_GROUPS) - {"수학"}
    assert bg.rules_of("수학") == bg.DEFAULT_RULES


@pytest.mark.parametrize("group", KNOWN_GOOD)
def test_judged_sample_edges(group):
    pairs = {(edge["from"], edge["to"]): edge for edge in EDGES}
    source, target, term = KNOWN_GOOD[group]
    assert {"type": "shared_term", "text": term} in pairs[(source, target)]["evidence"]
    assert not set(pairs) & set(KNOWN_WRONG[group])
    assert STANDARDS[source]["subjectGroup"] == STANDARDS[target]["subjectGroup"] == group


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


def test_group_stopwords_drop_generic_words():
    """교과(군)별 흔한 말: 과학에서 '영향'·'기술'은 내용 근거가 아니다. 기본 규칙(수학)에는 영향을 주지 않는다."""
    statement = "과학기술의 발전이 인류 문명에 미친 영향과 광합성을 설명한다."
    assert "영향" in bg.terms_of(statement) and "광합성" in bg.terms_of(statement)
    science = bg.terms_of(statement, bg.rules_of("과학").stopwords)
    assert "영향" not in science and "과학기술" not in science and "광합성" in science


def test_cross_area_needs_two_terms_without_a_strong_term():
    """다른 영역끼리 강하지 않은 낱말 하나만 겹치면, 교과(군)별 규칙(cross_min_terms=2)에서는 잇지 않는다."""
    early = standard("a", "용액을 관찰한다.", "초5-6", "용해와 물")
    late = standard("b", "용액을 분류한다.", "중1-3", "물질의 특성")
    terms = {item.id: bg.terms_of(item.statement) for item in (early, late)}
    index = (terms, {"용액": 6.0})
    assert bg.candidate(early, late, index) is not None
    assert bg.candidate(early, late, index, bg.GroupRules(cross_min_terms=2)) is None
    both = standard("c", "용액과 용질을 관찰한다.", "초5-6", "용해와 물")
    both_late = standard("d", "용액과 용질을 분류한다.", "중1-3", "물질의 특성")
    terms = {item.id: bg.terms_of(item.statement) for item in (both, both_late)}
    assert bg.candidate(both, both_late, (terms, {"용액": 3.0, "용질": 3.0}), bg.GroupRules(cross_min_terms=2)) is not None


def test_single_term_does_not_jump_far():
    """낱말 하나로는(강한 낱말이어도) single_term_max_gap 단계까지만 건너뛴다 (초3-4 자치 → 진로선택 사적 자치)."""
    rules = bg.GroupRules(single_term_max_gap=3)
    elementary = standard("a", "위상변화를 관찰한다.", "초3-4", "밤하늘")
    middle = standard("b", "위상변화를 관찰한다.", "중1-3", "태양계")
    elective = standard("c", "위상변화를 추론한다.", "고선택", "천체", category="진로선택")
    index = index_of(elementary, middle, elective)
    assert bg.candidate(elementary, elective, index) is not None
    assert bg.candidate(elementary, elective, index, rules) is None
    assert bg.candidate(middle, elective, index, rules) is not None


def test_strong_term_threshold_per_group():
    """강한 낱말의 드묾 기준을 올리면, 그보다 흔한 세 글자 낱말 하나로는 영역을 넘어 잇지 못한다."""
    early = standard("a", "자연환경을 조사한다.", "중1-3", "아시아")
    late = standard("b", "자연환경을 탐구한다.", "고공통", "문화와 다양성")
    terms = {item.id: bg.terms_of(item.statement) for item in (early, late)}
    index = (terms, {"자연환경": 3.7})
    assert bg.candidate(early, late, index) is not None
    assert bg.candidate(early, late, index, bg.GroupRules(strong_term_idf=4.0)) is None
    area_word = standard("c", "조선을 탐구한다.", "고공통", "조선의 성립")
    early2 = standard("d", "조선을 조사한다.", "중1-3", "옛 사람들")
    terms = {item.id: bg.terms_of(item.statement) for item in (early2, area_word)}
    assert bg.candidate(early2, area_word, (terms, {"조선": 3.85})) is not None
    assert bg.candidate(early2, area_word, (terms, {"조선": 3.85}), bg.GroupRules(area_term_idf=3.9)) is None
