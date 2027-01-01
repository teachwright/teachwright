/**
 * Worker 에 함께 묶는 교육과정 데이터 (저장소 data/kr/2022).
 * Worker 에는 파일 시스템이 없으므로 loadCurriculum 대신 @teachwright/curriculum/core 의 curriculumFromData 에 이 값을 넘긴다.
 * wrangler 는 wrangler.jsonc 의 rules 에 따라 이 JSON 들을 글(Text) 모듈로 올리므로 Worker 에서는 문자열로 들어온다
 * (한글을 UTF-8 그대로 실어 압축 크기를 줄이려고). 시험(vitest, Node)에서는 JSON 객체로 들어온다. 둘 다 받는다.
 * 가장 큰 성취수준과 교수⋅학습 및 평가는 바이트(Data) 모듈로 올라와 ArrayBuffer 로 들어온다. 시작할 때 읽지 않고 과목을 처음 쓸 때 그 과목 것만 읽는다.
 */
import { curriculumFromData, type Curriculum, type PackData } from '@teachwright/curriculum/core';
import { prerequisiteGraphFromData, type PrerequisiteGraph } from '@teachwright/curriculum/graph';
import { SERVER_VERSION, attachPrerequisiteGraph, availableTools } from 'teachwright-mcp';

import { deferredBundles, type DataIndex } from './deferred-data.js';
import { REMOTE_DOCUMENT_MAX_CHARS } from './handler.js';
import { landingStats, renderLanding } from './landing.js';

import achievementLevels from '../../../data/kr/2022/achievement-levels/levels.json' with { type: 'json' };
import coreIdeas from '../../../data/kr/2022/core-ideas.json' with { type: 'json' };
import framework from '../../../data/kr/2022/framework.json' with { type: 'json' };
import prerequisites from '../../../data/kr/2022/graph/prerequisites.json' with { type: 'json' };
import standards from '../../../data/kr/2022/standards.json' with { type: 'json' };
import subjects from '../../../data/kr/2022/subjects.json' with { type: 'json' };
import teachingAssessment from '../../../data/kr/2022/teaching-assessment.json' with { type: 'json' };
import dataIndex from './data-index.json' with { type: 'json' };

/** 글 모듈(문자열)이면 JSON 으로 읽고, 이미 객체면 그대로 둔다. */
export function jsonModule(value: unknown): unknown {
  return typeof value === 'string' ? JSON.parse(value) : value;
}

const DATA_INDEX = dataIndex as unknown as DataIndex;

/** 성취수준(출처·attribution 포함)과 교수⋅학습 및 평가(고시 원문). 바이트로 들어오면 과목마다 읽고, 객체로 들어오면(시험) 그대로 쓴다. */
const LARGE_BUNDLES: Pick<PackData, 'achievementLevels' | 'teachingAssessment' | 'deferred'> = achievementLevels instanceof ArrayBuffer && teachingAssessment instanceof ArrayBuffer
  ? { deferred: deferredBundles(achievementLevels, teachingAssessment, DATA_INDEX) }
  : { achievementLevels, teachingAssessment };

export const BUNDLED_PACK: PackData = {
  country: 'kr',
  version: '2022',
  framework: jsonModule(framework),
  files: { 'subjects.json': jsonModule(subjects), 'standards.json': jsonModule(standards), 'core-ideas.json': jsonModule(coreIdeas) },
  ...LARGE_BUNDLES,
};

/**
 * 선수학습 그래프 (graph/prerequisites.json, 성취기준 원문으로 규칙에 따라 만든 연결). 압축 후 수 KiB 라 번들에 함께 싣는다.
 * 크기 기준: Worker gzip 3,072 KiB 에서 100 KiB 넘게 남아야 한다 (tests/remote.e2e.test.ts).
 */
export const BUNDLED_GRAPH_DATA: unknown = jsonModule(prerequisites);
export const BUNDLED_GRAPH: PrerequisiteGraph = prerequisiteGraphFromData(BUNDLED_GRAPH_DATA);

/**
 * Worker 가 쓰는 엔진: 묶은 데이터로 만들고 선수학습 그래프를 붙인다.
 * 옛 엔진(deferred 를 모르는 dist)이 묶이면 큰 묶음이 조용히 빠지므로, 둘 다 실렸는지 보고 아니면 시작할 때 멈춘다.
 */
export function bundledCurriculum(): Curriculum {
  const curriculum = curriculumFromData(BUNDLED_PACK);
  if (!curriculum.hasAchievementLevels() || !curriculum.hasTeachingAssessment()) {
    throw new Error('성취수준이나 교수⋅학습 및 평가가 엔진에 실리지 않았습니다. packages/curriculum 을 다시 빌드하고 node_modules 연결을 확인해 주세요.');
  }
  return attachPrerequisiteGraph(curriculum, BUNDLED_GRAPH);
}

/** 브라우저용 소개 페이지 HTML: 묶은 데이터에서 센 숫자와 원격 서버가 내놓는 도구 목록으로 만든다. */
export function bundledLandingHtml(curriculum: Curriculum): string {
  return renderLanding(
    landingStats(BUNDLED_PACK, BUNDLED_GRAPH_DATA, DATA_INDEX.landing),
    availableTools(curriculum, { documentMaxChars: REMOTE_DOCUMENT_MAX_CHARS }),
    SERVER_VERSION,
  );
}
