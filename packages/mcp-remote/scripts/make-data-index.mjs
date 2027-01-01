#!/usr/bin/env node
/**
 * 큰 묶음 두 개(성취수준, 교수⋅학습 및 평가)에서 과목마다 어느 바이트를 읽으면 되는지 적은 자리표(src/data-index.json)를 만든다.
 * Worker 는 시작할 때 이 자리표만 읽고, 과목을 처음 쓸 때 그 자리만 잘라 읽는다 (src/deferred-data.ts).
 * 데이터를 바꾸면 다시 돌린다: node scripts/make-data-index.mjs
 * --check: 파일을 고치지 않고, 자리표가 지금 데이터와 다르면 실패한다 (wrangler 가 묶기 전에 부른다).
 */
import { readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const DATA = new URL('../../../data/kr/2022/', import.meta.url);
const OUTPUT = new URL('../src/data-index.json', import.meta.url);
const LEVELS_FILE = 'achievement-levels/levels.json';
const TEACHING_FILE = 'teaching-assessment.json';
const NEWLINE = 0x0a;
const COMMA = 0x2c;

const parse = (bytes) => JSON.parse(bytes.toString('utf8'));

/** 항목이 한 줄에 하나씩이고 id 로 시작하는 파일에서 항목마다 [시작, 끝) 바이트를 찾는다. 모양이 다르면 멈춘다. */
function itemLines(bytes, items, name) {
  const lines = [];
  for (let start = 0; start < bytes.length;) {
    const found = bytes.indexOf(NEWLINE, start);
    const end = found === -1 ? bytes.length : found;
    lines.push([start, bytes[end - 1] === COMMA ? end - 1 : end]);
    start = end + 1;
  }
  const body = lines.slice(1, 1 + items.length);
  items.forEach((item, index) => {
    const [start, end] = body[index] ?? [0, 0];
    const line = bytes.subarray(start, end);
    if (start === end || parse(line).id !== item.id || !line.toString('utf8').startsWith(`{"id":${JSON.stringify(item.id)},`)) {
      throw new Error(`${name}: 항목 ${item.id} 이(가) 한 줄에 하나씩, id 로 시작하게 놓여 있지 않습니다.`);
    }
  });
  return body;
}

/** 과목 → 이어진 항목끼리 합친 [시작, 끝) 목록 (파일 순서). */
function rangesBySubject(items, lines, subjectIdsOf) {
  const ranges = {};
  const lastIndex = {};
  items.forEach((item, index) => {
    for (const subjectId of subjectIdsOf(item)) {
      const list = (ranges[subjectId] ??= []);
      if (list.length > 0 && lastIndex[subjectId] === index - 1) list.at(-1)[1] = lines[index][1];
      else list.push([...lines[index]]);
      lastIndex[subjectId] = index;
    }
  });
  return ranges;
}

export function makeDataIndex() {
  const levelBytes = readFileSync(new URL(LEVELS_FILE, DATA));
  const teachingBytes = readFileSync(new URL(TEACHING_FILE, DATA));
  const levels = parse(levelBytes);
  const teaching = parse(teachingBytes);
  const standards = parse(readFileSync(new URL('standards.json', DATA))).items;
  const subjects = new Set(parse(readFileSync(new URL('subjects.json', DATA))).items.map((subject) => subject.id));
  const counts = {};
  for (const item of levels.items) {
    const count = (counts[item.subjectId] ??= [0, 0]);
    count[item.type === 'standardLevels' ? 0 : 1] += 1;
  }
  const leveled = new Set(levels.items.filter((item) => item.type === 'standardLevels').map((item) => item.standardCode));
  const withLevels = { elementary: 0, middle: 0, high: 0 };
  for (const standard of standards) if (leveled.has(standard.code)) withLevels[standard.schoolLevel] += 1;
  const taught = new Set(teaching.items.flatMap((item) => item.subjectIds).filter((id) => subjects.has(id)));
  return {
    achievementLevels: {
      byteLength: levelBytes.length,
      license: levels.license,
      sources: levels.sources,
      counts,
      ranges: rangesBySubject(levels.items, itemLines(levelBytes, levels.items, LEVELS_FILE), (item) => [item.subjectId]),
    },
    teachingAssessment: {
      byteLength: teachingBytes.length,
      ranges: rangesBySubject(teaching.items, itemLines(teachingBytes, teaching.items, TEACHING_FILE), (item) => [...new Set(item.subjectIds)]),
    },
    landing: { withLevels, levelStatements: levels.counts?.statements ?? 0, teachingAssessmentSubjects: taught.size },
  };
}

// 연결 폴더(junction)를 거쳐 불러도 같은 파일로 알아본다.
if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) {
  const next = `${JSON.stringify(makeDataIndex())}\n`;
  if (!process.argv.includes('--check')) {
    writeFileSync(OUTPUT, next);
    process.stdout.write(`자리표를 만들었습니다: ${fileURLToPath(OUTPUT)}\n`);
  } else if (readFileSync(OUTPUT, 'utf8') !== next) {
    process.stderr.write('자리표가 지금 데이터와 다릅니다. node scripts/make-data-index.mjs 를 돌려 주세요.\n');
    process.exitCode = 1;
  }
}
