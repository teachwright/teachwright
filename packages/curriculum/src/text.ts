const FULLWIDTH_ASCII = /[\uFF01-\uFF5E]/g;

/** 가운뎃점 종류(⋅·･ㆍ∙•)를 하나로 맞추고, 전각 영문·숫자·기호(１, Ａ)를 반각으로 바꾸고, 소문자로 바꾼다. 띄어쓰기는 남긴다. */
export function normalizeText(text: string): string {
  const folded = text.normalize('NFC').toLowerCase().replace(/[⋅･ㆍ∙•]/g, '·');
  return /[\uFF01-\uFF5E]/.test(folded) ? folded.replace(FULLWIDTH_ASCII, (char) => String.fromCharCode(char.charCodeAt(0) - 0xFEE0)) : folded;
}

/** 띄어쓰기와 가운뎃점까지 없앤 비교용 문자열. "지속 가능"과 "지속가능"을 같게 본다. */
export function squash(text: string): string {
  return normalizeText(text).replace(/[\s·]/g, '');
}

/** 코드를 싸는 괄호 쌍 (대괄호는 따로 모두 뗀다). */
const CODE_WRAPPERS: ReadonlyArray<readonly [string, string]> = [['(', ')'], ['<', '>'], ['【', '】'], ['〔', '〕'], ['「', '」'], ['『', '』']];

/**
 * 성취기준 코드에서 대괄호와 공백을 뗀 비교용 문자열. "9과01-01", "［9과01-01］" 도 받는다.
 * 코드 전체를 소괄호·꺾쇠·겹낫표 등으로 싼 꼴("(9과01-01)", "【9과01-01】")도 벗긴다.
 * 짝이 맞지 않는 괄호나 코드 속 괄호("9사(일사)01-01")는 건드리지 않는다 (코드는 괄호로 시작하거나 끝나지 않는다).
 */
export function normalizeCode(code: string): string {
  const plain = code.normalize('NFKC').replace(/[[\]\s]/g, '');
  const wrapper = CODE_WRAPPERS.find(([open, close]) => plain.length > 2 && plain.startsWith(open) && plain.endsWith(close));
  const inner = wrapper ? plain.slice(1, -1) : plain;
  return inner.replace(/[‐‑–—−]/g, '-').toLowerCase();
}

/** 비교용 코드(normalizeCode 를 거친 것)의 "과목 약칭": 학년 숫자 뒤 한글(과 괄호 속 세부 과목). "9과01-01" → "과", "9사(지리)03-02" → "사(지리)". 코드 꼴이 아니면 "". */
export const abbreviationOfCode = (key: string): string => /^\d{1,2}([가-힣]+(?:\([가-힣]+\))?)/.exec(key)?.[1] ?? '';

/**
 * normalizeCode 에서 로마 숫자(Ⅰ·Ⅱ·Ⅲ, NFKC 로 i·ii·iii) 바로 뒤 하이픈을 뺀 비교용 문자열.
 * "12독회Ⅰ-01-01" 과 "12독회Ⅰ01-01" 을 같게 본다. 이 꼴로 찾아도 되는 성취기준은 Curriculum 이 고른다.
 */
export function romanHyphenFreeCode(code: string): string {
  return withoutRomanHyphen(normalizeCode(code));
}

/** 이미 normalizeCode 를 거친 코드에서 로마 숫자 뒤 하이픈을 뺀다 (normalizeCode 를 두 번 하지 않으려고 따로 둔다). */
export function withoutRomanHyphen(normalized: string): string {
  return normalized.replace(/(?<=[ivx])-(?=\d)/g, '');
}

/** "광합성.", "광합성/호흡", "광합성(명반응)"의 문장부호에서 나눈다. 코드("9사(일사)01-01")와 "3.1"은 그대로 둔다. */
function withoutPunctuation(term: string): string[] {
  if (/^\[?\d{1,2}[가-힣]+(?:\(|\d)/.test(term)) {
    const code = term.match(/^\[?\d{1,2}[가-힣]+(?:\([가-힣]+\))?\d*(?:-\d+)*\]?/)?.[0] ?? term;
    const rest = term.slice(code.length);
    return /^[/()!?;:"'“”‘’.]/.test(rest) ? [code, ...withoutPunctuation(rest).filter((part) => squash(part).replace(/[/()!?;:"'“”‘’.]/g, '') !== '')] : [term];
  }
  const parts = term.split(/[/()!?;:"'“”‘’]+|\.(?!\d)/).filter((part) => part !== '');
  return parts.length > 0 ? parts : [term];
}

/** 검색어를 낱말로 나눈다. 비교는 띄어쓰기를 없앤 꼴로 한다. */
export function splitTerms(query: string): string[] {
  const terms = normalizeText(query).split(/[\s,]+/).flatMap(withoutPunctuation).map(squash).filter((term) => term !== '');
  return [...new Set(terms)];
}

export function countOccurrences(haystack: string, needle: string): number {
  if (needle === '') return 0;
  let count = 0;
  let from = haystack.indexOf(needle);
  while (from !== -1) {
    count += 1;
    from = haystack.indexOf(needle, from + needle.length);
  }
  return count;
}

const PAIR_FILTER_BITS = 1 << 20;

/**
 * 글에 어떤 말이 "없음"을 빠르게 아는 거름망. 글의 글자 2-gram 을 비트맵에 적어 두고,
 * 찾을 말의 2-gram 이 하나라도 적혀 있지 않으면 글을 훑지 않고 없다고 답한다.
 * mayContain 이 true 여도 실제로 있다는 뜻은 아니다 (해시가 겹칠 수 있다). 그때는 includes·indexOf 로 확인한다.
 */
export class PairFilter {
  private readonly bits = new Uint8Array(PAIR_FILTER_BITS >> 3);

  constructor(text: string) {
    for (let at = 0; at + 1 < text.length; at += 1) {
      const slot = PairFilter.slot(text.charCodeAt(at), text.charCodeAt(at + 1));
      this.bits[slot >> 3]! |= 1 << (slot & 7);
    }
  }

  private static slot(first: number, second: number): number {
    return (Math.imul(first, 40503) ^ second) & (PAIR_FILTER_BITS - 1);
  }

  /** 두 글자 이상인 말이 글에 있을 수 있는지. 한 글자 말은 거를 수 없어 늘 true 다. */
  mayContain(needle: string): boolean {
    for (let at = 0; at + 1 < needle.length; at += 1) {
      const slot = PairFilter.slot(needle.charCodeAt(at), needle.charCodeAt(at + 1));
      if ((this.bits[slot >> 3]! & (1 << (slot & 7))) === 0) return false;
    }
    return true;
  }
}
