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

  it('바로 아래 수준과 가를 낱말이 없으면 위 수준과의 차이로 되돌아가 계산하고 그 사실을 밝힌다', () => {
    // [12기환03-01] A 문장의 핵심 낱말은 모두 B 문장에도 있다.
    const statementA = curriculum.standardLevelsFor(curriculum.getStandard('[12기환03-01]')[0]!)!.levels[0]!.statement;
    const result = findLevelEvidence(curriculum, { code: '[12기환03-01]', evidence: statementA });
    const a = result.levels.find((item) => item.level === 'A')!;
    expect(a.distinctive.length).toBeGreaterThan(0);
    expect(a.distinctiveFrom).toBe('own');
    expect(a.score).toBe(1);
    expect(result.closest[0]).toBe('A');
    expect(result.levels.find((item) => item.level === 'B')!.distinctiveFrom).toBe('below');
  });

  it('수준 문장을 그대로 기록으로 넣으면 거의 늘 그 수준이 맨 위 후보다 (전체 성취수준 문장)', () => {
    const seen = new Set<string>();
    const plain = (text: string): string => text.replace(/[\s.,]/g, '');
    let total = 0;
    let hit = 0;
    // 한 성취기준 안에서 두 수준 문장이 글자까지 같은 경우(데이터 그대로, 약 300곳)는 어느 규칙으로도 가를 수 없어 따로 센다.
    let separable = 0;
    let separableHit = 0;
    for (const subject of curriculum.listSubjects()) {
      for (const area of curriculum.getSubject(subject.id)?.areas ?? []) {
        for (const standard of area.standards) {
          const data = curriculum.standardLevelsFor(standard);
          if (!data || seen.has(standard.code)) continue;
          seen.add(standard.code);
          for (const level of data.levels) {
            const ok = findLevelEvidence(curriculum, { code: standard.code, evidence: level.statement }).closest[0] === level.level;
            const duplicated = data.levels.some((other) => other.level !== level.level && plain(other.statement) === plain(level.statement));
            total += 1;
            if (ok) hit += 1;
            if (!duplicated) {
              separable += 1;
              if (ok) separableHit += 1;
            }
          }
        }
      }
    }
    expect(total).toBeGreaterThan(14_000);
    expect(separableHit / separable).toBeGreaterThanOrEqual(0.99);  // 고치기 전 약 86.6%, 고친 뒤 100%
    expect(hit / total).toBeGreaterThanOrEqual(0.975);  // 고치기 전 84.9%, 고친 뒤 98.0% (중복 문장의 아래쪽 수준만 틀림)
  }, 120_000);

  it('점수가 같은 수준은 숨기지 않고 함께 보인다', () => {
    // A(역사)와 D(사건)가 0.5 로 같다. 예전에는 동점 D 를 숨기고 더 낮은 E(0.33)를 보였다.
    const result = findLevelEvidence(curriculum, { code: CODE, evidence: '고대 국가의 역사적 사건을 정리함.' });
    const scores = new Map(result.levels.map((item) => [item.level, item.score]));
    expect(scores.get('A')).toBe(0.5);
    expect(scores.get('D')).toBe(0.5);
    // 둘의 순서는 동점 가르기(기록과 수준 문장의 표현 겹침)가 정한다. 여기서는 D 문장이 기록과 더 겹친다.
    expect([...result.closest].sort()).toEqual(['A', 'D']);
  });

  it('notice 는 판정을 교사가 한다고 밝히고, 같은 입력은 같은 결과', () => {
    const first = findLevelEvidence(curriculum, { code: CODE, evidence: A_RECORD });
    expect(first.notice).toContain('성취수준 판정은 교사가 합니다');
    expect(findLevelEvidence(curriculum, { code: CODE, evidence: A_RECORD })).toEqual(first);
  });
});
