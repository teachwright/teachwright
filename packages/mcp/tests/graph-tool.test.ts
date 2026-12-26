import { loadCurriculum, loadPrerequisiteGraph } from '@teachwright/curriculum';
import { prerequisiteGraphFromData } from '@teachwright/curriculum/graph';
import { describe, expect, it } from 'vitest';

import { attachPrerequisiteGraph, hasPrerequisiteGraph } from '../src/graph-tool.js';
import { availableTools, callTool } from '../src/server.js';

const plain = loadCurriculum();
const curriculum = attachPrerequisiteGraph(loadCurriculum(), loadPrerequisiteGraph()!);
const allStandards = curriculum.listSubjects().flatMap((subject) => (curriculum.getSubject(subject.id)?.areas ?? []).flatMap((area) => area.standards));

function run(input: unknown, engine = curriculum): { isError: boolean; text: string; data: any } {
  const result = callTool(engine, 'find_prerequisites', input);
  const first = result.content[0];
  const text = first?.type === 'text' ? first.text : '';
  return { isError: result.isError === true, text, data: result.isError ? null : JSON.parse(text) };
}

describe('find_prerequisites: 그래프가 실렸을 때만 내놓는다', () => {
  it('그래프를 붙이지 않은 엔진에는 도구가 없고, 부르면 왜 없는지 알린다', () => {
    expect(hasPrerequisiteGraph(plain)).toBe(false);
    expect(availableTools(plain).map((tool) => tool.name)).not.toContain('find_prerequisites');
    expect(run({ code: '[9수01-02]' }, plain).text).toContain("'find_prerequisites' 도구는 없습니다 (이 서버에는 이 도구에 필요한 선수학습 그래프 데이터가 실려 있지 않습니다)");
    expect(availableTools(curriculum).map((tool) => tool.name)).toContain('find_prerequisites');
  });

  it('붙일 때 간선의 성취기준이 엔진에 다 있는지 본다', () => {
    const bad = prerequisiteGraphFromData({
      kind: 'prerequisiteGraph', notice: '시험', methods: {}, counts: {}, subjectGroups: ['수학'],
      edges: [{ from: '[9수01-02]', to: '[99없음-01]', relation: 'prerequisite', method: 'auto', confidence: 0.5, evidence: [{ type: 'shared_term', text: '수' }] }],
    });
    expect(() => attachPrerequisiteGraph(loadCurriculum(), bad)).toThrow("'[99없음-01]'");
  });
});

describe('find_prerequisites: 선수·후속 성취기준', () => {
  it('선수 성취기준을 근거·method·고시 출처와 함께 준다 (기본: 선수, 깊이 1)', () => {
    const { isError, data } = run({ code: '9수01-02' });
    expect(isError).toBe(false);
    expect(data.standard).toMatchObject({ code: '[9수01-02]', schoolLevel: '중학교', gradeGroup: '중학교 1~3학년', subjectGroup: '수학' });
    expect(data.direction).toBe('prerequisites');
    expect(data.successors).toBeUndefined();
    const gcd = data.prerequisites.find((item: any) => item.code === '[6수01-04]');
    expect(gcd).toMatchObject({ depth: 1, via: '[9수01-02]', gradeGroup: '초등학교 5~6학년', schoolLevel: '초등학교', method: 'needs_review' });
    expect(gcd.statement).toContain('최대공약수');
    expect(gcd.evidence).toContainEqual({ type: 'shared_term', text: '최대공약수' });
    expect(gcd.sourceDocument).toContain('초등학교 교육과정');
    expect(data.graph.reviewedEdges).toBe(0);
    expect(data.graph.notice).toContain('참고용');
    expect(data.source).toBeDefined();
  });

  it('후속·양쪽, 깊이, needs_review 빼기', () => {
    expect(run({ code: '[6수01-04]', direction: 'successors' }).data.successors.map((item: any) => item.code)).toContain('[9수01-02]');
    const both = run({ code: '[6수01-12]', direction: 'both', depth: 2 }).data;
    expect(both.prerequisites.length).toBeGreaterThan(0);
    expect(both.successors.length).toBeGreaterThan(0);
    expect(both.prerequisites.some((item: any) => item.depth === 2)).toBe(true);
    const strict = run({ code: '[10공수1-02-05]', direction: 'prerequisites', depth: 3, include_needs_review: false }).data;
    expect(strict.prerequisites.every((item: any) => item.method === 'auto')).toBe(true);
    expect(strict.includeNeedsReview).toBe(false);
  });

  it.each([
    ['과학', '[9과07-04]', '[4과13-01]', '위상변화'],
    ['국어', '[10공국2-04-02]', '[9국04-06]', '맞춤법'],
    ['영어', '[6영02-03]', '[4영02-02]', '알파벳'],
    ['사회', '[9사(일사)06-01]', '[6사03-01]', '헌법'],
  ])('%s 성취기준도 선수 성취기준을 근거와 함께 준다 (%s ← %s)', (group, code, prerequisite, term) => {
    const { isError, data } = run({ code });
    expect(isError).toBe(false);
    expect(data.standard.subjectGroup).toBe(group);
    expect(data.graph.subjectGroups).toContain(group);
    const found = data.prerequisites.find((item: any) => item.code === prerequisite);
    expect(found.evidence).toContainEqual({ type: 'shared_term', text: term });
    expect(['auto', 'needs_review']).toContain(found.method);
    expect(data.prerequisites.every((item: any) => item.subjectGroup === group)).toBe(true);
  });

  it('4판: 빈 곳을 채운 연결은 rule 과 근거 덧붙임을 함께 주고, 규칙의 뜻을 graph.rules 로 준다', () => {
    const { data } = run({ code: '[9수02-14]', direction: 'both' });
    const direct = data.prerequisites.find((item: any) => item.code === '[9수02-07]');
    expect(direct).toMatchObject({ rule: 'core_idea', method: 'needs_review', gradeGroup: '중학교 1~3학년' });
    expect(data.prerequisites.find((item: any) => item.code === '[6수02-01]').evidence).toContainEqual({ type: 'shared_core_idea', text: 'ci:math:007', note: '대응 → 함수' });
    expect(data.successors.find((item: any) => item.code === '[9수02-15]')).toMatchObject({ rule: 'sequence', method: 'needs_review' });
    expect(Object.keys(data.graph.rules)).toEqual(['explanation', 'core_idea', 'unit', 'sequence']);
    const chain = run({ code: '[9수02-14]', depth: 2 }).data.prerequisites.map((item: any) => item.code);
    expect(chain).toEqual(expect.arrayContaining(['[9수02-07]', '[6수02-04]']));
    const old = run({ code: '9수01-02' }).data.prerequisites.find((item: any) => item.code === '[6수01-04]');
    expect(old.rule).toBeUndefined();
    const strict = run({ code: '[9수02-14]', include_needs_review: false }).data;
    expect(strict.prerequisites.every((item: any) => item.rule === undefined)).toBe(true);
  });

  it('과목 사이 연결을 relation: cross_subject 로 구별해 주고, include_cross_subject 를 끄면 뺀다', () => {
    const { data } = run({ code: '[9과19-01]' });
    expect(data.includeCrossSubject).toBe(true);
    const math = data.prerequisites.find((item: any) => item.code === '[6수04-03]');
    expect(math).toMatchObject({ relation: 'cross_subject', method: 'needs_review', subjectGroup: '수학', gradeGroup: '초등학교 5~6학년', depth: 1 });
    expect(math.evidence).toEqual([{ type: 'shared_term', text: '그래프' }, { type: 'grade_order', text: '초등학교 5~6학년 → 중학교 1~3학년' }]);
    expect(data.prerequisites.filter((item: any) => item.subjectGroup === '과학').every((item: any) => item.relation === 'prerequisite')).toBe(true);
    expect(data.graph.crossSubjectEdges).toBeGreaterThan(40);
    expect(Object.keys(data.graph.relations)).toEqual(['prerequisite', 'cross_subject']);

    const without = run({ code: '[9과19-01]', include_cross_subject: false }).data;
    expect(without.includeCrossSubject).toBe(false);
    expect(without.prerequisites.every((item: any) => item.relation === 'prerequisite' && item.subjectGroup === '과학')).toBe(true);
    expect(run({ code: '[9과19-01]', include_needs_review: false }).data.prerequisites.every((item: any) => item.relation === 'prerequisite')).toBe(true);

    const speed = run({ code: '[6과10-02]', direction: 'successors' }).data.successors.find((item: any) => item.code === '[9수02-07]');
    expect(speed).toMatchObject({ relation: 'cross_subject', subjectGroup: '수학' });
    expect(speed.evidence).toContainEqual({ type: 'shared_term', text: '속력', note: '후속 성취기준 해설' });
    // 과목 사이 연결을 지나 그 교과 안의 선수까지 거슬러 올라간다 (수학 정비례 ← 과학 속력, 수학 비례식)
    const chain = run({ code: '[9수02-14]', depth: 2 }).data.prerequisites;
    expect(chain.find((item: any) => item.code === '[6과10-02]')).toMatchObject({ depth: 2, via: '[9수02-07]', relation: 'cross_subject' });
    expect(run({ code: '9수01-02' }).data.prerequisites.every((item: any) => item.relation === 'prerequisite')).toBe(true);
    expect(run({ code: '[9과19-01]', include_cross_subject: 'no' }).text).toContain("'include_cross_subject'");
  });

  it('붙일 때 과목 사이 연결의 성취기준도 엔진에 다 있는지 본다', () => {
    const bad = prerequisiteGraphFromData({
      kind: 'prerequisiteGraph', notice: '시험', methods: {}, counts: {}, subjectGroups: ['수학'], edges: [],
      crossSubjectEdges: [{ from: '[99없음-02]', to: '[9수01-02]', relation: 'cross_subject', method: 'needs_review', confidence: 0.5, evidence: [{ type: 'shared_term', text: '수' }] }],
    });
    expect(() => attachPrerequisiteGraph(loadCurriculum(), bad)).toThrow("'[99없음-02]'");
  });

  it('연결이 없으면 지어내지 말라고 알린다', () => {
    const lonely = allStandards.find((item) => item.subjectGroup === '수학' && run({ code: item.id, direction: 'both' }).data.prerequisites.length === 0
      && run({ code: item.id, direction: 'both' }).data.successors.length === 0)!;
    expect(run({ code: lonely.id, direction: 'both' }).data.notice).toContain('지어내지');
  });

  it('그래프가 없는 교과는 있는 교과를 알려 준다', () => {
    const outside = allStandards.find((item) => !loadPrerequisiteGraph()!.covers(item.subjectGroup));
    if (!outside) return;
    const { data } = run({ code: outside.id });
    expect(data.available).toBe(false);
    expect(data.notice).toContain('아직 없습니다');
    expect(data.notice).toContain('수학');
  });

  it('잘못된 입력은 한국어 오류', () => {
    expect(run({}).text).toContain("'code'");
    expect(run({ code: '[9수99-99]' }).text).toContain("성취기준 코드 '[9수99-99]'을(를) 찾지 못했습니다");
    expect(run({ code: '[9수01-02]', depth: 4 }).text).toContain("'depth' 값은 3 이하여야 합니다");
    expect(run({ code: '[9수01-02]', direction: 'sideways' }).text).toContain('쓸 수 있는 값: prerequisites, successors, both');
    expect(run({ code: '[12심독01-01]' }).text).toContain('과목 여러 개');
  });
});
