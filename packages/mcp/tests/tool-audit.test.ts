/**
 * 도구 12개 전수 점검 (2026-12-11). 도구마다 같은 규칙을 지키는지 본다.
 *  - 모든 성공 답: 출처(source)가 붙고 4만 자 이하, 잘림 안내(tooLarge)는 도구끼리 같은 모양
 *  - 모든 오류 답: "오류: " 로 시작하는 한국어, 다음에 할 일을 알려 주고 내부 사정은 싣지 않음
 *  - 코드를 받는 도구는 대괄호·공백·전각·소괄호 변형을 같게 받고, 없는 코드(2015 개정 등)에는 같은 안내를 준다
 *  - 과목 전체·모든 성취기준 코드를 넣어도 상한을 넘지 않는다
 */
import { loadCurriculum, loadPrerequisiteGraph } from '@teachwright/curriculum';
import { describe, expect, it } from 'vitest';

import { attachPrerequisiteGraph, callTool, TOOLS, UNEXPECTED_ERROR } from '../src/server.js';
import { buildCases, SAMPLES } from './audit-cases.js';

const curriculum = attachPrerequisiteGraph(loadCurriculum(), loadPrerequisiteGraph()!);
const LIMIT = 40_000;
/** 오류 안내가 "다음에 할 일"을 알리는 말투: 하라는 말(주세요·하세요·마세요·보세요)이나, 쓸 수 있는 값·있는 영역·갖춰야 할 형식을 밝히는 말. */
const GUIDANCE = /(주세요|하세요|마세요|보세요|바랍니다|쓸 수 있는|있는 영역|[어여]야 합니다|필요합니다)/;

interface Run { isError: boolean; text: string; data: Record<string, any> | null }
function run(name: string, input: unknown): Run {
  const result = callTool(curriculum, name, input);
  const first = result.content[0];
  const text = first?.type === 'text' ? first.text : '';
  return { isError: result.isError === true, text, data: result.isError ? null : JSON.parse(text) };
}

const CASES = buildCases();

describe('도구 12개 × 입력 종류 (결과 모양이 도구끼리 같다)', () => {
  it('형식 오류(글자·정수·범위·배열·객체여야 함)는 사실만 말하지 않고 무엇을 넣을지 하라는 말로 알린다 (2026-12-11 점검 남은 8건)', () => {
    const FORMAT = /값은 .+(여야|이어야) 합니다|객체여야 합니다/;
    const IMPERATIVE = /(주세요|하세요|마세요|보세요)/;
    const plain: string[] = [];
    let formatErrors = 0;
    for (const { tool, cat, input } of CASES) {
      const { isError, text } = run(tool, input);
      if (!isError || !FORMAT.test(text)) continue;
      formatErrors += 1;
      if (!IMPERATIVE.test(text)) plain.push(`${tool}/${cat}: ${text.slice(0, 80)}`);
    }
    expect(formatErrors).toBeGreaterThanOrEqual(28);
    expect(plain).toEqual([]);
    expect(run('search_curriculum', { query: '물', limit: 0 }).text).toContain('1~50 사이의 정수로 넣어 주세요');
    expect(run('get_standard', ['9과01-01']).text).toContain('쓸 수 있는 이름: code');
  });

  it('모든 도구가 입력 목록에 들어 있다', () => {
    const covered = new Set(CASES.map((item) => item.tool));
    for (const tool of TOOLS) expect(covered.has(tool.name), tool.name).toBe(true);
    expect(TOOLS.length).toBe(12);
  });

  it(`입력 ${CASES.length}건 모두: 성공은 출처가 붙고 4만 자 이하, 오류는 한국어로 다음에 할 일을 알린다`, () => {
    const problems: string[] = [];
    for (const { tool, cat, input } of CASES) {
      const label = `${tool}/${cat} ${JSON.stringify(input)?.slice(0, 80)}`;
      const { isError, text, data } = run(tool, input);
      if (text.length > LIMIT) problems.push(`${label}: ${text.length}자 (상한 초과)`);
      if (isError) {
        if (!text.startsWith('오류: ')) problems.push(`${label}: '오류: ' 로 시작하지 않음`);
        if (!/[가-힣]/.test(text)) problems.push(`${label}: 한국어가 없음`);
        if (text === `오류: ${UNEXPECTED_ERROR}`) problems.push(`${label}: 예상하지 못한 오류`);
        if (!GUIDANCE.test(text)) problems.push(`${label}: 다음에 할 일이 없음 → ${text.slice(0, 100)}`);
        if (/undefined|\[object|NaN|at .*\.(ts|js):\d+/.test(text)) problems.push(`${label}: 내부 사정이 새어 나옴 → ${text.slice(0, 100)}`);
      } else {
        const source = data!.source;
        if (!source || !source.curriculum || !Array.isArray(source.notices) || !source.dataSource || !source.license || !source.citation) {
          problems.push(`${label}: 출처(source)가 빠짐`);
        }
        if (data!.tooLarge !== undefined) {
          const ok = data!.tooLarge === true && typeof data!.responseChars === 'number' && data!.responseChars > LIMIT && data!.limit === LIMIT
            && typeof data!.notice === 'string' && data!.notice.includes('답이 너무 큽니다') && GUIDANCE.test(data!.notice);
          if (!ok) problems.push(`${label}: 잘림 안내 모양이 다름`);
        }
        if (/undefined|NaN/.test(text)) problems.push(`${label}: 답에 undefined/NaN 이 섞임`);
      }
    }
    expect(problems).toEqual([]);
  });
});

describe('코드를 받는 도구는 같은 코드를 같게 받는다', () => {
  const variants = (code: string): string[] => [
    code, code.replace(/[[\]]/g, ''), ` ${code} `, code.replace('[', '［').replace(']', '］'), code.replace(/-/g, '－'),
    `(${code.replace(/[[\]]/g, '')})`, `【${code.replace(/[[\]]/g, '')}】`, code.replace(/[[\]]/g, '').toLowerCase(),
  ];
  const codeTools: Array<[string, (code: string) => unknown, (data: any) => string]> = [
    ['get_standard', (code) => ({ code }), (data) => data.standards[0].code],
    ['get_achievement_levels', (code) => ({ code }), (data) => data.results[0].code],
    ['find_level_evidence', (code) => ({ code, evidence: '학생이 탐구하고 설명함' }), (data) => data.code],
    ['find_prerequisites', (code) => ({ code }), (data) => data.standard.code],
    ['get_unit_context', (code) => ({ codes: [code] }), (data) => data.areas[0].standards[0].code],
  ];
  const picked = Object.entries(SAMPLES).filter((entry): entry is [string, string] => entry[1] !== null);

  it.each(picked)('%s (%s): 대괄호 없음·앞뒤 공백·전각·소괄호·겹낫표·대문자 변형도 같은 성취기준으로 찾는다', (_name, code) => {
    for (const [tool, input, codeOf] of codeTools) {
      for (const variant of variants(code)) {
        const { isError, text, data } = run(tool, input(variant));
        expect(isError, `${tool} ${JSON.stringify(variant)} → ${text.slice(0, 120)}`).toBe(false);
        expect(codeOf(data), `${tool} ${JSON.stringify(variant)}`).toBe(code);
      }
    }
  });

  const unknownCodeTools: Array<[string, (code: string) => unknown]> = [
    ['get_standard', (code) => ({ code })],
    ['find_prerequisites', (code) => ({ code })],
    ['find_level_evidence', (code) => ({ code, evidence: '학생이 탐구하고 설명함' })],
    ['get_unit_context', (code) => ({ codes: [code] })],
  ];

  it.each(unknownCodeTools)('%s: 없는 코드에는 2022 개정만 담고 있다는 말과 search_curriculum 안내를 같게 준다', (tool, input) => {
    for (const code of ['[9과99-99]', 'abc', '[10수학01-01]']) {
      const { isError, text } = run(tool, input(code));
      expect(isError, `${tool} ${code}`).toBe(true);
      expect(text, `${tool} ${code}`).toContain('search_curriculum');
      expect(text, `${tool} ${code}`).toContain('2022 개정');
    }
  });

  it.each(unknownCodeTools)('%s: 2015 개정 코드([10수학01-01])에는 다른 개정판일 수 있다고 알린다', (tool, input) => {
    expect(run(tool, input('[10수학01-01]')).text).toContain('2015 개정');
  });

  it('get_achievement_levels 와 check_alignment 는 없는 코드를 오류 대신 항목별 상태(unknownCode)로 알리고, 2015 개정 코드에는 같은 안내를 붙인다', () => {
    const levels = run('get_achievement_levels', { codes: ['[10수학01-01]', '[9과01-01]'] }).data!;
    expect(levels.results[0]).toMatchObject({ code: '[10수학01-01]', status: 'unknownCode' });
    expect(levels.results[0].notice).toContain('2015 개정');
    expect(levels.results[0].notice).toContain('search_curriculum');
    expect(levels.results[1].status).toBe('found');
    const alignment = run('check_alignment', { text: '식물의 광합성을 설명한다.', codes: ['[10수학01-01]'] }).data!;
    expect(alignment.standards[0]).toMatchObject({ code: '[10수학01-01]', status: 'unknownCode' });
    expect(JSON.stringify(alignment.standards[0].signals)).toContain('2015 개정');
  });

  it('"코드|과목" 에서 코드는 맞는데 과목이 다르면 그 코드가 쓰이는 과목을 알린다', () => {
    for (const [tool, input] of unknownCodeTools) {
      const { isError, text } = run(tool, input('[9과01-01]|없는과목'));
      expect(isError, tool).toBe(true);
      expect(text, tool).toContain("'과학' 과목의 코드");
    }
  });
});

describe('전수: 과목 327개와 성취기준 코드 전체', () => {
  const subjects = curriculum.listSubjects();
  const codes = [...new Set(subjects.flatMap((subject) => curriculum.getSubject(subject.id)!.areas.flatMap((area) => area.standards.map((standard) => standard.code))))];

  it('과목 전체를 받는 도구 5개는 모든 과목에서 오류 없이 4만 자 이하로 답한다', () => {
    const problems: string[] = [];
    for (const subject of subjects) {
      for (const tool of ['get_subject', 'get_core_ideas', 'get_unit_context', 'get_course_plan_context', 'get_achievement_levels']) {
        const { isError, text } = run(tool, { subject_id: subject.id });
        if (isError || text.length > LIMIT) problems.push(`${tool} ${subject.id}: ${isError ? text.slice(0, 80) : `${text.length}자`}`);
      }
    }
    expect(problems).toEqual([]);
  }, 120_000);

  it('get_unit_context: 영역 이름이 없는 과목(직업계 전문 교과 등)은 영역을 고르라고 하지 않고 과목 전체 단원을 준다', () => {
    const unnamed = subjects.filter((subject) => subject.areas.every((area) => area.name === null));
    expect(unnamed.length).toBeGreaterThan(30);
    for (const subject of unnamed) {
      const { data } = run('get_unit_context', { subject_id: subject.id });
      expect(data!.mode, subject.id).toBe('unit');
      expect(data!.standardCount, subject.id).toBe(subject.standardCount);
    }
  });

  it('모든 성취기준 코드를 get_standard·get_achievement_levels·find_prerequisites(양쪽 3단계)에 넣어도 4만 자 이하이고 오류가 없다 (둘 이상 과목에 쓰이는 코드는 find_prerequisites 가 과목을 고르라고 한다)', () => {
    const problems: string[] = [];
    for (const code of codes) {
      for (const [tool, input] of [['get_standard', { code }], ['get_achievement_levels', { code }], ['find_prerequisites', { code, direction: 'both', depth: 3 }]] as const) {
        const { isError, text } = run(tool, input);
        const ambiguous = tool === 'find_prerequisites' && isError && text.includes('과목 여러 개에 있습니다');
        if ((isError && !ambiguous) || text.length > LIMIT) problems.push(`${tool} ${code}: ${isError ? text.slice(0, 80) : `${text.length}자`}`);
      }
    }
    expect(codes.length).toBeGreaterThan(5000);
    expect(problems).toEqual([]);
  }, 120_000);
});

describe('점검에서 찾아 고친 문제 (되돌아가지 않게)', () => {
  it('list_subjects: 고등학교 전체(285개)처럼 길면 잘라 내보내지 않고 교과(군)별 개수와 좁혀 부르라는 안내를 준다', () => {
    for (const input of [{ school_level: '고등학교' }, { category: '진로선택' }, { grade_group: '고등학교 선택 과목' }]) {
      const { data } = run('list_subjects', input);
      expect(data, JSON.stringify(input)).toMatchObject({ tooLarge: true, limit: LIMIT });
      expect(data!.notice).toContain('subject_group');
      expect(data!.subjectGroups.length).toBeGreaterThan(5);
      expect(data!.subjectGroups[0]).toEqual({ name: expect.any(String), subjectCount: expect.any(Number) });
    }
    // 안내대로 좁히면 목록이 나온다.
    const narrowed = run('list_subjects', { school_level: '고등학교', subject_group: '수학' }).data!;
    expect(narrowed.tooLarge).toBeUndefined();
    expect(narrowed.count).toBeGreaterThan(10);
  });

  it('check_document: 같은 코드가 수천 줄에 나와도 발견 하나가 답을 채우지 않는다 (줄 번호는 앞쪽 30개와 뺀 개수)', () => {
    const { data } = run('check_document', { text: '[9과01-01] 과학\n'.repeat(3000) });
    expect(data!.tooLarge).toBeUndefined();
    const finding = data!.findings.find((item: any) => item.lines.length > 1);
    expect(finding.lines).toHaveLength(30);
    expect(finding.linesOmitted).toBe(2970);
  });

  it('check_document: school_level 오류도 다른 도구처럼 인자 이름을 밝힌다', () => {
    expect(run('check_document', { text: '[9과01-01]', school_level: '대학교' }).text).toContain("'school_level' 값 '대학교'");
  });

  it('get_achievement_levels: 영역은 있는데 고른 학년군에 없으면 영역이 없다고 하지 않고 어느 학년군에 있는지 알린다', () => {
    const { isError, text } = run('get_achievement_levels', { subject: '과학', school_level: '초등학교', area: '힘과 우리 생활', grade_group: '초등학교 5~6학년' });
    expect(isError).toBe(true);
    expect(text).toContain('초등학교 5~6학년 에는 없고 초등학교 3~4학년 에 있습니다');
    expect(run('get_achievement_levels', { subject: '과학', school_level: '초등학교', area: '힘과 우리 생활', grade_group: '초등학교 3~4학년' }).isError).toBe(false);
  });

  it('find_level_evidence: 두 과목에 쓰이는 코드는 과목을 고르게 하고, 코드와 맞지 않는 subject 는 오류로 알린다 (조용히 다른 과목 답을 주지 않는다)', () => {
    const evidence = '학생이 글을 읽고 내용을 설명함';
    const ambiguous = run('find_level_evidence', { code: '[12심독01-01]', evidence });
    expect(ambiguous.isError).toBe(true);
    expect(ambiguous.text).toContain("'심화 영어 독해와 작문'");
    expect(ambiguous.text).toContain("'심화 독일어'");
    expect(run('find_level_evidence', { code: '[12심독01-01]', evidence, subject: '심화 독일어' }).data!.subject).toBe('심화 독일어');
    expect(run('find_level_evidence', { code: '[12심독01-01]|심화 독일어', evidence }).data!.subject).toBe('심화 독일어');
    const mismatch = run('find_level_evidence', { code: '[9과01-01]', evidence, subject: '수학' });
    expect(mismatch.isError).toBe(true);
    expect(mismatch.text).toContain("'과학' 과목의 코드");
  });

  it('search_curriculum: 결과가 없을 때 이유를 알린다 (없는 과목·교과(군), 코드 꼴 검색어), 학년군과 학교급이 어긋나면 오류', () => {
    expect(run('search_curriculum', { query: '수', subject: '없는과목' }).data!.notice).toContain("subject '없는과목' 과목이 없습니다");
    expect(run('search_curriculum', { query: '수', subject_group: '없는교과' }).data!.notice).toContain("subject_group '없는교과' 교과(군)가 없습니다");
    expect(run('search_curriculum', { query: '10수학01-01' }).data!.notice).toContain('2015 개정');
    const mismatch = run('search_curriculum', { query: '수', school_level: '초등학교', grade_group: '고등학교 공통 과목' });
    expect(mismatch.isError).toBe(true);
    expect(mismatch.text).toContain("'grade_group' 고등학교 공통 과목");
  });

  it('과목 이름: 전각 숫자(공통수학１)도 받고, 교과(군) 이름(통합교과)을 과목 이름으로 쓰면 list_subjects 로 가라고 알린다', () => {
    expect(run('get_subject', { subject: '공통수학１' }).data!.subject.id).toBe('high:수학:공통수학1');
    const group = run('get_subject', { subject: '통합교과', school_level: '초등학교' });
    expect(group.isError).toBe(true);
    expect(group.text).toContain("subject_group: '통합교과'");
  });

  it('빈 값 오류는 내용을 넣으라고 하고 인자 설명을 보인다', () => {
    const required = run('search_curriculum', { query: '  ' }).text;
    expect(required).toContain("'query' 값이 비어 있습니다. 내용을 넣어 주세요.");
    expect(required).toContain('인자 설명: 찾을 낱말');
    expect(run('get_subject', { subject: '과학', area: ' ' }).text).toContain('쓰지 않을 인자라면 빼 주세요');
  });

  it('find_prerequisites: 양쪽 3단계처럼 길어도 4만 자 안이다 (안 되면 좁혀 부르라는 안내)', () => {
    const sizes = ['[4수01-04]', '[10공수1-01-01]', '[9과01-01]'].map((code) => run('find_prerequisites', { code, direction: 'both', depth: 3 }).text.length);
    for (const size of sizes) expect(size).toBeLessThanOrEqual(LIMIT);
  });
});
