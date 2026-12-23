import { readFileSync } from 'node:fs';
import { inflateRawSync } from 'node:zlib';

import { describe, expect, it } from 'vitest';

import { bundledCurriculum } from '../src/data.js';
import { MCP_PATH, createRemoteHandler } from '../src/handler.js';
import { HwpxInputError, buildSection, buildWorksheetHwpx, parseWorksheetSpec } from '../src/hwpx/build.js';
import { LINK_TTL_MS, TOOL_NAME, dailyResetText, hwpxTool, hwpxTools, safeFileName, serveHwpxFile, type FileMeta, type HwpxFileStore, type StoredFile } from '../src/hwpx/tool.js';
import { FixedWindowLimiter, HWPX_RATE_RULES, HwpxRateLimits } from '../src/hwpx/limit.js';
import { crc32 } from '../src/hwpx/zip.js';

const fixture = (name: string): string => readFileSync(new URL(`./fixtures/${name}`, import.meta.url), 'utf8');
const SPEC = JSON.parse(fixture('hwpx-worksheet.json')) as unknown;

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

/** 시험용 보관소 (KV 대신 메모리). failPut 이면 KV 일일 쓰기 한도를 넘은 것처럼 put 이 실패한다. */
function memoryStore(failPut = false): HwpxFileStore & { files: Map<string, { bytes: Uint8Array; meta: FileMeta; ttl: number }> } {
  const files = new Map<string, { bytes: Uint8Array; meta: FileMeta; ttl: number }>();
  return {
    files,
    async put(key, value, options) {
      if (failPut) throw new Error('KV put() limit exceeded for the day.');
      files.set(key, { bytes: value, meta: options.metadata, ttl: options.expirationTtl });
    },
    async getWithMetadata(key): Promise<StoredFile> {
      const file = files.get(key);
      return file ? { value: new Blob([file.bytes]).stream(), metadata: file.meta } : { value: null, metadata: null };
    },
  };
}

describe('hwpx 생성기 (JS)', () => {
  it('파이썬 생성기(make_hwpx.py)와 같은 본문과 미리 보기 글을 만든다', () => {
    const { section, preview } = buildSection(parseWorksheetSpec(SPEC));
    expect(section).toBe(fixture('hwpx-worksheet.section0.xml'));
    // 줄바꿈은 저장소 설정(autocrlf)에 따라 바뀔 수 있어 맞춰 비교한다
    expect(`${preview}\r\n`.replace(/\r\n/g, '\n')).toBe(fixture('hwpx-worksheet.preview.txt').replace(/\r\n/g, '\n'));
  });

  it('mimetype 을 맨 앞에 압축 없이 두고, 모든 항목의 CRC 가 맞는 zip 을 만든다', async () => {
    const entries = readZip(await buildWorksheetHwpx(parseWorksheetSpec(SPEC), new Date('2026-12-13T09:00:00Z')));
    expect(entries[0]).toMatchObject({ name: 'mimetype', method: 0 });
    expect(entries[0]?.data.toString()).toBe('application/hwp+zip');
    const names = entries.map((entry) => entry.name);
    expect(names).toEqual(expect.arrayContaining(['Contents/header.xml', 'Contents/section0.xml', 'Contents/content.hpf', 'META-INF/manifest.xml']));
    const hpf = entries.find((entry) => entry.name === 'Contents/content.hpf')?.data.toString() ?? '';
    expect(hpf).toContain('<opf:title>광합성 탐구 학습지</opf:title>');
    expect(hpf).toContain('2026-12-13T09:00:00Z');
    expect(hpf).toContain('2026년 12월 13일 일요일 오후 6:00:00');
    expect(hpf).not.toContain('synthetic-fixture-author');
  });

  it('XML 에 넣을 수 없는 글자를 지우고 꺾쇠·앰퍼샌드를 바꿔 넣는다', () => {
    const { section } = buildSection(parseWorksheetSpec({ blocks: [{ type: 'paragraph', text: 'a<b>&c\u0001d\\e' }] }));
    expect(section).toContain('a&lt;b&gt;&amp;cd＼e');
    expect(section).not.toContain('\u0001');
  });

  it.each([
    [{}, 'blocks'],
    [{ blocks: [] }, 'blocks'],
    [{ blocks: [{ type: 'image' }] }, 'type'],
    [{ blocks: [{ type: 'table', rows: [['a', 'b'], ['c']] }] }, '칸 수'],
    [{ blocks: [{ type: 'table', rows: [['a']], widths: [1, 2] }] }, 'widths'],
    [{ blocks: [{ type: 'answer_box', lines: 99 }] }, 'lines'],
    [{ blocks: [{ type: 'paragraph', text: 'x'.repeat(1_001) }] }, '너무 깁니다'],
    [{ blocks: Array.from({ length: 21 }, () => ({ type: 'paragraph', text: 'x'.repeat(1_000) })) }, '전체'],
  ])('잘못된 입력은 한국어 오류로 거절한다 %#', (input, message) => {
    expect(() => parseWorksheetSpec(input)).toThrow(HwpxInputError);
    expect(() => parseWorksheetSpec(input)).toThrow(message);
  });

  it('파일 이름에서 경로·제어 문자를 뺀다', () => {
    expect(safeFileName('../a/b:c')).toBe('.. a b c.hwpx');
    expect(safeFileName('  ')).toBe('학습지.hwpx');
    expect(safeFileName(undefined)).toBe('학습지.hwpx');
  });
});

describe('한글 파일 도구와 받기 경로', () => {
  const BASE = 'https://mcp.example';
  const rpc = (body: unknown): Request => new Request(`${BASE}${MCP_PATH}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream' },
    body: JSON.stringify(body),
  });
  const handle = createRemoteHandler(bundledCurriculum());

  it('보관소가 없으면 도구를 내놓지 않고 /files 경로도 없다 (지금 배포와 같음)', async () => {
    const listed = await (await handle(rpc({ jsonrpc: '2.0', id: 1, method: 'tools/list' }))).json() as { result: { tools: { name: string }[] } };
    expect(listed.result.tools.map((tool) => tool.name)).not.toContain(TOOL_NAME);
    expect((await handle(new Request(`${BASE}/files/${'a'.repeat(32)}/x.hwpx`))).status).toBe(404);
  });

  it('보관소가 있으면 도구로 만든 파일을 링크로 받고, 1시간이 지나면 거절한다', async () => {
    const store = memoryStore();
    const listed = await (await handle(rpc({ jsonrpc: '2.0', id: 1, method: 'tools/list' }), store)).json() as { result: { tools: { name: string; annotations: { readOnlyHint: boolean } }[] } };
    const tool = listed.result.tools.find((item) => item.name === TOOL_NAME);
    expect(tool?.annotations.readOnlyHint).toBe(false);

    const called = await (await handle(rpc({ jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: TOOL_NAME, arguments: SPEC } }), store)).json() as {
      result: { isError?: boolean; content: { text: string }[]; structuredContent: { url: string; fileName: string } };
    };
    expect(called.result.isError).toBeFalsy();
    const { url, fileName } = called.result.structuredContent;
    expect(fileName).toBe('광합성 탐구 학습지.hwpx');
    expect(url).toMatch(/^https:\/\/mcp\.example\/files\/[0-9a-f]{32}\//);
    expect(called.result.content[0]?.text).toContain(url);

    const got = await handle(new Request(url), store);
    expect(got.status).toBe(200);
    expect(got.headers.get('content-type')).toBe('application/hwp+zip');
    expect(got.headers.get('cache-control')).toBe('private, no-store');
    expect(got.headers.get('content-disposition')).toContain(`filename*=UTF-8''${encodeURIComponent(fileName)}`);
    const names = readZip(new Uint8Array(await got.arrayBuffer())).map((entry) => entry.name);
    expect(names[0]).toBe('mimetype');

    const later = () => Date.now() + LINK_TTL_MS + 1_000;
    expect((await serveHwpxFile(store, new Request(url), later))?.status).toBe(404);
  });

  it('잘못된 입력은 파일을 만들지 않고 오류로 답한다', async () => {
    const store = memoryStore();
    const result = await hwpxTool(store, BASE).call({ blocks: [{ type: 'image' }] });
    expect(result.isError).toBe(true);
    expect(store.files.size).toBe(0);
  });

  it('id 꼴이 아니거나 없는 파일은 404, GET·HEAD 말고는 405', async () => {
    const store = memoryStore();
    expect((await serveHwpxFile(store, new Request(`${BASE}/files/..%2F..%2Fetc`)))?.status).toBe(404);
    expect((await serveHwpxFile(store, new Request(`${BASE}/files/${'b'.repeat(32)}/x.hwpx`)))?.status).toBe(404);
    expect((await serveHwpxFile(store, new Request(`${BASE}/files/x`, { method: 'DELETE' })))?.status).toBe(405);
    expect(await serveHwpxFile(store, new Request(`${BASE}/health`))).toBeNull();
  });
});

describe('한글 파일 요청 수 제한', () => {
  const BASE = 'https://mcp.example';
  const rpcCall = (ip: string): Request => new Request(`${BASE}${MCP_PATH}`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', accept: 'application/json, text/event-stream', 'cf-connecting-ip': ip },
    body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: TOOL_NAME, arguments: SPEC } }),
  });
  const download = (url: string, ip: string): Request => new Request(url, { headers: { 'cf-connecting-ip': ip } });
  type Called = { result: { isError?: boolean; content: { text: string }[]; structuredContent?: { url: string } } };

  it('창 안에서 상한까지만 허용하고, 막힌 시도는 세지 않으며, 창이 지나면 다시 허용한다', () => {
    const limiter = new FixedWindowLimiter({ limit: 2, windowMs: 60_000 });
    expect(limiter.take('a', 0)).toBe(0);
    expect(limiter.take('a', 1_000)).toBe(0);
    expect(limiter.take('a', 30_000)).toBe(30);
    expect(limiter.take('b', 30_000)).toBe(0);
    expect(limiter.take('a', 60_000)).toBe(0);
  });

  it('열쇠가 상한만큼 쌓이면 지난 창부터 비워 메모리가 늘지 않는다', () => {
    const limiter = new FixedWindowLimiter({ limit: 1, windowMs: 1_000 }, 3);
    for (const key of ['a', 'b', 'c']) expect(limiter.take(key, 0)).toBe(0);
    expect(limiter.take('d', 5_000)).toBe(0);
    expect(limiter.take('a', 5_000)).toBe(0);
  });

  it('기본 값은 무료 한도 안이다: 인스턴스 셋이 하루 상한까지 만들어도 KV 쓰기 하루 1,000건 아래', () => {
    expect(HWPX_RATE_RULES.createDaily.windowMs).toBe(86_400_000);
    expect(HWPX_RATE_RULES.createDaily.aligned).toBe(true);
    expect(HWPX_RATE_RULES.createDaily.limit * 3).toBeLessThanOrEqual(1_000);
    const limits = new HwpxRateLimits();
    for (let i = 0; i < HWPX_RATE_RULES.createPerClient.limit; i += 1) expect(limits.create('1.1.1.1', 0)).toBeNull();
    expect(limits.create('1.1.1.1', 0)).toEqual({ retryAfter: 60, daily: false });
    expect(limits.create('2.2.2.2', 0)).toBeNull();
  });

  it('만들기 상한을 넘으면 파일을 저장하지 않고 기다릴 시간을 알려 준다 (주소별·전체)', async () => {
    const store = memoryStore();
    const handle = createRemoteHandler(bundledCurriculum(), {
      hwpxRateRules: { ...HWPX_RATE_RULES, createPerClient: { limit: 2, windowMs: 60_000 }, createDaily: { limit: 3, windowMs: 86_400_000, aligned: true } },
    });
    const call = async (ip: string) => (await (await handle(rpcCall(ip), store)).json()) as Called;
    expect((await call('10.0.0.1')).result.isError).toBeFalsy();
    expect((await call('10.0.0.1')).result.isError).toBeFalsy();
    const perClient = await call('10.0.0.1');
    expect(perClient.result.isError).toBe(true);
    expect(perClient.result.content[0]?.text).toMatch(/잠깐 한도가 찼습니다\(1분에 10개까지\)\. \d+초 뒤에 다시/);
    expect(perClient.result.content[0]?.text).toContain('학습지 내용을 이 대화에 글로 그대로 보여 주세요');
    expect((await call('10.0.0.2')).result.isError).toBeFalsy();
    const daily = await call('10.0.0.3');
    expect(daily.result.isError).toBe(true);
    expect(daily.result.content[0]?.text).toContain('오늘 한글 파일 한도가 찼습니다');
    expect(daily.result.content[0]?.text).toMatch(/한국 시간 (오늘|내일) 오전 9시/);
    expect(daily.result.content[0]?.text).toContain('Claude Code·Codex 플러그인');
    expect(store.files.size).toBe(3);
  });

  it('받기 상한을 넘으면 429 와 Retry-After 로 답하고 보관소를 읽지 않는다', async () => {
    const store = memoryStore();
    const handle = createRemoteHandler(bundledCurriculum(), {
      hwpxRateRules: { ...HWPX_RATE_RULES, downloadPerClient: { limit: 2, windowMs: 60_000 } },
    });
    const made = (await (await handle(rpcCall('10.0.0.9'), store)).json()) as Called;
    const url = made.result.structuredContent?.url ?? '';
    expect((await handle(download(url, '10.1.1.1'), store)).status).toBe(200);
    expect((await handle(download(`${BASE}/files/zz`, '10.1.1.1'), store)).status).toBe(404);
    const blocked = await handle(download(url, '10.1.1.1'), store);
    expect(blocked.status).toBe(429);
    expect(Number(blocked.headers.get('retry-after'))).toBeGreaterThan(0);
    expect(blocked.headers.get('cache-control')).toBe('private, no-store');
    expect((await handle(download(url, '10.1.1.2'), store)).status).toBe(200);
  });

  it('하루 창은 00:00 UTC 에 맞춰 초기화된다', () => {
    const day = 86_400_000;
    const limiter = new FixedWindowLimiter({ limit: 1, windowMs: day, aligned: true });
    expect(limiter.take('*', day * 10 + 23 * 3_600_000)).toBe(0);
    expect(limiter.take('*', day * 10 + 23 * 3_600_000 + 1)).toBe(3_600);
    expect(limiter.take('*', day * 11)).toBe(0);
  });

  it('KV 쓰기가 실패하면(계정 전체 하루 한도) 오늘 한도가 찼다고 답한다', async () => {
    const store = memoryStore(true);
    const result = await hwpxTool(store, BASE).call(SPEC as Record<string, unknown>);
    expect(result.isError).toBe(true);
    const text = result.content.map((part) => (part.type === 'text' ? part.text : '')).join('');
    expect(text).toContain('오늘 한글 파일 한도가 찼습니다');
    // (2) 글로 대신 보여 주라는 안내, (3) 플러그인은 자기 PC에서 만들어 한도와 상관없다는 안내
    expect(text).toContain('학습지 내용을 이 대화에 글로 그대로 보여 주세요');
    expect(text).toContain('자기 PC에서 만들어 이 한도와 상관없습니다');
    expect(store.files.size).toBe(0);
  });

  it('파일은 KV 에 1시간 TTL 과 이름·만료 시각을 붙여 넣는다', async () => {
    const store = memoryStore();
    await hwpxTool(store, BASE, () => 1_000).call(SPEC as Record<string, unknown>);
    const [stored] = [...store.files.values()];
    expect(stored?.ttl).toBe(3_600);
    expect(stored?.meta).toEqual({ name: '광합성 탐구 학습지.hwpx', expires: 1_000 + LINK_TTL_MS });
    expect(new TextEncoder().encode(JSON.stringify(stored?.meta)).length).toBeLessThan(1_024);
  });

  it('다시 되는 때를 한국 시간으로 "오늘"·"내일" 가려 알린다', () => {
    const day = 86_400_000;
    // 한국 시간 새벽 3시(전날 18:00 UTC): 오늘 오전 9시에 다시
    expect(dailyResetText(day * 100 + 18 * 3_600_000)).toBe('한국 시간 오늘 오전 9시(00:00 UTC)');
    // 한국 시간 오후 3시(06:00 UTC): 내일 오전 9시에 다시
    expect(dailyResetText(day * 100 + 6 * 3_600_000)).toBe('한국 시간 내일 오전 9시(00:00 UTC)');
  });

  it('도구 설명에 하루 한도가 있다고 적는다', async () => {
    expect(hwpxTool(memoryStore(), BASE).description).toContain('하루에 만들 수 있는 수에 한도가 있습니다');
  });

  it('보관소가 없으면 제한도 상관없이 /files 는 없다', async () => {
    const handle = createRemoteHandler(bundledCurriculum());
    expect((await handle(download(`${BASE}/files/${'a'.repeat(32)}/x.hwpx`, '10.0.0.1'))).status).toBe(404);
  });

  it('채점 기준표·수업지도안 도구도 같은 보관소·링크·한도를 쓴다', async () => {
    const store = memoryStore();
    const tools = hwpxTools(store, BASE, () => 2_000);
    expect(tools.map((tool) => tool.name)).toEqual([TOOL_NAME, 'make_rubric_hwpx', 'make_lesson_plan_hwpx', 'make_exam_hwpx']);
    const [, rubric, lesson] = tools;
    const rubricSpec = JSON.parse(fixture('hwpx-rubric.json')) as Record<string, unknown>;
    const made = await rubric!.call(rubricSpec);
    expect(made.isError).toBeFalsy();
    expect(made.structuredContent).toMatchObject({ fileName: '채점기준표 1. 생활 속 명제 발표하기.hwpx' });
    const lessonSpec = JSON.parse(fixture('hwpx-lesson-split.json')) as Record<string, unknown>;
    const lessonMade = await lesson!.call(lessonSpec);
    expect(lessonMade.structuredContent).toMatchObject({ fileName: '수업지도안 Ⅱ. 집합과 명제 – 2. 명제.hwpx' });
    expect(store.files.size).toBe(2);
    // 받은 파일의 본문은 파이썬 스킬 스크립트가 만든 것과 같다
    const [first] = [...store.files.values()];
    const section = readZip(first!.bytes).find((entry) => entry.name === 'Contents/section0.xml');
    expect(section?.data.toString('utf8')).toBe(fixture('hwpx-rubric.section0.xml'));
    // 모든 한글 파일 도구 설명에 하루 한도와 개인정보 안내가 있다
    for (const tool of tools) {
      expect(tool.description).toContain('하루에 만들 수 있는 수에 한도가 있습니다');
      expect(tool.description).toContain('개인정보는 넣지 마세요');
    }
  });

  it('시험지 도구: part 로 문제지와 정답·해설을 따로 만들고, 본문은 파이썬 make_exam_plain.py 와 같다', async () => {
    const store = memoryStore();
    let counted = 0;
    const exam = hwpxTools(store, BASE, () => 2_000, () => { counted += 1; return null; })[3]!;
    expect(exam.description).toContain('학교 원안지 양식');
    expect(exam.description).toContain('선생님이 꼭 한 번 문항·정답·배점을 직접 확인');
    expect(exam.description).toContain('플러그인');
    const spec = JSON.parse(fixture('hwpx-exam.json')) as Record<string, unknown>;
    const paper = await exam.call(spec);
    expect(paper.structuredContent).toMatchObject({ fileName: '공통수학1 2026학년도 1학기 1차 정기시험.hwpx' });
    const key = await exam.call({ ...spec, part: 'answers' });
    expect(key.structuredContent).toMatchObject({ fileName: '공통수학1 2026학년도 1학기 1차 정기시험 정답 및 해설.hwpx' });
    const [first, second] = [...store.files.values()];
    const section = (bytes: Uint8Array) => readZip(bytes).find((entry) => entry.name === 'Contents/section0.xml')?.data.toString('utf8');
    expect(section(first!.bytes)).toBe(fixture('hwpx-exam.section0.xml'));
    expect(section(second!.bytes)).toBe(fixture('hwpx-exam.answers.section0.xml'));
    const content = readZip(first!.bytes).find((entry) => entry.name === 'Contents/content.hpf')?.data.toString('utf8');
    expect(content).toContain('<opf:title>공통수학1 2026학년도 1학기 1차 정기시험</opf:title>');
    // 잘못된 part·배점 표기는 한도를 세지 않고 안내한다
    const badPart = await exam.call({ ...spec, part: 'key' });
    expect(badPart.content.map((part) => (part.type === 'text' ? part.text : '')).join('')).toContain('part 는 exam');
    const badPoints = await exam.call({ title: '퀴즈', subject: '수학', items: [{ stem: '옳은 것은? [3점]', points: 4, choices: ['가', '나'] }] });
    expect(badPoints.isError).toBe(true);
    expect(counted).toBe(2);
    expect(store.files.size).toBe(2);
  });

  it('시험지 도구: 정답 번호와 해설이 어긋나면 파일은 만들고 문제지·정답지 응답에 모두 알린다', async () => {
    const store = memoryStore();
    const exam = hwpxTools(store, BASE, () => 2_000)[3]!;
    const item = { stem: '광합성이 일어나는 곳은?', points: 4, choices: ['엽록체', '미토콘드리아', '액포', '리보솜', '골지체'], answer: 2, answer_text: '미토콘드리아', explanation: '광합성이 일어나는 곳은 엽록체이다.' };
    for (const part of ['exam', 'answers']) {
      const made = await exam.call({ title: '형성평가', subject: '과학', part, items: [item] });
      expect(made.isError).toBeFalsy();
      expect(made.content.map((piece) => (piece.type === 'text' ? piece.text : '')).join('')).toContain('1번: 정답은 ②인데 해설에는 ①의 글만');
      const right = await exam.call({ title: '형성평가', subject: '과학', part, items: [{ ...item, answer: 1, answer_text: '엽록체' }] });
      expect(right.structuredContent).not.toHaveProperty('warnings');
    }
    expect(store.files.size).toBe(4);
  });

  it('시험지 도구: 정답 선지의 글이 번호와 다르거나 없으면 정답지를 만들지 않고 한도도 세지 않는다 (문제 35)', async () => {
    const store = memoryStore();
    let counted = 0;
    const exam = hwpxTools(store, BASE, () => 2_000, () => { counted += 1; return null; })[3]!;
    const item = { stem: '환경 요인에 해당하지 않는 것은?', points: 4, choices: ['빛의 세기', '이산화탄소 농도', '온도', '토양의 산성도'], answer: 2 };
    const call = async (part: string, extra: object) => {
      const made = await exam.call({ title: '형성평가', subject: '과학', part, items: [{ ...item, ...extra }] });
      return { failed: made.isError === true, text: made.content.map((piece) => (piece.type === 'text' ? piece.text : '')).join('') };
    };
    expect(await call('answers', { answer_text: '토양의 산성도' })).toMatchObject({ failed: true, text: expect.stringContaining('4번 선지의 글') });
    expect(await call('answers', {})).toMatchObject({ failed: true, text: expect.stringContaining('answer_text') });
    expect(counted).toBe(0);
    const right = await call('answers', { answer: 4, answer_text: '토양의 산성도' });
    expect(right.failed).toBe(false);
    expect(right.text).toContain('1번 ④ 토양의 산성도');
    expect((await call('exam', {})).failed).toBe(false);        // 학생용에는 정답이 들어가지 않는다
    expect(JSON.stringify(exam.inputSchema)).toContain('answer_text');
  });

  it('시험지 도구: 결과 글에 늘 선생님이 직접 확인하라는 말이 있다 (문제 36)', async () => {
    const tools = hwpxTools(memoryStore(), BASE, () => 2_000);
    const spec = JSON.parse(fixture('hwpx-exam.json')) as Record<string, unknown>;
    for (const part of ['exam', 'answers']) {
      const made = await tools[3]!.call({ ...spec, part });
      expect(made.content.map((piece) => (piece.type === 'text' ? piece.text : '')).join('')).toContain('선생님이 문항·정답·배점을 꼭 한 번 직접 확인');
      expect(JSON.stringify(made.structuredContent)).toContain('직접 확인');
    }
  });

  it('채점 기준표 도구: 기본점수에 수가 있으면 파일은 만들고 학교 규정과 맞는지 확인하라고 알린다', async () => {
    const rubric = hwpxTools(memoryStore(), BASE, () => 2_000)[1]!;
    const task = { title: '1. 발표하기', areas: [{ name: '발표', elements: [{ name: '설명', levels: [['근거를 들어 설명함', 10], ['설명함', 6]] }] }] };
    const call = (base?: string[][]) => rubric.call({ tasks: [{ ...task, ...(base ? { base } : {}) }] });
    const made = await call([['미제출 (기본점수)', '4점'], ['장기 미인정 결시', '○점 [확인 필요]']]);
    expect(made.isError).toBeFalsy();
    const told = made.content.map((piece) => (piece.type === 'text' ? piece.text : '')).join('');
    expect(told).toContain('미제출 (기본점수): 4점');
    expect(told).toContain('학업성적관리규정');
    expect(told).not.toContain('장기 미인정 결시:');
    for (const base of [undefined, [], [['미제출 (기본점수)', '○점 [확인 필요]']]]) {
      expect((await call(base)).structuredContent).not.toHaveProperty('warnings');
    }
  });

  it('도구 설명의 예시에 학교가 정하는 값이나 지어낼 수 있는 값이 실제 값처럼 들어 있지 않다', () => {
    // 예시 "9(30%)"를 그대로 베낀 채점 기준표가 나왔다 (호환 시험 문제 34, 2026-12-16)
    const described = JSON.stringify(hwpxTools(memoryStore(), BASE, () => 2_000).map((tool) => [tool.description, tool.inputSchema]));
    for (const copied of [/\d+\(\d+%\)/, /p\.\s*\d/, /20\d\d학년도/, /제\d교시/, /"\d\/\d+\\"/]) expect(described).not.toMatch(copied);
    expect(described).toContain('○점 [확인 필요]');
  });

  it('새 도구의 잘못된 입력은 한도를 세지 않고 오류로 답한다', async () => {
    const store = memoryStore();
    let counted = 0;
    const [, rubric, lesson] = hwpxTools(store, BASE, Date.now, () => { counted += 1; return null; });
    const bad = await rubric!.call({ tasks: [{ title: '과제', methods: ['관찰'], areas: [] }] });
    expect(bad.isError).toBe(true);
    expect(bad.content.map((part) => (part.type === 'text' ? part.text : '')).join('')).toContain("평가 방법 '관찰'는 양식에 없음");
    expect((await lesson!.call({ title: '수업' })).isError).toBe(true);
    expect(counted).toBe(0);
    expect(store.files.size).toBe(0);
  });

  it('한도가 차면 문서 이름에 맞춰 글로 보여 달라고 안내하고 파일을 만들지 않는다', async () => {
    const store = memoryStore();
    const [, rubric] = hwpxTools(store, BASE, Date.now, () => ({ retryAfter: 3_600, daily: true }));
    const result = await rubric!.call(JSON.parse(fixture('hwpx-rubric.json')) as Record<string, unknown>);
    const text = result.content.map((part) => (part.type === 'text' ? part.text : '')).join('');
    expect(text).toContain('오늘 한글 파일 한도가 찼습니다');
    expect(text).toContain('채점 기준표 내용을 이 대화에 글로 그대로 보여 주세요');
    expect(store.files.size).toBe(0);
  });

  it('나쁜 입력은 한도를 세기 전에 안내 오류로 돌려준다 (본문을 만들다 나는 오류·큰 척도·많은 행·긴 반복 글)', async () => {
    const store = memoryStore();
    let counted = 0;
    const [, rubric, lesson] = hwpxTools(store, BASE, Date.now, () => { counted += 1; return null; });
    const task = (levels: unknown[], extra: Record<string, unknown> = {}) => ({ tasks: [{ title: 'T', areas: [{ name: 'A', elements: [{ name: 'E', levels }] }], ...extra }] });
    const step = { teacher: '설명' };
    const cases: [typeof rubric, Record<string, unknown>, string][] = [
      [rubric, { tasks: [{ title: 'T', areas: [{ name: 'A', elements: Array.from({ length: 4 }, (_, e) => ({ name: `E${e}`, levels: Array.from({ length: 10 }, (_, l) => [`${l}`, Math.round((l + e * 0.013 + l * l * 0.0007) * 1e4) / 1e4]) })) }] }] }, "'scale'로 직접 적어 주세요"],
      [rubric, task([['a', 1]], { scale: '10, 8' }), "'scale'은 점수 목록이어야 함"],
      [rubric, task([['a', 1]], { scale: [{}] }), 'scale'],
      [rubric, { tasks: Array.from({ length: 7 }, () => task([['a', 1]]).tasks[0]) }, '과제은(는) 6개까지'],
      [rubric, task([['a', 1]], { methods: [`기타${'('.repeat(19_990)}`] }), '평가 방법은 40자까지'],
      [lesson, { title: 'T', stages: [{ name: '도입', steps: [step] }], mark: true }, "'mark'는 글이어야 함"],
      [lesson, { title: 'T', stages: [{ name: '도입', steps: [step] }], topic: { a: 1 } }, "'topic'는 글이어야 함"],
      [lesson, { title: 'T', stages: [{ name: '도입', steps: [{ teacher: '{'.repeat(19_990) }] }] }, "'{{' 가 너무 많습니다"],
      [lesson, { title: 'T', stages: [{ name: '도입', steps: Array.from({ length: 21 }, () => ({})) }] }, '활동 행은(는) 20개까지'],
      [lesson, { title: 'T', stages: Array.from({ length: 4 }, () => ({ name: '전개', steps: Array.from({ length: 16 }, () => ({})) })) }, '모든 단계의 활동 행은(는) 40개까지'],
    ];
    for (const [tool, input, message] of cases) {
      const result = await tool!.call(input);
      expect(result.isError, message).toBe(true);
      expect(result.content.map((part) => (part.type === 'text' ? part.text : '')).join('')).toContain(message);
    }
    expect(counted).toBe(0);
    expect(store.files.size).toBe(0);
  });

  it('파일 이름은 코드 포인트로 잘라 이모지를 가르지 않고, 받을 때 RFC 5987 꼴로 적는다', async () => {
    expect(safeFileName(`${'a'.repeat(59)}😀`)).toBe(`${'a'.repeat(59)}😀.hwpx`);
    expect(safeFileName(`${'a'.repeat(60)}😀`)).toBe(`${'a'.repeat(60)}.hwpx`);
    expect(safeFileName('짝\ud800없음')).toBe('짝없음.hwpx');
    const store = memoryStore();
    const [, rubric] = hwpxTools(store, BASE);
    const made = await rubric!.call({ tasks: [{ title: `(나)${'가'.repeat(52)}😀`, areas: [{ name: 'A', elements: [{ name: 'E', levels: [['a', 2], ['b', 1]] }] }] }] });
    expect(made.isError).toBeFalsy();
    const url = (made.structuredContent as { url: string }).url;
    const response = (await serveHwpxFile(store, new Request(url)))!;
    expect(response.status).toBe(200);
    expect(response.headers.get('content-disposition')).toMatch(/filename\*=UTF-8''%EC%B1%84[^'()*]*%28%EB%82%98%29/);
  });
});
