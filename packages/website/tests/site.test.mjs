import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, it } from 'node:test';

import { CALL_WORDS, TOOLS } from 'teachwright-mcp';

import { PACKAGE_DIR, ROOT, buildSite } from '../build.mjs';
import { replaceCallWords } from '../src/call-view.mjs';
import { REMOTE_MCP_URL, SKILLS, TOOL_EXAMPLES } from '../src/content.mjs';
import { APPS, ENVIRONMENTS, STATUS_LABELS, TRADEMARK_NOTE, statusText } from '../src/apps.mjs';
import { percent } from '../src/stats.mjs';
import { SECURITY_HEADERS, wwwRedirect } from '../src/site.mjs';
import worker from '../src/worker.js';

const outDir = mkdtempSync(join(tmpdir(), 'teachwright-site-'));
const built = buildSite(outDir);
const html = readFileSync(join(outDir, 'index.html'), 'utf8');
const n = (value) => value.toLocaleString('en-US');
const readJson = (path) => JSON.parse(readFileSync(join(ROOT, path), 'utf8'));

describe('숫자는 저장소 데이터에서 센 값이다', () => {
  const { stats, templates } = built;

  it('교육과정 숫자가 framework.json 의 개수와 같고 학교급 합이 맞는다', () => {
    const framework = readJson('data/kr/2022/framework.json');
    assert.equal(stats.standards, framework.counts.standards);
    assert.equal(stats.subjects, framework.counts.subjects);
    const sum = (key) => Object.values(stats.levels).reduce((total, level) => total + level[key], 0);
    assert.equal(sum('standards'), stats.standards);
    assert.equal(sum('subjects'), stats.subjects);
    assert.equal(sum('withLevels'), stats.withLevels);
    assert.ok(stats.withLevels > 0 && stats.withLevels <= stats.standards);
    assert.ok(stats.levelStatements > stats.withLevels);
    assert.ok(stats.teachingAssessmentSubjects > 0 && stats.teachingAssessmentSubjects <= stats.subjects);
    assert.equal(stats.coreIdeas, readJson('data/kr/2022/core-ideas.json').items.length);
    const graph = readJson('data/kr/2022/graph/prerequisites.json');
    assert.equal(stats.graphLinks, graph.edges.length + graph.crossSubjectEdges.length);
    assert.equal(stats.graphSubjectGroups, graph.subjectGroups.length);
  });

  it('양식 숫자(슬라이드 디자인·학습지 틀·컬러·4세대)가 0보다 크다', () => {
    for (const key of ['slideDesigns', 'worksheetFrames', 'colorDesigns', 'gen4Designs']) assert.ok(templates[key] > 0, key);
  });

  it('페이지에 센 숫자가 그대로 나온다', () => {
    assert.ok(html.includes(`성취기준 ${n(stats.standards)}개 · 과목 ${n(stats.subjects)}개`));
    for (const level of Object.values(stats.levels)) assert.ok(html.includes(`>${n(level.standards)}<`));
    assert.ok(html.includes(`>${percent(stats.withLevels, stats.standards)}<`));
    assert.ok(html.includes(`>${n(stats.coreIdeas)}<`));
    assert.ok(html.includes(`>${n(stats.graphLinks)}<`));
    assert.ok(html.includes(`슬라이드 디자인 ${n(templates.slideDesigns)}종, 학습지 틀 ${n(templates.worksheetFrames)}종`));
  });

  it('percent 는 반올림하되 다 차지 않았으면 100% 로 쓰지 않는다', () => {
    assert.equal(percent(5161, 5167), '99.9%');
    assert.equal(percent(9999, 10000), '99.9%');
    assert.equal(percent(611, 611), '100%');
    assert.equal(percent(0, 0), '0%');
  });
});

describe('내용', () => {
  it('스킬 10개가 모두 저장소 skills/ 에 있고 페이지에 나온다', () => {
    assert.equal(SKILLS.length, 10);
    for (const skill of SKILLS) {
      assert.ok(existsSync(join(ROOT, 'skills', skill.id, 'SKILL.md')), skill.id);
      assert.ok(html.includes(`<code>${skill.id}</code>`), skill.id);
    }
  });

  it('MCP 도구가 모두 질문 예시와 함께 나온다', () => {
    assert.ok(html.includes(`도구 ${TOOLS.length}개`));
    for (const tool of TOOLS) {
      assert.ok(TOOL_EXAMPLES[tool.name], tool.name);
      assert.ok(html.includes(`<code>${tool.name}</code>`), tool.name);
    }
  });

  const works = html.slice(html.indexOf('id="works-with"'), html.indexOf('<picture'));
  const envBlocks = ENVIRONMENTS.map((env, index) => {
    const start = works.indexOf(`<div class="env env-${env.id}">`);
    const next = ENVIRONMENTS[index + 1];
    const end = next ? works.indexOf(`<div class="env env-${next.id}">`) : works.indexOf('<div class="works-flow">');
    return { env, block: works.slice(start, end), start };
  });

  it('연결 주소 복사 단추와 환경별로 묶인 연결하기 안내가 있다', () => {
    assert.ok(html.includes(`data-copy="${REMOTE_MCP_URL}"`));
    let last = -1;
    for (const env of ENVIRONMENTS) {
      const at = html.indexOf(`<p class="apps-env env-${env.id}">`);
      assert.ok(at > last, `${env.id} 안내 묶음 차례`);
      last = at;
    }
    for (const item of APPS) assert.ok(html.includes(item.detail), `${item.id} 연결 설명`);
  });

  it('첫 화면이 웹 · 앱 · CLI 세 묶음으로 나뉘고, 묶음마다 제목·한 줄 설명·연결 방식이 있다', () => {
    assert.deepEqual(ENVIRONMENTS.map((env) => env.id), ['web', 'app', 'cli']);
    let last = -1;
    for (const { env, block, start } of envBlocks) {
      assert.ok(start > last, `${env.id} 차례`);
      last = start;
      assert.ok(block.includes(`<b class="env-title">${env.title}</b>`), `${env.id} 제목`);
      assert.ok(block.includes(env.tag) && block.includes(env.line), `${env.id} 한 줄 설명`);
      assert.ok(block.includes(`<span>연결 방식</span>${env.how}`), `${env.id} 연결 방식`);
      const inside = APPS.filter((item) => item.env === env.id);
      assert.ok(inside.length > 0, `${env.id} 앱`);
      for (const item of inside) assert.ok(block.includes(`href="#app-${item.id}"`), `${item.id} 은 ${env.id} 묶음 안`);
    }
    for (const name of ['Claude', 'ChatGPT', 'Gemini', 'Claude Code', 'Codex', 'Antigravity']) {
      assert.ok(APPS.some((item) => item.name === name), name);
    }
  });

  it('칸을 누르면 연결하기 안내의 그 앱 자리로 간다', () => {
    assert.equal(new Set(APPS.map((item) => item.id)).size, APPS.length);
    for (const item of APPS) {
      assert.match(item.id, /^[a-z-]+$/);
      assert.ok(ENVIRONMENTS.some((env) => env.id === item.env), `${item.id} 환경`);
      assert.ok(works.includes(`>${item.name}</b><span class="tile-surface">${item.surface}</span>`), `${item.id} 이름은 글자로`);
      assert.ok(works.includes(statusText(item)), `${item.id} 상태`);
      assert.equal(html.split(`id="app-${item.id}"`).length - 1, 1, `${item.id} 연결하기 안내 자리`);
    }
  });

  it('상태는 저장소의 시험 기록이나 회사 공식 도움말에 근거한다', () => {
    const records = ['docs/guide/install.md', 'docs/research/agent-compat.md', 'README.md']
      .map((path) => readFileSync(join(ROOT, path), 'utf8')).join('\n');
    const official = /^https:\/\/(support\.claude\.com|help\.openai\.com|support\.google\.com)\//;
    for (const item of APPS) {
      assert.ok(STATUS_LABELS[item.status], `${item.id} 상태 종류`);
      if (item.status === 'tested') {
        assert.match(item.date, /^\d{4}-\d{2}-\d{2}$/, `${item.id} 시험 날짜`);
        assert.ok(records.includes(item.date), `${item.id} 시험 날짜가 저장소 기록에 있음`);
        assert.ok(item.detail.includes(item.date), `${item.id} 설명에 시험 날짜`);
      } else {
        assert.match(item.source ?? '', official, `${item.id} 공식 도움말 주소`);
        assert.match(item.detail, /시험하지 않았습니다/, `${item.id} 시험 전이라고 밝힘`);
      }
    }
  });

  it('회사 로고·아이콘은 없고, 묶음 아이콘은 일반 선 그림 세 개뿐이며 상표 안내가 있다', () => {
    assert.doesNotMatch(works, /<(img|picture|object|embed|canvas)\b/i);
    assert.doesNotMatch(works, /background(-image)?:[^;"]*url\(/i);
    const svgs = [...works.matchAll(/<svg\b[^>]*>/g)].map((match) => match[0]);
    assert.equal(svgs.length, ENVIRONMENTS.length);
    for (const svg of svgs) {
      assert.ok(svg.includes('class="env-icon-svg"') && svg.includes('aria-hidden="true"'), svg);
      assert.ok(svg.includes('fill="none"'), '선으로만 그림');
    }
    for (const { block } of envBlocks) {
      const tiles = block.slice(block.indexOf('<ul class="tiles">'));
      assert.doesNotMatch(tiles, /<svg\b/, '앱 칸 안에는 그림이 없음');
    }
    assert.ok(works.includes(TRADEMARK_NOTE));
    assert.ok(/Works with/.test(works));
    assert.doesNotMatch(html, /공식 파트너|공인|official partner|endorsed/i);
  });

  it('주소 복사 → 붙여넣기 → 바로 사용 세 단계 그림이 있다', () => {
    const steps = [...works.matchAll(/<li class="step">/g)];
    assert.equal(steps.length, 3);
    for (const label of ['주소 하나 복사', 'AI 앱에 붙여넣기', '바로 사용']) assert.ok(works.includes(label), label);
    assert.ok(works.includes(REMOTE_MCP_URL.replace('https://', '')));
  });

  it('페이지가 쓰는 그림이 dist 에 모두 있고 가볍다', () => {
    const used = [...html.matchAll(/(?:src|srcset)="(img\/[^"]+)"/g)].map((match) => match[1]);
    assert.ok(used.length >= 14);
    let total = Buffer.byteLength(html);
    const DARK = 'img/showcase-dark.webp'; // 어두운 화면에서 밝은 그림 대신 받는다. 둘을 함께 받는 사람은 없어 한 번만 센다
    assert.ok(used.includes(DARK));
    for (const path of new Set(used)) {
      assert.ok(existsSync(join(outDir, path)), path);
      if (path !== DARK) total += statSync(join(outDir, path)).size;
    }
    assert.ok(total < 340 * 1024, `첫 화면 전체 ${Math.round(total / 1024)} KiB`);
  });

  it('외부 스크립트·글꼴·스타일·추적 코드를 불러오지 않는다', () => {
    assert.doesNotMatch(html, /<script[^>]+src=/i);
    assert.doesNotMatch(html, /<link[^>]+rel="stylesheet"/i);
    assert.doesNotMatch(html, /@import|@font-face|url\((?!#)/i);
    assert.doesNotMatch(html, /(src|srcset)="(https?:)?\/\//i);
    assert.doesNotMatch(html, /googletagmanager|google-analytics|gtag\(|plausible|umami/i);
  });

  it('라이트·다크와 휴대폰 폭을 다루고 404 페이지가 있다', () => {
    assert.ok(html.includes('prefers-color-scheme:dark'));
    assert.ok(html.includes('@media (max-width:640px)'));
    assert.ok(html.includes('name="viewport"'));
    assert.ok(existsSync(join(outDir, '404.html')));
  });
});

describe('Worker: www 이동과 보안 머리글', () => {
  const assets = { fetch: async (request) => new Response(`asset:${new URL(request.url).pathname}`, { headers: { 'Content-Type': new URL(request.url).pathname.endsWith('.webp') ? 'image/webp' : 'text/html; charset=utf-8' } }) };

  it('www 는 본 주소로 301, 경로·쿼리 그대로', async () => {
    for (const [from, to] of [
      ['https://www.teachwright.dev/', 'https://teachwright.dev/'],
      ['https://www.teachwright.dev/#mcp', 'https://teachwright.dev/'],
      ['https://WWW.teachwright.dev/a/b?x=1&y=%ED%95%9C', 'https://teachwright.dev/a/b?x=1&y=%ED%95%9C'],
    ]) {
      const response = await worker.fetch(new Request(from), { ASSETS: assets });
      assert.equal(response.status, 301, from);
      assert.equal(response.headers.get('location'), to);
    }
  });

  it('www 로 온 POST 는 308', () => {
    assert.equal(wwwRedirect(new Request('https://www.teachwright.dev/x', { method: 'POST', body: '{}' })).status, 308);
  });

  it('본 주소·workers.dev·mcp 주소는 이동하지 않는다', () => {
    for (const url of ['https://teachwright.dev/', 'https://teachwright-site.example.workers.dev/', 'https://mcp.teachwright.dev/', 'https://xwww.teachwright.dev/']) {
      assert.equal(wwwRedirect(new Request(url)), null, url);
    }
  });

  it('CSP 는 Cloudflare Web Analytics 에 필요한 주소만 더 허용한다 (스크립트 호스트 하나, 전송은 같은 주소)', () => {
    const csp = Object.fromEntries(SECURITY_HEADERS['Content-Security-Policy'].split(';')
      .map((part) => part.trim().split(/\s+/)).map(([name, ...values]) => [name, values]));
    assert.deepEqual(csp['default-src'], ["'none'"]);
    assert.deepEqual(csp['script-src'], ["'unsafe-inline'", 'https://static.cloudflareinsights.com']);
    assert.deepEqual(csp['connect-src'], ["'self'"]);
    assert.deepEqual(csp['img-src'], ["'self'", 'data:']);
    assert.deepEqual(csp['style-src'], ["'unsafe-inline'"]);
    for (const name of ['base-uri', 'form-action', 'frame-ancestors']) assert.deepEqual(csp[name], ["'none'"], name);
    assert.equal(Object.keys(csp).length, 8, '지시문이 더 늘지 않음');
    assert.doesNotMatch(SECURITY_HEADERS['Content-Security-Policy'], /\*|https?:(?!\/\/static\.cloudflareinsights\.com)/);
  });

  it('본 주소는 정적 파일을 주고, HTML 에는 CSP 를, 그림에는 nosniff 만 붙인다', async () => {
    const page = await worker.fetch(new Request('https://teachwright.dev/'), { ASSETS: assets });
    assert.equal(await page.text(), 'asset:/');
    assert.equal(page.headers.get('content-security-policy'), SECURITY_HEADERS['Content-Security-Policy']);
    assert.equal(page.headers.get('x-content-type-options'), 'nosniff');
    const image = await worker.fetch(new Request('https://teachwright.dev/img/logo.webp'), { ASSETS: assets });
    assert.equal(image.headers.get('content-security-policy'), null);
    assert.equal(image.headers.get('x-content-type-options'), 'nosniff');
  });

  it('wrangler.jsonc: 정적 파일은 dist, route 는 본 주소와 www 둘 (mcp 는 없음)', () => {
    const text = readFileSync(join(PACKAGE_DIR, 'wrangler.jsonc'), 'utf8').replace(/^\s*\/\/.*$/gm, '');
    const config = JSON.parse(text);
    assert.equal(config.assets.directory, './dist');
    assert.equal(config.assets.run_worker_first, true);
    assert.deepEqual(config.routes.map((route) => route.pattern).sort(), ['teachwright.dev', 'www.teachwright.dev']);
    assert.ok(config.routes.every((route) => route.custom_domain === true));
  });
});

describe('「이렇게 부르세요」 표', () => {
  it('첫 화면과 README 가 서버의 부르는 말과 같고, ChatGPT 는 시험 전으로 적는다', () => {
    const readme = readFileSync(join(ROOT, 'README.md'), 'utf8');
    assert.equal(replaceCallWords(readme), readme, 'npm run guide:sync -w packages/website 로 다시 만드세요');
    assert.throws(() => replaceCallWords('표시 없음'));
    for (const item of CALL_WORDS) {
      assert.ok(html.includes(`<kbd>${item.word}:</kbd>`), item.word);
      assert.ok(readme.includes(`| \`${item.word}:\` | ${item.example} |`), item.word);
    }
    assert.match(html, /ChatGPT는 시험 전/);
  });
});
