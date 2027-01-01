/**
 * 바이트 그대로 실은 큰 묶음에서, 묻는 과목의 항목만 잘라 읽는다.
 * 통째로 JSON.parse 하면 시작 시간이 길어지고, 요청 때 하면 무료 요금제의 요청당 CPU(10 ms)를 넘는다. 과목 하나는 1 ms 안팎이다.
 * 자리표(data-index.json)는 scripts/make-data-index.mjs 가 만든다.
 */
import type { AchievementLevelItem, DeferredAchievementLevels, DeferredBundles } from '@teachwright/curriculum/core';

type StandardItem = ReturnType<DeferredAchievementLevels['loadStandard']>;
type Ranges = Readonly<Record<string, ReadonlyArray<readonly [number, number]>>>;
type LevelsInfo = NonNullable<DeferredBundles['achievementLevels']>['info'];
type TeachingItem = ReturnType<NonNullable<DeferredBundles['teachingAssessment']>['load']>[number];

export interface DataIndex {
  achievementLevels: LevelsInfo & { byteLength: number; counts: Readonly<Record<string, readonly [number, number]>>; ranges: Ranges };
  teachingAssessment: { byteLength: number; ranges: Ranges };
  /** 소개 페이지에 쓰는 숫자 가운데 큰 묶음에서만 셀 수 있는 것. */
  landing: { withLevels: Record<'elementary' | 'middle' | 'high', number>; levelStatements: number; teachingAssessmentSubjects: number };
}

const own = <T>(table: Readonly<Record<string, T>>, key: string): T | undefined => (Object.hasOwn(table, key) ? table[key] : undefined);

function subjectReader<T>(data: ArrayBuffer, index: { byteLength: number; ranges: Ranges }, name: string): (subjectId: string) => T[] {
  if (data.byteLength !== index.byteLength) {
    throw new Error(`${name} 자리표가 데이터와 다릅니다. node scripts/make-data-index.mjs 를 다시 돌려 주세요.`);
  }
  const bytes = new Uint8Array(data);
  const decoder = new TextDecoder();
  return (subjectId) => {
    const texts = (own(index.ranges, subjectId) ?? []).map(([start, end]) => decoder.decode(bytes.subarray(start, end)));
    return JSON.parse(`[${texts.join(',')}]`) as T[];
  };
}

const NEWLINE = 0x0a;
const COMMA = 0x2c;

const startsWith = (bytes: Uint8Array, at: number, head: Uint8Array): boolean => head.every((byte, offset) => bytes[at + offset] === byte);

/** 항목이 한 줄에 하나씩이고 줄이 id 로 시작하므로(make-data-index.mjs 가 확인), 줄 머리만 보고 그 항목 하나를 읽는다. */
function itemReader(data: ArrayBuffer, ranges: Ranges): (subjectId: string, itemId: string) => StandardItem {
  const bytes = new Uint8Array(data);
  const encoder = new TextEncoder();
  const decoder = new TextDecoder();
  return (subjectId, itemId) => {
    const head = encoder.encode(`{"id":${JSON.stringify(itemId)},`);
    for (const [start, end] of own(ranges, subjectId) ?? []) {
      for (let line = start; line < end;) {
        const found = bytes.indexOf(NEWLINE, line);
        const stop = found === -1 || found > end ? end : found;
        if (startsWith(bytes, line, head)) return JSON.parse(decoder.decode(bytes.subarray(line, bytes[stop - 1] === COMMA ? stop - 1 : stop))) as StandardItem;
        line = stop + 1;
      }
    }
    return undefined;
  };
}

export function deferredBundles(levels: ArrayBuffer, teaching: ArrayBuffer, index: DataIndex): DeferredBundles {
  const { license, sources, counts } = index.achievementLevels;
  return {
    achievementLevels: {
      info: { license, sources },
      countsForSubject: (subjectId) => {
        const [standardLevels, areaLevels] = own(counts, subjectId) ?? [0, 0];
        return { standardLevels, areaLevels };
      },
      load: subjectReader<AchievementLevelItem>(levels, index.achievementLevels, '성취수준'),
      loadStandard: itemReader(levels, index.achievementLevels.ranges),
    },
    teachingAssessment: { load: subjectReader<TeachingItem>(teaching, index.teachingAssessment, '교수⋅학습 및 평가') },
  };
}
