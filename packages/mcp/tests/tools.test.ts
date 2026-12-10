import { loadCurriculum } from '@teachwright/curriculum';
import { describe, expect, it } from 'vitest';

import { TOOLS, callTool, validateArguments } from '../src/server.js';

const curriculum = loadCurriculum();

function run(name: string, input?: unknown): { isError: boolean; text: string; data: any } {
  const result = callTool(curriculum, name, input);
  const first = result.content[0];
  const text = first?.type === 'text' ? first.text : '';
  return { isError: result.isError === true, text, data: result.isError ? null : JSON.parse(text) };
}

describe('도구 목록', () => {
  it('v0.1 도구 다섯 개를 내놓고, 모두 입력 형식과 설명이 있다', () => {
    expect(TOOLS.map((tool) => tool.name)).toEqual(['search_curriculum', 'get_standard', 'list_subjects', 'get_subject', 'get_core_ideas']);
    for (const tool of TOOLS) {
      expect(tool.description.length).toBeGreaterThan(40);
      expect(tool.inputSchema.additionalProperties).toBe(false);
      for (const name of tool.inputSchema.required) expect(tool.inputSchema.properties[name]).toBeDefined();
    }
  });
});

describe('모든 답에 출처가 붙는다', () => {
  const calls: Array<[string, unknown]> = [
    ['search_curriculum', { query: '광합성' }],
    ['get_standard', { code: '9과01-01' }],
    ['list_subjects', {}],
    ['list_subjects', { school_level: '중학교' }],
    ['get_subject', { subject: '과학', school_level: '중학교' }],
    ['get_core_ideas', { subject: '수학', school_level: '중학교' }],
  ];
  it.each(calls)('%s', (name, input) => {
    const { isError, data } = run(name, input);
    expect(isError).toBe(false);
    expect(data.source.notices).toEqual(['교육부 고시 제2022-33호', '국가교육위원회 고시 제2024-3호']);
    expect(data.source.dataSource).toBe('greatsong/k-curriculum-2022 v3.0.1 (CC BY 4.0)');
    expect(data.source.license).toBe('CC BY 4.0');
  });
});

describe('search_curriculum', () => {
  it('낱말로 찾고 조건으로 좁힌다', () => {
    const { data } = run('search_curriculum', { query: '지속 가능한 삶', school_level: '중', subject: '과학', limit: 3 });
    expect(data.returned).toBeLessThanOrEqual(3);
    expect(data.results[0]).toMatchObject({ schoolLevel: '중학교', subject: '과학', origin: 'official', sourceDocument: '[별책9] 과학과 교육과정' });
    expect(data.results.map((item: any) => item.code)).toContain('[9과01-03]');
    expect(data.results[0].explanation).toBeUndefined();
  });

  it('해설을 달라고 하면 함께 준다', () => {
    const { data } = run('search_curriculum', { query: '9과01-01', include_explanation: true });
    expect(data.results[0].code).toBe('[9과01-01]');
    expect(data.results[0].explanation).toContain('탐구');
  });

  it('찾은 것이 없으면 지어내지 말라고 알려 준다', () => {
    const { data, isError } = run('search_curriculum', { query: '없는낱말없는낱말' });
    expect(isError).toBe(false);
    expect(data.total).toBe(0);
    expect(data.notice).toContain('지어내지 마세요');
  });
});

describe('get_standard', () => {
  it('원문 문장, 해설, 핵심 아이디어를 준다', () => {
    const { data } = run('get_standard', { code: '[9수01-01]' });
    expect(data.count).toBe(1);
    const [standard] = data.standards;
    expect(standard.statement.length).toBeGreaterThan(10);
    expect(standard.coreIdeas.link).toBe('area');
    expect(standard.coreIdeas.linkOrigin).toBe('interpretation');
    expect(standard.coreIdeas.items[0].source).toContain('별책8');
  });

  it('두 과목에 쓰인 코드는 둘 다 주고 알림을 붙인다', () => {
    const { data } = run('get_standard', { code: '12심독01-01', include_core_ideas: false });
    expect(data.count).toBe(2);
    expect(data.notice).toContain('두 과목');
    expect(data.standards[0].coreIdeas).toBeUndefined();
  });

  it('없는 코드는 비슷한 코드와 함께 한국어 오류를 낸다', () => {
    const { isError, text } = run('get_standard', { code: '[9과01-99]' });
    expect(isError).toBe(true);
    expect(text).toContain("오류: 성취기준 코드 '[9과01-99]'을(를) 찾지 못했습니다.");
    expect(text).toContain('[9과01-01]');
  });
});

describe('list_subjects 와 get_subject', () => {
  it('입력이 없으면 요약을, 조건이 있으면 과목 목록을 준다', () => {
    expect(run('list_subjects').data.totalSubjects).toBe(264);
    const { data } = run('list_subjects', { school_level: '고등학교', subject_group: '수학' });
    expect(data.count).toBe(13);
    expect(data.subjects[0].id).toMatch(/^high:수학:/);
  });

  it('과목의 성취기준을 영역별로 준다', () => {
    const { data } = run('get_subject', { subject: 'middle:과학:과학', area: '생물의 구성' });
    expect(data.areaCount).toBe(1);
    expect(data.areas[0].standards.map((item: any) => item.code)).toEqual(['[9과02-01]', '[9과02-02]', '[9과02-03]', '[9과02-04]', '[9과02-05]']);
  });

  it('이름이 여러 과목과 맞으면 오류 대신 후보 요약을 주고 subject_id 를 안내한다', () => {
    const { isError, data } = run('get_subject', { subject: '과학' });
    expect(isError).toBe(false);
    expect(data.matchCount).toBe(2);
    expect(data.notice).toContain('subject_id');
    expect(data.candidates.map((item: any) => item.id)).toEqual(['elementary:과학:과학', 'middle:과학:과학']);
    expect(data.source.notices).toContain('교육부 고시 제2022-33호');
  });

  it('학교급으로도 가를 수 없는 통합사회는 통합사회1·2 요약을 함께 준다', () => {
    const { isError, data } = run('get_subject', { subject: '통합사회', school_level: '고등학교' });
    expect(isError).toBe(false);
    expect(data.matchCount).toBe(2);
    expect(data.notice).toContain('subject_id');
    expect(data.notice).not.toContain('school_level');
    expect(data.candidates.map((item: any) => item.name)).toEqual(['통합사회1', '통합사회2']);
    for (const candidate of data.candidates) {
      expect(candidate).toMatchObject({ schoolLevel: '고등학교', gradeGroups: ['고공통'], categories: ['공통'] });
      expect(candidate.standardCount).toBeGreaterThan(0);
      expect(candidate.areas.length).toBeGreaterThan(0);
      expect(typeof candidate.areas[0]).toBe('string');
    }

    const picked = run('get_subject', { subject_id: data.candidates[0].id });
    expect(picked.isError).toBe(false);
    expect(picked.data.subject.name).toBe('통합사회1');
    expect(picked.data.areas.map((area: any) => area.name)).toEqual(data.candidates[0].areas);
  });

  it('subject_id 는 subject 보다 먼저 쓰이고, 없는 id와 둘 다 없는 입력은 한국어로 알린다', () => {
    expect(run('get_subject', { subject: '과학', subject_id: 'middle:과학:과학' }).data.subject.id).toBe('middle:과학:과학');
    expect(run('get_subject', { subject_id: 'high:없음:없음' }).text).toContain("subject_id 'high:없음:없음'인 과목이 없습니다");
    expect(run('get_subject', {}).text).toContain("'subject'(과목 이름) 또는 'subject_id'(과목 id) 중 하나가 필요합니다");
    expect(run('get_core_ideas', {}).isError).toBe(true);
  });

  it('get_core_ideas 도 이름이 여러 과목과 맞으면 후보를 준다', () => {
    const { isError, data } = run('get_core_ideas', { subject: '통합사회' });
    expect(isError).toBe(false);
    expect(data.candidates).toHaveLength(2);
    expect(run('get_core_ideas', { subject_id: data.candidates[1].id }).data.subject.name).toBe('통합사회2');
  });

  it('없는 과목과 없는 영역을 한국어로 알려 준다', () => {
    expect(run('get_subject', { subject: '마법학' }).text).toContain("'마법학' 과목을 찾지 못했습니다");
    expect(run('get_subject', { subject: 'middle:과학:과학', area: '연금술' }).text).toContain('있는 영역: 과학과 인류의 지속가능한 삶');
  });
});

describe('get_core_ideas', () => {
  it('영역별 핵심 아이디어와 원문 쪽을 준다', () => {
    const { data } = run('get_core_ideas', { subject: '수학', school_level: 'middle', domain: '수와 연산' });
    expect(data.count).toBe(3);
    expect(data.groups[0]).toMatchObject({ domain: '수와 연산', source: '교육부 고시 제2022-33호 [별책8] 원문 7쪽' });
  });

  it('데이터에 없는 과목은 없다고 답한다', () => {
    const { data, isError } = run('get_core_ideas', { subject: '생활 일본어' });
    expect(isError).toBe(false);
    expect(data.count).toBe(0);
    expect(data.notice).toContain('지어내지 말고');
  });
});

describe('입력 검사', () => {
  const cases: Array<[string, string, unknown, string]> = [
    ['필수 값이 없음', 'search_curriculum', {}, "'query' 값이 필요합니다"],
    ['빈 글자', 'search_curriculum', { query: '   ' }, "'query' 값이 비어 있습니다"],
    ['형식이 다름', 'search_curriculum', { query: 123 }, "'query' 값은 글자여야 합니다"],
    ['범위를 벗어남', 'search_curriculum', { query: '물', limit: 500 }, "'limit' 값은 50 이하여야 합니다"],
    ['정수가 아님', 'search_curriculum', { query: '물', limit: 2.5 }, "'limit' 값은 정수여야 합니다"],
    ['고를 수 없는 값', 'search_curriculum', { query: '물', grade_group: '중2' }, '쓸 수 있는 값: 초1-2'],
    ['모르는 학교급', 'search_curriculum', { query: '물', school_level: '대학교' }, '쓸 수 있는 값: 초등학교, 중학교, 고등학교'],
    ['모르는 입력 이름', 'get_standard', { code: '9과01-01', grade: 3 }, '모르는 입력 이름입니다: grade'],
    ['너무 긴 값', 'get_standard', { code: 'ㄱ'.repeat(201) }, '너무 깁니다'],
    ['참/거짓이 아님', 'get_standard', { code: '9과01-01', include_core_ideas: '예' }, '참/거짓'],
    ['객체가 아님', 'get_standard', ['9과01-01'], '객체여야 합니다'],
    ['없는 도구', 'delete_everything', {}, "'delete_everything' 도구는 없습니다"],
  ];
  it.each(cases)('%s', (_label, name, input, expected) => {
    const { isError, text } = run(name, input);
    expect(isError).toBe(true);
    expect(text.startsWith('오류: ')).toBe(true);
    expect(text).toContain(expected);
  });

  it('기본값을 채운다', () => {
    const [search] = TOOLS;
    expect(validateArguments(search!.inputSchema, { query: ' 물 ' })).toEqual({ query: '물', include_explanation: false, limit: 10, offset: 0 });
  });
});
