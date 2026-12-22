/**
 * 원격 MCP 의 한글 파일 도구: 문서 내용을 받아 hwpx 를 만들고, 잠깐 보관한 뒤 받을 링크를 돌려준다.
 * ChatGPT 처럼 파일을 직접 만들 수 없는 앱에서도 교사가 한글 파일을 받게 한다. 문서 종류(학습지·채점 기준표·수업지도안)는
 * documents.ts 에 있고, 여기서는 모든 문서에 같은 검사 → 한도 → 만들기 → 보관 → 링크 순서를 붙인다.
 *
 * 보관소는 Workers KV 네임스페이스 바인딩(HWPX_FILES)을 그대로 받는다 (아래 HwpxFileStore 는 KVNamespace 가 이미 맞추는 최소 꼴).
 * 링크는 추측할 수 없는 128비트 무작위 id 이고, KV 의 expirationTtl(1시간)로 저절로 지워진다.
 * KV 읽기는 잠깐 캐시될 수 있어, 만든 시각을 메타데이터에 적어 두고 1시간이 지나면 코드도 거절한다.
 */
import type { ExtraTool } from 'teachwright-mcp';

import { HWPX_RATE_RULES, type RateBlock } from './limit.js';
import { HwpxInputError } from './build.js';
import { realNewlines } from './newlines.js';
import { HWPX_DOCUMENTS, WORKSHEET_DOCUMENT, type HwpxDocument, type PreparedDocument } from './documents.js';

export { TOOL_NAME, safeFileName } from './documents.js';

/** 받을 링크가 유효한 시간. 교사가 대화에서 바로 받는 용도라 짧게 둔다. */
export const LINK_TTL_MS = 60 * 60 * 1000;
export const FILES_PATH = '/files/';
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

/** 못 만들 때 AI 가 할 일: 글로 대신 보여 주고, 플러그인 사용자에게는 한도와 상관없는 길을 알린다. noun 은 문서 이름(학습지 등). */
const fallback = (noun: string): string => [
  `AI에게: 링크 없이 끝내지 말고, 만들려던 ${noun} 내용을 이 대화에 글로 그대로 보여 주세요(제목·문항·표를 위에서부터 순서대로, 표는 표로).`,
  '교사는 그 글을 복사해 한글에 붙여 넣어 쓸 수 있다고 알려 주세요.',
  '또 알려 주세요: Claude Code·Codex 플러그인으로 Teachwright를 쓰면 한글 파일을 자기 PC에서 만들어 이 한도와 상관없습니다(https://teachwright.dev/install).',
].join('\n');

/** 하루 한도가 찼을 때 (인스턴스 몫이 찼거나, 계정 전체 KV 쓰기 한도로 저장이 거절됐을 때). */
export function dailyFullText(nowMs: number, noun = '학습지'): string {
  return `오류: 오늘 한글 파일 한도가 찼습니다. 무료로 운영하는 서버라 하루에 만들 수 있는 한글 파일 수가 정해져 있습니다. ${dailyResetText(nowMs)}부터 다시 만들 수 있습니다.\n${fallback(noun)}`;
}

/** 1분 한도가 찼을 때. */
export function minuteFullText(retryAfter: number, noun = '학습지'): string {
  return `오류: 지금 한글 파일 요청이 몰려 잠깐 한도가 찼습니다(1분에 ${HWPX_RATE_RULES.createPerClient.limit}개까지). ${retryAfter}초 뒤에 다시 만들 수 있습니다.\n${fallback(noun)}`;
}

const COMMON_DESCRIPTION = (noun: string): string[] => [
  '학생 이름·번호 같은 개인정보는 넣지 마세요 (빈 칸으로 두면 학생이 씁니다).',
  '받은 링크는 그대로 교사에게 보여 주고, 1시간 뒤에는 받을 수 없다고 알려 주세요.',
  `무료로 운영해 하루에 만들 수 있는 수에 한도가 있습니다. 한도가 차서 오류가 오면 그 안내대로 ${noun} 내용을 글로 보여 주세요.`,
];

/** 문서 하나의 한글 파일 도구. baseUrl 은 링크 앞부분 (예: https://mcp.teachwright.dev). 하루 한도는 모든 문서가 함께 쓴다. */
export function documentTool(doc: HwpxDocument, store: HwpxFileStore, baseUrl: string, now: () => number = Date.now, gate: CreateGate = OPEN_CREATE): ExtraTool {
  return {
    name: doc.name,
    title: doc.title,
    description: [...doc.description, ...COMMON_DESCRIPTION(doc.noun)].join(' '),
    inputSchema: doc.inputSchema,
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false },
    async call(input) {
      let prepared: PreparedDocument;
      try {
        prepared = doc.prepare(realNewlines(input));
      } catch (error) {
        if (error instanceof HwpxInputError) return errorText(`오류: ${error.message}`);
        throw error;
      }
      // 입력이 맞을 때만 센다 (틀린 입력을 고쳐 다시 부르는 것은 막지 않는다). 막히면 파일을 만들거나 저장하지 않는다.
      const blocked = gate();
      if (blocked?.daily) return errorText(dailyFullText(now(), doc.noun));
      if (blocked) return errorText(minuteFullText(blocked.retryAfter, doc.noun));
      const created = now();
      let bytes: Uint8Array;
      try {
        bytes = await prepared.build(new Date(created));
      } catch (error) {
        // prepare 가 본문까지 만들어 두므로 여기서는 묶기만 한다. 그래도 입력 오류가 오면 안내로 돌려준다
        if (error instanceof HwpxInputError) return errorText(`오류: ${error.message}`);
        throw error;
      }
      const name = prepared.fileName;
      const id = randomId();
      const expires = created + LINK_TTL_MS;
      try {
        await store.put(id, bytes, { expirationTtl: LINK_TTL_MS / 1000, metadata: { name, expires } });
      } catch {
        // 무료 요금제에서 KV 쓰기 한도(계정 전체 하루 1,000건)를 넘으면 쓰기가 실패한다 (요금은 나가지 않음).
        return errorText(dailyFullText(created, doc.noun));
      }
      const url = `${baseUrl}${FILES_PATH}${id}/${encodeURIComponent(name)}`;
      const until = new Date(expires).toISOString();
      const warnings = prepared.warnings ?? [];
      const notes = prepared.notes ?? [];
      const notice = warnings.length ? `\n확인 필요 (교사에게 알리고, 틀렸으면 고쳐 다시 만드세요):\n${warnings.map((line) => `- ${line}`).join('\n')}` : '';
      return {
        content: [{ type: 'text', text: `한글 파일을 만들었습니다: ${url}\n이 링크는 ${until}(UTC)까지 1시간 동안 받을 수 있습니다. 파일 이름: ${name} (${bytes.length.toLocaleString('ko-KR')}바이트)${notice}${notes.map((line) => `\n${line}`).join('')}` }],
        structuredContent: { url, fileName: name, bytes: bytes.length, expiresAt: until, ...(warnings.length ? { warnings } : {}), ...(notes.length ? { notes } : {}) },
      };
    },
  };
}

/** 학습지 hwpx 도구. */
export function hwpxTool(store: HwpxFileStore, baseUrl: string, now: () => number = Date.now, gate: CreateGate = OPEN_CREATE): ExtraTool {
  return documentTool(WORKSHEET_DOCUMENT, store, baseUrl, now, gate);
}

export function hwpxTools(store: HwpxFileStore, baseUrl: string, now: () => number = Date.now, gate: CreateGate = OPEN_CREATE): ExtraTool[] {
  return HWPX_DOCUMENTS.map((doc) => documentTool(doc, store, baseUrl, now, gate));
}

/** RFC 5987 attr-char 밖인 ' ( ) * 까지 % 로 바꾼다. */
const rfc5987 = (value: string): string => encodeURIComponent(value).replace(/['()*]/g, (ch) => `%${ch.charCodeAt(0).toString(16).toUpperCase()}`);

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
    'Content-Disposition': `attachment; filename="worksheet.hwpx"; filename*=UTF-8''${rfc5987(name)}`,
    ...NO_STORE_HEADERS,
  };
  if (request.method === 'HEAD') {
    await stored.value.cancel();
    return new Response(null, { status: 200, headers });
  }
  return new Response(stored.value, { status: 200, headers });
}
