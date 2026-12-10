import { spawn, spawnSync, type ChildProcess } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';

const PACKAGE_DIR = fileURLToPath(new URL('..', import.meta.url));
const require = createRequire(import.meta.url);
const WRANGLER = join(dirname(require.resolve('wrangler/package.json')), 'bin', 'wrangler.js');
const LOCAL_CLI = fileURLToPath(new URL('../../mcp/dist/cli.js', import.meta.url));
const STARTUP_TIMEOUT_MS = 90_000;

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
/** 로컬에만 있는 도구 (성취수준: 비상업 조건이라 원격에 넣지 않는다). */
const LOCAL_ONLY_TOOLS = ['get_achievement_levels'];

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

  it('initialize: 서버 이름·판·안내문·기능이 같다', () => {
    expect(remote.getServerVersion()).toEqual(local.getServerVersion());
    expect(remote.getInstructions()).toEqual(local.getInstructions());
    expect(remote.getServerCapabilities()).toEqual(local.getServerCapabilities());
  });

  it('tools/list: 원격에는 get_achievement_levels 가 없고, 나머지 도구는 로컬과 같다', async () => {
    const [remoteTools, localTools] = await Promise.all([remote.listTools(), local.listTools()]);
    expect(remoteTools.tools).toHaveLength(8);
    expect(remoteTools.tools.map((tool) => tool.name)).not.toContain('get_achievement_levels');
    expect(localTools.tools.map((tool) => tool.name)).toContain('get_achievement_levels');
    expect(remoteTools.tools).toEqual(localTools.tools.filter((tool) => !LOCAL_ONLY_TOOLS.includes(tool.name)));
  });

  it('원격에서 get_achievement_levels 와 없는 도구는 도구 오류로 답한다', async () => {
    const levels = await remote.callTool({ name: 'get_achievement_levels', arguments: { code: '[10한사1-01-03]' } });
    expect(levels.isError).toBe(true);
    expect(JSON.stringify(levels.content)).not.toContain('역사적 맥락에서 파악할 수 있다');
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
      body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'ping', params: { pad: 'x'.repeat(200_000) } }),
    });
    expect(big.status).toBe(413);
    expect((await fetch(`${base}/mcp`)).status).toBe(405);
  });
});

describe('Worker 번들 (wrangler deploy --dry-run, 올리지 않음)', () => {
  it('성취수준 데이터가 번들에 들어가지 않는다', () => {
    const outdir = mkdtempSync(join(tmpdir(), 'teachwright-bundle-'));
    try {
      const built = spawnSync(process.execPath, [WRANGLER, 'deploy', '--dry-run', '--outdir', outdir], {
        cwd: PACKAGE_DIR, env: { ...process.env, WRANGLER_SEND_METRICS: 'false', NO_COLOR: '1' }, encoding: 'utf8',
      });
      expect(built.status, built.stderr).toBe(0);
      // 번들러가 한글을 \uXXXX 로 쓰므로, 성취수준 데이터에만 있는 ASCII 값(원 자료 sha256, 항목 id 꼴)으로 본다.
      const bundle = readFileSync(join(outdir, 'index.js'), 'utf8');
      expect(bundle).toContain('k-curriculum-2022');
      expect(bundle).not.toContain('3243b29b09f1e7280b6ca3d9bd2599aab1896b2f61aa57463892ce90610e0896');
      expect(bundle).not.toContain('ncic.re.kr/bbs/standard/view/');
      expect(bundle).not.toContain('al:area:');
      // 성취수준 출처 id(ncic-782 등)와 수준별 진술문도 없어야 한다. 번들러가 한글을 \\uXXXX 로 쓸 수 있어 두 꼴을 다 본다.
      expect(bundle).not.toMatch(/ncic-\d/);
      const levels = JSON.parse(readFileSync(new URL('../../../data/kr/2022/achievement-levels/levels.json', import.meta.url), 'utf8')) as {
        items: Array<{ type: string; levels: Array<{ statement: string }> }>;
      };
      const standards = readFileSync(new URL('../../../data/kr/2022/standards.json', import.meta.url), 'utf8');
      // 성취기준 문장과 글자까지 같지 않은(성취수준에만 있는) 진술문을 골라 본다.
      const statements = levels.items.filter((item) => item.type === 'standardLevels').flatMap((item) => item.levels.map((level) => level.statement))
        .filter((statement) => statement.length >= 20 && !standards.includes(statement)).slice(0, 200);
      expect(statements.length).toBe(200);
      const escaped = (value: string, upper: boolean): string => value.replace(/[^\x20-\x7e]/g, (char) => {
        const hex = char.charCodeAt(0).toString(16).padStart(4, '0');
        return `\\u${upper ? hex.toUpperCase() : hex}`;
      });
      for (const statement of statements) {
        expect(bundle.includes(statement) || bundle.includes(escaped(statement, true)) || bundle.includes(escaped(statement, false)), statement).toBe(false);
      }
      // 견주는 방법이 맞는지: 번들에 실린 성취기준 문장은 같은 방법으로 찾아진다.
      const known = '조선의 성립과 정치 운영의 변화를 파악한다.';
      expect(bundle.includes(known) || bundle.includes(escaped(known, true)) || bundle.includes(escaped(known, false))).toBe(true);
    } finally {
      rmSync(outdir, { recursive: true, force: true });
    }
  }, 120_000);
});
