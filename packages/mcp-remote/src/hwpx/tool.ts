/**
 * 원격 MCP 의 한글 파일 도구: 학습지 내용을 받아 hwpx 를 만들고, 잠깐 보관한 뒤 받을 링크를 돌려준다.
 * ChatGPT 처럼 파일을 직접 만들 수 없는 앱에서도 교사가 한글 파일을 받게 하려는 시제품이다.
 *
 * 보관소는 Workers KV 네임스페이스 바인딩(HWPX_FILES)을 그대로 받는다 (아래 HwpxFileStore 는 KVNamespace 가 이미 맞추는 최소 꼴).
 * 링크는 추측할 수 없는 128비트 무작위 id 이고, KV 의 expirationTtl(1시간)로 저절로 지워진다.
 * KV 읽기는 잠깐 캐시될 수 있어, 만든 시각을 메타데이터에 적어 두고 1시간이 지나면 코드도 거절한다.
 */
import type { ExtraTool } from 'teachwright-mcp';

import { HWPX_RATE_RULES, type RateBlock } from './limit.js';
import { HWPX_LIMITS, HwpxInputError, buildWorksheetHwpx, parseWorksheetSpec, type WorksheetSpec } from './build.js';

/** 받을 링크가 유효한 시간. 교사가 대화에서 바로 받는 용도라 짧게 둔다. */
export const LINK_TTL_MS = 60 * 60 * 1000;
export const FILES_PATH = '/files/';
export const TOOL_NAME = 'make_worksheet_hwpx';
const ID_PATTERN = /^[0-9a-f]{32}$/;
const HWPX_TYPE = 'application/hwp+zip';

/** KV 에 파일과 함께 두는 메타데이터 (직렬화 1024바이트 상한 안: 이름 60자 + 시각). */
export interface FileMeta {
  name: string;
  expires: number;
}

export interface StoredFile {
  value: ReadableStream | null;
  metadata: FileMeta | null;
}

/** KVNamespace 의 put·getWithMetadata 중 여기서 쓰는 꼴. */
export interface HwpxFileStore {
  put(key: string, value: Uint8Array, options: { expirationTtl: number; metadata: FileMeta }): Promise<void>;
  getWithMetadata(key: string, options: { type: 'stream' }): Promise<StoredFile>;
}

function randomId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('');
}

/** 파일 이름: 제목에서 경로·제어 문자를 빼고 60자까지. 없으면 "학습지". */
export function safeFileName(title: string | undefined): string {
  // eslint-disable-next-line no-control-regex
  const base = (title ?? '').replace(/[\\/:*?"<>|\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 60);
  return `${base || '학습지'}.hwpx`;
}

const BLOCK_SCHEMA = {
  type: 'object',
  properties: {
    type: { type: 'string', enum: ['heading', 'paragraph', 'bullets', 'numbered', 'table', 'answer_box', 'blank', 'page_break'] },
    text: { type: 'string', description: 'heading·paragraph 글. **굵게**, __굵게+밑줄__, 줄바꿈 \\n' },
    level: { type: 'integer', minimum: 1, maximum: 6, description: 'heading 단계 (1 큰 글씨, 2 이상 작은 글씨)' },
    align: { type: 'string', enum: ['justify', 'left', 'center', 'right'] },
    items: { type: 'array', items: { type: 'string' }, maxItems: HWPX_LIMITS.items, description: 'bullets·numbered 항목' },
    start: { type: 'integer', minimum: 1, maximum: 99, description: 'numbered 시작 번호' },
    header: { type: 'array', items: { type: 'string' }, maxItems: HWPX_LIMITS.tableCols, description: 'table 머리행' },
    rows: { type: 'array', items: { type: 'array', items: { type: 'string' } }, maxItems: HWPX_LIMITS.tableRows, description: 'table 행 (빈 칸은 "")' },
    widths: { type: 'array', items: { type: 'number' }, description: 'table 열 너비 비율' },
    lines: { type: 'integer', minimum: 1, maximum: HWPX_LIMITS.answerLines, description: 'answer_box 줄 수 (학생이 답을 쓰는 빈 칸)' },
  },
  required: ['type'],
};

const errorText = (text: string) => ({ isError: true, content: [{ type: 'text' as const, text }] });

/** 만들기 제한 문. null 이면 통과 (limit.ts 의 HwpxRateLimits 가 채운다). */
export type CreateGate = () => RateBlock | null;
/** 받기 제한 문. 0 이면 통과, 아니면 기다릴 초. */
export type RateGate = () => number;
const OPEN_CREATE: CreateGate = () => null;
const OPEN_GATE: RateGate = () => 0;

const DAY_MS = 86_400_000;
const KST_OFFSET_MS = 9 * 3_600_000;

/** 하루 몫이 다시 생기는 때 (00:00 UTC = 한국 시간 오전 9시). 한국 시간 기준 "오늘"인지 "내일"인지 가린다. */
export function dailyResetText(nowMs: number): string {
  const reset = Math.floor(nowMs / DAY_MS) * DAY_MS + DAY_MS;
  const sameKoreanDay = Math.floor((nowMs + KST_OFFSET_MS) / DAY_MS) === Math.floor((reset + KST_OFFSET_MS) / DAY_MS);
  return `한국 시간 ${sameKoreanDay ? '오늘' : '내일'} 오전 9시(00:00 UTC)`;
}

/** 못 만들 때 AI 가 할 일: 글로 대신 보여 주고, 플러그인 사용자에게는 한도와 상관없는 길을 알린다. */
const FALLBACK = [
  'AI에게: 링크 없이 끝내지 말고, 만들려던 학습지 내용을 이 대화에 글로 그대로 보여 주세요(제목·문항·표를 위에서부터 순서대로, 표는 표로).',
  '교사는 그 글을 복사해 한글에 붙여 넣어 쓸 수 있다고 알려 주세요.',
  '또 알려 주세요: Claude Code·Codex 플러그인으로 Teachwright를 쓰면 한글 파일을 자기 PC에서 만들어 이 한도와 상관없습니다(https://teachwright.dev/install).',
].join('\n');

/** 하루 한도가 찼을 때 (인스턴스 몫이 찼거나, 계정 전체 KV 쓰기 한도로 저장이 거절됐을 때). */
export function dailyFullText(nowMs: number): string {
  return `오류: 오늘 한글 파일 한도가 찼습니다. 무료로 운영하는 서버라 하루에 만들 수 있는 한글 파일 수가 정해져 있습니다. ${dailyResetText(nowMs)}부터 다시 만들 수 있습니다.\n${FALLBACK}`;
}

/** 1분 한도가 찼을 때. */
export function minuteFullText(retryAfter: number): string {
  return `오류: 지금 한글 파일 요청이 몰려 잠깐 한도가 찼습니다(1분에 ${HWPX_RATE_RULES.createPerClient.limit}개까지). ${retryAfter}초 뒤에 다시 만들 수 있습니다.\n${FALLBACK}`;
}

/** 학습지 hwpx 도구. baseUrl 은 링크 앞부분 (예: https://mcp.teachwright.dev). */
export function hwpxTool(store: HwpxFileStore, baseUrl: string, now: () => number = Date.now, gate: CreateGate = OPEN_CREATE): ExtraTool {
  return {
    name: TOOL_NAME,
    title: '학습지 한글 파일 만들기',
    description: [
      '학습지 내용을 받아 한글(hwpx) 파일을 만들고, 1시간 동안 받을 수 있는 링크를 돌려줍니다.',
      '앱에서 한글 파일을 직접 만들 수 없을 때 씁니다. 성취기준은 먼저 search_curriculum·get_standard 로 확인한 문장만 넣으세요.',
      '학생 이름·번호 같은 개인정보는 넣지 마세요 (빈 칸으로 두면 학생이 씁니다).',
      '받은 링크는 그대로 교사에게 보여 주고, 1시간 뒤에는 받을 수 없다고 알려 주세요.',
      '무료로 운영해 하루에 만들 수 있는 수에 한도가 있습니다. 한도가 차서 오류가 오면 그 안내대로 학습지 내용을 글로 보여 주세요.',
    ].join(' '),
    inputSchema: {
      type: 'object',
      properties: {
        title: { type: 'string', description: '맨 위 가운데 큰 제목 (파일 이름에도 씀)' },
        blocks: { type: 'array', items: BLOCK_SCHEMA, minItems: 1, maxItems: HWPX_LIMITS.blocks, description: '위에서부터 차례로 놓을 블록' },
      },
      required: ['blocks'],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false },
    async call(input) {
      let spec: WorksheetSpec;
      try {
        spec = parseWorksheetSpec(input);
      } catch (error) {
        if (error instanceof HwpxInputError) return errorText(`오류: ${error.message}`);
        throw error;
      }
      // 입력이 맞을 때만 센다 (틀린 입력을 고쳐 다시 부르는 것은 막지 않는다). 막히면 파일을 만들거나 저장하지 않는다.
      const blocked = gate();
      if (blocked?.daily) return errorText(dailyFullText(now()));
      if (blocked) return errorText(minuteFullText(blocked.retryAfter));
      const created = now();
      const bytes = await buildWorksheetHwpx(spec, new Date(created));
      const id = randomId();
      const name = safeFileName(spec.title);
      const expires = created + LINK_TTL_MS;
      try {
        await store.put(id, bytes, { expirationTtl: LINK_TTL_MS / 1000, metadata: { name, expires } });
      } catch {
        // 무료 요금제에서 KV 쓰기 한도(계정 전체 하루 1,000건)를 넘으면 쓰기가 실패한다 (요금은 나가지 않음).
        return errorText(dailyFullText(created));
      }
      const url = `${baseUrl}${FILES_PATH}${id}/${encodeURIComponent(name)}`;
      const until = new Date(expires).toISOString();
      return {
        content: [{ type: 'text', text: `한글 파일을 만들었습니다: ${url}\n이 링크는 ${until}(UTC)까지 1시간 동안 받을 수 있습니다. 파일 이름: ${name} (${bytes.length.toLocaleString('ko-KR')}바이트)` }],
        structuredContent: { url, fileName: name, bytes: bytes.length, expiresAt: until },
      };
    },
  };
}

const NO_STORE_HEADERS = { 'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer' };

const notFound = (): Response => new Response('파일이 없거나 받을 수 있는 시간(1시간)이 지났습니다. 대화에서 다시 만들어 달라고 하세요.\n', {
  status: 404,
  headers: { 'Content-Type': 'text/plain; charset=utf-8', ...NO_STORE_HEADERS },
});

const tooMany = (wait: number): Response => new Response(`받기 요청이 많습니다. ${wait}초 뒤에 다시 눌러 주세요.\n`, {
  status: 429,
  headers: { 'Content-Type': 'text/plain; charset=utf-8', 'Retry-After': String(wait), ...NO_STORE_HEADERS },
});

/** GET·HEAD /files/<id>/<이름> 을 처리한다. 경로가 맞지 않으면 null (다른 처리기로 넘긴다). */
export async function serveHwpxFile(store: HwpxFileStore, request: Request, now: () => number = Date.now, gate: RateGate = OPEN_GATE): Promise<Response | null> {
  const { pathname } = new URL(request.url);
  if (!pathname.startsWith(FILES_PATH)) return null;
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return new Response(null, { status: 405, headers: { Allow: 'GET, HEAD', ...NO_STORE_HEADERS } });
  }
  // 보관소를 읽기 전에 센다 (모양이 틀린 주소를 마구 두드려도 막힌다).
  const wait = gate();
  if (wait > 0) return tooMany(wait);
  const id = pathname.slice(FILES_PATH.length).split('/')[0] ?? '';
  if (!ID_PATTERN.test(id)) return notFound();
  const stored = await store.getWithMetadata(id, { type: 'stream' });
  const expires = Number(stored.metadata?.expires);
  if (!stored.value || !Number.isFinite(expires) || now() > expires) {
    await stored.value?.cancel();
    return notFound();
  }
  const name = stored.metadata?.name ?? '학습지.hwpx';
  const headers = {
    'Content-Type': HWPX_TYPE,
    // 한글 이름은 filename* (RFC 6266), 옛 프로그램용 filename 은 ASCII 로
    'Content-Disposition': `attachment; filename="worksheet.hwpx"; filename*=UTF-8''${encodeURIComponent(name)}`,
    ...NO_STORE_HEADERS,
  };
  if (request.method === 'HEAD') {
    await stored.value.cancel();
    return new Response(null, { status: 200, headers });
  }
  return new Response(stored.value, { status: 200, headers });
}
