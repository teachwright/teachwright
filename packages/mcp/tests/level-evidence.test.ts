import { loadCurriculum } from '@teachwright/curriculum';
import { describe, expect, it } from 'vitest';

import { TOOLS, availableTools, callTool } from '../src/server.js';

const curriculum = loadCurriculum();
const withoutLevels = loadCurriculum({ achievementLevels: false });

function run(input?: unknown, engine = curriculum): { isError: boolean; text: string; data: any } {
  const result = callTool(engine, 'find_level_evidence', input);
  const first = result.content[0];
  const text = first?.type === 'text' ? first.text : '';
  return { isError: result.isError === true, text, data: result.isError ? null : JSON.parse(text) };
}

const RECORD = '고대 국가의 형성과 성장 과정을 역사적 맥락에서 종합적으로 파악하여 발표함.';

describe('find_level_evidence', () => {
  it('도구 설명에 가명, 교사가 판정한다는 안내가 있고 성취수준 묶음이 필요하다', () => {
    const tool = TOOLS.find((item) => item.name === 'find_level_evidence')!;
    expect(tool.title).toBe('성취수준 근거 찾기');
    expect(tool.description).toContain('가명');
    expect(tool.description).toContain('교사가');
    expect(tool.requires).toBe('achievementLevels');
    expect(tool.inputSchema.required).toEqual(['code', 'evidence']);
    expect(tool.inputSchema.properties.evidence).toMatchObject({ maxLength: 5_000 });
    expect(tool.inputSchema.properties.evidence!.description).toContain('가명');
  });

  it('정상 호출은 수준별 근거와 가장 가까운 수준, 성취수준 출처(attribution)를 준다', () => {
    const { isError, data } = run({ code: '[10한사1-01-01]', evidence: RECORD });
    expect(isError).toBe(false);
    expect(data).toMatchObject({ status: 'found', closest: ['A'], insufficient: false });
    expect(data.levels).toHaveLength(5);
    expect(data.notice).toContain('성취수준 판정은 교사가 합니다');
    expect(data.achievementLevelsSource.publisher).toBe('한국교육과정평가원');
    expect(data.achievementLevelsSource.attribution).toContain('ncic.re.kr');
    expect(data.achievementLevelsSource.documents[0].id).toMatch(/^ncic-/);
    expect(data.source.dataSource).toContain('Teachwright Curriculum Atlas (교육부 고시 원문 기반)');
    expect(data.levelsSource).toBeUndefined();
  });

  it('성취수준이 없는 성취기준은 오류가 아니라 없다고 답한다', () => {
    const { isError, data } = run({ code: '[9생독05-04]', evidence: '독일 문화 체험에 참여함.' });
    expect(isError).toBe(false);
    expect(data.status).toBe('no_levels');
    expect(data.notice).toContain('성취수준 데이터가 없습니다');
  });

  it('초등학교 3수준(A~C) 성취기준에서도 수준마다 근거를 찾는다', () => {
    const { isError, data } = run({ code: '[2국01-01]', evidence: '학생A는 중요한 내용이나 일이 일어난 순서를 정확하게 파악하며 듣고, 순서가 명확히 드러나게 말함.' });
    expect(isError).toBe(false);
    expect(data.status).not.toBe('no_levels');
    expect(data.levels.map((item: any) => item.level)).toEqual(['A', 'B', 'C']);
    expect(data.achievementLevelsSource.documents).toEqual([expect.objectContaining({ id: 'ncic-761-12' })]);
  });

  it('근거 부족이면 insufficient 로 답한다', () => {
    expect(run({ code: '[10한사1-01-01]', evidence: '성실함' }).data).toMatchObject({ insufficient: true, closest: [] });
  });

  it('입력 오류는 한국어로: 없는 코드, 5천 자 초과, 빠진 값', () => {
    expect(run({ code: '[10한사1-99-99]', evidence: RECORD }).text).toContain('찾지 못했습니다');
    expect(run({ code: '[10한사1-01-01]', evidence: '가'.repeat(5_001) }).text).toContain("'evidence' 값이 너무 깁니다 (5001자, 최대 5000자)");
    expect(run({ code: '[10한사1-01-01]' }).text).toContain("'evidence' 값이 필요합니다");
    expect(run({ evidence: RECORD }).text).toContain("'code' 값이 필요합니다");
  });

  it('성취수준 묶음이 없는 엔진에서는 도구가 빠진다', () => {
    expect(availableTools(withoutLevels).map((tool) => tool.name)).not.toContain('find_level_evidence');
    expect(availableTools(curriculum).map((tool) => tool.name)).toContain('find_level_evidence');
    expect(run({ code: '[10한사1-01-01]', evidence: RECORD }, withoutLevels).isError).toBe(true);
  });
});
