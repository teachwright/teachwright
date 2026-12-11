import { Curriculum } from './curriculum.js';
import { loadPack, type PackLocation } from './pack.js';

export * from './core.js';
export { defaultDataDir, listCountries, listVersions, loadPack } from './pack.js';
export type { PackLocation } from './pack.js';
export { loadPrerequisiteGraph } from './graph-load.js';

/** 나라 팩을 읽어 조회·검색 엔진을 만든다. 기본은 한국(kr)의 가장 새 판. */
export function loadCurriculum(location: Partial<PackLocation> = {}): Curriculum {
  return new Curriculum(loadPack({ country: 'kr', ...location }));
}
