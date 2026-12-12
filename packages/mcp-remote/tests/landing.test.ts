import { availableTools } from 'teachwright-mcp';
import { describe, expect, it } from 'vitest';

import { BUNDLED_GRAPH_DATA, BUNDLED_PACK, bundledCurriculum, bundledLandingHtml } from '../src/data.js';
import { MCP_PATH, REMOTE_DOCUMENT_MAX_CHARS, createRemoteHandler } from '../src/handler.js';
import { REMOTE_MCP_URL, TOOL_EXAMPLES, landingStats, percent, wantsHtml } from '../src/landing.js';

const BASE = 'http://remote.test';
const curriculum = bundledCurriculum();
const html = bundledLandingHtml(curriculum);
const handle = createRemoteHandler(curriculum, { landingHtml: html });
const BROWSER_ACCEPT = 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8';

const get = (path: string, accept?: string, method = 'GET'): Promise<Response> => handle(new Request(`${BASE}${path}`, {
  method,
  headers: accept === undefined ? {} : { Accept: accept },
}));

type Item = Record<string, unknown>;
const items = (file: unknown): Item[] => (file as { items: Item[] }).items;

describe('첫 화면(/)의 HTML·JSON 나누기', () => {
  it('브라우저(Accept 에 text/html)로 열면 소개 페이지를 준다', async () => {
    const response = await get('/', BROWSER_ACCEPT);
    expect(response.status).toBe(200);
    expect(response.headers.get('content-type')).toBe('text/html; charset=utf-8');
    expect(response.headers.get('vary')).toBe('Accept');
    expect(response.headers.get('content-security-policy')).toContain("default-src 'none'");
    expect(response.headers.get('x-content-type-options')).toBe('nosniff');
    const body = await response.text();
    expect(body.startsWith('<!DOCTYPE html>')).toBe(true);
    expect(body).toContain(REMOTE_MCP_URL);
  });

  it.each([
    ['Accept 없음 (curl 기본과 같은 경우)', undefined],
    ['*/* 만', '*/*'],
    ['application/json', 'application/json'],
    ['JSON 을 HTML 보다 먼저 적음', 'application/json, text/html'],
  ])('%s 이면 지금처럼 JSON 상태를 준다', async (_label, accept) => {
    const response = await get('/', accept);
    expect(response.status).toBe(200);
    expect(response.headers.get('content-type')).toBe('application/json; charset=utf-8');
    expect(response.headers.get('vary')).toBe('Accept');
    const body = await response.json() as Record<string, any>;
    expect(body.status).toBe('ok');
    expect(body.endpoint).toBe(MCP_PATH);
  });

  it('/health 는 브라우저로 열어도 JSON 상태다', async () => {
    const response = await get('/health', BROWSER_ACCEPT);
    expect(response.headers.get('content-type')).toBe('application/json; charset=utf-8');
    expect((await response.json() as Record<string, unknown>).status).toBe('ok');
  });

  it('HEAD 로 열면 머리글만 주고 본문은 없다', async () => {
    const response = await get('/', BROWSER_ACCEPT, 'HEAD');
    expect(response.status).toBe(200);
    expect(response.headers.get('content-type')).toBe('text/html; charset=utf-8');
    expect(await response.text()).toBe('');
  });

  it('소개 페이지를 넘기지 않은 처리기는 브라우저에도 JSON 을 준다 (예전 동작)', async () => {
    const plain = createRemoteHandler(curriculum);
    const response = await plain(new Request(`${BASE}/`, { headers: { Accept: BROWSER_ACCEPT } }));
    expect(response.headers.get('content-type')).toBe('application/json; charset=utf-8');
  });

  it('/mcp 는 브라우저 Accept 로 GET 해도 지금처럼 405 다', async () => {
    const response = await get(MCP_PATH, BROWSER_ACCEPT);
    expect(response.status).toBe(405);
    expect(response.headers.get('content-type')).toBe('application/json; charset=utf-8');
  });

  it('wantsHtml 은 Accept 순서를 본다', () => {
    const req = (accept: string): Request => new Request(BASE, { headers: { Accept: accept } });
    expect(wantsHtml(req('text/html'))).toBe(true);
    expect(wantsHtml(req('text/html, application/json'))).toBe(true);
    expect(wantsHtml(req('application/json, text/event-stream'))).toBe(false);
    expect(wantsHtml(new Request(BASE))).toBe(false);
  });
});

describe('소개 페이지 내용', () => {
  const stats = landingStats(BUNDLED_PACK, BUNDLED_GRAPH_DATA);

  it('숫자는 묶은 데이터에서 센 값과 같다', () => {
    const standards = items(BUNDLED_PACK.files['standards.json']);
    expect(stats.standards).toBe(curriculum.framework.counts.standards);
    expect(stats.standards).toBe(standards.length);
    expect(stats.subjects).toBe(curriculum.framework.counts.subjects);
    expect(stats.coreIdeas).toBe(items(BUNDLED_PACK.files['core-ideas.json']).length);
    const sum = (key: 'standards' | 'subjects' | 'withLevels'): number => Object.values(stats.levels).reduce((total, level) => total + level[key], 0);
    expect(sum('standards')).toBe(stats.standards);
    expect(sum('subjects')).toBe(stats.subjects);
    expect(sum('withLevels')).toBe(stats.withLevels);
    expect(stats.withLevels).toBeGreaterThan(0);
    expect(stats.withLevels).toBeLessThanOrEqual(stats.standards);
    expect(stats.levelStatements).toBeGreaterThan(stats.withLevels);
    expect(stats.teachingAssessmentSubjects).toBeGreaterThan(0);
    expect(stats.teachingAssessmentSubjects).toBeLessThanOrEqual(stats.subjects);
    expect(stats.graphSubjectGroups).toBeGreaterThan(0);
    const graph = BUNDLED_GRAPH_DATA as { edges: unknown[]; crossSubjectEdges: unknown[] };
    expect(stats.graphLinks).toBe(graph.edges.length + graph.crossSubjectEdges.length);
  });

  it('페이지에 센 숫자가 그대로 나온다', () => {
    const n = (value: number): string => value.toLocaleString('en-US');
    expect(html).toContain(`성취기준 ${n(stats.standards)}개 · 과목 ${n(stats.subjects)}개`);
    for (const level of Object.values(stats.levels)) expect(html).toContain(`>${n(level.standards)}<`);
    expect(html).toContain(`>${percent(stats.withLevels, stats.standards)}<`);
    expect(html).toContain(`>${n(stats.coreIdeas)}<`);
    expect(html).toContain(`>${n(stats.graphLinks)}<`);
  });

  it('원격 서버가 내놓는 도구가 모두 질문 예시와 함께 나온다', () => {
    const tools = availableTools(curriculum, { documentMaxChars: REMOTE_DOCUMENT_MAX_CHARS });
    expect(html).toContain(`도구 ${tools.length}개`);
    for (const tool of tools) {
      expect(TOOL_EXAMPLES[tool.name], tool.name).toBeTruthy();
      expect(html).toContain(`<code>${tool.name}</code>`);
      expect(html).toContain(tool.title);
    }
  });

  it('외부 스크립트·글꼴·그림·추적 코드를 불러오지 않는다', () => {
    expect(html).not.toMatch(/<script[^>]+src=/i);
    expect(html).not.toMatch(/<link\b/i);
    expect(html).not.toMatch(/<img\b/i);
    expect(html).not.toMatch(/@import|url\((?!#)/i);  // url(#…) 은 페이지 안 SVG 그라데이션 참조
    expect(html).not.toMatch(/(src|href)="\/\/|src="https?:/i);
    expect(html).not.toMatch(/googletagmanager|google-analytics|gtag\(|plausible|umami/i);
  });

  it('저장소·갤러리·설치 안내로 이어지고, 라이트·다크와 휴대폰 폭을 다룬다', () => {
    expect(html).toContain('https://github.com/teachwright/teachwright"');
    expect(html).toContain('docs/gallery/README.md');
    expect(html).toContain('docs/guide/install.md');
    expect(html).toContain('prefers-color-scheme:dark');
    expect(html).toContain('@media (max-width:760px)');
    expect(html).toContain('name="viewport"');
  });

  it('percent 는 반올림하되, 다 차지 않았으면 100% 로 쓰지 않는다', () => {
    expect(percent(5161, 5167)).toBe('99.9%');
    expect(percent(711, 714)).toBe('99.6%');
    expect(percent(9999, 10000)).toBe('99.9%');
    expect(percent(611, 611)).toBe('100%');
    expect(percent(0, 0)).toBe('0%');
  });
});
