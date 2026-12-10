/**
 * 글 속 성취기준 코드 찾기 (check_document·check_alignment 가 함께 쓴다).
 *
 * - 대괄호 [ ［ 로 싼 것은 데이터에 없어도 코드로 본다 (없는 코드 신호). 다른 괄호 ( （ 【 〔 < ＜ 〈 《 「 『 로 싼 것은
 *   학년 뒤 말이 "월·쪽·번·학년·장" 같은 일정·번호 말이 아닐 때만 본다 ("기간(12월 01-05)", "(2쪽 01-02)" 오탐 막기).
 * - 전각 글자(１０, －, ［)는 반각으로 바꿔서 찾는다. NFKC 와 같은 효과지만 글자 수를 바꾸지 않아
 *   줄 안 위치(코드 뒤 문장 자르기)가 그대로다. NFKC 를 줄 전체에 쓰면 Ⅰ→I, ㄱ(호환 자모)→ᄀ 처럼 글이 바뀌고 길이도 달라진다.
 * - 괄호 안 공백("[ 9과 01-01 ]")도 받는다. 괄호 없이 띄어 쓴 꼴은 데이터에 있는 코드일 때만 본다.
 * - 괄호 없는 코드는 데이터에 있으면 코드로 본다. 데이터에 없으면 붙여 썼고 "학년+과목 약칭"이 데이터(2022)의
 *   약칭이나 2015 개정 약칭(SUBJECT_PREFIXES_2015)일 때만 본다 ("10과01-02쪽", "2단계01-02" 오탐 막기).
 */
import type { Curriculum } from './curriculum.js';
import { normalizeCode } from './text.js';

/** 성취기준 코드 꼴 (괄호 없이). 예: 9과01-01, 10한사1-01-03, 9사(일사)01-01, 12미적Ⅰ-01-01, 9과 01-01 */
export const CODE_PATTERN = /(?<![0-9A-Za-z가-힣])\d{1,2}[가-힣]{1,3}(?:\([가-힣]{1,3}\))?(?:[ⅠⅡⅢI]{1,3}|\d)? ?[-‐‑–—−﹣]? ?\d{2} ?[-‐‑–—−﹣] ?\d{2}(?!\d)/g;
export const OPEN_BRACKETS = '[(【〔<〈《「『';
/** 코드 뒤 문장 앞에서 떼어 낼 닫는 괄호 */
export const CLOSE_BRACKETS = '\\]）)>】〕〉》」』';

/** 학년 뒤에 붙어도 과목 약칭이 아닌 말 (일정·번호 표기). 대괄호가 아닌 괄호 안 코드 꼴에 쓴다. */
const NOT_SUBJECTS = new Set(['학년', '학기', '반', '번', '차시', '교시', '월', '일', '주', '주차', '쪽', '호', '층', '회', '분', '분기',
  '장', '절', '단원', '단계', '모둠', '조', '개', '세트', '대', '명', '권', '면', '줄', '번째']);

/**
 * 2015 개정 교육과정(교육부 고시 제2015-74호와 그 뒤 고시) 성취기준 코드의 "학년+과목 약칭".
 * 2015 데이터가 저장소에 없어 상수로 둔다. 과목별 교육과정 문서의 성취기준 코드 머리([9역01-01], [12언매01-01] 등)를
 * 옮겨 적은 것이며 모든 과목을 다 담지는 않는다 (빠진 약칭은 괄호 없는 꼴만 못 잡고, 대괄호로 쓴 코드는 그대로 잡는다).
 * Ⅰ·Ⅱ 는 약칭에 넣지 않는다 (12수Ⅰ → 12수).
 */
export const SUBJECT_PREFIXES_2015: ReadonlySet<string> = new Set([
  // 초등학교 (2·4·6 은 학년군 끝 학년)
  '2국', '2수', '2바', '2슬', '2즐', '4국', '4수', '4사', '4과', '4도', '4체', '4음', '4미', '4영',
  '6국', '6수', '6사', '6과', '6도', '6실', '6체', '6음', '6미', '6영',
  // 중학교
  '9국', '9수', '9사', '9역', '9도', '9과', '9기가', '9정', '9체', '9음', '9미', '9영', '9한', '9환', '9보', '9진',
  '9독', '9프', '9스', '9중', '9일', '9러', '9아', '9베',
  // 고등학교 공통 과목
  '10국', '10수', '10영', '10통사', '10통과', '10과탐', '10한사',
  // 고등학교 선택 과목
  '12화작', '12독서', '12언매', '12문학', '12실국', '12심국', '12고전',
  '12수', '12미적', '12확통', '12실수', '12기하', '12경수', '12수과', '12기수',
  '12영', '12영회', '12영독작', '12실영', '12진영', '12영문', '12기영',
  '12한지', '12세지', '12세사', '12동사', '12경제', '12정법', '12사문', '12생윤', '12윤사', '12여지', '12사탐', '12고윤',
  '12물리', '12화학', '12생과', '12지과', '12과사', '12생활', '12융과',
  '12체육', '12운건', '12스생', '12체탐', '12음', '12음연', '12음감', '12미', '12미창', '12미감',
  '12기가', '12정보', '12농생', '12공학', '12창경', '12가과', '12지재',
  '12독', '12프', '12스', '12중', '12일', '12러', '12아', '12베', '12한문',
  '12철학', '12논리', '12심리', '12교육', '12종교', '12진로', '12보건', '12환경', '12실경', '12논술',
]);

/** 전각 ASCII(！~～)와 전각 공백을 반각으로. 글자 수는 그대로다. */
export function foldWidth(text: string): string {
  return text.replace(/[！-～　]/g, (char) => (char === '　' ? ' ' : String.fromCharCode(char.charCodeAt(0) - 0xfee0)));
}

export interface CodeMatch {
  /** 찾은 코드 글자열 (공백 그대로) */
  raw: string;
  /** 공백을 뺀 코드 (없는 코드를 보일 때 쓴다) */
  compact: string;
  /** 여는 괄호 위치 (괄호가 없으면 코드 시작) */
  start: number;
  end: number;
  /** 괄호(어떤 종류든)로 쌌는지 */
  bracketed: boolean;
  /** 대괄호 [ ［ 로 쌌는지 (가장 강한 코드 신호) */
  squareBracket: boolean;
}

/** foldWidth 를 거친 글에서 코드 꼴을 차례로 찾는다. */
export function* codeMatches(folded: string): Generator<CodeMatch> {
  for (const match of folded.matchAll(CODE_PATTERN)) {
    let before = match.index - 1;
    while (before >= 0 && folded[before] === ' ') before -= 1;
    const bracketed = before >= 0 && OPEN_BRACKETS.includes(folded[before]!);
    yield {
      raw: match[0], compact: match[0].replace(/ /g, ''), start: bracketed ? before : match.index,
      end: match.index + match[0].length, bracketed, squareBracket: bracketed && folded[before] === '[',
    };
  }
}

/** 코드 머리 "학년+과목 약칭" (괄호 속 세부 과목과 Ⅰ·Ⅱ 는 뺀다). 예: 9사(일사)01-01 → 9사, 12미적Ⅰ-01-01 → 12미적 */
const prefixOf = (code: string): string => /^\d{1,2}[가-힣]+/.exec(code)?.[0] ?? '';

const prefixCache = new WeakMap<Curriculum, ReadonlySet<string>>();

/** 데이터(2022)의 "학년+과목 약칭"과 2015 개정 약칭을 합친 목록 (처음 부를 때 한 번 만든다). */
export function knownPrefixes(curriculum: Curriculum): ReadonlySet<string> {
  const cached = prefixCache.get(curriculum);
  if (cached) return cached;
  const prefixes = new Set(SUBJECT_PREFIXES_2015);
  for (const subject of curriculum.listSubjects()) {
    for (const area of curriculum.getSubject(subject.id)?.areas ?? []) {
      for (const { code } of area.standards) {
        const prefix = prefixOf(normalizeCode(code));
        if (prefix !== '') prefixes.add(prefix);
      }
    }
  }
  prefixCache.set(curriculum, prefixes);
  return prefixes;
}

/**
 * 데이터에 없는 코드를 코드로 볼지. 대괄호로 쌌으면 본다. 다른 괄호로 쌌으면 학년 뒤 말이 일정·번호 말이 아닐 때,
 * 괄호 없이 붙여 썼으면 "학년+과목 약칭"이 알려진 약칭(prefixes)일 때만 본다.
 */
export function acceptsUnknown(match: CodeMatch, prefixes: ReadonlySet<string>): boolean {
  if (match.squareBracket) return true;
  const head = /^(\d{1,2})([가-힣]+)/.exec(match.compact);
  if (head === null) return false;
  if (match.bracketed) return !NOT_SUBJECTS.has(head[2]!);
  return match.raw === match.compact && prefixes.has(head[0]);
}

export const codeKey = (match: CodeMatch): string => normalizeCode(match.compact);
