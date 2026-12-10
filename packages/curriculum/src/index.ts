import { Curriculum } from './curriculum.js';
import { loadPack, type PackLocation } from './pack.js';

export { Curriculum, DEFAULT_SEARCH_LIMIT, MAX_SEARCH_LIMIT } from './curriculum.js';
export { CurriculumDataError, CurriculumInputError } from './errors.js';
export { SUPPORTED_SCHEMA_VERSION, defaultDataDir, listCountries, listVersions, loadPack } from './pack.js';
export type { CurriculumPack, PackLocation } from './pack.js';
export { normalizeCode, normalizeText, splitTerms, squash } from './text.js';
export type * from './types.js';

/** 나라 팩을 읽어 조회·검색 엔진을 만든다. 기본은 한국(kr)의 가장 새 판. */
export function loadCurriculum(location: Partial<PackLocation> = {}): Curriculum {
  return new Curriculum(loadPack({ country: 'kr', ...location }));
}
