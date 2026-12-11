import { describe, expect, it } from 'vitest';

import { CurriculumInputError, findLevelEvidence, loadCurriculum, looksLikeOtherEditionCode, normalizeCode, normalizeText, squash } from '../src/index.js';

const curriculum = loadCurriculum();

describe('normalizeCode: 코드를 싼 괄호와 전각', () => {
  it.each([
    '[9과01-01]', '9과01-01', ' [9과01-01] ', '［9과01-01］', '(9과01-01)', '（9과01-01）', '【9과01-01】', '〔9과01-01〕', '「9과01-01」', '<9과01-01>', '9과01－01',
  ])('%s → 9과01-01', (code) => {
    expect(normalizeCode(code)).toBe('9과01-01');
  });

  it('코드 속 괄호와 짝이 맞지 않는 괄호는 건드리지 않는다', () => {
    expect(normalizeCode('[9사(지리)03-02]')).toBe('9사(지리)03-02');
    expect(normalizeCode('(')).toBe('(');
    expect(normalizeCode('(9과01-01')).toBe('(9과01-01');
  });

  it('소괄호로 싼 코드로도 성취기준을 찾는다', () => {
    expect(curriculum.getStandard('(9과01-01)').map((item) => item.code)).toEqual(['[9과01-01]']);
    expect(curriculum.getStandard('[9사(지리)03-02]').length).toBe(1);
  });
});

describe('normalizeText: 전각 영문·숫자는 반각과 같게 본다', () => {
  it('공통수학１ 과 공통수학1', () => {
    expect(normalizeText('공통수학１')).toBe('공통수학1');
    expect(squash('ＡＢ １２')).toBe('ab12');
    expect(curriculum.findSubjects('공통수학１').length).toBeGreaterThan(0);
  });
});

describe('looksLikeOtherEditionCode: 2015 개정 등 다른 개정판의 코드처럼 보이는가', () => {
  it('2022 에서 쓰지 않는 과목 약칭이면 참, 2022 약칭이거나 코드 꼴이 아니면 거짓', () => {
    expect(looksLikeOtherEditionCode(curriculum, '[10수학01-01]')).toBe(true);
    expect(looksLikeOtherEditionCode(curriculum, '10수학01-01|수학')).toBe(true);
    expect(looksLikeOtherEditionCode(curriculum, '[9과99-99]')).toBe(false);
    expect(looksLikeOtherEditionCode(curriculum, 'abc')).toBe(false);
    expect(looksLikeOtherEditionCode(curriculum, '')).toBe(false);
  });
});

describe('findLevelEvidence: 과목이 정해지지 않으면 고르게 한다', () => {
  const evidence = '학생이 글을 읽고 내용을 설명함';
  it('두 과목에 쓰이는 코드는 과목을 밝히라는 오류 (조용히 첫 과목을 고르지 않는다)', () => {
    expect(() => findLevelEvidence(curriculum, { code: '[12심독01-01]', evidence })).toThrow(CurriculumInputError);
    expect(() => findLevelEvidence(curriculum, { code: '[12심독01-01]', evidence })).toThrow(/심화 독일어/);
    expect(findLevelEvidence(curriculum, { code: '[12심독01-01]', evidence, subject: '심화 영어' }).subject).toBe('심화 영어 독해와 작문');
  });

  it('코드와 맞지 않는 subject 는 오류', () => {
    expect(() => findLevelEvidence(curriculum, { code: '[9과01-01]', evidence, subject: '수학' })).toThrow(/'과학' 과목의 코드/);
  });
});
