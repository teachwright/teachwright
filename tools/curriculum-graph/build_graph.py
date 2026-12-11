"""성취기준 데이터만으로 학년(군)·학교급 사이 선수학습 그래프를 만든다.

쓰는 곳: docs/superpowers/specs/2026-12-11-curriculum-graph-design.md 의 "다시 만드는 법". 표준 라이브러리만 쓴다.

    python -I tools/curriculum-graph/build_graph.py            # 만들어 저장
    python -I tools/curriculum-graph/build_graph.py --check    # 저장된 파일과 같은지만 확인

입력은 data/kr/2022/standards.json(고시 원문) 하나다. 다른 그래프·학습맵 자료는 쓰지 않는다.
같은 입력이면 늘 같은 출력이 나온다 (시각·난수 없음, 정렬 고정).

연결 규칙 (자세한 이유는 설계 문서)
- 같은 교과(군) 안에서, 낮은 학년(군) 성취기준 A → 높은 학년(군) 성취기준 B 로만 잇는다 (순환·자기 연결이 생길 수 없다).
- A 와 B 의 성취기준 문장에 함께 나오는 내용 낱말(공유 핵심어)이 있어야 한다. 낱말마다 그 교과(군)에서의 드묾(IDF)을 더해 점수로 쓴다.
- B 마다 점수 기준을 넘는 A 중 가장 가까운 학년(군)의 것만, 점수 높은 순으로 몇 개만 남긴다 (먼 학년으로 건너뛰는 중복 연결을 줄인다).
- method: 같은 영역(또는 같은 핵심 아이디어)이면서 점수가 충분하면 auto, 아니면 needs_review. reviewed 는 사람이 검수한 것만 (지금은 없음).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "kr" / "2022"
STANDARDS = DATA / "standards.json"
OUT = DATA / "graph" / "prerequisites.json"

RULES_VERSION = 1
SCHEMA_VERSION = 1
# 그래프를 만드는 교과(군). 수학부터 만들고 품질을 본 뒤 넓힌다 (설계 문서 "넓히는 순서").
SUBJECT_GROUPS: tuple[str, ...] = ("수학",)

GRADE_ORDER = {"초1-2": 0, "초3-4": 1, "초5-6": 2, "중1-3": 3, "고공통": 4, "고선택": 5}
MAX_PREREQUISITES = 3      # 성취기준 하나에 남기는 선수 연결 수 상한
MIN_SCORE = 2.5            # 같은 영역(핵심 아이디어)끼리: 이 점수(공유 핵심어 IDF 합)보다 낮으면 잇지 않는다
CROSS_MIN_SCORE = 4.5      # 다른 영역끼리: 더 높은 점수를 요구한다 (학교급이 바뀌면 영역 이름이 달라지므로 막지는 않는다)
AUTO_SCORE = 4.0           # 같은 영역이어도 이 점수는 넘어야 auto
MAX_DF_RATIO = 0.08        # 교과(군) 성취기준의 8% 넘게 나오는 낱말은 흔한 말로 보고 버린다
MIN_TERM_LENGTH = 2

# 조사·어미. 낱말 끝에서 가장 긴 것 하나만 뗀다.
PARTICLES = sorted(
    "에서는 으로써 으로서 에서의 에서 으로 에게 까지 부터 과의 와의 이나 에는 에도 와는 과는 이라 라는 이란 란 "
    "의 을 를 은 는 이 가 에 와 과 로 도 만 나 들".split(),
    key=len, reverse=True,
)
# 낱말 끝이 이렇게 끝나면 풀이말(동사·형용사)로 보고 버린다.
VERB_ENDINGS = (
    "다", "고", "며", "여", "한", "할", "된", "면", "록", "게", "지", "기", "함", "서", "니", "어", "아", "해",
    "하", "되", "있", "없", "적", "인", "운", "른", "던", "런", "울", "용", "써", "낸", "린", "친", "난",
)
# 교과와 상관없이 자주 나오는 말 (학습 활동·태도). 내용 근거가 되지 못한다.
STOPWORDS = frozenset(
    "이해 설명 해결 활용 문제 상황 의미 성질 방법 원리 개념 필요성 인식 다양 실생활 탐구 표현 이용 관계 과정 결과 "
    "생활 그것 이를 대한 통하여 통해 사용 경험 태도 가치 흥미 관심 자신 주변 사례 활동 유용성 비교 분석 판단 "
    "조사 수행 적용 사회 상호 여러 가지 기본 간단 범위 경우 구성 특징 종류 차이 변화 기준 요소 내용 중심 "
    "알고 알아 이상 이하 하나 서로 각각 정도 대해 대하여 관련 바탕 토대 근거 측면 영역 공학 도구 계산기 "
    "수학 수학적 수학의 문제해결 의사소통 추론 정보 처리 문화 학습 주제 맥락 실제 의사 결정 "
    "조건 사이 계산 자리 그릴 나타낼 만들 구할 정리 직무 목적 적합 합리 특성 파악 모양 크기 위치 활용성 "
    "방법과 뜻과 원리와 의미와 계산과 상황에서 실생활과 생활에서 법칙".split()
)


@dataclass(frozen=True)
class Standard:
    id: str
    code: str
    statement: str
    subject_group: str
    subject: str
    area: str
    grade_group: str
    core_ideas: frozenset[str]

    @property
    def rank(self) -> int:
        return GRADE_ORDER[self.grade_group]


def read_standards(path: Path = STANDARDS) -> list[Standard]:
    items = json.loads(path.read_text(encoding="utf-8"))["items"]
    return [
        Standard(
            id=item["id"], code=item["code"], statement=item["statement"], subject_group=item["subjectGroup"],
            subject=item["subject"], area=item.get("area") or "", grade_group=item["gradeGroup"],
            core_ideas=frozenset(item.get("coreIdeaIds") or ()),
        )
        for item in items
    ]


TOKEN = re.compile(r"[가-힣A-Za-z0-9Ⅰ-Ⅻ]+")


def stem(token: str) -> str | None:
    """낱말 하나에서 조사를 떼고, 풀이말·짧은 말이면 None."""
    for particle in PARTICLES:
        if token.endswith(particle) and len(token) > len(particle):
            if len(token) - len(particle) < MIN_TERM_LENGTH:
                return None  # 수를·각을 처럼 조사를 떼면 한 글자만 남는 낱말
            token = token[: -len(particle)]
            break
    if len(token) < MIN_TERM_LENGTH or any(ch.isdigit() for ch in token) or token.endswith(VERB_ENDINGS):
        return None
    return None if token in STOPWORDS else token


def terms_of(statement: str) -> frozenset[str]:
    return frozenset(term for term in (stem(token) for token in TOKEN.findall(statement)) if term)


def squash(text: str) -> str:
    return re.sub(r"\s+", "", text)


@dataclass(frozen=True)
class Candidate:
    source: Standard
    target: Standard
    terms: tuple[str, ...]
    score: float


def sub_terms(term: str, vocabulary: dict[str, float]) -> set[str]:
    """낱말과, 그 안에 든 다른 낱말들 (일차함수 → 일차함수·함수). 어휘(그 교과에서 따로 쓰인 낱말)에 있는 것만."""
    return {
        term[start:end] for start in range(len(term)) for end in range(start + MIN_TERM_LENGTH, len(term) + 1)
        if term[start:end] in vocabulary
    }


def shared_terms(a: Standard, b: Standard, terms: dict[str, frozenset[str]], idf: dict[str, float]) -> tuple[str, ...]:
    """두 성취기준 문장의 내용 낱말(합성어 속 낱말 포함) 가운데 양쪽에 다 있는 것 (예: 일차함수·이차함수 → 함수)."""
    side_a = set().union(*(sub_terms(term, idf) for term in terms[a.id])) if terms[a.id] else set()
    side_b = set().union(*(sub_terms(term, idf) for term in terms[b.id])) if terms[b.id] else set()
    # 양쪽 다 합성어 속에만 있으면 버린다 (미지수·지수법칙 → 지수, 항등식·부등식 → 등식 같은 우연한 겹침).
    found = {term for term in side_a & side_b if term in terms[a.id] or term in terms[b.id]}
    # 더 긴 공유 낱말에 들어 있는 짧은 낱말은 겹쳐 세지 않는다 (일차방정식 이 있으면 방정식 은 뺌).
    return tuple(sorted(term for term in found if not any(term != other and term in other for other in found)))


def term_idf(standards: list[Standard], terms: dict[str, frozenset[str]]) -> dict[str, float]:
    df = Counter(term for item in standards for term in terms[item.id])
    total = len(standards)
    limit = max(2, int(total * MAX_DF_RATIO))
    return {term: round(math.log(total / count), 4) for term, count in df.items() if count <= limit}


def evidence_of(candidate: Candidate) -> list[dict[str, str]]:
    a, b = candidate.source, candidate.target
    evidence = [{"type": "shared_term", "text": term} for term in candidate.terms]
    if a.area and a.area == b.area:
        evidence.append({"type": "same_area", "text": a.area})
    for idea in sorted(a.core_ideas & b.core_ideas):
        evidence.append({"type": "shared_core_idea", "text": idea})
    evidence.append({"type": "grade_order", "text": f"{a.grade_group} → {b.grade_group}"})
    return evidence


def same_domain(a: Standard, b: Standard) -> bool:
    """같은 영역이거나 같은 핵심 아이디어를 가리키는가."""
    return bool(a.area and a.area == b.area) or bool(a.core_ideas & b.core_ideas)


def method_of(candidate: Candidate) -> str:
    strong = same_domain(candidate.source, candidate.target) and candidate.score >= AUTO_SCORE
    return "auto" if strong else "needs_review"


def candidates_in(sources: list[Standard], target: Standard, terms: dict[str, frozenset[str]], idf: dict[str, float]) -> list[Candidate]:
    """한 학년(군)에서 target 의 선수 후보. 같은 영역 후보가 있으면 그것만, 없으면 다른 영역 후보를 더 높은 기준으로."""
    near: list[Candidate] = []
    cross: list[Candidate] = []
    for source in sources:
        shared = shared_terms(source, target, terms, idf)
        score = round(sum(idf[term] for term in shared), 4)
        if same_domain(source, target):
            if score >= MIN_SCORE:
                near.append(Candidate(source, target, shared, score))
        elif score >= CROSS_MIN_SCORE:
            cross.append(Candidate(source, target, shared, score))
    return sorted(near or cross, key=lambda c: (-c.score, c.source.id))[:MAX_PREREQUISITES]


def build_group(standards: list[Standard]) -> list[dict[str, object]]:
    """한 교과(군)의 간선. 입력 순서와 상관없이 같은 결과가 나오게 정렬한다."""
    terms = {item.id: terms_of(item.statement) for item in standards}
    idf = term_idf(standards, terms)
    by_rank: dict[int, list[Standard]] = defaultdict(list)
    for item in standards:
        by_rank[item.rank].append(item)
    edges: list[dict[str, object]] = []
    for target in sorted(standards, key=lambda item: item.id):
        chosen: list[Candidate] = []
        for rank in sorted((r for r in by_rank if r < target.rank), reverse=True):
            chosen = candidates_in(by_rank[rank], target, terms, idf)
            if chosen:
                break
        for candidate in chosen:
            edges.append({
                "from": candidate.source.id,
                "to": target.id,
                "relation": "prerequisite",
                "method": method_of(candidate),
                "confidence": round(min(1.0, candidate.score / (2 * AUTO_SCORE)), 2),
                "evidence": evidence_of(candidate),
            })
    return sorted(edges, key=lambda edge: (str(edge["from"]), str(edge["to"])))


def build(standards: list[Standard], groups: tuple[str, ...] = SUBJECT_GROUPS) -> dict[str, object]:
    edges: list[dict[str, object]] = []
    counts: dict[str, dict[str, int]] = {}
    for group in groups:
        members = [item for item in standards if item.subject_group == group]
        if not members:
            raise SystemExit(f"교과(군) '{group}' 의 성취기준이 없습니다.")
        group_edges = build_group(members)
        edges.extend(group_edges)
        methods = Counter(str(edge["method"]) for edge in group_edges)
        counts[group] = {
            "nodes": len(members), "edges": len(group_edges),
            "auto": methods["auto"], "needs_review": methods["needs_review"], "reviewed": methods["reviewed"],
        }
    return {
        "schemaVersion": SCHEMA_VERSION,
        "frameworkId": "k-curriculum-2022",
        "kind": "prerequisiteGraph",
        "rulesVersion": RULES_VERSION,
        "generator": "tools/curriculum-graph/build_graph.py",
        "notice": "성취기준 원문(고시)의 공유 핵심어·영역·학년(군) 순서로 규칙에 따라 자동으로 만든 참고용 연결입니다. 사람 검수 전이며, 수업 설계 판단은 교사가 합니다.",
        "methods": {
            "auto": "규칙으로 자동 연결 (같은 영역·핵심 아이디어 + 공유 핵심어 점수 충분)",
            "needs_review": "규칙상 약한 연결. 사람 검수 필요 (다른 영역이거나 공유 핵심어 점수 낮음)",
            "reviewed": "사람이 검수한 연결",
        },
        "subjectGroups": list(groups),
        "counts": counts,
        "edges": edges,
    }


def render(graph: dict[str, object]) -> str:
    return json.dumps(graph, ensure_ascii=False, indent=1) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="성취기준 선수학습 그래프를 만든다.")
    parser.add_argument("--check", action="store_true", help="저장된 파일과 같은지만 확인")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    text = render(build(read_standards()))
    if args.check:
        same = args.out.exists() and args.out.read_text(encoding="utf-8") == text
        print("같음" if same else f"다름: {args.out} 를 다시 만드세요.")
        return 0 if same else 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8", newline="\n")
    print(f"저장: {args.out} (간선 {len(json.loads(text)['edges'])}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
