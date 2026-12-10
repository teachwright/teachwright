import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { ACHIEVEMENT_LEVELS_FILE } from './achievement-levels.js';
import { CurriculumDataError, CurriculumInputError } from './errors.js';
import { SUPPORTED_SCHEMA_VERSION, packFromData, type CurriculumPack } from './pack-data.js';
import { TEACHING_ASSESSMENT_FILE } from './teaching-assessment.js';
import type { Framework } from './types.js';

export { SUPPORTED_SCHEMA_VERSION, packFromData } from './pack-data.js';
export type { CurriculumPack, PackData } from './pack-data.js';

export interface PackLocation {
  /** 나라 팩 이름 (ISO 3166-1 두 글자 소문자, 예: "kr") */
  country: string;
  /** 교육과정 판 (예: "2022"). 안 주면 그 나라의 가장 새 판 */
  version?: string;
  /** data 폴더. 안 주면 패키지에 실린 데이터 */
  dataDir?: string;
  /**
   * 성취수준 선택 묶음(achievement-levels/levels.json, 비상업 조건)을 읽을지. 기본 true.
   * 파일이 없으면 묻지 않고 성취수준 없이 만든다.
   */
  achievementLevels?: boolean;
  /**
   * 교수⋅학습 및 평가 선택 묶음(teaching-assessment.json, 고시 원문 약 4 MB)을 읽을지. 기본 true.
   * 파일이 없으면 묻지 않고 교수⋅학습 및 평가 없이 만든다.
   */
  teachingAssessment?: boolean;
}

/** 패키지에 함께 실린 data 폴더. src/ 와 dist/ 어느 쪽에서 돌아도 한 단계 위다. */
export function defaultDataDir(): string {
  return fileURLToPath(new URL('../data', import.meta.url));
}

const isDirectory = (path: string): boolean => existsSync(path) && statSync(path).isDirectory();

/** 데이터가 있는 나라 팩 이름들. */
export function listCountries(dataDir: string = defaultDataDir()): string[] {
  if (!isDirectory(dataDir)) return [];
  return readdirSync(dataDir).filter((name) => listVersions(name, dataDir).length > 0).sort();
}

/** 한 나라 팩에 든 교육과정 판들 (오름차순). */
export function listVersions(country: string, dataDir: string = defaultDataDir()): string[] {
  const countryDir = join(dataDir, country);
  if (!isDirectory(countryDir)) return [];
  return readdirSync(countryDir).filter((name) => existsSync(join(countryDir, name, 'framework.json'))).sort();
}

function readJson(path: string): unknown {
  let text: string;
  try {
    text = readFileSync(path, 'utf8');
  } catch (error) {
    throw new CurriculumDataError(`데이터 파일을 읽지 못했습니다: ${path} (${(error as Error).message})`);
  }
  try {
    return JSON.parse(text);
  } catch (error) {
    throw new CurriculumDataError(`데이터 파일이 JSON 형식이 아닙니다: ${path} (${(error as Error).message})`);
  }
}

/** 나라 팩 한 판을 읽는다. 파일이 없거나 형식이 다르면 오류를 낸다. */
export function loadPack(location: PackLocation): CurriculumPack {
  const dataDir = location.dataDir ?? defaultDataDir();
  const country = location.country.toLowerCase();
  if (!/^[a-z]{2}$/.test(country)) {
    throw new CurriculumInputError(`나라 이름은 두 글자여야 합니다 (예: kr). 받은 값: ${location.country}`);
  }
  const versions = listVersions(country, dataDir);
  if (versions.length === 0) {
    const available = listCountries(dataDir);
    throw new CurriculumInputError(
      `'${country}' 나라의 교육과정 데이터가 없습니다. 쓸 수 있는 나라: ${available.length ? available.join(', ') : '없음'} (데이터 폴더: ${dataDir})`,
    );
  }
  const version = location.version ?? versions[versions.length - 1]!;
  if (!versions.includes(version)) {
    throw new CurriculumInputError(`'${country}'에 '${version}' 판이 없습니다. 쓸 수 있는 판: ${versions.join(', ')}`);
  }

  const dir = join(dataDir, country, version);
  const framework = readJson(join(dir, 'framework.json')) as Partial<Framework> | null;
  const files: Record<string, unknown> = {};
  // 형식 판이 맞을 때만 나머지 파일을 읽는다. 맞지 않으면 packFromData 가 형식 판 오류를 낸다.
  if (framework?.schemaVersion === SUPPORTED_SCHEMA_VERSION && framework.type === 'framework' && framework.files) {
    for (const name of Object.values(framework.files)) files[name] = readJson(join(dir, name));
  }
  const levelsPath = join(dir, ACHIEVEMENT_LEVELS_FILE);
  const achievementLevels = location.achievementLevels !== false && existsSync(levelsPath) ? readJson(levelsPath) : undefined;
  const teachingPath = join(dir, TEACHING_ASSESSMENT_FILE);
  const teachingAssessment = location.teachingAssessment !== false && existsSync(teachingPath) ? readJson(teachingPath) : undefined;
  return packFromData(
    {
      country, version, framework, files,
      ...(achievementLevels === undefined ? {} : { achievementLevels }),
      ...(teachingAssessment === undefined ? {} : { teachingAssessment }),
    },
    (name) => (name === '.' ? dir : join(dir, name)),
  );
}
