import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { CallToolRequestSchema, ListToolsRequestSchema, type CallToolResult } from '@modelcontextprotocol/sdk/types.js';
import { CurriculumInputError, type Curriculum } from '@teachwright/curriculum/core';

import { TOOLS } from './tools.js';
import { ToolInputError, validateArguments } from './validate.js';

export const SERVER_NAME = 'teachwright-mcp';
export const SERVER_VERSION = '0.1.0';

export { TOOLS } from './tools.js';
export { ToolInputError, validateArguments } from './validate.js';

const errorResult = (message: string): CallToolResult => ({ isError: true, content: [{ type: 'text', text: `오류: ${message}` }] });

/** 도구 하나를 실행한다. 모든 답에 출처(source)를 붙이고, 잘못된 입력은 한국어 오류로 돌려준다. */
export function callTool(curriculum: Curriculum, name: string, input: unknown): CallToolResult {
  const tool = TOOLS.find((item) => item.name === name);
  if (!tool) return errorResult(`'${name}' 도구는 없습니다. 쓸 수 있는 도구: ${TOOLS.map((item) => item.name).join(', ')}`);
  try {
    const args = validateArguments(tool.inputSchema, input);
    const citation = curriculum.citation();
    const payload = {
      ...tool.run(curriculum, args),
      source: {
        curriculum: citation.framework,
        notices: citation.notices,
        dataSource: citation.dataSource,
        dataSourceUrl: citation.dataSourceUrl,
        license: citation.license,
        citation: citation.text,
        notes: citation.notes,
      },
    };
    return { content: [{ type: 'text', text: JSON.stringify(payload, null, 2) }] };
  } catch (error) {
    if (error instanceof ToolInputError || error instanceof CurriculumInputError) return errorResult(error.message);
    const detail = error instanceof Error ? error.message : String(error);
    return errorResult(`도구를 실행하다 문제가 생겼습니다 (${detail}). 같은 입력으로 다시 생기면 Teachwright 저장소에 알려 주세요.`);
  }
}

/** 교육과정 엔진을 MCP 도구로 내놓는 서버를 만든다. 전송 방식(stdio 등)은 부르는 쪽이 붙인다. */
export function createServer(curriculum: Curriculum): Server {
  const server = new Server(
    { name: SERVER_NAME, version: SERVER_VERSION, title: 'Teachwright 교육과정' },
    {
      capabilities: { tools: {} },
      instructions: [
        `${curriculum.framework.title}의 성취기준과 핵심 아이디어를 조회하는 서버입니다.`,
        '성취기준을 인용할 때는 기억에 의존하지 말고 반드시 search_curriculum 또는 get_standard 로 코드와 문장을 확인하세요.',
        '답에는 도구 결과의 source(고시 번호, 데이터 출처)를 함께 밝히고, 데이터에 없는 것은 지어내지 말고 "확인 필요"로 표시하세요.',
      ].join(' '),
    },
  );
  server.setRequestHandler(ListToolsRequestSchema, async () => ({
    tools: TOOLS.map((tool) => ({
      name: tool.name,
      title: tool.title,
      description: tool.description,
      inputSchema: tool.inputSchema as unknown as { type: 'object'; [key: string]: unknown },
      annotations: { title: tool.title, readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    })),
  }));
  server.setRequestHandler(CallToolRequestSchema, async (request) => callTool(curriculum, request.params.name, request.params.arguments));
  return server;
}
