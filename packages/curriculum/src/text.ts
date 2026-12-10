/** 가운뎃점 종류(⋅·･ㆍ∙•)를 하나로 맞추고 소문자로 바꾼다. 띄어쓰기는 남긴다. */
export function normalizeText(text: string): string {
  return text.normalize('NFC').toLowerCase().replace(/[⋅･ㆍ∙•]/g, '·');
}

/** 띄어쓰기와 가운뎃점까지 없앤 비교용 문자열. "지속 가능"과 "지속가능"을 같게 본다. */
export function squash(text: string): string {
  return normalizeText(text).replace(/[\s·]/g, '');
}

/** 성취기준 코드에서 대괄호와 공백을 뗀 비교용 문자열. "9과01-01", "［9과01-01］" 도 받는다. */
export function normalizeCode(code: string): string {
  return code.normalize('NFKC').replace(/[[\]\s]/g, '').replace(/[‐‑–—−]/g, '-').toLowerCase();
}

/** 검색어를 낱말로 나눈다. 비교는 띄어쓰기를 없앤 꼴로 한다. */
export function splitTerms(query: string): string[] {
  const terms = normalizeText(query).split(/[\s,]+/).map(squash).filter((term) => term !== '');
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
