/**
 * 성취수준 근거 찾기 (find_level_evidence 의 엔진). 학생 활동 기록·관찰 메모에서 성취기준의 성취수준(A~E) 문장과
 * 맞는 표현을 찾아 근거 문장과 함께 보인다. 등급을 정하지 않는다. 규칙만 쓴다 (LLM·난수·시간 없음).
 *
 * 성취수준 문장은 대개 같은 뼈대에 꾸밈말·끝 동사만 다르다. 그래서 수준마다 "바로 아래 수준에 없는 낱말·동사"(distinctive)를 뽑아
 * 기록에 그 표현이 있는지 본다. 가장 낮은 수준은 자기 낱말 전체가 distinctive 다.
 * 바로 아래 수준과 가를 표현이 없으면(위 수준이 아래 수준 낱말을 다 품고 꾸밈말만 다른 경우) 바로 위 수준과의 차이로,
 * 그것도 없으면 자기 표현 전체로 되돌아가 계산하고 distinctiveFrom 에 밝힌다.
 * 점수(score)는 표현 수가 적은 수준이 쉽게 만점이 되지 않게 신뢰 가중을 둔다. 부정 서술 문장(어려워함·못함 등)은 근거에서 빼고 notice 로 알린다.
 */
import { extractKeywords } from './alignment-keywords.js';
import { findVerbs } from './alignment-verbs.js';
import type { Curriculum } from './curriculum.js';
import { looksLikeOtherEditionCode } from './document-check.js';
import { CurriculumInputError } from './errors.js';
import { squash } from './text.js';
import type { AchievementLevelName, AchievementLevelSource, Standard } from './types.js';

export const MAX_EVIDENCE_CHARS = 5_000;

/** distinctive 를 무엇과 견주어 뽑았나: 바로 아래 수준, (아래와 가를 표현이 없어) 바로 위 수준, 자기 표현 전체 */
export type DistinctiveSource = 'below' | 'above' | 'own';

export interface LevelEvidence {
  level: AchievementLevelName;
  statement: string;
  /** 바로 아래 수준에 없는 낱말·동사 (없으면 distinctiveFrom 참고) */
  distinctive: string[];
  distinctiveFrom: DistinctiveSource;
  /** distinctive 가운데 기록에서 찾은 것 */
  matched: string[];
  /** matched 가 나오는 기록 속 문장 (최대 3개) */
  evidence: string[];
  /**
   * matched / max(distinctive 수, MIN_CONFIDENT_EXPRESSIONS) (0~1, 소수 둘째 자리). 가르는 표현이 1~2개뿐인 수준은
   * 하나만 맞아도 만점이 되어 표현이 많은 위 수준을 누르므로, 표현 수가 적으면 만점에 닿지 않게 신뢰 가중을 둔다.
   */
  score: number;
}

export interface LevelEvidenceResult {
  code: string;
  subject: string;
  status: 'found' | 'no_levels';
  levels: LevelEvidence[];
  closest: AchievementLevelName[];
  insufficient: boolean;
  notice: string;
  /** status 가 found 일 때 성취수준 원 자료와 사람 검토 여부 (답에 출처를 붙이는 데 쓴다) */
  levelsSource?: { source: AchievementLevelSource; reviewed: boolean };
}

export interface LevelEvidenceInput { code: string; evidence: string; subject?: string }

const NOTICE = '기록과 성취수준 문장의 표현을 규칙으로 맞춰 본 근거입니다. 성취수준 판정은 교사가 합니다.';
const NO_LEVELS_NOTICE = `이 성취기준은 성취수준 데이터가 없습니다(2022 개정 초·중·고 모든 과목에 있으나, 원 자료에 수준 진술이 없는 성취기준 몇 개는 없음). ${NOTICE}`;
const MAX_EVIDENCE_SENTENCES = 3;
const MAX_SENTENCE_CHARS = 200;
const NEGATIVE_NOTICE = '부정 서술은 수준 판단 근거로 쓰기 어렵습니다. 어려워함·못함·부족함·미흡 같은 말이 든 문장은 근거에서 뺐습니다.';
/** 부정 서술 (못한 것·모자란 것을 적은 말). 이런 문장의 낱말은 수준 근거로 세지 않는다. "자원 부족 문제"처럼 주제어로 쓴 '부족'은 걸리지 않게 끝맺음 꼴만 본다. */
const NEGATIVE = /어려워|어려움을\s?겪|못\s?(?:함|하|했|한)|부족(?:함|하|했|한)|미흡|서툴|서투르|서툰|헤매/;
/** 가르는 표현 수가 이보다 적으면 다 맞아도 만점이 아니다 (점수 = 맞은 수 / max(표현 수, 이 값)). */
const MIN_CONFIDENT_EXPRESSIONS = 3;
/** 그 수준 문장에만 있는 표현이 기록에 하나 있을 때 점수에 더하는 값 (표현 셋 가운데 하나만큼) */
const UNIQUE_BONUS = 0.34;
/** 가장 높은 후보의 (가중 전) 맞은 비율이 이보다 낮으면 근거 부족 */
const MIN_SCORE = 0.34;
/** 가장 높은 점수의 이 비율 이상이면 두 번째 후보로 함께 보인다. */
const SECOND_CANDIDATE_RATIO = 0.6;
/** 맨 위 후보가 만점인 아래 수준일 때, 가르는 표현이 이 비율 이상 맞은 위 수준을 두 번째로 보인다. */
const UPPER_SECOND_RATIO = 0.5;
const MAX_CLOSEST = 2;

const roundScore = (value: number): number => Math.round(value * 100) / 100;

/** 낱말 어간이 같거나, 한쪽이 다른 쪽의 앞부분(두 글자 이상)이면 같은 낱말로 본다. */
function sameWord(a: string, b: string): boolean {
  if (a === b) return true;
  const [short, long] = a.length <= b.length ? [a, b] : [b, a];
  return short.length >= 2 && long.startsWith(short);
}

const hasWord = (words: readonly string[], target: string): boolean => words.some((word) => sameWord(word, target));

function findStandard(curriculum: Curriculum, input: LevelEvidenceInput): Standard {
  const found = curriculum.getStandard(input.code);
  if (found.length === 0) {
    const similar = curriculum.suggestCodes(input.code, 3);
    const other = looksLikeOtherEditionCode(curriculum, input.code) ? ' 2015 개정 등 다른 개정판의 코드일 수 있습니다 (이 데이터는 2022 개정만 담고 있습니다).' : '';
    throw new CurriculumInputError(
      `성취기준 '${input.code}'을(를) 찾지 못했습니다.${similar.length > 0 ? ` 비슷한 코드: ${similar.join(', ')}.` : ''}${other} 이 데이터는 2022 개정 교육과정(초·중·고, 직업계 전문 교과 제외)만 담고 있습니다. 코드를 모르면 search_curriculum 으로 낱말을 찾아 코드를 확인하세요. 없는 성취기준을 지어내지 마세요.`,
    );
  }
  const names = found.map((item) => `'${item.subject}'`).join(', ');
  if (input.subject !== undefined) {
    const wanted = squash(input.subject);
    const bySubject = found.filter((item) => squash(item.subject).includes(wanted) || curriculum.isSubjectOf(item, input.subject!));
    if (bySubject.length === 0) {
      throw new CurriculumInputError(`성취기준 '${input.code}' 은(는) ${names} 과목의 코드라 subject '${input.subject}' 과(와) 맞지 않습니다. subject 를 고치거나 빼 주세요.`);
    }
    if (bySubject.length > 1) {
      throw new CurriculumInputError(`subject '${input.subject}' 로는 과목이 하나로 정해지지 않습니다 (${bySubject.map((item) => `'${item.subject}'`).join(', ')}). 과목 이름을 더 정확히 써 주세요.`);
    }
    return bySubject[0]!;
  }
  if (found.length > 1) {
    throw new CurriculumInputError(`성취기준 '${input.code}' 은(는) 과목 여러 개에 쓰입니다 (${names}). subject 에 과목 이름을 주거나 code 에 '코드|과목' 꼴로 써 주세요.`);
  }
  return found[0]!;
}

/** 수준 문장의 핵심 낱말과 표에 있는 동사. */
function expressionsOf(statement: string): string[] {
  return [...new Set([...extractKeywords(statement), ...findVerbs(statement).map((item) => item.verb)])];
}

interface Distinctive { words: string[]; from: DistinctiveSource; own: string[]; unique: string[] }

/**
 * 수준마다 바로 아래(다음) 수준에 없는 표현. 가장 낮은 수준은 자기 표현 전체.
 * 아래 수준과 가를 표현이 없으면 바로 위 수준에 없는 표현, 그것도 없으면 자기 표현 전체로 되돌아간다
 * (예전에는 빈 채로 두어 그 수준 문장을 그대로 적은 기록도 0점이었다).
 */
function distinctiveByLevel(statements: readonly string[]): Distinctive[] {
  const all = statements.map(expressionsOf);
  return all.map((own, index): Distinctive => {
    const unique = own.filter((word) => all.every((other, at) => at === index || !hasWord(other, word)));
    const below = all[index + 1];
    if (below === undefined) return { words: own, from: 'own', own, unique };
    const notBelow = own.filter((word) => !hasWord(below, word));
    if (notBelow.length > 0) return { words: notBelow, from: 'below', own, unique };
    const above = all[index - 1];
    const notAbove = above === undefined ? [] : own.filter((word) => !hasWord(above, word));
    if (notAbove.length > 0) return { words: notAbove, from: 'above', own, unique };
    return { words: own, from: 'own', own, unique };
  });
}

function splitSentences(evidence: string): string[] {
  return evidence.split(/[.!?。\n]+/).map((sentence) => sentence.trim()).filter((sentence) => sentence !== '');
}

interface EvidenceView {
  present: string[];
  pairs: Map<string, number>;
  sentences: Array<{ text: string; words: string[] }>;
  /** 부정 서술 문장이 있었는지 (그 문장은 present·sentences 에서 뺀다) */
  negative: boolean;
}

const wordsOf = (text: string): string[] => [...extractKeywords(text), ...findVerbs(text).map((item) => item.verb)];

/** 기록의 낱말·문장. 부정 서술 문장은 근거에서 뺀다 (못한 것을 적은 문장이 그 수준의 표현으로 점수를 올리지 않게). */
function viewOf(evidence: string): EvidenceView {
  const all = splitSentences(evidence);
  const kept = all.filter((text) => !NEGATIVE.test(text));
  const sentences = kept.map((text) => ({ text, words: wordsOf(text) }));
  return {
    present: sentences.flatMap((sentence) => sentence.words),
    pairs: pairsOf(kept.join(' ')),
    sentences,
    negative: kept.length < all.length,
  };
}

interface RankedLevel extends LevelEvidence { ratio: number; uniqueMatched: number; coverage: number; closeness: number; order: number }

function matchLevel(level: { level: AchievementLevelName; statement: string }, found: Distinctive, view: EvidenceView, order: number): RankedLevel {
  const distinctive = found.words;
  const matched = distinctive.filter((word) => hasWord(view.present, word));
  const evidence = view.sentences
    .filter((sentence) => matched.some((word) => hasWord(sentence.words, word)))
    .slice(0, MAX_EVIDENCE_SENTENCES)
    .map((sentence) => sentence.text.slice(0, MAX_SENTENCE_CHARS));
  const ratio = distinctive.length === 0 ? 0 : matched.length / distinctive.length;
  const uniqueMatched = found.unique.filter((word) => hasWord(view.present, word)).length;
  // 신뢰 가중: 가르는 표현이 MIN_CONFIDENT_EXPRESSIONS 개보다 적으면 다 맞아도 만점이 아니다.
  // 그 수준 문장에만 있는 표현(다른 어느 수준에도 없는 말)이 맞으면 하나마다 UNIQUE_BONUS 를 더한다.
  const score = distinctive.length === 0 ? 0
    : roundScore(Math.min(1, matched.length / Math.max(distinctive.length, MIN_CONFIDENT_EXPRESSIONS) + UNIQUE_BONUS * uniqueMatched));
  // 동점을 가를 때 쓰는 값: 수준 문장 표현 가운데 기록에 있는 비율과 기록 표현 가운데 수준 문장에 있는 비율의 평균.
  // 위 수준 문장은 아래 수준 표현을 대개 품으므로 한쪽 비율만으로는 위아래를 가르지 못한다.
  const ofLevel = found.own.length === 0 ? 0 : found.own.filter((word) => hasWord(view.present, word)).length / found.own.length;
  const ofRecord = view.present.length === 0 ? 0 : view.present.filter((word) => hasWord(found.own, word)).length / view.present.length;
  const coverage = (ofLevel + ofRecord) / 2;
  const closeness = dice(view.pairs, pairsOf(level.statement));
  return { level: level.level, statement: level.statement, distinctive, distinctiveFrom: found.from, matched, evidence, score, ratio, uniqueMatched, coverage, closeness, order };
}

const emptyLevel = (level: { level: AchievementLevelName; statement: string }, found: Distinctive, order: number): RankedLevel => ({
  level: level.level, statement: level.statement, distinctive: found.words, distinctiveFrom: found.from, matched: [], evidence: [], score: 0, ratio: 0, uniqueMatched: 0, coverage: 0, closeness: 0, order,
});

/** 띄어쓰기를 뺀 글의 글자 2-gram 개수. */
function pairsOf(text: string): Map<string, number> {
  const squashed = squash(text);
  const pairs = new Map<string, number>();
  for (let at = 0; at + 1 < squashed.length; at += 1) {
    const pair = squashed.slice(at, at + 2);
    pairs.set(pair, (pairs.get(pair) ?? 0) + 1);
  }
  return pairs;
}

/** 글자 2-gram Dice 계수 (0~1). 핵심 낱말이 같아 점수가 같은 두 수준을 마지막으로 가를 때 쓴다 (예: "관련되어 있음"과 "현상임"). */
function dice(left: Map<string, number>, right: Map<string, number>): number {
  let total = 0;
  let shared = 0;
  for (const count of left.values()) total += count;
  for (const [pair, count] of right) {
    total += count;
    shared += Math.min(count, left.get(pair) ?? 0);
  }
  return total === 0 ? 0 : (2 * shared) / total;
}

/**
 * 맞은 비율(ratio)이 가장 높은 수준과, 비슷하게 가까우면 그다음 수준. 비율이 같으면 수준 문장과 기록의 표현이 더 많이 겹치는 쪽,
 * 그다음 글자가 더 비슷한 쪽, 그것도 같으면 더 높은 수준(위 수준 문장이 아래 수준 표현을 품고 있다)이 앞선다. 동점인 수준은 숨기지 않고 두 번째로 보인다.
 *
 * 순위를 가중 점수(score)로 매기지 않는 까닭: 위 수준 기록은 아래 수준의 가르는 표현도 다 맞히므로, 표현 수로 가중하면
 * 표현이 많은 아래 수준이 앞서 수준 문장을 그대로 넣은 기록의 적중률이 99.9% 에서 61~88% 로 떨어졌다.
 * 대신 표현이 적은 아래 수준이 만점으로 위 수준을 누르는 경우는 promoted 로 고친다.
 */
function closestOf(levels: readonly RankedLevel[]): AchievementLevelName[] {
  const ranked = levels.filter((item) => item.ratio > 0).sort((x, y) => y.ratio - x.ratio || y.coverage - x.coverage || y.closeness - x.closeness || x.order - y.order);
  const best = ranked[0];
  if (best === undefined || best.ratio < MIN_SCORE) return [];
  const promoted = promotedAbove(ranked, best);
  if (promoted !== undefined) return [promoted.level, best.level];
  // 수준을 가르는 표현이 모두 맞으면 아래 수준은 후보로 삼지 않는다 (아래 수준의 표현은 위 수준 기록에도 늘 들어 있다).
  // 다만 같은 비율이거나 가르는 표현의 절반 이상이 맞은 위 수준은 함께 보인다 (표현이 적은 아래 수준은 쉽게 만점이 된다).
  const second = best.ratio >= 1
    ? ranked.find((item) => item !== best && item.order < best.order && (item.ratio >= best.ratio || item.ratio >= UPPER_SECOND_RATIO))
    : ranked.find((item) => item !== best && item.ratio <= best.ratio && item.ratio >= best.ratio * SECOND_CANDIDATE_RATIO);
  return [best, ...(second ? [second] : [])].slice(0, MAX_CLOSEST).map((item) => item.level);
}

/**
 * 맨 위 후보보다 높은 수준 가운데, 그 수준 문장에만 있는 표현(다른 어느 수준 문장에도 없는 말)이 기록에 있고
 * 가중 점수(score)가 맨 위 후보 이상인 가장 높은 수준. 예: "계산 절차를 체계적으로 정리함"의 '체계'는 A 에만 있다.
 * 수준 문장을 그대로 넣은 기록에는 다른 수준만의 표현이 없으므로 그 적중률을 건드리지 않는다.
 */
function promotedAbove(ranked: readonly RankedLevel[], best: RankedLevel): RankedLevel | undefined {
  return ranked
    .filter((item) => item.order < best.order && item.uniqueMatched > 0 && item.ratio >= MIN_SCORE && item.score >= best.score)
    .sort((x, y) => x.order - y.order)[0];
}

/** 학생 기록에서 성취기준 하나의 성취수준(A~E) 문장과 맞는 표현을 찾아 근거로 보인다. */
export function findLevelEvidence(curriculum: Curriculum, input: LevelEvidenceInput): LevelEvidenceResult {
  if (input.evidence.length > MAX_EVIDENCE_CHARS) {
    throw new CurriculumInputError(`기록이 너무 깁니다 (${input.evidence.length.toLocaleString('ko-KR')}자, 최대 ${MAX_EVIDENCE_CHARS.toLocaleString('ko-KR')}자). 근거가 될 부분만 줄여서 다시 불러 주세요.`);
  }
  if (input.evidence.trim() === '') throw new CurriculumInputError('기록이 비어 있습니다. 학생 활동 기록이나 관찰 메모를 넣어 주세요.');
  const standard = findStandard(curriculum, input);
  const levelData = curriculum.standardLevelsFor(standard);
  const base = { code: standard.code, subject: standard.subject };
  if (!levelData) return { ...base, status: 'no_levels', levels: [], closest: [], insufficient: false, notice: NO_LEVELS_NOTICE };
  const view = viewOf(input.evidence);
  // 성취기준 문장이나 성취수준 문장의 핵심 낱말(동사 빼고)이 하나라도 기록에 있어야 관련 기록으로 본다.
  // 수준 문장만의 낱말도 넣는 것은 "자연선택 과정을 설명함"처럼 성취기준 문장에 없는 말로 수준을 적은 기록을 놓치지 않으려는 것.
  const topicWords = [standard.statement, ...levelData.levels.map((item) => item.statement)].flatMap((statement) => extractKeywords(statement));
  const related = topicWords.some((word) => hasWord(view.present, word));
  const distinctive = distinctiveByLevel(levelData.levels.map((item) => item.statement));
  const ranked = levelData.levels.map((item, index) => (
    related ? matchLevel(item, distinctive[index]!, view, index) : emptyLevel(item, distinctive[index]!, index)
  ));
  const closest = closestOf(ranked);
  const levels: LevelEvidence[] = ranked.map(({ ratio: _ratio, uniqueMatched: _unique, coverage: _coverage, closeness: _closeness, order: _order, ...level }) => level);
  return {
    ...base, status: 'found', levels, closest, insufficient: closest.length === 0,
    notice: view.negative ? `${NEGATIVE_NOTICE} ${NOTICE}` : NOTICE,
    levelsSource: { source: levelData.source, reviewed: levelData.reviewed },
  };
}
