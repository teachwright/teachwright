/** 새 마크: 모양이 식과 같고, 로고·배너·서버·사이트가 모두 한 원본(src/mark.mjs)을 쓰는지 본다. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';

import { MARK_SVG, SERVER_ICONS } from 'teachwright-mcp';

import { CURVES, MARK_PATH, markFragment, markPixels, pointAt, segments } from '../src/mark.mjs';
import { BANNERS, LOGO, SERVER_MARK, syncMark } from '../sync-mark.mjs';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..', '..', '..');
const read = (path) => readFileSync(join(ROOT, path), 'utf8');
const LANDING = 'packages/mcp-remote/src/landing.ts';
const OLD_MARK = /M24 44c12-6|M96 44c-12-6|rotate\(35 76 42\)/;

describe('마크', () => {
  it('곡선마다 베지어 24구간이고 식과의 차이가 0.15(그림 너비의 약 0.1%)보다 작다', () => {
    assert.equal(MARK_PATH.match(/C/g).length, 48);
    assert.equal(MARK_PATH.match(/Z/g).length, 2);
    for (const curve of CURVES) {
      const truth = Array.from({ length: 7200 }, (_, i) => pointAt(curve, (i * Math.PI) / 3600));
      for (const [p0, a, b, p1] of segments(curve)) {
        for (const t of [0, 0.25, 0.5, 0.75]) {
          const u = 1 - t;
          const [x, y] = [0, 1].map((k) => u ** 3 * p0[k] + 3 * u * u * t * a[k] + 3 * u * t * t * b[k] + t ** 3 * p1[k]);
          const gap = Math.min(...truth.map(([tx, ty]) => Math.hypot(tx - x, ty - y)));
          assert.ok(gap < 0.15, `차이 ${gap}`);
        }
      }
    }
  });

  it('바깥과 가운데 구멍은 투명하고 고리는 칠해진다', () => {
    const size = 120;
    const pixels = markPixels(size);
    const alpha = (x, y) => pixels[(y * size + x) * 4 + 3];
    assert.deepEqual([alpha(0, 0), alpha(60, 60), alpha(119, 119)], [0, 0, 0]);
    assert.equal(alpha(90, 60), 255);
  });

  it('로고·배너·서버의 마크가 원본과 같다', () => {
    assert.deepEqual(syncMark(), [], 'npm run mark:sync -w packages/website 로 다시 만드세요');
  });

  it('어느 한 곳이라도 달라지면 찾아낸다', () => {
    for (const path of [LOGO, ...BANNERS, SERVER_MARK]) {
      const changed = syncMark({ read: (full, name) => (name === path ? read(name).replace('#ff4d4d', '#ff4d4e') : read(name)) });
      assert.deepEqual(changed, [path]);
    }
    const other = markPixelsSwap(read(SERVER_MARK));
    assert.deepEqual(syncMark({ read: (full, name) => (name === SERVER_MARK ? other : read(name)) }), [SERVER_MARK]);
  });

  it('서버 첫 화면은 그림을 따로 적지 않고 같은 마크를 가져다 쓴다', () => {
    const landing = read(LANDING);
    assert.match(landing, /MARK_SVG[^;]*from 'teachwright-mcp'/);
    assert.match(landing, /const LOGO = `<svg class="logo" viewBox="0 0 120 120" aria-hidden="true">\$\{MARK_SVG\}<\/svg>`;/);
    assert.equal(MARK_SVG, markFragment('mark'));
    assert.equal(SERVER_ICONS.length, 1);
  });

  it('옛 책·연필 마크가 남아 있지 않다', () => {
    for (const path of [LOGO, ...BANNERS, SERVER_MARK, LANDING]) assert.doesNotMatch(read(path), OLD_MARK, path);
  });
});

/** PNG 자료 한 글자를 바꾼 서버 파일. */
function markPixelsSwap(source) {
  const at = source.indexOf('base64,') + 200;
  return source.slice(0, at) + (source[at] === 'A' ? 'B' : 'A') + source.slice(at + 1);
}
