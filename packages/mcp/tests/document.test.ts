import { loadCurriculum } from '@teachwright/curriculum';
import { describe, expect, it } from 'vitest';

import { MAX_DOCUMENT_RESPONSE_CHARS, TOOLS, callTool } from '../src/server.js';

const curriculum = loadCurriculum();

function run(input?: unknown): { isError: boolean; text: string; data: any } {
  const result = callTool(curriculum, 'check_document', input);
  const first = result.content[0];
  const text = first?.type === 'text' ? first.text : '';
  return { isError: result.isError === true, text, data: result.isError ? null : JSON.parse(text) };
}

const PLAN = [
  '[9과12-01] 광합성 과정을 이해하고, 광합성에 영향을 주는 요인을 조사하는 실험을 설계할 수 있다.',
  '[9과99-01] 가상의 성취기준',
].join('\n');

describe('check_document', () => {
  it('도구 설명에 평가계획서, 가명, 교사가 판단한다는 안내가 있다', () => {
    const tool = TOOLS.find((item) => item.name === 'check_document')!;
    expect(tool.title).toBe('문서 점검');
    expect(tool.description).toContain('평가계획서');
    expect(tool.description).toContain('가명');
    expect(tool.description).toContain('교사가');
    expect(tool.inputSchema.properties.text).toMatchObject({ maxLength: 60_000 });
    expect(tool.inputSchema.properties.text!.description).toContain('가명');
    expect(tool.inputSchema.properties.coverage).toMatchObject({ type: 'boolean' });
    expect(tool.inputSchema.required).toEqual(['text']);
    expect(tool.requires).toBeUndefined();
  });

  it('정상 호출은 summary·findings·notice 와 출처 블록을 준다', () => {
    const { isError, data } = run({ text: PLAN });
    expect(isError).toBe(false);
    expect(data.summary).toMatchObject({ codesFound: 2, errors: 1, warnings: 1 });
    expect(data.findings.map((item: any) => item.kind)).toEqual(['statement_changed', 'unknown_code']);
    expect(data.notice).toContain('교사가 정합니다');
    expect(data.source.dataSource).toBe('greatsong/k-curriculum-2022 v3.0.1 (CC BY 4.0)');
  });

  it('coverage 를 과목 없이 주면 한국어 오류', () => {
    const { isError, text } = run({ text: PLAN, coverage: true });
    expect(isError).toBe(true);
    expect(text).toContain('coverage 에는 과목 하나가 필요합니다');
  });

  it('subject·school_level·coverage 를 함께 주면 빠진 성취기준을 준다', () => {
    const { data } = run({ text: PLAN, subject: '과학', school_level: '중학교', coverage: true });
    expect(data.coverage).toMatchObject({ subjectId: 'middle:과학:과학', covered: 1, total: 87 });
  });

  it('6만 자를 넘는 글은 입력 검사에서 거절한다', () => {
    const long = run({ text: '가'.repeat(60_001) });
    expect(long.isError).toBe(true);
    expect(long.text).toContain("'text' 값이 너무 깁니다 (60001자, 최대 60000자)");
    expect(long.text).toContain('다시 불러 주세요');
    expect(run({ text: '가'.repeat(60_000) }).isError).toBe(false);
    expect(run({}).text).toContain("'text' 값이 필요합니다");
  }, 30_000); // 6만 자 두 번 점검: 다른 작업과 겹치면 기본 5초를 넘는다

  it('답이 상한을 넘으면 요약과 앞쪽 발견만 남기고 나눠 부르라고 안내한다', () => {
    const lines = Array.from({ length: 1500 }, (_, index) => `[${10 + (index % 90)}과99-${String(Math.floor(index / 90) + 1).padStart(2, "0")}] 줄${index}`);
    const text = lines.join('\n').slice(0, 60_000);
    const { isError, text: out, data } = run({ text });
    expect(isError).toBe(false);
    expect(out.length).toBeLessThanOrEqual(MAX_DOCUMENT_RESPONSE_CHARS);
    expect(data.tooLarge).toBe(true);
    expect(data.notice).toContain('문서를 나눠 다시 불러 주세요');
    expect(data.summary.errors).toBeGreaterThan(0);
    expect(Array.isArray(data.findings)).toBe(true);
  }, 30_000);

  it('상한을 넘을 때 크기를 한 번 어림해 상한 안에 드는 만큼 발견을 남긴다', () => {
    const lines = Array.from({ length: 1500 }, (_, index) => `[${10 + (index % 90)}과99-${String(Math.floor(index / 90) + 1).padStart(2, '0')}] 줄${index}`);
    const { text: out, data } = run({ text: lines.join('\n').slice(0, 60_000) });
    expect(out.length).toBeLessThanOrEqual(MAX_DOCUMENT_RESPONSE_CHARS);
    // 예전에는 40·20·10·5·0개 가운데 맞는 것을 골라 최대 40개였다. 이제 상한에 드는 만큼 (발견 하나는 약 300자) 남긴다.
    expect(data.findings.length).toBeGreaterThan(80);
    expect(out.length).toBeGreaterThan(MAX_DOCUMENT_RESPONSE_CHARS * 0.9);
    expect(data.omittedFindings).toBe(data.summary.errors + data.summary.warnings + data.summary.infos - data.findings.length);
    expect(data.notice).toContain(`앞쪽 발견 ${data.findings.length}개만`);
  }, 30_000);
});
