import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { CallToolRequestSchema, ListToolsRequestSchema, type CallToolResult } from '@modelcontextprotocol/sdk/types.js';
import { CurriculumInputError, type Curriculum } from '@teachwright/curriculum/core';

import { ACHIEVEMENT_LEVELS_TOOL } from './achievement-tool.js';
import { ALIGNMENT_TOOL } from './alignment-tool.js';
import { callWordInstructions, withCallWord } from './call-words.js';
import { COURSE_PLAN_CONTEXT_TOOL } from './course-plan-tool.js';
import { DOCUMENT_TOOL, documentTool } from './document-tool.js';
import { PREREQUISITES_TOOL, hasPrerequisiteGraph } from './graph-tool.js';
import { LEVEL_EVIDENCE_TOOL } from './level-evidence-tool.js';
import { SERVER_ICONS } from './mark.js';
import { BASE_TOOLS, renderResult, type ToolDefinition } from './tools.js';
import { UNIT_CONTEXT_TOOL } from './unit-context-tool.js';
import { ToolInputError, validateArguments } from './validate.js';

export const SERVER_NAME = 'teachwright-mcp';
export const SERVER_VERSION = '1.1.0';

/** 모든 도구. 실제로 내놓는 도구는 엔진에 실린 데이터에 따라 다르다 (availableTools). */
export const TOOLS: readonly ToolDefinition[] = [
  ...BASE_TOOLS, UNIT_CONTEXT_TOOL, COURSE_PLAN_CONTEXT_TOOL, ALIGNMENT_TOOL, ACHIEVEMENT_LEVELS_TOOL, DOCUMENT_TOOL, LEVEL_EVIDENCE_TOOL, PREREQUISITES_TOOL,
];
export type { ToolDefinition } from './tools.js';
export { MARK_SVG, SERVER_ICONS } from './mark.js';
export { CALL_WORDS, callWordInstructions, callWordNote, type CallWord } from './call-words.js';
export { MAX_LEVEL_CODES, MAX_LEVELS_RESPONSE_CHARS } from './achievement-tool.js';
export { MAX_UNIT_CODES, MAX_UNIT_RESPONSE_CHARS } from './unit-context-tool.js';
export { MAX_ALIGNMENT_RESPONSE_CHARS } from './alignment-tool.js';
export { MAX_DOCUMENT_RESPONSE_CHARS } from './document-tool.js';
export { COURSE_PLAN_SECTIONS, MAX_COURSE_PLAN_RESPONSE_CHARS } from './course-plan-tool.js';
export { MAX_GRAPH_DEPTH, MAX_GRAPH_RESPONSE_CHARS, MAX_GRAPH_RESULTS, attachPrerequisiteGraph, hasPrerequisiteGraph } from './graph-tool.js';

/**
 * 이 엔진으로 쓸 수 있는 도구. 선택 묶음(성취수준)이 필요한 도구는 그 묶음이 실렸을 때만 준다.
 * 성취수준을 싣지 않은 엔진(--no-achievement-levels 등)에서는 get_achievement_levels·find_level_evidence 가 빠진다.
 * 선수학습 그래프를 붙이지 않은 엔진(attachPrerequisiteGraph 안 함)에서는 find_prerequisites 가 빠진다.
 */
export function availableTools(curriculum: Curriculum, limits: ServerLimits = {}): ToolDefinition[] {
  return TOOLS.filter((tool) => {
    if (tool.requires === 'achievementLevels') return curriculum.hasAchievementLevels();
    if (tool.requires === 'prerequisiteGraph') return hasPrerequisiteGraph(curriculum);
    return true;
  }).map((tool) => (tool === DOCUMENT_TOOL && limits.documentMaxChars !== undefined ? documentTool(limits.documentMaxChars) : tool))
    .map((tool) => ({ ...tool, description: withCallWord(tool.name, tool.description) }));
}

/** 서버를 놓는 곳에 따라 낮추는 상한. 원격(Worker)은 요청당 CPU 시간 때문에 check_document 글 상한을 낮춘다. 도구 설명과 입력 검사에 함께 반영된다. */
export interface ServerLimits {
  /** check_document 가 받는 글 상한 (글자). 안 주면 엔진 상한(6만 자). */
  documentMaxChars?: number;
}

/**
 * 서버를 놓는 곳에서만 더하는 도구 (예: 원격 서버가 한글 파일을 만들어 받을 링크로 돌려주는 도구).
 * 교육과정 엔진 밖의 일(저장소·링크)을 하므로 비동기로 돌고, 입력 검사와 오류 문구도 도구가 맡는다.
 */
export interface ExtraTool {
  name: string;
  title: string;
  description: string;
  inputSchema: { type: 'object'; [key: string]: unknown };
  annotations: { readOnlyHint: boolean; destructiveHint: boolean; idempotentHint: boolean; openWorldHint: boolean };
  call: (input: unknown) => Promise<CallToolResult>;
}

/** 선택 묶음이 없어 빠진 도구를 불렀을 때 붙이는 설명. */
const MISSING_DATA: Record<NonNullable<ToolDefinition['requires']>, string> = {
  achievementLevels: '성취수준 데이터',
  prerequisiteGraph: '선수학습 그래프 데이터',
};
export { ToolInputError, validateArguments } from './validate.js';

/** 예상하지 못한 오류에 답하는 고정 문구. */
export const UNEXPECTED_ERROR = '도구를 실행하다 문제가 생겼습니다. 같은 입력으로 다시 생기면 Teachwright 저장소에 알려 주세요.';

const errorResult = (message: string): CallToolResult => ({ isError: true, content: [{ type: 'text', text: `오류: ${message}` }] });

/** 도구 하나를 실행한다. 모든 답에 출처(source)를 붙이고, 잘못된 입력은 한국어 오류로 돌려준다. */
export function callTool(curriculum: Curriculum, name: string, input: unknown, limits: ServerLimits = {}): CallToolResult {
  const tools = availableTools(curriculum, limits);
  const tool = tools.find((item) => item.name === name);
  if (!tool) {
    const requires = TOOLS.find((item) => item.name === name)?.requires;
    const missingData = requires ? ` (이 서버에는 이 도구에 필요한 ${MISSING_DATA[requires]}가 실려 있지 않습니다)` : '';
    return errorResult(`'${name}' 도구는 없습니다${missingData}. 쓸 수 있는 도구: ${tools.map((item) => item.name).join(', ')}`);
  }
  try {
    const args = validateArguments(tool.inputSchema, input);
    return { content: [{ type: 'text', text: renderResult(curriculum, tool.run(curriculum, args)) }] };
  } catch (error) {
    if (error instanceof ToolInputError || error instanceof CurriculumInputError) return errorResult(error.message);
    // 예상하지 못한 오류의 내용(error.message)은 싣지 않는다. 이 함수는 공개 원격 서버도 쓰므로 내부 사정이 새지 않게 고정 문구로 답한다.
    return errorResult(UNEXPECTED_ERROR);
  }
}

/** 교육과정 엔진을 MCP 도구로 내놓는 서버를 만든다. 전송 방식(stdio 등)은 부르는 쪽이 붙인다. */
export function createServer(curriculum: Curriculum, limits: ServerLimits = {}, extraTools: readonly ExtraTool[] = []): Server {
  const toolNames = new Set([...availableTools(curriculum, limits), ...extraTools].map((tool) => tool.name));
  const server = new Server(
    { name: SERVER_NAME, version: SERVER_VERSION, title: 'Teachwright', icons: SERVER_ICONS },
    {
      capabilities: { tools: {} },
      instructions: [
        `${curriculum.framework.title}의 성취기준과 핵심 아이디어를 조회하는 서버입니다.`,
        callWordInstructions(toolNames), // 앱이 긴 안내문을 뒤에서 자를 수 있어 앞에 둔다
        '성취기준을 인용할 때는 기억에 의존하지 말고 반드시 search_curriculum 또는 get_standard 로 코드와 문장을 확인하세요.',
        '답에는 도구 결과의 source(고시 번호, 데이터 출처)를 함께 밝히고, 데이터에 없는 것은 지어내지 말고 "확인 필요"로 표시하세요.',
        '교과진도평가계획처럼 과목 전체를 다룰 때는 get_course_plan_context 로 성취기준, 고려 사항, 교수⋅학습·평가의 방향과 방법을 한 번에 받습니다.',
        '단원을 설계할 때는 get_unit_context 로 맥락을 한 번에 받고, 초안을 쓴 뒤 check_alignment 로 성취기준과의 정렬을 점검할 수 있습니다 (참고용 신호이며 판단은 교사가 합니다).',
        '평가계획서·지도안·세특 초안처럼 성취기준 코드와 문장이 적힌 문서는 다 쓴 뒤 check_document 로 없는 코드, 원문과 다른 문장, 과목·학교급 섞임을 점검할 수 있습니다.',
        '학생 기록의 성취수준(초등 A~C, 중·고 A~E 등) 근거를 정리할 때는 find_level_evidence 로 기록 속 근거 문장을 찾을 수 있습니다 (등급 판정은 교사가 하며 학생부 문장에 등급을 쓰지 않습니다).',
        ...(hasPrerequisiteGraph(curriculum)
          ? ['진단평가·보충 학습을 위해 앞 학년의 선수 성취기준이나 다음 학년의 후속 성취기준이 필요하면 find_prerequisites 를 씁니다 (규칙으로 만든 참고용 연결이며 근거와 method 를 함께 밝힙니다. 다른 교과와 이어진 과목 사이 연결은 relation 이 cross_subject 이고 모두 검수 전입니다).']
          : []),
      ].filter(Boolean).join(' '),
    },
  );
  server.setRequestHandler(ListToolsRequestSchema, async () => ({
    tools: availableTools(curriculum, limits).map((tool) => ({
      name: tool.name,
      title: tool.title,
      description: tool.description,
      inputSchema: tool.inputSchema as unknown as { type: 'object'; [key: string]: unknown },
      annotations: { title: tool.title, readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    })).concat(extraTools.map((tool) => ({
      name: tool.name,
      title: tool.title,
      description: withCallWord(tool.name, tool.description),
      inputSchema: tool.inputSchema,
      annotations: { title: tool.title, ...tool.annotations },
    }))),
  }));
  server.setRequestHandler(CallToolRequestSchema, async (request) => {
    const extra = extraTools.find((tool) => tool.name === request.params.name);
    if (!extra) return callTool(curriculum, request.params.name, request.params.arguments, limits);
    try {
      return await extra.call(request.params.arguments);
    } catch {
      return errorResult(UNEXPECTED_ERROR);
    }
  });
  return server;
}
