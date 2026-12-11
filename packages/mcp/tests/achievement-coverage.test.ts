/**
 * 성취기준 ↔ 성취수준 연결 전수 시험.
 *
 * standards.json 의 모든 성취기준(5,167개)을 운영(stdio·원격 Worker)과 같은 도구 실행 함수(callTool, createServer 가 그대로 부름)로
 * get_standard·get_achievement_levels(코드로, 과목으로)에 물어 성취수준이 나오는지 본다.
 * 성취수준이 없어도 되는 것은 원 자료에 정말 없는 것뿐이고, 목록은 tools/achievement-levels/sources.json 의
 * knownMissing(성취기준별)·knownMissingAreaLevels(영역별) 한 곳에 있다 (근거: data/kr/2022/achievement-levels/missing.md).
 * 목록 밖의 성취기준이 빠지거나, 목록 안의 것이 생기면(목록이 낡으면) 실패한다.
 */
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { loadCurriculum, type Standard } from '@teachwright/curriculum';
import { describe, expect, it } from 'vitest';

import { callTool } from '../src/server.js';

const ROOT = new URL('../../../', import.meta.url);
const readJson = (path: string): any => JSON.parse(readFileSync(fileURLToPath(new URL(path, ROOT)), 'utf8'));
const manifest = readJson('tools/achievement-levels/sources.json');
const KNOWN_MISSING = new Set<string>(manifest.knownMissing.ids);
const KNOWN_MISSING_AREA = new Set<string>(manifest.knownMissingAreaLevels.ids);
/** 연결률 하한. 지금 5,161 / 5,167 (99.88%). */
const MIN_LINK_RATE = 0.998;
const SLOW = 180_000;

const curriculum = loadCurriculum();
const standards: Standard[] = readJson('data/kr/2022/standards.json').items;
const subjectIds = [...new Set(standards.map((standard) => standard.subjectId))];
/** 다른 고시 원문에서 들여온 외국어·국제 계열(별책23·24)만 로마 숫자 뒤 하이픈을 빼거나 넣어 적어도 같은 성취기준이다. */
const BORROWED = /\(\d{4}-\d+호\)$/;

function call(name: string, args: Record<string, unknown>): any {
  const result = callTool(curriculum, name, args);
  const first = result.content[0];
  const text = first?.type === 'text' ? first.text : '';
  return result.isError ? { error: text } : JSON.parse(text);
}

/** 과목으로 묻고, 답이 너무 크면 답의 안내(areas → gradeGroups)대로 나눠 다시 묻는다. 끝내 너무 크면 deadEnds 에 넣는다. */
function codesBySubject(subjectId: string, deadEnds: unknown[]): Set<string> {
  const codes = new Set<string>();
  const ask = (args: Record<string, unknown>, depth: number): void => {
    const answer = call('get_achievement_levels', args);
    if (answer.error) { deadEnds.push({ ...args, error: answer.error }); return; }
    if (!answer.tooLarge) {
      for (const result of answer.results ?? []) if (result.status === 'found') codes.add(result.code);
      return;
    }
    if (depth === 0) for (const area of answer.areas) ask({ ...args, ...(area.name === null ? {} : { area: area.name }) }, 1);
    else if (depth === 1 && answer.gradeGroups) for (const gradeGroup of answer.gradeGroups) ask({ ...args, grade_group: gradeGroup }, 2);
    else deadEnds.push({ ...args, notice: answer.notice });
  };
  ask({ subject_id: subjectId }, 0);
  return codes;
}

describe('성취기준 ↔ 성취수준 전수 연결', () => {
  it('허용 목록은 실제 성취기준 id 이다', () => {
    const ids = new Set(standards.map((standard) => standard.id));
    for (const id of [...KNOWN_MISSING, ...KNOWN_MISSING_AREA]) expect(ids.has(id), id).toBe(true);
  });

  it('모든 성취기준을 코드로 물으면 get_standard·get_achievement_levels 에 성취수준이 나온다 (원 자료에 없는 것만 빼고)', () => {
    const unlinked: string[] = [];
    for (const standard of standards) {
      const got = call('get_standard', { code: standard.code });
      const entry = got.standards?.find((item: any) => item.id === standard.id);
      expect(entry, standard.id).toBeDefined();
      const asked = call('get_achievement_levels', { code: standard.code });
      const result = asked.results?.find((item: any) => item.subjectId === standard.subjectId);
      const inStandard = Array.isArray(entry?.achievementLevels?.levels) && entry.achievementLevels.levels.length > 0;
      const byCode = result?.status === 'found' && result.levels.length > 0;
      expect(inStandard, `${standard.id}: get_standard 와 get_achievement_levels 가 다르게 답함`).toBe(byCode);
      if (!byCode) {
        expect(result?.status, standard.id).toBe('noData');
        unlinked.push(standard.id);
      }
    }
    expect(new Set(unlinked)).toEqual(KNOWN_MISSING);
    expect((standards.length - unlinked.length) / standards.length).toBeGreaterThanOrEqual(MIN_LINK_RATE);
  }, SLOW);

  it('모든 과목을 과목으로 물으면(너무 크면 안내대로 영역·학년군으로 나눠) 같은 성취기준이 모두 나온다', () => {
    const deadEnds: unknown[] = [];
    const missing: string[] = [];
    for (const subjectId of subjectIds) {
      const codes = codesBySubject(subjectId, deadEnds);
      for (const standard of standards) {
        if (standard.subjectId === subjectId && !KNOWN_MISSING.has(standard.id) && !codes.has(standard.code)) missing.push(standard.id);
      }
    }
    expect(deadEnds).toEqual([]);
    expect(missing).toEqual([]);
  }, SLOW);

  it('영역별 성취수준 표가 있는 과목에서는 모든 성취기준이 어느 영역 표에 든다 (원 자료에 없는 영역만 빼고)', () => {
    const subjectsWithAreas = new Set(subjectIds.filter((id) => curriculum.subjectAchievementLevels(id).areaLevels.length > 0));
    const uncovered = standards
      .filter((standard) => subjectsWithAreas.has(standard.subjectId))
      .filter((standard) => {
        const answer = call('get_achievement_levels', { code: standard.code, include_area_levels: true });
        return !answer.areaLevels.some((area: any) => area.subjectId === standard.subjectId && area.standardCodes.includes(standard.code));
      })
      .map((standard) => standard.id);
    expect(new Set(uncovered)).toEqual(KNOWN_MISSING_AREA);
  }, SLOW);

  it('코드 표기 변형: 대괄호 없음·전각 괄호·라틴 I 는 같은 성취기준이고, 하이픈은 외국어·국제 계열만 맞추고 나머지는 제안만 한다', () => {
    const wrong: string[] = [];
    const toLatin = (text: string): string => text.replace(/Ⅰ/g, 'I').replace(/Ⅱ/g, 'II').replace(/Ⅲ/g, 'III');
    for (const standard of standards) {
      if (KNOWN_MISSING.has(standard.id)) continue;
      const inner = standard.code.slice(1, -1);
      const same = [inner, `［${inner}］`, `[${toLatin(inner)}]`];
      const toggled = /[ⅠⅡⅢ]-\d/.test(inner) ? inner.replace(/([ⅠⅡⅢ])-(\d)/, '$1$2') : inner.replace(/([ⅠⅡⅢ])(\d)/, '$1-$2');
      const borrowed = BORROWED.test(standard.source.book);
      if (toggled !== inner && borrowed) same.push(`[${toggled}]`, toLatin(toggled));
      for (const code of same) {
        const hit = call('get_achievement_levels', { code }).results?.find((item: any) => item.subjectId === standard.subjectId);
        if (hit?.status !== 'found' || hit.code !== standard.code) wrong.push(`${code} → ${standard.code}`);
      }
      if (toggled !== inner && !borrowed) {
        const [first] = call('get_achievement_levels', { code: `[${toggled}]` }).results;
        if (first.status !== 'unknownCode' || first.similarCodes?.[0] !== standard.code) wrong.push(`[${toggled}] 는 ${standard.code} 를 첫 제안으로만 줘야 함`);
      }
    }
    expect(wrong).toEqual([]);
  }, SLOW);
});
