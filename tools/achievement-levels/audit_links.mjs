#!/usr/bin/env node
/**
 * 성취기준 ↔ 성취수준 연결 전수 점검.
 *
 * 운영(stdio·원격 Worker)과 같은 경로로 묻는다: 빌드한 packages/mcp 의 createServer 를 MCP 클라이언트에
 * 메모리 전송으로 붙여, standards.json 의 성취기준마다 아래를 실제로 부른다.
 *   1. get_standard { code }                       → 이 성취기준 칸에 achievementLevels 가 붙는가
 *   2. get_achievement_levels { code }             → 이 성취기준(같은 과목)이 status: found 인가
 *   3. get_achievement_levels { subject_id [, area] } → 과목으로 물었을 때 결과에 이 코드가 있는가
 *      (답이 길어 나눠 부르라는 안내가 오면 그 안내대로 영역마다 다시 부른다)
 *   4. 코드 표기 변형(대괄호 없음, 전각 괄호, 로마 숫자 Ⅰ/I, 원 자료의 하이픈 없는 꼴 등)으로 get_achievement_levels
 * 영역별 성취수준이 있는 과목은 include_area_levels 로 이 코드가 든 영역 표가 오는지도 센다.
 *
 * 먼저 빌드한다: npm --prefix packages/curriculum run build && npm --prefix packages/mcp run build
 * 실행: node tools/achievement-levels/audit_links.mjs [--json 결과.json]
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const load = (path) => import(pathToFileURL(join(root, path)).href);
const { loadCurriculum } = await load('packages/curriculum/dist/index.js');
const { createServer } = await load('packages/mcp/dist/server.js');
const { Client } = await load('node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js');
const { InMemoryTransport } = await load('node_modules/@modelcontextprotocol/sdk/dist/esm/inMemory.js');

const standards = JSON.parse(readFileSync(join(root, 'data/kr/2022/standards.json'), 'utf8')).items;
const levelsFile = JSON.parse(readFileSync(join(root, 'data/kr/2022/achievement-levels/levels.json'), 'utf8'));
const LEVEL_LABEL = { elementary: '초등학교', middle: '중학교', high: '고등학교' };

const curriculum = loadCurriculum();
const server = createServer(curriculum);
const client = new Client({ name: 'audit', version: '0' });
const [clientSide, serverSide] = InMemoryTransport.createLinkedPair();
await Promise.all([server.connect(serverSide), client.connect(clientSide)]);

async function call(name, args) {
  const result = await client.callTool({ name, arguments: args });
  const text = result.content?.[0]?.text ?? '';
  if (result.isError) return { error: text };
  return JSON.parse(text);
}

/**
 * 사람이 옮겨 적을 때 흔히 나오는 코드 표기 변형.
 * same: 같은 성취기준으로 찾아져야 하는 꼴. suggest: 다른 교육과정 코드와 겹칠 수 있어 잇지 않고 비슷한 코드로만 제안해야 하는 꼴.
 * 로마 숫자 뒤 하이픈을 빼거나 넣은 꼴은 다른 고시에서 들여온 외국어·국제 계열(별책23·24)만 같게 본다
 * (성취수준 자료가 [12독회Ⅰ01-01] 처럼 적는다). 2022 개정 영어Ⅰ의 [12영Ⅰ01-01] 은 2015 개정 영어Ⅰ 코드라 잇지 않는다.
 */
export function codeVariants(standard) {
  const { code } = standard;
  const inner = code.replace(/^\[|\]$/g, '');
  const toLatin = (text) => text.replace(/Ⅰ/g, 'I').replace(/Ⅱ/g, 'II').replace(/Ⅲ/g, 'III');
  const same = new Set([inner, `［${inner}］`, ` ${code} `, `[${toLatin(inner)}]`]);
  const toggled = /[ⅠⅡⅢ]-\d/.test(inner) ? inner.replace(/([ⅠⅡⅢ])-(\d)/, '$1$2') : inner.replace(/([ⅠⅡⅢ])(\d)/, '$1-$2');
  const suggest = new Set();
  if (toggled !== inner) {
    const target = /\(\d{4}-\d+호\)$/.test(standard.source?.book ?? '') ? same : suggest;
    target.add(`[${toggled}]`);
    target.add(`[${toLatin(toggled)}]`);
  }
  same.delete(code);
  return { same: [...same], suggest: [...suggest] };
}

const rows = [];
const areaSubjects = new Set(levelsFile.items.filter((item) => item.type === 'areaLevels').map((item) => item.subjectId));

// 1·2·4: 코드로 묻기
for (const standard of standards) {
  const row = {
    id: standard.id, code: standard.code, schoolLevel: LEVEL_LABEL[standard.schoolLevel] ?? standard.schoolLevel,
    subjectGroup: standard.subjectGroup, subject: standard.subject, subjectId: standard.subjectId,
  };
  const got = await call('get_standard', { code: standard.code });
  const entry = got.error ? null : (got.standards ?? got.results ?? []).find((item) => item.id === standard.id);
  row.getStandard = Boolean(entry?.achievementLevels && typeof entry.achievementLevels === 'object' && entry.achievementLevels.levels?.length);

  const asked = await call('get_achievement_levels', { code: standard.code, include_area_levels: areaSubjects.has(standard.subjectId) });
  const found = asked.error ? null : asked.results?.find((item) => item.subjectId === standard.subjectId);
  row.byCode = found?.status === 'found' && found.levels.length > 0;
  row.byCodeStatus = asked.error ? 'error' : (found?.status ?? 'absent');
  if (areaSubjects.has(standard.subjectId)) {
    row.areaLevels = (asked.areaLevels ?? []).some((area) => area.subjectId === standard.subjectId && area.standardCodes.includes(standard.code));
  }
  row.variantMisses = [];
  const variants = codeVariants(standard);
  for (const variant of variants.same) {
    const answer = await call('get_achievement_levels', { code: variant });
    const hit = answer.error ? null : answer.results?.find((item) => item.subjectId === standard.subjectId && item.status === 'found');
    if (!hit && row.byCode) row.variantMisses.push(variant);
  }
  // 잇지 않아야 할 꼴: 다른 성취기준으로 이어지면 안 되고, 비슷한 코드 제안에 이 코드가 있어야 한다.
  for (const variant of variants.suggest) {
    const answer = await call('get_achievement_levels', { code: variant });
    const first = answer.results?.[0];
    if (first?.status !== 'unknownCode' || !first.similarCodes?.includes(standard.code)) row.variantMisses.push(`${variant} (제안 아님)`);
  }
  rows.push(row);
}

// 3: 과목으로 묻기
const bySubject = new Map();
const deadEnds = [];
for (const subjectId of [...new Set(standards.map((item) => item.subjectId))]) {
  // 답이 너무 크면 답의 안내대로 영역(area)으로, 그래도 크면 학년군(grade_group)까지 나눠 다시 부른다.
  const answers = [];
  const ask = async (args, depth) => {
    const answer = await call('get_achievement_levels', args);
    if (!answer.tooLarge) { answers.push(answer); return; }
    if (depth === 0 && Array.isArray(answer.areas)) {
      for (const area of answer.areas) await ask({ ...args, ...(area.name === null ? {} : { area: area.name }) }, 1);
    } else if (depth === 1 && Array.isArray(answer.gradeGroups)) {
      for (const gradeGroup of answer.gradeGroups) await ask({ ...args, grade_group: gradeGroup }, 2);
    } else {
      deadEnds.push({ ...args, notice: answer.notice });
    }
  };
  await ask({ subject_id: subjectId }, 0);
  const codes = new Set();
  for (const item of answers) for (const result of item.results ?? []) if (result.status === 'found') codes.add(result.code);
  bySubject.set(subjectId, codes);
}
for (const row of rows) row.bySubject = bySubject.get(row.subjectId)?.has(row.code) ?? false;
for (const row of rows) row.linked = row.getStandard && row.byCode && row.bySubject;

await client.close();

function table(keyOf) {
  const groups = new Map();
  for (const row of rows) {
    const key = keyOf(row);
    const group = groups.get(key) ?? { total: 0, linked: 0, missing: [] };
    group.total += 1;
    if (row.linked) group.linked += 1; else group.missing.push(row.code);
    groups.set(key, group);
  }
  return [...groups.entries()].map(([key, group]) => ({ key, ...group, rate: group.linked / group.total }));
}

const summary = {
  total: rows.length,
  linked: rows.filter((row) => row.linked).length,
  getStandard: rows.filter((row) => row.getStandard).length,
  byCode: rows.filter((row) => row.byCode).length,
  bySubject: rows.filter((row) => row.bySubject).length,
  withAreaTable: rows.filter((row) => 'areaLevels' in row).length,
  areaLinked: rows.filter((row) => row.areaLevels === true).length,
  variantMissRows: rows.filter((row) => row.variantMisses.length > 0).length,
  subjectDeadEnds: deadEnds.length,
};
const out = {
  summary,
  bySchoolLevel: table((row) => row.schoolLevel),
  bySubjectGroup: table((row) => `${row.schoolLevel} ${row.subjectGroup}`),
  bySubjectId: table((row) => row.subjectId).filter((group) => group.linked < group.total),
  unlinked: rows.filter((row) => !row.linked),
  areaUnlinked: rows.filter((row) => row.areaLevels === false).map((row) => `${row.subjectId} ${row.code}`),
  deadEnds,
  variantMisses: rows.filter((row) => row.variantMisses.length).map((row) => ({ code: row.code, subjectId: row.subjectId, variants: row.variantMisses })),
};

const pct = (value) => `${(value * 100).toFixed(2)}%`;
console.log(`전체 ${summary.total}, 연결됨 ${summary.linked} (${pct(summary.linked / summary.total)})`);
console.log(`  get_standard ${summary.getStandard}, 코드로 ${summary.byCode}, 과목으로 ${summary.bySubject}, 영역별 표 ${summary.areaLinked}/${summary.withAreaTable}, 표기 변형 실패 성취기준 ${summary.variantMissRows}, 과목으로 물어 끝내 못 받는 곳 ${summary.subjectDeadEnds}`);
for (const [title, list] of [['학교급', out.bySchoolLevel], ['교과(군)', out.bySubjectGroup]]) {
  console.log(`\n| ${title} | 전체 | 연결됨 | 안 됨 | 비율 |\n|---|---:|---:|---:|---:|`);
  for (const group of list) console.log(`| ${group.key} | ${group.total} | ${group.linked} | ${group.total - group.linked} | ${pct(group.rate)} |`);
}
console.log('\n안 된 과목:');
for (const group of out.bySubjectId) console.log(`  ${group.key}: ${group.linked}/${group.total} 빠짐 ${group.missing.join(' ')}`);
const jsonAt = process.argv.indexOf('--json');
if (jsonAt > 0) writeFileSync(process.argv[jsonAt + 1], `${JSON.stringify(out, null, 1)}\n`);
