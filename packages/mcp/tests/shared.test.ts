import { readFileSync } from 'node:fs';

import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { InMemoryTransport } from '@modelcontextprotocol/sdk/inMemory.js';
import { loadCurriculum } from '@teachwright/curriculum';
import { describe, expect, it } from 'vitest';

import { availableTools, callTool, createServer } from '../src/server.js';

/** 원격 서버(packages/mcp-remote)가 이 진입점의 createServer 를 그대로 쓴다. 전송 방식에 묶이지 않아야 한다. */
describe('createServer 공유 (전송 방식과 무관)', () => {
  it('server.ts·tools.ts·validate.ts 와 도구 파일들은 stdio·Node 전용 모듈과 파일을 읽는 curriculum 진입점을 불러오지 않는다', () => {
    for (const file of ['server.ts', 'tools.ts', 'validate.ts', 'achievement-tool.ts', 'alignment-tool.ts', 'unit-context-tool.ts', 'course-plan-tool.ts']) {
      const source = readFileSync(new URL(`../src/${file}`, import.meta.url), 'utf8');
      const specifiers = [...source.matchAll(/\bfrom\s+'([^']+)'/g)].map((match) => match[1]);
      expect(specifiers.filter((name) => /stdio|^node:/.test(name ?? '') || name === '@teachwright/curriculum')).toEqual([]);
    }
  });

  it('다른 전송(메모리)에 붙여도 같은 도구와 같은 결과를 낸다', async () => {
    const curriculum = loadCurriculum();
    const [clientSide, serverSide] = InMemoryTransport.createLinkedPair();
    const server = createServer(curriculum);
    const client = new Client({ name: 'shared-test', version: '0.0.0' });
    await server.connect(serverSide);
    await client.connect(clientSide);
    try {
      const { tools } = await client.listTools();
      expect(tools.map((tool) => tool.name)).toEqual(availableTools(curriculum).map((tool) => tool.name));
      expect(tools.map((tool) => tool.name)).toContain('get_achievement_levels');
      const args = { subject: '통합사회', school_level: '고등학교' };
      expect(await client.callTool({ name: 'get_subject', arguments: args })).toEqual(callTool(curriculum, 'get_subject', args));
    } finally {
      await client.close();
      await server.close();
    }
  });
});
