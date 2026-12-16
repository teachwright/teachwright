/** 줄바꿈 대신 들어온 글자 "\n": 파이썬 real_newlines 와 같은 자료, 네 도구의 본문, 도구 설명. */
import { readFileSync } from 'node:fs';
import { inflateRawSync } from 'node:zlib';

import { describe, expect, it } from 'vitest';

import { HWPX_DOCUMENTS } from '../src/hwpx/documents.js';
import { realNewlines } from '../src/hwpx/newlines.js';
import { crc32 } from '../src/hwpx/zip.js';
import { hwpxTools, type HwpxFileStore } from '../src/hwpx/tool.js';

const cases = JSON.parse(readFileSync(new URL('./fixtures/hwpx-newlines.json', import.meta.url), 'utf8')) as { name: string; input: string; output: string }[];

/** zip 을 읽어 항목 이름·압축 방식·내용을 돌려준다 (중앙 목록 기준). */
function readZip(bytes: Uint8Array): { name: string; method: number; data: Buffer }[] {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const end = bytes.length - 22;
  expect(view.getUint32(end, true)).toBe(0x06054b50);
  const count = view.getUint16(end + 10, true);
  let at = view.getUint32(end + 16, true);
  const out = [];
  for (let i = 0; i < count; i += 1) {
    expect(view.getUint32(at, true)).toBe(0x02014b50);
    const method = view.getUint16(at + 10, true);
    const crc = view.getUint32(at + 16, true);
    const packed = view.getUint32(at + 20, true);
    const nameLength = view.getUint16(at + 28, true);
    const local = view.getUint32(at + 42, true);
    const name = new TextDecoder().decode(bytes.subarray(at + 46, at + 46 + nameLength));
    const localName = view.getUint16(local + 26, true) + view.getUint16(local + 28, true);
    const body = Buffer.from(bytes.subarray(local + 30 + localName, local + 30 + localName + packed));
    const data = method === 0 ? body : inflateRawSync(body);
    expect(crc32(data)).toBe(crc);
    out.push({ name, method, data });
    at += 46 + nameLength;
  }
  return out;
}

async function sectionOf(index: number, input: object): Promise<string> {
  let bytes: Uint8Array = new Uint8Array();
  const store: HwpxFileStore = { put: async (_key, value) => { bytes = value; }, getWithMetadata: async () => ({ value: null, metadata: null }) };
  const made = await hwpxTools(store, 'https://example.test')[index]!.call(input);
  expect(made.isError, JSON.stringify(made.content)).toBeFalsy();
  return readZip(bytes).find((entry) => entry.name === 'Contents/section0.xml')!.data.toString('utf8');
}

describe('글자 \\n 을 줄바꿈으로', () => {
  for (const { name, input, output } of cases) it(name, () => expect(realNewlines({ a: [input] })).toEqual({ a: [output] }));

  const T = '첫 줄\\n둘째 줄';
  const step = { content: '내용', teacher: T, student: T, materials: T, time: "5'" };
  const inputs: [string, number, object][] = [
    ['학습지 문단·표 칸', 0, { title: '학습지', blocks: [{ type: 'paragraph', text: T }, { type: 'table', header: ['가'], rows: [[T]] }] }],
    ['지도안 교사·학생·자료 칸', 2, { title: '지도안', subject: '과학', unit: '광합성', stages: [{ name: '도입', steps: [step] }, { name: '전개', steps: [step] }, { name: '정리', steps: [step] }] }],
    ['시험지 지문', 3, { title: '평가', subject: '과학', items: [{ stem: T, points: 4, box: [T], choices: ['가', '나'], answer: 1 }] }],
  ];
  for (const [name, index, input] of inputs) {
    it(name, async () => {
      const typed = await sectionOf(index, input);
      expect(typed).not.toContain('＼n');
      expect(typed).toContain('둘째 줄');
      expect(typed).toBe(await sectionOf(index, JSON.parse(JSON.stringify(input).replaceAll('\\\\n', '\\n')) as object));
    });
  }

  it('도구 설명에 글자 \\n 이 보이지 않는다', () => {
    for (const doc of HWPX_DOCUMENTS) expect(JSON.stringify([doc.description, doc.inputSchema])).not.toContain('\\\\n');
  });
});
