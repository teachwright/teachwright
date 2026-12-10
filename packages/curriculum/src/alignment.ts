/**
 * 정렬 점검: 교사가 만든 글(지도안, 문항, 루브릭, 세특 초안 등)이 겨냥한 성취기준과 이어져 있는지 규칙으로 살핀다.
 * 사슬(핵심 아이디어 → 성취기준 → 성취수준 → 수업 활동 → 평가 문항 → 기록) 가운데 "문서 하나 ↔ 성취기준" 구간만 본다.
 * LLM 을 쓰지 않아 같은 입력에는 늘 같은 결과가 나온다. 결과는 참고용 신호이고 판단은 교사가 한다.
 * 파일 시스템을 쓰지 않는다 (Workers 에서도 돈다). 받은 글은 저장하지 않는다.
 */
import { COGNITIVE_VERB_STEMS, VERB_LEVEL_LABELS, findVerbsInNormalized, highestLevel, isLowerLevel, statementVerbs, verbTableView, type FoundVerb, type VerbLevel } from './alignment-verbs.js';
import { extractKeywords } from './alignment-keywords.js';
import type { Curriculum } from './curriculum.js';
import { CurriculumInputError } from './errors.js';
import { PairFilter, normalizeCode, normalizeText, squash } from './text.js';
import type { CoreIdea, Standard } from './types.js';

/** 점검할 글의 글자 수 상한. */
export const MAX_ALIGNMENT_TEXT_CHARS = 20_000;
/** 한 번에 점검할 성취기준 코드 수 상한. */
export const MAX_ALIGNMENT_CODES = 10;
export const ALIGNMENT_KINDS = ['lesson', 'items', 'rubric', 'record', 'other'] as const;
export type AlignmentKind = typeof ALIGNMENT_KINDS[number];

/** 성취기준 문장의 핵심 낱말이 글에 이 비율보다 적게 나오면 "내용이 잘 드러나지 않음" 신호를 낸다. */
const LOW_OVERLAP_RATIO = 0.5;
/** 결과에 적는 낱말 목록 길이 상한 (답 크기를 묶으려고). 개수는 따로 준다. */
const MAX_LISTED_KEYWORDS = 20;
/** 결과에 적는 코드 목록 길이 상한. 개수는 따로 준다. */
const MAX_LISTED_CODES = 20;
/** 글에서 찾는 코드 수(중복 뺀 것) 상한. 넘으면 그만 찾고 그 사실을 알린다 (코드를 수천 개 넣은 글로 답과 시간이 커지지 않게). */
const MAX_TEXT_CODES = 30;
/** 옮겨 적은 것으로 보고 뺄 문장의 최소 길이 (글자·숫자만 센 것). 짧은 문장은 우연히 겹칠 수 있어 빼지 않는다. */
const MIN_QUOTE_LETTERS = 8;
/** 수준 구분으로 보려면 같은 방식의 표시가 이만큼은 달라야 한다 (A와 B, 상과 중). */
const MIN_LEVEL_MARKERS = 2;

export interface AlignmentInput {
  text: string;
  codes?: readonly string[];
  kind?: AlignmentKind;
}

/** check: 교사가 확인해 볼 신호. info: 알아 둘 일 (오류가 아님). */
export interface AlignmentSignal {
  type: string;
  severity: 'check' | 'info';
  message: string;
}

export interface KeywordOverlap {
  total: number;
  matchedCount: number;
  /** 글에 나온 낱말 비율 (0~1, 소수 둘째 자리). 낱말을 뽑지 못했으면 null */
  ratio: number | null;
  matched: string[];
  missing: string[];
}

export interface StandardAlignment {
  code: string;
  status: 'found' | 'unknownCode';
  similarCodes?: string[];
  standard?: {
    id: string; statement: string; subject: string; subjectId: string; schoolLevel: string; gradeGroup: string; area: string | null;
    origin: Standard['origin']; reviewed: boolean;
  };
  content?: { statement: KeywordOverlap; explanation: KeywordOverlap | null };
  verbs?: {
    ending: string;
    final: { verb: string; level: VerbLevel; levelLabel: string } | null;
    others: Array<{ verb: string; level: VerbLevel }>;
    comparison: 'documentLower' | 'ok' | 'notCompared';
    /** 동사 묶음과 그에 따른 비교는 해석이다 */
    origin: 'interpretation';
  };
  upstream?: { area: string | null; coreIdeaLink: 'area' | 'subject' | 'none'; linkOrigin: 'interpretation'; coreIdeaIds: string[]; note: string };
  achievementLevels?: { available: boolean; levelScale?: string; levelCount?: number; overlap?: KeywordOverlap; note: string };
  signals: AlignmentSignal[];
}

export interface AlignmentResult {
  kind: AlignmentKind;
  textLength: number;
  notice: string;
  summary: { standardsChecked: number; unknownCodes: number; signalCount: number; infoCount: number; signalTypes: Record<string, number> };
  codes: {
    usedFrom: 'argument' | 'text';
    used: string[];
    /** 글에서 찾은 코드 (앞의 MAX_LISTED_CODES 개까지). 전체 개수는 foundInTextCount */
    foundInText: string[];
    foundInTextCount: number;
    /** 글에 적혔지만 codes 에 없는 코드 (앞의 MAX_LISTED_CODES 개까지). 전체 개수는 inTextNotRequestedCount */
    inTextNotRequested: string[];
    inTextNotRequestedCount: number;
    requestedNotInText: string[];
    /** 글 속 코드가 많아 MAX_TEXT_CODES 개까지만 찾았으면 true (개수는 "이상"이다) */
    textScanStopped?: true;
    truncatedTo?: number;
  };
  documentSignals: AlignmentSignal[];
  documentVerbs: { found: FoundVerb[]; highestLevel: VerbLevel | null; highestLabel: string | null };
  standards: StandardAlignment[];
  coreIdeas: Array<{ id: string; statement: string; domain: string | null; subjectTitle: string; origin: CoreIdea['origin'] }>;
  achievementLevelsCheck: {
    available: boolean; checked: boolean; note: string;
    levelMarkers?: { found: boolean; scheme: string | null; markers: string[] };
    source?: { publisher: string; license: string; attribution: string };
  };
  suggestions: string[];
  verbTable: ReturnType<typeof verbTableView>;
  method: { deterministic: true; origin: 'interpretation'; note: string };
  limits: string[];
}

const NOTICE = '규칙으로 찾은 참고용 신호입니다 (LLM 이나 사람이 판단한 것이 아님). 신호가 있어도 문서가 틀렸다는 뜻이 아니고, 신호가 없어도 정렬을 보증하지 않습니다. 판단은 교사가 합니다.';
const LIMITS = [
  '성취기준 문장이나 해설을 그대로 옮겨 적은 부분은 빼고 봅니다 (옮겨 적기만 하고 활동·문항에서 다루지 않은 경우를 가리려고).',
  '낱말이 글에 나오는지만 봅니다. 같은 뜻의 다른 표현은 "빠진 낱말"로 나올 수 있고, 낱말이 나와도 그 내용을 실제로 다뤘다는 뜻은 아닙니다.',
  '조사와 어미는 규칙으로 뗍니다 (형태소 분석기 없음). 낱말이 어색하게 잘려 보일 수 있습니다.',
  '동사 묶음 표는 해석입니다. 문서 전체의 동사를 한꺼번에 보므로 어느 활동·문항이 어느 성취기준을 겨냥하는지는 가르지 못합니다.',
  '핵심 아이디어 연결은 과목·영역 이름으로 기계적으로 이은 것입니다 (고시가 성취기준마다 정한 연결이 아님).',
  '문서 하나와 성취기준 사이만 봅니다. 지도안 ↔ 문항 ↔ 기록처럼 문서끼리의 정렬은 보지 않습니다.',
];

/** 성취기준 코드 꼴 (대괄호 없이). 예: 9과01-01, 10한사1-01-03, 9사(일사)01-01, 12미적Ⅰ-01-01 */
export const CODE_PATTERN = /(?<![0-9A-Za-z가-힣])\d{1,2}[가-힣]{1,3}(?:\([가-힣]{1,3}\))?(?:[ⅠⅡⅢI]{1,3}|\d)?[-‐‑–—−]?\d{2}[-‐‑–—−]\d{2}(?!\d)/g;
export const OPEN_BRACKETS = '[［';

interface TextCode { code: string; key: string; known: boolean }
interface TextCodes { codes: TextCode[]; stopped: boolean }

/**
 * 글 안의 성취기준 코드를 찾는다 (나온 순서, 중복 없음, MAX_TEXT_CODES 개까지).
 * 대괄호로 싼 것은 데이터에 없어도 코드로 보고(없는 코드 신호), 대괄호가 없는 것은 데이터에 있을 때만 코드로 본다.
 */
function codesInText(curriculum: Curriculum, text: string): TextCodes {
  const found = new Map<string, TextCode>();
  const seen = new Set<string>();
  for (const match of text.matchAll(CODE_PATTERN)) {
    let before = match.index - 1;
    while (before >= 0 && text[before] === ' ') before -= 1;
    const bracketed = before >= 0 && OPEN_BRACKETS.includes(text[before]!);
    // 같은 글자열을 다시 만나면 건너뛴다 (같은 코드가 수천 번 나오는 글에서 정규화를 되풀이하지 않게).
    const raw = `${bracketed ? '[' : ''}${match[0]}`;
    if (seen.has(raw)) continue;
    seen.add(raw);
    const key = normalizeCode(match[0]);
    if (found.has(key)) continue;
    const standards = curriculum.getStandard(match[0]);
    if (standards.length === 0 && !bracketed) continue;
    if (found.size >= MAX_TEXT_CODES) return { codes: [...found.values()], stopped: true };
    found.set(key, { code: standards[0]?.code ?? `[${match[0]}]`, key, known: standards.length > 0 });
  }
  return { codes: [...found.values()], stopped: false };
}

/** 띄어쓰기와 문장부호로 보고 건너뛰는 글자 (옮겨 적은 문장을 찾을 때 마침표·줄바꿈 차이를 없애려고). */
function isSeparator(code: number): boolean {
  return code <= 0x2f || (code >= 0x3a && code <= 0x40) || (code >= 0x5b && code <= 0x60) || (code >= 0x7b && code <= 0xbf)
    || (code >= 0x2000 && code <= 0x206f) || (code >= 0x3000 && code <= 0x303f);
}

const lettersOnly = (text: string): string => {
  let letters = '';
  for (let at = 0; at < text.length; at += 1) if (!isSeparator(text.charCodeAt(at))) letters += text[at];
  return letters;
};

/** 성취기준 문장과 해설의 문장들 (글자·숫자만 남긴 꼴). 글에서 이 문장을 그대로 옮긴 부분을 찾는 데 쓴다. */
function quotableSentences(standards: readonly Standard[]): string[] {
  const sentences = new Set<string>();
  for (const standard of standards) {
    for (const sentence of [standard.statement, ...(standard.explanation ?? '').split(/(?<=[.?!])\s+/)]) {
      const letters = lettersOnly(normalizeText(sentence));
      if (letters.length >= MIN_QUOTE_LETTERS) sentences.add(letters);
    }
  }
  return [...sentences];
}

/**
 * 글에서 성취기준 문장·해설 문장을 그대로 옮긴 부분을 빈칸으로 바꾼다 (정규화한 글을 돌려준다).
 * 옮겨 적은 문장의 낱말과 동사를 문서가 다룬 내용·과제로 세지 않으려는 것이다.
 * 띄어쓰기, 줄바꿈, 문장부호가 달라도 찾도록 글자·숫자만 남긴 꼴로 견준다.
 */
function withoutQuotedStandards(text: string, standards: readonly Standard[]): string {
  const normalized = normalizeText(text);
  const positions = new Int32Array(normalized.length);
  let letters = '';
  for (let at = 0; at < normalized.length; at += 1) {
    if (isSeparator(normalized.charCodeAt(at))) continue;
    positions[letters.length] = at;
    letters += normalized[at];
  }
  const filter = new PairFilter(letters);
  const ranges: Array<[number, number]> = [];
  for (const sentence of quotableSentences(standards)) {
    if (!filter.mayContain(sentence)) continue;
    for (let at = letters.indexOf(sentence); at !== -1; at = letters.indexOf(sentence, at + sentence.length)) {
      ranges.push([positions[at]!, positions[at + sentence.length - 1]! + 1]);
    }
  }
  if (ranges.length === 0) return normalized;
  ranges.sort((a, b) => a[0] - b[0]);
  let rest = '';
  let from = 0;
  for (const [start, end] of ranges) {
    if (start > from) rest += normalized.slice(from, start);
    rest += ' ';
    from = Math.max(from, end);
  }
  return rest + normalized.slice(from);
}

/**
 * 글에 낱말이 나오는지 알아본다. 2-gram 거름망으로 없는 낱말은 글을 훑지 않고 답하고,
 * 같은 낱말을 다시 물으면 기억해 둔 답을 준다 (성취기준·해설·성취수준에 같은 낱말이 되풀이된다).
 */
class TextLookup {
  private readonly filter: PairFilter;
  private readonly known = new Map<string, boolean>();

  constructor(private readonly squashed: string) {
    this.filter = new PairFilter(squashed);
  }

  has(keyword: string): boolean {
    const cached = this.known.get(keyword);
    if (cached !== undefined) return cached;
    const found = this.filter.mayContain(keyword) && this.squashed.includes(keyword);
    this.known.set(keyword, found);
    return found;
  }
}

function overlap(keywords: readonly string[], lookup: TextLookup): KeywordOverlap {
  const matched = keywords.filter((keyword) => lookup.has(keyword));
  const missing = keywords.filter((keyword) => !lookup.has(keyword));
  return {
    total: keywords.length,
    matchedCount: matched.length,
    ratio: keywords.length === 0 ? null : Math.round((matched.length / keywords.length) * 100) / 100,
    matched: matched.slice(0, MAX_LISTED_KEYWORDS),
    missing: missing.slice(0, MAX_LISTED_KEYWORDS),
  };
}

/**
 * 글 하나의 핵심 낱말. 성취기준 문장·해설·성취수준 진술문은 바뀌지 않는 데이터라 한 번 뽑은 것을 기억해 둔다
 * (같은 성취기준을 다시 점검할 때 긴 해설에서 낱말을 다시 뽑지 않는다). 받은 글(교사의 문서)은 여기에 넣지 않는다.
 */
const keywordCache = new Map<string, readonly string[]>();
function keywordsOf(text: string): readonly string[] {
  const cached = keywordCache.get(text);
  if (cached) return cached;
  const keywords = extractKeywords(text, COGNITIVE_VERB_STEMS).map(squash);
  keywordCache.set(text, keywords);
  return keywords;
}

/** 루브릭 글에서 수준 구분 표시를 찾는다. 같은 방식의 표시가 둘 이상 달라야 수준 구분으로 본다. */
function levelMarkers(text: string): { found: boolean; scheme: string | null; markers: string[] } {
  const schemes: Array<[string, RegExp]> = [
    // "A4 용지", "B5" 같은 말을 수준 표시로 보지 않게 뒤에 숫자가 오는 것은 뺀다.
    ['A~E', /(?<![A-Za-z])[A-E](?![A-Za-z0-9])/g],
    ['상·중·하', /(?<![가-힣])[상중하](?![가-힣])/g],
    ['수준 낱말', /매우 ?우수|우수|보통|미흡|노력 ?요함|매우 ?잘함|잘함|탁월|기초|미도달/g],
    ['수준·단계·점수', /\d ?(?:수준|단계|점)/g],
  ];
  for (const [scheme, pattern] of schemes) {
    const markers = [...new Set([...text.matchAll(pattern)].map((match) => match[0].replace(/\s/g, '')))];
    if (markers.length >= MIN_LEVEL_MARKERS) return { found: true, scheme, markers: markers.slice(0, 10) };
  }
  return { found: false, scheme: null, markers: [] };
}

const levelLabel = (curriculum: Curriculum, id: string): string => (
  curriculum.framework.schoolLevels.find((level) => level.id === id)?.label ?? id
);

interface DocumentView {
  kind: AlignmentKind;
  lookup: TextLookup;
  verbs: FoundVerb[];
  highest: VerbLevel | null;
}

function checkContent(standard: Standard, document: DocumentView, signals: AlignmentSignal[]): NonNullable<StandardAlignment['content']> {
  const statement = overlap(keywordsOf(standard.statement), document.lookup);
  const explanation = standard.explanation ? overlap(keywordsOf(standard.explanation), document.lookup) : null;
  if (statement.ratio === null) {
    signals.push({ type: 'noKeywords', severity: 'info', message: '성취기준 문장에서 핵심 낱말을 뽑지 못해 내용 겹침을 보지 않았습니다.' });
  } else if (statement.ratio < LOW_OVERLAP_RATIO) {
    signals.push({
      type: 'contentNotVisible',
      severity: 'check',
      message: `성취기준 문장의 핵심 낱말 ${statement.total}개 가운데 ${statement.matchedCount}개만 글에 나옵니다 (빠진 낱말: ${statement.missing.join(', ')}). ` +
        '성취기준 내용이 문서에 잘 드러나지 않을 수 있습니다 (성취기준 문장을 그대로 옮겨 적은 부분은 빼고 보았습니다). 다른 표현으로 다뤘다면 그대로 두어도 됩니다.',
    });
  }
  return { statement, explanation };
}

function checkVerbs(standard: Standard, document: DocumentView, signals: AlignmentSignal[]): NonNullable<StandardAlignment['verbs']> {
  const { final, ending, others } = statementVerbs(standard.statement);
  const base = { ending, final: final ? { ...final, levelLabel: VERB_LEVEL_LABELS[final.level] } : null, others, origin: 'interpretation' as const };
  if (!final) {
    signals.push({ type: 'verbNotInTable', severity: 'info', message: `끝 동사 '${ending}'은(는) 동사 묶음 표에 없어 인지 수준을 비교하지 않았습니다.` });
    return { ...base, comparison: 'notCompared' };
  }
  if (document.highest === null) {
    signals.push({ type: 'noDocumentVerbs', severity: 'info', message: '글에서 표에 있는 활동·문항 동사를 찾지 못해 인지 수준을 비교하지 않았습니다.' });
    return { ...base, comparison: 'notCompared' };
  }
  if (!isLowerLevel(document.highest, final.level)) return { ...base, comparison: 'ok' };
  const shown = document.verbs.slice(0, 6).map((item) => item.verb).join(', ');
  signals.push({
    type: 'verbLevelLower',
    severity: 'check',
    message: `성취기준의 끝 동사는 '${ending}'(${VERB_LEVEL_LABELS[final.level]} 묶음)인데, 글에서 찾은 활동·문항 동사는 ${VERB_LEVEL_LABELS[document.highest]} 묶음까지입니다 (${shown}). ` +
      '낱말만 본 것이라 실제 과제가 요구하는 사고 수준은 다를 수 있습니다. 동사 묶음 표는 해석입니다.',
  });
  return { ...base, comparison: 'documentLower' };
}

function checkUpstream(curriculum: Curriculum, standard: Standard, ideas: Map<string, CoreIdea>, signals: AlignmentSignal[]): NonNullable<StandardAlignment['upstream']> {
  const linked = curriculum.coreIdeasForStandard(standard);
  for (const idea of linked.coreIdeas) ideas.set(idea.id, idea);
  const note = {
    area: '과목과 영역 이름이 같아 기계적으로 이은 핵심 아이디어입니다.',
    subject: '이 과목은 영역별 핵심 아이디어가 따로 없어 과목 전체의 핵심 아이디어를 이었습니다.',
    none: '연결 데이터 없음: 이 성취기준에 이을 핵심 아이디어가 데이터에 없습니다 (오류가 아님). get_core_ideas 로 과목 전체를 확인하세요.',
  }[linked.link];
  if (linked.link === 'none') signals.push({ type: 'noCoreIdeaLink', severity: 'info', message: note });
  return { area: standard.area, coreIdeaLink: linked.link, linkOrigin: 'interpretation', coreIdeaIds: linked.coreIdeas.map((idea) => idea.id), note };
}

function checkLevels(curriculum: Curriculum, standard: Standard, document: DocumentView, signals: AlignmentSignal[]): NonNullable<StandardAlignment['achievementLevels']> {
  const levels = curriculum.standardLevelsFor(standard);
  if (!levels) return { available: false, note: '이 성취기준의 성취수준 데이터가 없습니다 (고등학교 2022 개정 일부 과목만 있음). 성취수준을 지어내지 마세요.' };
  const base = { available: true, levelScale: levels.levelScale, levelCount: levels.levels.length };
  if (document.kind !== 'rubric') return { ...base, note: '성취수준이 있습니다. 수준별 진술문은 get_achievement_levels 로 봅니다 (kind 가 rubric 일 때만 루브릭과 견줍니다).' };
  const result = overlap(keywordsOf(levels.levels.map((level) => level.statement).join(' ')), document.lookup);
  if (result.ratio !== null && result.ratio < LOW_OVERLAP_RATIO) {
    signals.push({
      type: 'rubricLevelsNotVisible',
      severity: 'check',
      message: `성취수준 진술문의 핵심 낱말 ${result.total}개 가운데 ${result.matchedCount}개만 루브릭에 나옵니다. 성취수준(get_achievement_levels)과 견주어 보세요. 다른 표현으로 썼다면 그대로 두어도 됩니다.`,
    });
  }
  return { ...base, overlap: result, note: '성취수준 진술문의 핵심 낱말이 루브릭에 나오는지 본 것입니다. 진술문 원문은 get_achievement_levels 로 봅니다.' };
}

function checkStandard(curriculum: Curriculum, standard: Standard, document: DocumentView, ideas: Map<string, CoreIdea>, ambiguous: boolean): StandardAlignment {
  const signals: AlignmentSignal[] = [];
  if (ambiguous) {
    signals.push({ type: 'ambiguousCode', severity: 'check', message: `코드 ${standard.code}은(는) 두 과목에 함께 쓰입니다. 맞는 과목을 "코드|과목" 꼴로 지정해 주세요 (이 항목: ${standard.subject}).` });
  }
  const content = checkContent(standard, document, signals);
  const verbs = checkVerbs(standard, document, signals);
  const upstream = checkUpstream(curriculum, standard, ideas, signals);
  const achievementLevels = curriculum.hasAchievementLevels() ? checkLevels(curriculum, standard, document, signals) : undefined;
  return {
    code: standard.code,
    status: 'found',
    standard: {
      id: standard.id, statement: standard.statement, subject: standard.subject, subjectId: standard.subjectId,
      schoolLevel: levelLabel(curriculum, standard.schoolLevel), gradeGroup: standard.gradeGroup, area: standard.area,
      origin: standard.origin, reviewed: standard.reviewed,
    },
    content, verbs, upstream,
    ...(achievementLevels ? { achievementLevels } : {}),
    signals,
  };
}

/** 여러 성취기준에 걸친 신호: 글과 인자의 코드 차이, 과목·학교급 섞임, 루브릭의 수준 구분. */
function documentSignals(result: Pick<AlignmentResult, 'codes' | 'kind'>, found: readonly Standard[], markers: { found: boolean } | null): AlignmentSignal[] {
  const signals: AlignmentSignal[] = [];
  const { inTextNotRequestedCount, requestedNotInText, truncatedTo, textScanStopped } = result.codes;
  const orMore = textScanStopped ? ' 이상' : '';
  // 코드 목록은 codes 에 한 번만 싣고, 글에서는 개수만 말한다 (같은 목록이 답에 되풀이되지 않게).
  if (inTextNotRequestedCount > 0) {
    signals.push({ type: 'codeInTextNotRequested', severity: 'check', message: `글에는 적혀 있지만 codes 에 없는 성취기준 코드가 ${inTextNotRequestedCount}개${orMore} 있습니다 (codes.inTextNotRequested). 이 코드도 겨냥한다면 함께 점검해 보세요.` });
  }
  if (requestedNotInText.length > 0) {
    signals.push({ type: 'requestedCodeNotInText', severity: 'info', message: `codes 로 받았지만 글에는 적혀 있지 않은 코드가 ${requestedNotInText.length}개 있습니다 (codes.requestedNotInText). 문서에 성취기준 코드를 적어 두면 나중에 찾기 쉽습니다.` });
  }
  if (truncatedTo !== undefined) {
    signals.push({ type: 'tooManyCodesInText', severity: 'info', message: `글에서 찾은 코드가 많아 앞의 ${truncatedTo}개만 점검했습니다. 나머지는 codes 로 나눠 다시 불러 주세요.` });
  }
  if (textScanStopped) {
    signals.push({ type: 'textCodeScanStopped', severity: 'info', message: `글 속 성취기준 코드가 너무 많아 ${MAX_TEXT_CODES}개까지만 찾았습니다. 글을 나눠 다시 불러 주세요.` });
  }
  const schoolLevels = [...new Set(found.map((standard) => standard.schoolLevel))];
  const subjects = [...new Set(found.map((standard) => standard.subject))];
  if (schoolLevels.length > 1) {
    signals.push({ type: 'mixedSchoolLevels', severity: 'check', message: `학교급이 다른 성취기준이 한 문서에 섞여 있습니다 (${[...new Set(found.map((standard) => `${standard.code} ${standard.gradeGroup}`))].join(', ')}). 코드를 잘못 옮긴 것은 아닌지 확인해 보세요.` });
  } else if (subjects.length > 1) {
    signals.push({ type: 'mixedSubjects', severity: 'check', message: `여러 과목의 성취기준이 한 문서에 있습니다 (${subjects.join(', ')}). 융합 수업으로 의도한 것이면 그대로 두어도 됩니다.` });
  }
  if (markers && !markers.found) {
    signals.push({ type: 'rubricNoLevels', severity: 'check', message: '루브릭 글에서 수준 구분(A~E, 상·중·하, 우수·보통·미흡, 점수 등)을 찾지 못했습니다. 수준을 다른 말로 나눴다면 그대로 두어도 됩니다.' });
  }
  return signals;
}

const SUGGESTIONS: Readonly<Record<string, string>> = {
  unknownCode: '없는 코드는 search_curriculum 이나 get_standard 로 다시 확인하고, 지어낸 코드는 쓰지 않습니다.',
  ambiguousCode: '두 과목에 쓰이는 코드는 "코드|과목" 꼴로 과목을 정해 다시 점검합니다.',
  contentNotVisible: '빠진 낱말 가운데 꼭 다뤄야 할 내용이 있으면 학습 목표·활동·문항에 드러나게 적습니다.',
  verbLevelLower: '성취기준의 끝 동사 수준에 맞는 활동이나 문항(예: 자료를 견주어 분석하기, 근거를 들어 평가하기)이 있는지 확인하고, 있다면 그 동사가 글에 드러나게 적습니다.',
  codeInTextNotRequested: '글에 적힌 코드와 점검하려는 코드를 맞춥니다.',
  requestedCodeNotInText: '문서에 겨냥한 성취기준 코드를 적어 둡니다.',
  mixedSchoolLevels: '학교급이 다른 코드가 섞였으면 코드를 원문과 대조합니다.',
  rubricNoLevels: '루브릭에 수준 구분을 드러내고, 성취수준 데이터가 있으면 get_achievement_levels 의 수준별 진술문과 견줍니다.',
  rubricLevelsNotVisible: 'get_achievement_levels 의 수준별 진술문을 보고 루브릭의 수준 설명과 견줍니다.',
};

/** 요청한 코드(중복 뺀 것). 너무 많으면 거절한다. */
function requestedCodes(codes: readonly string[] | undefined): string[] {
  const unique = [...new Map((codes ?? []).map((code) => [normalizeCode(code), code.trim()])).values()].filter((code) => code !== '');
  if (unique.length > MAX_ALIGNMENT_CODES) {
    throw new CurriculumInputError(`성취기준 코드가 너무 많습니다 (${unique.length}개, 최대 ${MAX_ALIGNMENT_CODES}개). 나눠서 다시 불러 주세요.`);
  }
  return unique;
}

/** 요청한 코드와 글 안의 코드를 견주어, 점검할 코드와 둘의 차이를 정한다. 목록은 MAX_LISTED_CODES 개까지만 싣고 개수를 따로 준다. */
function resolveCodes(requested: readonly string[], inText: TextCodes): AlignmentResult['codes'] {
  const listed = (items: readonly TextCode[]): string[] => items.slice(0, MAX_LISTED_CODES).map((item) => item.code);
  const stopped = inText.stopped ? { textScanStopped: true as const } : {};
  if (requested.length === 0) {
    if (inText.codes.length === 0) {
      throw new CurriculumInputError('글에서 성취기준 코드를 찾지 못했습니다. 겨냥한 성취기준 코드를 codes 에 넣어 주세요 (예: ["[10한사1-01-03]"]). 코드를 모르면 search_curriculum 으로 먼저 찾습니다.');
    }
    const used = inText.codes.slice(0, MAX_ALIGNMENT_CODES).map((item) => item.code);
    return {
      usedFrom: 'text', used, foundInText: listed(inText.codes), foundInTextCount: inText.codes.length,
      inTextNotRequested: [], inTextNotRequestedCount: 0, requestedNotInText: [],
      ...stopped,
      ...(inText.codes.length > used.length ? { truncatedTo: used.length } : {}),
    };
  }
  const requestedKeys = new Set(requested.map((code) => normalizeCode(code.split('|')[0] ?? '')));
  const textKeys = new Set(inText.codes.map((item) => item.key));
  const notRequested = inText.codes.filter((item) => !requestedKeys.has(item.key));
  return {
    usedFrom: 'argument',
    used: [...requested],
    foundInText: listed(inText.codes),
    foundInTextCount: inText.codes.length,
    inTextNotRequested: listed(notRequested),
    inTextNotRequestedCount: notRequested.length,
    // 글 속 코드를 다 찾지 못했으면(너무 많아 멈춤) "글에 없다"고 말할 수 없어 비워 둔다.
    requestedNotInText: inText.stopped ? [] : requested.filter((code) => !textKeys.has(normalizeCode(code.split('|')[0] ?? ''))),
    ...stopped,
  };
}

/**
 * 글과 성취기준의 정렬을 규칙으로 점검한다.
 * codes 가 없으면 글 안의 성취기준 코드를 찾아 쓴다. 글이 비었거나 너무 길거나 코드가 하나도 없으면 CurriculumInputError 를 낸다.
 */
export function checkAlignment(curriculum: Curriculum, input: AlignmentInput): AlignmentResult {
  const text = input.text.normalize('NFC').trim();
  if (text === '') throw new CurriculumInputError('점검할 글(text)이 비어 있습니다.');
  if (text.length > MAX_ALIGNMENT_TEXT_CHARS) {
    throw new CurriculumInputError(`글이 너무 깁니다 (${text.length.toLocaleString('ko-KR')}자, 최대 ${MAX_ALIGNMENT_TEXT_CHARS.toLocaleString('ko-KR')}자). 차시나 문항 묶음으로 나눠 다시 불러 주세요.`);
  }
  const kind = input.kind ?? 'other';
  const codes = resolveCodes(requestedCodes(input.codes), codesInText(curriculum, text));
  const resolved = codes.used.map((code) => ({ code, standards: curriculum.getStandard(code) }));
  const found = resolved.flatMap((item) => item.standards);
  // 옮겨 적은 성취기준 문장·해설을 뺀 글로 낱말 겹침과 동사를 본다.
  const own = withoutQuotedStandards(text, found);
  const verbs = findVerbsInNormalized(own);
  // own 은 이미 정규화한 글이라 띄어쓰기와 가운뎃점만 없애면 squash 한 것과 같다.
  const document: DocumentView = { kind, lookup: new TextLookup(own.replace(/[\s·]/g, '')), verbs, highest: highestLevel(verbs) };
  const ideas = new Map<string, CoreIdea>();
  const standards = resolved.flatMap(({ code, standards: matches }): StandardAlignment[] => {
    if (matches.length > 0) return matches.map((standard) => checkStandard(curriculum, standard, document, ideas, matches.length > 1));
    const similar = curriculum.suggestCodes(code);
    return [{
      code,
      status: 'unknownCode',
      ...(similar.length > 0 ? { similarCodes: similar } : {}),
      signals: [{ type: 'unknownCode', severity: 'check', message: `성취기준 코드 '${code}'을(를) 데이터에서 찾지 못했습니다. 코드를 다시 확인해 주세요. 없는 성취기준을 지어내지 마세요.` }],
    }];
  });
  const hasLevels = curriculum.hasAchievementLevels();
  const markers = hasLevels && kind === 'rubric' ? levelMarkers(text) : null;
  // 두 과목에 쓰이는 코드는 어느 과목인지 모르므로 과목·학교급 섞임을 볼 때 뺀다.
  const unambiguous = resolved.filter((item) => item.standards.length === 1).flatMap((item) => item.standards);
  const docSignals = documentSignals({ codes, kind }, unambiguous, markers);
  const all = [...docSignals, ...standards.flatMap((item) => item.signals)];
  const signalTypes: Record<string, number> = {};
  for (const signal of all) signalTypes[signal.type] = (signalTypes[signal.type] ?? 0) + 1;
  const levelsInfo = curriculum.achievementLevelsInfo();
  return {
    kind,
    textLength: text.length,
    notice: NOTICE,
    summary: {
      standardsChecked: found.length,
      unknownCodes: standards.filter((item) => item.status === 'unknownCode').length,
      signalCount: all.filter((signal) => signal.severity === 'check').length,
      infoCount: all.filter((signal) => signal.severity === 'info').length,
      signalTypes,
    },
    codes,
    documentSignals: docSignals,
    documentVerbs: { found: verbs, highestLevel: document.highest, highestLabel: document.highest ? VERB_LEVEL_LABELS[document.highest] : null },
    standards,
    coreIdeas: [...ideas.values()].map((idea) => ({ id: idea.id, statement: idea.statement, domain: idea.domain, subjectTitle: idea.subjectTitle, origin: idea.origin })),
    achievementLevelsCheck: !hasLevels || !levelsInfo
      ? { available: false, checked: false, note: '이 서버에는 성취수준 데이터가 실려 있지 않아 성취수준 점검을 건너뛰었습니다. 성취수준을 지어내지 마세요.' }
      : {
        available: true,
        checked: kind === 'rubric',
        note: kind === 'rubric'
          ? '루브릭에 수준 구분이 보이는지와, 성취수준 진술문의 핵심 낱말이 나오는지를 보았습니다 (성취수준이 있는 성취기준만).'
          : 'kind 가 rubric 이 아니어서 성취수준과 견주지 않았습니다. 성취수준이 있는지만 성취기준마다 알려 줍니다.',
        ...(markers ? { levelMarkers: markers } : {}),
        source: { publisher: '한국교육과정평가원', license: levelsInfo.license.name, attribution: levelsInfo.license.attribution },
      },
    suggestions: [...new Set(all.map((signal) => SUGGESTIONS[signal.type]).filter((item): item is string => item !== undefined))],
    verbTable: verbTableView(),
    method: { deterministic: true, origin: 'interpretation', note: '낱말 겹침과 동사 묶음은 Teachwright 의 규칙(해석)입니다. 성취기준 문장과 핵심 아이디어 문장은 고시 원문(origin: official)입니다.' },
    limits: LIMITS,
  };
}
