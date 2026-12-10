/**
 * 교사 문서 점검 (check_document 의 엔진). 평가계획서·지도안·세특 초안 등에 적힌 성취기준 코드와 문장을
 * 2022 개정 교육과정 데이터에 견주어 없는 코드, 원문과 다른 문장, 과목·학교급 섞임, 겹침, 빠진 성취기준을 줄 번호와 함께 알린다.
 * 규칙만 쓴다 (LLM·난수·시간 없음). 같은 입력은 늘 같은 결과.
 */
import { CODE_PATTERN, OPEN_BRACKETS } from './alignment.js';
import type { Curriculum } from './curriculum.js';
import { CurriculumInputError } from './errors.js';
import { diffWords, type WordDiff } from './text-diff.js';
import { normalizeCode, normalizeText, squash } from './text.js';
import type { Standard } from './types.js';

export { diffWords } from './text-diff.js';
export type { WordDiff } from './text-diff.js';

export const MAX_DOCUMENT_TEXT_CHARS = 60_000;

export type DocumentFindingKind = 'unknown_code' | 'statement_changed' | 'statement_mismatch' | 'subject_mismatch' | 'school_level_mismatch' | 'duplicate_code';

export interface DocumentFinding {
  kind: DocumentFindingKind;
  severity: 'error' | 'warn' | 'info';
  line: number | null;
  code: string | null;
  message: string;
  official?: string;
  written?: string;
  diff?: WordDiff[];
  suggestions?: string[];
  lines?: number[];
}

export interface DocumentCheckInput { text: string; subject?: string; schoolLevel?: string; coverage?: boolean }

export interface DocumentCheckResult {
  summary: { lines: number; codesFound: number; uniqueCodes: number; errors: number; warnings: number; infos: number };
  findings: DocumentFinding[];
  coverage?: { subjectId: string; total: number; covered: number; missingByArea: Array<{ area: string; codes: string[] }> };
  notice: string;
}

const NOTICE = '규칙으로 찾은 점검 결과입니다. 표시된 곳이 반드시 틀린 것은 아니며, 고칠지는 교사가 정합니다.';
/** 코드 뒤 같은 줄 글이 이보다 짧으면 문장이 다음 줄에 있다고 본다. */
const MIN_SAME_LINE_CHARS = 6;
const CHANGED_SIMILARITY = 0.6;
const MISMATCH_SIMILARITY = 0.3;
const MISMATCH_MIN_CHARS = 15;
const MAX_WRITTEN_CHARS = 400;
const MAX_SUGGESTIONS = 3;
const COVERAGE_NEEDS_SUBJECT = 'coverage 에는 과목 하나가 필요합니다. subject 에 과목 이름(예: 과학)을 주고, 초·중·고에 같은 이름이 있으면 school_level 도 주세요.';

interface CodeHit {
  line: number;
  start: number;
  end: number;
  code: string;
  key: string;
  standards: Standard[];
  written: string | null;
}

interface Scope { subjectIds: Set<string> | null; level: string | null }

const abbreviationOf = (key: string): string => /^\d{1,2}([가-힣]+(?:\([가-힣]+\))?)/.exec(key)?.[1] ?? '';
const prefixOf = (key: string): string => /^\d{1,2}[가-힣]+(?:\([가-힣]+\))?/.exec(key)?.[0] ?? '';

/** 견주기 쉽게 띄어쓰기·문장부호를 없앤 글. */
const comparable = (text: string): string => squash(text).replace(/[.,:;'"‘’“”()[\]]/g, '');

function bigrams(text: string): Map<string, number> {
  const counts = new Map<string, number>();
  for (let at = 0; at + 1 < text.length; at += 1) {
    const pair = text.slice(at, at + 2);
    counts.set(pair, (counts.get(pair) ?? 0) + 1);
  }
  return counts;
}

/** 글자 2-gram Dice 계수 (0~1). */
function similarity(a: string, b: string): number {
  if (a === b) return 1;
  const left = bigrams(a);
  const right = bigrams(b);
  const total = Math.max(a.length - 1, 0) + Math.max(b.length - 1, 0);
  if (total === 0) return 0;
  let shared = 0;
  for (const [pair, count] of left) shared += Math.min(count, right.get(pair) ?? 0);
  return (2 * shared) / total;
}

function editDistance(a: string, b: string): number {
  let previous = Array.from({ length: b.length + 1 }, (_, index) => index);
  for (let i = 1; i <= a.length; i += 1) {
    const row = [i];
    for (let j = 1; j <= b.length; j += 1) {
      row[j] = Math.min(previous[j]! + 1, row[j - 1]! + 1, previous[j - 1]! + (a[i - 1] === b[j - 1] ? 0 : 1));
    }
    previous = row;
  }
  return previous[b.length]!;
}

interface CodeCatalog { codes: string[]; abbreviations: Set<string> }
const catalogs = new WeakMap<Curriculum, CodeCatalog>();

/** 2022 의 모든 성취기준 코드와 과목 약칭 (처음 필요할 때 한 번 만든다). */
function catalogOf(curriculum: Curriculum): CodeCatalog {
  const cached = catalogs.get(curriculum);
  if (cached) return cached;
  const codes: string[] = [];
  for (const subject of curriculum.listSubjects()) {
    for (const area of curriculum.getSubject(subject.id)?.areas ?? []) for (const standard of area.standards) codes.push(standard.code);
  }
  const unique = [...new Set(codes)];
  const catalog = { codes: unique, abbreviations: new Set(unique.map((code) => abbreviationOf(normalizeCode(code)))) };
  catalogs.set(curriculum, catalog);
  return catalog;
}

/** 없는 코드와 비슷한 코드: 앞부분(학년·과목 약칭)이 같은 코드 중 편집 거리가 가까운 것. */
function suggestionsFor(curriculum: Curriculum, key: string): string[] {
  const prefix = prefixOf(key);
  const same = prefix === '' ? [] : catalogOf(curriculum).codes.filter((code) => prefixOf(normalizeCode(code)) === prefix);
  if (same.length === 0) return curriculum.suggestCodes(key, MAX_SUGGESTIONS);
  return same
    .map((code, order) => ({ code, order, distance: editDistance(key, normalizeCode(code)) }))
    .sort((x, y) => x.distance - y.distance || x.order - y.order)
    .slice(0, MAX_SUGGESTIONS)
    .map((item) => item.code);
}

function resolveScope(curriculum: Curriculum, input: DocumentCheckInput): Scope {
  const level = input.schoolLevel === undefined ? null : curriculum.resolveSchoolLevel(input.schoolLevel) ?? null;
  if (input.schoolLevel !== undefined && level === null) {
    throw new CurriculumInputError(`학교급 '${input.schoolLevel}'을(를) 알 수 없습니다. ${curriculum.framework.schoolLevels.map((item) => item.label).join(', ')} 중에서 골라 주세요.`);
  }
  if (input.subject === undefined) return { subjectIds: null, level };
  const found = curriculum.findSubjects(input.subject, level === null ? {} : { schoolLevel: level });
  if (found.length === 0) throw new CurriculumInputError(`과목 '${input.subject}'을(를) 찾지 못했습니다. list_subjects 로 과목 이름을 확인해 주세요.`);
  return { subjectIds: new Set(found.map((subject) => subject.id)), level };
}

/** 한 줄에서 성취기준 코드를 찾는다. 대괄호로 싼 것은 데이터에 없어도 코드로 보고, 대괄호가 없는 것은 데이터에 있을 때만 본다. */
function scanLine(curriculum: Curriculum, line: string, lineNumber: number): CodeHit[] {
  const hits: CodeHit[] = [];
  for (const match of line.matchAll(CODE_PATTERN)) {
    let before = match.index - 1;
    while (before >= 0 && line[before] === ' ') before -= 1;
    const bracketed = before >= 0 && OPEN_BRACKETS.includes(line[before]!);
    const standards = curriculum.getStandard(match[0]);
    if (standards.length === 0 && !bracketed) continue;
    const start = bracketed ? before : match.index;
    hits.push({
      line: lineNumber, start, end: match.index + match[0].length, code: standards[0]?.code ?? `[${match[0]}]`,
      key: normalizeCode(match[0]), standards, written: null,
    });
  }
  return hits;
}

const cleanSentence = (raw: string): string => raw.replace(/\|/g, ' ').replace(/^[\s\]］:：\-–—,;.)>]+/, '').replace(/[\s[［,;|]+$/, '').replace(/\s+/g, ' ');

/** 글의 첫 문장만 (성취기준 문장은 "…다."로 끝난다). 교사가 뒤에 덧붙인 말을 견주지 않으려는 것. */
function firstSentence(text: string): string {
  const end = /다\.(?=\s|$)/.exec(text);
  return (end ? text.slice(0, end.index + 2) : text).slice(0, MAX_WRITTEN_CHARS);
}

/** 코드 뒤 같은 줄 글을 짝 문장으로 정하고, 없으면 다음 줄들에서 차례로 짝짓는다. */
function pairStatements(lines: readonly string[], hitsByLine: readonly CodeHit[][]): void {
  hitsByLine.forEach((hits, index) => {
    const pending: CodeHit[] = [];
    hits.forEach((hit, order) => {
      const stop = hits[order + 1]?.start ?? lines[index]!.length;
      const sameLine = cleanSentence(lines[index]!.slice(hit.end, stop));
      if (sameLine.length >= MIN_SAME_LINE_CHARS) hit.written = firstSentence(sameLine);
      else pending.push(hit);
    });
    let next = index + 1;
    for (const hit of pending) {
      const candidate = lines[next];
      if (candidate === undefined || candidate.trim() === '' || (hitsByLine[next]?.length ?? 0) > 0) break;
      const cleaned = cleanSentence(candidate);
      if (cleaned.length >= MIN_SAME_LINE_CHARS) hit.written = firstSentence(cleaned);
      next += 1;
    }
  });
}

/** 글의 문장과 가장 비슷한 공식 성취기준 (subject 를 줬으면 그 과목 쪽만). */
function closestOfficial(hit: CodeHit, written: string, scope: Scope): { standard: Standard; score: number } {
  const scoped = scope.subjectIds === null ? hit.standards : hit.standards.filter((item) => scope.subjectIds!.has(item.subjectId));
  const pool = scoped.length > 0 ? scoped : hit.standards;
  const target = comparable(written);
  let best = { standard: pool[0]!, score: -1 };
  for (const standard of pool) {
    const official = comparable(standard.statement);
    const score = target.includes(official) ? 1 : similarity(official, target);
    if (score > best.score) best = { standard, score };
  }
  return best;
}

function statementFinding(hit: CodeHit, scope: Scope): DocumentFinding | null {
  if (hit.written === null) return null;
  const { standard, score } = closestOfficial(hit, hit.written, scope);
  if (score >= 1) return null;
  const base = { line: hit.line, code: hit.code, official: standard.statement, written: hit.written };
  if (score >= CHANGED_SIMILARITY) {
    return {
      kind: 'statement_changed', severity: 'warn', ...base,
      message: '성취기준 원문과 비슷하지만 같지 않습니다. 빠진 말·더한 말·바뀐 말을 diff 에서 확인하세요.',
      diff: diffWords(normalizeText(standard.statement), normalizeText(hit.written)),
    };
  }
  if (score < MISMATCH_SIMILARITY && comparable(hit.written).length >= MISMATCH_MIN_CHARS) {
    return {
      kind: 'statement_mismatch', severity: 'warn', ...base,
      message: '같은 코드인데 문장이 많이 다릅니다. 다른 개정판(2015 등) 문장이거나 다른 성취기준 문장일 수 있습니다.',
    };
  }
  return null;
}

function unknownCodeFinding(curriculum: Curriculum, hit: CodeHit, lines: number[]): DocumentFinding {
  const suggestions = suggestionsFor(curriculum, hit.key);
  const maybe2015 = !catalogOf(curriculum).abbreviations.has(abbreviationOf(hit.key));
  const hint = maybe2015 ? ' 2022 개정에 없는 과목 약칭이라 2015 개정 교육과정 코드일 수 있습니다.' : '';
  const similar = suggestions.length > 0 ? ` 비슷한 코드: ${suggestions.join(', ')}` : '';
  return {
    kind: 'unknown_code', severity: 'error', line: hit.line, code: hit.code, lines,
    message: `2022 개정 교육과정에 없는 성취기준 코드입니다.${hint}${similar}`,
    suggestions,
  };
}

function scopeFindings(curriculum: Curriculum, hit: CodeHit, input: DocumentCheckInput, scope: Scope): DocumentFinding[] {
  const found: DocumentFinding[] = [];
  const base = { severity: 'warn' as const, line: hit.line, code: hit.code };
  if (scope.subjectIds !== null && !hit.standards.some((item) => scope.subjectIds!.has(item.subjectId))) {
    found.push({ kind: 'subject_mismatch', ...base, message: `점검 과목('${input.subject}')의 성취기준이 아닙니다. 이 코드는 '${hit.standards.map((item) => item.subject).join(', ')}'의 것입니다.` });
  }
  if (scope.level !== null && !hit.standards.some((item) => item.schoolLevel === scope.level)) {
    const label = (id: string): string => curriculum.framework.schoolLevels.find((item) => item.id === id)?.label ?? id;
    found.push({ kind: 'school_level_mismatch', ...base, message: `점검 학교급('${input.schoolLevel}')의 성취기준이 아닙니다. 이 코드는 ${[...new Set(hit.standards.map((item) => label(item.schoolLevel)))].join(', ')}의 것입니다.` });
  }
  return found;
}

function coverageOf(curriculum: Curriculum, scope: Scope, written: ReadonlySet<string>): NonNullable<DocumentCheckResult['coverage']> {
  if (scope.subjectIds === null || scope.subjectIds.size !== 1) throw new CurriculumInputError(COVERAGE_NEEDS_SUBJECT);
  const [subjectId] = [...scope.subjectIds];
  const detail = curriculum.getSubject(subjectId!)!;
  let total = 0;
  let covered = 0;
  const missingByArea: Array<{ area: string; codes: string[] }> = [];
  for (const area of detail.areas) {
    const codes: string[] = [];
    for (const standard of area.standards) {
      total += 1;
      if (written.has(normalizeCode(standard.code))) covered += 1;
      else codes.push(standard.code);
    }
    if (codes.length > 0) missingByArea.push({ area: area.name ?? '(영역 없음)', codes });
  }
  return { subjectId: subjectId!, total, covered, missingByArea };
}

/** 글(평가계획서·지도안·세특 초안 등)을 2022 개정 교육과정에 견주어 점검한다. */
export function checkDocument(curriculum: Curriculum, input: DocumentCheckInput): DocumentCheckResult {
  if (input.text.length > MAX_DOCUMENT_TEXT_CHARS) {
    throw new CurriculumInputError(`글이 너무 깁니다 (${input.text.length.toLocaleString('ko-KR')}자, 최대 ${MAX_DOCUMENT_TEXT_CHARS.toLocaleString('ko-KR')}자). 나눠서 다시 불러 주세요.`);
  }
  const scope = resolveScope(curriculum, input);
  const lines = input.text.split(/\r\n|\r|\n/);
  const hitsByLine = lines.map((line, index) => scanLine(curriculum, line, index + 1));
  pairStatements(lines, hitsByLine);
  const hits = hitsByLine.flat();
  const occurrences = new Map<string, CodeHit[]>();
  for (const hit of hits) occurrences.set(hit.key, [...(occurrences.get(hit.key) ?? []), hit]);

  const findings: DocumentFinding[] = [];
  for (const group of occurrences.values()) {
    const first = group[0]!;
    const lineNumbers = group.map((item) => item.line);
    if (first.standards.length === 0) {
      findings.push(unknownCodeFinding(curriculum, first, lineNumbers));
      continue;
    }
    findings.push(...scopeFindings(curriculum, first, input, scope));
    for (const hit of group) {
      const finding = statementFinding(hit, scope);
      if (finding) findings.push(finding);
    }
    if (group.length > 1) {
      findings.push({ kind: 'duplicate_code', severity: 'info', line: first.line, code: first.code, lines: lineNumbers, message: `같은 성취기준이 ${group.length}번 나옵니다 (${lineNumbers.join(', ')}줄). 평가계획서라면 중복 배정인지 확인하세요.` });
    }
  }
  findings.sort((x, y) => (x.line ?? Infinity) - (y.line ?? Infinity));
  const count = (severity: DocumentFinding['severity']): number => findings.filter((item) => item.severity === severity).length;
  const result: DocumentCheckResult = {
    summary: { lines: lines.length, codesFound: hits.length, uniqueCodes: occurrences.size, errors: count('error'), warnings: count('warn'), infos: count('info') },
    findings,
    notice: NOTICE,
  };
  if (input.coverage === true) result.coverage = coverageOf(curriculum, scope, new Set([...occurrences].filter(([, group]) => group[0]!.standards.length > 0).map(([key]) => key)));
  return result;
}
