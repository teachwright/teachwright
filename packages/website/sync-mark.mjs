/**
 * 로고, README 배너 두 개, 서버용 마크(packages/mcp/src/mark.ts)를 src/mark.mjs 에서 다시 만든다.
 * 실행: npm run mark:sync (고치기) · node sync-mark.mjs --check (다르면 실패만, 파일은 그대로)
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { inflateSync } from 'node:zlib';

import { SERVER_ICON_SIZE, logoSvg, markPng, pngLines, replaceBannerMark, serverMarkSource } from './src/mark.mjs';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..', '..');
export const LOGO = 'docs/assets/readme/logo.svg';
export const BANNERS = ['docs/assets/readme/banner-light.svg', 'docs/assets/readme/banner-dark.svg'];
export const SERVER_MARK = 'packages/mcp/src/mark.ts';

/** 적힌 PNG 의 화소가 지금 마크와 같으면 그대로 쓴다. 압축 결과는 Node 판마다 다를 수 있어 풀어서 견준다. */
function serverPng(current) {
  const written = /base64,([A-Za-z0-9+/=]+)/.exec(current)?.[1] ?? '';
  const fresh = markPng(SERVER_ICON_SIZE).toString('base64');
  const [old, next] = [written, fresh].map((text) => Buffer.from(text, 'base64'));
  if (old.length < 57 || !old.subarray(0, 33).equals(next.subarray(0, 33))) return fresh;
  try {
    const data = old.subarray(41, 41 + old.readUInt32BE(33));
    return inflateSync(data).equals(pngLines(SERVER_ICON_SIZE)) ? written : fresh;
  } catch {
    return fresh;   // 깨진 PNG 는 새로 만든 것으로 바꾼다
  }
}

const MAKERS = {
  [LOGO]: logoSvg,
  ...Object.fromEntries(BANNERS.map((path) => [path, replaceBannerMark])),
  [SERVER_MARK]: (current) => serverMarkSource(serverPng(current)),
};

/** 마크가 원본과 다른 파일 목록. write 가 참이면 그 파일을 고쳐 쓴다. read 는 시험에서 바꿔 넣는다. */
export function syncMark({ write = false, read = (full) => (existsSync(full) ? readFileSync(full, 'utf8') : '') } = {}) {
  return Object.entries(MAKERS).filter(([path, make]) => {
    const full = join(ROOT, path);
    const text = read(full, path).replace(/\r\n/g, '\n');
    const next = make(text);
    if (next === text) return false;
    if (write) writeFileSync(full, next);
    return true;
  }).map(([path]) => path);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const check = process.argv.includes('--check');
  const stale = syncMark({ write: !check });
  if (check && stale.length) {
    console.error(`마크가 원본과 다릅니다: ${stale.join(', ')}\nnpm run mark:sync -w packages/website 로 다시 만드세요.`);
    process.exit(1);
  }
  console.log(stale.length ? `마크를 고쳤습니다: ${stale.join(', ')}` : '마크가 원본과 같습니다.');
}
