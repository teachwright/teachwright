import { WebStandardStreamableHTTPServerTransport } from '@modelcontextprotocol/sdk/server/webStandardStreamableHttp.js';
import type { Curriculum } from '@teachwright/curriculum/core';
import { SERVER_NAME, SERVER_VERSION, createServer } from 'teachwright-mcp';

/** MCP 엔드포인트 경로. */
export const MCP_PATH = '/mcp';
/** 상태 확인 경로. */
export const HEALTH_PATHS: readonly string[] = ['/', '/health'];
/**
 * 요청 본문 상한 (바이트). 가장 큰 정상 입력은 check_document (글 6만 자)이고, 그다음이 check_alignment (글 2만 자 + 코드 10개)이다.
 * 클라이언트에 따라 한글을 UTF-8 (글자당 3바이트)이 아니라 \uXXXX (UTF-16 단위당 6바이트, 예: Python json.dumps 기본)로 보낸다.
 * 그래서 가장 큰 경우는 check_document 글 60,000 × 6 = 360,000 바이트에 JSON-RPC 껍데기와 나머지 인자 1 KB 미만으로 약 361 KB 다
 * (check_alignment 는 글 20,000 × 6 + 코드 10 × 200자 × 6 = 약 133 KB).
 * 6만 자 글이 어떤 인코딩으로 와도 거절되지 않게 400 KiB 로 잡는다. SDK 기본값(4 MiB)보다는 훨씬 작아 남용을 막는다.
 */
export const MAX_REQUEST_BODY_BYTES = 400 * 1024;

/**
 * CORS: 브라우저에서 도는 MCP 클라이언트(예: MCP Inspector)가 부를 수 있을 만큼만 연다.
 * 인증·쿠키를 쓰지 않으므로 credentials 는 허용하지 않는다.
 */
const CORS_HEADERS: Readonly<Record<string, string>> = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'POST, GET, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, Accept, Mcp-Protocol-Version, Mcp-Session-Id, Last-Event-ID',
  'Access-Control-Expose-Headers': 'Mcp-Protocol-Version, Mcp-Session-Id',
  'Access-Control-Max-Age': '86400',
};

function withCors(response: Response): Response {
  const headers = new Headers(response.headers);
  for (const [name, value] of Object.entries(CORS_HEADERS)) headers.set(name, value);
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

const json = (body: unknown, status = 200, extra: Record<string, string> = {}): Response => withCors(new Response(
  JSON.stringify(body, null, 2),
  { status, headers: { 'Content-Type': 'application/json; charset=utf-8', ...extra } },
));

const rpcError = (status: number, code: number, message: string, extra: Record<string, string> = {}): Response => (
  json({ jsonrpc: '2.0', error: { code, message }, id: null }, status, extra)
);

function health(curriculum: Curriculum): Response {
  const { title, counts } = curriculum.framework;
  const citation = curriculum.citation();
  return json({
    status: 'ok',
    name: SERVER_NAME,
    version: SERVER_VERSION,
    transport: 'streamable-http (stateless, JSON responses)',
    endpoint: MCP_PATH,
    curriculum: { title, standards: counts.standards, subjects: counts.subjects },
    dataSource: citation.dataSource,
    dataSourceUrl: citation.dataSourceUrl,
    license: citation.license,
  });
}

/** 상태 없이 POST 한 번을 처리한다. 요청마다 새 서버·전송을 만들어 요청 id 가 섞이지 않게 한다. */
async function handleMcpPost(curriculum: Curriculum, request: Request): Promise<Response> {
  const declared = Number(request.headers.get('content-length') ?? '0');
  if (Number.isFinite(declared) && declared > MAX_REQUEST_BODY_BYTES) {
    return rpcError(413, -32600, `요청 본문이 너무 큽니다 (최대 ${MAX_REQUEST_BODY_BYTES} 바이트).`);
  }
  const server = createServer(curriculum);
  const transport = new WebStandardStreamableHTTPServerTransport({
    // sessionIdGenerator 를 주지 않으면 세션 없는(stateless) 방식이 된다.
    enableJsonResponse: true,
    maxRequestBodySize: MAX_REQUEST_BODY_BYTES,
  });
  try {
    await server.connect(transport);
    // enableJsonResponse 이므로 응답 본문이 다 만들어진 뒤에 돌아온다. 그래서 바로 닫아도 된다.
    return withCors(await transport.handleRequest(request));
  } finally {
    await server.close();
  }
}

/** Worker 의 fetch 처리기. Node 시험에서도 그대로 부를 수 있게 웹 표준 Request/Response 만 쓴다. */
export function createRemoteHandler(curriculum: Curriculum): (request: Request) => Promise<Response> {
  return async (request) => {
    const { pathname } = new URL(request.url);
    if (request.method === 'OPTIONS') return withCors(new Response(null, { status: 204 }));
    if (pathname === MCP_PATH) {
      if (request.method === 'POST') {
        try {
          return await handleMcpPost(curriculum, request);
        } catch {
          // 공개 서버이므로 오류 내용(error.message)은 응답에 싣지 않는다.
          return rpcError(500, -32603, '서버 내부 오류입니다.');
        }
      }
      // 상태 없는 서버라 서버→클라이언트 알림 스트림(GET)과 세션 종료(DELETE)를 열지 않는다 (명세: 405 로 답한다).
      return rpcError(405, -32000, '이 서버는 상태 없이 POST 만 받습니다.', { Allow: 'POST, OPTIONS' });
    }
    if (HEALTH_PATHS.includes(pathname) && (request.method === 'GET' || request.method === 'HEAD')) return health(curriculum);
    return json({ error: `없는 경로입니다: ${pathname}. MCP 주소는 ${MCP_PATH} 입니다.` }, 404);
  };
}
