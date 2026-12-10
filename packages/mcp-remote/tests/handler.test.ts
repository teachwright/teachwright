import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';
import { loadCurriculum } from '@teachwright/curriculum';
import { readFileSync } from 'node:fs';

import { availableTools, callTool } from 'teachwright-mcp';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';

import { curriculumFromData } from '@teachwright/curriculum/core';

import { BUNDLED_PACK } from '../src/data.js';
import { MAX_REQUEST_BODY_BYTES, MCP_PATH, createRemoteHandler } from '../src/handler.js';

const BASE = 'http://remote.test';
const curriculum = curriculumFromData(BUNDLED_PACK);
const handle = createRemoteHandler(curriculum);
/** 네트워크 없이 처리기를 바로 부르는 fetch. SDK 클라이언트에 넣어 실제 Streamable HTTP 대화를 흉내 낸다. */
const localFetch = (input: string | URL | Request, init?: RequestInit): Promise<Response> => handle(new Request(input, init));

const rpc = (body: unknown, headers: Record<string, string> = {}): Request => new Request(`${BASE}${MCP_PATH}`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream', ...headers },
  body: JSON.stringify(body),
});

describe('묶은 데이터로 만든 엔진', () => {
  it('패키지 데이터(loadCurriculum)와 개수와 검색 결과가 같다', () => {
    const local = loadCurriculum();
    expect(curriculum.framework.counts).toEqual(local.framework.counts);
    expect(callTool(curriculum, 'search_curriculum', { query: '광합성' })).toEqual(callTool(local, 'search_curriculum', { query: '광합성' }));
  });
});

describe('성취수준은 원격에 넣지 않는다 (이용 조건 확인 전)', () => {
  it('묶는 데이터(src/data.ts)에 성취수준 파일이 없고, 엔진에도 성취수준이 없다', () => {
    const source = readFileSync(new URL('../src/data.ts', import.meta.url), 'utf8');
    expect(source).not.toMatch(/achievement-levels|levels\.json/);
    expect(BUNDLED_PACK.achievementLevels).toBeUndefined();
    expect(curriculum.hasAchievementLevels()).toBe(false);
  });

  it('get_achievement_levels 를 내놓지 않고, 불러도 성취수준을 주지 않는다', () => {
    expect(availableTools(curriculum).map((tool) => tool.name)).not.toContain('get_achievement_levels');
    const result = callTool(curriculum, 'get_achievement_levels', { code: '[10한사1-01-03]' });
    expect(result.isError).toBe(true);
    expect(JSON.stringify(result)).not.toContain('조선의 성립과 정치 운영의 변화를 역사적 맥락에서');
  });
});

describe('HTTP 경로', () => {
  it('/ 와 /health 는 상태를 알려 준다', async () => {
    for (const path of ['/', '/health']) {
      const response = await handle(new Request(`${BASE}${path}`));
      expect(response.status).toBe(200);
      const body = await response.json() as Record<string, any>;
      expect(body.status).toBe('ok');
      expect(body.endpoint).toBe('/mcp');
      expect(body.curriculum.standards).toBe(curriculum.framework.counts.standards);
    }
  });

  it('없는 경로는 404', async () => {
    expect((await handle(new Request(`${BASE}/nope`))).status).toBe(404);
  });

  it('OPTIONS 는 CORS 사전 요청에 답하고, 자격 증명은 허용하지 않는다', async () => {
    const response = await handle(new Request(`${BASE}${MCP_PATH}`, { method: 'OPTIONS' }));
    expect(response.status).toBe(204);
    expect(response.headers.get('access-control-allow-origin')).toBe('*');
    expect(response.headers.get('access-control-allow-headers')).toMatch(/Mcp-Protocol-Version/);
    expect(response.headers.get('access-control-allow-credentials')).toBeNull();
  });

  it('상태 없는 서버라 /mcp 의 GET·DELETE 는 405', async () => {
    for (const method of ['GET', 'DELETE']) {
      const response = await handle(new Request(`${BASE}${MCP_PATH}`, { method }));
      expect(response.status).toBe(405);
      expect(response.headers.get('allow')).toBe('POST, OPTIONS');
    }
  });

  it('본문 상한을 넘는 요청은 읽기 전에 413', async () => {
    const big = { jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'search_curriculum', arguments: { query: 'a'.repeat(MAX_REQUEST_BODY_BYTES) } } };
    const response = await handle(rpc(big));
    expect(response.status).toBe(413);
  });

  it('초기화 없이 보낸 tools/call 도 처리한다 (세션이 없다)', async () => {
    const response = await handle(rpc({ jsonrpc: '2.0', id: 7, method: 'tools/call', params: { name: 'get_standard', arguments: { code: '[9과01-01]' } } }));
    expect(response.status).toBe(200);
    expect(response.headers.get('mcp-session-id')).toBeNull();
    const body = await response.json() as any;
    expect(body.id).toBe(7);
    expect(body.result).toEqual(callTool(curriculum, 'get_standard', { code: '[9과01-01]' }));
  });

  it('JSON 이 아닌 본문은 JSON-RPC 오류', async () => {
    const response = await handle(new Request(`${BASE}${MCP_PATH}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream' }, body: '{not json',
    }));
    expect(response.status).toBe(400);
    expect(((await response.json()) as any).error.code).toBe(-32700);
  });
});

describe('공식 SDK 클라이언트 (StreamableHTTPClientTransport)', () => {
  const client = new Client({ name: 'teachwright-remote-unit', version: '0.0.0' });

  beforeAll(async () => {
    await client.connect(new StreamableHTTPClientTransport(new URL(`${BASE}${MCP_PATH}`), { fetch: localFetch }));
  });
  afterAll(async () => { await client.close(); });

  it('서버 정보와 안내문이 로컬 서버와 같다', () => {
    expect(client.getServerVersion()).toMatchObject({ name: 'teachwright-mcp', version: '0.1.0' });
    expect(client.getInstructions()).toMatch(/search_curriculum/);
  });

  it('기본 도구 5개만 내놓는다 (get_achievement_levels 없음)', async () => {
    const { tools } = await client.listTools();
    expect(tools.map((tool) => tool.name)).toEqual(['search_curriculum', 'get_standard', 'list_subjects', 'get_subject', 'get_core_ideas']);
    expect(tools.map((tool) => tool.name)).toEqual(availableTools(curriculum).map((tool) => tool.name));
    expect(tools.every((tool) => tool.annotations?.readOnlyHint === true)).toBe(true);
  });

  it('도구 결과가 callTool 을 바로 부른 결과와 같다', async () => {
    const calls: Array<[string, Record<string, unknown>]> = [
      ['search_curriculum', { query: '기후 변화', limit: 3 }],
      ['get_subject', { subject: '통합사회', school_level: '고등학교' }],
      ['list_subjects', {}],
      ['get_core_ideas', { subject_id: 'middle:과학:과학' }],
      ['search_curriculum', {}],
    ];
    for (const [name, args] of calls) {
      expect(await client.callTool({ name, arguments: args })).toEqual(callTool(curriculum, name, args));
    }
  });
});
