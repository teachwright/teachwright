/**
 * README.md 와 docs/guide/install.md 의 설치 요약을 install-guide.mjs 에서 다시 만든다.
 * 실행: npm run guide:sync (고치기) · node sync-guide.mjs --check (다르면 실패만, 파일은 그대로)
 * README.en.md 는 고친 README.md 를 src/en 의 짝으로 옮겨 통째로 다시 만든다. 짝이 없는 한국어가 있으면 멈춘다.
 * README.md 의 「이렇게 부르세요」 표도 함께 만든다(먼저 packages/mcp 를 빌드). 표시 사이만 바꾼다.
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { siteInputs } from './build.mjs';
import { replaceCallWords } from './src/call-view.mjs';
import { englishReadme } from './src/en/index.mjs';
import { replaceSummary } from './src/install-summary.mjs';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..', '..');
export const SUMMARY_FILES = ['README.md', 'docs/guide/install.md'];
export const ENGLISH_README = 'README.en.md';

/** 요약이 자료와 다른 파일 목록. write 가 참이면 그 파일을 고쳐 쓴다. */
export function syncSummaries({ write = false } = {}) {
  const stale = [];
  for (const path of SUMMARY_FILES) {
    const full = join(ROOT, path);
    const text = readFileSync(full, 'utf8');
    const next = path === 'README.md' ? replaceCallWords(replaceSummary(text)) : replaceSummary(text, path);
    if (next === text) continue;
    stale.push(path);
    if (write) writeFileSync(full, next);
  }
  const korean = readFileSync(join(ROOT, 'README.md'), 'utf8');
  const english = englishReadme(replaceCallWords(replaceSummary(korean)), siteInputs());
  const full = join(ROOT, ENGLISH_README);
  if (!existsSync(full) || readFileSync(full, 'utf8').replace(/\r\n/g, '\n') !== english) {
    stale.push(ENGLISH_README);
    if (write) writeFileSync(full, english);
  }
  return stale;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const check = process.argv.includes('--check');
  const stale = syncSummaries({ write: !check });
  if (check && stale.length) {
    console.error(`설치 요약이 자료와 다릅니다: ${stale.join(', ')}\nnpm run guide:sync -w packages/website 로 다시 만드세요.`);
    process.exit(1);
  }
  console.log(stale.length ? `설치 요약을 고쳤습니다: ${stale.join(', ')}` : '설치 요약이 자료와 같습니다.');
}
