/**
 * 글 속 성취기준 코드 찾기 (check_document·check_alignment 가 함께 쓴다).
 *
 * - 괄호: [ ［ ( （ 【 〔 < ＜ 〈 《 「 『 로 싼 것은 데이터에 없어도 코드로 본다 (없는 코드 신호).
 * - 전각 글자(１０, －, ［)는 반각으로 바꿔서 찾는다. NFKC 와 같은 효과지만 글자 수를 바꾸지 않아
 *   줄 안 위치(코드 뒤 문장 자르기)가 그대로다. NFKC 를 줄 전체에 쓰면 Ⅰ→I, ㄱ(호환 자모)→ᄀ 처럼 글이 바뀌고 길이도 달라진다.
 * - 괄호 안 공백("[ 9과 01-01 ]")도 받는다. 괄호 없이 띄어 쓴 꼴은 데이터에 있는 코드일 때만 본다.
 * - 괄호 없는 코드는 데이터에 있으면 코드로 본다. 데이터에 없어도 학년이 2·4·6·9·10·12 이고 붙여 썼고
 *   "학기·학년" 같은 말이 아니면 코드로 본다 (2015 개정 코드를 괄호 없이 적은 경우를 잡으려고).
 */
import { normalizeCode } from './text.js';

/** 성취기준 코드 꼴 (괄호 없이). 예: 9과01-01, 10한사1-01-03, 9사(일사)01-01, 12미적Ⅰ-01-01, 9과 01-01 */
export const CODE_PATTERN = /(?<![0-9A-Za-z가-힣])\d{1,2}[가-힣]{1,3}(?:\([가-힣]{1,3}\))?(?:[ⅠⅡⅢI]{1,3}|\d)? ?[-‐‑–—−﹣]? ?\d{2} ?[-‐‑–—−﹣] ?\d{2}(?!\d)/g;
export const OPEN_BRACKETS = '[(【〔<〈《「『';
/** 코드 뒤 문장 앞에서 떼어 낼 닫는 괄호 */
export const CLOSE_BRACKETS = '\\]）)>】〕〉》」』';

const CODE_GRADES = new Set(['2', '4', '6', '9', '10', '12']);
/** 학년 뒤에 붙어도 과목 약칭이 아닌 말 (일정·번호 표기). */
const NOT_SUBJECTS = new Set(['학년', '학기', '반', '번', '차시', '교시', '월', '일', '주', '쪽', '호', '회', '분', '장', '절', '단원', '모둠', '조']);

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
  bracketed: boolean;
}

/** foldWidth 를 거친 글에서 코드 꼴을 차례로 찾는다. */
export function* codeMatches(folded: string): Generator<CodeMatch> {
  for (const match of folded.matchAll(CODE_PATTERN)) {
    let before = match.index - 1;
    while (before >= 0 && folded[before] === ' ') before -= 1;
    const bracketed = before >= 0 && OPEN_BRACKETS.includes(folded[before]!);
    yield {
      raw: match[0], compact: match[0].replace(/ /g, ''), start: bracketed ? before : match.index,
      end: match.index + match[0].length, bracketed,
    };
  }
}

/** 데이터에 없는 코드를 코드로 볼지 (괄호로 쌌거나, 괄호 없이 붙여 쓴 그럴듯한 코드). */
export function acceptsUnknown(match: CodeMatch): boolean {
  if (match.bracketed) return true;
  if (match.raw !== match.compact) return false;
  const head = /^(\d{1,2})([가-힣]+)/.exec(match.compact);
  return head !== null && CODE_GRADES.has(head[1]!) && !NOT_SUBJECTS.has(head[2]!);
}

export const codeKey = (match: CodeMatch): string => normalizeCode(match.compact);
