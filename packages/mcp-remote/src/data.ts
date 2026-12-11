/**
 * Worker 에 함께 묶는 교육과정 데이터 (저장소 data/kr/2022).
 * Worker 에는 파일 시스템이 없으므로 loadCurriculum 대신 @teachwright/curriculum/core 의 curriculumFromData 에 이 값을 넘긴다.
 * wrangler 는 wrangler.jsonc 의 rules 에 따라 이 JSON 들을 글(Text) 모듈로 올리므로 Worker 에서는 문자열로 들어온다
 * (한글을 UTF-8 그대로 실어 압축 크기를 줄이려고). 시험(vitest, Node)에서는 JSON 객체로 들어온다. 둘 다 받는다.
 */
import { curriculumFromData, type Curriculum, type PackData } from '@teachwright/curriculum/core';
import { prerequisiteGraphFromData, type PrerequisiteGraph } from '@teachwright/curriculum/graph';
import { attachPrerequisiteGraph } from 'teachwright-mcp';

import achievementLevels from '../../../data/kr/2022/achievement-levels/levels.json' with { type: 'json' };
import coreIdeas from '../../../data/kr/2022/core-ideas.json' with { type: 'json' };
import framework from '../../../data/kr/2022/framework.json' with { type: 'json' };
import prerequisites from '../../../data/kr/2022/graph/prerequisites.json' with { type: 'json' };
import standards from '../../../data/kr/2022/standards.json' with { type: 'json' };
import subjects from '../../../data/kr/2022/subjects.json' with { type: 'json' };
import teachingAssessment from '../../../data/kr/2022/teaching-assessment.json' with { type: 'json' };

/** 글 모듈(문자열)이면 JSON 으로 읽고, 이미 객체면 그대로 둔다. */
export function jsonModule(value: unknown): unknown {
  return typeof value === 'string' ? JSON.parse(value) : value;
}

export const BUNDLED_PACK: PackData = {
  country: 'kr',
  version: '2022',
  framework: jsonModule(framework),
  files: { 'subjects.json': jsonModule(subjects), 'standards.json': jsonModule(standards), 'core-ideas.json': jsonModule(coreIdeas) },
  // 성취수준(출처·attribution 포함)과 교수⋅학습 및 평가(고시 원문)도 원격에 함께 싣는다.
  achievementLevels: jsonModule(achievementLevels),
  teachingAssessment: jsonModule(teachingAssessment),
};

/**
 * 선수학습 그래프 (graph/prerequisites.json, 성취기준 원문으로 규칙에 따라 만든 연결). 압축 후 수 KiB 라 번들에 함께 싣는다.
 * 크기 기준: Worker gzip 3,072 KiB 에서 100 KiB 넘게 남아야 한다 (tests/remote.e2e.test.ts).
 */
export const BUNDLED_GRAPH: PrerequisiteGraph = prerequisiteGraphFromData(jsonModule(prerequisites));

/** Worker 가 쓰는 엔진: 묶은 데이터로 만들고 선수학습 그래프를 붙인다. */
export function bundledCurriculum(): Curriculum {
  return attachPrerequisiteGraph(curriculumFromData(BUNDLED_PACK), BUNDLED_GRAPH);
}
