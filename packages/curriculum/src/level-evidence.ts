/**
 * 성취수준 근거 찾기 (find_level_evidence 의 엔진). 학생 활동 기록·관찰 메모에서 성취기준의 성취수준(A~E) 문장과
 * 맞는 표현을 찾아 근거 문장과 함께 보인다. 등급을 정하지 않는다. 규칙만 쓴다 (LLM·난수·시간 없음).
 *
 * 성취수준 문장은 대개 같은 뼈대에 꾸밈말·끝 동사만 다르다. 그래서 수준마다 "바로 아래 수준에 없는 낱말·동사"(distinctive)를 뽑아
 * 기록에 그 표현이 있는지 본다. 가장 낮은 수준은 자기 낱말 전체가 distinctive 다.
 */
import { extractKeywords } from './alignment-keywords.js';
import { findVerbs } from './alignment-verbs.js';
import type { Curriculum } from './curriculum.js';
import { CurriculumInputError } from './errors.js';
import { squash } from './text.js';
import type { AchievementLevelName, AchievementLevelSource, Standard } from './types.js';

export const MAX_EVIDENCE_CHARS = 5_000;

export interface LevelEvidence {
  level: AchievementLevelName;
  statement: string;
  /** 바로 아래 수준에 없는 낱말·동사 */
  distinctive: string[];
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

/** 수준마다 바로 아래(다음) 수준에 없는 표현. 가장 낮은 수준은 자기 표현 전체. */
function distinctiveByLevel(statements: readonly string[]): string[][] {
  const all = statements.map(expressionsOf);
  return all.map((own, index) => {
    const below = all[index + 1];
    return below === undefined ? own : own.filter((word) => !hasWord(below, word));
  });
}

function splitSentences(evidence: string): string[] {
  return evidence.split(/[.!?。\n]+/).map((sentence) => sentence.trim()).filter((sentence) => sentence !== '');
}

interface EvidenceView { keywords: string[]; verbs: string[]; sentences: Array<{ text: string; words: string[] }> }

function viewOf(evidence: string): EvidenceView {
  return {
    keywords: extractKeywords(evidence),
    verbs: findVerbs(evidence).map((item) => item.verb),
    sentences: splitSentences(evidence).map((text) => ({ text, words: [...extractKeywords(text), ...findVerbs(text).map((item) => item.verb)] })),
  };
}

function matchLevel(level: { level: AchievementLevelName; statement: string }, distinctive: string[], view: EvidenceView): LevelEvidence {
  const present = [...view.keywords, ...view.verbs];
  const matched = distinctive.filter((word) => hasWord(present, word));
  const evidence = view.sentences
    .filter((sentence) => matched.some((word) => hasWord(sentence.words, word)))
    .slice(0, MAX_EVIDENCE_SENTENCES)
    .map((sentence) => sentence.text.slice(0, MAX_SENTENCE_CHARS));
  const score = distinctive.length === 0 ? 0 : roundScore(matched.length / distinctive.length);
  return { level: level.level, statement: level.statement, distinctive, matched, evidence, score };
}

/** 점수가 가장 높은 수준(동점이면 더 높은 수준: 위 수준 문장이 아래 수준 표현을 품고 있다)과, 비슷하게 가까우면 그다음 수준. */
function closestOf(levels: readonly LevelEvidence[]): AchievementLevelName[] {
  const ranked = levels.filter((item) => item.score > 0).sort((x, y) => y.score - x.score);
  const best = ranked[0];
  if (best === undefined || best.score < MIN_SCORE) return [];
  // 수준을 가르는 표현이 모두 맞으면(1) 그 수준만 보인다. 아래 수준의 표현은 위 수준 기록에도 늘 들어 있어 후보로 삼지 않는다.
  const second = best.score >= 1 ? undefined : ranked.find((item) => item.score < best.score && item.score >= best.score * SECOND_CANDIDATE_RATIO);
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
  const standardWords = extractKeywords(standard.statement);
  const related = standardWords.some((word) => hasWord([...view.keywords, ...view.verbs], word));
  const distinctive = distinctiveByLevel(levelData.levels.map((item) => item.statement));
  const levels = levelData.levels.map((item, index) => (
    related ? matchLevel(item, distinctive[index]!, view) : { level: item.level, statement: item.statement, distinctive: distinctive[index]!, matched: [], evidence: [], score: 0 }
  ));
  const closest = closestOf(levels);
  return {
    ...base, status: 'found', levels, closest, insufficient: closest.length === 0, notice: NOTICE,
    levelsSource: { source: levelData.source, reviewed: levelData.reviewed },
  };
}
