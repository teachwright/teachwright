/**
 * 성취수준 선택 묶음 (data/<나라>/<판>/achievement-levels/levels.json).
 * 교육과정 데이터와 출처·이용 조건이 달라 따로 싣는다. 없어도 엔진은 그대로 돈다.
 */
import { CurriculumDataError } from './errors.js';
import { normalizeCode } from './text.js';
import type {
  AchievementLevelsData, AreaAchievementLevels, Standard, StandardAchievementLevels,
} from './types.js';

/** 판 폴더 안에서 성취수준 묶음의 자리. */
export const ACHIEVEMENT_LEVELS_FILE = 'achievement-levels/levels.json';

interface LevelsFile {
  schemaVersion?: unknown; frameworkId?: unknown; kind?: unknown; count?: unknown;
  license?: { name?: unknown; url?: unknown; attribution?: unknown } | null;
  sources?: unknown; items?: unknown;
}

const isText = (value: unknown): value is string => typeof value === 'string' && value !== '';

/**
 * 성취수준 JSON 값을 검사해 읽는다. 형식 판·종류·개수·이용 조건이 맞지 않거나,
 * 성취기준별 항목이 없는 성취기준을 가리키면 CurriculumDataError 를 낸다.
 */
export function readAchievementLevels(
  data: unknown, frameworkId: string, standardIds: ReadonlySet<string>, where: string,
): AchievementLevelsData {
  const file = data as LevelsFile | null | undefined;
  if (file === null || typeof file !== 'object' || !Array.isArray(file.items) || !Array.isArray(file.sources)) {
    throw new CurriculumDataError(`성취수준 파일에 items·sources 배열이 없습니다: ${where}`);
  }
  if (file.schemaVersion !== 1 || file.kind !== 'achievementLevels' || file.frameworkId !== frameworkId) {
    throw new CurriculumDataError(`성취수준 파일의 판이나 종류가 맞지 않습니다: ${where}`);
  }
  if (file.count !== file.items.length) {
    throw new CurriculumDataError(`성취수준 파일에 적힌 개수(${String(file.count)})와 실제 개수(${file.items.length})가 다릅니다: ${where}`);
  }
  const { license } = file;
  if (!license || !isText(license.name) || !isText(license.url) || !isText(license.attribution)) {
    throw new CurriculumDataError(`성취수준 파일에 이용 조건(license.name·url·attribution)이 없습니다: ${where}`);
  }
  const standardLevels: StandardAchievementLevels[] = [];
  const areaLevels: AreaAchievementLevels[] = [];
  for (const item of file.items as Array<{ type?: unknown; id?: unknown }>) {
    if (item?.type === 'standardLevels') {
      const levels = item as StandardAchievementLevels;
      if (!standardIds.has(levels.id.replace(/^al:/, ''))) {
        throw new CurriculumDataError(`성취수준 '${levels.id}'이(가) 가리키는 성취기준이 없습니다: ${where}`);
      }
      standardLevels.push(levels);
    } else if (item?.type === 'areaLevels') {
      areaLevels.push(item as AreaAchievementLevels);
    } else {
      throw new CurriculumDataError(`성취수준 항목의 종류(type)를 알 수 없습니다 (${String(item?.id)}): ${where}`);
    }
  }
  return {
    license: { name: license.name, url: license.url, attribution: license.attribution },
    sources: file.sources as AchievementLevelsData['sources'],
    standardLevels,
    areaLevels,
  };
}

/** 과목 하나의 성취수준 개수. */
export interface AchievementLevelCounts { standardLevels: number; areaLevels: number }

/** 성취수준을 찾는 방법. 한꺼번에 읽은 색인과 과목마다 읽는 색인(deferred.ts)이 함께 따른다. */
export interface AchievementLevelLookup {
  readonly info: Pick<AchievementLevelsData, 'license' | 'sources'>;
  countsForSubject(subjectId: string): AchievementLevelCounts;
  forStandard(standard: Standard): StandardAchievementLevels | undefined;
  areasForStandard(standard: Standard): AreaAchievementLevels[];
  standardsForSubject(subjectId: string): StandardAchievementLevels[];
  areasForSubject(subjectId: string): AreaAchievementLevels[];
}

/** 성취수준을 성취기준·과목으로 찾는 색인. */
export class AchievementLevelIndex implements AchievementLevelLookup {
  readonly info: AchievementLevelLookup['info'];
  private readonly byStandardId = new Map<string, StandardAchievementLevels>();
  private readonly standardBySubject = new Map<string, StandardAchievementLevels[]>();
  private readonly areaBySubject = new Map<string, AreaAchievementLevels[]>();

  constructor(data: AchievementLevelsData) {
    this.info = { license: data.license, sources: data.sources };
    for (const item of data.standardLevels) {
      this.byStandardId.set(item.id.replace(/^al:/, ''), item);
      push(this.standardBySubject, item.subjectId, item);
    }
    for (const item of data.areaLevels) push(this.areaBySubject, item.subjectId, item);
  }

  countsForSubject(subjectId: string): AchievementLevelCounts {
    return {
      standardLevels: this.standardBySubject.get(subjectId)?.length ?? 0,
      areaLevels: this.areaBySubject.get(subjectId)?.length ?? 0,
    };
  }

  forStandard(standard: Standard): StandardAchievementLevels | undefined {
    return this.byStandardId.get(standard.id);
  }

  /** 이 성취기준(같은 과목, 같은 코드)이 든 영역별 성취수준. */
  areasForStandard(standard: Standard): AreaAchievementLevels[] {
    const code = normalizeCode(standard.code);
    return (this.areaBySubject.get(standard.subjectId) ?? [])
      .filter((area) => area.standardCodes.some((item) => normalizeCode(item) === code));
  }

  standardsForSubject(subjectId: string): StandardAchievementLevels[] {
    return [...(this.standardBySubject.get(subjectId) ?? [])];
  }

  areasForSubject(subjectId: string): AreaAchievementLevels[] {
    return [...(this.areaBySubject.get(subjectId) ?? [])];
  }
}

function push<T>(map: Map<string, T[]>, key: string, value: T): void {
  const list = map.get(key);
  if (list) list.push(value);
  else map.set(key, [value]);
}
