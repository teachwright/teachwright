import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { CurriculumDataError, CurriculumInputError } from './errors.js';
import type { CoreIdea, Framework, Standard, Subject } from './types.js';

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
}

export interface PackLocation {
  /** 나라 팩 이름 (ISO 3166-1 두 글자 소문자, 예: "kr") */
  country: string;
  /** 교육과정 판 (예: "2022"). 안 주면 그 나라의 가장 새 판 */
  version?: string;
  /** data 폴더. 안 주면 패키지에 실린 데이터 */
  dataDir?: string;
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

function readCollection<T>(path: string, kind: string, frameworkId: string): T[] {
  const data = readJson(path) as { schemaVersion?: unknown; frameworkId?: unknown; kind?: unknown; count?: unknown; items?: unknown };
  if (data === null || typeof data !== 'object' || !Array.isArray(data.items)) {
    throw new CurriculumDataError(`데이터 파일에 items 배열이 없습니다: ${path}`);
  }
  if (data.schemaVersion !== SUPPORTED_SCHEMA_VERSION || data.kind !== kind || data.frameworkId !== frameworkId) {
    throw new CurriculumDataError(`데이터 파일의 판이나 종류가 맞지 않습니다: ${path}`);
  }
  if (data.count !== data.items.length) {
    throw new CurriculumDataError(`데이터 파일에 적힌 개수(${String(data.count)})와 실제 개수(${data.items.length})가 다릅니다: ${path}`);
  }
  return data.items as T[];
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
  const framework = readJson(join(dir, 'framework.json')) as Framework;
  if (framework?.schemaVersion !== SUPPORTED_SCHEMA_VERSION || framework.type !== 'framework' || !framework.files) {
    throw new CurriculumDataError(`framework.json 의 형식 판이 맞지 않습니다 (읽을 수 있는 판: ${SUPPORTED_SCHEMA_VERSION}): ${dir}`);
  }
  const subjects = readCollection<Subject>(join(dir, framework.files.subjects), 'subjects', framework.id);
  const standards = readCollection<Standard>(join(dir, framework.files.standards), 'standards', framework.id);
  const coreIdeas = readCollection<CoreIdea>(join(dir, framework.files.coreIdeas), 'coreIdeas', framework.id);
  if (standards.length !== framework.counts.standards || subjects.length !== framework.counts.subjects) {
    throw new CurriculumDataError(`framework.json 의 개수와 데이터 파일의 개수가 다릅니다: ${dir}`);
  }
  return { country, version, framework, subjects, standards, coreIdeas };
}
