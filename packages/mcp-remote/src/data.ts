/**
 * Worker 에 함께 묶는 교육과정 데이터 (저장소 data/kr/2022). wrangler(esbuild)가 번들에 넣는다.
 * Worker 에는 파일 시스템이 없으므로 loadCurriculum 대신 @teachwright/curriculum/core 의 curriculumFromData 에 이 값을 넘긴다.
 */
import type { PackData } from '@teachwright/curriculum/core';

import achievementLevels from '../../../data/kr/2022/achievement-levels/levels.json' with { type: 'json' };
import coreIdeas from '../../../data/kr/2022/core-ideas.json' with { type: 'json' };
import framework from '../../../data/kr/2022/framework.json' with { type: 'json' };
import standards from '../../../data/kr/2022/standards.json' with { type: 'json' };
import subjects from '../../../data/kr/2022/subjects.json' with { type: 'json' };
import teachingAssessment from '../../../data/kr/2022/teaching-assessment.json' with { type: 'json' };

export const BUNDLED_PACK: PackData = {
  country: 'kr',
  version: '2022',
  framework,
  files: { 'subjects.json': subjects, 'standards.json': standards, 'core-ideas.json': coreIdeas },
  // 성취수준(출처·attribution 포함)과 교수⋅학습 및 평가(고시 원문)도 원격에 함께 싣는다.
  achievementLevels,
  teachingAssessment,
};
