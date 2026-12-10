import { beforeAll, describe, expect, it } from 'vitest';

import { Curriculum, CurriculumInputError, MAX_EVIDENCE_CHARS, findLevelEvidence, loadCurriculum } from '../src/index.js';

let curriculum: Curriculum;
beforeAll(() => { curriculum = loadCurriculum(); });

const CODE = '[10한사1-01-01]';
const A_RECORD = '고대 국가의 형성과 성장 과정을 역사적 맥락에서 종합적으로 파악하여 발표함.';
const D_RECORD = '고대 국가 형성 과정에서 발생한 사건을 말함.';

describe('findLevelEvidence', () => {
  it('A 수준 표현이 든 기록은 가장 가까운 수준이 A 이고 근거 문장을 준다', () => {
    const result = findLevelEvidence(curriculum, { code: CODE, evidence: A_RECORD });
    expect(result).toMatchObject({ code: CODE, subject: '한국사1', status: 'found', insufficient: false });
    expect(result.closest).toEqual(['A']);
    const a = result.levels.find((item) => item.level === 'A')!;
    expect(a.score).toBeGreaterThanOrEqual(0.34);
    expect(a.evidence.length).toBeGreaterThanOrEqual(1);
    expect(a.evidence[0]).toContain('역사적 맥락');
    expect(a.matched).toEqual(expect.arrayContaining(['역사', '맥락']));
    expect(a.statement).toContain('역사적 맥락에서');
    expect(result.levels.map((item) => item.level)).toEqual(['A', 'B', 'C', 'D', 'E']);
  });

  it('D 수준 표현이 든 기록은 가까운 수준에 D 가 든다', () => {
    const result = findLevelEvidence(curriculum, { code: CODE, evidence: D_RECORD });
    expect(result.closest).toContain('D');
    expect(result.insufficient).toBe(false);
    expect(result.levels.find((item) => item.level === 'D')!.evidence).toEqual([D_RECORD.replace(/\.$/, '')]);
  });

  it('수준을 가르는 낱말(distinctive)은 바로 아래 수준에 없는 것이다', () => {
    const { levels } = findLevelEvidence(curriculum, { code: CODE, evidence: A_RECORD });
    const byLevel = Object.fromEntries(levels.map((item) => [item.level, item.distinctive]));
    expect(byLevel.A).toEqual(expect.arrayContaining(['역사', '맥락']));
    expect(byLevel.A).not.toContain('종합');
    expect(byLevel.D).toEqual(expect.arrayContaining(['발생', '사건']));
    expect(byLevel.E).toEqual(expect.arrayContaining(['형성', '성장']));
  });

  it('짧거나 관련 없는 기록은 근거 부족이라 하고 수준을 고르지 않는다', () => {
    for (const evidence of ['성실함', '발표를 잘하고 친구들과 사이가 좋음.']) {
      const result = findLevelEvidence(curriculum, { code: CODE, evidence });
      expect(result.insufficient, evidence).toBe(true);
      expect(result.closest, evidence).toEqual([]);
      expect(result.levels.every((item) => item.score === 0), evidence).toBe(true);
    }
  });

  it('성취수준이 없는 성취기준은 오류가 아니라 없다고 답한다', () => {
    const result = findLevelEvidence(curriculum, { code: '[9과12-01]', evidence: '광합성 실험을 설계함.' });
    expect(result).toMatchObject({ status: 'no_levels', levels: [], closest: [] });
    expect(result.notice).toContain('이 성취기준은 성취수준 데이터가 없습니다');
  });

  it('성취수준 묶음이 없는 엔진도 없다고 답한다', () => {
    const bare = loadCurriculum({ achievementLevels: false });
    expect(findLevelEvidence(bare, { code: CODE, evidence: A_RECORD }).status).toBe('no_levels');
  });

  it('없는 코드와 상한을 넘는 기록은 입력 오류', () => {
    expect(() => findLevelEvidence(curriculum, { code: '[10한사1-99-99]', evidence: A_RECORD })).toThrow(CurriculumInputError);
    expect(() => findLevelEvidence(curriculum, { code: CODE, evidence: '가'.repeat(MAX_EVIDENCE_CHARS + 1) })).toThrow(CurriculumInputError);
    expect(() => findLevelEvidence(curriculum, { code: CODE, evidence: '   ' })).toThrow(CurriculumInputError);
    expect(() => findLevelEvidence(curriculum, { code: CODE, evidence: '가'.repeat(MAX_EVIDENCE_CHARS) })).not.toThrow();
  });

  it('notice 는 판정을 교사가 한다고 밝히고, 같은 입력은 같은 결과', () => {
    const first = findLevelEvidence(curriculum, { code: CODE, evidence: A_RECORD });
    expect(first.notice).toContain('성취수준 판정은 교사가 합니다');
    expect(findLevelEvidence(curriculum, { code: CODE, evidence: A_RECORD })).toEqual(first);
  });
});
