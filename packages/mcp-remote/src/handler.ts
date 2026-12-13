import { WebStandardStreamableHTTPServerTransport } from '@modelcontextprotocol/sdk/server/webStandardStreamableHttp.js';
import type { Curriculum } from '@teachwright/curriculum/core';
import { SERVER_NAME, SERVER_VERSION, createServer } from 'teachwright-mcp';

import { HwpxRateLimits, clientKey, type HwpxRateRules } from './hwpx/limit.js';
import { hwpxTools, serveHwpxFile, type HwpxFileStore } from './hwpx/tool.js';
import { LANDING_HEADERS, wantsHtml } from './landing.js';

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
 * 원격 서버에서만 쓰는 check_document 글 상한 (글자). 무료 요금제의 요청당 CPU 10ms 안에 들도록
 * 로컬(6만 자)보다 낮춘다. 2026-12-10 측정: 없는 코드만 든 2만 자 글이 데운 상태에서 약 6~10ms, 6만 자 최악은 10ms 를 넘었다.
 */
export const REMOTE_DOCUMENT_MAX_CHARS = 20_000;

type RpcMessage = { id?: unknown; method?: unknown; params?: { name?: unknown; arguments?: { text?: unknown } } };

const isRecord = (value: unknown): value is RpcMessage => typeof value === 'object' && value !== null && !Array.isArray(value);

/** check_document 호출인데 글이 원격 상한을 넘는가. */
function isOversizedDocumentCall(message: RpcMessage): boolean {
  const text = message.params?.arguments?.text;
  return message.method === 'tools/call' && message.params?.name === 'check_document'
    && typeof text === 'string' && text.length > REMOTE_DOCUMENT_MAX_CHARS;
}

function documentTooLong(id: unknown): Response {
  const limit = REMOTE_DOCUMENT_MAX_CHARS.toLocaleString('ko-KR');
  return json({
    jsonrpc: '2.0',
    id,
    result: {
      isError: true,
      content: [{ type: 'text', text: `오류: 원격 서버에서는 check_document 글을 ${limit}자까지 받습니다. 문서를 ${limit}자 이하로 나눠 여러 번 불러 주세요. (로컬 MCP 는 6만 자까지 받습니다.)` }],
    },
  });
}

class BodyTooLarge extends Error {}

/**
 * 본문을 바이트 수를 세며 읽는다. Content-Length 가 없는 스트림(chunked)도 상한을 넘는 순간 멈춘다.
 * SDK 에는 읽어서 파싱한 값(parsedBody)을 넘기므로 본문을 한 번만 읽고 한 번만 파싱한다.
 */
async function readBodyText(request: Request, limit: number): Promise<string> {
  if (!request.body) return '';
  const reader = request.body.getReader();
  const decoder = new TextDecoder();
  let total = 0;
  let text = '';
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > limit) {
      await reader.cancel();
      throw new BodyTooLarge();
    }
    text += decoder.decode(value, { stream: true });
  }
  return text + decoder.decode();
}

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

function health(curriculum: Curriculum, extra: Record<string, string> = {}): Response {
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
  }, 200, extra);
}

/** 원격 처리기 선택 사항. landingHtml 을 주면 브라우저로 연 첫 화면(/)에 이 HTML 을 보여 준다. */
export interface RemoteHandlerOptions {
  landingHtml?: string;
  /** 한글 파일 요청 수 제한 값 (시험용). 없으면 limit.ts 의 HWPX_RATE_RULES. */
  hwpxRateRules?: HwpxRateRules;
}

/** 첫 화면(/)의 HTML 응답. HEAD 에는 본문을 싣지 않는다. */
function landing(html: string, method: string): Response {
  return new Response(method === 'HEAD' ? null : html, { status: 200, headers: LANDING_HEADERS });
}

/** 상태 없이 POST 한 번을 처리한다. 요청마다 새 서버·전송을 만들어 요청 id 가 섞이지 않게 한다. */
async function handleMcpPost(curriculum: Curriculum, request: Request, files?: { store: HwpxFileStore; limits: HwpxRateLimits }): Promise<Response> {
  const declared = Number(request.headers.get('content-length') ?? '0');
  if (Number.isFinite(declared) && declared > MAX_REQUEST_BODY_BYTES) {
    return rpcError(413, -32600, `요청 본문이 너무 큽니다 (최대 ${MAX_REQUEST_BODY_BYTES} 바이트).`);
  }
  let raw: string;
  try {
    raw = await readBodyText(request, MAX_REQUEST_BODY_BYTES);
  } catch (error) {
    if (error instanceof BodyTooLarge) return rpcError(413, -32600, `요청 본문이 너무 큽니다 (최대 ${MAX_REQUEST_BODY_BYTES} 바이트).`);
    throw error;
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return rpcError(400, -32700, 'JSON 을 읽을 수 없습니다.');
  }
  // MCP 최신 규격은 여러 요청을 한 번에 묶는 배치를 쓰지 않는다. 남용 판단을 단순하게 하려고 받지 않는다.
  if (Array.isArray(parsed)) return rpcError(400, -32600, '여러 요청을 한 번에 묶어 보내는 방식(배치)은 받지 않습니다. 하나씩 보내 주세요.');
  if (isRecord(parsed) && isOversizedDocumentCall(parsed)) {
    // id 가 없는 알림에는 답하지 않는다 (규격). 도구 호출은 원래 id 가 있다.
    if (!('id' in parsed)) return withCors(new Response(null, { status: 202 }));
    return documentTooLong(parsed.id);
  }
  // 한글 파일 도구는 보관소(KV 바인딩)가 있을 때만 내놓는다. 링크는 요청이 온 주소로 만든다.
  const client = clientKey(request);
  const extraTools = files
    ? hwpxTools(files.store, new URL(request.url).origin, Date.now, () => files.limits.create(client, Date.now()))
    : [];
  const server = createServer(curriculum, { documentMaxChars: REMOTE_DOCUMENT_MAX_CHARS }, extraTools);
  const transport = new WebStandardStreamableHTTPServerTransport({
    // sessionIdGenerator 를 주지 않으면 세션 없는(stateless) 방식이 된다.
    enableJsonResponse: true,
    maxRequestBodySize: MAX_REQUEST_BODY_BYTES,
  });
  try {
    await server.connect(transport);
    // enableJsonResponse 이므로 응답 본문이 다 만들어진 뒤에 돌아온다. 그래서 바로 닫아도 된다.
    return withCors(await transport.handleRequest(request, { parsedBody: parsed }));
  } finally {
    await server.close();
  }
}

/**
 * Worker 의 fetch 처리기. Node 시험에서도 그대로 부를 수 있게 웹 표준 Request/Response 만 쓴다.
 * fileStore(KV 바인딩)를 주면 한글 파일 도구와 받기 경로(/files/…)가 켜진다. 없으면 지금과 똑같이 돈다.
 */
export function createRemoteHandler(curriculum: Curriculum, options: RemoteHandlerOptions = {}): (request: Request, fileStore?: HwpxFileStore) => Promise<Response> {
  // 요청 수 제한은 처리기(= Worker 인스턴스)마다 하나. 요청 사이에 이어서 센다.
  const limits = new HwpxRateLimits(options.hwpxRateRules);
  return async (request, fileStore) => {
    const { pathname } = new URL(request.url);
    if (request.method === 'OPTIONS') return withCors(new Response(null, { status: 204 }));
    const files = fileStore ? { store: fileStore, limits } : undefined;
    if (files) {
      const client = clientKey(request);
      const file = await serveHwpxFile(files.store, request, Date.now, () => limits.download(client, Date.now()));
      if (file) return file;
    }
    if (pathname === MCP_PATH) {
      if (request.method === 'POST') {
        try {
          return await handleMcpPost(curriculum, request, files);
        } catch {
          // 공개 서버이므로 오류 내용(error.message)은 응답에 싣지 않는다.
          return rpcError(500, -32603, '서버 내부 오류입니다.');
        }
      }
      // 상태 없는 서버라 서버→클라이언트 알림 스트림(GET)과 세션 종료(DELETE)를 열지 않는다 (명세: 405 로 답한다).
      return rpcError(405, -32000, '이 서버는 상태 없이 POST 만 받습니다.', { Allow: 'POST, OPTIONS' });
    }
    if (HEALTH_PATHS.includes(pathname) && (request.method === 'GET' || request.method === 'HEAD')) {
      if (pathname !== '/') return health(curriculum);
      // 첫 화면은 Accept 에 따라 답이 갈리므로 Vary: Accept 를 붙여 캐시가 섞지 않게 한다.
      if (options.landingHtml !== undefined && wantsHtml(request)) return landing(options.landingHtml, request.method);
      return health(curriculum, { Vary: 'Accept' });
    }
    return json({ error: `없는 경로입니다: ${pathname}. MCP 주소는 ${MCP_PATH} 입니다.` }, 404);
  };
}
