/**
 * 정렬 점검(checkAlignment)에 쓰는 인지 수준 동사 표.
 * 성취기준 끝 동사와 문서의 활동·문항 동사를 낮음/중간/높음 세 묶음으로 나눈다.
 * 이 표는 고시가 정한 것이 아니라 Teachwright 가 묶은 해석이다 (origin: interpretation).
 * 블룸 신교육목표분류의 여섯 단계를 둘씩 묶은 것을 참고했다 (기억·이해 / 적용·분석 / 평가·창안).
 * 정의적 영역·실기 동사(참여한다, 실천한다, 기른다, 감상한다 등)는 넣지 않았다. 표에 없는 동사는 비교하지 않는다.
 */
import { PairFilter, normalizeText } from './text.js';

export type VerbLevel = 'low' | 'mid' | 'high';

export const VERB_LEVEL_LABELS: Readonly<Record<VerbLevel, string>> = { low: '낮음', mid: '중간', high: '높음' };
const LEVEL_RANK: Readonly<Record<VerbLevel, number>> = { low: 1, mid: 2, high: 3 };

/** "~하다" 꼴 동사의 어간. 글에서는 "분석한다, 분석하시오, 분석하기, 분석함, 비교·분석한다" 처럼 쓰인 것을 찾는다. */
const HADA_STEMS: Readonly<Record<VerbLevel, readonly string[]>> = {
  low: ['이해', '파악', '설명', '인식', '제시', '확인', '요약', '묘사', '구별', '식별', '정리', '기술', '서술', '나열', '기억', '암기', '답'],
  mid: [
    '탐구', '탐색', '분석', '비교', '적용', '활용', '추론', '해석', '해결', '조사', '분류', '예측', '계산', '관찰', '측정', '실험', '수행',
    '토론', '토의', '표현', '작성', '사용', '발표', '도출', '발견', '구분',
  ],
  high: [
    '평가', '설계', '제안', '비평', '비판', '판단', '성찰', '논증', '정당화', '창작', '제작', '구성', '구상', '계획', '기획', '개발', '고안',
    '모색', '증명', '수립', '개선', '종합',
  ],
};

/** "~하다" 꼴이 아닌 동사. label 은 보여 줄 이름, pattern 은 정규화한 글에서 찾을 꼴. */
const PLAIN_VERBS: ReadonlyArray<{ label: string; level: VerbLevel; pattern: string }> = [
  { label: '알다', level: 'low', pattern: '알 ?수 ?있|알아 ?[보본봅]|안다' },
  { label: '말하다', level: 'low', pattern: '말한다|말할|말해|말하시오|말하기' },
  { label: '쓰다', level: 'low', pattern: '(?<![가-힣])(?:쓴다|쓸 ?수|쓰시오|쓰세요|써 ?[보봅본]|쓰기)|적으시오|적으세요|적어 ?[보봅본]' },
  { label: '읽다', level: 'low', pattern: '읽는다|읽을 ?수|읽으시오|읽어 ?[보봅본]' },
  { label: '고르다', level: 'low', pattern: '고르시오|고르세요|고른다|골라 ?[보봅본쓰]' },
  { label: '찾다', level: 'low', pattern: '찾으시오|찾으세요|찾는다|찾을 ?수|찾아 ?[보봅본쓰]' },
  { label: '채우다', level: 'low', pattern: '채우시오|채우세요|채워 ?[보봅본넣]' },
  { label: '나타내다', level: 'low', pattern: '나타낸다|나타낼 ?수|나타내시오|나타내어' },
  { label: '구하다', level: 'mid', pattern: '(?<![가-힣])구(?:한다|할 ?수|하시오|하세요|하여라|해 ?[보봅본])' },
  { label: '풀다', level: 'mid', pattern: '(?<![가-힣])(?:푼다|풀 ?수|푸시오|푸세요|풀어 ?[보봅본])' },
  { label: '만들다', level: 'high', pattern: '만든다|만들 ?수|만드시오|만들어 ?[보봅본]|만들기' },
];

/** 어간 뒤에 오면 동사로 쓰인 것으로 보는 꼴 ("분석한다", "비교·분석하시오", "분석함"). */
const HADA_TAIL = '(?:·[가-힣]{2,4})?(?:하|한|할|해|했|함|합)';
/** 명사로 적은 활동 이름("분석 활동", "토론 과제")도 받는다. 문서를 너그럽게 보려는 것이다. */
const NOUN_TAIL = ' ?(?:활동|과제|보고서)';
/** "평가 과제", "수행 과제"처럼 동사 뜻이 아닌 말로 자주 쓰여 명사 꼴은 받지 않는 어간. */
const NO_NOUN_TAIL = new Set(['평가', '수행', '계획', '기술', '사용', '구성', '답']);
/** 성취기준 문장에서 어간 뒤가 이 꼴로 끝나면 끝 동사다. */
const HADA_FINAL = /^(?:·[가-힣]{2,4})?(?:한다|할 ?수 ?있다)$/;
const PLAIN_FINAL = /^(?: ?수)? ?(?:있다|다)?$/;

interface VerbEntry { label: string; level: VerbLevel; hada: boolean }
/** "~하다" 꼴: 어간을 indexOf 로 찾고 그 뒤를 tail(붙여 맞추는 정규식)로 확인한다. 긴 글에서 정규식 하나로 훑는 것보다 훨씬 빠르다. */
interface HadaEntry extends VerbEntry { stem: string; tail: RegExp }
interface PlainEntry extends VerbEntry { pattern: RegExp }

const LEVELS = ['low', 'mid', 'high'] as const;
const HADA_ENTRIES: HadaEntry[] = LEVELS.flatMap((level) => HADA_STEMS[level].map((stem): HadaEntry => ({
  label: `${stem}하다`, level, hada: true, stem,
  tail: new RegExp(NO_NOUN_TAIL.has(stem) ? HADA_TAIL : `(?:${HADA_TAIL}|${NOUN_TAIL})`, 'y'),
})));
const PLAIN_ENTRIES: PlainEntry[] = PLAIN_VERBS.map((verb): PlainEntry => (
  { label: verb.label, level: verb.level, hada: false, pattern: new RegExp(verb.pattern, 'g') }
));
const ENTRIES: readonly VerbEntry[] = [...HADA_ENTRIES, ...PLAIN_ENTRIES];
const isHangul = (char: string): boolean => char >= '가' && char <= '힣';

/** 서술어로 쓰였을 때 핵심 낱말에서 빼는 어간 ("파악한다"의 "파악"). */
export const COGNITIVE_VERB_STEMS: ReadonlySet<string> = new Set(Object.values(HADA_STEMS).flat());

export interface FoundVerb {
  /** 표의 동사 이름 (예: "분석하다", "쓰다") */
  verb: string;
  level: VerbLevel;
  count: number;
}

interface VerbMatch extends VerbEntry { index: number; end: number }

/** 이보다 짧은 글에서는 2-gram 거름망을 만들지 않는다. */
const MIN_FILTER_TEXT_LENGTH = 2000;

/** 정규화한 글에서 표의 동사가 쓰인 자리를 모두 찾는다 (자리 순서). */
function matchVerbs(normalized: string): VerbMatch[] {
  const matches: VerbMatch[] = [];
  // 거름망(128 KB 비트맵)은 긴 글에서만 만든다. 성취기준 문장처럼 짧은 글은 바로 찾는 편이 빠르다.
  const filter = normalized.length >= MIN_FILTER_TEXT_LENGTH ? new PairFilter(normalized) : null;
  for (const entry of HADA_ENTRIES) {
    const { stem, tail } = entry;
    if (filter && !filter.mayContain(stem)) continue;
    for (let at = normalized.indexOf(stem); at !== -1; at = normalized.indexOf(stem, at + stem.length)) {
      // 한 글자 어간(답)은 다른 낱말의 끝 글자와 겹치지 않게 앞이 한글이 아닐 때만 받는다.
      if (stem.length === 1 && at > 0 && isHangul(normalized[at - 1]!)) continue;
      tail.lastIndex = at + stem.length;
      if (tail.test(normalized)) matches.push({ label: entry.label, level: entry.level, hada: true, index: at, end: at + stem.length });
    }
  }
  for (const entry of PLAIN_ENTRIES) {
    for (const match of normalized.matchAll(entry.pattern)) {
      matches.push({ label: entry.label, level: entry.level, hada: false, index: match.index, end: match.index + match[0].length });
    }
  }
  return matches.sort((a, b) => a.index - b.index);
}

/** 글에서 표에 있는 동사를 찾아 동사별 횟수로 돌려준다 (처음 나온 순서). */
export function findVerbs(text: string): FoundVerb[] {
  return findVerbsInNormalized(normalizeText(text));
}

/** findVerbs 와 같되, 이미 normalizeText 를 거친 글을 받는다 (긴 글을 두 번 정규화하지 않으려고). */
export function findVerbsInNormalized(normalized: string): FoundVerb[] {
  const found = new Map<string, FoundVerb>();
  for (const { label, level } of matchVerbs(normalized)) {
    const item = found.get(label);
    found.set(label, item ? { ...item, count: item.count + 1 } : { verb: label, level, count: 1 });
  }
  return [...found.values()];
}

/** 찾은 동사 가운데 가장 높은 묶음. 없으면 null. */
export function highestLevel(verbs: readonly FoundVerb[]): VerbLevel | null {
  let best: VerbLevel | null = null;
  for (const { level } of verbs) if (best === null || LEVEL_RANK[level] > LEVEL_RANK[best]) best = level;
  return best;
}

export const isLowerLevel = (level: VerbLevel, than: VerbLevel): boolean => LEVEL_RANK[level] < LEVEL_RANK[than];

export interface StatementVerbs {
  /** 문장 끝 서술어에 쓰인 표의 동사. 표에 없으면 null */
  final: { verb: string; level: VerbLevel } | null;
  /** 문장의 마지막 어절들 (보여 주기용, 예: "설명할 수 있다") */
  ending: string;
  /** 끝 동사 말고 문장에 나온 표의 동사 */
  others: Array<{ verb: string; level: VerbLevel }>;
}

/** 성취기준 문장의 끝 동사와 그 밖의 동사를 찾는다. */
export function statementVerbs(statement: string): StatementVerbs {
  const normalized = normalizeText(statement).replace(/[.\s]+$/, '');
  const words = normalized.split(/\s+/);
  const ending = words.slice(/수 ?있다$/.test(normalized) ? -3 : -1).join(' ');
  const matches = matchVerbs(normalized);
  const last = matches[matches.length - 1];
  const final = last && (last.hada ? HADA_FINAL : PLAIN_FINAL).test(normalized.slice(last.end)) ? last : null;
  const others = new Map<string, { verb: string; level: VerbLevel }>();
  for (const match of matches) {
    if (match !== final && match.label !== final?.label) others.set(match.label, { verb: match.label, level: match.level });
  }
  return { final: final ? { verb: final.label, level: final.level } : null, ending, others: [...others.values()] };
}

/** 결과에 붙여 보여 주는 동사 표 (해석임을 밝힌다). */
export function verbTableView(): { origin: 'interpretation'; note: string; groups: Record<VerbLevel, { label: string; verbs: string[] }> } {
  const group = (level: VerbLevel): { label: string; verbs: string[] } => ({
    label: VERB_LEVEL_LABELS[level],
    verbs: ENTRIES.filter((entry) => entry.level === level).map((entry) => entry.label),
  });
  return {
    origin: 'interpretation',
    note: '고시가 정한 분류가 아니라 Teachwright 가 묶은 참고용 표입니다 (기억·이해 / 적용·분석 / 평가·창안). 표에 없는 동사(참여한다, 실천한다, 기른다 등)는 비교하지 않습니다.',
    groups: { low: group('low'), mid: group('mid'), high: group('high') },
  };
}
