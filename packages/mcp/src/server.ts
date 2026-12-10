import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { CallToolRequestSchema, ListToolsRequestSchema, type CallToolResult } from '@modelcontextprotocol/sdk/types.js';
import { CurriculumInputError, type Curriculum } from '@teachwright/curriculum/core';

import { ACHIEVEMENT_LEVELS_TOOL } from './achievement-tool.js';
import { ALIGNMENT_TOOL } from './alignment-tool.js';
import { BASE_TOOLS, type ToolDefinition } from './tools.js';
import { UNIT_CONTEXT_TOOL } from './unit-context-tool.js';
import { ToolInputError, validateArguments } from './validate.js';

export const SERVER_NAME = 'teachwright-mcp';
export const SERVER_VERSION = '0.1.0';

/** 모든 도구. 실제로 내놓는 도구는 엔진에 실린 데이터에 따라 다르다 (availableTools). */
export const TOOLS: readonly ToolDefinition[] = [...BASE_TOOLS, UNIT_CONTEXT_TOOL, ALIGNMENT_TOOL, ACHIEVEMENT_LEVELS_TOOL];
export type { ToolDefinition } from './tools.js';
export { MAX_LEVEL_CODES, MAX_LEVELS_RESPONSE_CHARS } from './achievement-tool.js';
export { MAX_UNIT_CODES, MAX_UNIT_RESPONSE_CHARS } from './unit-context-tool.js';

/**
 * 이 엔진으로 쓸 수 있는 도구. 선택 묶음(성취수준)이 필요한 도구는 그 묶음이 실렸을 때만 준다.
 * 원격 Worker 는 성취수준을 싣지 않으므로 get_achievement_levels 가 빠진다.
 */
export function availableTools(curriculum: Curriculum): ToolDefinition[] {
  return TOOLS.filter((tool) => tool.requires !== 'achievementLevels' || curriculum.hasAchievementLevels());
}
export { ToolInputError, validateArguments } from './validate.js';

const errorResult = (message: string): CallToolResult => ({ isError: true, content: [{ type: 'text', text: `오류: ${message}` }] });

/** 도구 하나를 실행한다. 모든 답에 출처(source)를 붙이고, 잘못된 입력은 한국어 오류로 돌려준다. */
export function callTool(curriculum: Curriculum, name: string, input: unknown): CallToolResult {
  const tools = availableTools(curriculum);
  const tool = tools.find((item) => item.name === name);
  if (!tool) {
    const missingData = TOOLS.some((item) => item.name === name)
      ? ' (이 서버에는 이 도구에 필요한 성취수준 데이터가 실려 있지 않습니다)' : '';
    return errorResult(`'${name}' 도구는 없습니다${missingData}. 쓸 수 있는 도구: ${tools.map((item) => item.name).join(', ')}`);
  }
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
        '단원을 설계할 때는 get_unit_context 로 맥락을 한 번에 받고, 초안을 쓴 뒤 check_alignment 로 성취기준과의 정렬을 점검할 수 있습니다 (참고용 신호이며 판단은 교사가 합니다).',
      ].join(' '),
    },
  );
  server.setRequestHandler(ListToolsRequestSchema, async () => ({
    tools: availableTools(curriculum).map((tool) => ({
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
