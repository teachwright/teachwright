import { describe, expect, it } from 'vitest';

import { loadCurriculum, loadPack, squash } from '../src/index.js';
import { MAX_ALTERNATIVES_PER_TERM, MAX_EXPANDED_LOOKUPS, limitLookups, planQuery, stemOf } from '../src/query-expansion.js';
import { SYNONYMS } from '../src/synonyms.js';
import { evaluate, loadQueries, summarize } from './search-recall-lib.js';

const curriculum = loadCurriculum();
const pack = loadPack({ country: 'kr' });

describe('조사·어미 떼기 (stemOf)', () => {
  it('조사와 어미를 떼고 두 글자 이상 줄기만 돌려준다', () => {
    expect(stemOf('식물이')).toBe('식물');
    expect(stemOf('양분을')).toBe('양분');
    expect(stemOf('분모가')).toBe('분모');
    expect(stemOf('탐구하기')).toBe('탐구');
    expect(stemOf('안전하게')).toBe('안전');
    expect(stemOf('광합성')).toBeNull();
    expect(stemOf('지진')).toBeNull();
    expect(stemOf('기후변화')).toBeNull();
    expect(stemOf('독도')).toBeNull();
  });
});

describe('질의 계획 (planQuery)', () => {
  it('학년 표시와 학교급 말은 낱말에서 빼고 조건으로 읽는다', () => {
    const plan = planQuery('초등 5학년 도형의 넓이');
    expect(plan.terms.map((term) => term.text)).toEqual(['도형의', '넓이']);
    expect(plan.terms[0]!.alternatives).toEqual(['도형']);
    expect([...plan.gradeGroups]).toEqual(['초등학교 5~6학년']);
    expect([...plan.schoolLevels]).toEqual(['elementary']);
    expect([...planQuery('중2 연립방정식').gradeGroups]).toEqual(['중학교 1~3학년']);
    expect([...planQuery('고1 통합과학').gradeGroups]).toEqual(['고등학교 공통 과목']);
    expect([...planQuery('고3 미적분').gradeGroups]).toEqual(['고등학교 선택 과목']);
  });

  it('학년 표시만 쓴 질의는 그대로 낱말로 찾는다', () => {
    const plan = planQuery('초5');
    expect(plan.terms.map((term) => term.text)).toEqual(['초5']);
    expect(plan.gradeGroups.size).toBe(0);
  });

  it('수업 말투 군말은 다른 낱말이 있을 때만 뺀다', () => {
    expect(planQuery('진로 탐색 활동').terms.map((term) => term.text)).toEqual(['진로', '탐색']);
    expect(planQuery('수업 활동').terms.map((term) => term.text)).toEqual(['수업', '활동']);
  });

  it('낱말이 둘 이상이면 띄어쓰기를 없앤 낱말로도 읽는다', () => {
    expect(planQuery('인공 지능').joined).toBe('인공지능');
    expect(planQuery('광합성').joined).toBeNull();
  });

  it('사전의 대신할 말을 붙이고 원래 낱말은 넣지 않는다', () => {
    expect(planQuery('통사 헌법').terms[0]).toEqual({ text: '통사', alternatives: ['통합사회'] });
    expect(planQuery('AI 윤리').terms[0]!.alternatives).toEqual(['인공지능']);
    expect(planQuery('식물이 양분을').terms.map((term) => term.alternatives)).toEqual([['식물'], ['양분', '광합성']]);
  });

  it('대신할 말까지 합친 조회 수가 상한을 넘지 않는다', () => {
    const plan = limitLookups(planQuery('통사 통과 확통 신재생 수증기 컴퓨터 쓰레기 식사 햇빛 친환경'));
    const lookups = plan.terms.length + plan.terms.reduce((sum, term) => sum + term.alternatives.length, 0) + (plan.joined ? 1 : 0);
    expect(lookups).toBeLessThanOrEqual(MAX_EXPANDED_LOOKUPS);
    for (const term of plan.terms) expect(term.alternatives.length).toBeLessThanOrEqual(MAX_ALTERNATIVES_PER_TERM);
  });
});

describe('교과 용어 사전 (synonyms.ts)', () => {
  const corpus = squash(pack.standards.map((standard) => `${standard.statement} ${standard.area ?? ''} ${standard.subject} ${standard.explanation ?? ''}`).join(' '));

  it('열쇠는 비교용 꼴이고, 값은 열쇠와 다르며 다섯 개 이하다', () => {
    for (const [key, values] of Object.entries(SYNONYMS)) {
      expect(key, key).toBe(squash(key));
      expect(values.length, key).toBeGreaterThan(0);
      expect(values.length, key).toBeLessThanOrEqual(MAX_ALTERNATIVES_PER_TERM);
      for (const value of values) {
        expect(value, `${key} → ${value}`).toBe(squash(value));
        expect(value, key).not.toBe(key);
      }
    }
  });

  it('값은 모두 실제 성취기준 글(문장·영역·과목·해설)에 나오는 교과 용어다', () => {
    for (const [key, values] of Object.entries(SYNONYMS)) {
      for (const value of values) expect(corpus.includes(value), `${key} → ${value}`).toBe(true);
    }
  });
});

describe('확장 검색 (expand)', () => {
  it('expand 를 끄면 기본 검색과 결과가 같다', () => {
    for (const query of ['광합성', '식물이 양분을 만드는 과정', '초5 분수', '기후 변화 탐구']) {
      expect(curriculum.search(query, { expand: false })).toEqual(curriculum.search(query));
    }
  });

  it('낱말이 성취기준에 그대로 있으면 확장해도 첫 결과가 달라지지 않는다 (뒤는 일부만 든 것이 이어질 수 있다)', () => {
    for (const query of ['광합성', '피타고라스 정리', '소인수분해', '조건부확률']) {
      expect(curriculum.search(query, { expand: true, limit: 1 }).hits.map((hit) => hit.standard.id))
        .toEqual(curriculum.search(query, { limit: 1 }).hits.map((hit) => hit.standard.id));
    }
  });

  it('조사가 붙은 풀어 쓴 말도 교과 용어 성취기준을 찾는다', () => {
    const plain = curriculum.search('식물이 양분을 만드는 과정').hits.slice(0, 10).map((hit) => hit.standard.id);
    const expanded = curriculum.search('식물이 양분을 만드는 과정', { expand: true }).hits.map((hit) => hit.standard.id);
    expect(plain).not.toContain('[9과12-01]');
    expect(expanded).toContain('[9과12-01]');
  });

  it('학년 표시는 그 학년 성취기준을 앞에 둔다', () => {
    const top = curriculum.search('초5 분수', { expand: true, limit: 5 }).hits;
    expect(top.length).toBeGreaterThan(0);
    for (const hit of top) expect(hit.standard.gradeGroup).toBe('초등학교 5~6학년');
  });

  it('띄어 쓴 말은 붙인 말로도 찾는다', () => {
    const hits = curriculum.search('산 화 환 원', { expand: true, limit: 10 }).hits.map((hit) => hit.standard.id);
    expect(hits).toContain('[12반응02-01]');
    expect(curriculum.search('산 화 환 원', { expand: true }).matchMode).toBe('all');
  });

  it('모든 낱말이 든 것이 모자라면 일부만 든 것으로 채운다', () => {
    const result = curriculum.search('고유 전통 음악 가치', { expand: true, limit: 10 });
    expect(result.matchMode).toBe('all');
    expect(result.hits.length).toBe(10);
  });

  it('필터와 함께 써도 필터를 지킨다', () => {
    const hits = curriculum.search('초5 분수', { expand: true, schoolLevel: 'middle', limit: 20 }).hits;
    for (const hit of hits) expect(hit.standard.schoolLevel).toBe('middle');
  });

  it('낱말이 10개(중복 제외)를 넘으면 확장해도 오류를 낸다', () => {
    expect(() => curriculum.search('가 나 다 라 마 바 사 아 자 차 카', { expand: true })).toThrow(/최대 10개/);
  });
});

describe('확장 검색 시간 (요청당 CPU 10 ms 예산, 이 PC 기준 값은 eval/README.md)', () => {
  it('낱말 10개, 사전에 있는 말만 쓴 최악 질의도 느슨한 상한(20 ms) 안에서 돈다', () => {
    const worst = '통사 통과 확통 신재생 수증기 컴퓨터 쓰레기 식사 햇빛 친환경';
    for (let warm = 0; warm < 5; warm += 1) curriculum.search(worst, { expand: true });
    const times: number[] = [];
    for (let round = 0; round < 40; round += 1) {
      const start = process.hrtime.bigint();
      curriculum.search(worst, { expand: true });
      times.push(Number(process.hrtime.bigint() - start) / 1e6);
    }
    times.sort((a, b) => a - b);
    expect(times[Math.floor(times.length / 2)]!).toBeLessThan(20);
  });
});

describe('재현율@10 기준선 (eval/queries.json, 질의 100개 중 확인용 30개)', () => {
  const queries = loadQueries();
  const search = (expand: boolean) => (query: string, options: Parameters<typeof curriculum.search>[1]) => curriculum.search(query, { ...options, expand });
  const plain = evaluate(search(false), queries);
  const expanded = evaluate(search(true), queries);
  const holdout = (results: typeof plain) => summarize(results.filter((result) => result.split === 'holdout'));
  const dev = (results: typeof plain) => summarize(results.filter((result) => result.split === 'dev'));

  it('지금 검색(기준선, 2026-12-11)은 전체 0.597, 개발 0.622, 확인용 0.538 이다 (외국어·국제 59과목을 넣은 뒤)', () => {
    expect(summarize(plain).recall).toBeCloseTo(0.597, 2);
    expect(dev(plain).recall).toBeCloseTo(0.622, 2);
    expect(holdout(plain).recall).toBeCloseTo(0.538, 2);
  });

  it('확장 검색은 전체·개발·확인용 모두 기준선보다 0.05 이상 오른다', () => {
    expect(summarize(expanded).recall).toBeGreaterThanOrEqual(summarize(plain).recall + 0.05);
    expect(dev(expanded).recall).toBeGreaterThanOrEqual(dev(plain).recall + 0.05);
    expect(holdout(expanded).recall).toBeGreaterThanOrEqual(holdout(plain).recall + 0.05);
  });

  it('확장 검색은 어느 질의의 재현율도 낮추지 않는다', () => {
    const lowered = plain.filter((result, at) => expanded[at]!.recall < result.recall - 1e-9).map((result) => result.query);
    expect(lowered).toEqual([]);
  });
});
