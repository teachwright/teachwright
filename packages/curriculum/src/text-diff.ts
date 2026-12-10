/** 낱말 단위 차이 (문서 점검에서 성취기준 원문과 글의 문장을 견줄 때 쓴다). */

export interface WordDiff { op: 'same' | 'removed' | 'added'; text: string }

/** 낱말이 너무 많은 글에서 표가 커지지 않게 하는 상한. 넘으면 앞쪽만 견준다. */
const MAX_DIFF_WORDS = 300;

const words = (text: string): string[] => text.split(/\s+/).filter((word) => word !== '').slice(0, MAX_DIFF_WORDS);

/**
 * 공백 기준 낱말 LCS 로 official 에서 written 으로 바뀐 곳을 보인다.
 * 이어지는 같은 종류(same/removed/added)는 한 칸으로 합친다. 같은 입력은 늘 같은 결과.
 */
export function diffWords(official: string, written: string): WordDiff[] {
  const a = words(official);
  const b = words(written);
  const table: number[][] = Array.from({ length: a.length + 1 }, () => new Array<number>(b.length + 1).fill(0));
  for (let i = a.length - 1; i >= 0; i -= 1) {
    for (let j = b.length - 1; j >= 0; j -= 1) {
      table[i]![j] = a[i] === b[j] ? table[i + 1]![j + 1]! + 1 : Math.max(table[i + 1]![j]!, table[i]![j + 1]!);
    }
  }
  const raw: WordDiff[] = [];
  let i = 0;
  let j = 0;
  while (i < a.length || j < b.length) {
    if (i < a.length && j < b.length && a[i] === b[j]) {
      raw.push({ op: 'same', text: a[i]! });
      i += 1;
      j += 1;
    } else if (j >= b.length || (i < a.length && table[i + 1]![j]! >= table[i]![j + 1]!)) {
      raw.push({ op: 'removed', text: a[i]! });
      i += 1;
    } else {
      raw.push({ op: 'added', text: b[j]! });
      j += 1;
    }
  }
  const merged: WordDiff[] = [];
  for (const item of raw) {
    const last = merged[merged.length - 1];
    if (last && last.op === item.op) last.text += ` ${item.text}`;
    else merged.push({ ...item });
  }
  return merged;
}
