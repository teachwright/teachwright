/** 디스크에서 선수학습 그래프를 읽는다 (기본 진입점 전용: node:fs 를 쓴다). */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

import { CurriculumDataError } from './errors.js';
import { PREREQUISITE_GRAPH_FILE, prerequisiteGraphFromData, type PrerequisiteGraph } from './graph.js';
import { defaultDataDir, listVersions, type PackLocation } from './pack.js';

/**
 * 나라 팩의 graph/prerequisites.json 을 읽는다. 파일이 없으면 묻지 않고 null (그래프 없이 쓴다).
 * standardIds 를 주면 간선의 성취기준이 모두 그 안에 있는지도 본다.
 */
export function loadPrerequisiteGraph(
  location: Partial<Pick<PackLocation, 'country' | 'version' | 'dataDir'>> = {},
  standardIds?: ReadonlySet<string>,
): PrerequisiteGraph | null {
  const country = location.country ?? 'kr';
  const dataDir = location.dataDir ?? defaultDataDir();
  const version = location.version ?? listVersions(country, dataDir).at(-1);
  if (!version) return null;
  const path = join(dataDir, country, version, PREREQUISITE_GRAPH_FILE);
  if (!existsSync(path)) return null;
  let value: unknown;
  try {
    value = JSON.parse(readFileSync(path, 'utf8'));
  } catch (error) {
    throw new CurriculumDataError(`선수학습 그래프 파일을 읽지 못했습니다: ${path} (${(error as Error).message})`);
  }
  return prerequisiteGraphFromData(value, standardIds);
}
