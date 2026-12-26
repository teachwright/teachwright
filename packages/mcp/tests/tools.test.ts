import { loadCurriculum } from '@teachwright/curriculum';
import { describe, expect, it } from 'vitest';

import { MAX_LEVELS_RESPONSE_CHARS, TOOLS, availableTools, callTool, validateArguments } from '../src/server.js';

const curriculum = loadCurriculum();
/** 성취수준(선택 묶음) 없이 만든 엔진. 원격 Worker 와 같은 조건이다. */
const withoutLevels = loadCurriculum({ achievementLevels: false });

function run(name: string, input?: unknown, engine = curriculum): { isError: boolean; text: string; data: any } {
  const result = callTool(engine, name, input);
  const first = result.content[0];
  const text = first?.type === 'text' ? first.text : '';
  return { isError: result.isError === true, text, data: result.isError ? null : JSON.parse(text) };
}

describe('도구 목록', () => {
  it('기본 도구 다섯 개, 단원 맥락·교과진도평가계획 맥락·정렬 점검 도구, 성취수준 도구를 내놓고, 모두 입력 형식과 설명이 있다', () => {
    expect(TOOLS.map((tool) => tool.name)).toEqual(['search_curriculum', 'get_standard', 'list_subjects', 'get_subject', 'get_core_ideas', 'get_unit_context', 'get_course_plan_context', 'check_alignment', 'get_achievement_levels', 'check_document', 'find_level_evidence', 'find_prerequisites']);
    // find_prerequisites 는 선수학습 그래프를 붙인 엔진에서만 나온다 (graph-tool.test.ts).
    expect(availableTools(curriculum).map((tool) => tool.name)).toEqual(TOOLS.map((tool) => tool.name).filter((name) => name !== 'find_prerequisites'));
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
    expect(data.source.notices).toEqual(['교육부 고시 제2022-33호', '국가교육위원회 고시 제2024-3호', '교육부 고시 제2015-74호', '국가교육위원회 고시 제2024-1호']);
    expect(data.source.dataSource).toBe('Teachwright Curriculum Atlas (교육부 고시 원문 기반)');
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
    expect(run('list_subjects').data.totalSubjects).toBe(327);
    const { data } = run('list_subjects', { school_level: '고등학교', subject_group: '수학' });
    expect(data.count).toBe(15);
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
      expect(candidate).toMatchObject({ schoolLevel: '고등학교', gradeGroups: ['고등학교 공통 과목'], categories: ['공통'] });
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
    ['고를 수 없는 값', 'search_curriculum', { query: '물', grade_group: '중2' }, '쓸 수 있는 값: 초등학교 1~2학년'],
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

describe('get_achievement_levels', () => {
  const levelsSourceOk = (data: any): void => {
    const source = data.achievementLevelsSource;
    expect(source.publisher).toBe('한국교육과정평가원');
    expect(source.license).toContain('공공누리 제2유형');
    expect(source.attribution).toContain('ncic.re.kr');
    expect(source.conditions.join(' ')).toContain('출처');
    expect(source.conditions.join(' ')).not.toContain('비상업');
    expect(source.reviewed).toBe(false);
    expect(data.source.license).toBe('CC BY 4.0');
  };

  it('도구 설명에 초·중·고가 있다고 적고 "고등학교만"이라고 하지 않는다', () => {
    const tool = TOOLS.find((item) => item.name === 'get_achievement_levels')!;
    expect(tool.description).toContain('2022 개정 교육과정 초등학교·중학교·고등학교(공통·선택과목, 외국어·국제 계열 포함) 모든 과목이 있음');
    expect(tool.description).not.toContain('만 있음');
    expect(tool.description).toContain('elementary, middle and high school');
    const evidence = TOOLS.find((item) => item.name === 'find_level_evidence')!;
    expect(evidence.description).toContain('2022 개정 초등학교·중학교·고등학교');
    expect(evidence.description).not.toContain('고등학교 2022 개정 공통·선택과목만');
    expect(tool.requires).toBe('achievementLevels');
  });

  it('코드 하나: 수준별 진술문과 출처·이용 조건을 준다', () => {
    const { isError, data } = run('get_achievement_levels', { code: '10한사1-01-03' });
    expect(isError).toBe(false);
    expect(data.foundCount).toBe(1);
    expect(data.results[0]).toMatchObject({ code: '[10한사1-01-03]', status: 'found', subject: '한국사1', levelScale: 'ABCDE', sourceId: 'ncic-782', reviewed: false });
    expect(data.results[0].levels[4]).toEqual({ level: 'E', statement: '조선의 성립과 정치 운영의 사례를 말할 수 있다.' });
    expect(data.areaLevels).toBeUndefined();
    levelsSourceOk(data);
    expect(data.achievementLevelsSource.documents).toEqual([expect.objectContaining({ id: 'ncic-782', url: 'https://ncic.re.kr/bbs/standard/view/782.do' })]);
  });

  it('여러 코드: 있는 것·없는 것·모르는 코드를 각각 알리고, 요청하면 영역별 성취수준도 준다', () => {
    const { data } = run('get_achievement_levels', { codes: ['[10한사1-01-01]', '[10한사1-01-02]', '9생독05-04', '없는99-99'], include_area_levels: true });
    expect(data.requested).toBe(4);
    expect(data.results.map((item: any) => item.status)).toEqual(['found', 'found', 'noData', 'unknownCode']);
    expect(data.results[2].notice).toContain('이 코드의 성취수준 데이터가 없습니다');
    expect(data.results[2].notice).toContain('지어내지 마세요');
    expect(data.results[3].notice).toContain('찾지 못했습니다');
    // 원 자료에 성취기준별 성취수준이 없는 [9생독05-04] 도 그 영역의 영역별 성취수준은 준다
    expect(data.areaLevels.map((area: any) => area.id)).toEqual(['al:area:10한사1-01', 'al:area:9생독-05']);
    expect(data.areaLevels[0].levels[0]).toHaveProperty('category');
    levelsSourceOk(data);
  });

  it('초등학교·중학교 코드도 수준별 진술문과 그 학교급 원 자료 출처를 준다', () => {
    const elementary = run('get_achievement_levels', { code: '2국01-01' }).data;
    expect(elementary.results[0]).toMatchObject({ code: '[2국01-01]', status: 'found', subjectId: 'elementary:국어:국어', levelScale: 'ABC', sourceId: 'ncic-761-12' });
    expect(elementary.results[0].levels.map((item: any) => item.level)).toEqual(['A', 'B', 'C']);
    expect(elementary.achievementLevelsSource.documents).toEqual([expect.objectContaining({ id: 'ncic-761-12', url: 'https://ncic.re.kr/bbs/standard/view/761.do' })]);
    levelsSourceOk(elementary);
    const middle = run('get_achievement_levels', { code: '[9과01-01]', include_area_levels: true }).data;
    expect(middle.results[0]).toMatchObject({ status: 'found', subjectId: 'middle:과학:과학', levelScale: 'ABCDE', sourceId: 'ncic-767' });
    expect(middle.areaLevels.map((area: any) => area.id)).toEqual(['al:area:9과-01']);
    const evidence = run('find_level_evidence', { code: '[9과01-01]', evidence: '일상생활의 문제를 인식하여 탐구 문제를 발견하고 과학적 탐구 방법으로 탐구를 수행하여 결론을 도출함.' }).data;
    expect(evidence.status).not.toBe('no_levels');
    expect(evidence.levels.map((item: any) => item.level)).toEqual(['A', 'B', 'C', 'D', 'E']);
  });

  it('성취수준이 없는 코드만 물으면 없다고 분명히 답한다 (원 자료에 없는 중·고등학교 코드)', () => {
    for (const code of ['[9생독05-04]', '[9생베05-05]', '[12심리02-04]']) {
      const { isError, data } = run('get_achievement_levels', { code });
      expect(isError, code).toBe(false);
      expect(data.foundCount, code).toBe(0);
      expect(data.notice).toContain('2022 개정');
      expect(data.results[0].status).toBe('noData');
      levelsSourceOk(data);
    }
  });

  it('성취기준별 성취수준이 원 자료에 없어도 영역별 성취수준은 준다', () => {
    const { data } = run('get_achievement_levels', { code: '[12심리02-04]', include_area_levels: true });
    expect(data.results[0]).toMatchObject({ status: 'noData', subjectId: 'high:교양:인간과 심리' });
    expect(data.areaLevels.map((area: any) => area.id)).toEqual(['al:area:12심리-02']);
    expect(data.notice).toContain('영역별 성취수준(areaLevels)만 있습니다');
    expect(data.achievementLevelsSource.documents).toEqual([expect.objectContaining({ id: 'ncic-1412' })]);
  });

  it('성취수준 자료의 하이픈 없는 외국어 계열 코드도 찾고, 물은 꼴을 함께 적는다', () => {
    const { data } = run('get_achievement_levels', { codes: ['[12독회Ⅰ01-01]', '[12독회Ⅰ-01-02]', '[12영Ⅰ01-01]'] });
    expect(data.results[0]).toMatchObject({ code: '[12독회Ⅰ-01-01]', requestedCode: '[12독회Ⅰ01-01]', status: 'found', sourceId: 'ncic-1849' });
    expect(data.results[1].requestedCode).toBeUndefined();
    expect(data.results[2]).toMatchObject({ status: 'unknownCode', similarCodes: expect.arrayContaining(['[12영Ⅰ-01-01]']) });
    expect(data.results[2].similarCodes[0]).toBe('[12영Ⅰ-01-01]');
  });

  it('[12인경04-01] 은 원 자료 칸 오기(1영역 영역별 진술)가 아니라 같은 문서 예시 평가 도구의 성취기준별 성취수준을 준다', () => {
    const { data } = run('get_achievement_levels', { code: '[12인경04-01]' });
    expect(data.results[0].levels.map((item: any) => item.level)).toEqual(['A', 'B', 'C']);
    expect(data.results[0].levels[0].statement).toContain('4차 산업 혁명');
    expect(JSON.stringify(data.results[0].levels)).not.toContain('합리적 의사 결정');
  });

  it('영역으로 나눠도 큰 과목(초등 수학 도형과 측정)은 학년군으로 나눠 부르게 안내하고, 그대로 부르면 모두 받는다', () => {
    const whole = run('get_achievement_levels', { subject_id: 'elementary:수학:수학' }).data;
    expect(whole.tooLarge).toBe(true);
    expect(whole.gradeGroups).toEqual(['초등학교 1~2학년', '초등학교 3~4학년', '초등학교 5~6학년']);
    expect(whole.notice).toContain('grade_group');
    const area = run('get_achievement_levels', { subject_id: 'elementary:수학:수학', area: '도형과 측정' }).data;
    expect(area.tooLarge).toBe(true);
    expect(area.notice).toContain('area 와 함께 grade_group');
    const counts = area.gradeGroups.map((gradeGroup: string) => {
      const part = run('get_achievement_levels', { subject_id: 'elementary:수학:수학', area: '도형과 측정', grade_group: gradeGroup }).data;
      expect(part.tooLarge, gradeGroup).toBeUndefined();
      return part.count;
    });
    expect(counts.reduce((sum: number, count: number) => sum + count, 0)).toBe(57);
  });

  it('과목 + 영역으로 찾는다', () => {
    const { data } = run('get_achievement_levels', { subject: '한국사1', area: '근대 이전 한국사의 이해', include_area_levels: true });
    expect(data.subject.id).toBe('high:사회:한국사1');
    expect(data.results.map((item: any) => item.code)).toEqual(['[10한사1-01-01]', '[10한사1-01-02]', '[10한사1-01-03]', '[10한사1-01-04]']);
    expect(data.areaLevels).toHaveLength(1);
    expect(run('get_achievement_levels', { subject_id: 'high:사회:한국사1' }).data.count).toBeGreaterThan(4);
    expect(run('get_achievement_levels', { subject: '한국사1', area: '연금술' }).text).toContain('있는 영역: 근대 이전 한국사의 이해');
  });

  it('원 자료에 성취수준이 없는 성취기준은 과목 결과에서 따로 알린다', () => {
    const { data } = run('get_achievement_levels', { subject: '인간과 심리' });
    expect(data.withoutLevels).toEqual(expect.arrayContaining(['[12심리02-04]', '[12심리02-05]', '[12심리03-04]']));
  });

  it('모호한 과목 이름은 성취수준이 있는 후보를 주고, subject_id 로 고른 과목의 성취수준을 준다', () => {
    const ambiguous = run('get_achievement_levels', { subject: '통합사회' });
    expect(ambiguous.isError).toBe(false);
    expect(ambiguous.data.candidates.map((item: any) => item.id)).toEqual(['high:사회:통합사회1', 'high:사회:통합사회2']);
    expect(ambiguous.data.notice).toContain('subject_id');
    expect(run('get_achievement_levels', { subject_id: 'high:국어:독서와 작문' }).data.count).toBe(15);  // 머리표보다 앞에 놓인 표도 읽음
    const middle = run('get_achievement_levels', { subject_id: 'middle:과학:과학', area: '운동과 에너지' }).data;
    expect(middle.count).toBeGreaterThan(0);
    expect(middle.subject.id).toBe('middle:과학:과학');
    expect(run('get_achievement_levels', { subject: '마법학' }).text).toContain("'마법학' 과목을 찾지 못했습니다");
  });

  it('상한: 코드 10개를 넘으면 거절하고, 답이 너무 크면 영역별로 나눠 달라고 안내한다', () => {
    const codes = Array.from({ length: 11 }, (_, index) => `[10한사1-01-0${index}]`);
    expect(run('get_achievement_levels', { codes }).text).toContain("'codes' 값이 너무 많습니다 (11개, 최대 10개)");
    expect(run('get_achievement_levels', { code: '[10한사1-01-99]', codes: codes.slice(1, 11) }).text).toContain('최대 10개');
    const big = run('get_achievement_levels', { subject: '공통국어1', include_area_levels: true });
    expect(big.isError).toBe(false);
    expect(big.data.tooLarge).toBe(true);
    expect(big.data.responseChars).toBeGreaterThan(MAX_LEVELS_RESPONSE_CHARS);
    expect(big.data.notice).toContain('영역별로 나눠');
    expect(big.data.results).toBeUndefined();
    expect(big.data.areas.length).toBeGreaterThan(1);
    levelsSourceOk(big.data);
    const split = run('get_achievement_levels', { subject: '공통국어1', area: big.data.areas[0].name, include_area_levels: true });
    expect(split.data.tooLarge).toBeUndefined();
    expect(split.data.count).toBeGreaterThan(0);
  });

  it('입력이 없거나 섞이면 한국어로 알린다', () => {
    expect(run('get_achievement_levels', {}).text).toContain('중 하나가 필요합니다');
    expect(run('get_achievement_levels', { code: '[10한사1-01-01]', subject: '한국사1' }).text).toContain('함께 쓸 수 없습니다');
    expect(run('get_achievement_levels', { code: '[10한사1-01-01]', area: '근대' }).text).toContain("'area' 는 subject");
    expect(run('get_achievement_levels', { codes: '10한사1-01-01' }).text).toContain('글자 배열');
    expect(run('get_achievement_levels', { codes: [] }).text).toContain("'codes' 값이 비어 있습니다");
    expect(run('get_achievement_levels', { codes: [3] }).text).toContain("'codes[0]' 값은 글자여야 합니다");
  });

  it('get_standard 는 성취수준을 함께 주고 출처를 붙이며, 끄면 한 줄 안내만 준다', () => {
    const { data } = run('get_standard', { code: '[10한사1-01-03]' });
    const [high] = data.standards;
    expect(high.achievementLevels).toMatchObject({ sourceSubject: '한국사1', levelScale: 'ABCDE', sourceId: 'ncic-782', origin: 'official', reviewed: false });
    expect(high.achievementLevels.levels[0]).toEqual({ level: 'A', statement: '조선의 성립과 정치 운영의 변화를 역사적 맥락에서 파악할 수 있다.' });
    expect(high.achievementLevels.areaLevels).toContain('include_area_levels');
    levelsSourceOk(data);
    expect(data.achievementLevelsSource.documents).toEqual([expect.objectContaining({ id: 'ncic-782' })]);
    const elementary = run('get_standard', { code: '4과01-01' }).data;
    expect(elementary.standards[0].achievementLevels.levels.map((item: any) => item.level)).toEqual(['A', 'B', 'C']);
    const off = run('get_standard', { code: '[10한사1-01-03]', include_achievement_levels: false }).data;
    expect(off.standards[0].achievementLevels).toBe('이 성취기준의 성취수준(수준별 진술문)은 get_achievement_levels 로 볼 수 있습니다.');
    expect(off.achievementLevelsSource).toBeUndefined();
    expect(JSON.stringify(off)).not.toContain('역사적 맥락에서 파악할 수 있다');
    const none = run('get_standard', { code: '[9생독05-04]' }).data;
    expect(none.standards[0].achievementLevels).toBeUndefined();
    expect(none.achievementLevelsSource).toBeUndefined();
  });

  it('school_level·grade_group: 학교급으로 과목을 고르고 학년군 성취기준만 준다', () => {
    const middle = run('get_achievement_levels', { subject: '과학', school_level: '중학교', area: '운동과 에너지' }).data;
    expect(middle.subject.id).toBe('middle:과학:과학');
    expect(middle.results.every((item: any) => item.schoolLevel === '중학교' && item.gradeGroup === '중학교 1~3학년')).toBe(true);
    const third = run('get_achievement_levels', { subject: '국어', grade_group: '초등학교 3~4학년' }).data;
    expect(third.subject.id).toBe('elementary:국어:국어');
    expect(third.gradeGroupFilter).toBe('초등학교 3~4학년');
    expect(third.count).toBeGreaterThan(0);
    expect(third.results.every((item: any) => item.code.startsWith('[4국') && item.levelScale === 'ABC' && item.schoolLevel === '초등학교')).toBe(true);
    const byId = run('get_achievement_levels', { subject_id: 'elementary:국어:국어', grade_group: '초등학교 1~2학년' }).data;
    expect(byId.results.every((item: any) => item.gradeGroup === '초등학교 1~2학년')).toBe(true);
    expect(run('get_achievement_levels', { subject: '과학' }).data.notice).toContain('school_level·grade_group');
    expect(run('get_achievement_levels', { subject: '국어', school_level: '중학교', grade_group: '초등학교 3~4학년' }).text).toContain('맞지 않습니다');
    expect(run('get_achievement_levels', { subject_id: 'middle:과학:과학', grade_group: '초등학교 3~4학년' }).text).toContain('성취기준이 없습니다');
    expect(run('get_achievement_levels', { code: '[9과01-01]', school_level: '중학교' }).text).toContain('subject 나 subject_id 와 함께');
    expect(run('get_achievement_levels', { subject: '한국사1', school_level: '초등학교' }).text).toContain('찾지 못했습니다 (초등학교)');
  });

  it('subject_id 와 school_level 을 함께 주면 학교급이 어긋나는지 검사한다', () => {
    const wrong = run('get_achievement_levels', { subject_id: 'elementary:과학:과학', school_level: '중학교' });
    expect(wrong.isError).toBe(true);
    expect(wrong.text).toContain("'subject_id' elementary:과학:과학 은(는) 초등학교 과목이라 'school_level' 중학교 과(와) 맞지 않습니다.");
    expect(run('get_achievement_levels', { subject_id: 'high:사회:한국사1', school_level: 'middle' }).text).toContain('고등학교 과목이라');
    // 같은 학교급이면 표기 변형(중학교·중·middle)과 상관없이 그대로 답한다.
    const alone = run('get_achievement_levels', { subject_id: 'middle:과학:과학', area: '운동과 에너지' }).data;
    for (const school_level of ['중학교', '중', 'middle']) {
      const same = run('get_achievement_levels', { subject_id: 'middle:과학:과학', school_level, area: '운동과 에너지' });
      expect(same.isError).toBe(false);
      expect(same.data).toEqual(alone);
    }
    expect(run('get_achievement_levels', { subject_id: 'elementary:국어:국어', school_level: '초등학교', grade_group: '초등학교 1~2학년' }).data.gradeGroupFilter).toBe('초등학교 1~2학년');
    expect(run('get_achievement_levels', { subject_id: 'middle:과학:과학', school_level: '대학교' }).text).toContain("'school_level' 값 '대학교'을(를) 알 수 없습니다");
  });
});

describe('subject_id 와 school_level 을 함께 받는 도구 (공용 resolveSubject)', () => {
  const cases: Array<[string, Record<string, unknown>]> = [
    ['get_subject', {}],
    ['get_core_ideas', {}],
    ['get_unit_context', { area: '운동과 에너지' }],
    ['get_course_plan_context', { sections: ['considerations'] }],
  ];
  it.each(cases)('%s: 학교급이 어긋나면 오류, 같으면 school_level 없이 부른 답과 같다', (name, extra) => {
    const wrong = run(name, { subject_id: 'middle:과학:과학', school_level: '초등학교', ...extra });
    expect(wrong.isError).toBe(true);
    expect(wrong.text).toContain("'subject_id' middle:과학:과학 은(는) 중학교 과목이라 'school_level' 초등학교 과(와) 맞지 않습니다.");
    const alone = run(name, { subject_id: 'middle:과학:과학', ...extra });
    const same = run(name, { subject_id: 'middle:과학:과학', school_level: '중', ...extra });
    expect(same.isError).toBe(false);
    expect(same.data).toEqual(alone.data);
    expect(run(name, { subject_id: 'middle:과학:과학', school_level: '대학교', ...extra }).text).toContain("'school_level' 값 '대학교'을(를) 알 수 없습니다");
  });
});

describe('성취수준 데이터가 없는 엔진 (원격 Worker 와 같은 조건)', () => {
  it('성취수준 도구만 빠지고 나머지 아홉 개는 그대로 동작한다', () => {
    expect(availableTools(withoutLevels).map((tool) => tool.name)).toEqual(['search_curriculum', 'get_standard', 'list_subjects', 'get_subject', 'get_core_ideas', 'get_unit_context', 'get_course_plan_context', 'check_alignment', 'check_document']);
    expect(run('search_curriculum', { query: '광합성' }, withoutLevels).data).toEqual(run('search_curriculum', { query: '광합성' }).data);
    expect(run('get_subject', { subject: '한국사1' }, withoutLevels).data).toEqual(run('get_subject', { subject: '한국사1' }).data);
  });

  it('get_standard 에 힌트를 붙이지 않고, get_achievement_levels 는 없는 도구로 답한다', () => {
    expect(run('get_standard', { code: '[10한사1-01-03]' }, withoutLevels).data.standards[0].achievementLevels).toBeUndefined();
    const { isError, text } = run('get_achievement_levels', { code: '[10한사1-01-03]' }, withoutLevels);
    expect(isError).toBe(true);
    expect(text).toContain("'get_achievement_levels' 도구는 없습니다 (이 서버에는 이 도구에 필요한 성취수준 데이터가 실려 있지 않습니다)");
    expect(text).not.toContain('조선의 성립');
  });
});
