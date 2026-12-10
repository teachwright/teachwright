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

  it('원본과 같은 개수를 담고 있다', () => {
    expect(pack.standards).toHaveLength(4451);
    expect(new Set(pack.standards.map((item) => item.code)).size).toBe(4440);
    expect(new Set(pack.standards.map((item) => item.id)).size).toBe(4451);
    expect(pack.subjects).toHaveLength(264);
    expect(pack.coreIdeas).toHaveLength(1133);
    expect(pack.subjects.reduce((sum, subject) => sum + subject.standardCount, 0)).toBe(4451);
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
      expect(item.source.book).toMatch(/^별책\d+$/);
      expect(item.curriculumVersion).toBe('2022');
    }
    expect(pack.framework.notices.map((notice) => notice.id)).toEqual(['교육부 고시 제2022-33호', '국가교육위원회 고시 제2024-3호']);
    expect(pack.framework.sources[0]?.license).toBe('CC BY 4.0');
  });

  it('띄어쓰기 수정이 적용돼 있다', () => {
    const text = pack.standards.map((item) => `${item.statement}\n${item.explanation ?? ''}`).join('\n');
    expect(text).not.toContain('특징으 로는');
    expect(text).not.toContain('파 형을');
  });
});

describe('성취수준 선택 묶음 (data/kr/2022/achievement-levels)', () => {
  it('엔진이 읽은 개수가 파일의 counts 와 같고, 패키지 사본이 원본과 같다 (이용 조건 README 포함)', () => {
    const pack = loadPack({ country: 'kr', version: '2022', dataDir: repoData });
    expect(pack.achievementLevels?.standardLevels).toHaveLength(3108);
    expect(pack.achievementLevels?.areaLevels).toHaveLength(647);
    const packaged = fileURLToPath(new URL('../data/kr/2022/achievement-levels', import.meta.url));
    for (const file of ['levels.json', 'schema.json', 'README.md']) {
      expect(readFileSync(join(packaged, file)).equals(readFileSync(join(repoData, 'kr', '2022', 'achievement-levels', file))), file).toBe(true);
    }
  });
});
