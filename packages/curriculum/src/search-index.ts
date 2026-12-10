/**
 * 글자 위치 역색인. 문서(글) 여러 개를 구분 글자로 이어 붙인 긴 글 하나로 보고,
 * 글자 하나와 글자 두 개(2-gram)가 나오는 위치를 미리 모아 둔다.
 *
 * 찾을 말이 나오는 곳은 "그 말 안에서 가장 드문 2-gram 의 위치"들 중에서만 확인하면 되므로,
 * 요청 때 모든 글을 훑지 않는다. 확인은 startsWith 로 하고, 겹치지 않게 앞에서부터 센다.
 * 그래서 결과(문서마다 나온 횟수)는 문서마다 indexOf 로 센 것(countOccurrences)과 똑같다.
 *
 * 만들 때는 해시 맵 없이 계수 정렬만 쓴다 (글자 종류가 많지 않아 빠르다).
 * 비교 단위는 indexOf 와 같은 UTF-16 코드 단위다.
 */
import { countOccurrences } from './text.js';

/** 이어 붙일 때 쓰는 구분 글자. 찾을 말에 이 글자가 있으면 색인을 쓰지 않고 하나씩 센다. */
const SEPARATOR = '\u0000';
const SEPARATOR_CODE = 0;
const CODE_UNITS = 0x10000;

/** 문서 범위 안에서 찾은 결과를 담을 곳. 크기는 문서 수 이상이어야 한다. */
export interface CountBuffers {
  docs: Int32Array;
  counts: Int32Array;
}

/** 정렬된 배열 list[from..to) 에서 value 이상인 첫 자리. */
function lowerBound(list: Int32Array, from: number, to: number, value: number): number {
  let low = from;
  let high = to;
  while (low < high) {
    const middle = (low + high) >>> 1;
    if (list[middle]! < value) low = middle + 1;
    else high = middle;
  }
  return low;
}

/** positions 를 keys[position] 으로 안정 계수 정렬한다. 같은 열쇠 안에서는 원래 순서가 남는다. */
function countingSort(positions: Int32Array, keys: Int32Array, bucketCount: number): { sorted: Int32Array; starts: Int32Array } {
  const starts = new Int32Array(bucketCount + 1);
  for (let index = 0; index < positions.length; index += 1) starts[keys[positions[index]!]! + 1]! += 1;
  for (let bucket = 0; bucket < bucketCount; bucket += 1) starts[bucket + 1]! += starts[bucket]!;
  const next = starts.slice(0, bucketCount);
  const sorted = new Int32Array(positions.length);
  for (let index = 0; index < positions.length; index += 1) {
    const position = positions[index]!;
    sorted[next[keys[position]!]!++] = position;
  }
  return { sorted, starts };
}

export class TextIndex {
  /** 문서 수. */
  readonly size: number;
  private readonly texts: readonly string[];
  private readonly joined: string;
  /** 문서마다 이어 붙인 글에서 시작하는 위치. 마지막에 끝 위치를 하나 더 둔다. */
  private readonly starts: Int32Array;
  /** 코드 단위 → 촘촘한 글자 번호 (없으면 -1). */
  private readonly dense: Int32Array;
  private readonly charStarts: Int32Array;
  private readonly charPositions: Int32Array;
  /** 2-gram 번호(첫 글자 번호 × 글자 종류 수 + 둘째 글자 번호), 오름차순. */
  private readonly pairKeys: Int32Array;
  private readonly pairStarts: Int32Array;
  private readonly pairPositions: Int32Array;
  private readonly alphabet: number;

  constructor(texts: readonly string[]) {
    this.texts = texts;
    this.size = texts.length;
    const joined = texts.join(SEPARATOR);
    this.joined = joined;
    this.starts = new Int32Array(texts.length + 1);
    let offset = 0;
    texts.forEach((text, doc) => { this.starts[doc] = offset; offset += text.length + 1; });
    this.starts[texts.length] = offset;

    // 글자 번호 매기기
    const dense = new Int32Array(CODE_UNITS).fill(-1);
    const ids = new Int32Array(joined.length);
    let alphabet = 0;
    let charCount = 0;
    for (let at = 0; at < joined.length; at += 1) {
      const code = joined.charCodeAt(at);
      if (code === SEPARATOR_CODE) { ids[at] = -1; continue; }
      if (dense[code] === -1) dense[code] = alphabet++;
      ids[at] = dense[code]!;
      charCount += 1;
    }
    this.dense = dense;
    this.alphabet = alphabet;

    // 글자 하나: 글자 번호로 정렬 (같은 글자 안에서는 위치 순서)
    const charPositions = new Int32Array(charCount);
    const pairCandidates = new Int32Array(charCount);
    let pairCount = 0;
    for (let at = 0, filled = 0; at < joined.length; at += 1) {
      if (ids[at] === -1) continue;
      charPositions[filled++] = at;
      if (at + 1 < joined.length && ids[at + 1] !== -1) pairCandidates[pairCount++] = at;
    }
    const chars = countingSort(charPositions, ids, alphabet);
    this.charPositions = chars.sorted;
    this.charStarts = chars.starts;

    // 글자 두 개: 둘째 글자로 한 번, 첫 글자로 한 번 안정 정렬하면 (첫, 둘째, 위치) 순서가 된다.
    const pairs = pairCandidates.subarray(0, pairCount);
    const second = new Int32Array(joined.length);
    for (let index = 0; index < pairs.length; index += 1) second[pairs[index]!] = ids[pairs[index]! + 1]!;
    const bySecond = countingSort(pairs, second, alphabet).sorted;
    const byFirst = countingSort(bySecond, ids, alphabet).sorted;
    this.pairPositions = byFirst;
    const keys: number[] = [];
    const keyStarts: number[] = [];
    let previous = -1;
    for (let index = 0; index < byFirst.length; index += 1) {
      const at = byFirst[index]!;
      const key = ids[at]! * alphabet + second[at]!;
      if (key !== previous) { keys.push(key); keyStarts.push(index); previous = key; }
    }
    keyStarts.push(byFirst.length);
    this.pairKeys = Int32Array.from(keys);
    this.pairStarts = Int32Array.from(keyStarts);
  }

  /** 버퍼를 만든다 (검색마다 새로 만들지 않고 다시 쓰려고). */
  createBuffers(): CountBuffers {
    return { docs: new Int32Array(this.size), counts: new Int32Array(this.size) };
  }

  /**
   * 문서 [fromDoc, toDoc) 가운데 needle 이 든 문서와 겹치지 않게 센 횟수를 문서 번호 순서로 buffers 에 담고,
   * 담은 개수를 돌려준다. 결과는 문서마다 countOccurrences(글, needle) 를 부른 것과 같다.
   */
  count(needle: string, fromDoc: number, toDoc: number, buffers: CountBuffers): number {
    if (needle === '' || fromDoc >= toDoc) return 0;
    if (needle.includes(SEPARATOR)) return this.countSlowly(needle, fromDoc, toDoc, buffers);
    const postings = this.rarestPostings(needle);
    if (!postings) return 0;
    const { list, begin, end, shift } = postings;
    const { joined, starts } = this;
    const length = needle.length;
    const rangeStart = starts[fromDoc]!;
    const rangeEnd = starts[toDoc]!;
    let found = 0;
    let doc = fromDoc;
    let current = -1;
    let count = 0;
    let lastEnd = -1;
    for (let index = lowerBound(list, begin, end, rangeStart + shift); index < end; index += 1) {
      const start = list[index]! - shift;
      if (start >= rangeEnd) break;
      if (length > 1 && !joined.startsWith(needle, start)) continue;
      while (starts[doc + 1]! <= start) doc += 1;
      if (doc !== current) {
        if (count > 0) { buffers.docs[found] = current; buffers.counts[found] = count; found += 1; }
        current = doc;
        count = 0;
        lastEnd = -1;
      }
      if (start >= lastEnd) { count += 1; lastEnd = start + length; }
    }
    if (count > 0) { buffers.docs[found] = current; buffers.counts[found] = count; found += 1; }
    return found;
  }

  private countSlowly(needle: string, fromDoc: number, toDoc: number, buffers: CountBuffers): number {
    let found = 0;
    for (let doc = fromDoc; doc < toDoc; doc += 1) {
      const count = countOccurrences(this.texts[doc]!, needle);
      if (count > 0) { buffers.docs[found] = doc; buffers.counts[found] = count; found += 1; }
    }
    return found;
  }

  /** needle 안에서 위치 목록이 가장 짧은 글자(한 글자면) 또는 2-gram 의 목록 범위와, needle 안에서 그 자리. */
  private rarestPostings(needle: string): { list: Int32Array; begin: number; end: number; shift: number } | null {
    const first = this.dense[needle.charCodeAt(0)]!;
    if (first === -1) return null;
    if (needle.length === 1) return { list: this.charPositions, begin: this.charStarts[first]!, end: this.charStarts[first + 1]!, shift: 0 };
    let best: { begin: number; end: number; shift: number } | null = null;
    let left = first;
    for (let at = 0; at + 1 < needle.length; at += 1) {
      const right = this.dense[needle.charCodeAt(at + 1)]!;
      if (right === -1) return null;
      const key = left * this.alphabet + right;
      const slot = lowerBound(this.pairKeys, 0, this.pairKeys.length, key);
      if (slot >= this.pairKeys.length || this.pairKeys[slot] !== key) return null;
      const begin = this.pairStarts[slot]!;
      const end = this.pairStarts[slot + 1]!;
      if (!best || end - begin < best.end - best.begin) best = { begin, end, shift: at };
      left = right;
    }
    return best && { list: this.pairPositions, ...best };
  }
}
