/**
 * find_prerequisites: 성취기준의 선수·후속 성취기준 (선수학습 그래프) 조회 도구.
 * 그래프는 엔진에 따로 붙인다 (attachPrerequisiteGraph). 붙인 엔진에서만 tools/list 에 나온다 (requires).
 * 그래프는 성취기준 원문만으로 규칙에 따라 만든 참고용 연결이다 (tools/curriculum-graph/build_graph.py).
 */
import { CurriculumDataError, type Curriculum, type Standard } from '@teachwright/curriculum/core';
import type { GraphDirection, GraphEdge, GraphStep, PrerequisiteGraph } from '@teachwright/curriculum/graph';

import { capResponse, flag, schema, text, unknownCodeMessage, type ToolDefinition } from './tools.js';
import { ToolInputError, type ToolArguments } from './validate.js';

/** 따라갈 수 있는 가장 깊은 단계. */
export const MAX_GRAPH_DEPTH = 3;
/** 한 방향에서 돌려주는 성취기준 수 상한. 넘으면 가까운 것부터 자르고 알린다. */
export const MAX_GRAPH_RESULTS = 60;
/** 답(실제로 내보내는 글자 수: 출처 포함, 들여쓴 JSON) 상한. 양쪽 3단계처럼 길면 내용 대신 좁혀 부르라는 안내를 준다 (다른 도구와 같은 4만 자). */
export const MAX_GRAPH_RESPONSE_CHARS = 40_000;

const DIRECTIONS = ['prerequisites', 'successors', 'both'] as const;
const DO_NOT_INVENT = '선수·후속 관계를 지어내지 마세요.';

const graphs = new WeakMap<Curriculum, PrerequisiteGraph>();

/** 엔진에 선수학습 그래프를 붙인다. 간선의 성취기준이 엔진에 모두 있어야 한다. 같은 엔진을 돌려준다. */
export function attachPrerequisiteGraph(curriculum: Curriculum, graph: PrerequisiteGraph): Curriculum {
  for (const edge of [...graph.edges, ...graph.crossSubjectEdges]) {
    for (const id of [edge.from, edge.to]) {
      if (!curriculum.getStandardById(id)) {
        throw new CurriculumDataError(`선수학습 그래프의 성취기준 '${id}' 가 성취기준 데이터에 없습니다.`);
      }
    }
  }
  graphs.set(curriculum, graph);
  return curriculum;
}

export const hasPrerequisiteGraph = (curriculum: Curriculum): boolean => graphs.has(curriculum);

const levelLabel = (curriculum: Curriculum, id: string): string => (
  curriculum.framework.schoolLevels.find((level) => level.id === id)?.label ?? id
);

function standardView(curriculum: Curriculum, standard: Standard): Record<string, unknown> {
  return {
    code: standard.code,
    ...(standard.id === standard.code ? {} : { id: standard.id }),
    statement: standard.statement,
    schoolLevel: levelLabel(curriculum, standard.schoolLevel),
    gradeGroup: standard.gradeGroup,
    subjectGroup: standard.subjectGroup,
    subject: standard.subject,
    area: standard.area,
    sourceDocument: standard.source.document ?? standard.source.book,
  };
}

function stepView(curriculum: Curriculum, step: GraphStep): Record<string, unknown> {
  const standard = curriculum.getStandardById(step.id)!;
  const via = curriculum.getStandardById(step.via)!;
  const edge: GraphEdge = step.edge;
  return {
    ...standardView(curriculum, standard),
    depth: step.depth,
    via: via.code,
    relation: edge.relation,
    method: edge.method,
    confidence: edge.confidence,
    evidence: edge.evidence,
    ...(edge.rule ? { rule: edge.rule } : {}),
  };
}

function findStandard(curriculum: Curriculum, code: string): Standard {
  const found = curriculum.getStandard(code);
  if (found.length === 0) throw new ToolInputError(unknownCodeMessage(curriculum, code));
  if (found.length > 1) {
    const ids = found.map((item) => `'${item.code}|${item.subject}'`).join(', ');
    throw new ToolInputError(`코드 '${code}' 는 과목 여러 개에 있습니다. code 에 ${ids} 처럼 과목을 붙여 주세요.`);
  }
  return found[0]!;
}

function walkView(
  curriculum: Curriculum, graph: PrerequisiteGraph, standard: Standard, direction: GraphDirection, depth: number, keep: (edge: GraphEdge) => boolean,
): { items: Array<Record<string, unknown>>; truncated: number } {
  const steps = graph.walk(standard.id, direction, depth, keep);
  return { items: steps.slice(0, MAX_GRAPH_RESULTS).map((step) => stepView(curriculum, step)), truncated: Math.max(0, steps.length - MAX_GRAPH_RESULTS) };
}

function graphInfo(graph: PrerequisiteGraph): Record<string, unknown> {
  const counts = Object.values(graph.info.counts);
  return {
    notice: graph.info.notice,
    rulesVersion: graph.info.rulesVersion,
    subjectGroups: graph.info.subjectGroups,
    methods: graph.info.methods,
    ...(graph.info.rules ? { rules: graph.info.rules } : {}),
    ...(graph.info.relations ? { relations: graph.info.relations } : {}),
    crossSubjectEdges: graph.crossSubjectEdges.length,
    reviewedEdges: counts.reduce((sum, item) => sum + item.reviewed, 0),
  };
}

function run(curriculum: Curriculum, args: ToolArguments): Record<string, unknown> {
  const graph = graphs.get(curriculum)!;
  const standard = findStandard(curriculum, String(args.code));
  const view = standardView(curriculum, standard);
  if (!graph.covers(standard.subjectGroup)) {
    return {
      standard: view,
      available: false,
      notice: `'${standard.subjectGroup}' 교과의 선수학습 그래프는 아직 없습니다. 있는 교과: ${graph.info.subjectGroups.join(', ')}. ${DO_NOT_INVENT}`,
      graph: graphInfo(graph),
    };
  }
  const direction = String(args.direction) as (typeof DIRECTIONS)[number];
  const depth = Number(args.depth);
  const includeNeedsReview = args.include_needs_review !== false;
  const includeCrossSubject = args.include_cross_subject !== false;
  const keep = (edge: GraphEdge): boolean => (
    (includeNeedsReview || edge.method !== 'needs_review') && (includeCrossSubject || edge.relation !== 'cross_subject')
  );
  const sides: GraphDirection[] = direction === 'both' ? ['prerequisites', 'successors'] : [direction];
  const payload: Record<string, unknown> = { standard: view, direction, depth, includeNeedsReview, includeCrossSubject };
  let total = 0;
  for (const side of sides) {
    const { items, truncated } = walkView(curriculum, graph, standard, side, depth, keep);
    payload[side] = items;
    total += items.length;
    if (truncated) payload[`${side}Truncated`] = `가까운 ${MAX_GRAPH_RESULTS}개만 줍니다 (${truncated}개 더 있음). depth 를 줄이거나 include_cross_subject·include_needs_review 를 꺼서 다시 불러 주세요.`;
  }
  if (total === 0) {
    payload.notice = `이 성취기준에는 그래프에 이어진 ${direction === 'successors' ? '후속' : direction === 'prerequisites' ? '선수' : '선수·후속'} 성취기준이 없습니다. ${DO_NOT_INVENT}`;
  }
  payload.graph = graphInfo(graph);
  return capResponse(curriculum, payload, MAX_GRAPH_RESPONSE_CHARS, 'direction 을 prerequisites 나 successors 하나만 주거나 depth 를 줄이거나 include_cross_subject 를 꺼서 다시 불러 주세요.', {
    standard: view, direction, depth, includeNeedsReview, includeCrossSubject,
  });
}

export const PREREQUISITES_TOOL: ToolDefinition = {
  name: 'find_prerequisites',
  title: '선수·후속 성취기준',
  requires: 'prerequisiteGraph',
  description: [
    '성취기준 코드 하나의 선수(앞 학년·학교급에서 먼저 배우는) 성취기준이나 후속 성취기준을 찾는다. 진단평가·보충 학습·단원 연계를 설계할 때 쓴다.',
    `같은 교과(군) 안에서(relation: prerequisite) 낮은 학년(군) → 높은 학년(군)으로 잇는다. 같은 학년(군) 안에서는 같은 과목·영역의 앞 코드 → 뒤 코드로만 잇는다 (rule: sequence). depth(최대 ${MAX_GRAPH_DEPTH})만큼 거슬러 올라가거나 내려간다.`,
    '결과마다 근거(evidence: 공유 핵심어, 같은 영역, 같은 핵심 아이디어, 학년 순서. note 는 근거가 나온 곳)와 만든 방식(method: auto 규칙 자동, needs_review 검수 필요, reviewed 사람 검수)을 준다.',
    'rule 이 붙은 결과는 빈 곳을 채우려고 더한 연결이다 (explanation 해설 낱말, core_idea 핵심 아이디어 낱말, unit 영역 낱말, sequence 같은 학년(군) 안 코드 순서. 뜻은 답의 graph.rules). 모두 needs_review 다.',
    '과목 사이 연결(relation: cross_subject)도 함께 준다: 다른 교과(군)의 선수 개념이 이 성취기준의 문장이나 해설에 쓰인 것 (수학 그래프 → 과학 운동 그래프, 과학 속력 → 수학 정비례). 낮은 학년(군) → 높은 학년(군)으로만 잇고 모두 needs_review 다. 결과의 subjectGroup 이 물은 성취기준과 다르다. include_cross_subject 를 끄면 뺀다.',
    `한 방향에서 가까운 것부터 ${MAX_GRAPH_RESULTS}개까지 주고 넘으면 잘렸다고 알린다 (depth 를 줄이거나 include_cross_subject 를 끈다). 코드가 두 과목에 쓰이면 '코드|과목' 으로 과목을 밝힌다.`,
    '연결은 성취기준 원문만으로 규칙에 따라 만든 참고용이며 사람 검수 전이다. 근거와 method 를 함께 밝히고, needs_review 연결은 확인이 필요하다고 알린다.',
    '그래프가 있는 교과(군)는 답의 graph.subjectGroups 에 나온다. 없는 교과(군)의 성취기준을 물으면 연결을 지어내지 않고 아직 없다고 알린다.',
    'Find prerequisite / follow-up Korean 2022 curriculum standards (rule-based, with evidence).',
  ].join('\n'),
  inputSchema: schema({
    code: text('성취기준 코드 (예: [9수01-02], 대괄호 없어도 됨)'),
    direction: text('찾을 쪽: prerequisites(선수), successors(후속), both(양쪽)', { enum: DIRECTIONS, default: 'prerequisites' }),
    depth: { type: 'integer', description: `몇 단계까지 따라갈지 (1~${MAX_GRAPH_DEPTH})`, minimum: 1, maximum: MAX_GRAPH_DEPTH, default: 1 },
    include_needs_review: flag('검수가 필요한(needs_review) 연결도 따라갈지', true),
    include_cross_subject: flag('다른 교과(군)와 이어진 과목 사이 연결(cross_subject)도 따라갈지. 모두 needs_review 라 include_needs_review 를 끄면 함께 빠진다', true),
  }, ['code']),
  run,
};
