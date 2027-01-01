import { ACHIEVEMENT_LEVELS_FILE, readAchievementLevels } from './achievement-levels.js';
import type { DeferredBundles } from './deferred.js';
import { CurriculumDataError } from './errors.js';
import { TEACHING_ASSESSMENT_FILE, readTeachingAssessment } from './teaching-assessment.js';
import type { AchievementLevelsData, CoreIdea, Framework, Standard, Subject, TeachingAssessment } from './types.js';

/** 이 엔진이 읽을 수 있는 데이터 형식 판. data/<나라>/schema.json 의 schemaVersion 과 같다. */
export const SUPPORTED_SCHEMA_VERSION = 1;

/** 나라 팩 하나의 한 판(예: kr / 2022)에 든 데이터. */
export interface CurriculumPack {
  country: string;
  version: string;
  framework: Framework;
  subjects: Subject[];
  standards: Standard[];
  coreIdeas: CoreIdea[];
  /** 선택 묶음인 성취수준. 싣지 않았으면 null */
  achievementLevels: AchievementLevelsData | null;
  /** 선택 묶음인 교수⋅학습 및 평가(과목별 고려 사항, 교수⋅학습·평가의 방향과 방법). 싣지 않았으면 null */
  teachingAssessment: TeachingAssessment[] | null;
  /** 과목을 처음 쓸 때 읽는 선택 묶음. 같은 묶음을 위에서 통째로 주면 그쪽을 쓴다 */
  deferred?: DeferredBundles;
}

/**
 * 이미 읽어 둔(또는 번들에 묶은) JSON 값으로 팩을 만들 때 주는 값.
 * files 의 열쇠는 framework.json 의 files 에 적힌 파일 이름이다 (예: "standards.json").
 */
export interface PackData {
  country: string;
  version: string;
  framework: unknown;
  files: Readonly<Record<string, unknown>>;
  /** (선택) achievement-levels/levels.json 의 값. 이용 조건이 달라(비상업) 따로 받는다. 안 주면 성취수준 없이 만든다 */
  achievementLevels?: unknown;
  /** (선택) teaching-assessment.json 의 값 (고시 원문). 안 주면 교수⋅학습 및 평가 없이 만든다 */
  teachingAssessment?: unknown;
  /** (선택) 위 두 묶음을 통째로 주지 않고 과목마다 읽게 할 때 */
  deferred?: DeferredBundles;
}

/** 오류 메시지에 쓸 위치 이름. 디스크에서 읽을 때는 파일 경로, 메모리에서는 파일 이름. */
export type DescribeLocation = (fileName: string) => string;

interface CollectionFile { schemaVersion?: unknown; frameworkId?: unknown; kind?: unknown; count?: unknown; items?: unknown }

function readCollection<T>(data: unknown, kind: string, frameworkId: string, where: string): T[] {
  const file = data as CollectionFile | null | undefined;
  if (file === null || typeof file !== 'object' || !Array.isArray(file.items)) {
    throw new CurriculumDataError(`데이터 파일에 items 배열이 없습니다: ${where}`);
  }
  if (file.schemaVersion !== SUPPORTED_SCHEMA_VERSION || file.kind !== kind || file.frameworkId !== frameworkId) {
    throw new CurriculumDataError(`데이터 파일의 판이나 종류가 맞지 않습니다: ${where}`);
  }
  if (file.count !== file.items.length) {
    throw new CurriculumDataError(`데이터 파일에 적힌 개수(${String(file.count)})와 실제 개수(${file.items.length})가 다릅니다: ${where}`);
  }
  return file.items as T[];
}

/**
 * 파일 시스템 없이 JSON 값으로 팩을 만든다 (Cloudflare Workers, 브라우저 등).
 * 형식 판, 종류, frameworkId, 개수를 검사하고, 맞지 않으면 CurriculumDataError 를 낸다.
 */
export function packFromData(input: PackData, describe?: DescribeLocation): CurriculumPack {
  const where: DescribeLocation = describe ?? ((name) => (name === '.' ? `${input.country}/${input.version}` : name));
  const framework = input.framework as Framework | null | undefined;
  if (framework?.schemaVersion !== SUPPORTED_SCHEMA_VERSION || framework.type !== 'framework' || !framework.files) {
    throw new CurriculumDataError(`framework.json 의 형식 판이 맞지 않습니다 (읽을 수 있는 판: ${SUPPORTED_SCHEMA_VERSION}): ${where('.')}`);
  }
  const { files } = framework;
  const collection = <T>(name: string, kind: string): T[] => readCollection<T>(input.files[name], kind, framework.id, where(name));
  const subjects = collection<Subject>(files.subjects, 'subjects');
  const standards = collection<Standard>(files.standards, 'standards');
  const coreIdeas = collection<CoreIdea>(files.coreIdeas, 'coreIdeas');
  if (standards.length !== framework.counts.standards || subjects.length !== framework.counts.subjects) {
    throw new CurriculumDataError(`framework.json 의 개수와 데이터 파일의 개수가 다릅니다: ${where('.')}`);
  }
  const achievementLevels = input.achievementLevels === undefined || input.achievementLevels === null
    ? null
    : readAchievementLevels(input.achievementLevels, framework.id, new Set(standards.map((item) => item.id)), where(ACHIEVEMENT_LEVELS_FILE));
  const teachingAssessment = input.teachingAssessment === undefined || input.teachingAssessment === null
    ? null
    : readTeachingAssessment(input.teachingAssessment, framework.id, new Set(subjects.map((item) => item.id)), where(TEACHING_ASSESSMENT_FILE));
  return {
    country: input.country, version: input.version, framework, subjects, standards, coreIdeas, achievementLevels, teachingAssessment,
    ...(input.deferred ? { deferred: input.deferred } : {}),
  };
}
