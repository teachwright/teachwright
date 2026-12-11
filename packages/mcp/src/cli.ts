#!/usr/bin/env node
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { loadCurriculum, loadPrerequisiteGraph, type PackLocation } from '@teachwright/curriculum';

import { SERVER_NAME, SERVER_VERSION, attachPrerequisiteGraph, createServer } from './server.js';

const HELP = `${SERVER_NAME} ${SERVER_VERSION}
교육과정(성취기준, 핵심 아이디어)을 MCP 도구로 내놓는 서버입니다. 표준 입출력(stdio)으로 통신합니다.

사용법: teachwright-mcp [옵션]
  --country <나라>     나라 팩 (기본: kr)
  --curriculum <판>    교육과정 판 (기본: 그 나라의 가장 새 판, 예: 2022)
  --data-dir <폴더>    데이터 폴더 (기본: 패키지에 실린 데이터)
  --no-achievement-levels
                       성취수준(한국교육과정평가원)을 싣지 않음.
                       get_achievement_levels 도구가 빠진다 (기본: 데이터가 있으면 실음)
  --version            판 번호를 보여 주고 끝냄
  --help               이 도움말
`;

/** 표준 출력은 MCP 통신에 쓰이므로, 사람에게 보이는 글은 표준 오류로만 낸다. */
const say = (message: string): void => { process.stderr.write(`${message}\n`); };

function parseArgs(argv: string[]): Partial<PackLocation> | 'help' | 'version' {
  const location: Partial<PackLocation> = {};
  const names: Record<string, 'country' | 'version' | 'dataDir'> = { '--country': 'country', '--curriculum': 'version', '--data-dir': 'dataDir' };
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index]!;
    if (arg === '--help' || arg === '-h') return 'help';
    if (arg === '--version' || arg === '-v') return 'version';
    if (arg === '--no-achievement-levels') { location.achievementLevels = false; continue; }
    const key = names[arg];
    const value = argv[index + 1];
    if (!key) throw new Error(`모르는 옵션입니다: ${arg} (--help 로 사용법을 볼 수 있습니다)`);
    if (value === undefined || value.startsWith('--')) throw new Error(`${arg} 뒤에 값이 없습니다.`);
    location[key] = value;
    index += 1;
  }
  return location;
}

async function main(): Promise<void> {
  const parsed = parseArgs(process.argv.slice(2));
  if (parsed === 'help') { process.stdout.write(HELP); return; }
  if (parsed === 'version') { process.stdout.write(`${SERVER_VERSION}\n`); return; }

  const curriculum = loadCurriculum(parsed);
  // 선수학습 그래프(graph/prerequisites.json)가 있으면 붙인다. 없으면 find_prerequisites 만 빠진다.
  const graph = loadPrerequisiteGraph(parsed);
  if (graph) attachPrerequisiteGraph(curriculum, graph);
  const server = createServer(curriculum);
  await server.connect(new StdioServerTransport());
  const { counts, title } = curriculum.framework;
  const levels = curriculum.hasAchievementLevels() ? ', 성취수준 실음' : '';
  const graphNote = graph ? `, 선수학습 그래프 실음(${graph.info.subjectGroups.join('·')})` : '';
  say(`${SERVER_NAME} ${SERVER_VERSION} 준비됨: ${title} (성취기준 ${counts.standards}개, 과목 ${counts.subjects}개${levels}${graphNote})`);
}

main().catch((error: unknown) => {
  say(`${SERVER_NAME} 를 시작하지 못했습니다: ${error instanceof Error ? error.message : String(error)}`);
  process.exitCode = 1;
});
