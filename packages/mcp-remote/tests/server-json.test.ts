/**
 * MCP 목록 등록 파일 검사: 공식 MCP Registry 의 server.json 과 Glama 의 glama.json 이
 * 공식 스키마(2025-12-11 server.schema.json)의 제약과 실제 배포(서버 이름·판·도구·원격 주소)에 맞는지 본다.
 * 스키마 라이브러리를 들이지 않으려고, 등록에 쓰는 필드의 제약만 스키마 원문대로 옮겨 검사한다.
 */
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { SERVER_NAME, SERVER_VERSION, TOOLS } from 'teachwright-mcp';
import { describe, expect, it } from 'vitest';

import { HWPX_DOCUMENTS } from '../src/hwpx/documents.js';

const read = (relative: string): string => readFileSync(fileURLToPath(new URL(relative, import.meta.url)), 'utf8');
const SERVER = JSON.parse(read('../server.json')) as Record<string, any>;
const GLAMA = JSON.parse(read('../../../glama.json')) as Record<string, any>;
const PACKAGE = JSON.parse(read('../package.json')) as { version: string };
const PUBLISHER_KEY = 'io.modelcontextprotocol.registry/publisher-provided';
const OURS = SERVER._meta?.[PUBLISHER_KEY]?.['dev.teachwright'] as Record<string, any>;

/** 스키마 원문의 제약 (ServerDetail·Repository·StreamableHttpTransport). */
const SCHEMA_URL = 'https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json';
const NAME_PATTERN = /^[a-zA-Z0-9.-]+\/[a-zA-Z0-9._-]+$/;
const REMOTE_URL_PATTERN = /^https?:\/\/[^\s]+$/;
const SERVER_KEYS = ['$schema', '_meta', 'description', 'icons', 'name', 'packages', 'remotes', 'repository', 'title', 'version', 'websiteUrl'];
const PUBLISHER_LIMIT_BYTES = 4096;   // official-registry-requirements.md: publisher-provided 는 4KB 까지
const VERSION_RANGE = /[\^~><=*]|\.x\b/;

describe('server.json (공식 MCP Registry)', () => {
  it('공식 스키마의 필수 필드·길이·꼴을 지킨다', () => {
    expect(SERVER.$schema).toBe(SCHEMA_URL);
    for (const key of Object.keys(SERVER)) expect(SERVER_KEYS).toContain(key);
    expect(SERVER.name).toMatch(NAME_PATTERN);
    expect(SERVER.name.length).toBeGreaterThanOrEqual(3);
    expect(SERVER.name.length).toBeLessThanOrEqual(200);
    // GitHub 조직 teachwright 의 네임스페이스 (조직 Owner 만 게시할 수 있다)
    expect(SERVER.name.startsWith('io.github.teachwright/')).toBe(true);
    for (const key of ['description', 'title'] as const) {
      expect([...SERVER[key]].length).toBeGreaterThanOrEqual(1);
      expect(SERVER[key].length).toBeLessThanOrEqual(100);   // 스키마 maxLength (UTF-16 길이가 코드 포인트 수보다 크거나 같으므로 더 엄격하다)
    }
    expect(SERVER.version.length).toBeLessThanOrEqual(255);
    expect(SERVER.version).not.toMatch(VERSION_RANGE);
    expect(SERVER.websiteUrl).toMatch(/^https:\/\//);
    expect(SERVER.repository).toMatchObject({ url: 'https://github.com/teachwright/teachwright', source: 'github' });
    expect(existsSync(fileURLToPath(new URL(`../../../${SERVER.repository.subfolder}/package.json`, import.meta.url)))).toBe(true);
    expect(SERVER.packages).toBeUndefined();   // 원격 전용: packages 없이 remotes 만
  });

  it('설명은 한국어·영어 둘 다 있고 로고(icons)는 없다', () => {
    expect(SERVER.description).toMatch(/[A-Za-z]{6,}/);
    expect(SERVER.description).toMatch(/[가-힣]{2,}/);
    expect(OURS.description.en).toMatch(/^Remote MCP server/);
    expect(OURS.description.ko).toMatch(/^교사를 위한 원격 MCP 서버/);
    expect(SERVER.icons).toBeUndefined();
  });

  it('_meta 는 게시 때 남는 키 하나만 쓰고 4KB 안이다', () => {
    expect(Object.keys(SERVER._meta)).toEqual([PUBLISHER_KEY]);
    const bytes = new TextEncoder().encode(JSON.stringify(SERVER._meta[PUBLISHER_KEY])).length;
    expect(bytes).toBeLessThanOrEqual(PUBLISHER_LIMIT_BYTES);
  });

  it('판·원격 주소·도구 목록이 실제 배포와 같다', () => {
    expect(SERVER_NAME).toBe('teachwright-mcp');
    expect(SERVER.version).toBe(SERVER_VERSION);
    expect(SERVER.version).toBe(PACKAGE.version);
    // wrangler.jsonc 의 사용자 지정 도메인 + /mcp (handler 의 MCP 경로)
    const domain = /"pattern":\s*"([^"]+)",\s*"custom_domain":\s*true/.exec(read('../wrangler.jsonc'))?.[1];
    expect(SERVER.remotes).toEqual([{ type: 'streamable-http', url: `https://${domain}/mcp` }]);
    expect(SERVER.remotes[0].url).toMatch(REMOTE_URL_PATTERN);
    expect(OURS.tools).toEqual([...TOOLS.map((tool) => tool.name), ...HWPX_DOCUMENTS.map((doc) => doc.name)]);
    expect(OURS.auth).toBe('none');
  });
});

describe('glama.json (Glama 소유 주장)', () => {
  it('Glama 스키마 주소와 관리자 GitHub 아이디만 둔다', () => {
    expect(GLAMA).toEqual({ $schema: 'https://glama.ai/mcp/schemas/server.json', maintainers: ['akaz01'] });
  });
});
