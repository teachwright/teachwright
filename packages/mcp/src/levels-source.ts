/**
 * 성취수준 답에 붙이는 출처·이용 조건. get_achievement_levels, get_standard, find_level_evidence 가 함께 쓴다.
 * (도구 정의 파일끼리 서로 부르지 않게 따로 둔다.)
 */
import type { Curriculum, StandardAchievementLevels } from '@teachwright/curriculum/core';

const CONDITIONS = [
  '다시 쓸 때는 attribution 의 출처를 함께 밝힙니다.',
];

export type Levelled = { source: StandardAchievementLevels['source']; reviewed: boolean };

/** 모든 답에 붙이는 성취수준 출처와 이용 조건. documents 는 이 답에 쓰인 원 자료만. */
export function levelsSource(curriculum: Curriculum, used: readonly Levelled[]): Record<string, unknown> {
  const info = curriculum.achievementLevelsInfo();
  const documents = new Map(used.map(({ source }) => [source.id, {
    id: source.id, document: source.document, url: source.url, publisher: source.publisher, year: source.year,
  }]));
  return {
    publisher: '한국교육과정평가원',
    documents: [...documents.values()],
    license: info?.license.name ?? null,
    licenseUrl: info?.license.url ?? null,
    attribution: info?.license.attribution ?? null,
    conditions: CONDITIONS,
    reviewed: used.length > 0 && used.every((item) => item.reviewed),
  };
}
