/**
 * 검색 재현율 평가 도우미. eval/queries.json 의 질의 100개를 엔진에 던져 재현율@10 을 잰다.
 * 재현율@10 = (정답 코드 가운데 상위 10개 안에 든 수) / min(정답 수, 10).
 * 정답이 10개를 넘는 질의에서도 만점이 가능하도록 분모를 10으로 자른다 (지금은 정답이 최대 7개).
 */
import { readFileSync } from 'node:fs';

import type { SearchOptions } from '../src/index.js';

export const TOP_K = 10;

export interface EvalQuery {
  id: string;
  split: 'dev' | 'holdout';
  category: 'term' | 'para' | 'abbr' | 'grade' | 'space' | 'teacher';
  query: string;
  gold: string[];
}

export interface QueryResult {
  id: string;
  split: EvalQuery['split'];
  category: EvalQuery['category'];
  query: string;
  recall: number;
  /** 정답이 상위 10개에 하나라도 들었는지 */
  hit: boolean;
  /** 정답 가운데 가장 앞선 순위 (1부터, 상위 50개 안에 없으면 null) */
  firstRank: number | null;
  /** 상위 10개에 못 든 정답 코드 */
  missed: string[];
}

export interface Summary { count: number; recall: number; hitRate: number }

export type SearchFn = (query: string, options: SearchOptions) => { hits: Array<{ standard: { id: string } }> };

export function loadQueries(): EvalQuery[] {
  return JSON.parse(readFileSync(new URL('../eval/queries.json', import.meta.url), 'utf8')) as EvalQuery[];
}

export function evaluate(search: SearchFn, queries: readonly EvalQuery[]): QueryResult[] {
  return queries.map((item) => {
    const ids = search(item.query, { limit: 50 }).hits.map((hit) => hit.standard.id);
    const top = new Set(ids.slice(0, TOP_K));
    const found = item.gold.filter((code) => top.has(code));
    const ranks = item.gold.map((code) => ids.indexOf(code)).filter((rank) => rank >= 0);
    return {
      id: item.id, split: item.split, category: item.category, query: item.query,
      recall: found.length / Math.min(item.gold.length, TOP_K),
      hit: found.length > 0,
      firstRank: ranks.length > 0 ? Math.min(...ranks) + 1 : null,
      missed: item.gold.filter((code) => !top.has(code)),
    };
  });
}

export function summarize(results: readonly QueryResult[]): Summary {
  const count = results.length;
  return {
    count,
    recall: results.reduce((sum, result) => sum + result.recall, 0) / count,
    hitRate: results.filter((result) => result.hit).length / count,
  };
}
