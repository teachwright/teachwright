"""선수학습 그래프(data/kr/2022/graph/prerequisites.json)와 만드는 스크립트의 시험.

- 저장된 파일이 스크립트로 다시 만든 것과 같다 (재현성).
- 자기 연결·순환이 없고, 모든 간선은 같은 교과(군) 안에서 낮은 학년(군) → 높은 학년(군)이다
  (4판의 sequence 규칙만 같은 과목·영역·학년(군) 안에서 앞 코드 → 뒤 코드).
- 근거(공유 핵심어·해설 낱말·영역·핵심 아이디어)가 성취기준 원문·해설·핵심 아이디어 문장에 실제로 있다 (표본 아닌 전체 간선).
- 사람 검수(reviewed)는 아직 0건이고, 교과별 개수·비율이 기준 안에 든다.
- 교과(군)별 규칙(GROUP_RULES): 표본 판정에서 틀렸던 연결이 없고, 맞다고 본 연결이 있다.
- 과목 사이 연결(crossSubjectEdges): 다른 교과(군)끼리, 낮은 학년(군) → 높은 학년(군)으로만, 다리 낱말이 두 원문에 있다.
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
CORE_IDEAS = bg.read_core_ideas()
EDGES = GRAPH["edges"]
CROSS = GRAPH["crossSubjectEdges"]
NEW_RULES = {bg.RULE_EXPLANATION, bg.RULE_CORE_IDEA, bg.RULE_UNIT, bg.RULE_SEQUENCE}
# 교과(군)별 (고아 비율 상한, 노드당 평균 간선 수 하한). 고아 = 연결이 하나도 없는 성취기준. 설계 문서 "교과별 기록" 참고.
# 수학 밖의 교과(군)는 낱말 근거가 약한 연결을 버리는 쪽으로 규칙을 잡아 고아가 많다 (억지로 잇지 않는다).
# 4판(빈 곳 채우기) 뒤의 값: 수학 22.3%, 과학 35.7%, 국어 61.9%, 영어 50.7%, 사회 42.0%.
QUALITY_BOUNDS = {
    "수학": (0.25, 1.2),
    "과학": (0.38, 0.8),
    "국어": (0.65, 0.3),
    "영어": (0.53, 0.6),
    "사회": (0.45, 0.6),
}
MAX_EDGES_PER_NODE = 3.0
# 교과(군)별 (간선 수, auto 수). 규칙이나 성취기준 데이터를 바꾸면 여기와 설계 문서의 표를 함께 고친다.
EXPECTED_COUNTS = {
    "수학": (660, 38),
    "과학": (442, 0),
    "국어": (86, 4),
    "영어": (199, 30),
    "사회": (307, 0),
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
# 4판(빈 곳 채우기)에서 새로 이어져야 하는 연결 (선수, 후속, rule). 설계 문서 "4판" 참고.
NEW_LINKS = [
    ("[6수02-04]", "[9수02-07]", "core_idea"),   # 비례식 → 정비례 (핵심 아이디어 문장의 '비례')
    ("[6수02-01]", "[9수02-14]", "core_idea"),   # 대응 관계 → 함수 ("대응 관계를 나타내는 함수")
    ("[9수02-07]", "[9수02-14]", "core_idea"),   # 정비례·반비례 → 함수 (중학교 안)
    ("[9수02-14]", "[9수02-15]", "sequence"),    # 함수 → 일차함수 (중학교 안 코드 순서)
    ("[6수04-05]", "[9수04-06]", "explanation"), # 가능성 → 확률 (해설이 "가능성"을 쓴다)
    ("[6수03-01]", "[9수03-09]", "explanation"), # 합동 → 이등변삼각형의 성질 (해설이 "합동"을 쓴다)
    ("[9수04-05]", "[10공수1-03-01]", ""),       # 경우의 수 (띄어 쓴 한 낱말)
    ("[6과12-02]", "[9과07-03]", "unit"),         # 지구의 자전 (두 단원이 공전·별자리도 함께 씀)
    ("[9과21-02]", "[12생과03-02]", "unit"),      # 생식세포·체세포분열
    ("[6과14-03]", "[6과14-04]", "sequence"),     # 연소
    ("[9국04-05]", "[10공국1-04-03]", "explanation"),  # 피동 표현 → 문법 요소의 표현 효과
    ("[4국06-01]", "[6국06-01]", "explanation"),  # 인터넷 자료 탐색 → 정보 검색 도구
    ("[9영02-08]", "[10기영1-02-05]", "explanation"),  # 이메일 쓰기 → 서식에 맞게 쓰기
    ("[4영01-01]", "[4영01-02]", "sequence"),     # 알파벳
    ("[6사08-02]", "[9사(일사)07-02]", "unit"),   # 국회 (두 단원이 행정부·법원도 함께 씀)
    ("[6사03-01]", "[9사(일사)07-03]", "explanation"),  # 헌법 → 헌법재판소
    ("[9역05-02]", "[9역05-03]", "sequence"),     # 제국주의
]
# 4판 규칙을 고치는 동안 표본에서 틀렸다고 본 연결. 최종 규칙에서는 없어야 한다.
NEW_WRONG = [
    ("[4수03-13]", "[4수03-14]"),   # 시각 읽기 → 시간의 덧셈이 아니라 나란한 측정 단원 (sequence)
    ("[12화학04-01]", "[12물에02-03]"),  # pH 의 '농도' → 삼투현상의 '농도' (unit)
    ("[4과04-02]", "[9과02-02]"),   # 식물이 자라는 조건 → 생물의 구성 단계 ('식물', unit)
    ("[6국05-06]", "[9국05-07]"),   # 삶과 '연관' → '연관'성 있는 작품 (explanation)
    ("[4국04-05]", "[6국04-03]"),   # 국어를 '소중히' (explanation)
    ("[9역04-03]", "[12세사02-01]"),  # 오스만 '제국' → 몽골 '제국' (unit)
]
# 과목 사이 연결: 있어야 하는 것 (선수, 후속, 다리 낱말, 낱말이 후속의 해설에만 있는가)
CROSS_LINKS = [
    ("[6수04-03]", "[9과19-01]", "그래프", False),        # 그래프로 나타내고 해석 → 운동을 그래프로 나타내고 해석
    ("[6과10-02]", "[9수02-07]", "속력", True),           # 속력 → 정비례·반비례 (해설: 속력과 거리)
    ("[4수04-01]", "[6사10-02]", "그래프", True),         # 막대그래프 → 기후 그래프
    ("[9사(일사)10-03]", "[12경수01-02]", "환율", False), # 환율 → 환율과 관련된 문제
    ("[9수04-07]", "[12융탐02-05]", "표준편차", False),
    ("[9국01-08]", "[12과사02-02]", "토론", False),
    ("[9국03-08]", "[10공영1-02-01]", "독자", True),      # 독자를 고려하여 고쳐 쓰기 → 독자의 이해도를 높이는 표현
]
# 과목 사이 규칙을 고치는 동안 틀렸다고 본 연결. 없어야 한다.
CROSS_WRONG = [
    ("[10공수2-01-04]", "[12융탐02-04]"),  # 원의 방정식의 그래프 → 막대그래프·히스토그램
    ("[9국03-06]", "[12심독01-09]"),       # 글을 '독자'와 공유 → 능숙한 '독자'가 되기 (읽는 사람)
    ("[6수02-03]", "[12지구03-04]"),       # 비율 → 성간 물질의 비율
    ("[6수04-02]", "[9과19-01]"),          # 띠그래프·원그래프 → 운동 그래프 (그래프를 따로 쓴 [6수04-03] 만 잇는다)
]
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
    assert GRAPH["kind"] == "prerequisiteGraph" and GRAPH["frameworkId"] == "kr-2022"
    assert set(GRAPH["methods"]) == {"auto", "needs_review", "reviewed"}
    assert GRAPH["subjectGroups"] == list(bg.SUBJECT_GROUPS) == list(EXPECTED_COUNTS)
    assert GRAPH["rulesVersion"] == bg.RULES_VERSION == 4
    assert GRAPH["rules"] == bg.RULE_NOTES and set(GRAPH["rules"]) == NEW_RULES
    assert GRAPH["relations"] == bg.RELATION_NOTES and set(GRAPH["relations"]) == {"prerequisite", "cross_subject"}
    assert list(GRAPH)[-2:] == ["edges", "crossSubjectEdges"]
    assert {group: (counts["edges"], counts["auto"]) for group, counts in GRAPH["counts"].items()} == EXPECTED_COUNTS
    for group, counts in GRAPH["counts"].items():
        mine = [edge for edge in EDGES if STANDARDS[edge["to"]]["subjectGroup"] == group]
        methods = Counter(edge["method"] for edge in mine)
        assert counts["edges"] == len(mine)
        assert counts["nodes"] == sum(1 for item in STANDARDS.values() if item["subjectGroup"] == group)
        assert (counts["auto"], counts["needs_review"], counts["reviewed"]) == (methods["auto"], methods["needs_review"], 0)


def course(standard: dict) -> str:
    """공통수학1과 공통수학2처럼 이어 배우는 두 과목은 한 과목으로 본다."""
    return bg.PAIRED_COURSES.get(standard["subject"], standard["subject"])


def test_edges_point_forward_within_a_subject_group():
    seen = set()
    for edge in EDGES:
        source, target = STANDARDS[edge["from"]], STANDARDS[edge["to"]]
        assert edge["from"] != edge["to"]
        assert source["subjectGroup"] == target["subjectGroup"]
        before = bg.level_of(source["gradeGroup"], source["category"])
        after = bg.level_of(target["gradeGroup"], target["category"])
        if edge.get("rule") == bg.RULE_SEQUENCE or (edge.get("rule") == bg.RULE_CORE_IDEA and before == after):
            # 같은 학년(군) 안: 같은 과목에서 앞 코드 → 뒤 코드로만 (그래서 순환이 없다)
            assert before == after and course(source) == course(target) and edge["from"] < edge["to"], edge
        else:
            assert before < after, edge
        if edge.get("rule") == bg.RULE_SEQUENCE:
            assert source["area"] == target["area"], edge
        assert edge.get("rule", "") in NEW_RULES | {""}
        assert "rule" not in edge or edge["method"] == "needs_review", edge
        assert edge["relation"] == "prerequisite" and edge["method"] in {"auto", "needs_review"}
        assert 0 < edge["confidence"] <= 1
        assert (edge["from"], edge["to"]) not in seen
        seen.add((edge["from"], edge["to"]))


def test_no_cycles():
    graph = defaultdict(list)
    indegree = Counter()
    for edge in EDGES + CROSS:  # 과목 사이 연결까지 합쳐도 순환이 없다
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
        rule = edge.get("rule", "")
        assert kinds["grade_order"] == 1
        assert kinds["shared_term"] >= 1 or rule == bg.RULE_CORE_IDEA, edge
        notes = Counter(item.get("note") for item in edge["evidence"] if item["type"] != "grade_order")
        assert (notes[bg.NOTE_EXPLANATION] >= 1) == (rule == bg.RULE_EXPLANATION), edge
        assert (notes[bg.NOTE_UNIT] >= 1) == (rule == bg.RULE_UNIT), edge
        ideas = [item for item in edge["evidence"] if item["type"] == "shared_core_idea" and "note" in item]
        assert len(ideas) == (1 if rule == bg.RULE_CORE_IDEA else 0), edge
        for item in edge["evidence"]:
            if item["type"] == "shared_term" and item.get("note") == bg.NOTE_EXPLANATION:
                # 선수 문장의 낱말을 후속 해설이 쓴다 (후속 문장에는 없다)
                assert item["text"] in squash(source["statement"]) and item["text"] in squash(target["explanation"]), edge
            elif item["type"] == "shared_term" and item.get("note") == bg.NOTE_UNIT:
                # 두 영역(단원)의 성취기준들이 함께 쓰는 낱말
                for side in (source, target):
                    unit = [x for x in STANDARDS.values() if (x["subject"], x["area"], x["gradeGroup"]) == (side["subject"], side["area"], side["gradeGroup"])]
                    assert any(item["text"] in squash(x["statement"]) for x in unit), edge
            elif item["type"] == "shared_term":
                assert "note" not in item
                assert item["text"] in squash(source["statement"]) and item["text"] in squash(target["statement"]), edge
            elif item["type"] == "same_area":
                # 원문에 영역이 없는 과목은 과목 하나를 한 영역으로 본다
                assert item["text"] == (source["area"] or source["subject"]) == (target["area"] or target["subject"])
            elif item["type"] == "shared_core_idea":
                assert item["text"] in source["coreIdeaIds"] and item["text"] in target["coreIdeaIds"]
                assert "note" not in item or rule == bg.RULE_CORE_IDEA, edge
                if "note" in item:  # "선수 쪽 낱말 → 후속 쪽 낱말": 둘 다 핵심 아이디어 문장에 있고 각 성취기준 문장에 있다
                    early, late = item["note"].split(" → ")
                    assert early in squash(CORE_IDEAS[item["text"]]) and late in squash(CORE_IDEAS[item["text"]]), edge
                    assert early in squash(source["statement"]) and late in squash(target["statement"]), edge
            elif item["type"] == "caution":
                assert item["text"].startswith(bg.DIFFERENT_QUANTITY), edge
                before, after = item["text"].removeprefix(bg.DIFFERENT_QUANTITY).split(" → ")
                assert all(word in squash(source["statement"]) for word in before.split("·"))
                assert all(word in squash(target["statement"]) for word in after.split("·"))
            else:
                expected = [bg.level_label(item["gradeGroup"], item["category"]) for item in (source, target)]
                assert item["text"] == " → ".join(expected)
                assert (item.get("note") == bg.NOTE_SEQUENCE) == (rule == bg.RULE_SEQUENCE), edge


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
    sample = random.Random(QUALITY_SEED).sample([edge for edge in EDGES if "rule" not in edge], QUALITY_SAMPLE)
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


def test_every_group_has_its_own_rules():
    """교과(군)마다 따로 둔 규칙이 있다. 수학의 문장 규칙 값(3판까지)은 기본값 그대로다."""
    assert set(bg.GROUP_RULES) == set(bg.SUBJECT_GROUPS)
    math, base = bg.rules_of("수학"), bg.DEFAULT_RULES
    assert (math.stopwords, math.max_df_ratio, math.cross_min_terms, math.strong_term_idf, math.area_term_idf, math.single_term_max_gap) == (
        base.stopwords, base.max_df_ratio, base.cross_min_terms, base.strong_term_idf, base.area_term_idf, base.single_term_max_gap)
    assert math.use_core_ideas and not bg.rules_of("과학").use_core_ideas


def test_fourth_edition_keeps_every_older_edge():
    """4판은 빈 곳에 더하기만 한다: rule 이 없는 간선(문장 규칙)은 3판과 같은 수이고, 더한 간선은 모두 needs_review 다."""
    older = Counter(STANDARDS[edge["to"]]["subjectGroup"] for edge in EDGES if "rule" not in edge)
    assert older == {"수학": 364 + 3, "과학": 204, "국어": 57, "영어": 135, "사회": 160}  # 수학 +3: '경우의 수'를 한 낱말로, 과학 -1: 생명과학을 원문대로 일반선택으로 고침
    assert all(edge["method"] == "needs_review" for edge in EDGES if "rule" in edge)


def test_new_links_fill_the_school_level_gaps():
    pairs = {(edge["from"], edge["to"]): edge.get("rule", "") for edge in EDGES}
    for source, target, rule in NEW_LINKS:
        assert pairs.get((source, target)) == rule, (source, target)
    assert not set(pairs) & set(NEW_WRONG)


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
    a = bg.Standard("a", "a", "미지수가 2개인 연립방정식을 풀 수 있다.", "수학", "수학", "x", "중학교 1~3학년", frozenset())
    b = bg.Standard("b", "b", "지수법칙을 이해할 수 있다.", "수학", "수학", "y", "고등학교 공통 과목", frozenset())
    c = bg.Standard("c", "c", "연립방정식의 해를 구할 수 있다.", "수학", "수학", "y", "고등학교 공통 과목", frozenset())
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
    early = standard("a", "단위분수와 진분수를 안다.", "초등학교 3~4학년", "수와 연산", ("ci:1",))
    late = standard("b", "분수를 약분한다.", "초등학교 5~6학년", "수와 연산", ("ci:1",))
    other = standard("c", "분수를 약분한다.", "초등학교 5~6학년", "도형과 측정", ("ci:9",))
    assert bg.candidate(early, late, index_of(early, late, other)) is not None
    assert bg.candidate(early, other, index_of(early, late, other)) is None


def test_compound_front_part_is_not_evidence():
    """최대 ↔ 최대공약수 처럼 앞쪽으로만 겹치면 뜻이 달라지므로 같은 영역이어도 버린다."""
    early = standard("a", "최대공약수를 구한다.", "중학교 1~3학년", "수와 연산", ("ci:1",))
    late = standard("b", "최대값을 탐구한다. 최대 를 구한다.", "고등학교 공통 과목", "수와 연산", ("ci:1",))
    assert bg.candidate(early, late, index_of(early, late)) is None


def test_single_common_word_does_not_skip_grades():
    """드물지 않은 낱말 하나만 겹치면 바로 다음 학년(군)끼리만 잇는다."""
    early = standard("a", "길이를 잰다.", "초등학교 1~2학년", "도형과 측정", ("ci:1",))
    next_ = standard("b", "길이를 비교한다.", "초등학교 3~4학년", "도형과 측정", ("ci:1",))
    far = standard("c", "길이를 비교한다.", "중학교 1~3학년", "도형과 측정", ("ci:1",))
    assert bg.candidate(early, next_, index_of(early, next_, far)) is not None
    assert bg.candidate(early, far, index_of(early, next_, far)) is None


def test_area_name_word_bridges_areas():
    """영역 이름이 바뀌는 곳(중학교 → 고등학교)에서는 영역 이름에 든 드문 낱말(확률)을 강한 근거로 본다."""
    middle = standard("a", "확률을 구한다.", "중학교 1~3학년", "자료와 가능성", ("ci:1",))
    high = standard("b", "확률을 설명한다.", "고등학교 선택 과목", "확률", category="일반선택")
    unrelated = standard("c", "확률을 설명한다.", "고등학교 선택 과목", "통계", category="일반선택")
    assert bg.candidate(middle, high, index_of(middle, high, unrelated)) is not None
    assert bg.candidate(middle, unrelated, index_of(middle, high, unrelated)) is None


def test_high_school_electives_have_two_levels():
    assert bg.level_of("고등학교 선택 과목", "일반선택") < bg.level_of("고등학교 선택 과목", "진로선택") == bg.level_of("고등학교 선택 과목", "융합선택")
    assert bg.level_of("고등학교 공통 과목", "공통") < bg.level_of("고등학교 선택 과목", "일반선택")
    assert bg.level_label("고등학교 선택 과목", "진로선택") == "고등학교 선택 과목(진로선택)" and bg.level_label("중학교 1~3학년", "공통") == "중학교 1~3학년"


def test_measured_quantity_rule():
    """같은 양이거나 한쪽에 양이 없으면 caution 없음. 양이 서로 다르면 caution 이 붙고 auto 가 아니다."""
    length = standard("a", "길이의 덧셈과 뺄셈을 할 수 있다.", "초등학교 1~2학년", "도형과 측정", ("ci:1",))
    weight = standard("b", "무게의 덧셈과 뺄셈을 할 수 있다.", "초등학교 3~4학년", "도형과 측정", ("ci:1",))
    length2 = standard("c", "길이의 덧셈과 뺄셈을 할 수 있다.", "초등학교 3~4학년", "도형과 측정", ("ci:1",))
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
    early = standard("a", "용액을 관찰한다.", "초등학교 5~6학년", "용해와 물")
    late = standard("b", "용액을 분류한다.", "중학교 1~3학년", "물질의 특성")
    terms = {item.id: bg.terms_of(item.statement) for item in (early, late)}
    index = (terms, {"용액": 6.0})
    assert bg.candidate(early, late, index) is not None
    assert bg.candidate(early, late, index, bg.GroupRules(cross_min_terms=2)) is None
    both = standard("c", "용액과 용질을 관찰한다.", "초등학교 5~6학년", "용해와 물")
    both_late = standard("d", "용액과 용질을 분류한다.", "중학교 1~3학년", "물질의 특성")
    terms = {item.id: bg.terms_of(item.statement) for item in (both, both_late)}
    assert bg.candidate(both, both_late, (terms, {"용액": 3.0, "용질": 3.0}), bg.GroupRules(cross_min_terms=2)) is not None


def test_single_term_does_not_jump_far():
    """낱말 하나로는(강한 낱말이어도) single_term_max_gap 단계까지만 건너뛴다 (초등학교 3~4학년 자치 → 진로선택 사적 자치)."""
    rules = bg.GroupRules(single_term_max_gap=3)
    elementary = standard("a", "위상변화를 관찰한다.", "초등학교 3~4학년", "밤하늘")
    middle = standard("b", "위상변화를 관찰한다.", "중학교 1~3학년", "태양계")
    elective = standard("c", "위상변화를 추론한다.", "고등학교 선택 과목", "천체", category="진로선택")
    index = index_of(elementary, middle, elective)
    assert bg.candidate(elementary, elective, index) is not None
    assert bg.candidate(elementary, elective, index, rules) is None
    assert bg.candidate(middle, elective, index, rules) is not None


def test_strong_term_threshold_per_group():
    """강한 낱말의 드묾 기준을 올리면, 그보다 흔한 세 글자 낱말 하나로는 영역을 넘어 잇지 못한다."""
    early = standard("a", "자연환경을 조사한다.", "중학교 1~3학년", "아시아")
    late = standard("b", "자연환경을 탐구한다.", "고등학교 공통 과목", "문화와 다양성")
    terms = {item.id: bg.terms_of(item.statement) for item in (early, late)}
    index = (terms, {"자연환경": 3.7})
    assert bg.candidate(early, late, index) is not None
    assert bg.candidate(early, late, index, bg.GroupRules(strong_term_idf=4.0)) is None
    area_word = standard("c", "조선을 탐구한다.", "고등학교 공통 과목", "조선의 성립")
    early2 = standard("d", "조선을 조사한다.", "중학교 1~3학년", "옛 사람들")
    terms = {item.id: bg.terms_of(item.statement) for item in (early2, area_word)}
    assert bg.candidate(early2, area_word, (terms, {"조선": 3.85})) is not None
    assert bg.candidate(early2, area_word, (terms, {"조선": 3.85}), bg.GroupRules(area_term_idf=3.9)) is None


def explained(code: str, statement: str, grade: str, explanation: str, area: str = "x", ideas: tuple[str, ...] = ()) -> bg.Standard:
    return bg.Standard(code, code, statement, "수학", "수학", area, grade, frozenset(ideas), "", explanation)


def rules_of_edges(edges: list[dict]) -> dict[tuple[str, str], str]:
    return {(edge["from"], edge["to"]): edge.get("rule", "") for edge in edges}


def test_phrase_is_one_term():
    """'경우의 수'는 띄어 써도 한 낱말이다 ('수'는 한 글자라 버려지고 '경우'만 남는 것을 막는다)."""
    assert "경우의수" in bg.terms_of("경우의 수를 구한다.", phrases=("경우의 수",))
    assert "경우의수" not in bg.terms_of("경우의 수를 구한다.")


def test_explanation_rule_links_a_term_used_only_in_the_later_explanation():
    """해설 낱말 규칙: 후속의 해설이 선수 문장의 드문 낱말을 쓴다. 문장끼리는 겹치는 낱말이 없다."""
    early = explained("a1", "평균을 구한다.", "초등학교 5~6학년", "", "자료", ("ci:1",))
    late = explained("b1", "대푯값을 구한다.", "중학교 1~3학년", "초등학교에서 학습한 평균을 바탕으로 한다.", "자료", ("ci:1",))
    filler = [explained(f"z{n}", f"낱말{n}을 안다.", "초등학교 1~2학년", "") for n in range(40)]
    edges = bg.build_group([early, late, *filler], bg.GroupRules(use_sequence=False))
    assert rules_of_edges(edges) == {("a1", "b1"): bg.RULE_EXPLANATION}
    assert edges[0]["method"] == "needs_review"
    assert {"type": "shared_term", "text": "평균", "note": bg.NOTE_EXPLANATION} in edges[0]["evidence"]
    assert bg.build_group([early, late, *filler], bg.GroupRules(use_sequence=False, use_explanations=False)) == []
    stop = bg.GroupRules(use_sequence=False, explanation_stopwords=frozenset({"평균"}))
    assert bg.build_group([early, late, *filler], stop) == []
    same_only = bg.GroupRules(use_sequence=False, explained_same_domain_only=True)
    other = explained("b1", late.statement, "중학교 1~3학년", late.explanation, "다른 영역", ("ci:9",))
    assert bg.build_group([early, other, *filler], same_only) == []
    two = bg.GroupRules(use_sequence=False, explained_min_terms=2)
    assert bg.build_group([early, late, *filler], two) == []


def test_core_idea_rule_links_a_concept_chain_without_a_shared_word():
    """핵심 아이디어 낱말 규칙: 같은 핵심 아이디어에 붙은 두 성취기준이 그 문장의 낱말을 한쪽씩 쓴다."""
    ideas = {"ci:1": "함수는 대응 관계를 나타내며 비례 관계를 포함한다."}
    ratio = standard("a1", "비례식을 안다.", "초등학교 5~6학년", "변화", ("ci:1",))
    match = standard("a2", "대응 관계를 표로 나타낸다.", "초등학교 5~6학년", "변화", ("ci:1",))
    direct = standard("b1", "정비례를 안다.", "중학교 1~3학년", "변화", ("ci:1",))
    function = standard("b2", "함수의 개념을 안다.", "중학교 1~3학년", "변화", ("ci:1",))
    unrelated = standard("b3", "함수의 개념을 안다.", "중학교 1~3학년", "변화", ("ci:9",))
    rules = bg.GroupRules(use_core_ideas=True, use_sequence=False)
    edges = bg.build_group([ratio, match, direct, function, unrelated], rules, ideas)
    found = rules_of_edges(edges)
    assert found[("a1", "b1")] == found[("a2", "b2")] == found[("b1", "b2")] == bg.RULE_CORE_IDEA
    assert not any("b3" in pair for pair in found)
    by_pair = {(edge["from"], edge["to"]): edge for edge in edges}
    assert {"type": "shared_core_idea", "text": "ci:1", "note": "비례 → 비례"} in by_pair[("a1", "b1")]["evidence"]
    assert {"type": "shared_core_idea", "text": "ci:1", "note": "대응 → 함수"} in by_pair[("a2", "b2")]["evidence"]
    assert all(edge["method"] == "needs_review" for edge in edges)
    assert bg.build_group([ratio, match, direct, function], bg.GroupRules(use_sequence=False), ideas) == []
    stop = bg.GroupRules(use_core_ideas=True, use_sequence=False, idea_stopwords=frozenset({"비례", "대응", "함수"}))
    assert bg.build_group([ratio, match, direct, function], stop, ideas) == []


def test_unit_rule_needs_the_two_units_to_share_another_term():
    """영역(단원) 낱말 규칙: 드문 낱말 하나 + 두 단원의 다른 성취기준끼리 함께 쓰는 드문 낱말."""
    def science(code: str, statement: str, grade: str, area: str) -> bg.Standard:
        return bg.Standard(code, code, statement, "과학", "과학", area, grade, frozenset())
    light = science("a1", "빛의 반사를 관찰한다.", "초등학교 5~6학년", "빛과 렌즈")
    lens = science("a2", "볼록렌즈를 관찰한다. 렌즈를 쓴다.", "초등학교 5~6학년", "빛과 렌즈")
    wave = science("b1", "반사의 원리를 표현한다.", "중학교 1~3학년", "빛과 파동")
    mirror = science("b2", "렌즈로 상을 만든다.", "중학교 1~3학년", "빛과 파동")
    weather = science("c1", "반사의 원리를 표현한다.", "중학교 1~3학년", "날씨")
    filler = [science(f"z{n}", f"낱말{n}을 안다.", "초등학교 1~2학년", f"영역{n}") for n in range(200)]
    rules = bg.GroupRules(cross_min_terms=2, use_units=True, use_sequence=False)
    edges = bg.build_group([light, lens, wave, mirror, weather, *filler], rules)
    found = rules_of_edges(edges)
    assert found.get(("a1", "b1")) == bg.RULE_UNIT and ("a1", "c1") not in found
    edge = next(edge for edge in edges if (edge["from"], edge["to"]) == ("a1", "b1"))
    assert {"type": "shared_term", "text": "렌즈", "note": bg.NOTE_UNIT} in edge["evidence"] and edge["method"] == "needs_review"
    off = bg.GroupRules(cross_min_terms=2, use_sequence=False)
    assert ("a1", "b1") not in rules_of_edges(bg.build_group([light, lens, wave, mirror, weather, *filler], off))
    stop = bg.GroupRules(cross_min_terms=2, use_units=True, use_sequence=False, unit_stopwords=frozenset({"반사"}))
    assert ("a1", "b1") not in rules_of_edges(bg.build_group([light, lens, wave, mirror, weather, *filler], stop))


def test_sequence_rule_links_earlier_code_to_later_code_in_the_same_unit():
    """같은 학년(군) 안 코드 순서 규칙: 같은 과목·영역에서 앞 코드 → 뒤 코드. 일반 → 특수(함수 → 일차함수)는 낱말 하나로도 잇는다."""
    general = standard("a1", "함수의 개념을 안다.", "중학교 1~3학년", "변화", ("ci:1",))
    special = standard("a2", "일차함수의 뜻을 안다.", "중학교 1~3학년", "변화", ("ci:1",))
    elsewhere = standard("a3", "일차함수의 뜻을 안다.", "중학교 1~3학년", "도형", ("ci:1",))
    filler = [standard(f"z{n}", f"낱말{n}을 안다.", "초등학교 1~2학년") for n in range(40)]
    edges = bg.build_group([general, special, elsewhere, *filler])
    assert rules_of_edges(edges) == {("a1", "a2"): bg.RULE_SEQUENCE}
    assert {"type": "grade_order", "text": "중학교 1~3학년 → 중학교 1~3학년", "note": bg.NOTE_SEQUENCE} in edges[0]["evidence"]
    assert edges[0]["method"] == "needs_review"
    assert bg.build_group([general, special, *filler], bg.GroupRules(use_sequence=False)) == []
    assert bg.build_group([general, special, *filler], bg.GroupRules(sequence_min_terms=2)) == []


def test_sequence_rule_drops_parallel_and_common_single_terms():
    index_words = {"길이": 2.0, "덧셈": 4.0, "무게": 4.0, "시간": 4.0, "직선": 2.0, "그래프": 4.0}
    def pair(first: str, second: str) -> tuple[bg.Candidate, bg.Index]:
        a, b = standard("a1", first, "중학교 1~3학년", "변화", ("ci:1",)), standard("a2", second, "중학교 1~3학년", "변화", ("ci:1",))
        terms = {item.id: bg.terms_of(item.statement) for item in (a, b)}
        index = (terms, index_words)
        return bg.candidate(a, b, index), index
    parallel, index = pair("시간의 덧셈을 한다.", "무게의 덧셈을 한다.")
    assert not bg.sequence_worthy(parallel, index, bg.DEFAULT_RULES)  # 측정 대상이 다르면 나란한 내용
    rare, index = pair("그래프를 그린다.", "그래프를 해석한다.")
    assert bg.sequence_worthy(rare, index, bg.DEFAULT_RULES)
    assert not bg.sequence_worthy(rare, index, bg.GroupRules(sequence_stopwords=frozenset({"그래프"})))
    index_words["그래프"] = 3.0
    common, index = pair("그래프를 그린다.", "그래프를 해석한다.")
    assert not bg.sequence_worthy(common, index, bg.DEFAULT_RULES)  # 흔한 낱말 하나로는 잇지 않는다


def test_read_core_ideas():
    ideas = bg.read_core_ideas()
    assert all(isinstance(key, str) and isinstance(value, str) and value for key, value in ideas.items()) and len(ideas) > 50


def test_cross_subject_edges_are_separate_and_point_up_the_grades():
    """과목 사이 연결: 다른 교과(군)끼리, 낮은 학년(군) → 높은 학년(군), relation cross_subject, 모두 needs_review."""
    inside = {(edge["from"], edge["to"]) for edge in EDGES}
    seen = set()
    for edge in CROSS:
        source, target = STANDARDS[edge["from"]], STANDARDS[edge["to"]]
        assert source["subjectGroup"] != target["subjectGroup"]
        assert (source["subjectGroup"], target["subjectGroup"]) in bg.CROSS_BRIDGES
        assert bg.GRADE_ORDER[source["gradeGroup"]] < bg.GRADE_ORDER[target["gradeGroup"]], edge
        assert edge["relation"] == bg.CROSS_RELATION and edge["method"] == "needs_review" and "rule" not in edge
        assert 0 < edge["confidence"] <= 1
        pair = (edge["from"], edge["to"])
        assert pair not in seen and pair not in inside
        seen.add(pair)
    assert all(edge["relation"] == "prerequisite" for edge in EDGES)
    pairs = Counter(f'{STANDARDS[edge["from"]]["subjectGroup"]} → {STANDARDS[edge["to"]]["subjectGroup"]}' for edge in CROSS)
    assert GRAPH["crossSubjectCounts"] == {"edges": len(CROSS), "pairs": dict(sorted(pairs.items()))}
    assert GRAPH["crossSubjectCounts"]["pairs"] == {
        "과학 → 수학": 2, "국어 → 과학": 2, "국어 → 수학": 1, "국어 → 영어": 39, "사회 → 수학": 6, "수학 → 과학": 9, "수학 → 사회": 4,
    }


def test_cross_subject_evidence_is_in_the_official_text():
    """다리 낱말이 선수 문장에 있고, 후속의 문장(note 없음)이나 해설(note)에 있다. 다리 낱말 목록에 든 낱말이다."""
    for edge in CROSS:
        source, target = STANDARDS[edge["from"]], STANDARDS[edge["to"]]
        shared, order = edge["evidence"]
        assert shared["type"] == "shared_term" and order["type"] == "grade_order"
        words = [entry.split("@")[0] for entry in bg.CROSS_BRIDGES[(source["subjectGroup"], target["subjectGroup"])]]
        assert shared["text"] in words
        assert shared["text"] in squash(source["statement"]), edge
        if shared.get("note") == bg.NOTE_EXPLANATION:
            assert shared["text"] in squash(target["explanation"]) and shared["text"] not in squash(target["statement"]), edge
        else:
            assert "note" not in shared and shared["text"] in squash(target["statement"]), edge
        expected = [bg.level_label(item["gradeGroup"], item["category"]) for item in (source, target)]
        assert order == {"type": "grade_order", "text": " → ".join(expected)}


def test_judged_cross_subject_links():
    found = {(edge["from"], edge["to"]): edge["evidence"][0] for edge in CROSS}
    for source, target, term, explained in CROSS_LINKS:
        expected = {"type": "shared_term", "text": term, **({"note": bg.NOTE_EXPLANATION} if explained else {})}
        assert found.get((source, target)) == expected, (source, target)
    assert not set(found) & set(CROSS_WRONG)


def subject(code: str, statement: str, group: str, grade: str, area: str = "x", explanation: str = "") -> bg.Standard:
    return bg.Standard(code, code, statement, group, group, area, grade, frozenset(), "", explanation)


def test_cross_subject_rule(monkeypatch):
    monkeypatch.setattr(bg, "CROSS_BRIDGES", {("수학", "과학"): ("그래프", "막대그래프", "평균@탐구")})
    math = [
        subject("m1", "자료를 막대그래프로 나타낸다.", "수학", "초등학교 3~4학년"),
        subject("m2", "자료를 띠그래프로 나타낸다.", "수학", "초등학교 5~6학년"),
        subject("m3", "자료를 적절한 그래프로 나타낸다.", "수학", "초등학교 5~6학년"),
        subject("m4", "함수의 그래프를 그린다.", "수학", "중학교 1~3학년"),
        subject("m5", "평균을 구한다.", "수학", "초등학교 5~6학년"),
    ]
    science = [
        subject("s1", "운동을 그래프로 나타낸다.", "과학", "중학교 1~3학년"),
        subject("s2", "온도 변화를 설명한다.", "과학", "중학교 1~3학년", explanation="시간-온도 그래프를 활용한다."),
        subject("s3", "자료를 정리한다.", "과학", "고등학교 선택 과목", explanation="막대그래프, 분산형 그래프 등을 쓴다."),
        subject("s4", "평균 기온을 조사한다.", "과학", "고등학교 선택 과목", "탐구"),
        subject("s5", "평균 속력을 구한다.", "과학", "고등학교 선택 과목", "운동"),
        subject("s6", "물체를 관찰한다.", "과학", "초등학교 3~4학년"),
    ]
    edges = bg.cross_subject_edges(math + science, ("수학", "과학"))
    found = {(edge["from"], edge["to"]): edge for edge in edges}
    # 같은 학년(군)의 m4 는 잇지 않고, 그래프를 따로 쓴 m3 만 (띠그래프만 쓴 m2 는 뺌). 좁은 낱말(막대그래프)로 이어지면 넓은 낱말로 또 잇지 않는다.
    assert set(found) == {("m3", "s1"), ("m3", "s2"), ("m1", "s3"), ("m5", "s4")}
    assert found[("m3", "s1")]["evidence"] == [{"type": "shared_term", "text": "그래프"}, {"type": "grade_order", "text": "초등학교 5~6학년 → 중학교 1~3학년"}]
    assert found[("m3", "s2")]["evidence"][0] == {"type": "shared_term", "text": "그래프", "note": bg.NOTE_EXPLANATION}
    assert found[("m1", "s3")]["evidence"][0]["text"] == "막대그래프"
    assert all(edge["relation"] == "cross_subject" and edge["method"] == "needs_review" for edge in edges)
    assert bg.cross_subject_edges(math, ("수학", "과학")) == []  # 한쪽 교과(군)가 없으면 잇지 않는다


def test_cross_subject_bridge_must_be_used_first_by_the_earlier_subject(monkeypatch):
    """후속 교과(군)가 먼저(또는 같은 학년(군)에) 쓰는 낱말은 선수 개념으로 볼 수 없어 생성기가 멈춘다."""
    monkeypatch.setattr(bg, "CROSS_BRIDGES", {("수학", "과학"): ("통계",)})
    math = [subject("m1", "통계를 활용한다.", "수학", "중학교 1~3학년")]
    science = [subject("s1", "통계 자료를 조사한다.", "과학", "초등학교 5~6학년"), subject("s2", "통계를 해석한다.", "과학", "고등학교 선택 과목")]
    with pytest.raises(SystemExit, match="통계"):
        bg.cross_subject_edges(math + science, ("수학", "과학"))


def test_main_check_and_write(tmp_path, capsys):
    out = tmp_path / "graph.json"
    assert bg.main(["--check", "--out", str(out)]) == 1
    assert bg.main(["--out", str(out)]) == 0 and "과목 사이" in capsys.readouterr().out
    assert bg.main(["--check", "--out", str(out)]) == 0
    assert out.read_text(encoding="utf-8") == bg.OUT.read_text(encoding="utf-8")
