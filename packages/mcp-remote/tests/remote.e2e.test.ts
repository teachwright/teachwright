import { spawn, spawnSync, type ChildProcess } from 'node:child_process';
import { mkdtempSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';

import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';

import { callWordInstructions } from 'teachwright-mcp';
import { HWPX_DOCUMENTS } from '../src/hwpx/documents.js';

const PACKAGE_DIR = fileURLToPath(new URL('..', import.meta.url));
const require = createRequire(import.meta.url);
const WRANGLER = join(dirname(require.resolve('wrangler/package.json')), 'bin', 'wrangler.js');
const LOCAL_CLI = fileURLToPath(new URL('../../mcp/dist/cli.js', import.meta.url));
const STARTUP_TIMEOUT_MS = 90_000;
/**
 * 원격 Worker 의 압축(gzip) 크기 예산: 3,072 KiB (3 MiB = 3,145,728 바이트). 사용자 결정 (2026-12-11).
 * Cloudflare 공식 한도 문서(https://developers.cloudflare.com/workers/platform/limits/, 2026-12-11 확인, 문서 수정일 2026-11-25)는
 * 한도를 압축 전 64 MiB 로만 두고 "There is no compressed size limit. Only the uncompressed bundle size counts." 라고 적는다.
 * wrangler 는 "Total Upload: … KiB / gzip: … KiB" 처럼 KiB 로 알리고 gzip 값은 참고용이라고 한다.
 * 그래서 이 값은 Cloudflare 한도가 아니라 예전 무료 요금제 기준(3 MB)을 KiB 로 잡은 이 프로젝트의 예산이다.
 */
const WORKER_GZIP_LIMIT_BYTES = 3_072 * 1024;
/** 한도까지 남겨 둘 여유. 검색 사전·데이터를 더하다 한도에 바짝 붙는 일을 막는다 (2026-12-11, 검색 재현율 작업). */
const WORKER_GZIP_MARGIN_BYTES = 100 * 1024;

function freePort(): Promise<number> {
  return new Promise((resolve, reject) => {
    const probe = createServer();
    probe.once('error', reject);
    probe.listen(0, '127.0.0.1', () => {
      const address = probe.address();
      probe.close(() => (typeof address === 'object' && address ? resolve(address.port) : reject(new Error('빈 포트를 찾지 못했습니다.'))));
    });
  });
}

/** wrangler 는 workerd 자식 프로세스를 띄우므로 Windows 에서는 프로세스 나무째 끝낸다. */
function stop(child: ChildProcess | undefined): void {
  if (!child?.pid || child.exitCode !== null) return;
  if (process.platform === 'win32') spawnSync('taskkill', ['/pid', String(child.pid), '/T', '/F'], { stdio: 'ignore' });
  else child.kill('SIGTERM');
}

async function waitForHealth(base: string, log: string[], child: ChildProcess): Promise<void> {
  const deadline = Date.now() + STARTUP_TIMEOUT_MS;
  while (Date.now() < deadline) {
    if (child.exitCode !== null) throw new Error(`wrangler dev 가 끝났습니다 (코드 ${child.exitCode}).\n${log.join('')}`);
    try {
      const response = await fetch(`${base}/health`);
      if (response.ok) return;
    } catch { /* 아직 준비 안 됨 */ }
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error(`wrangler dev 가 ${STARTUP_TIMEOUT_MS / 1000}초 안에 준비되지 않았습니다.\n${log.join('')}`);
}

/** 원격(wrangler dev)과 로컬(stdio) 서버에 같은 요청을 보내 같은 답이 오는지 본다. */
const CALLS: Array<[string, Record<string, unknown>]> = [
  ['search_curriculum', { query: '광합성' }],
  ['search_curriculum', { query: '기후 변화', school_level: '중학교', limit: 3, include_explanation: true }],
  ['get_standard', { code: '[9과01-01]' }],
  ['get_standard', { code: '없는코드99-99' }],
  ['check_document', { text: '[9과12-01] 광합성 과정을 이해하고, 광합성에 영향을 주는 요인을 조사하는 실험을 설계할 수 있다.\n[9과99-01]', subject: '과학', school_level: '중학교', coverage: true }],
  ['get_achievement_levels', { codes: ['[10한사1-01-01]', '[10한사1-01-02]'], include_area_levels: true }],
  // 성취수준 자료의 하이픈 없는 외국어 계열 코드, 잇지 않고 제안만 하는 2015 개정 꼴, 원 자료에 없는 코드, 칸 오기를 고친 코드
  ['get_achievement_levels', { codes: ['[12독회Ⅰ01-01]', '12심영Ⅰ-01-01', '[12영Ⅰ01-01]', '[9생독05-04]', '[12인경04-01]'] }],
  // 영역으로 나눠도 큰 과목은 학년군까지 나눠 부르게 안내한다
  ['get_achievement_levels', { subject_id: 'elementary:수학:수학', area: '도형과 측정' }],
  ['get_achievement_levels', { subject_id: 'elementary:수학:수학', area: '도형과 측정', grade_group: '초등학교 3~4학년' }],
  ['find_prerequisites', { code: '[9수01-02]' }],
  ['find_prerequisites', { code: '[6수01-12]', direction: 'both', depth: 2, include_needs_review: false }],
  ['find_prerequisites', { code: '[9과07-04]', direction: 'both', depth: 2 }],
  ['find_prerequisites', { code: '[10공국2-04-02]', direction: 'both', depth: 2 }],
  ['find_prerequisites', { code: '[6영02-03]', direction: 'both', depth: 2 }],
  ['find_prerequisites', { code: '[9사(일사)06-01]', direction: 'both', depth: 2 }],
  ['list_subjects', {}],
  ['list_subjects', { school_level: '초등학교' }],
  ['get_subject', { subject: '통합사회', school_level: '고등학교' }],
  ['get_subject', { subject_id: 'middle:과학:과학', include_explanation: true }],
  ['get_core_ideas', { subject: '수학', school_level: '중학교' }],
  ['get_course_plan_context', { subject: '과학', school_level: '중학교', sections: ['considerations', 'teaching', 'assessment'] }],
  ['get_course_plan_context', { subject_id: 'middle:사회:사회', sections: ['standards'], include_explanation: true }],
  ['search_curriculum', { query: '분수', limit: 999 }],
  ['search_curriculum', { query: '가 나 다 라 마 바 사 아 자 차 카' }],
  ['search_curriculum', { query: '다', limit: 50, offset: 4400 }],
];

describe('원격 종단 시험 (wrangler dev ↔ 로컬 stdio)', () => {
  let wrangler: ChildProcess | undefined;
  const log: string[] = [];
  const remote = new Client({ name: 'teachwright-remote-e2e', version: '0.0.0' });
  const local = new Client({ name: 'teachwright-local-e2e', version: '0.0.0' });
  let base = '';

  beforeAll(async () => {
    const port = await freePort();
    base = `http://127.0.0.1:${port}`;
    wrangler = spawn(process.execPath, [WRANGLER, 'dev', '--port', String(port), '--ip', '127.0.0.1', '--log-level', 'warn'], {
      cwd: PACKAGE_DIR,
      env: { ...process.env, WRANGLER_SEND_METRICS: 'false', NO_COLOR: '1' },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    wrangler.stdout?.on('data', (chunk: Buffer) => log.push(chunk.toString()));
    wrangler.stderr?.on('data', (chunk: Buffer) => log.push(chunk.toString()));
    await waitForHealth(base, log, wrangler);
    await remote.connect(new StreamableHTTPClientTransport(new URL(`${base}/mcp`)));
    await local.connect(new StdioClientTransport({ command: process.execPath, args: [LOCAL_CLI], stderr: 'ignore' }));
  }, STARTUP_TIMEOUT_MS + 30_000);

  afterAll(async () => {
    await Promise.allSettled([remote.close(), local.close()]);
    stop(wrangler);
  });

  it('initialize: 서버 이름·판·안내문·기능이 같다', async () => {
    expect(remote.getServerVersion()).toEqual(local.getServerVersion());
    // 부르는 말 안내만 다르다: 한글 파일 도구는 원격에만 있다.
    const names = async (client: typeof remote) => new Set((await client.listTools()).tools.map((tool) => tool.name));
    const [remoteWords, localWords] = [callWordInstructions(await names(remote)), callWordInstructions(await names(local))];
    expect(remoteWords).toContain('make_worksheet_hwpx');
    expect(localWords).not.toContain('make_worksheet_hwpx');
    expect(remote.getInstructions()?.replace(remoteWords, localWords)).toEqual(local.getInstructions());
    expect(remote.getServerCapabilities()).toEqual(local.getServerCapabilities());
  });

  it('tools/list: 원격은 로컬 도구 12개에 한글 파일 도구 셋(학습지·채점 기준표·수업지도안)을 더한다 (get_achievement_levels, check_document, find_level_evidence, find_prerequisites 포함)', async () => {
    const [remoteTools, localTools] = await Promise.all([remote.listTools(), local.listTools()]);
    const hwpxNames = HWPX_DOCUMENTS.map((doc) => doc.name);
    expect(localTools.tools).toHaveLength(12);
    expect(remoteTools.tools).toHaveLength(12 + hwpxNames.length);
    expect(remoteTools.tools.map((tool) => tool.name)).toContain('get_achievement_levels');
    // 한글 파일 도구는 KV 보관소가 있는 원격에만 있고 목록 끝에 온다 (wrangler.jsonc 의 HWPX_FILES).
    expect(remoteTools.tools.slice(-hwpxNames.length).map((tool) => tool.name)).toEqual(['make_worksheet_hwpx', 'make_rubric_hwpx', 'make_lesson_plan_hwpx', 'make_exam_hwpx']);
    // 같은 도구인데 check_document 만 글 상한이 다르다 (원격 2만 자, 로컬 6만 자). 설명과 입력 형식이 실제 동작과 맞게 각자의 상한을 알린다.
    const withoutDocument = (tools: typeof remoteTools.tools): typeof remoteTools.tools => tools.filter((tool) => tool.name !== 'check_document' && !hwpxNames.includes(tool.name));
    expect(withoutDocument(remoteTools.tools)).toEqual(withoutDocument(localTools.tools));
    const [remoteDocument, localDocument] = [remoteTools, localTools].map((list) => list.tools.find((tool) => tool.name === 'check_document')!);
    expect(remoteDocument!.inputSchema.properties!.text).toMatchObject({ maxLength: 20_000 });
    expect(localDocument!.inputSchema.properties!.text).toMatchObject({ maxLength: 60_000 });
    expect(remoteDocument!.description).toContain('글은 20,000자까지');
    expect(localDocument!.description).toContain('글은 60,000자까지');
  });

  it('원격에서 get_achievement_levels 는 로컬과 같은 답을 주고, 없는 도구는 도구 오류로 답한다', async () => {
    const args = { code: '[10한사1-01-03]' };
    const [remoteLevels, localLevels] = await Promise.all([
      remote.callTool({ name: 'get_achievement_levels', arguments: args }),
      local.callTool({ name: 'get_achievement_levels', arguments: args }),
    ]);
    expect(remoteLevels.isError).toBeFalsy();
    expect(remoteLevels).toEqual(localLevels);
    for (const client of [remote, local]) expect((await client.callTool({ name: 'no_such_tool', arguments: {} })).isError).toBe(true);
  });

  it.each(CALLS)('tools/call %s %j 결과가 같다', async (name, args) => {
    const [remoteResult, localResult] = await Promise.all([
      remote.callTool({ name, arguments: args }),
      local.callTool({ name, arguments: args }),
    ]);
    expect(remoteResult).toEqual(localResult);
    expect(Array.isArray(remoteResult.content)).toBe(true);
  });

  it('get_subject("통합사회", 고등학교)는 후보 두 과목을 준다', async () => {
    const result = await remote.callTool({ name: 'get_subject', arguments: { subject: '통합사회', school_level: '고등학교' } });
    const body = JSON.parse((result.content as Array<{ text: string }>)[0]!.text);
    expect(body.matchCount).toBe(2);
    expect(body.candidates.map((subject: { name: string }) => subject.name).sort()).toEqual(['통합사회1', '통합사회2']);
  });

  it('실제 HTTP 에서도 본문 상한 413, GET /mcp 405', async () => {
    const big = await fetch(`${base}/mcp`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream' },
      body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'ping', params: { pad: 'x'.repeat(500_000) } }),
    });
    expect(big.status).toBe(413);
    expect((await fetch(`${base}/mcp`)).status).toBe(405);
  });
});

describe('Worker 번들 (wrangler deploy --dry-run, 올리지 않음)', () => {
  it('성취수준 데이터가 번들에 들어가고, 압축 크기가 예산(3,072 KiB) 안에 든다', () => {
    const outdir = mkdtempSync(join(tmpdir(), 'teachwright-bundle-'));
    try {
      const built = spawnSync(process.execPath, [WRANGLER, 'deploy', '--dry-run', '--outdir', outdir], {
        cwd: PACKAGE_DIR, env: { ...process.env, WRANGLER_SEND_METRICS: 'false', NO_COLOR: '1' }, encoding: 'utf8',
      });
      expect(built.status, built.stderr).toBe(0);
      // 교육과정 JSON 은 글 모듈(wrangler.jsonc 의 rules)로 index.js 옆에 따로 나온다. 올리는 것은 .map 과 README 를 뺀 전부다
      const modules = readdirSync(outdir).filter((name) => name.endsWith('.js') || name.endsWith('.json'));
      expect(modules.filter((name) => name.endsWith('.json'))).toHaveLength(7);
      const text = modules.map((name) => readFileSync(join(outdir, name), 'utf8')).join('\n');
      expect(text).toContain('Teachwright Curriculum Atlas (교육부 고시 원문 기반)');
      expect(text).toMatch(/ncic-\d/);
      expect(text).toContain('국가교육위원회 고시 제2024-1호');
      expect(readFileSync(join(outdir, 'index.js'), 'utf8')).not.toMatch(/\\uc131\\ucde8/);  // '성취'가 \u 꼴로 묶이지 않았다
      const gzipped = modules.reduce((sum, name) => sum + gzipSync(readFileSync(join(outdir, name))).length, 0);
      expect(gzipped).toBeLessThan(WORKER_GZIP_LIMIT_BYTES - WORKER_GZIP_MARGIN_BYTES);
      const reported = Number(/gzip: ([\d.]+) KiB/.exec(built.stdout)?.[1]);  // wrangler 가 올릴 때 재는 크기
      expect(reported * 1024).toBeLessThan(WORKER_GZIP_LIMIT_BYTES - WORKER_GZIP_MARGIN_BYTES);
    } finally {
      rmSync(outdir, { recursive: true, force: true });
    }
  }, 120_000);
});
