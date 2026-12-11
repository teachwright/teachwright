import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';
import { loadCurriculum, loadPrerequisiteGraph } from '@teachwright/curriculum';
import { readFileSync } from 'node:fs';

import { attachPrerequisiteGraph, availableTools, callTool } from 'teachwright-mcp';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';


import { BUNDLED_GRAPH, BUNDLED_PACK, bundledCurriculum } from '../src/data.js';
import { MAX_REQUEST_BODY_BYTES, MCP_PATH, REMOTE_DOCUMENT_MAX_CHARS, createRemoteHandler } from '../src/handler.js';

const BASE = 'http://remote.test';
/** Worker(src/index.ts)와 같은 엔진: 묶은 데이터 + 선수학습 그래프. */
const curriculum = bundledCurriculum();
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

describe('성취수준도 원격에 싣는다', () => {
  it('묶는 데이터(src/data.ts)에 성취수준 파일이 있고, 엔진이 성취수준을 안다', () => {
    const source = readFileSync(new URL('../src/data.ts', import.meta.url), 'utf8');
    expect(source).toMatch(/achievement-levels\/levels\.json/);
    expect(BUNDLED_PACK.achievementLevels).toBeDefined();
    expect(curriculum.hasAchievementLevels()).toBe(true);
  });

  it('get_achievement_levels 를 내놓고, 로컬과 같은 성취수준을 준다', () => {
    expect(availableTools(curriculum).map((tool) => tool.name)).toContain('get_achievement_levels');
    const remote = callTool(curriculum, 'get_achievement_levels', { code: '[10한사1-01-03]' });
    expect(remote.isError).toBeFalsy();
    expect(remote).toEqual(callTool(loadCurriculum(), 'get_achievement_levels', { code: '[10한사1-01-03]' }));
    expect(JSON.stringify(remote)).toContain('한국교육과정평가원');
  });
});

describe('선수학습 그래프도 원격에 싣는다', () => {
  it('묶은 그래프가 로컬 그래프와 같고, find_prerequisites 가 로컬과 같은 답을 준다', () => {
    const localGraph = loadPrerequisiteGraph()!;
    expect(BUNDLED_GRAPH.edgeCount).toBe(localGraph.edgeCount);
    expect(BUNDLED_GRAPH.info.subjectGroups).toEqual(localGraph.info.subjectGroups);
    const local = attachPrerequisiteGraph(loadCurriculum(), localGraph);
    const calls = [
      { code: '[9수01-02]' }, { code: '[6수01-12]', direction: 'both', depth: 2 },
      { code: '[9과07-04]', direction: 'both', depth: 2 },
      { code: '[10공국2-04-02]', direction: 'both', depth: 2 },
      { code: '[6영02-03]', direction: 'both', depth: 2 },
      { code: '[9사(일사)06-01]', direction: 'both', depth: 2 },
    ];
    for (const args of calls) {
      expect(callTool(curriculum, 'find_prerequisites', args)).toEqual(callTool(local, 'find_prerequisites', args));
    }
  });
});

describe('check_alignment 와 get_unit_context (교육과정 데이터만 쓴다)', () => {
  const call = (name: string, args: Record<string, unknown>): any => {
    const result = callTool(curriculum, name, args);
    expect(result.isError, name).toBeFalsy();
    return JSON.parse((result.content[0] as { text: string }).text);
  };

  it('check_alignment 는 원격에서도 성취수준 점검을 하고, 로컬과 결과가 같다', () => {
    const args = { text: '[10한사1-01-03] 채점 기준: 조선의 성립과 정치 운영의 변화를 서술하였는가.', kind: 'rubric' };
    const remote = call('check_alignment', args);
    expect(remote.achievementLevelsCheck.checked).toBe(true);
    const local = JSON.parse((callTool(loadCurriculum(), 'check_alignment', args).content[0] as { text: string }).text);
    expect(remote).toEqual(local);
  });

  it('get_course_plan_context 는 원격에서도 고시 원문(고려 사항, 교수⋅학습·평가)과 성취수준을 주고, 로컬과 같다', () => {
    expect(curriculum.hasTeachingAssessment()).toBe(true);
    const args = { subject: '한국사1' };
    const remote = call('get_course_plan_context', args);
    expect(remote.considerations.areas).toHaveLength(3);
    expect(remote.teaching.sections.map((section: { kind: string }) => section.kind)).toEqual(['direction', 'method']);
    expect(remote.assessment.available).toBe(true);
    expect(remote.achievementLevels.available).toBe(true);
    const local = JSON.parse((callTool(loadCurriculum(), 'get_course_plan_context', args).content[0] as { text: string }).text);
    for (const part of ['standards', 'coreIdeas', 'considerations', 'teaching', 'assessment', 'achievementLevels', 'teachingAssessmentSource']) {
      expect(remote[part], part).toEqual(local[part]);
    }
  });

  it('get_unit_context 는 원격에서도 성취수준이 있다고 알린다', () => {
    const unit = call('get_unit_context', { subject: '한국사1', area: '근대 이전 한국사의 이해' });
    expect(unit.areas[0].standards).toHaveLength(4);
    expect(unit.achievementLevels.available).toBe(true);
  });

  it('한글을 \\uXXXX 로 적어 보내는 클라이언트의 2만 자 글과 코드 10개도 본문 상한 안에 든다 (Python json.dumps 기본)', async () => {
    const escape = (value: string): string => value.replace(/[^\x20-\x7e]/g, (char) => `\\u${char.charCodeAt(0).toString(16).padStart(4, '0')}`);
    const text = '가'.repeat(20_000 - 16) + ' [10한사1-01-03]';
    // 코드 칸도 가장 길게(200자 × 10개) 채운다. 없는 코드라 점검 결과는 "없는 코드"지만 거절되지는 않아야 한다.
    const codes = Array.from({ length: 10 }, (_, index) => `${'나'.repeat(199)}${index}`);
    const body = `{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"check_alignment","arguments":{"text":"${escape(text)}","codes":[${codes.map((code) => `"${escape(code)}"`).join(',')}],"kind":"lesson"}}}`;
    expect(body.length).toBeGreaterThan(130_000);
    expect(body.length).toBeLessThan(MAX_REQUEST_BODY_BYTES);
    const response = await handle(new Request(`${BASE}${MCP_PATH}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream' }, body,
    }));
    expect(response.status).toBe(200);
    const answer = await response.json() as any;
    expect(answer.result.isError).toBeFalsy();
    const data = JSON.parse(answer.result.content[0].text);
    expect(data.textLength).toBeGreaterThan(19_990);
    expect(data.summary.unknownCodes).toBe(10);
  });

  it('한글을 \\uXXXX 로 적어 보내는 6만 자 문서(check_document)도 본문 상한 안에 들고, 원격 글 상한 안내로 답한다', async () => {
    const escape = (value: string): string => value.replace(/[^\x20-\x7e]/g, (char) => `\\u${char.charCodeAt(0).toString(16).padStart(4, '0')}`);
    const text = '가'.repeat(60_000 - 16) + ' [10한사1-01-03]';
    const body = `{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"check_document","arguments":{"text":"${escape(text)}","school_level":"고등학교"}}}`;
    expect(body.length).toBeGreaterThan(350_000);
    expect(body.length).toBeLessThan(MAX_REQUEST_BODY_BYTES);
    const response = await handle(new Request(`${BASE}${MCP_PATH}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream' }, body,
    }));
    expect(response.status).toBe(200);
    const answer = await response.json() as any;
    expect(answer.id).toBe(5);
    expect(answer.result.isError).toBe(true);
    expect(answer.result.content[0].text).toContain('20,000자까지');
  });

  it(`원격 check_document 는 ${REMOTE_DOCUMENT_MAX_CHARS}자까지 처리하고, 넘으면 나눠 부르라고 안내한다`, async () => {
    const call = (text: string) => handle(rpc({ jsonrpc: '2.0', id: 6, method: 'tools/call', params: { name: 'check_document', arguments: { text } } }));
    const ok = await (await call('가'.repeat(REMOTE_DOCUMENT_MAX_CHARS - 12) + ' [9과12-01]')).json() as any;
    expect(ok.result.isError).toBeFalsy();
    expect(JSON.parse(ok.result.content[0].text).summary.codesFound).toBe(1);
    const over = await (await call('가'.repeat(REMOTE_DOCUMENT_MAX_CHARS + 1))).json() as any;
    expect(over.result.isError).toBe(true);
    expect(over.result.content[0].text).toContain('나눠');
  });

  it('예상하지 못한 오류는 내용을 싣지 않고 고정 문구로 답한다 (HTTP 500, 도구 오류)', async () => {
    // 무엇을 읽어도 예외를 내는 엔진: 서버를 만드는 데서 실패한다.
    const exploding = new Proxy({}, { get() { throw new Error('secret-internal-detail'); } }) as typeof curriculum;
    const failed = await createRemoteHandler(exploding)(rpc({ jsonrpc: '2.0', id: 1, method: 'tools/list' }));
    expect(failed.status).toBe(500);
    const failedBody = await failed.text();
    expect(JSON.parse(failedBody).error.message).toBe('서버 내부 오류입니다.');
    expect(failedBody).not.toContain('secret');
    // 도구 안에서 난 예외도 내용 없이 답한다.
    const broken = Object.create(curriculum) as typeof curriculum;
    broken.getStandard = () => { throw new Error('secret-internal-detail'); };
    const response = await createRemoteHandler(broken)(rpc({ jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: 'get_standard', arguments: { code: '9과01-01' } } }));
    const body = await response.text();
    expect(JSON.parse(body).result.isError).toBe(true);
    expect(body).not.toContain('secret');
  });

  it('가장 긴 글(한글 2만 자)도 본문 상한 안에 들어 처리된다', async () => {
    const text = `[10한사1-01-03] ${'조선의 성립과 정치 운영의 변화를 정리한다. '.repeat(900)}`.slice(0, 20_000);
    const request = rpc({ jsonrpc: '2.0', id: 3, method: 'tools/call', params: { name: 'check_alignment', arguments: { text, kind: 'lesson' } } });
    expect(new TextEncoder().encode(JSON.stringify({ text })).length).toBeLessThan(MAX_REQUEST_BODY_BYTES);
    const response = await handle(request);
    expect(response.status).toBe(200);
    const body = await response.json() as any;
    expect(body.result.isError).toBeFalsy();
    expect(JSON.parse(body.result.content[0].text).textLength).toBeGreaterThan(19_990);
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

  it('길이 정보 없이 조금씩 흘려 보내는 본문(chunked)도 상한을 넘으면 413 으로 멈춘다', async () => {
    const chunk = new TextEncoder().encode('a'.repeat(64 * 1024));
    let sent = 0;
    const stream = new ReadableStream<Uint8Array>({
      pull(controller) {
        sent += chunk.byteLength;
        if (sent > MAX_REQUEST_BODY_BYTES * 4) controller.close(); else controller.enqueue(chunk);
      },
    });
    const response = await handle(new Request(`${BASE}${MCP_PATH}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream' },
      body: stream, duplex: 'half',
    } as RequestInit));
    expect(response.status).toBe(413);
    expect(sent).toBeLessThan(MAX_REQUEST_BODY_BYTES * 2); // 끝까지 읽지 않고 상한 근처에서 멈춘다
  });

  it('여러 요청을 묶은 배치는 받지 않는다', async () => {
    const response = await handle(rpc([{ jsonrpc: '2.0', id: 1, method: 'tools/list' }, { jsonrpc: '2.0', id: 2, method: 'tools/list' }]));
    expect(response.status).toBe(400);
    expect(((await response.json()) as any).error.code).toBe(-32600);
  });

  it('id 없는 알림으로 온 너무 긴 check_document 에는 답 본문을 주지 않는다', async () => {
    const response = await handle(rpc({ jsonrpc: '2.0', method: 'tools/call', params: { name: 'check_document', arguments: { text: '가'.repeat(REMOTE_DOCUMENT_MAX_CHARS + 1) } } }));
    expect(response.status).toBe(202);
    expect(await response.text()).toBe('');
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

  it('도구 12개를 내놓는다 (get_achievement_levels, check_document, find_level_evidence, find_prerequisites 포함)', async () => {
    const { tools } = await client.listTools();
    expect(tools.map((tool) => tool.name)).toEqual(['search_curriculum', 'get_standard', 'list_subjects', 'get_subject', 'get_core_ideas', 'get_unit_context', 'get_course_plan_context', 'check_alignment', 'get_achievement_levels', 'check_document', 'find_level_evidence', 'find_prerequisites']);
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
