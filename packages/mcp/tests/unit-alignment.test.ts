import { loadCurriculum } from '@teachwright/curriculum';
import { describe, expect, it } from 'vitest';

import { MAX_ALIGNMENT_RESPONSE_CHARS, MAX_LEVELS_RESPONSE_CHARS, MAX_UNIT_RESPONSE_CHARS, TOOLS, UNEXPECTED_ERROR, callTool } from '../src/server.js';
import { capResponse } from '../src/tools.js';

const curriculum = loadCurriculum();
/** 성취수준(선택 묶음) 없이 만든 엔진. 원격 Worker 와 같은 조건이다. */
const withoutLevels = loadCurriculum({ achievementLevels: false });

function run(name: string, input?: unknown, engine = curriculum): { isError: boolean; text: string; data: any } {
  const result = callTool(engine, name, input);
  const first = result.content[0];
  const text = first?.type === 'text' ? first.text : '';
  return { isError: result.isError === true, text, data: result.isError ? null : JSON.parse(text) };
}

const LESSON = `[10한사1-01-03] 조선의 성립과 정치 운영의 변화를 파악한다.
학습 목표: 조선의 성립 과정과 유교적 통치 체제의 정비를 설명할 수 있다.
활동: 사림의 성장과 붕당 정치 운영의 변화를 연표로 정리하고 발표한다.`;

describe('check_alignment', () => {
  it('도구 설명에 참고용 신호라는 점과 학생 이름을 가명으로 하라는 안내가 있다', () => {
    const tool = TOOLS.find((item) => item.name === 'check_alignment')!;
    expect(tool.description).toContain('참고용 신호');
    expect(tool.description).toContain('판단은 교사가 한다');
    expect(tool.description).toContain('가명');
    expect(tool.inputSchema.properties.text).toMatchObject({ maxLength: 20_000 });
    expect(tool.inputSchema.properties.text!.description).toContain('가명');
    expect(tool.inputSchema.properties.codes).toMatchObject({ type: 'array', maxItems: 10 });
    expect(tool.inputSchema.properties.kind!.enum).toEqual(['lesson', 'items', 'rubric', 'record', 'other']);
    expect(tool.requires).toBeUndefined();
  });

  it('정상 정렬: 신호 없이 성취기준별 결과와 출처, 한계를 준다', () => {
    const { isError, data } = run('check_alignment', { text: LESSON, kind: 'lesson' });
    expect(isError).toBe(false);
    expect(data.summary).toMatchObject({ standardsChecked: 1, signalCount: 0 });
    expect(data.standards[0]).toMatchObject({ code: '[10한사1-01-03]', status: 'found' });
    expect(data.standards[0].content.statement.ratio).toBe(1);
    expect(data.notice).toContain('참고용 신호');
    expect(data.limits.length).toBeGreaterThan(0);
    expect(data.verbTable.origin).toBe('interpretation');
    expect(data.source.notices).toEqual(['교육부 고시 제2022-33호', '국가교육위원회 고시 제2024-3호', '교육부 고시 제2015-74호', '국가교육위원회 고시 제2024-1호']);
    expect(data.source.dataSource).toBe('greatsong/k-curriculum-2022 v3.0.1 (CC BY 4.0)');
  });

  it('kind 를 안 주면 other 로 본다', () => {
    expect(run('check_alignment', { text: LESSON }).data.kind).toBe('other');
  });

  it('내용이 빠졌거나 동사 수준이 낮으면 신호와 고칠 점을 준다', () => {
    const text = '[10한사1-02-03] 문항\n1. 광합성이 일어나는 곳을 쓰시오.\n2. 옳은 것을 고르시오.';
    const { data } = run('check_alignment', { text, kind: 'items' });
    expect(Object.keys(data.summary.signalTypes).sort()).toEqual(['contentNotVisible', 'verbLevelLower']);
    expect(data.summary.signalCount).toBe(2);
    expect(data.suggestions).toHaveLength(2);
  });

  it('없는 코드와 코드 섞임을 알린다', () => {
    const { data } = run('check_alignment', { text: LESSON, codes: ['[10한사1-01-03]', '[9과01-01]', '[10한사1-01-99]'] });
    expect(data.summary.unknownCodes).toBe(1);
    expect(data.documentSignals.map((signal: any) => signal.type)).toContain('mixedSchoolLevels');
  });

  it('상한: 글 2만 자, 코드 10개를 넘으면 입력 검사에서 한국어로 거절한다', () => {
    const long = run('check_alignment', { text: '가'.repeat(20_001), codes: ['9과01-01'] });
    expect(long.isError).toBe(true);
    expect(long.text).toContain("'text' 값이 너무 깁니다 (20001자, 최대 20000자)");
    const many = run('check_alignment', { text: LESSON, codes: Array.from({ length: 11 }, (_, index) => `9과01-${String(index + 1).padStart(2, '0')}`) });
    expect(many.isError).toBe(true);
    expect(many.text).toContain("'codes' 값이 너무 많습니다 (11개, 최대 10개)");
    expect(run('check_alignment', { text: '가'.repeat(20_000), codes: ['9과01-01'] }).isError).toBe(false);
  });

  it('글에도 codes 에도 코드가 없으면 한국어로 알린다', () => {
    const { isError, text } = run('check_alignment', { text: '코드가 없는 글' });
    expect(isError).toBe(true);
    expect(text).toContain('성취기준 코드를 찾지 못했습니다');
    expect(run('check_alignment', {}).text).toContain("'text' 값이 필요합니다");
    expect(run('check_alignment', { text: LESSON, kind: 'essay' }).text).toContain("'kind' 값 'essay'은(는) 쓸 수 없습니다");
  });

  it('성취수준 없는 엔진(원격과 같은 조건)에서는 성취수준 점검이 빠지고 나머지는 같다', () => {
    const rubric = '[10한사1-01-03] 채점 기준: 조선의 성립과 정치 운영의 변화를 서술하였는가.';
    const local = run('check_alignment', { text: rubric, kind: 'rubric' }).data;
    const remote = run('check_alignment', { text: rubric, kind: 'rubric' }, withoutLevels).data;
    expect(local.achievementLevelsCheck).toMatchObject({ available: true, checked: true });
    expect(local.summary.signalTypes.rubricNoLevels).toBe(1);
    expect(remote.achievementLevelsCheck).toMatchObject({ available: false, checked: false });
    expect(remote.achievementLevelsCheck.note).toContain('건너뛰었습니다');
    expect(remote.summary.signalTypes.rubricNoLevels).toBeUndefined();
    expect(remote.standards[0].achievementLevels).toBeUndefined();
    expect(JSON.stringify(remote)).not.toContain('한국교육과정평가원');
    expect(remote.standards[0].content).toEqual(local.standards[0].content);
    expect(remote.standards[0].verbs).toEqual(local.standards[0].verbs);
    expect(remote.standards[0].upstream).toEqual(local.standards[0].upstream);
  });
});

describe('check_alignment 답 크기와 오류 문구', () => {
  it('대괄호 코드가 수천 개인 글도 실제 출력이 상한 안이고 목록을 되풀이하지 않는다', () => {
    let fake = '';
    for (let index = 0; fake.length < 19_980; index += 1) fake += `[1가${String(Math.floor(index / 100) % 100).padStart(2, '0')}-${String(index % 100).padStart(2, '0')}] `;
    for (const engine of [curriculum, withoutLevels]) {
      for (const args of [{ text: fake.slice(0, 19_990), codes: ['[10한사1-01-03]'] }, { text: fake.slice(0, 19_990) }]) {
        const { isError, text, data } = run('check_alignment', args, engine);
        expect(isError).toBe(false);
        expect(text.length).toBeLessThan(12_000);
        expect(data.codes.foundInText).toHaveLength(20);
        expect(data.codes.foundInTextCount).toBe(30);
        // 같은 코드는 목록(used·foundInText·inTextNotRequested)과 그 코드의 결과에만 나온다. 예전처럼 수천 개 목록이 세 번 실리지 않는다.
        expect(text.split('[1가00-00]').length - 1).toBeLessThanOrEqual(4);
        expect(text).not.toContain('[1가00-40]');
      }
    }
  });

  it('두 과목에 쓰이는 코드 열 개처럼 답이 상한을 넘으면 요약과 나눠 부르라는 안내만 준다', () => {
    const ambiguous = curriculum.framework.duplicatedCodes.slice(0, 10);
    const long = `${ambiguous.join(' ')} ${'자료를 분석하고 평가한다. '.repeat(100)}`;
    const { text, data } = run('check_alignment', { text: long, codes: ambiguous, kind: 'rubric' });
    expect(text.length).toBeLessThan(3_000);
    expect(data).toMatchObject({ tooLarge: true, limit: MAX_ALIGNMENT_RESPONSE_CHARS, kind: 'rubric', summary: { standardsChecked: 20 } });
    expect(data.responseChars).toBeGreaterThan(MAX_ALIGNMENT_RESPONSE_CHARS);
    expect(data.notice).toContain('codes 를 나눠');
    expect(data.advisory).toContain('참고용 신호');
    expect(data.standards).toBeUndefined();
    expect(data.source.notices).toContain('교육부 고시 제2022-33호');
    // 가장 큰 보통 입력(2만 자, 코드 10개, 루브릭)은 상한 안에서 내용을 다 준다.
    const codes = curriculum.getSubject('high:사회:한국사1')!.areas.flatMap((area) => area.standards).map((standard) => standard.code).slice(0, 10);
    const full = run('check_alignment', { text: `${LESSON}\n`.repeat(200).slice(0, 20_000), codes, kind: 'rubric' });
    expect(full.data.tooLarge).toBeUndefined();
    expect(full.data.standards).toHaveLength(10);
    expect(full.text.length).toBeLessThanOrEqual(MAX_ALIGNMENT_RESPONSE_CHARS);
  });

  it('동사 결과에 해석(interpretation)이라고 적는다', () => {
    expect(run('check_alignment', { text: LESSON }).data.standards[0].verbs.origin).toBe('interpretation');
  });

  it('예상하지 못한 오류는 내용을 싣지 않고 고정 문구로 답한다', () => {
    const broken = Object.create(curriculum) as typeof curriculum;
    broken.getStandard = () => { throw new Error('C:\\secret\\path 를 읽지 못함'); };
    for (const [name, args] of [['get_standard', { code: '9과01-01' }], ['check_alignment', { text: LESSON }]] as const) {
      const result = callTool(broken, name, args);
      expect(result.isError).toBe(true);
      expect(result.content[0]).toEqual({ type: 'text', text: `오류: ${UNEXPECTED_ERROR}` });
      expect(JSON.stringify(result)).not.toContain('secret');
    }
  });
});

describe('get_unit_context', () => {
  it('area 가 없으면 영역 목록만 준다', () => {
    const { data } = run('get_unit_context', { subject: '한국사1' });
    expect(data.mode).toBe('areas');
    expect(data.subject).toMatchObject({ id: 'high:사회:한국사1', name: '한국사1', standardCount: 13 });
    expect(data.areas).toEqual([
      { name: '근대 이전 한국사의 이해', standardCount: 4 },
      { name: '근대 이전 한국사의 탐구', standardCount: 5 },
      { name: '근대 국가 수립의 노력', standardCount: 4 },
    ]);
    expect(data.notice).toContain('area 에 넣어 다시 부르면');
    expect(data.coreIdeaDomains).toEqual([{ domain: '(과목 전체)', count: 4 }]);
    expect(data.achievementLevels).toMatchObject({ available: true, standardsWithLevels: 13 });
    expect(JSON.stringify(data)).not.toContain('조선의 성립');
    expect(data.source.notices).toContain('교육부 고시 제2022-33호');
  });

  it('영역을 주면 성취기준(원문·해설), 핵심 아이디어, 성취수준 개요, 출처를 한 번에 준다', () => {
    const { data } = run('get_unit_context', { subject_id: 'high:사회:한국사1', area: '근대 이전 한국사의 이해' });
    expect(data).toMatchObject({ mode: 'unit', standardCount: 4, areaFilter: '근대 이전 한국사의 이해' });
    const [area] = data.areas;
    expect(area).toMatchObject({ name: '근대 이전 한국사의 이해', standardCount: 4, returned: 4 });
    const standard = area.standards.find((item: any) => item.code === '[10한사1-01-03]');
    expect(standard).toMatchObject({
      statement: '조선의 성립과 정치 운영의 변화를 파악한다.', origin: 'official', achievementLevels: { levelScale: 'ABCDE', levelCount: 5 },
    });
    expect(standard.explanation).toContain('유교적 통치 체제');
    expect(area.coreIdeas).toMatchObject({ link: 'subject', linkOrigin: 'interpretation' });
    expect(area.coreIdeas.items).toHaveLength(4);
    expect(area.coreIdeas.items[0]).toMatchObject({ origin: 'official', source: '교육부 고시 제2022-33호 [별책7] 원문 94쪽' });
    expect(data.achievementLevels).toMatchObject({ available: true, standardsWithLevels: 4, standardsWithoutLevels: 0, areaLevelCount: 1 });
    expect(data.achievementLevels.howToGet).toContain('get_achievement_levels');
    expect(data.achievementLevels.conditions).toContain('출처');
    expect(data.achievementLevels.conditions).not.toContain('비상업');
    // 수준별 진술문 본문은 싣지 않는다.
    expect(JSON.stringify(data)).not.toContain('역사적 맥락에서 파악할 수 있다');
    expect(data.source.dataSource).toBe('greatsong/k-curriculum-2022 v3.0.1 (CC BY 4.0)');
  });

  it('영역별 핵심 아이디어가 있는 과목은 그 영역의 것을 준다', () => {
    const { data } = run('get_unit_context', { subject: '과학', school_level: '중학교', area: '운동과 에너지', include_explanation: false });
    const [area] = data.areas;
    expect(area.coreIdeas.link).toBe('area');
    expect(area.coreIdeas.items.length).toBeGreaterThan(0);
    expect(area.standards[0].explanation).toBeUndefined();
    expect(area.standards[0].hasExplanation).toBeTypeOf('boolean');
    expect(data.achievementLevels).toMatchObject({ available: true, standardsWithoutLevels: 0 });  // 중학교 성취수준도 있다
    expect(data.achievementLevels.howToGet).toContain('middle:과학:과학');
    // 영역 이름이 핵심 아이디어 영역과 달라 이을 수 없으면 오류가 아니라 "연결 데이터 없음"이다.
    const unlinked = run('get_unit_context', { subject_id: 'middle:과학:과학', area: '생물의 구성과 다양성' }).data.areas[0].coreIdeas;
    expect(unlinked).toMatchObject({ link: 'none', items: [] });
    expect(unlinked.linkNote).toContain('연결 데이터 없음');
  });

  it('모호한 과목 이름은 오류 대신 후보를 주고 subject_id 를 안내한다', () => {
    const { isError, data } = run('get_unit_context', { subject: '과학', area: '운동과 에너지' });
    expect(isError).toBe(false);
    expect(data.matchCount).toBe(2);
    expect(data.notice).toContain('subject_id');
    expect(data.candidates.map((item: any) => item.id).sort()).toEqual(['elementary:과학:과학', 'middle:과학:과학']);
    expect(data.areas).toBeUndefined();
  });

  it('codes 만 주면 과목과 영역을 찾아 그 성취기준만 준다', () => {
    const { data } = run('get_unit_context', { codes: ['10한사1-01-03', '[10한사1-02-01]'] });
    expect(data.subject.id).toBe('high:사회:한국사1');
    expect(data.standardCount).toBe(2);
    expect(data.areas.map((area: any) => [area.name, area.returned, area.standardCount])).toEqual([
      ['근대 이전 한국사의 이해', 1, 4], ['근대 이전 한국사의 탐구', 1, 5],
    ]);
  });

  it('없는 영역, 없는 코드, 여러 과목에 걸친 코드, 빈 입력을 한국어로 알린다', () => {
    expect(run('get_unit_context', { subject: '한국사1', area: '없는 영역' }).text).toContain('있는 영역: 근대 이전 한국사의 이해');
    expect(run('get_unit_context', { codes: ['10한사1-01-99'] }).text).toContain('비슷한 코드: [10한사1-01-01]');
    expect(run('get_unit_context', { codes: ['9과01-01', '10한사1-01-03'] }).text).toContain('코드가 여러 과목에 걸쳐 있습니다');
    expect(run('get_unit_context', { subject: '한국사1', codes: ['9과01-01'] }).text).toContain("'한국사1' 과목에 없는 코드입니다: 9과01-01");
    expect(run('get_unit_context', {}).text).toContain("'subject'(과목 이름), 'subject_id'(과목 id), 'codes'(성취기준 코드) 중 하나가 필요합니다");
    expect(run('get_unit_context', { subject: '없는과목' }).text).toContain("'없는과목' 과목을 찾지 못했습니다");
  });

  it('상한: 코드는 10개까지, 답은 4만 자까지이고 넘으면 나눠 부르라고 안내한다', () => {
    const many = run('get_unit_context', { codes: Array.from({ length: 11 }, (_, index) => `9과01-${String(index + 1).padStart(2, '0')}`) });
    expect(many.text).toContain("'codes' 값이 너무 많습니다 (11개, 최대 10개)");
    // 실제 데이터에서 가장 큰 답(영역 이름 한 글자로 여러 영역을 한꺼번에 받기)도 상한 안이다.
    // 크기는 실제로 내보내는 글자열(출처 포함, 들여쓴 JSON)로 잰다.
    for (const [subjectId, area] of [['middle:사회:역사', '의'], ['elementary:국어:국어', '기'], ['elementary:수학:수학', '와']] as const) {
      const { data, text } = run('get_unit_context', { subject_id: subjectId, area });
      expect(data.tooLarge).toBeUndefined();
      expect(data.areas.length).toBeGreaterThan(1);
      expect(text.length).toBeLessThanOrEqual(MAX_UNIT_RESPONSE_CHARS);
    }
    // 상한을 넘는 답은 내용 대신 안내로 바뀐다 (get_achievement_levels 와 같은 방식).
    const big = { mode: 'unit', areas: [{ standards: 'x'.repeat(MAX_UNIT_RESPONSE_CHARS) }] };
    const answer = capResponse(curriculum, big, MAX_UNIT_RESPONSE_CHARS, 'area 를 더 좁혀 주세요.', { mode: 'unit', subject: { id: 's' } });
    expect(answer).toMatchObject({ tooLarge: true, limit: MAX_UNIT_RESPONSE_CHARS, mode: 'unit', subject: { id: 's' } });
    expect(String(answer.notice)).toContain('답이 너무 큽니다');
    expect(String(answer.notice)).toContain('area 를 더 좁혀 주세요.');
    expect(JSON.stringify(answer)).not.toContain('xxxx');
    expect(capResponse(curriculum, { small: true }, MAX_UNIT_RESPONSE_CHARS, '', {})).toEqual({ small: true });
    // 들여쓰기와 출처까지 넣어 재므로, 내용만 촘촘히 적으면 상한 안이어도 실제 출력이 넘으면 안내로 바뀐다.
    const nested = { rows: Array.from({ length: 2500 }, () => ({ a: 1 })) };
    expect(JSON.stringify(nested).length).toBeLessThan(MAX_UNIT_RESPONSE_CHARS);
    expect(JSON.stringify(nested, null, 2).length).toBeGreaterThan(MAX_UNIT_RESPONSE_CHARS);
    expect(capResponse(curriculum, nested, MAX_UNIT_RESPONSE_CHARS, '', {})).toMatchObject({ tooLarge: true });
  });

  it('어느 과목을 물어도 실제 출력이 상한(4만 자)을 넘지 않는다 (get_unit_context, get_achievement_levels)', () => {
    let capped = 0;
    for (const subject of curriculum.listSubjects()) {
      const calls: Array<[string, Record<string, unknown>, number]> = [
        ['get_unit_context', { subject_id: subject.id, area: '의' }, MAX_UNIT_RESPONSE_CHARS],
        ['get_achievement_levels', { subject_id: subject.id }, MAX_LEVELS_RESPONSE_CHARS],
        ['get_achievement_levels', { subject_id: subject.id, include_area_levels: true }, MAX_LEVELS_RESPONSE_CHARS],
      ];
      for (const [name, args, limit] of calls) {
        const result = run(name, args);
        if (result.isError) continue;
        expect(result.text.length, `${name} ${subject.id}`).toBeLessThanOrEqual(limit);
        if (result.data.tooLarge) capped += 1;
      }
    }
    // 내용만 재던 때에는 지나가던 큰 과목(예: 기술·가정)이 이제 나눠 부르라는 안내로 바뀐다.
    expect(capped).toBeGreaterThan(0);
    expect(run('get_achievement_levels', { subject_id: 'high:기술·가정:기술·가정(고등 일반선택)', include_area_levels: true }).data).toMatchObject({ tooLarge: true });
  });

  it('띄어쓰기·가운뎃점뿐인 area 는 모든 영역과 맞지 않게 입력 오류로 답한다', () => {
    for (const [name, args] of [
      ['get_unit_context', { subject: '한국사1', area: '·' }],
      ['get_unit_context', { subject: '한국사1', area: ' · ' }],
      ['get_subject', { subject: '한국사1', area: '⋅' }],
      ['get_achievement_levels', { subject: '한국사1', area: '·' }],
    ] as const) {
      const { isError, text } = run(name, args);
      expect(isError, name).toBe(true);
      expect(text, name).toContain('영역 이름이 없습니다');
    }
  });

  it('대괄호만 다른 같은 코드는 하나로 센다', () => {
    const { data } = run('get_unit_context', { codes: ['10한사1-01-03', '[10한사1-01-03]', ' [10한사1-01-03] '] });
    expect(data.standardCount).toBe(1);
    expect(data.codeFilter).toHaveLength(1);
    // 표기만 다른 같은 코드 11개는 "너무 많음"이 아니다 (입력 검사는 배열 길이 10까지만 받으므로 10개로 본다).
    expect(run('get_unit_context', { codes: Array.from({ length: 10 }, (_, index) => `${' '.repeat(index)}10한사1-01-03`) }).data.standardCount).toBe(1);
  });

  it('성취수준 없는 엔진(원격과 같은 조건)에서는 수준 개요 대신 없다고 알린다', () => {
    const { data } = run('get_unit_context', { subject: '한국사1', area: '근대 이전 한국사의 이해' }, withoutLevels);
    expect(data.achievementLevels.available).toBe(false);
    expect(data.achievementLevels.notice).toContain('이 서버에는 성취수준 데이터가 실려 있지 않습니다');
    expect(data.areas[0].standards[0].achievementLevels).toBeUndefined();
    expect(data.areas[0].standards).toHaveLength(4);
    expect(data.areas[0].coreIdeas.items).toHaveLength(4);
  });
});
