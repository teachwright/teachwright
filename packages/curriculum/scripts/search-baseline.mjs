#!/usr/bin/env node
// search() 결과를 저장한다. 검색 구현을 바꾸기 전에 만들어 두고, tests/search-index.test.ts 가 바꾼 뒤 결과와 대조한다.
// 데이터(data/)가 바뀌면 결과도 바뀌므로, 그때는 바꾸기 전 구현으로 다시 만든다: npm run build && node scripts/search-baseline.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

const { loadCurriculum } = await import(new URL('../dist/index.js', import.meta.url));
const cases = JSON.parse(readFileSync(new URL('../tests/fixtures/search-cases.json', import.meta.url), 'utf8'));
const curriculum = loadCurriculum();

export function runCase(engine, query, options) {
  try {
    const result = engine.search(query, { limit: 50, ...options });
    return {
      matchMode: result.matchMode, total: result.total, offset: result.offset,
      hits: result.hits.map((hit) => [hit.standard.id, hit.score, hit.matchedIn.join(',')]),
    };
  } catch (error) {
    return { error: error.message };
  }
}

const all = [...cases.queries.map((query) => ({ query, options: {} })), ...cases.withOptions];
const standards = readFileSync(new URL('../data/kr/2022/standards.json', import.meta.url));
const baseline = {
  note: '검색 색인 도입 전(선형 탐색) search() 결과. 바꾼 뒤에도 똑같아야 한다.',
  standardsSha256: createHash('sha256').update(standards).digest('hex'),
  cases: all.map(({ query, options }) => ({ query, options, result: runCase(curriculum, query, options) })),
};
writeFileSync(new URL('../tests/fixtures/search-baseline.json', import.meta.url), `${JSON.stringify(baseline)}\n`);
process.stdout.write(`검색 기준 결과 ${baseline.cases.length}개를 저장했습니다.\n`);
