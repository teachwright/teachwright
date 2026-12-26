import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

import { describe, expect, it } from 'vitest';

import { CurriculumDataError, curriculumFromData, packFromData } from '../src/core.js';
import { subjectSearchText } from '../src/former-names.js';
import { loadCurriculum, loadPack, type Curriculum, type SearchOptions, type Standard } from '../src/index.js';
import { TextIndex } from '../src/search-index.js';
import { countOccurrences, normalizeCode, splitTerms, squash } from '../src/text.js';

const curriculum = loadCurriculum();
const pack = loadPack({ country: 'kr' });

interface Baseline {
  standardsSha256: string;
  cases: Array<{ query: string; options: SearchOptions; result: unknown }>;
}
const baseline = JSON.parse(readFileSync(new URL('./fixtures/search-baseline.json', import.meta.url), 'utf8')) as Baseline;

/** scripts/search-baseline.mjs 의 runCase 와 같은 모양으로 결과를 줄인다. */
function runCase(engine: Curriculum, query: string, options: SearchOptions): unknown {
  try {
    const result = engine.search(query, { limit: 50, ...options });
    return {
      matchMode: result.matchMode, total: result.total, offset: result.offset,
      hits: result.hits.map((hit) => [hit.standard.id, hit.score, hit.matchedIn.join(',')]),
    };
  } catch (error) {
    return { error: (error as Error).message };
  }
}

const linearTexts = pack.standards.map((standard) => ({
  code: normalizeCode(standard.code), statement: squash(standard.statement), area: squash(standard.area ?? ''),
  subject: subjectSearchText(standard), explanation: squash(standard.explanation ?? ''),
}));

/** 색인 도입 전의 선형 탐색을 그대로 옮긴 참조 구현. 색인 검색과 결과가 같아야 한다. */
function linearSearch(query: string, options: SearchOptions): unknown {
  const weights = { code: 30, statement: 10, area: 6, subject: 4, explanation: 2 } as const;
  const terms = splitTerms(query);
  if (terms.length === 0) return { error: '검색어가 비어 있습니다. 찾을 낱말을 넣어 주세요.' };
  const limit = Math.min(Math.max(Math.trunc(options.limit ?? 50), 1), 50);
  const offset = Math.max(Math.trunc(options.offset ?? 0), 0);
  const subjectIds = options.subject ? new Set(curriculum.findSubjects(options.subject, options).map((subject) => subject.id)) : null;
  const wholeQuery = squash(query);
  const codeQuery = normalizeCode(query);
  const scored: Array<{ standard: Standard; score: number; matchedIn: string[]; position: number; matchedTerms: number }> = [];
  pack.standards.forEach((standard, position) => {
    if (options.schoolLevel && standard.schoolLevel !== options.schoolLevel) return;
    if (options.gradeGroup && standard.gradeGroup !== options.gradeGroup) return;
    if (options.category && standard.category !== options.category) return;
    if (options.subjectGroup && squash(standard.subjectGroup) !== squash(options.subjectGroup)) return;
    if (subjectIds && !subjectIds.has(standard.subjectId)) return;
    const text = linearTexts[position]!;
    let score = 0;
    let matchedTerms = 0;
    const matchedIn = new Set<string>();
    for (const term of terms) {
      let termScore = 0;
      for (const field of Object.keys(weights) as Array<keyof typeof weights>) {
        const count = countOccurrences(text[field], field === 'code' ? normalizeCode(term) : term);
        if (count === 0) continue;
        termScore += weights[field] + Math.min(count - 1, 3);
        matchedIn.add(field);
      }
      if (termScore > 0) matchedTerms += 1;
      score += termScore;
    }
    if (matchedTerms === 0) return;
    if (text.code === codeQuery) score += 100;
    if (terms.length > 1 && text.statement.includes(wholeQuery)) score += 15;
    scored.push({ standard, score, matchedIn: [...matchedIn], position, matchedTerms });
  });
  const all = scored.filter((hit) => hit.matchedTerms === terms.length);
  const pool = all.length > 0 ? all : scored;
  pool.sort((a, b) => b.matchedTerms - a.matchedTerms || b.score - a.score || a.position - b.position);
  return {
    matchMode: all.length > 0 ? 'all' : 'any', total: pool.length, offset,
    hits: pool.slice(offset, offset + limit).map((hit) => [hit.standard.id, hit.score, hit.matchedIn.join(',')]),
  };
}

/** 고정 씨앗 난수 (시험마다 같은 질의). */
function seeded(seed: number): () => number {
  let state = seed;
  return () => { state = (state * 1103515245 + 12345) % 2147483648; return state / 2147483648; };
}

describe('검색 색인: 결과가 색인 도입 전과 같다', () => {
  it('저장한 기준 결과(질의 85건, 순서·점수·matchedIn 포함)와 같다', () => {
    const sha = createHash('sha256').update(readFileSync(new URL('../data/kr/2022/standards.json', import.meta.url))).digest('hex');
    expect(sha, '데이터가 바뀌었습니다. 바꾸기 전 구현으로 scripts/search-baseline.mjs 를 다시 돌리세요.').toBe(baseline.standardsSha256);
    expect(baseline.cases.length).toBeGreaterThanOrEqual(80);
    for (const { query, options, result } of baseline.cases) {
      expect(runCase(curriculum, query, options), `${query} ${JSON.stringify(options)}`).toEqual(result);
    }
  });

  it('예전 선형 탐색과 무작위 질의 400개에서 같다 (조사 붙은 낱말, 여러 낱말, 코드 조각, 조건)', () => {
    const random = seeded(20261210);
    const pick = <T>(items: readonly T[]): T => items[Math.floor(random() * items.length)]!;
    const piece = (): string => {
      const standard = pick(pack.standards);
      const source = pick([standard.statement, standard.statement, standard.explanation ?? standard.statement, standard.code, standard.area ?? standard.subject]);
      const start = Math.floor(random() * Math.max(source.length - 1, 1));
      return source.slice(start, start + 1 + Math.floor(random() * 6));
    };
    const filters: SearchOptions[] = [{}, {}, { schoolLevel: 'middle' }, { gradeGroup: '초등학교 5~6학년' }, { subject: '과학' }, { category: '진로선택', offset: 3 }];
    for (let round = 0; round < 400; round += 1) {
      const words = Array.from({ length: 1 + Math.floor(random() * 3) }, piece);
      const query = words.join(random() < 0.8 ? ' ' : ', ');
      const options = pick(filters);
      expect(runCase(curriculum, query, options), `${query} ${JSON.stringify(options)}`).toEqual(linearSearch(query, options));
    }
  }, 60_000);
});

describe('낱말 수 상한', () => {
  it('중복을 뺀 낱말이 10개를 넘으면 한국어 오류를 내고, 10개까지는 찾는다', () => {
    const ten = '가 나 다 라 마 바 사 아 자 차';
    expect(curriculum.search(ten).total).toBeGreaterThan(0);
    expect(curriculum.search(`${ten} 가 나`).query).toBe(`${ten} 가 나`);
    expect(() => curriculum.search(`${ten} 카`)).toThrow(/최대 10개/);
  });
});

describe('TextIndex', () => {
  const texts = ['aaaa', 'abab', '', '광합성과 광합성', 'b\u0000a', 'ab', 'aaa'];
  const index = new TextIndex(texts);
  const counts = (needle: string, from = 0, to = texts.length): Array<[number, number]> => {
    const buffers = index.createBuffers();
    const found = index.count(needle, from, to, buffers);
    return Array.from({ length: found }, (_, at): [number, number] => [buffers.docs[at]!, buffers.counts[at]!]);
  };
  const expected = (needle: string, from = 0, to = texts.length): Array<[number, number]> => texts
    .map((text, doc): [number, number] => [doc, countOccurrences(text, needle)])
    .filter(([doc, count]) => count > 0 && doc >= from && doc < to);

  it('겹치지 않게 세는 것까지 indexOf 와 같다 (문서 범위 포함)', () => {
    for (const needle of ['a', 'aa', 'aaa', 'ab', 'ba', 'bab', '광합성', '합성', '성과 광', 'x', '', 'b\u0000a', '\u0000', 'aaaaa']) {
      for (const [from, to] of [[0, texts.length], [1, 4], [5, 7], [3, 3]] as const) {
        expect(counts(needle, from, to), `${JSON.stringify(needle)} ${from}-${to}`).toEqual(expected(needle, from, to));
      }
    }
  });
});

describe('파일 시스템 없는 진입점 (core)', () => {
  it('core 와 그것이 부르는 모듈은 node: 모듈을 불러오지 않는다', () => {
    for (const file of ['core.ts', 'curriculum.ts', 'pack-data.ts', 'search-index.ts', 'text.ts', 'errors.ts', 'types.ts']) {
      const source = readFileSync(new URL(`../src/${file}`, import.meta.url), 'utf8');
      const specifiers = [...source.matchAll(/\bfrom\s+'([^']+)'/g)].map((match) => match[1] ?? '');
      expect(specifiers.filter((name) => name.startsWith('node:') || name === './pack.js' || name === './index.js'), file).toEqual([]);
    }
  });

  it('메모리 JSON 으로 만든 엔진이 디스크에서 읽은 엔진과 같다', () => {
    const dir = new URL('../data/kr/2022/', import.meta.url);
    const read = (name: string): unknown => JSON.parse(readFileSync(new URL(name, dir), 'utf8'));
    const framework = read('framework.json') as { files: Record<string, string> };
    const files = Object.fromEntries(Object.values(framework.files).map((name) => [name, read(name)]));
    const memory = curriculumFromData({ country: 'kr', version: '2022', framework, files });
    expect(memory.framework.counts).toEqual(curriculum.framework.counts);
    expect(runCase(memory, '기후 변화 탐구', {})).toEqual(runCase(curriculum, '기후 변화 탐구', {}));

    const standards = files['standards.json'] as { count: number };
    expect(() => packFromData({ country: 'kr', version: '2022', framework, files: { ...files, 'standards.json': { ...standards, count: 1 } } }))
      .toThrow(/개수/);
    expect(() => packFromData({ country: 'kr', version: '2022', framework, files: { ...files, 'subjects.json': standards } }))
      .toThrow(/판이나 종류/);
    expect(() => packFromData({ country: 'kr', version: '2022', framework: { schemaVersion: 99 }, files }))
      .toThrow(CurriculumDataError);
  });
});
