import { readFileSync } from 'node:fs';

import { curriculumFromData } from '@teachwright/curriculum/core';
import { callTool } from 'teachwright-mcp';
import { describe, expect, it } from 'vitest';

import { BUNDLED_GRAPH_DATA, BUNDLED_PACK } from '../src/data.js';
import { deferredBundles, type DataIndex } from '../src/deferred-data.js';
import { landingStats } from '../src/landing.js';
import { makeDataIndex } from '../scripts/make-data-index.mjs';

/** Worker 처럼 바이트로 받아 과목마다 읽는 엔진이, 한꺼번에 읽은 엔진과 같은 답을 주는지 본다. */
const bytes = (name: string): ArrayBuffer => new Uint8Array(readFileSync(new URL(`../../../data/kr/2022/${name}`, import.meta.url))).buffer;
const index = JSON.parse(readFileSync(new URL('../src/data-index.json', import.meta.url), 'utf8')) as DataIndex;
const levels = bytes('achievement-levels/levels.json');
const teaching = bytes('teaching-assessment.json');
const { achievementLevels: _levels, teachingAssessment: _teaching, ...base } = BUNDLED_PACK;
const whole = curriculumFromData(BUNDLED_PACK);
const freshDeferred = () => curriculumFromData({ ...base, deferred: deferredBundles(levels, teaching, index) });
const deferred = freshDeferred();
const subjects = (BUNDLED_PACK.files['subjects.json'] as { items: Array<{ id: string; name: string }> }).items;
const standards = (BUNDLED_PACK.files['standards.json'] as { items: Array<{ id: string }> }).items;

describe('과목마다 읽는 큰 묶음', () => {
  it('자리표가 지금 데이터로 만든 것과 같다', () => {
    expect(index).toEqual(makeDataIndex());
  });

  it('모든 과목의 성취수준, 개수, 교수⋅학습 및 평가가 한꺼번에 읽은 것과 같다', () => {
    expect(deferred.achievementLevelsInfo()).toEqual(whole.achievementLevelsInfo());
    for (const { id } of [...subjects, { id: '없는 과목' }, { id: 'constructor' }]) {
      expect(deferred.achievementLevelCounts(id), id).toEqual(whole.achievementLevelCounts(id));
      expect(deferred.subjectAchievementLevels(id), id).toEqual(whole.subjectAchievementLevels(id));
      expect(deferred.teachingAssessmentFor(id), id).toEqual(whole.teachingAssessmentFor(id));
    }
  });

  it('모든 성취기준의 성취수준과 영역별 성취수준이 같다', () => {
    for (const { id } of standards) {
      const standard = whole.getStandardById(id)!;
      expect(deferred.standardLevelsFor(standard), id).toEqual(whole.standardLevelsFor(standard));
      expect(deferred.areaLevelsFor(standard), id).toEqual(whole.areaLevelsFor(standard));
    }
  });

  it('과목을 아직 읽지 않았을 때 성취기준 하나만 물어도 같은 답을 준다', () => {
    const untouched = freshDeferred();
    for (const { id } of standards) {
      const standard = whole.getStandardById(id)!;
      expect(untouched.standardLevelsFor(standard), id).toEqual(whole.standardLevelsFor(standard));
    }
  });

  it('이름이 여러 과목과 맞을 때 후보와 개수가 같다', () => {
    for (const subject of ['과', '수학', '영어', '역사', '없는과목']) {
      expect(callTool(deferred, 'get_achievement_levels', { subject })).toEqual(callTool(whole, 'get_achievement_levels', { subject }));
    }
  });

  it('소개 페이지 숫자가 데이터에서 센 것과 같다', () => {
    expect(landingStats(base, BUNDLED_GRAPH_DATA, index.landing)).toEqual(landingStats(BUNDLED_PACK, BUNDLED_GRAPH_DATA));
  });

  it('데이터가 바뀌었는데 자리표가 옛것이면 엔진을 만들지 않는다', () => {
    expect(() => deferredBundles(levels.slice(1), teaching, index)).toThrow(/자리표/);
  });
});
