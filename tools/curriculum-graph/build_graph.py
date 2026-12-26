"""성취기준 데이터만으로 학년(군)·학교급 사이 선수학습 그래프를 만든다.

쓰는 곳: docs/superpowers/specs/2026-12-11-curriculum-graph-design.md 의 "다시 만드는 법". 표준 라이브러리만 쓴다.

    python -I tools/curriculum-graph/build_graph.py            # 만들어 저장
    python -I tools/curriculum-graph/build_graph.py --check    # 저장된 파일과 같은지만 확인

입력은 data/kr/2022/standards.json(고시 원문: 성취기준 문장·해설)과 core-ideas.json(핵심 아이디어 문장)이다.
다른 그래프·학습맵 자료는 쓰지 않는다.
같은 입력이면 늘 같은 출력이 나온다 (시각·난수 없음, 정렬 고정).

연결 규칙 (자세한 이유는 설계 문서)
- 같은 교과(군) 안에서, 낮은 학년(군) 성취기준 A → 높은 학년(군) 성취기준 B 로 잇는다.
  같은 학년(군) 안에서는 같은 과목·영역의 코드 순서(앞 → 뒤)로만 잇는다 (4판). 그래서 순환·자기 연결이 생길 수 없다.
- A 와 B 의 성취기준 문장에 함께 나오는 내용 낱말(공유 핵심어)이 있어야 한다. 낱말마다 그 교과(군)에서의 드묾(IDF)을 더해 점수로 쓴다.
- B 마다 점수 기준을 넘는 A 중 가장 가까운 학년(군)의 것만, 점수 높은 순으로 몇 개만 남긴다 (먼 학년으로 건너뛰는 중복 연결을 줄인다).
  같은 영역(핵심 아이디어) 후보가 있는 학년(군)을 먼저 찾고, 없을 때만 다른 영역 후보를 쓴다.
- 고등학교 선택 과목은 일반선택 → 진로·융합선택 두 단계로 본다 (standards.json 의 category).
- 공유 낱말 가운데 하나는 두 문장 모두에 따로 쓰여야 한다. 같은 영역끼리는 한쪽 합성어의 중심어(뒤쪽)여도 된다
  (분수 ↔ 단위분수 는 받고, 최대 ↔ 최대공약수 처럼 앞쪽으로만 겹치거나 영역이 다른 등식 ↔ 부등식 은 버림).
- 그 낱말이 드문 세 글자 이상 낱말(이차방정식·다항식)이거나 한쪽 영역 이름에 든 낱말(확률·수열)이면
  영역이 달라도 같은 영역 기준으로 잇는다.
  그런 낱말 없이 하나만 겹치면 바로 다음 학년(군)끼리만 잇는다.
- 연결이 하나도 없는 성취기준은, 규칙을 넘었지만 상한에 밀린 후속 하나와 잇는다 (기준은 낮추지 않음, needs_review).
- 측정하는 양이 서로 다르면(길이의 덧셈 → 무게의 덧셈) 근거에 caution('측정 대상이 다름')을 남기고 auto 로 두지 않는다.
- method: 같은 영역(핵심 아이디어) + 바로 다음 학년(군) + 공유 낱말 둘 이상 + 점수 충분 + caution 없음이면 auto,
  아니면 needs_review. reviewed 는 사람이 검수한 것만 (지금은 없음).
- 교과(군)마다 성취기준을 쓰는 방식이 달라 흔한 말 목록과 몇몇 기준을 따로 둔다 (GROUP_RULES, 3판).
  다른 교과(군)는 다른 영역끼리 이을 때 강한 낱말이 없으면 공유 낱말이 둘 이상이어야 한다.

4판: 빈 곳 채우기 (위 "문장 규칙"으로 만든 간선은 그대로 두고, 아래 규칙으로 더한다. 더한 간선은 모두 needs_review 이고
간선에 rule 을, 근거에 note 를 적는다)
- explanation (해설 낱말): 후속 성취기준의 해설이 선수 성취기준 문장의 드문 낱말을 쓴다 ("초등학교에서 학습한 평균").
- core_idea (핵심 아이디어 낱말): 두 성취기준이 같은 핵심 아이디어에 붙어 있고, 그 핵심 아이디어 문장에 든 낱말을 한쪽씩 쓴다
  (비례식 → 정비례: "비례", 대응 → 함수: "대응 관계를 나타내는 함수"). 낱말 겹침이 없는 개념 사슬을 잇는다.
- unit (영역 낱말): 드문 낱말 하나만 겹치지만, 두 영역(단원)의 다른 성취기준끼리도 드문 낱말을 함께 쓴다 (과학·사회: 단원 대응).
- sequence (같은 학년(군) 안 코드 순서): 같은 과목·영역·학년(군) 안에서 낱말을 함께 쓰는 앞 코드 → 뒤 코드 (함수 → 일차함수).

4판: 과목 사이 연결 (crossSubjectEdges, relation 은 cross_subject, 모두 needs_review)
- 선수 교과(군)의 개념어(CROSS_BRIDGES 의 다리 낱말)를 후속 교과(군) 성취기준의 문장이나 해설이 쓴다
  (수학 '그래프' → 과학 "운동을 그래프로 나타내고", 과학 '속력' → 수학 정비례 해설 "속력과 거리").
- 낮은 학년(군) → 높은 학년(군)으로만 잇는다. 같은 학년(군)끼리는 어느 쪽이 먼저인지 데이터에 없어 잇지 않는다.
- 다리 낱말은 선수 교과(군)가 후속 교과(군)보다 먼저 쓰는 낱말이어야 한다 (아니면 생성기가 멈춘다).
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
CORE_IDEAS = DATA / "core-ideas.json"
OUT = DATA / "graph" / "prerequisites.json"

RULES_VERSION = 4
SCHEMA_VERSION = 1
# 그래프를 만드는 교과(군). 하나씩 더하며 표본을 읽어 품질을 본다 (설계 문서 "교과별 기록"). 교과(군)별 규칙은 GROUP_RULES.
SUBJECT_GROUPS: tuple[str, ...] = ("수학", "과학", "국어", "영어", "사회")

GRADE_ORDER = {"초등학교 1~2학년": 0, "초등학교 3~4학년": 1, "초등학교 5~6학년": 2, "중학교 1~3학년": 3, "고등학교 공통 과목": 4, "고등학교 선택 과목": 5}
# 고등학교 선택 과목 안에서는 일반선택(대수·미적분Ⅰ·확률과 통계) 다음에 진로·융합선택(미적분Ⅱ·기하·경제 수학 등)을 둔다.
# 2022 교육과정의 과목 구조(standards.json 의 category)를 그대로 따른다.
# 공통수학1 → 공통수학2 처럼 1과 2로 나뉜 고1 과목은 같은 영역 이름과 번호로 이어 배운다. 앞뒤 코드 순서로 잇도록 한 과목처럼 본다
PAIRED_COURSES = {f"{name}{n}": name for name in ("공통국어", "공통수학", "기본수학", "공통영어", "기본영어") for n in (1, 2)}
LATER_CATEGORIES = frozenset({"진로선택", "융합선택"})

MAX_PREREQUISITES = 3      # 성취기준 하나에 남기는 선수 연결 수 상한
MIN_SCORE = 2.5            # 같은 영역(핵심 아이디어)끼리: 이 점수(공유 핵심어 IDF 합)보다 낮으면 잇지 않는다
CROSS_MIN_SCORE = 5.0      # 다른 영역끼리: 더 높은 점수를 요구한다 (학교급이 바뀌면 영역 이름이 달라지므로 막지는 않는다)
AUTO_SCORE = 4.0           # 같은 영역이어도 이 점수는 넘어야 auto
STRONG_TERM_LENGTH = 3     # 이 길이·드묾 이상이고 두 문장 모두에 따로 쓰인 낱말(이차방정식·다항식)은
STRONG_TERM_IDF = 3.6      # 영역이 달라도 같은 영역 기준으로 잇는다 (방정식·그래프처럼 흔한 말은 빠짐)
AREA_TERM_IDF = 3.8        # 영역 이름에 든 낱말(확률·수열·행렬)도 이만큼 드물면 강한 근거 (방정식·함수는 빠짐)
AUTO_MAX_GRADE_GAP = 1     # auto 는 바로 다음 학년(군)끼리만 (건너뛰는 연결은 needs_review)
AUTO_MIN_TERMS = 2         # auto 는 공유 낱말이 둘 이상 (낱말 하나만 겹치면 needs_review)
MAX_DF_RATIO = 0.08        # 교과(군) 성취기준의 8% 넘게 나오는 낱말은 흔한 말로 보고 버린다
MIN_TERM_LENGTH = 2
# 측정하는 양. 두 성취기준이 서로 다른 양을 다루면(길이의 덧셈 → 무게의 덧셈) 같은 계산 줄기여도 엄밀한 선수 관계가
# 아니므로 auto 로 두지 않고 근거에 caution 을 남긴다 (조율 세션 결정).
# 4판에서 더한 규칙 (빈 곳 채우기). 모두 needs_review 이고, 간선의 rule 로 어느 규칙이 이었는지 밝힌다.
RULE_EXPLANATION = "explanation"  # 후속 성취기준의 해설이 선수 성취기준의 낱말을 쓴다 (평균 → 대푯값: "초등학교에서 학습한 평균")
RULE_CORE_IDEA = "core_idea"      # 같은 핵심 아이디어 문장에 든 낱말을 한쪽씩 쓴다 (대응 → 함수: "대응 관계를 나타내는 함수")
RULE_UNIT = "unit"                # 드문 낱말 하나를 함께 쓰고, 두 영역(단원)의 다른 성취기준끼리도 드문 낱말을 함께 쓴다 (단원 대응)
RULE_SEQUENCE = "sequence"        # 같은 과목·영역·학년(군) 안에서 코드 순서로 앞 → 뒤 (함수 → 일차함수)
# 그래프 머리말에 싣는 설명 (간선의 rule 값 → 뜻). rule 이 없는 간선은 성취기준 문장끼리 낱말이 겹친 연결이다.
RULE_NOTES = {
    RULE_EXPLANATION: "후속 성취기준의 해설이 선수 성취기준의 낱말을 쓴다",
    RULE_CORE_IDEA: "같은 핵심 아이디어 문장에 든 낱말을 한쪽씩 쓴다 (낱말이 달라도 이어지는 개념)",
    RULE_UNIT: "드문 낱말 하나를 함께 쓰고, 두 영역(단원)의 다른 성취기준끼리도 낱말을 함께 쓴다",
    RULE_SEQUENCE: "같은 과목·영역·학년(군) 안에서 낱말을 함께 쓰는 앞 코드 → 뒤 코드",
}
NOTE_EXPLANATION = "후속 성취기준 해설"
NOTE_UNIT = "같은 영역의 다른 성취기준"
NOTE_SEQUENCE = "같은 학년(군) 안 코드 순서"
UNIT_MAX = 2               # 영역(단원) 낱말 규칙으로 더하는 선수 연결 수 상한
EXPLAINED_MAX = 2          # 성취기준 하나에 해설 낱말 규칙으로 더하는 선수 연결 수 상한
IDEA_MAX = 2               # 핵심 아이디어 낱말 규칙으로 더하는 선수 연결 수 상한
SEQUENCE_MAX = 2           # 같은 학년(군) 안 코드 순서 규칙으로 더하는 선수 연결 수 상한
MEASURED_QUANTITIES = ("길이", "시각", "시간", "들이", "무게", "넓이", "부피", "각도")
DIFFERENT_QUANTITY = "측정 대상이 다름: "


@dataclass(frozen=True)
class GroupRules:
    """교과(군)마다 다르게 두는 규칙 값. 기본값은 수학(2판)과 같다. 값을 바꾼 이유는 설계 문서의 교과별 기록."""
    stopwords: frozenset[str] = frozenset()   # 그 교과(군)에서 내용 근거가 못 되는 흔한 말
    max_df_ratio: float = MAX_DF_RATIO        # 이 비율 넘게 나오는 낱말은 버린다
    cross_min_terms: int = 1                  # 강한 낱말 없이 다른 영역끼리 이을 때 필요한 공유 낱말 수
    strong_term_idf: float = STRONG_TERM_IDF  # 세 글자 이상 낱말이 강한 근거가 되는 드묾
    area_term_idf: float = AREA_TERM_IDF      # 영역 이름에 든 낱말이 강한 근거가 되는 드묾
    single_term_max_gap: int = 99             # 공유 낱말이 하나뿐일 때(강한 낱말이어도) 건너뛸 수 있는 단계 수
    phrases: tuple[str, ...] = ()             # 띄어 쓴 한 낱말 (경우의 수). 붙여서 한 낱말로 본다 (4판)
    # 4판 (빈 곳 채우기)
    use_explanations: bool = True             # 해설 낱말 규칙을 쓸지
    explained_term_idf: float = 3.6           # 해설 낱말 규칙에 쓰는 낱말의 드묾 하한
    explained_max_gap: int = 1                # 해설 낱말 규칙으로 건너뛸 수 있는 단계 수
    explained_min_terms: int = 1              # 해설 낱말 규칙에 필요한 근거 낱말 수 (해설 낱말 + 문장끼리 겹친 낱말)
    explained_same_domain_only: bool = False  # 해설 낱말 규칙을 같은 영역(핵심 아이디어)끼리만 쓸지
    explanation_stopwords: frozenset[str] = frozenset()  # 해설에서만 흔한 말 (개수·사물 …)
    use_core_ideas: bool = False              # 핵심 아이디어 낱말 규칙을 쓸지 (성취기준에 핵심 아이디어가 붙은 교과만)
    idea_stopwords: frozenset[str] = frozenset()  # 핵심 아이디어 문장에서 근거로 쓰지 않는 말
    use_units: bool = False                   # 영역(단원) 낱말 규칙을 쓸지 (영역이 단원 이름인 교과: 과학·사회)
    unit_term_idf: float = 3.6                # 그 규칙에 쓰는 낱말의 드묾 하한
    unit_stopwords: frozenset[str] = frozenset()  # 그 규칙에서 근거로 쓰지 않는 말
    use_sequence: bool = True                 # 같은 학년(군) 안 코드 순서 규칙을 쓸지
    sequence_term_idf: float = 3.6            # 그 규칙에서 낱말 하나로 이을 때 낱말의 드묾 하한
    sequence_stopwords: frozenset[str] = frozenset()  # 그 규칙에서 낱말 하나로는 근거가 못 되는 말
    sequence_min_terms: int = 1               # 그 규칙에 필요한 공유 낱말 수


# 수학: 성취기준에 핵심 아이디어가 붙어 있어(초·중) 핵심 아이디어 낱말 규칙을 쓴다.
MATH_RULES = GroupRules(
    phrases=("경우의 수",),
    sequence_stopwords=frozenset("절차 미지수 인공지능 텍스트".split()),
    use_core_ideas=True,
    # 핵심 아이디어 문장의 낱말 가운데 근거로 쓰지 않는 말: 넓은 말(자료·사건), 문장 속에 우연히 쓰이는 말
    # (자연수: '자연수를 소인수분해', '(자연수)÷(자연수)'), 선후가 아니라 나란한 갈래(평면도형·입체도형).
    idea_stopwords=frozenset("자료 수집 일어날 문자 분류 기반 대상 현상 탐구 절차 사물 측정 통계 집단 미래 자연수 평면도형 입체도형".split()),
    explanation_stopwords=frozenset("개수 사물 길이 방향 그림 간단히 있음 최대 최소 cm 구체물 x축 y축 자연수 실수배 곱셈 나눗셈".split()),
)
DEFAULT_RULES = GroupRules()
# 과학: 영역이 단원 이름이라 학년 사이에 같은 영역이 거의 없다. 그래서 거의 모든 쌍이 "다른 영역"이고,
# 탐구·태도·과학과 사회를 말하는 넓은 낱말(영향·기술·발전·현상 …)이 겹쳐 엉뚱하게 이어지기 쉽다.
SCIENCE_STOPWORDS = frozenset(
    "현상 과학 영향 일상생활 자료 우리 실험 모형 있음 과학기술 기술 미치 기능 장치 분포 발전 현대 나타나 느낄 인류 "
    "발생 미래 방안 중요성 인간 데이터 달라짐 공통점 차이점 활용됨 주요 연구 이동 시간 일어나 시스템 디지털 방식 "
    "대처 가질 정의 생성 수준 방향 호기심 사람 발달 분야 지식 흐름 매체 존재 측정 공간 자연 이루 관찰 주위 거리 "
    "이유 분류 체계 출입 영상 의의 관점 권역 보존 조절 예술 산업 나타남 형성 구조 상태 문명 환경 역사 형태 전달 "
    "전환 효과 미칠 양상 않음 성과 진행 쟁점 계획 첨단 이들 규칙성 직접 쓰임새 요소들 심각성 다름 결과로 경로 "
    "저장 나타내 소비 생성됨 자유 형성과정 탄생 기여하였음 배경 등장 이론 지켜야 관련성 작품 이후 시민 균형 "
    "가져온 가져올 증거 끼치 노력 개발 효율 연관 해석 단계 단계별 세워 찾음 문제점 평균 결론 메커니즘 규모 표준 "
    "신비로움 안전 하루 동안 진로 연결 생김새 스포츠 모식도 움직이 입자들 원소들 흐르 교통수단 "
    # 뜻이 여럿이라 낱말만으로는 줄기를 가릴 수 없는 말 (힘의 평형 ↔ 화학 평형 ↔ 생태계 평형, 생물의 진화 ↔ 별의 진화)
    "평형 진화 자원 생명체".split()
)
# 국어: 영역(듣기⋅말하기·읽기·쓰기·문법·문학·매체)이 초등학교 1~2학년 부터 고등학교 공통 과목까지 같아 같은 영역 근거는 흔하다.
# 성취기준이 활동·태도 낱말(생각·관점·소통·공동체)로 쓰여 그런 낱말의 겹침은 내용의 선후를 말해 주지 못한다.
KOREAN_STOPWORDS = frozenset(
    "자료 매체 작품 관점 공동체 소통 분야 생각 효과 국어생활 양상 전략 형성 대상 의도 다룬 환경 상대 이유 세계 방식 "
    "인간 책임감 영향 고쳐 절차 구조 대안 형식 관습 지식 느낌 자신감 흐름 점검 반응 진로 드러나 유형 책임 권리 담긴 "
    "재미 즐겨 일상 입장 현실 기능 쓰임 시간 다양성 문제점 실천 해석 영향력 관심사 시각 현상 지닌 디지털 미치 생산 "
    "탐색 마음 감정 질문 함께 있음 모습 사실 습관 핵심 전체 부분 수준 진행 성장 과거 현재 발전 주요 역사 시대 듣거".split()
)
# 영어: 성취기준이 기능(듣기·읽기·말하기·쓰기)을 같은 틀의 문장으로 되풀이한다 ('담화나 글에서 …', '말하거나 쓴다').
# 틀에 든 낱말은 거의 모든 쌍에 겹치므로 버리고, 무엇을 하는지 가리키는 낱말(세부 정보·사건·심정·의도·전개)만 근거로 쓴다.
ENGLISH_STOPWORDS = frozenset(
    "담화 말하거 듣거 묻거 요약하거 기술하거 소개하거 이해하거 방식 전략 매체 문장 어구 관점 고쳐 주요 일상생활 우리 "
    "사람 대상 지식 생각 현상 다양성 핵심 유형 탐색 형식 양식 분야 자료 기초 자신감 존중 행동 세계 사실 적절히 "
    "가진 스스 종합 디지털 시각 자세 배려 소통 관심사 선정 수정".split()
)
# 사회: 핵심 아이디어 연결이 없고 영역이 단원 이름이라(과학과 같음) 거의 모든 쌍이 "다른 영역"이다.
# 지리·역사·일반사회가 한 교과(군)에 있어 '영향·양상·방안·노력' 같은 서술 낱말이 줄기를 넘어 겹친다.
SOCIAL_STOPWORDS = frozenset(
    "방안 지역 세계 영향 국제 우리나라 미치 양상 관점 우리 노력 일상생활 주요 변동 모습 발전 환경 인간 형성 자료 "
    "나타나 유형 문제점 중요성 공간 한계 둘러싼 이후 이유 현대 성장 실천 구조 사람들 대응 매체 방식 과제 의의 쟁점 "
    "있음 다양성 오늘날 개발 시대 책임 미래 공동체 주체 국내외 이전 성과 제도 현상 계획 연구 장소 일상 생산 기능 "
    "성격 관리 가능성 협력 실태 전개 정세 세력 인류 차원 수집 자세 안전 바라보 행위 흐름 달라진 집단 효과 이동 "
    "선택 능력 지역별 사례들 원칙 해당 통합 분리 발달 현황 실현 보호 수립 가져온 기술 현재 과거 보여주 최근 심각성 "
    "생각 형태 변화시키 증가 움직임 의견 상대방 발생 활성화 위상 보존 이슈 전반 정비 확산 장단점 균형 부문 수준 "
    "방향 입장 체계 전환 함께 살아가 심화 첨단 혁신 각국 현실 절차 배경 극복 질문 데이터 느낌 "
    "역사 국가 시민 운동 정의 성립 스케일 지역사회 세계시민 민주주 청소년 상상력 구성원 국민 건설 정책 체제 상관성 자연 "
    "지도 세계화 불평등 생태환경 교역 여행 사회문제 통치 정부 민족 산업 경제생활 "
    # 뜻이 여럿인 말 (분단과 통일 ↔ 후삼국 통일, 자아 정체성 ↔ 장소의 정체성, 민주 항쟁 ↔ 민주 국가)
    "통일 정체성 민주".split()
)
GROUP_RULES: dict[str, GroupRules] = {
    "수학": MATH_RULES,
    "과학": GroupRules(
        stopwords=SCIENCE_STOPWORDS, max_df_ratio=0.04, cross_min_terms=2, single_term_max_gap=3, explained_min_terms=2, use_units=True,
        unit_stopwords=frozenset("생명 순환 입자 원소 태양 천체 질량 우주 수소 화석 식물 동물 농도".split()),
        sequence_stopwords=frozenset("관측 천체 생명 연직 전자 암석 행성".split()),
    ),
    "국어": GroupRules(
        stopwords=KOREAN_STOPWORDS, cross_min_terms=2, explained_same_domain_only=True, sequence_min_terms=2,
        explanation_stopwords=frozenset("연관 작품들 자세 소중히".split()),
    ),
    "영어": GroupRules(
        stopwords=ENGLISH_STOPWORDS, cross_min_terms=2,
        explanation_stopwords=frozenset("계획 배경지식 주장".split()), sequence_stopwords=frozenset("산물 장르 학문".split()),
    ),
    "사회": GroupRules(
        stopwords=SOCIAL_STOPWORDS, cross_min_terms=2, strong_term_idf=4.0, area_term_idf=3.9, single_term_max_gap=3, use_units=True,
        explanation_stopwords=frozenset("기업 글로벌 분포 인구 사회생활 주체들 소비 전략 시장 사회현상".split()),
        sequence_stopwords=frozenset("근대 제국 요건 공존 혁명 사회현상 경관".split()),
        unit_stopwords=frozenset("자연환경 인문환경 기업 한반 공급 경관 분포 자원 요건 인구 혁명 교통 종교 유럽 소비 소비자 제국 근대".split()),
    ),
}


# 과목 사이 연결(4판)에 쓰는 다리 낱말: (선수 교과(군), 후속 교과(군)) → 선수 교과의 개념어.
# 후속 교과의 성취기준 문장이나 해설이 그 낱말을 실제로 쓰는 것만 골랐다 (우리 데이터 안에서 확인. 밖의 자료는 쓰지 않음).
# 낱말만 겹치고 뜻이 다른 것(이상 기체 '방정식', 길이 '수축', 소수 '의견', 성간 물질의 '비율', 데이터의 '타당성')과
# 어느 교과의 개념인지 가릴 수 없는 말(사건·그림·윤리)은 뺐다. 선수 교과가 후속 교과보다 먼저 쓰지 않는 낱말은 넣을 수 없다
# (통계·설득, 국어 → 사회 토론: 넣으면 생성기가 멈춘다).
# '낱말@영역|영역' 은 후속 성취기준이 그 영역일 때만 잇는다 (독자: 글을 쓰는 영역에서만. 읽는 사람으로서의 '독자'는 다른 뜻).
CROSS_BRIDGES: dict[tuple[str, str], tuple[str, ...]] = {
    ("수학", "과학"): ("그래프", "막대그래프", "평균", "표준편차", "확률"),
    ("과학", "수학"): ("속력",),
    ("수학", "사회"): ("그래프",),
    ("사회", "수학"): ("환율", "수요"),
    ("국어", "과학"): ("토론",),
    ("국어", "수학"): ("토론",),
    ("국어", "영어"): ("독자@표현|작문", "문단@표현|작문", "타당성", "신뢰성", "청중"),
}
CROSS_RELATION = "cross_subject"
RELATION_NOTES = {
    "prerequisite": "같은 교과(군) 안의 선수 → 후속 (edges)",
    CROSS_RELATION: "다른 교과(군)의 선수 개념 → 후속. 과목 사이 연결 (crossSubjectEdges). 모두 needs_review",
}
CROSS_MAX = 2                 # 후속 성취기준 하나에 다리 낱말 하나로 잇는 선수 성취기준 수 상한


def rules_of(group: str) -> GroupRules:
    return GROUP_RULES.get(group, DEFAULT_RULES)


def level_of(grade_group: str, category: str) -> int:
    """학년(군)·과목 구분의 순서. 고등학교 선택 과목의 진로·융합선택은 일반선택보다 한 단계 뒤."""
    return GRADE_ORDER[grade_group] + (1 if grade_group == "고등학교 선택 과목" and category in LATER_CATEGORIES else 0)


def level_label(grade_group: str, category: str) -> str:
    return f"{grade_group}({category})" if grade_group == "고등학교 선택 과목" and category else grade_group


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
    "방법과 뜻과 원리와 의미와 계산과 상황에서 실생활과 생활에서 법칙 어떤 모든 주어진 단위 도형 따라".split()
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
    category: str = ""
    explanation: str = ""

    @property
    def rank(self) -> int:
        return level_of(self.grade_group, self.category)

    @property
    def level(self) -> str:
        return level_label(self.grade_group, self.category)


def read_standards(path: Path = STANDARDS) -> list[Standard]:
    items = json.loads(path.read_text(encoding="utf-8"))["items"]
    return [
        Standard(
            id=item["id"], code=item["code"], statement=item["statement"], subject_group=item["subjectGroup"],
            subject=PAIRED_COURSES.get(item["subject"], item["subject"]), area=item.get("area") or item["subject"],  # 원문에 영역이 없는 과목은 과목 하나를 한 영역으로 본다
            grade_group=item["gradeGroup"],
            core_ideas=frozenset(item.get("coreIdeaIds") or ()), category=item.get("category") or "",
            explanation=item.get("explanation") or "",
        )
        for item in items
    ]


def read_core_ideas(path: Path = CORE_IDEAS) -> dict[str, str]:
    """핵심 아이디어 id → 문장 (고시 원문)."""
    return {item["id"]: item["statement"] for item in json.loads(path.read_text(encoding="utf-8"))["items"]}


TOKEN = re.compile(r"[가-힣A-Za-z0-9Ⅰ-Ⅻ]+")


def stem(token: str, extra_stopwords: frozenset[str] = frozenset()) -> str | None:
    """낱말 하나에서 조사를 떼고, 풀이말·짧은 말·흔한 말(교과(군)별 흔한 말 포함)이면 None."""
    for particle in PARTICLES:
        if token.endswith(particle) and len(token) > len(particle):
            if len(token) - len(particle) < MIN_TERM_LENGTH:
                return None  # 수를·각을 처럼 조사를 떼면 한 글자만 남는 낱말
            token = token[: -len(particle)]
            break
    if len(token) < MIN_TERM_LENGTH or any(ch.isdigit() for ch in token) or token.endswith(VERB_ENDINGS):
        return None
    return None if token in STOPWORDS or token in extra_stopwords else token


def terms_of(statement: str, extra_stopwords: frozenset[str] = frozenset(), phrases: tuple[str, ...] = ()) -> frozenset[str]:
    for phrase in phrases:  # '경우의 수' → '경우의수' (낱말 하나로. 근거를 원문과 맞출 때는 띄어쓰기를 빼고 본다)
        statement = statement.replace(phrase, squash(phrase))
    return frozenset(term for term in (stem(token, extra_stopwords) for token in TOKEN.findall(statement)) if term)


def squash(text: str) -> str:
    return re.sub(r"\s+", "", text)


@dataclass(frozen=True)
class Candidate:
    source: Standard
    target: Standard
    terms: tuple[str, ...]
    score: float
    # 공유 핵심어 가운데 두 문장 모두에서 따로 쓰인 낱말 (합성어 속에만 있지 않은 것)
    whole: tuple[str, ...]
    # 4판: 이은 규칙 ("" 는 성취기준 문장 규칙), 후속 해설에서 찾은 낱말, 핵심 아이디어 (id, 선수 쪽 낱말, 후속 쪽 낱말)
    rule: str = ""
    explained: tuple[str, ...] = ()
    idea: tuple[str, str, str] | None = None
    support: tuple[str, ...] = ()  # 영역(단원) 낱말 규칙: 두 영역의 다른 성취기준끼리 함께 쓰는 낱말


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


def term_idf(standards: list[Standard], terms: dict[str, frozenset[str]], max_df_ratio: float = MAX_DF_RATIO) -> dict[str, float]:
    df = Counter(term for item in standards for term in terms[item.id])
    total = len(standards)
    limit = max(2, int(total * max_df_ratio))
    return {term: round(math.log(total / count), 4) for term, count in df.items() if count <= limit}


def evidence_of(candidate: Candidate) -> list[dict[str, str]]:
    a, b = candidate.source, candidate.target
    evidence = [{"type": "shared_term", "text": term} for term in candidate.terms]
    evidence += [{"type": "shared_term", "text": term, "note": NOTE_EXPLANATION} for term in candidate.explained]
    evidence += [{"type": "shared_term", "text": term, "note": NOTE_UNIT} for term in candidate.support]
    if a.area and a.area == b.area:
        evidence.append({"type": "same_area", "text": a.area})
    for idea in sorted(a.core_ideas & b.core_ideas):
        item = {"type": "shared_core_idea", "text": idea}
        if candidate.idea and candidate.idea[0] == idea:
            item["note"] = f"{candidate.idea[1]} → {candidate.idea[2]}"
        evidence.append(item)
    caution = quantity_caution(candidate)
    if caution:
        evidence.append({"type": "caution", "text": caution})
    order = {"type": "grade_order", "text": f"{a.level} → {b.level}"}
    if candidate.rule == RULE_SEQUENCE:
        order["note"] = NOTE_SEQUENCE
    evidence.append(order)
    return evidence


def without_particle(token: str) -> str:
    return next((token[: -len(p)] for p in PARTICLES if token.endswith(p) and len(token) > len(p)), token)


def quantities_of(item: Standard) -> tuple[str, ...]:
    """문장에 나오는 측정하는 양. 조사만 떼고 본다 ('무게'는 끝 글자 때문에 풀이말 거르기에 걸리므로 terms_of 를 쓰지 않는다)."""
    words = {without_particle(token) for token in TOKEN.findall(item.statement)}
    return tuple(quantity for quantity in MEASURED_QUANTITIES if quantity in words)


def quantity_caution(candidate: Candidate) -> str | None:
    """양쪽 다 측정하는 양을 말하는데 겹치는 양이 없으면 '측정 대상이 다름: 길이 → 무게'."""
    before, after = quantities_of(candidate.source), quantities_of(candidate.target)
    if not before or not after or set(before) & set(after):
        return None
    return f"{DIFFERENT_QUANTITY}{'·'.join(before)} → {'·'.join(after)}"


def same_domain(a: Standard, b: Standard) -> bool:
    """같은 영역이거나 같은 핵심 아이디어를 가리키는가."""
    return bool(a.area and a.area == b.area) or bool(a.core_ideas & b.core_ideas)


def method_of(candidate: Candidate) -> str:
    """auto: 같은 영역(핵심 아이디어) + 바로 다음 학년(군) + 공유 낱말 둘 이상(하나는 두 문장 모두에 따로 쓰임) + 점수 충분.
    나머지는 needs_review."""
    a, b = candidate.source, candidate.target
    strong = (
        same_domain(a, b) and b.rank - a.rank <= AUTO_MAX_GRADE_GAP and len(candidate.terms) >= AUTO_MIN_TERMS
        and bool(candidate.whole) and candidate.score >= AUTO_SCORE and quantity_caution(candidate) is None
    )
    return "auto" if strong else "needs_review"


Index = tuple[dict[str, frozenset[str]], dict[str, float]]


def headed_by(term: str, words: frozenset[str]) -> bool:
    """term 이 words 에 따로 쓰였거나, 어떤 합성어의 뒤쪽(중심어)인가. 우리말 합성어는 뒤가 중심이다 (단위분수 는 분수 의 하나)."""
    return term in words or any(word.endswith(term) for word in words)


def headed_on_both(term: str, a: frozenset[str], b: frozenset[str]) -> bool:
    """한쪽에는 따로 쓰이고 다른 쪽에는 합성어의 중심어로 쓰였는가 (분수 ↔ 단위분수, 분포 ↔ 확률분포).
    앞쪽으로만 겹치는 것(최대 ↔ 최대공약수, 원주 ↔ 원주각)은 뜻이 달라지므로 받지 않는다."""
    return (term in a or term in b) and headed_by(term, a) and headed_by(term, b)


def candidate(source: Standard, target: Standard, index: Index, rules: GroupRules = DEFAULT_RULES) -> Candidate | None:
    """규칙을 넘는 연결 후보. 넘지 못하면 None.

    - 공유 낱말 가운데 하나는 두 문장 모두에 따로 쓰여야 한다. 같은 영역(핵심 아이디어)끼리는 한쪽에 따로 쓰이고
      다른 쪽 합성어의 중심어(뒤쪽)여도 된다 (분수 ↔ 단위분수 는 받고, 최대 ↔ 최대공약수·원주 ↔ 원주각 처럼
      앞쪽으로만 겹치거나, 영역이 다른 지수 ↔ 미지수·등식 ↔ 부등식 은 버림).
    - 같은 영역(핵심 아이디어)끼리는 MIN_SCORE, 다른 영역끼리는 CROSS_MIN_SCORE 이상.
      단 드문 세 글자 이상 낱말이나 어느 한쪽 영역 이름에 든 낱말(확률·수열·명제)이 두 문장 모두에 따로 쓰였으면
      영역이 달라도 MIN_SCORE (중학교 → 고등학교처럼 영역 이름이 바뀌는 곳).
    - 그런 강한 낱말 없이 낱말 하나만 겹치면 바로 다음 학년(군)끼리만 잇는다.
    """
    terms, idf = index
    shared = shared_terms(source, target, terms, idf)
    whole = tuple(term for term in shared if term in terms[source.id] and term in terms[target.id])
    if not whole and not (
        same_domain(source, target) and any(headed_on_both(term, terms[source.id], terms[target.id]) for term in shared)
    ):
        return None
    return judged(source, target, shared, whole, idf, rules)


def judged(
    source: Standard, target: Standard, shared: tuple[str, ...], whole: tuple[str, ...], idf: dict[str, float],
    rules: GroupRules, **more: object,
) -> Candidate | None:
    """공유 낱말(shared)과 그 가운데 따로 쓰인 낱말(whole)로 점수·기준을 따진다. 문장 규칙과 해설 낱말 규칙이 함께 쓴다."""
    score = round(sum(idf[term] for term in shared), 4)
    strong_term = any(
        (len(term) >= STRONG_TERM_LENGTH and idf[term] >= rules.strong_term_idf)
        or (idf[term] >= rules.area_term_idf and (term in source.area or term in target.area))
        for term in whole
    )
    gap = target.rank - source.rank
    if len(shared) == 1 and not strong_term and gap > 1:
        return None  # 흔한 낱말 하나로 학년을 건너뛰어 잇지 않는다 (길이 → 선분의 길이의 비)
    if len(shared) == 1 and gap > rules.single_term_max_gap:
        return None  # 교과(군)별 규칙: 낱말 하나로 초등 → 고등학교 선택처럼 멀리 건너뛰지 않는다 (자치 → 사적 자치)
    same = same_domain(source, target)
    if not same and not strong_term and len(shared) < rules.cross_min_terms:
        return None  # 교과(군)별 규칙: 다른 영역끼리는 강한 낱말이 없으면 공유 낱말이 이만큼은 있어야 한다 ('기술·산업')
    needed = MIN_SCORE if same or strong_term else CROSS_MIN_SCORE
    return Candidate(source, target, shared, score, whole, **more) if score >= needed else None  # type: ignore[arg-type]


def top(found: list[Candidate]) -> list[Candidate]:
    return sorted(found, key=lambda c: (-c.score, c.source.id))[:MAX_PREREQUISITES]


def prerequisites_of(
    target: Standard, by_rank: dict[int, list[Standard]], index: Index, rules: GroupRules = DEFAULT_RULES,
) -> list[Candidate]:
    """target 의 선수 후보. 같은 영역(핵심 아이디어) 후보가 있는 가장 가까운 학년(군)을 먼저 찾고,
    어느 학년(군)에도 없을 때만 다른 영역 후보가 있는 가장 가까운 학년(군)을 쓴다
    (직무 수학처럼 초·중학교와 영역 이름이 같은 과목이 바로 앞 일반선택의 다른 영역에 붙지 않게)."""
    lower = sorted((rank for rank in by_rank if rank < target.rank), reverse=True)
    found = {rank: [item for item in (candidate(s, target, index, rules) for s in by_rank[rank]) if item] for rank in lower}
    for rank in lower:
        near = [item for item in found[rank] if same_domain(item.source, target)]
        if near:
            return top(near)
    return next((top(found[rank]) for rank in lower if found[rank]), [])


def edge_of(item: Candidate, method: str | None = None) -> dict[str, object]:
    edge: dict[str, object] = {
        "from": item.source.id,
        "to": item.target.id,
        "relation": "prerequisite",
        "method": method or method_of(item),
        "confidence": round(min(1.0, item.score / (2 * AUTO_SCORE)), 2),
        "evidence": evidence_of(item),
    }
    if item.rule:
        edge["rule"] = item.rule  # 4판에서 더한 규칙만 적는다 (문장 규칙은 적지 않아 3판 간선과 모양이 같다)
    return edge


def explained_candidate(
    source: Standard, target: Standard, index: Index, explained: dict[str, frozenset[str]], rules: GroupRules,
) -> Candidate | None:
    """해설 낱말 규칙: 후속(target)의 해설이 선수(source) 문장의 드문 낱말을 쓴다 (문장에는 없는 낱말).
    문장끼리 겹치는 낱말이 있으면 점수에 더한다. 기준(같은 영역 2.5 / 다른 영역 5.0, 낱말 하나면 바로 다음 단계)은 문장 규칙과 같다."""
    terms, idf = index
    found = tuple(sorted(
        term for term in terms[source.id] & explained[target.id]
        if term not in terms[target.id] and idf.get(term, 0.0) >= rules.explained_term_idf
    ))
    if not found or target.rank - source.rank > rules.explained_max_gap:
        return None
    if rules.explained_same_domain_only and not same_domain(source, target):
        return None
    shared = tuple(term for term in shared_terms(source, target, terms, idf) if not any(term in other for other in found))
    judge = judged(source, target, tuple(sorted(shared + found)), found, idf, rules)
    if judge is None or len(shared) + len(found) < rules.explained_min_terms:
        return None
    return Candidate(source, target, shared, judge.score, judge.whole, RULE_EXPLANATION, found)


def explained_edges(
    standards: list[Standard], by_rank: dict[int, list[Standard]], index: Index, rules: GroupRules, taken: set[tuple[str, str]],
) -> list[Candidate]:
    """성취기준마다 해설 낱말 규칙 후보를 가장 가까운 단계(같은 영역 먼저)에서 EXPLAINED_MAX 개까지."""
    stop = rules.stopwords | rules.explanation_stopwords
    explained = {item.id: terms_of(item.explanation, stop, rules.phrases) for item in standards}
    chosen: list[Candidate] = []
    for target in sorted(standards, key=lambda item: item.id):
        if not explained[target.id]:
            continue
        lower = sorted((rank for rank in by_rank if rank < target.rank), reverse=True)
        found = {
            rank: [
                item for item in (explained_candidate(s, target, index, explained, rules) for s in by_rank[rank])
                if item and (item.source.id, target.id) not in taken
            ]
            for rank in lower
        }
        near = next(([c for c in found[rank] if same_domain(c.source, target)] for rank in lower
                     if any(same_domain(c.source, target) for c in found[rank])), None)
        picked = near if near is not None else next((found[rank] for rank in lower if found[rank]), [])
        chosen.extend(sorted(picked, key=lambda c: (-c.score, c.source.id))[:EXPLAINED_MAX])
    return chosen


def anchored(term: str, words: frozenset[str]) -> bool:
    """핵심 아이디어 문장의 낱말 term 을 성취기준이 쓰는가 (따로, 또는 합성어의 앞·뒤로: 비례 ↔ 비례식·정비례)."""
    return any(word == term or word.startswith(term) or word.endswith(term) for word in words)


def idea_edges(
    standards: list[Standard], index: Index, rules: GroupRules, core_ideas: dict[str, str], taken: set[tuple[str, str]],
) -> list[Candidate]:
    """핵심 아이디어 낱말 규칙: 두 성취기준이 같은 핵심 아이디어에 붙어 있고, 그 핵심 아이디어 문장의 낱말을 한쪽씩 쓴다.

    - 같은 낱말(비례: 비례식 → 정비례): 그 낱말을 쓰는 성취기준이 있는 가장 가까운 아래 단계와 잇는다.
    - 다른 낱말(대응 → 함수: "대응 관계를 나타내는 함수"): 후속은 그 낱말을 따로 쓰는 첫 성취기준(그 단계에서 그 개념을
      들여오는 곳)이어야 한다. 가장 가까운 아래 단계, 그리고 같은 단계 안에서는 같은 과목의 코드가 앞선 것과 잇는다.
    아래 단계에서 IDEA_MAX 개, 같은 단계 안에서 IDEA_MAX 개까지. 낱말 점수가 없으므로 점수는 최저 기준(MIN_SCORE)이다.
    """
    terms, _ = index
    stop = rules.stopwords | rules.idea_stopwords
    picked: dict[str, dict[str, Candidate]] = defaultdict(dict)
    for idea in sorted({idea for item in standards for idea in item.core_ideas if idea in core_ideas}):
        words = terms_of(core_ideas[idea], stop)
        members = sorted((item for item in standards if idea in item.core_ideas), key=lambda item: item.id)
        anchors = {item.id: frozenset(word for word in words if anchored(word, terms[item.id])) for item in members}
        usage = Counter(word for found in anchors.values() for word in found)
        entry: dict[tuple[int, str], str] = {}  # (단계, 낱말) → 그 낱말을 따로 쓰는 첫 성취기준
        for item in members:
            for word in anchors[item.id]:
                if word in terms[item.id]:
                    entry.setdefault((item.rank, word), item.id)
        for target in members:
            intro = sorted(word for word in anchors[target.id] if entry.get((target.rank, word)) == target.id)
            below: dict[int, list[tuple[tuple[int, int, str], Candidate]]] = defaultdict(list)
            beside: list[Candidate] = []
            for source in members:
                if not anchors[source.id] or not anchors[target.id] or (source.rank, source.id) >= (target.rank, target.id):
                    continue
                same = sorted(anchors[source.id] & anchors[target.id], key=lambda word: (usage[word], word))
                other = sorted(anchors[source.id] - anchors[target.id], key=lambda word: (usage[word], word))
                if source.rank < target.rank and same:
                    pair, kind = (same[0], same[0]), 0
                elif intro and other and (source.rank < target.rank or source.subject == target.subject):
                    pair, kind = (other[0], intro[0]), 1
                else:
                    continue
                item = Candidate(source, target, (), MIN_SCORE, (), RULE_CORE_IDEA, (), (idea, *pair))
                if source.rank < target.rank:
                    below[source.rank].append(((kind, usage[pair[0]], source.id), item))
                else:
                    beside.append(item)
            near = sorted(below[max(below)], key=lambda found: found[0])[:IDEA_MAX] if below else []
            for item in [found[1] for found in near] + beside[::-1][:IDEA_MAX]:  # 같은 단계는 가까운 앞 코드부터
                if (item.source.id, target.id) not in taken:
                    picked[target.id].setdefault(item.source.id, item)
    return [item for target_id in sorted(picked) for item in picked[target_id].values()]


def unit_edges(
    standards: list[Standard], by_rank: dict[int, list[Standard]], index: Index, rules: GroupRules, taken: set[tuple[str, str]],
) -> list[Candidate]:
    """영역(단원) 낱말 규칙: 영역이 단원 이름인 교과(과학·사회)에서, 드문 낱말 하나만 함께 쓰는 두 성취기준을
    두 단원이 서로 대응할 때만 잇는다. 대응 = 두 단원의 다른 성취기준끼리도 (그 낱말 말고) 드문 낱말을 함께 쓴다.
    (전기 회로의 전선 → 기압·기단·전선 은 두 단원이 '전선' 말고 겹치는 낱말이 없어 잇지 않는다.
     빛의 반사 → 반사와 굴절의 원리 는 두 단원이 '거울·렌즈'도 함께 써서 잇는다.)
    가장 가까운 아래 단계에서 UNIT_MAX 개까지."""
    terms, idf = index

    def rare(term: str) -> bool:
        return idf.get(term, 0.0) >= rules.unit_term_idf and term not in rules.unit_stopwords

    unit_terms: dict[tuple[str, str, int], set[str]] = defaultdict(set)
    for item in standards:
        unit_terms[(item.subject, item.area, item.rank)].update(term for term in terms[item.id] if rare(term))
    chosen: list[Candidate] = []
    for target in sorted(standards, key=lambda item: item.id):
        if not target.area:
            continue
        mine = unit_terms[(target.subject, target.area, target.rank)]
        for rank in sorted((rank for rank in by_rank if rank < target.rank), reverse=True):
            if target.rank - rank > rules.single_term_max_gap:
                break
            found = []
            for source in by_rank[rank]:
                whole = tuple(sorted(term for term in terms[source.id] & terms[target.id] if rare(term)))
                if not whole or not source.area or (source.id, target.id) in taken:
                    continue
                both = unit_terms[(source.subject, source.area, source.rank)] & mine
                support = tuple(sorted(
                    (term for term in both if not any(term in other or other in term for other in whole)),
                    key=lambda term: (-idf[term], term),
                ))[:2]
                if support:
                    score = round(sum(idf[term] for term in whole), 4)
                    found.append(Candidate(source, target, whole, score, whole, RULE_UNIT, support=support))
            if found:
                chosen.extend(sorted(found, key=lambda c: (-c.score, c.source.id))[:UNIT_MAX])
                break
    return chosen


def sequence_worthy(item: Candidate, index: Index, rules: GroupRules) -> bool:
    """같은 학년(군) 안에서 이을 만한가. 같은 단원의 성취기준은 낱말이 쉽게 겹치므로 문장 규칙보다 조인다.
    - 측정 대상이 다르면(시간의 덧셈 → 무게의 덧셈) 나란한 내용이므로 잇지 않는다.
    - 공유 낱말이 하나뿐이면 그 낱말이 드물거나(직선·자료·그래프는 빠짐), 앞 성취기준이 그 낱말을 따로 쓰고
      뒤 성취기준이 그 합성어를 써야 한다 (방정식 → 일차방정식, 함수 → 일차함수: 일반 → 특수).
    """
    terms, idf = index
    if quantity_caution(item) is not None:
        return False
    if len(item.terms) >= 2:
        return True
    if rules.sequence_min_terms > 1:
        return False
    term = item.terms[0]
    if term in rules.sequence_stopwords:
        return False
    if item.whole:
        return idf[term] >= rules.sequence_term_idf
    return term in terms[item.source.id] and headed_by(term, terms[item.target.id])  # 앞이 일반(함수), 뒤가 특수(일차함수)


def sequence_edges(
    standards: list[Standard], index: Index, rules: GroupRules, taken: set[tuple[str, str]],
) -> list[Candidate]:
    """같은 학년(군) 안 코드 순서 규칙: 같은 과목·영역·단계에서 코드가 앞선 성취기준 → 뒤 성취기준.
    문장 규칙(공유 낱말, 같은 영역 기준)을 넘어야 한다. 가까운 앞 코드부터 SEQUENCE_MAX 개까지."""
    rooms: dict[tuple[str, str, int], list[Standard]] = defaultdict(list)
    for item in standards:
        if item.area:
            rooms[(item.subject, item.area, item.rank)].append(item)
    chosen: list[Candidate] = []
    for key in sorted(rooms):
        members = sorted(rooms[key], key=lambda item: item.id)
        for position, target in enumerate(members):
            found = []
            for source in reversed(members[:position]):
                item = candidate(source, target, index, rules)
                if item and (source.id, target.id) not in taken and sequence_worthy(item, index, rules):
                    found.append(Candidate(source, target, item.terms, item.score, item.whole, RULE_SEQUENCE))
            chosen.extend(found[:SEQUENCE_MAX])
    return chosen


def recover_orphans(
    standards: list[Standard], by_rank: dict[int, list[Standard]], chosen: list[Candidate], index: Index,
    rules: GroupRules = DEFAULT_RULES,
) -> list[Candidate]:
    """연결이 하나도 없는 성취기준을, 규칙을 넘었지만 상한(성취기준마다 3개·가장 가까운 학년)에 밀려 빠진 후속과 하나만 잇는다.

    기준을 낮추지 않는다. 이렇게 이은 연결은 needs_review 로 둔다 (build_group).
    """
    touched = {item.source.id for item in chosen} | {item.target.id for item in chosen}
    recovered: list[Candidate] = []
    for source in sorted(standards, key=lambda item: item.id):
        if source.id in touched:
            continue
        for rank in sorted(r for r in by_rank if r > source.rank):
            found = [item for item in (candidate(source, target, index, rules) for target in by_rank[rank]) if item]
            if found:
                recovered.append(sorted(found, key=lambda c: (-c.score, c.target.id))[0])
                break
    return recovered


def build_group(
    standards: list[Standard], rules: GroupRules = DEFAULT_RULES, core_ideas: dict[str, str] | None = None,
) -> list[dict[str, object]]:
    """한 교과(군)의 간선. 입력 순서와 상관없이 같은 결과가 나오게 정렬한다.
    문장 규칙(3판까지)으로 먼저 잇고, 그 뒤 4판 규칙(해설 낱말 → 핵심 아이디어 낱말 → 같은 학년(군) 안 코드 순서)으로
    빈 곳을 더한다. 4판 규칙으로 더한 간선은 모두 needs_review 다."""
    terms = {item.id: terms_of(item.statement, rules.stopwords, rules.phrases) for item in standards}
    index: Index = (terms, term_idf(standards, terms, rules.max_df_ratio))
    by_rank: dict[int, list[Standard]] = defaultdict(list)
    for item in standards:
        by_rank[item.rank].append(item)
    chosen: list[Candidate] = []
    for target in sorted(standards, key=lambda item: item.id):
        chosen.extend(prerequisites_of(target, by_rank, index, rules))
    edges = [edge_of(item) for item in chosen]
    edges += [edge_of(item, "needs_review") for item in recover_orphans(standards, by_rank, chosen, index, rules)]
    taken = {(str(edge["from"]), str(edge["to"])) for edge in edges}
    added: list[Candidate] = []
    if rules.use_explanations:
        added += explained_edges(standards, by_rank, index, rules, taken)
    if rules.use_core_ideas and core_ideas:
        added += idea_edges(standards, index, rules, core_ideas, taken | {(c.source.id, c.target.id) for c in added})
    if rules.use_units:
        added += unit_edges(standards, by_rank, index, rules, taken | {(c.source.id, c.target.id) for c in added})
    if rules.use_sequence:
        added += sequence_edges(standards, index, rules, taken | {(c.source.id, c.target.id) for c in added})
    edges += [edge_of(item, "needs_review") for item in added]
    return sorted(edges, key=lambda edge: (str(edge["from"]), str(edge["to"])))


def cross_subject_edges(standards: list[Standard], groups: tuple[str, ...] = SUBJECT_GROUPS) -> list[dict[str, object]]:
    """과목 사이 연결: 선수 교과(군)의 개념어(CROSS_BRIDGES)를 후속 교과(군) 성취기준의 문장이나 해설이 쓴다.
    낮은 학년(군) → 높은 학년(군)으로만(같은 학년(군)끼리는 순서를 알 수 없어 잇지 않는다), 낱말을 쓴 가장 가까운 학년(군)에서
    CROSS_MAX 개까지. 모두 needs_review 이고 relation 은 cross_subject 다."""
    members = {group: sorted((item for item in standards if item.subject_group == group), key=lambda item: item.id) for group in groups}
    edges: dict[tuple[str, str], dict[str, object]] = {}
    for (early, late), bridge in sorted(CROSS_BRIDGES.items()):
        if not members.get(early) or not members.get(late):
            continue
        rules = rules_of(early)
        own = {item.id: terms_of(item.statement, rules.stopwords, rules.phrases) for item in members[early]}
        stated = {item.id: terms_of(item.statement, frozenset(), rules.phrases) for item in members[late]}
        explained = {item.id: terms_of(item.explanation, frozenset(), rules.phrases) for item in members[late]}
        words = [entry.split("@")[0] for entry in bridge]
        for entry in bridge:
            term, _, only = entry.partition("@")
            areas = frozenset(only.split("|")) if only else None
            longer = [other for other in words if other != term and term in other]
            sources = [item for item in members[early] if anchored(term, own[item.id])]
            users = [
                item for item in members[late]
                if (anchored(term, stated[item.id]) or anchored(term, explained[item.id])) and (areas is None or item.area in areas)
            ]
            first = min((GRADE_ORDER[item.grade_group] for item in sources), default=99)
            if not users or first >= min(GRADE_ORDER[item.grade_group] for item in users):
                raise SystemExit(f"다리 낱말 '{term}': {early} 가 {late} 보다 먼저 쓰지 않아 {early} 의 선수 개념으로 볼 수 없습니다.")
            idf = math.log(len(members[early]) / max(1, sum(term in own[item.id] for item in members[early])))
            for target in users:
                in_statement = anchored(term, stated[target.id])
                # 더 좁은 다리 낱말(막대그래프)로 이어지는 후속은 넓은 낱말(그래프)로 또 잇지 않는다.
                if any(anchored(other, stated[target.id] | explained[target.id]) for other in longer):
                    continue
                grade = GRADE_ORDER[target.grade_group]
                lower = [item for item in sources if GRADE_ORDER[item.grade_group] < grade]
                if not lower:
                    continue
                near = max(GRADE_ORDER[item.grade_group] for item in lower)
                nearest = [item for item in lower if GRADE_ORDER[item.grade_group] == near]
                # 그 낱말을 따로 쓴 선수가 있으면 그것만 (그래프 ← '적절한 그래프로 나타내고'. 띠그래프·원그래프만 쓴 것은 뺌).
                exact = [item for item in nearest if term in own[item.id]]
                picked = sorted(exact or nearest, key=lambda item: (len(own[item.id]), item.id))[:CROSS_MAX]
                for source in picked:
                    shared = {"type": "shared_term", "text": term}
                    if not in_statement:
                        shared["note"] = NOTE_EXPLANATION
                    edges.setdefault((source.id, target.id), {
                        "from": source.id, "to": target.id, "relation": CROSS_RELATION, "method": "needs_review",
                        "confidence": round(min(1.0, max(idf, 0.8) / (2 * AUTO_SCORE)), 2),
                        "evidence": [shared, {"type": "grade_order", "text": f"{source.level} → {target.level}"}],
                    })
    return [edges[key] for key in sorted(edges)]


def build(
    standards: list[Standard], groups: tuple[str, ...] = SUBJECT_GROUPS, core_ideas: dict[str, str] | None = None,
) -> dict[str, object]:
    core_ideas = read_core_ideas() if core_ideas is None else core_ideas
    edges: list[dict[str, object]] = []
    counts: dict[str, dict[str, int]] = {}
    for group in groups:
        members = [item for item in standards if item.subject_group == group]
        if not members:
            raise SystemExit(f"교과(군) '{group}' 의 성취기준이 없습니다.")
        group_edges = build_group(members, rules_of(group), core_ideas)
        edges.extend(group_edges)
        methods = Counter(str(edge["method"]) for edge in group_edges)
        counts[group] = {
            "nodes": len(members), "edges": len(group_edges),
            "auto": methods["auto"], "needs_review": methods["needs_review"], "reviewed": methods["reviewed"],
        }
    crossing = cross_subject_edges(standards, groups)
    group_of = {item.id: item.subject_group for item in standards}
    pairs = Counter(f"{group_of[str(edge['from'])]} → {group_of[str(edge['to'])]}" for edge in crossing)
    return {
        "schemaVersion": SCHEMA_VERSION,
        "frameworkId": "kr-2022",
        "kind": "prerequisiteGraph",
        "rulesVersion": RULES_VERSION,
        "generator": "tools/curriculum-graph/build_graph.py",
        "notice": "성취기준 원문(고시)의 공유 핵심어·해설·영역·핵심 아이디어·학년(군) 순서로 규칙에 따라 자동으로 만든 참고용 연결입니다. 사람 검수 전이며, 수업 설계 판단은 교사가 합니다.",
        "methods": {
            "auto": "규칙으로 자동 연결 (같은 영역·핵심 아이디어 + 바로 다음 학년(군) + 공유 핵심어 둘 이상)",
            "needs_review": "규칙상 약한 연결. 사람 검수 필요 (다른 영역, 학년(군)을 건너뜀, 공유 핵심어 하나, rule 이 적힌 연결 등)",
            "reviewed": "사람이 검수한 연결",
        },
        "rules": RULE_NOTES,
        "relations": RELATION_NOTES,
        "subjectGroups": list(groups),
        "counts": counts,
        "crossSubjectCounts": {"edges": len(crossing), "pairs": dict(sorted(pairs.items()))},
        "edges": edges,
        # 과목 사이 연결은 따로 둔다: edges 만 읽는 옛 코드(3판까지)는 같은 교과(군) 안 연결만 그대로 본다.
        "crossSubjectEdges": crossing,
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
    saved = json.loads(text)
    print(f"저장: {args.out} (간선 {len(saved['edges'])}개, 과목 사이 {len(saved['crossSubjectEdges'])}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
