/**
 * 성취수준 근거 찾기 (find_level_evidence 의 엔진). 학생 활동 기록·관찰 메모에서 성취기준의 성취수준(A~E) 문장과
 * 맞는 표현을 찾아 근거 문장과 함께 보인다. 등급을 정하지 않는다. 규칙만 쓴다 (LLM·난수·시간 없음).
 *
 * 성취수준 문장은 대개 같은 뼈대에 꾸밈말·끝 동사만 다르다. 그래서 수준마다 "바로 아래 수준에 없는 낱말·동사"(distinctive)를 뽑아
 * 기록에 그 표현이 있는지 본다. 가장 낮은 수준은 자기 낱말 전체가 distinctive 다.
 * 바로 아래 수준과 가를 표현이 없으면(위 수준이 아래 수준 낱말을 다 품고 꾸밈말만 다른 경우) 바로 위 수준과의 차이로,
 * 그것도 없으면 자기 표현 전체로 되돌아가 계산하고 distinctiveFrom 에 밝힌다.
 */
import { extractKeywords } from './alignment-keywords.js';
import { findVerbs } from './alignment-verbs.js';
import type { Curriculum } from './curriculum.js';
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
  /** matched / distinctive (0~1, 소수 둘째 자리) */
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
const NO_LEVELS_NOTICE = `이 성취기준은 성취수준 데이터가 없습니다(고등학교 공통·선택과목만 있음). ${NOTICE}`;
const MAX_EVIDENCE_SENTENCES = 3;
const MAX_SENTENCE_CHARS = 200;
const MIN_SCORE = 0.34;
/** 가장 높은 점수의 이 비율 이상이면 두 번째 후보로 함께 보인다. */
const SECOND_CANDIDATE_RATIO = 0.6;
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
    throw new CurriculumInputError(`성취기준 '${input.code}'을(를) 찾지 못했습니다.${similar.length > 0 ? ` 비슷한 코드: ${similar.join(', ')}` : ''}`);
  }
  if (input.subject !== undefined) {
    const wanted = squash(input.subject);
    const bySubject = found.filter((item) => squash(item.subject).includes(wanted) || item.subjectId === input.subject);
    if (bySubject.length > 0) return bySubject.find((item) => curriculum.standardLevelsFor(item)) ?? bySubject[0]!;
  }
  return found.find((item) => curriculum.standardLevelsFor(item)) ?? found[0]!;
}

/** 수준 문장의 핵심 낱말과 표에 있는 동사. */
function expressionsOf(statement: string): string[] {
  return [...new Set([...extractKeywords(statement), ...findVerbs(statement).map((item) => item.verb)])];
}

interface Distinctive { words: string[]; from: DistinctiveSource; own: string[] }

/**
 * 수준마다 바로 아래(다음) 수준에 없는 표현. 가장 낮은 수준은 자기 표현 전체.
 * 아래 수준과 가를 표현이 없으면 바로 위 수준에 없는 표현, 그것도 없으면 자기 표현 전체로 되돌아간다
 * (예전에는 빈 채로 두어 그 수준 문장을 그대로 적은 기록도 0점이었다).
 */
function distinctiveByLevel(statements: readonly string[]): Distinctive[] {
  const all = statements.map(expressionsOf);
  return all.map((own, index) => {
    const below = all[index + 1];
    if (below === undefined) return { words: own, from: 'own', own };
    const notBelow = own.filter((word) => !hasWord(below, word));
    if (notBelow.length > 0) return { words: notBelow, from: 'below', own };
    const above = all[index - 1];
    const notAbove = above === undefined ? [] : own.filter((word) => !hasWord(above, word));
    if (notAbove.length > 0) return { words: notAbove, from: 'above', own };
    return { words: own, from: 'own', own };
  });
}

function splitSentences(evidence: string): string[] {
  return evidence.split(/[.!?。\n]+/).map((sentence) => sentence.trim()).filter((sentence) => sentence !== '');
}

interface EvidenceView { present: string[]; pairs: Map<string, number>; sentences: Array<{ text: string; words: string[] }> }

function viewOf(evidence: string): EvidenceView {
  return {
    present: [...extractKeywords(evidence), ...findVerbs(evidence).map((item) => item.verb)],
    pairs: pairsOf(evidence),
    sentences: splitSentences(evidence).map((text) => ({ text, words: [...extractKeywords(text), ...findVerbs(text).map((item) => item.verb)] })),
  };
}

interface RankedLevel extends LevelEvidence { coverage: number; closeness: number; order: number }

function matchLevel(level: { level: AchievementLevelName; statement: string }, found: Distinctive, view: EvidenceView, order: number): RankedLevel {
  const distinctive = found.words;
  const matched = distinctive.filter((word) => hasWord(view.present, word));
  const evidence = view.sentences
    .filter((sentence) => matched.some((word) => hasWord(sentence.words, word)))
    .slice(0, MAX_EVIDENCE_SENTENCES)
    .map((sentence) => sentence.text.slice(0, MAX_SENTENCE_CHARS));
  const score = distinctive.length === 0 ? 0 : roundScore(matched.length / distinctive.length);
  // 동점을 가를 때 쓰는 값: 수준 문장 표현 가운데 기록에 있는 비율과 기록 표현 가운데 수준 문장에 있는 비율의 평균.
  // 위 수준 문장은 아래 수준 표현을 대개 품으므로 한쪽 비율만으로는 위아래를 가르지 못한다.
  const ofLevel = found.own.length === 0 ? 0 : found.own.filter((word) => hasWord(view.present, word)).length / found.own.length;
  const ofRecord = view.present.length === 0 ? 0 : view.present.filter((word) => hasWord(found.own, word)).length / view.present.length;
  const coverage = (ofLevel + ofRecord) / 2;
  const closeness = dice(view.pairs, pairsOf(level.statement));
  return { level: level.level, statement: level.statement, distinctive, distinctiveFrom: found.from, matched, evidence, score, coverage, closeness, order };
}

const emptyLevel = (level: { level: AchievementLevelName; statement: string }, found: Distinctive, order: number): RankedLevel => ({
  level: level.level, statement: level.statement, distinctive: found.words, distinctiveFrom: found.from, matched: [], evidence: [], score: 0, coverage: 0, closeness: 0, order,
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
 * 점수가 가장 높은 수준과, 비슷하게 가까우면 그다음 수준. 점수가 같으면 수준 문장과 기록의 표현이 더 많이 겹치는 쪽,
 * 그다음 글자가 더 비슷한 쪽, 그것도 같으면 더 높은 수준(위 수준 문장이 아래 수준 표현을 품고 있다)이 앞선다. 동점인 수준은 숨기지 않고 두 번째로 보인다.
 */
function closestOf(levels: readonly RankedLevel[]): AchievementLevelName[] {
  const ranked = levels.filter((item) => item.score > 0).sort((x, y) => y.score - x.score || y.coverage - x.coverage || y.closeness - x.closeness || x.order - y.order);
  const best = ranked[0];
  if (best === undefined || best.score < MIN_SCORE) return [];
  // 수준을 가르는 표현이 모두 맞으면(1) 아래 수준은 후보로 삼지 않는다 (아래 수준의 표현은 위 수준 기록에도 늘 들어 있다).
  // 다만 같은 1점인 위 수준은 함께 보인다.
  const second = best.score >= 1
    ? ranked.find((item) => item !== best && item.score >= best.score && item.order < best.order)
    : ranked.find((item) => item !== best && item.score <= best.score && item.score >= best.score * SECOND_CANDIDATE_RATIO);
  return [best, ...(second ? [second] : [])].slice(0, MAX_CLOSEST).map((item) => item.level);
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
  const levels: LevelEvidence[] = ranked.map(({ coverage: _coverage, closeness: _closeness, order: _order, ...level }) => level);
  return {
    ...base, status: 'found', levels, closest, insufficient: closest.length === 0, notice: NOTICE,
    levelsSource: { source: levelData.source, reviewed: levelData.reviewed },
  };
}
