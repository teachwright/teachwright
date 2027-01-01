/**
 * 시작할 때 다 읽지 않고, 과목을 처음 쓸 때 그 과목 것만 읽는 선택 묶음 (성취수준, 교수⋅학습 및 평가).
 * 원격 Worker 는 시작 시간 한도(1초)와 요청당 CPU 한도(무료 10 ms)가 모두 있어, 큰 묶음을 과목 단위로 나눠 읽는다.
 * 읽는 방법(load)은 부르는 쪽이 준다. 답은 한꺼번에 읽은 것과 같아야 하고, 그 확인은 부르는 쪽 시험이 맡는다.
 */
import { AchievementLevelIndex, type AchievementLevelCounts, type AchievementLevelLookup } from './achievement-levels.js';
import type {
  AchievementLevelsData, AreaAchievementLevels, Standard, StandardAchievementLevels, TeachingAssessment,
} from './types.js';

export type AchievementLevelItem = StandardAchievementLevels | AreaAchievementLevels;

export interface DeferredAchievementLevels {
  info: Pick<AchievementLevelsData, 'license' | 'sources'>;
  /** 과목의 성취수준 개수. 묶음을 읽지 않고 답한다 (이름이 맞는 과목이 많을 때 모두 읽지 않으려고). */
  countsForSubject(subjectId: string): AchievementLevelCounts;
  /** 과목의 성취수준 항목 (원 파일 순서). 없으면 빈 배열. */
  load(subjectId: string): AchievementLevelItem[];
  /** 성취기준 하나의 성취수준만 읽는다. 과목 여러 개의 성취기준을 한 번에 물어도 과목 전체를 읽지 않으려고 둔다. */
  loadStandard(subjectId: string, itemId: string): StandardAchievementLevels | undefined;
}

export interface DeferredTeachingAssessment {
  /** 과목에 이어진 교수⋅학습 및 평가 (원 파일 순서). 없으면 빈 배열. */
  load(subjectId: string): TeachingAssessment[];
}

export interface DeferredBundles {
  achievementLevels?: DeferredAchievementLevels;
  teachingAssessment?: DeferredTeachingAssessment;
}

/** 과목마다 한 번만 읽고 다시 쓴다. loaded 를 주면 부르는 쪽이 이미 읽은 과목을 볼 수 있다. */
export function oncePerSubject<T>(load: (subjectId: string) => T, loaded = new Map<string, T>()): (subjectId: string) => T {
  return (subjectId) => {
    if (!loaded.has(subjectId)) loaded.set(subjectId, load(subjectId));
    return loaded.get(subjectId)!;
  };
}

/** AchievementLevelIndex 와 같은 답을 주되, 묻는 과목 것만 읽는 색인. */
export class DeferredAchievementLevelIndex implements AchievementLevelLookup {
  readonly info: AchievementLevelLookup['info'];
  private readonly loaded = new Map<string, AchievementLevelIndex>();
  private readonly indexOf: (subjectId: string) => AchievementLevelIndex;

  constructor(private readonly source: DeferredAchievementLevels) {
    this.info = source.info;
    this.indexOf = oncePerSubject((subjectId) => {
      const items = source.load(subjectId);
      return new AchievementLevelIndex({
        ...source.info,
        standardLevels: items.filter((item): item is StandardAchievementLevels => item.type === 'standardLevels'),
        areaLevels: items.filter((item): item is AreaAchievementLevels => item.type === 'areaLevels'),
      });
    }, this.loaded);
  }

  countsForSubject(subjectId: string): AchievementLevelCounts {
    return this.source.countsForSubject(subjectId);
  }

  forStandard(standard: Standard): StandardAchievementLevels | undefined {
    const whole = this.loaded.get(standard.subjectId);
    return whole ? whole.forStandard(standard) : this.source.loadStandard(standard.subjectId, `al:${standard.id}`);
  }

  areasForStandard(standard: Standard): AreaAchievementLevels[] {
    return this.indexOf(standard.subjectId).areasForStandard(standard);
  }

  standardsForSubject(subjectId: string): StandardAchievementLevels[] {
    return this.indexOf(subjectId).standardsForSubject(subjectId);
  }

  areasForSubject(subjectId: string): AreaAchievementLevels[] {
    return this.indexOf(subjectId).areasForSubject(subjectId);
  }
}
