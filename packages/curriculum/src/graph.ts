/**
 * 성취기준 선수학습 그래프 (`@teachwright/curriculum/graph`). node:fs 를 쓰지 않아 Workers 에서도 쓴다.
 * 데이터는 tools/curriculum-graph/build_graph.py 가 성취기준 원문만으로 만든 data/<나라>/<판>/graph/prerequisites.json 이다.
 * 간선은 선수(from) → 후속(to) 이고, 근거(evidence)와 만든 방식(method)이 붙는다.
 * 4판(빈 곳 채우기)에서 더한 간선에는 이은 규칙(rule)이, 그 근거에는 덧붙임(note)이 붙는다. 둘 다 없어도 되는 값이다.
 * 과목 사이 연결(4판)은 edges 가 아니라 crossSubjectEdges 에 따로 있고 relation 이 cross_subject 다.
 * edges 만 읽는 옛 코드는 같은 교과(군) 안 연결만 그대로 본다.
 */
import { CurriculumDataError } from './errors.js';

/** 판 폴더 안에서 그래프 파일의 자리. */
export const PREREQUISITE_GRAPH_FILE = 'graph/prerequisites.json';

export const GRAPH_METHODS = ['auto', 'needs_review', 'reviewed'] as const;
export type GraphMethod = (typeof GRAPH_METHODS)[number];
/** prerequisite: 같은 교과(군) 안의 선수 → 후속. cross_subject: 다른 교과(군)의 선수 개념 → 후속 (과목 사이). */
export const GRAPH_RELATIONS = ['prerequisite', 'cross_subject'] as const;
export type GraphRelation = (typeof GRAPH_RELATIONS)[number];
export const GRAPH_EVIDENCE_TYPES = ['shared_term', 'same_area', 'shared_core_idea', 'grade_order', 'caution'] as const;
export type GraphEvidenceType = (typeof GRAPH_EVIDENCE_TYPES)[number];

/** 4판에서 더한 간선의 rule 값. 그래프 머리말의 rules 에 뜻이 실린다. 모르는 값이 와도 읽는다 (새 규칙이 더해질 수 있다). */
export const GRAPH_RULES = ['explanation', 'core_idea', 'unit', 'sequence'] as const;

export interface GraphEvidence {
  type: GraphEvidenceType;
  text: string;
  /** 근거가 어디서 나왔는지 (후속 성취기준 해설, 같은 영역의 다른 성취기준, 같은 학년(군) 안 코드 순서, 핵심 아이디어 낱말 '대응 → 함수'). */
  note?: string;
}

export interface GraphEdge {
  /** 선수 성취기준 id */
  from: string;
  /** 후속 성취기준 id */
  to: string;
  /** edges 의 간선은 prerequisite, crossSubjectEdges 의 간선은 cross_subject */
  relation: GraphRelation;
  method: GraphMethod;
  /** 0~1. 공유 핵심어 점수를 줄인 값 (규칙 안에서의 상대적 세기일 뿐 확률이 아니다) */
  confidence: number;
  evidence: GraphEvidence[];
  /** 4판에서 더한 간선만: 이은 규칙 (GRAPH_RULES). 없으면 성취기준 문장끼리 낱말이 겹친 연결. 있으면 method 는 needs_review 다. */
  rule?: string;
}

export interface GraphGroupCounts {
  nodes: number;
  edges: number;
  auto: number;
  needs_review: number;
  reviewed: number;
}

export interface GraphData {
  schemaVersion: number;
  frameworkId: string;
  kind: 'prerequisiteGraph';
  rulesVersion: number;
  generator: string;
  notice: string;
  methods: Record<GraphMethod, string>;
  /** rule 값 → 뜻 (4판부터). */
  rules?: Record<string, string>;
  subjectGroups: string[];
  counts: Record<string, GraphGroupCounts>;
  /** 같은 교과(군) 안 연결 (relation: prerequisite) */
  edges: GraphEdge[];
  /** relation 값 → 뜻 (4판부터) */
  relations?: Record<string, string>;
  /** 과목 사이 연결 수: 전체와 '수학 → 과학' 같은 쌍별 (4판부터) */
  crossSubjectCounts?: { edges: number; pairs: Record<string, number> };
  /** 과목 사이 연결 (relation: cross_subject, 모두 needs_review). 없으면 과목 사이 연결이 없는 그래프다 (3판까지) */
  crossSubjectEdges?: GraphEdge[];
}

export type GraphDirection = 'prerequisites' | 'successors';

/** walk 결과 한 줄: id 는 찾은 성취기준, via 는 그것과 이어진 (한 단계 가까운) 성취기준, edge 는 그 둘 사이 간선. */
export interface GraphStep {
  id: string;
  depth: number;
  via: string;
  edge: GraphEdge;
}

export type GraphInfo = Omit<GraphData, 'edges' | 'crossSubjectEdges'>;

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null && !Array.isArray(value);
const fail = (message: string): never => { throw new CurriculumDataError(`선수학습 그래프 데이터가 맞지 않습니다: ${message}`); };

function readEdge(value: unknown, index: number, standardIds: ReadonlySet<string> | undefined, relation: GraphRelation = 'prerequisite'): GraphEdge {
  const where = `${relation === 'prerequisite' ? 'edges' : 'crossSubjectEdges'}[${index}]`;
  if (!isRecord(value)) return fail(`${where} 가 객체가 아닙니다.`);
  const { from, to, method, confidence, evidence } = value;
  if (typeof from !== 'string' || typeof to !== 'string') return fail(`${where} 의 from·to 가 글자가 아닙니다.`);
  if (from === to) return fail(`${where} 가 자기 자신('${from}')을 잇습니다.`);
  for (const id of [from, to]) {
    if (standardIds && !standardIds.has(id)) fail(`${where} 의 성취기준 '${id}' 가 성취기준 데이터에 없습니다.`);
  }
  if (value.relation !== relation) fail(`${where} 의 relation 은 ${relation} 여야 합니다.`);
  if (relation === 'cross_subject' && method !== 'needs_review') fail(`${where}: 과목 사이 연결은 needs_review 여야 합니다.`);
  if (!GRAPH_METHODS.includes(method as GraphMethod)) fail(`${where} 의 method '${String(method)}' 를 알 수 없습니다.`);
  if (typeof confidence !== 'number' || !(confidence > 0 && confidence <= 1)) fail(`${where} 의 confidence 는 0 초과 1 이하여야 합니다.`);
  if (!Array.isArray(evidence) || evidence.length === 0) return fail(`${where} 에 근거(evidence)가 없습니다.`);
  for (const item of evidence) {
    if (!isRecord(item) || !GRAPH_EVIDENCE_TYPES.includes(item.type as GraphEvidenceType) || typeof item.text !== 'string') {
      return fail(`${where} 의 근거 형식이 맞지 않습니다.`);
    }
    if (item.note !== undefined && typeof item.note !== 'string') fail(`${where} 의 근거 덧붙임(note)이 글자가 아닙니다.`);
  }
  if (value.rule !== undefined && (typeof value.rule !== 'string' || value.rule === '')) fail(`${where} 의 rule 이 글자가 아닙니다.`);
  if (value.rule !== undefined && method !== 'needs_review') fail(`${where}: rule 이 적힌 간선은 needs_review 여야 합니다.`);
  return value as unknown as GraphEdge;
}

/** 순환이 있으면 오류 (위상 정렬로 모든 노드를 지나지 못하면 순환). */
function assertAcyclic(edges: readonly GraphEdge[]): void {
  const next = new Map<string, string[]>();
  const indegree = new Map<string, number>();
  for (const item of edges) {
    next.set(item.from, [...(next.get(item.from) ?? []), item.to]);
    indegree.set(item.to, (indegree.get(item.to) ?? 0) + 1);
    if (!indegree.has(item.from)) indegree.set(item.from, 0);
  }
  const queue = [...indegree].filter(([, count]) => count === 0).map(([id]) => id);
  let visited = 0;
  while (queue.length) {
    const id = queue.pop()!;
    visited += 1;
    for (const to of next.get(id) ?? []) {
      const left = indegree.get(to)! - 1;
      indegree.set(to, left);
      if (left === 0) queue.push(to);
    }
  }
  if (visited !== indegree.size) fail('간선에 순환이 있습니다.');
}

export class PrerequisiteGraph {
  readonly info: GraphInfo;
  /** 같은 교과(군) 안 연결 (3판까지와 같은 뜻). 과목 사이 연결은 여기 없다. */
  readonly edges: readonly GraphEdge[];
  /** 과목 사이 연결. prerequisitesOf·successorsOf·walk 는 이것도 함께 준다 (relation 으로 구별). */
  readonly crossSubjectEdges: readonly GraphEdge[];
  private readonly incoming = new Map<string, GraphEdge[]>();
  private readonly outgoing = new Map<string, GraphEdge[]>();

  constructor(data: GraphData) {
    const { edges, crossSubjectEdges = [], ...info } = data;
    this.info = info;
    this.edges = edges;
    this.crossSubjectEdges = crossSubjectEdges;
    for (const item of [...edges, ...crossSubjectEdges]) {
      this.incoming.set(item.to, [...(this.incoming.get(item.to) ?? []), item]);
      this.outgoing.set(item.from, [...(this.outgoing.get(item.from) ?? []), item]);
    }
  }

  get edgeCount(): number {
    return this.edges.length;
  }

  /** 이 교과(군)의 그래프가 실렸는가. */
  covers(subjectGroup: string): boolean {
    return this.info.subjectGroups.includes(subjectGroup);
  }

  /** 바로 앞 단계(선수) 간선. 같은 교과(군) 안 연결 다음에 과목 사이 연결(relation: cross_subject)이 온다. */
  prerequisitesOf(id: string): readonly GraphEdge[] {
    return this.incoming.get(id) ?? [];
  }

  /** 바로 뒤 단계(후속) 간선. */
  successorsOf(id: string): readonly GraphEdge[] {
    return this.outgoing.get(id) ?? [];
  }

  /**
   * id 에서 한쪽 방향으로 depth 단계까지 따라간다 (너비 우선). 한 성취기준은 가장 가까운 깊이에서 한 번만 준다.
   * 같은 깊이 안에서는 id 순서. keep 이 false 인 간선은 따라가지 않는다.
   */
  walk(id: string, direction: GraphDirection, depth: number, keep: (edge: GraphEdge) => boolean = () => true): GraphStep[] {
    const seen = new Set([id]);
    const steps: GraphStep[] = [];
    let frontier = [id];
    for (let level = 1; level <= depth && frontier.length; level += 1) {
      const found: GraphStep[] = [];
      for (const current of frontier) {
        const edges = direction === 'prerequisites' ? this.prerequisitesOf(current) : this.successorsOf(current);
        for (const item of edges.filter(keep)) {
          const other = direction === 'prerequisites' ? item.from : item.to;
          if (seen.has(other)) continue;
          seen.add(other);
          found.push({ id: other, depth: level, via: current, edge: item });
        }
      }
      found.sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
      steps.push(...found);
      frontier = found.map((step) => step.id);
    }
    return steps;
  }
}

/** JSON 값으로 그래프를 만든다. standardIds 를 주면 간선의 성취기준이 모두 그 안에 있는지도 본다. */
export function prerequisiteGraphFromData(input: unknown, standardIds?: ReadonlySet<string>): PrerequisiteGraph {
  if (!isRecord(input) || input.kind !== 'prerequisiteGraph') return fail("kind 가 'prerequisiteGraph' 가 아닙니다.");
  if (!Array.isArray(input.edges) || !Array.isArray(input.subjectGroups)) return fail('edges·subjectGroups 가 배열이 아닙니다.');
  if (!isRecord(input.counts) || !isRecord(input.methods) || typeof input.notice !== 'string') return fail('counts·methods·notice 가 없습니다.');
  if (input.crossSubjectEdges !== undefined && !Array.isArray(input.crossSubjectEdges)) return fail('crossSubjectEdges 가 배열이 아닙니다.');
  const edges = input.edges.map((item, index) => readEdge(item, index, standardIds));
  const crossSubjectEdges = (input.crossSubjectEdges ?? []).map((item, index) => readEdge(item, index, standardIds, 'cross_subject'));
  const inside = new Set(edges.map((item) => `${item.from}\n${item.to}`));
  for (const item of crossSubjectEdges) {
    if (inside.has(`${item.from}\n${item.to}`)) fail(`과목 사이 연결 '${item.from}' → '${item.to}' 가 edges 에도 있습니다.`);
  }
  assertAcyclic([...edges, ...crossSubjectEdges]);
  return new PrerequisiteGraph({ ...(input as unknown as GraphData), edges, crossSubjectEdges });
}
