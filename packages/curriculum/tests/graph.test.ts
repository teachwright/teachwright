import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

import { describe, expect, it } from 'vitest';

import { loadCurriculum, loadPrerequisiteGraph } from '../src/index.js';
import { GRAPH_RULES, PREREQUISITE_GRAPH_FILE, prerequisiteGraphFromData, type GraphData } from '../src/graph.js';

const graph = loadPrerequisiteGraph()!;
const curriculum = loadCurriculum();

const tiny = (edges: unknown[], extra: Record<string, unknown> = {}): Record<string, unknown> => ({
  schemaVersion: 1, frameworkId: 'kr-2022', kind: 'prerequisiteGraph', rulesVersion: 1, generator: 'test', notice: '시험',
  methods: { auto: 'a', needs_review: 'n', reviewed: 'r' }, subjectGroups: ['수학'], counts: {}, edges, ...extra,
});
const edge = (from: string, to: string, method = 'auto'): Record<string, unknown> => ({
  from, to, relation: 'prerequisite', method, confidence: 0.5, evidence: [{ type: 'shared_term', text: '분수' }],
});

describe('선수학습 그래프 읽기', () => {
  it('패키지에 실린 그래프를 읽고, 모든 간선의 성취기준이 엔진에 있다', () => {
    expect(PREREQUISITE_GRAPH_FILE).toBe('graph/prerequisites.json');
    expect(graph.info.subjectGroups).toEqual(['수학', '과학', '국어', '영어', '사회']);
    expect(graph.info.rulesVersion).toBe(4);
    expect(Object.keys(graph.info.rules!).sort()).toEqual([...GRAPH_RULES].sort());
    for (const group of graph.info.subjectGroups) {
      expect(graph.info.counts[group]!.edges).toBeGreaterThan(50);
      expect(graph.info.counts[group]!.reviewed).toBe(0);
    }
    expect(Object.values(graph.info.counts).reduce((sum, item) => sum + item.edges, 0)).toBe(graph.edgeCount);
    expect(graph.edgeCount).toBeGreaterThan(100);
    for (const item of graph.edges) {
      expect(curriculum.getStandardById(item.from)).toBeDefined();
      expect(curriculum.getStandardById(item.to)).toBeDefined();
    }
  });

  it('모든 간선은 같은 교과(군) 안에서 잇고, 그 교과(군)는 그래프가 있다고 밝힌 것이다', () => {
    for (const item of graph.edges) {
      const from = curriculum.getStandardById(item.from)!;
      const to = curriculum.getStandardById(item.to)!;
      expect(from.subjectGroup).toBe(to.subjectGroup);
      expect(graph.covers(to.subjectGroup)).toBe(true);
    }
  });

  it.each([
    ['과학', '[4과13-01]', '[9과07-04]', '위상변화'],
    ['국어', '[9국04-06]', '[10공국2-04-02]', '맞춤법'],
    ['영어', '[4영02-02]', '[6영02-03]', '알파벳'],
    ['사회', '[6사03-01]', '[9사(일사)06-01]', '헌법'],
  ])('%s: 표본에서 맞다고 본 연결이 있다 (%s → %s)', (group, from, to, term) => {
    const found = graph.prerequisitesOf(to).find((item) => item.from === from);
    expect(found?.evidence).toContainEqual({ type: 'shared_term', text: term });
    expect(curriculum.getStandardById(to)!.subjectGroup).toBe(group);
  });

  it.each([
    ['[6수02-04]', '[9수02-07]', 'core_idea', { type: 'shared_core_idea', text: 'ci:math:005', note: '비례 → 비례' }],
    ['[6수02-01]', '[9수02-14]', 'core_idea', { type: 'shared_core_idea', text: 'ci:math:007', note: '대응 → 함수' }],
    ['[9수02-14]', '[9수02-15]', 'sequence', { type: 'grade_order', text: '중학교 1~3학년 → 중학교 1~3학년', note: '같은 학년(군) 안 코드 순서' }],
    ['[6수04-05]', '[9수04-06]', 'explanation', { type: 'shared_term', text: '가능성', note: '후속 성취기준 해설' }],
  ])('4판: 빈 곳을 채운 연결에는 rule 과 근거 덧붙임(note)이 있고 needs_review 다 (%s → %s, %s)', (from, to, rule, evidence) => {
    const found = graph.prerequisitesOf(to).find((item) => item.from === from);
    expect(found).toMatchObject({ rule, method: 'needs_review', relation: 'prerequisite' });
    expect(found!.evidence).toContainEqual(evidence);
  });

  it('4판: rule 이 붙은 간선은 모두 needs_review 이고, rule 값은 머리말 rules 에 뜻이 있다', () => {
    const added = graph.edges.filter((item) => item.rule !== undefined);
    expect(added.length).toBeGreaterThan(250);
    expect(added.every((item) => item.method === 'needs_review' && item.rule! in graph.info.rules!)).toBe(true);
    expect(graph.edges.filter((item) => item.rule === undefined).length).toBeGreaterThanOrEqual(921);
  });

  it('과목 사이 연결은 edges 와 따로 있고, 다른 교과(군)끼리 낮은 학년(군) → 높은 학년(군)으로만 잇는다', () => {
    const order = ['초등학교 1~2학년', '초등학교 3~4학년', '초등학교 5~6학년', '중학교 1~3학년', '고등학교 공통 과목', '고등학교 선택 과목'];
    expect(graph.crossSubjectEdges.length).toBe(graph.info.crossSubjectCounts!.edges);
    expect(graph.crossSubjectEdges.length).toBeGreaterThan(40);
    expect(Object.keys(graph.info.relations!)).toEqual(['prerequisite', 'cross_subject']);
    expect(graph.edges.every((item) => item.relation === 'prerequisite')).toBe(true);
    const pairs: Record<string, number> = {};
    for (const item of graph.crossSubjectEdges) {
      const from = curriculum.getStandardById(item.from)!;
      const to = curriculum.getStandardById(item.to)!;
      expect(item).toMatchObject({ relation: 'cross_subject', method: 'needs_review' });
      expect(from.subjectGroup).not.toBe(to.subjectGroup);
      expect(graph.covers(from.subjectGroup) && graph.covers(to.subjectGroup)).toBe(true);
      expect(order.indexOf(from.gradeGroup)).toBeLessThan(order.indexOf(to.gradeGroup));
      const pair = `${from.subjectGroup} → ${to.subjectGroup}`;
      pairs[pair] = (pairs[pair] ?? 0) + 1;
    }
    expect(pairs).toEqual(graph.info.crossSubjectCounts!.pairs);
    expect(Object.keys(pairs)).toEqual(expect.arrayContaining(['수학 → 과학', '과학 → 수학', '수학 → 사회', '국어 → 영어']));
  });

  it.each([
    ['[6수04-03]', '[9과19-01]', { type: 'shared_term', text: '그래프' }],
    ['[6과10-02]', '[9수02-07]', { type: 'shared_term', text: '속력', note: '후속 성취기준 해설' }],
    ['[4수04-01]', '[6사10-02]', { type: 'shared_term', text: '그래프', note: '후속 성취기준 해설' }],
    ['[9사(일사)10-03]', '[12경수01-02]', { type: 'shared_term', text: '환율' }],
  ])('과목 사이 연결을 선수·후속 찾기가 함께 준다 (%s → %s)', (from, to, evidence) => {
    const found = graph.prerequisitesOf(to).find((item) => item.from === from);
    expect(found).toMatchObject({ relation: 'cross_subject', method: 'needs_review' });
    expect(found!.evidence).toContainEqual(evidence);
    expect(graph.successorsOf(from).map((item) => item.to)).toContain(to);
    expect(graph.edges.some((item) => item.from === from && item.to === to)).toBe(false);
    expect(graph.walk(to, 'prerequisites', 1, (item) => item.relation !== 'cross_subject').map((step) => step.id)).not.toContain(from);
  });

  it('crossSubjectEdges 가 없는 옛 그래프도 읽고, 형식이 틀린 과목 사이 연결은 막는다', () => {
    const old = prerequisiteGraphFromData(tiny([edge('A', 'B')]));
    expect(old.crossSubjectEdges).toEqual([]);
    const cross = (from: string, to: string, extra: Record<string, unknown> = {}): Record<string, unknown> => (
      { ...edge(from, to, 'needs_review'), relation: 'cross_subject', ...extra }
    );
    const both = prerequisiteGraphFromData(tiny([edge('A', 'B')], { crossSubjectEdges: [cross('X', 'B')] }));
    expect(both.edgeCount).toBe(1);
    expect(both.prerequisitesOf('B').map((item) => [item.from, item.relation])).toEqual([['A', 'prerequisite'], ['X', 'cross_subject']]);
    expect(both.walk('B', 'prerequisites', 1).map((step) => step.id)).toEqual(['A', 'X']);
    expect('crossSubjectEdges' in both.info).toBe(false);
    expect(() => prerequisiteGraphFromData(tiny([], { crossSubjectEdges: {} }))).toThrow('crossSubjectEdges');
    expect(() => prerequisiteGraphFromData(tiny([], { crossSubjectEdges: [edge('X', 'B', 'needs_review')] }))).toThrow('cross_subject');
    expect(() => prerequisiteGraphFromData(tiny([cross('X', 'B')]))).toThrow('prerequisite');
    expect(() => prerequisiteGraphFromData(tiny([], { crossSubjectEdges: [cross('X', 'B', { method: 'auto' })] }))).toThrow('needs_review');
    expect(() => prerequisiteGraphFromData(tiny([edge('A', 'B')], { crossSubjectEdges: [cross('A', 'B')] }))).toThrow('edges 에도');
    expect(() => prerequisiteGraphFromData(tiny([edge('A', 'B')], { crossSubjectEdges: [cross('B', 'A')] }))).toThrow('순환');
    expect(() => prerequisiteGraphFromData(tiny([], { crossSubjectEdges: [cross('X', 'B')] }), new Set(['B']))).toThrow("'X'");
  });

  it('rule·note 가 없는 옛 그래프(3판까지)도 그대로 읽고, 형식이 틀린 rule·note 는 막는다', () => {
    expect(prerequisiteGraphFromData(tiny([edge('A', 'B')])).edges[0]!.rule).toBeUndefined();
    const added = { ...edge('A', 'B', 'needs_review'), rule: 'sequence', evidence: [{ type: 'grade_order', text: '중학교 1~3학년 → 중학교 1~3학년', note: '같은 학년(군) 안 코드 순서' }] };
    expect(prerequisiteGraphFromData(tiny([added])).edges[0]).toMatchObject({ rule: 'sequence' });
    expect(prerequisiteGraphFromData(tiny([{ ...added, rule: '새규칙' }])).edgeCount).toBe(1);
    expect(() => prerequisiteGraphFromData(tiny([{ ...added, rule: 3 }]))).toThrow('rule');
    expect(() => prerequisiteGraphFromData(tiny([{ ...added, method: 'auto' }]))).toThrow('needs_review');
    expect(() => prerequisiteGraphFromData(tiny([{ ...added, evidence: [{ type: 'shared_term', text: '수', note: 1 }] }]))).toThrow('note');
  });

  it('측정 대상이 다른 연결은 caution 근거를 달고 needs_review 다', () => {
    const lengthToWeight = graph.edges.find((item) => item.from === '[2수03-13]' && item.to === '[4수03-23]');
    expect(lengthToWeight).toMatchObject({ method: 'needs_review' });
    expect(lengthToWeight!.evidence).toContainEqual({ type: 'caution', text: '측정 대상이 다름: 길이 → 무게' });
    const caution = { from: '[6수01-04]', to: '[9수01-02]', relation: 'prerequisite', method: 'needs_review', confidence: 0.5,
      evidence: [{ type: 'shared_term', text: '덧셈' }, { type: 'caution', text: '측정 대상이 다름: 길이 → 무게' }] };
    expect(prerequisiteGraphFromData(tiny([caution])).edgeCount).toBe(1);
  });

  it('그래프 파일이 없는 데이터 폴더에서는 null', () => {
    const empty = mkdtempSync(join(tmpdir(), 'tw-graph-'));
    try {
      expect(loadPrerequisiteGraph({ dataDir: empty })).toBeNull();
    } finally {
      rmSync(empty, { recursive: true, force: true });
    }
  });

  it('형식이 틀리면 한국어 데이터 오류를 낸다', () => {
    expect(() => prerequisiteGraphFromData({ ...tiny([]), kind: 'x' })).toThrow('선수학습 그래프');
    expect(() => prerequisiteGraphFromData(tiny([edge('A', 'A')]))).toThrow('자기 자신');
    expect(() => prerequisiteGraphFromData(tiny([edge('A', 'B', 'guess')]))).toThrow("method 'guess'");
    expect(() => prerequisiteGraphFromData(tiny([edge('A', 'B'), edge('B', 'A')]))).toThrow('순환');
    expect(() => prerequisiteGraphFromData(tiny([edge('A', 'B')]), new Set(['A']))).toThrow("'B'");
    expect(() => prerequisiteGraphFromData(tiny([{ ...edge('A', 'B'), evidence: [] }]))).toThrow('근거');
  });
});

describe('선수·후속 찾기', () => {
  it('바로 앞·뒤 연결을 준다 (최대공약수: 초등학교 5~6학년 → 중학교 1~3학년)', () => {
    expect(graph.prerequisitesOf('[9수01-02]').map((item) => item.from)).toContain('[6수01-04]');
    expect(graph.successorsOf('[6수01-04]').map((item) => item.to)).toContain('[9수01-02]');
    expect(graph.prerequisitesOf('없는코드')).toEqual([]);
  });

  it('깊이만큼 따라가고, 한 성취기준은 가장 가까운 깊이에서 한 번만 준다', () => {
    const data = tiny([edge('A', 'B'), edge('B', 'C'), edge('A', 'C', 'needs_review'), edge('C', 'D')]) as unknown as GraphData;
    const small = prerequisiteGraphFromData(data);
    expect(small.walk('D', 'prerequisites', 1).map((step) => [step.id, step.depth])).toEqual([['C', 1]]);
    expect(small.walk('D', 'prerequisites', 3).map((step) => [step.id, step.depth])).toEqual([['C', 1], ['A', 2], ['B', 2]]);
    expect(small.walk('D', 'prerequisites', 3, (item) => item.method !== 'needs_review').map((step) => step.id)).toEqual(['C', 'B', 'A']);
    expect(small.walk('A', 'successors', 2).map((step) => [step.id, step.depth, step.via])).toEqual([['B', 1, 'A'], ['C', 1, 'A'], ['D', 2, 'C']]);
  });
});
