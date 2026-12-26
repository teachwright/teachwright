/**
 * 공식 사이트(teachwright.dev)를 dist/ 에 만든다: index.html, install.html(/install), 404.html, 영문판 en.html(/en)·en/install.html(/en/install)·en/404.html, img/ (저장소 그림을 옮긴 것).
 * 숫자는 이때 저장소 데이터에서 센다. 실행: npm run build (먼저 packages/mcp 를 빌드해야 도구 목록을 읽는다).
 * 이미 있는 파일은 덮어쓰기만 하고 지우지 않는다.
 */
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { listDesigns } from '../slides/src/designs.js';
import { TOOLS } from 'teachwright-mcp';

import { GALLERY_SHEETS, GALLERY_SLIDES, README_ASSETS } from './src/content.mjs';
import { renderEnglishPages } from './src/en/index.mjs';
import { renderInstallPage } from './src/install-view.mjs';
import { renderNotFound, renderPage } from './src/page.mjs';
import { curriculumStats, templateStats } from './src/stats.mjs';

export const PACKAGE_DIR = dirname(fileURLToPath(import.meta.url));
export const ROOT = join(PACKAGE_DIR, '..', '..');
export const DIST_DIR = join(PACKAGE_DIR, 'dist');
const DATA_DIR = join(ROOT, 'data', 'kr', '2022');
const GALLERY_IMG_DIR = join(ROOT, 'docs', 'gallery', 'img');
const README_ASSET_DIR = join(ROOT, 'docs', 'assets', 'readme');

function copyInto(from, to) {
  mkdirSync(dirname(to), { recursive: true });
  copyFileSync(from, to);
}

/** 사이트에 들어갈 값을 모두 모은다 (파일은 쓰지 않는다). */
export function siteInputs() {
  const version = JSON.parse(readFileSync(join(PACKAGE_DIR, 'package.json'), 'utf8')).version;
  return {
    stats: curriculumStats(DATA_DIR),
    templates: templateStats(listDesigns(), GALLERY_IMG_DIR),
    tools: TOOLS.map(({ name, title }) => ({ name, title })),
    version,
  };
}

/** outDir 에 사이트를 쓴다. 만든 값과 옮긴 그림 목록을 돌려준다. */
export function buildSite(outDir = DIST_DIR) {
  const inputs = siteInputs();
  mkdirSync(outDir, { recursive: true });
  writeFileSync(join(outDir, 'index.html'), renderPage(inputs));
  writeFileSync(join(outDir, 'install.html'), renderInstallPage(inputs));
  writeFileSync(join(outDir, '404.html'), renderNotFound());
  const english = renderEnglishPages(inputs);
  mkdirSync(join(outDir, 'en'), { recursive: true });
  writeFileSync(join(outDir, 'en.html'), english.home);
  writeFileSync(join(outDir, 'en', 'install.html'), english.install);
  writeFileSync(join(outDir, 'en', '404.html'), english.notFound);
  const images = [];
  for (const name of README_ASSETS) {
    copyInto(join(README_ASSET_DIR, name), join(outDir, 'img', name));
    images.push(`img/${name}`);
  }
  for (const item of [...GALLERY_SLIDES, ...GALLERY_SHEETS]) {
    copyInto(join(GALLERY_IMG_DIR, item.src), join(outDir, 'img', 'gallery', item.src));
    images.push(`img/gallery/${item.src}`);
  }
  return { ...inputs, images };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const { stats, images } = buildSite();
  console.log(`dist/ 에 사이트를 만들었습니다: index.html, install.html, 404.html 과 영문판, 그림 ${images.length}개 (성취기준 ${stats.standards}, 과목 ${stats.subjects})`);
}
