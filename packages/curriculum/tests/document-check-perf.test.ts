import { beforeAll, describe, expect, it } from 'vitest';

import { Curriculum, MAX_DOCUMENT_TEXT_CHARS, checkDocument, loadCurriculum } from '../src/index.js';
import type { Standard } from '../src/types.js';

/*
 * 원격 서버(Cloudflare Worker 무료)는 요청 하나에 CPU 10ms 를 준다. 이 PC 에서 고친 뒤 최악의 글이 약 10~20ms 이므로,
 * 시험 기준은 다른 PC·동시 실행·vitest 부담을 감안해 넉넉히 50ms 로 둔다 (고치기 전에는 없는 코드 많은 글이 약 10초였다).
 * 한 번 잰 값은 흔들리므로 데운 뒤 다섯 번 재어 가운데 값을 본다.
 */
const BUDGET_MS = 50;
const RUNS = 5;

let curriculum: Curriculum;
let standards: Standard[];
beforeAll(() => {
  curriculum = loadCurriculum();
  standards = [];
  for (const subject of curriculum.listSubjects()) for (const area of curriculum.getSubject(subject.id)?.areas ?? []) standards.push(...area.standards);
  checkDocument(curriculum, { text: '[9과12-01]' });
});

function medianMs(text: string): number {
  checkDocument(curriculum, { text });
  const times: number[] = [];
  for (let run = 0; run < RUNS; run += 1) {
    const start = performance.now();
    checkDocument(curriculum, { text });
    times.push(performance.now() - start);
  }
  return times.sort((x, y) => x - y)[Math.floor(RUNS / 2)]!;
}

function fill(line: (index: number) => string): string {
  let text = '';
  for (let index = 0; text.length < MAX_DOCUMENT_TEXT_CHARS - 100; index += 1) text += line(index);
  return text.slice(0, MAX_DOCUMENT_TEXT_CHARS);
}

const pad = (value: number): string => String(value).padStart(2, '0');

describe('checkDocument: 6만 자 글의 실행 시간', () => {
  it('없는 코드가 수천 개인 글 (앞부분이 있는 약칭)', () => {
    const text = fill((index) => `[9과${pad(index % 100)}-${pad(Math.floor(index / 100) % 100)}]\n`);
    const result = checkDocument(curriculum, { text });
    expect(result.summary.errors).toBeGreaterThan(1000);
    expect(medianMs(text)).toBeLessThan(BUDGET_MS);
  });

  it('없는 코드가 수천 개인 글 (없는 약칭)', () => {
    const text = fill((index) => `[9힣힣${pad(index % 100)}-${pad(Math.floor(index / 100) % 100)}]`);
    expect(medianMs(text)).toBeLessThan(BUDGET_MS);
  });

  it('실제 성취기준 470곳의 문장을 고친 글', () => {
    const text = fill((index) => {
      const standard = standards[(index * 7) % standards.length]!;
      return `[${standard.code}] ${standard.statement.replace(/한다\.$/, '하는 활동을 한다.')}\n`;
    });
    expect(checkDocument(curriculum, { text }).findings.length).toBeGreaterThan(400);
    expect(medianMs(text)).toBeLessThan(BUDGET_MS);
  });

  it('같은 코드가 수천 번 나오는 글', () => {
    const text = fill(() => '[10한사1-01-03] 가나다라마바사아자차카타.\n');
    expect(medianMs(text)).toBeLessThan(BUDGET_MS);
  });
});

describe('checkDocument: 없는 코드의 비슷한 코드 제안 상한', () => {
  it('앞 30개에만 제안을 붙이고 나머지는 제안 없이 알린다', () => {
    const text = Array.from({ length: 40 }, (_, index) => `[9과${pad(index + 30)}-01]`).join('\n');
    const unknown = checkDocument(curriculum, { text }).findings.filter((item) => item.kind === 'unknown_code');
    expect(unknown).toHaveLength(40);
    expect(unknown.slice(0, 30).every((item) => (item.suggestions ?? []).length > 0)).toBe(true);
    expect(unknown.slice(30).every((item) => (item.suggestions ?? []).length === 0)).toBe(true);
    expect(unknown[35]!.message).toContain('비슷한 코드는 앞 30개');
  });
});
