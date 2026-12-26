import { spawn, type ChildProcessWithoutNullStreams } from 'node:child_process';
import { fileURLToPath } from 'node:url';

import { afterAll, beforeAll, describe, expect, it } from 'vitest';

const CLI = fileURLToPath(new URL('../dist/cli.js', import.meta.url));

/** MCP SDK 클라이언트를 쓰지 않고, 줄 단위 JSON-RPC 를 직접 주고받아 실제 통신을 확인한다. */
class StdioClient {
  private readonly child: ChildProcessWithoutNullStreams;
  private buffer = '';
  private nextId = 1;
  private readonly waiting = new Map<number, (message: any) => void>();
  readonly stderr: string[] = [];
  readonly nonJsonLines: string[] = [];

  constructor(args: string[] = []) {
    this.child = spawn(process.execPath, [CLI, ...args], { stdio: ['pipe', 'pipe', 'pipe'] });
    this.child.stdout.setEncoding('utf8');
    this.child.stderr.setEncoding('utf8');
    this.child.stderr.on('data', (chunk: string) => this.stderr.push(chunk));
    this.child.stdout.on('data', (chunk: string) => {
      this.buffer += chunk;
      let end = this.buffer.indexOf('\n');
      while (end !== -1) {
        const line = this.buffer.slice(0, end).trim();
        this.buffer = this.buffer.slice(end + 1);
        if (line !== '') this.receive(line);
        end = this.buffer.indexOf('\n');
      }
    });
  }

  private receive(line: string): void {
    let message: any;
    try {
      message = JSON.parse(line);
    } catch {
      this.nonJsonLines.push(line);
      return;
    }
    const resolve = this.waiting.get(message.id);
    if (resolve) {
      this.waiting.delete(message.id);
      resolve(message);
    }
  }

  request(method: string, params?: unknown): Promise<any> {
    const id = this.nextId;
    this.nextId += 1;
    const promise = new Promise<any>((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error(`${method} 응답이 오지 않았습니다. stderr: ${this.stderr.join('')}`)), 15000);
      this.waiting.set(id, (message) => { clearTimeout(timer); resolve(message); });
    });
    this.child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', id, method, params })}\n`);
    return promise;
  }

  notify(method: string, params?: unknown): void {
    this.child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', method, params })}\n`);
  }

  close(): Promise<number | null> {
    return new Promise((resolve) => {
      this.child.once('exit', (code) => resolve(code));
      this.child.stdin.end();
      setTimeout(() => this.child.kill(), 3000).unref();
    });
  }
}

describe('stdio 종단 시험 (node dist/cli.js)', () => {
  let client: StdioClient;
  let initialized: any;

  beforeAll(async () => {
    client = new StdioClient();
    initialized = await client.request('initialize', {
      protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'teachwright-e2e', version: '0.0.0' },
    });
    client.notify('notifications/initialized');
  });

  afterAll(async () => {
    await client.close();
  });

  it('initialize 에 서버 정보와 도구 기능으로 답한다', () => {
    expect(initialized.error).toBeUndefined();
    expect(initialized.result.serverInfo).toMatchObject({ name: 'teachwright-mcp', title: 'Teachwright', version: '1.1.0' });
    expect(initialized.result.serverInfo.icons).toEqual([{ src: expect.stringMatching(/^data:image\/png;base64,iVBOR/), mimeType: 'image/png', sizes: ['96x96'] }]);
    expect(initialized.result.capabilities.tools).toBeDefined();
    expect(initialized.result.instructions).toContain('search_curriculum');
  });

  it('tools/list 가 도구 열두 개(성취수준·선수학습 그래프 포함)를 입력 형식과 함께 준다', async () => {
    const { result } = await client.request('tools/list', {});
    expect(result.tools.map((tool: any) => tool.name)).toEqual(['search_curriculum', 'get_standard', 'list_subjects', 'get_subject', 'get_core_ideas', 'get_unit_context', 'get_course_plan_context', 'check_alignment', 'get_achievement_levels', 'check_document', 'find_level_evidence', 'find_prerequisites']);
    expect(result.tools.every((tool: any) => tool.annotations.readOnlyHint === true)).toBe(true);
    expect(result.tools[8].inputSchema.properties.codes).toMatchObject({ type: 'array', maxItems: 10 });
    const search = result.tools[0];
    expect(search.inputSchema).toMatchObject({ type: 'object', required: ['query'] });
    expect(search.inputSchema.properties.limit).toMatchObject({ type: 'integer', minimum: 1, maximum: 50 });
    expect(search.annotations.readOnlyHint).toBe(true);
  });

  it('tools/call search_curriculum 이 성취기준과 출처를 준다', async () => {
    const { result } = await client.request('tools/call', {
      name: 'search_curriculum', arguments: { query: '광합성', school_level: '중학교', limit: 3 },
    });
    expect(result.isError).toBeFalsy();
    const data = JSON.parse(result.content[0].text);
    expect(data.total).toBeGreaterThan(0);
    expect(data.results[0].statement).toContain('광합성');
    expect(data.results[0].schoolLevel).toBe('중학교');
    expect(data.source.notices).toContain('교육부 고시 제2022-33호');
    expect(data.source.dataSource).toContain('Teachwright Curriculum Atlas (교육부 고시 원문 기반)');
  });

  it('tools/call get_standard, get_subject, get_core_ideas, list_subjects 가 답한다', async () => {
    const call = async (name: string, args: unknown): Promise<any> => {
      const { result } = await client.request('tools/call', { name, arguments: args });
      expect(result.isError, name).toBeFalsy();
      return JSON.parse(result.content[0].text);
    };
    expect((await call('get_standard', { code: '9과01-01' })).standards[0].code).toBe('[9과01-01]');
    expect((await call('get_subject', { subject: '과학', school_level: '중학교' })).subject.standardCount).toBe(87);
    expect((await call('get_core_ideas', { subject: '수학', school_level: '중학교' })).count).toBeGreaterThan(0);
    expect((await call('list_subjects', { school_level: '초등학교' })).count).toBe(13);
  });

  it('tools/call get_unit_context 와 check_alignment 가 단원 맥락과 정렬 신호를 준다', async () => {
    const call = async (name: string, args: unknown): Promise<any> => {
      const { result } = await client.request('tools/call', { name, arguments: args });
      expect(result.isError, name).toBeFalsy();
      return JSON.parse(result.content[0].text);
    };
    const unit = await call('get_unit_context', { subject: '한국사1', area: '근대 이전 한국사의 이해' });
    expect(unit.areas[0].standards.map((standard: any) => standard.code)).toContain('[10한사1-01-03]');
    expect(unit.achievementLevels.available).toBe(true);
    const text = '[10한사1-01-03] 조선의 성립과 유교적 통치 체제, 정치 운영의 변화를 연표로 정리하고 설명한다.';
    const checked = await call('check_alignment', { text, kind: 'lesson' });
    expect(checked.summary).toMatchObject({ standardsChecked: 1, signalCount: 0 });
    expect(checked.notice).toContain('참고용 신호');
    expect(checked.source.notices).toContain('교육부 고시 제2022-33호');
  });

  it('tools/call get_course_plan_context 가 과목 전체 맥락(성취기준, 고려 사항, 교수⋅학습·평가)을 준다', async () => {
    const { result } = await client.request('tools/call', { name: 'get_course_plan_context', arguments: { subject: '한국사1' } });
    expect(result.isError).toBeFalsy();
    const plan = JSON.parse(result.content[0].text);
    expect(plan.subject.id).toBe('high:사회:한국사1');
    expect(plan.standards.areas[0].standards[0].code).toBe('[10한사1-01-01]');
    expect(plan.considerations.areas[0]).toMatchObject({ area: '근대 이전 한국사의 이해', firstCode: '[10한사1-01-01]' });
    expect(plan.teaching.sections.map((section: any) => section.kind)).toEqual(['direction', 'method']);
    expect(plan.assessment.heading).toBe('나. 평가');
    expect(plan.achievementLevels.available).toBe(true);
    expect(plan.teachingAssessmentSource.documents[0].book).toBe('별책7');
    expect(plan.source.notices).toContain('교육부 고시 제2022-33호');
  });

  it('tools/call get_achievement_levels 가 수준별 진술문과 출처·이용 조건을 준다', async () => {
    const { result } = await client.request('tools/call', { name: 'get_achievement_levels', arguments: { code: '[10한사1-01-03]' } });
    expect(result.isError).toBeFalsy();
    const data = JSON.parse(result.content[0].text);
    expect(data.results[0].levels).toHaveLength(5);
    expect(data.achievementLevelsSource.conditions[0]).toContain('출처');
    expect(data.achievementLevelsSource.reviewed).toBe(false);
  });

  it('tools/call find_prerequisites 가 선수 성취기준을 근거·method 와 함께 준다', async () => {
    const { result } = await client.request('tools/call', { name: 'find_prerequisites', arguments: { code: '[9수01-02]' } });
    expect(result.isError).toBeFalsy();
    const data = JSON.parse(result.content[0].text);
    expect(data.prerequisites.map((item: any) => item.code)).toContain('[6수01-04]');
    expect(data.prerequisites[0].evidence.length).toBeGreaterThan(0);
    expect(data.graph.reviewedEdges).toBe(0);
  });

  it('잘못된 입력은 통신 오류가 아니라 한국어 도구 오류로 답한다', async () => {
    const { result, error } = await client.request('tools/call', { name: 'search_curriculum', arguments: { query: '' } });
    expect(error).toBeUndefined();
    expect(result.isError).toBe(true);
    expect(result.content[0].text).toContain("오류: 'query' 값이 비어 있습니다. 내용을 넣어 주세요.");
  });

  it('표준 출력에는 JSON-RPC 만 나가고, 알림 글은 표준 오류로 나간다', () => {
    expect(client.nonJsonLines).toEqual([]);
    expect(client.stderr.join('')).toContain('준비됨: 2022 개정 교육과정 (성취기준 5167개, 과목 327개, 성취수준 실음, 선수학습 그래프 실음(수학·과학·국어·영어·사회)');
  });
});

describe('--no-achievement-levels (성취수준 없이)', () => {
  it('성취수준 도구를 뺀 열 개만 내놓는다 (선수학습 그래프는 그대로)', async () => {
    const client = new StdioClient(['--no-achievement-levels']);
    try {
      await client.request('initialize', { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'e2e', version: '0' } });
      client.notify('notifications/initialized');
      const { result } = await client.request('tools/list', {});
      expect(result.tools.map((tool: any) => tool.name)).toEqual(['search_curriculum', 'get_standard', 'list_subjects', 'get_subject', 'get_core_ideas', 'get_unit_context', 'get_course_plan_context', 'check_alignment', 'check_document', 'find_prerequisites']);
      expect(client.stderr.join('')).toContain('(성취기준 5167개, 과목 327개, 선수학습 그래프 실음(수학·과학·국어·영어·사회)');
    } finally {
      await client.close();
    }
  });
});

describe('실행 파일 옵션', () => {
  const runCli = (args: string[]): Promise<{ code: number | null; stdout: string; stderr: string }> => new Promise((resolve) => {
    const child = spawn(process.execPath, [CLI, ...args], { stdio: ['ignore', 'pipe', 'pipe'] });
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => { stdout += String(chunk); });
    child.stderr.on('data', (chunk) => { stderr += String(chunk); });
    child.on('exit', (code) => resolve({ code, stdout, stderr }));
  });

  it('--version 과 --help 를 보여 준다', async () => {
    expect((await runCli(['--version'])).stdout.trim()).toBe('1.1.0');
    expect((await runCli(['--help'])).stdout).toContain('사용법: teachwright-mcp');
  });

  it('없는 나라나 모르는 옵션이면 한국어로 알리고 실패로 끝난다', async () => {
    const missing = await runCli(['--country', 'jp']);
    expect(missing.code).toBe(1);
    expect(missing.stderr).toContain("'jp' 나라의 교육과정 데이터가 없습니다");
    const unknown = await runCli(['--nope']);
    expect(unknown.code).toBe(1);
    expect(unknown.stderr).toContain('모르는 옵션입니다: --nope');
  });
});
