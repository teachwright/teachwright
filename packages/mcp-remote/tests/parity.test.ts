/**
 * 로컬 서버(callTool)와 원격 Worker 처리기(JSON-RPC)의 결과가 같은지: 도구 점검 입력 전부(packages/mcp/tests/audit-cases.ts)를
 * 두 쪽에 넣어 본다. 다른 것은 의도한 차이(check_document 글 상한: 원격 2만 자)와 MCP 규격 단계 오류(객체가 아닌 arguments)뿐이다.
 */
import { loadCurriculum, loadPrerequisiteGraph } from '@teachwright/curriculum';
import { attachPrerequisiteGraph, availableTools, callTool } from 'teachwright-mcp';
import { describe, expect, it } from 'vitest';

import { buildCases } from '../../mcp/tests/audit-cases.js';
import { bundledCurriculum } from '../src/data.js';
import { MCP_PATH, REMOTE_DOCUMENT_MAX_CHARS, createRemoteHandler } from '../src/handler.js';

const local = attachPrerequisiteGraph(loadCurriculum(), loadPrerequisiteGraph()!);
const handle = createRemoteHandler(bundledCurriculum());
const LIMITS = { documentMaxChars: REMOTE_DOCUMENT_MAX_CHARS };

async function remote(method: string, params: unknown): Promise<any> {
  const response = await handle(new Request(`http://remote.test${MCP_PATH}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream' },
    body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }),
  }));
  return response.json();
}

const isObjectInput = (input: unknown): boolean => input === undefined || (typeof input === 'object' && input !== null && !Array.isArray(input));
const CASES = buildCases();

describe('로컬과 원격: 같은 입력, 같은 결과', () => {
  it(`점검 입력 ${CASES.length}건 가운데 객체가 아닌 입력(MCP 규격 단계에서 거절)을 뺀 모든 건이 글자 하나까지 같다`, async () => {
    const differences: string[] = [];
    let compared = 0;
    for (const { tool, cat, input } of CASES) {
      if (!isObjectInput(input)) continue;
      const expected = callTool(local, tool, input, LIMITS);
      const reply = await remote('tools/call', { name: tool, ...(input === undefined ? {} : { arguments: input }) });
      const actual = reply.result;
      compared += 1;
      const sameText = actual?.content?.[0]?.text === (expected.content[0] as { text: string }).text;
      const sameError = (actual?.isError === true) === (expected.isError === true);
      // check_document 의 원격 글 상한은 요청을 읽는 단계에서 먼저 걸러 안내 문구가 다르다 (둘 다 한국어 오류, 나눠 부르라는 안내).
      const oversized = tool === 'check_document' && typeof (input as { text?: unknown })?.text === 'string' && (input as { text: string }).text.length > REMOTE_DOCUMENT_MAX_CHARS;
      if (oversized) {
        if (!(actual?.isError === true && expected.isError === true)) differences.push(`${tool}/${cat}: 글 상한 초과가 오류가 아님`);
        continue;
      }
      if (!sameText || !sameError) differences.push(`${tool}/${cat} ${JSON.stringify(input)?.slice(0, 60)}`);
    }
    expect(compared).toBeGreaterThan(650);
    expect(differences).toEqual([]);
  });

  it('원격이 알리는 도구 목록(이름, 설명, 입력 형식)이 로컬 서버가 같은 상한으로 알리는 것과 같다 (check_document 는 2만 자)', async () => {
    const reply = await remote('tools/list', {});
    const expected = availableTools(local, LIMITS);
    expect(reply.result.tools.map((tool: any) => tool.name)).toEqual(expected.map((tool) => tool.name));
    for (const tool of reply.result.tools) {
      const want = expected.find((item) => item.name === tool.name)!;
      expect(tool.description, tool.name).toBe(want.description);
      expect(tool.inputSchema, tool.name).toEqual(want.inputSchema);
    }
    const document = reply.result.tools.find((tool: any) => tool.name === 'check_document');
    expect(document.inputSchema.properties.text.maxLength).toBe(REMOTE_DOCUMENT_MAX_CHARS);
    expect(document.description).toContain('글은 20,000자까지');
    expect(availableTools(local).find((tool) => tool.name === 'check_document')!.inputSchema.properties.text!.maxLength).toBe(60_000);
  });
});
