import { writeFileSync } from 'node:fs';

import { describe, expect, it } from 'vitest';

import { loadCurriculum, loadPack } from '../src/index.js';
import { evaluate, loadQueries, summarize, type QueryResult, type Summary } from './search-recall-lib.js';

const curriculum = loadCurriculum();
const pack = loadPack({ country: 'kr' });
const queries = loadQueries();

describe('재현율 평가 집합 (eval/queries.json)', () => {
  it('질의 100개, 확인용 30개, 정답 코드는 모두 실제 성취기준이다', () => {
    const known = new Set(pack.standards.map((standard) => standard.id));
    expect(queries).toHaveLength(100);
    expect(queries.filter((item) => item.split === 'holdout')).toHaveLength(30);
    expect(new Set(queries.map((item) => item.id)).size).toBe(100);
    for (const item of queries) {
      expect(item.gold.length, item.id).toBeGreaterThan(0);
      expect(new Set(item.gold).size, item.id).toBe(item.gold.length);
      for (const code of item.gold) expect(known.has(code), `${item.id} ${code}`).toBe(true);
    }
  });

  it('질의는 교과·학교급·유형이 고르게 섞여 있다', () => {
    const categories = new Set(queries.map((item) => item.category));
    expect(categories).toEqual(new Set(['term', 'para', 'abbr', 'grade', 'space', 'teacher']));
    const levels = new Set(queries.flatMap((item) => item.gold.map((code) => pack.standards.find((standard) => standard.id === code)!.schoolLevel)));
    expect(levels).toEqual(new Set(['elementary', 'middle', 'high']));
  });
});

function report(expand: boolean): { all: Summary; dev: Summary; holdout: Summary; results: QueryResult[] } {
  const results = evaluate((query, options) => curriculum.search(query, { ...options, expand }), queries);
  return {
    all: summarize(results),
    dev: summarize(results.filter((result) => result.split === 'dev')),
    holdout: summarize(results.filter((result) => result.split === 'holdout')),
    results,
  };
}

describe('재현율@10', () => {
  const plain = report(false);
  const expanded = report(true);

  it('점수를 남긴다 (TW_RECALL_REPORT=폴더 를 주면 plain.json, expanded.json 으로 쓴다)', () => {
    for (const [name, value] of [['plain', plain], ['expanded', expanded]] as const) {
      console.log(`${name} 전체 ${value.all.recall.toFixed(3)} (맞힘 ${value.all.hitRate.toFixed(2)}) / 개발 ${value.dev.recall.toFixed(3)} / 확인용 ${value.holdout.recall.toFixed(3)}`);
      const target = process.env.TW_RECALL_REPORT;
      if (target) writeFileSync(`${target}/${name}.json`, JSON.stringify(value, null, 1));
    }
    expect(plain.all.count).toBe(100);
  });
});
