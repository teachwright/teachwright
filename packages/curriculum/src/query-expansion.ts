/**
 * 검색어 확장. 성취기준 문장은 "광합성", "소화 효소" 같은 교과 용어로 쓰여 있고 교사는 풀어 쓴 말, 줄임말,
 * 조사가 붙은 말, 띄어쓴 말, "초5 분수" 같은 학년 표시로 묻는다. 그 차이를 메우는 규칙을 모았다.
 * 원래 낱말은 그대로 두고 대신할 수 있는 말(alternatives)을 덧붙이는 방식이라, 낱말이 그대로 있으면 결과는 달라지지 않는다.
 *
 * 규칙 (모두 데이터가 아닌 한국어 일반 규칙과 교과 용어 사전(synonyms.ts)에서 온다):
 *  1. 학년 표시(초5, 5학년, 중2, 고1)와 학교급 말(초등, 중학교, 고등학교)은 낱말에서 빼고 가산점 조건으로 쓴다.
 *  2. 수업 말투 군말(활동, 수업, 방법, 교육 …)은 다른 낱말이 남아 있으면 뺀다.
 *  3. 조사·어미를 뗀 줄기를 대신할 말로 더한다 ("식물이" → "식물").
 *  4. 교과 용어 사전의 대신할 말을 더한다 ("통사" → "통합사회").
 *  5. 낱말이 둘 이상이면 띄어쓰기를 모두 없앤 한 낱말(인공 지능 → 인공지능)로도 읽어 본다.
 */
import { SYNONYMS } from './synonyms.js';
import { splitTerms, squash } from './text.js';

/** 낱말 하나에 붙일 대신할 말의 상한 (검색 시간이 낱말 수 x 대신할 말 수에 비례한다). */
export const MAX_ALTERNATIVES_PER_TERM = 5;
/** 대신할 말까지 합쳐 한 번에 찾는 말의 수 상한. 요청당 CPU 시간 예산 때문에 둔다. */
export const MAX_EXPANDED_LOOKUPS = 24;

/** 수업 말투 군말. 성취기준 문장에는 거의 나오지 않아, 남겨 두면 "모든 낱말이 든 것"이 사라진다. */
const FILLER_TERMS: ReadonlySet<string> = new Set([
  '활동', '수업', '방법', '교육', '학습', '연습', '단원', '내용', '자료', '지도', '가르치기', '알기', '기르기', '하기', '익히기',
]);

/** 낱말 끝의 조사·어미. 긴 것부터 먼저 본다. 떼고 남은 줄기는 두 글자 이상이어야 한다. */
const ENDINGS: readonly string[] = [
  '에서는', '으로써', '으로서', '에게서', '이라는', '이라고', '으로는', '에서도', '에서', '에게', '으로', '로서', '로써', '까지', '부터',
  '처럼', '보다', '마다', '에는', '에도', '와의', '과의', '이나', '이며', '이고', '하는', '하기', '하고', '해서', '하여', '하며', '되는',
  '시키는', '하게', '적인', '적으로', '에', '의', '이', '가', '을', '를', '은', '는', '와', '과', '도', '만', '로', '며', '고', '기', '게',
].sort((a, b) => b.length - a.length);

const SCHOOL_LEVEL_WORDS: Readonly<Record<string, string>> = {
  초등: 'elementary', 초등학교: 'elementary', 중학교: 'middle', 중등: 'middle', 고등: 'high', 고등학교: 'high',
};
const GRADE_GROUP_OF_ELEMENTARY: Readonly<Record<string, string>> = { 1: '초등학교 1~2학년', 2: '초등학교 1~2학년', 3: '초등학교 3~4학년', 4: '초등학교 3~4학년', 5: '초등학교 5~6학년', 6: '초등학교 5~6학년' };

export interface ExpandedTerm {
  /** 사용자가 쓴 낱말 (squash 한 꼴) */
  text: string;
  /** 대신할 수 있는 말. 원래 낱말은 들어 있지 않다. */
  alternatives: string[];
}

export interface QueryPlan {
  terms: ExpandedTerm[];
  /** 띄어쓰기를 없앤 전체 검색어. 낱말이 하나뿐이면 null */
  joined: string | null;
  /** 질의에서 읽어 낸 학년(군). 가산점 조건으로만 쓴다. */
  gradeGroups: ReadonlySet<string>;
  schoolLevels: ReadonlySet<string>;
}

/** 조사·어미를 뗀 줄기. 뗄 것이 없거나 줄기가 한 글자면 null. */
export function stemOf(term: string): string | null {
  if (term.length < 3) return null;
  for (const ending of ENDINGS) {
    if (term.length - ending.length >= 2 && term.endsWith(ending)) return term.slice(0, term.length - ending.length);
  }
  return null;
}

/** 학년 표시 하나를 읽는다. 학년 표시가 아니면 null. */
function readGrade(term: string): { level: string; gradeGroup: string } | null {
  const elementary = /^(?:초등?학?교?)?([1-6])학년$/.exec(term) ?? /^초등?([1-6])$/.exec(term);
  if (elementary) return { level: 'elementary', gradeGroup: GRADE_GROUP_OF_ELEMENTARY[elementary[1]!]! };
  if (/^중(?:학교|등)?[1-3](?:학년)?$/.test(term)) return { level: 'middle', gradeGroup: '중학교 1~3학년' };
  const high = /^고(?:등학교|등)?([1-3])(?:학년)?$/.exec(term);
  if (high) return { level: 'high', gradeGroup: high[1] === '1' ? '고등학교 공통 과목' : '고등학교 선택 과목' };
  return null;
}

function alternativesFor(term: string): string[] {
  const stem = stemOf(term);
  const found = new Set<string>();
  if (stem) found.add(stem);
  for (const key of stem ? [term, stem] : [term]) for (const synonym of SYNONYMS[key] ?? []) found.add(synonym);
  found.delete(term);
  return [...found].slice(0, MAX_ALTERNATIVES_PER_TERM);
}

/** 검색어를 확장 계획으로 바꾼다. 확장할 것이 없으면 낱말은 그대로, 대신할 말은 비어 있다. */
export function planQuery(query: string): QueryPlan {
  const all = splitTerms(query);
  const gradeGroups = new Set<string>();
  const schoolLevels = new Set<string>();
  const kept: string[] = [];
  for (const term of all) {
    const grade = readGrade(term);
    const level = SCHOOL_LEVEL_WORDS[term];
    if (grade) { gradeGroups.add(grade.gradeGroup); schoolLevels.add(grade.level); } else if (level) schoolLevels.add(level);
    else kept.push(term);
  }
  const meaningful = kept.filter((term) => !FILLER_TERMS.has(term));
  const base = meaningful.length > 0 ? meaningful : kept.length > 0 ? kept : all;
  const usesBase = base !== all;
  const terms = base.map((text): ExpandedTerm => ({ text, alternatives: alternativesFor(text) }));
  // 낱말을 하나도 남기지 못하면(학년 표시만 쓴 경우 등) 학년 가산점은 쓰지 않고 원래 낱말로 찾는다.
  return {
    terms,
    joined: terms.length > 1 ? squash(base.join('')) : null,
    gradeGroups: usesBase ? gradeGroups : new Set(),
    schoolLevels: usesBase ? schoolLevels : new Set(),
  };
}

/** 한 번에 찾을 말(낱말 + 대신할 말 + 붙인 말)의 수가 상한을 넘지 않게 대신할 말을 줄인다. */
export function limitLookups(plan: QueryPlan): QueryPlan {
  let budget = MAX_EXPANDED_LOOKUPS - plan.terms.length - (plan.joined ? 1 : 0);
  const terms = plan.terms.map((term) => {
    const alternatives = term.alternatives.slice(0, Math.max(budget, 0));
    budget -= alternatives.length;
    return { text: term.text, alternatives };
  });
  return { ...plan, terms };
}
