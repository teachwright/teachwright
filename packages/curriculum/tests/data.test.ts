import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { Ajv2020 } from 'ajv/dist/2020.js';
import { describe, expect, it } from 'vitest';

import { loadPack } from '../src/index.js';

const repoData = fileURLToPath(new URL('../../../data', import.meta.url));
const readJson = (path: string): unknown => JSON.parse(readFileSync(path, 'utf8'));

describe('한국 2022 데이터 (data/kr/2022)', () => {
  const pack = loadPack({ country: 'kr', version: '2022', dataDir: repoData });

  it('원본과 같은 개수를 담고 있다 (초·중·고 별책 원문 4,451행 + 외국어·국제 계열 원문 716행)', () => {
    expect(pack.standards).toHaveLength(5167);
    expect(new Set(pack.standards.map((item) => item.code)).size).toBe(5156);
    expect(new Set(pack.standards.map((item) => item.id)).size).toBe(5167);
    expect(pack.subjects).toHaveLength(327);
    expect(pack.coreIdeas).toHaveLength(1133);
    expect(pack.subjects.reduce((sum, subject) => sum + subject.standardCount, 0)).toBe(5167);
  });

  it('외국어·국제 계열 59과목은 2015 개정 별책23·24 원문에서 왔고 모두 고등학교 진로 선택이다', () => {
    const track = pack.standards.filter((item) => ['외국어 계열', '국제 계열'].includes(item.subjectGroup));
    expect(track).toHaveLength(716);
    expect(new Set(track.map((item) => item.subjectId)).size).toBe(59);
    expect(new Set(track.map((item) => item.source.book))).toEqual(new Set(['별책23(2015-74호)', '별책24(2024-1호)']));
    for (const item of track) {
      expect([item.schoolLevel, item.gradeGroup, item.category, item.explanation]).toEqual(['high', '고등학교 선택 과목', '진로선택', null]);
      expect(item.code).toMatch(/^\[12/);
    }
    const codes = new Set(track.map((item) => item.code));
    expect(codes.has('[12스회Ⅱ-01-01]') && codes.has('[12전스-05-04]')).toBe(true);  // 원문 오기를 고친 코드
    expect([...codes].some((code) => code.startsWith('[12스문'))).toBe(false);  // 2015 개정 문화 과목은 들여오지 않는다
    const source = pack.framework.sources.find((item) => item.id === 'foreign-intl-track');
    expect(source?.attribution).toContain('교육부 고시 제2015-74호');
    expect(source?.attribution).toContain('국가교육위원회 고시 제2024-1호');
  });

  it('두 과목에 겹치는 코드 11개는 id에 과목 이름을 붙여 구분한다', () => {
    const counts = new Map<string, number>();
    for (const item of pack.standards) counts.set(item.code, (counts.get(item.code) ?? 0) + 1);
    const duplicated = [...counts].filter(([, count]) => count > 1).map(([code]) => code).sort();
    expect(duplicated).toHaveLength(11);
    expect(duplicated).toEqual([...pack.framework.duplicatedCodes].sort());
    for (const item of pack.standards) {
      expect(item.id).toBe(duplicated.includes(item.code) ? `${item.code}|${item.subject}` : item.code);
    }
  });

  it('JSON Schema(data/kr/schema.json)에 맞는다', () => {
    const ajv = new Ajv2020({ allErrors: false, strict: false });
    ajv.addSchema(readJson(join(repoData, 'kr', 'schema.json')) as object, 'schema');
    const files: Array<[string, string]> = [
      ['framework.json', 'framework'], ['subjects.json', 'subjectsFile'],
      ['standards.json', 'standardsFile'], ['core-ideas.json', 'coreIdeasFile'],
      ['teaching-assessment.json', 'teachingAssessmentFile'],
    ];
    for (const [file, definition] of files) {
      const validate = ajv.getSchema(`schema#/$defs/${definition}`);
      expect(validate, definition).toBeDefined();
      const valid = validate!(readJson(join(repoData, 'kr', '2022', file)));
      expect(valid ? [] : validate!.errors, file).toEqual([]);
    }
  });

  it('성취기준의 과목·핵심 아이디어 연결이 실제 항목을 가리킨다', () => {
    const subjectIds = new Set(pack.subjects.map((subject) => subject.id));
    const ideas = new Map(pack.coreIdeas.map((idea) => [idea.id, idea]));
    for (const item of pack.standards) {
      expect(subjectIds.has(item.subjectId), item.id).toBe(true);
      for (const id of item.coreIdeaIds) {
        const idea = ideas.get(id);
        expect(idea?.subjectIds, `${item.id} → ${id}`).toContain(item.subjectId);
      }
    }
    for (const idea of pack.coreIdeas) for (const id of idea.subjectIds) expect(subjectIds.has(id), idea.id).toBe(true);
  });

  it('모든 항목에 원문 구분과 출처가 있다', () => {
    for (const item of [...pack.standards, ...pack.coreIdeas]) {
      expect(item.origin).toBe('official');
      expect(item.reviewed).toBe(false);
      expect(item.source.book).toMatch(/^별책\d+(\(\d{4}-\d+호\))?$/);
      expect(item.curriculumVersion).toBe('2022');
    }
    expect(pack.framework.notices.map((notice) => notice.id)).toEqual(['교육부 고시 제2022-33호', '국가교육위원회 고시 제2024-3호', '교육부 고시 제2015-74호', '국가교육위원회 고시 제2024-1호']);
    expect(pack.framework.sources[0]?.license).toBe('CC BY 4.0');
  });

  it('PDF 추출 때 생기던 낱말 안 띄어쓰기가 없다', () => {
    const text = pack.standards.map((item) => `${item.statement}\n${item.explanation ?? ''}`).join('\n');
    expect(text).not.toContain('특징으 로는');
    expect(text).not.toContain('파 형을');
  });
});

describe('교수⋅학습 및 평가 선택 묶음 (data/kr/2022/teaching-assessment.json)', () => {
  const pack = loadPack({ country: 'kr', version: '2022', dataDir: repoData });
  const items = pack.teachingAssessment ?? [];

  it('원문 과목 249개, 고려 사항 955곳이고 모두 고시 원문(official, 대조 전)이다', () => {
    expect(items).toHaveLength(249);
    expect(items.reduce((sum, item) => sum + item.considerations.length, 0)).toBe(955);
    expect(new Set(items.map((item) => item.id)).size).toBe(249);
    for (const item of items) {
      expect(item.origin).toBe('official');
      expect(item.reviewed).toBe(false);
      expect(item.source.book).toMatch(/^별책\d+$/);
      expect(item.source.file).toMatch(/^teaching-assessment\/[a-z-]+\.md$/);
    }
    expect(new Set(items.map((item) => item.source.book)).size).toBe(18);
  });

  it('2022 개정 별책의 과목 268개가 모두 원문 과목 하나에 이어지고, 이은 근거가 적혀 있다 (외국어·국제 계열 59과목은 교수⋅학습 원문을 아직 옮기지 않음)', () => {
    const linked = new Map<string, number>();
    for (const item of items) for (const id of item.subjectIds) linked.set(id, (linked.get(id) ?? 0) + 1);
    const unlinked = pack.subjects.filter((subject) => linked.get(subject.id) !== 1);
    expect(unlinked).toHaveLength(59);
    expect(new Set(unlinked.map((subject) => subject.subjectGroup))).toEqual(new Set(['외국어 계열', '국제 계열']));
    for (const subject of unlinked) expect(linked.has(subject.id)).toBe(false);
    const counts = (basis: string): number => items.filter((item) => item.subjectLink === basis).length;
    expect([counts('name+codes'), counts('codes'), counts('name'), counts('none')]).toEqual([246, 2, 1, 0]);
    expect(items.filter((item) => item.subjectLink === 'codes').map((item) => item.subjectTitle)).toEqual(['영어 I', '실과 (초등학교)']);
  });

  it('소제목은 방향·방법으로 읽히고, 패키지 사본이 원본과 같다', () => {
    const kinds = (key: 'teachingLearning' | 'assessment'): string[] => items.map((item) => item[key].sections.map((section) => section.kind).join('+'));
    expect(new Set(kinds('assessment'))).toEqual(new Set(['direction+method']));
    expect(kinds('teachingLearning').filter((kind) => kind !== 'direction+method')).toEqual(['method']);  // 러시아 문화: 원문에 (1) 소제목이 없다
    const packaged = fileURLToPath(new URL('../data/kr/2022/teaching-assessment.json', import.meta.url));
    expect(readFileSync(packaged).equals(readFileSync(join(repoData, 'kr', '2022', 'teaching-assessment.json')))).toBe(true);
  });
});

describe('성취수준 선택 묶음 (data/kr/2022/achievement-levels)', () => {
  it('엔진이 읽은 개수가 파일의 counts 와 같고, 패키지 사본이 원본과 같다 (이용 조건 README 포함)', () => {
    const pack = loadPack({ country: 'kr', version: '2022', dataDir: repoData });
    expect(pack.achievementLevels?.standardLevels).toHaveLength(5161);
    expect(pack.achievementLevels?.areaLevels).toHaveLength(927);
    const packaged = fileURLToPath(new URL('../data/kr/2022/achievement-levels', import.meta.url));
    for (const file of ['levels.json', 'schema.json', 'README.md']) {
      expect(readFileSync(join(packaged, file)).equals(readFileSync(join(repoData, 'kr', '2022', 'achievement-levels', file))), file).toBe(true);
    }
  });
});
