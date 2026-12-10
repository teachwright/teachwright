#!/usr/bin/env node
// 한국 2022 개정 교육과정 데이터를 Teachwright 형식(data/kr/2022/*.json)으로 바꾼다.
//
// 입력
//   --standards <파일>  greatsong/k-curriculum-2022 v3.0.1 의 data/standards.json (CC BY 4.0)
//   --kit <폴더>        claude-teacher 의 shared/curriculum 폴더. 핵심 아이디어(core-ideas/*.md)를 읽고,
//                       2022/**/*.md 와 변환 결과를 대조한다. 읽기만 한다.
//   --out <폴더>        결과를 쓸 곳. 기본값은 저장소의 data/kr
//   --check             파일을 쓰지 않고, 이미 있는 결과와 같은지만 본다 (다르면 종료 코드 1)
//
// 사용 예
//   node packages/curriculum/scripts/build-kr-data.mjs \
//     --standards ../k-curriculum-2022/data/standards.json \
//     --kit ../claude-teacher/shared/curriculum
//
// 의존 패키지 없이 Node.js 20 이상에서 돈다.

import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(HERE, '..', '..', '..');

const SCHEMA_VERSION = 1;
const FRAMEWORK_ID = 'kr-2022';
const UPSTREAM = {
  name: 'greatsong/k-curriculum-2022',
  version: 'v3.0.1',
  url: 'https://github.com/greatsong/k-curriculum-2022',
  file: 'data/standards.json',
  sha256: 'f1c997a04f2ef7a06bf0c5e4168af6d3442187d6c6ac68e275d0dd1285325090',
  license: 'CC BY 4.0',
  licenseUrl: 'https://creativecommons.org/licenses/by/4.0/',
};
const NOTICES = [
  { id: '교육부 고시 제2022-33호', issuer: '교육부', date: '2022-12-22', title: '초·중등학교 교육과정' },
  { id: '국가교육위원회 고시 제2024-3호', issuer: '국가교육위원회', date: null, title: null },
];
const SCHOOL_LEVELS = { 초등학교: 'elementary', 중학교: 'middle', 고등학교: 'high' };
const LEVEL_ORDER = ['elementary', 'middle', 'high'];
const LEVEL_LABELS = { elementary: '초등학교', middle: '중학교', high: '고등학교' };
// grades: 초1 = 1, 중1 = 7, 고1 = 10. 고등학교 선택 과목을 듣는 학년은 학교 편성에 따라 다르다.
const GRADE_GROUPS = [
  { id: '초1-2', label: '초등학교 1~2학년군', schoolLevel: 'elementary', grades: [1, 2], codePrefix: '2' },
  { id: '초3-4', label: '초등학교 3~4학년군', schoolLevel: 'elementary', grades: [3, 4], codePrefix: '4' },
  { id: '초5-6', label: '초등학교 5~6학년군', schoolLevel: 'elementary', grades: [5, 6], codePrefix: '6' },
  { id: '중1-3', label: '중학교 1~3학년군', schoolLevel: 'middle', grades: [7, 8, 9], codePrefix: '9' },
  { id: '고공통', label: '고등학교 공통 과목', schoolLevel: 'high', grades: [10], codePrefix: '10' },
  { id: '고선택', label: '고등학교 선택 과목', schoolLevel: 'high', grades: [10, 11, 12], codePrefix: '12' },
];
const CATEGORY_ORDER = ['공통', '선택', '일반선택', '진로선택', '융합선택'];
const CORE_IDEA_FILES = {
  korean: '국어', math: '수학', english: '영어', social: '사회', science: '과학', moral: '도덕',
  'practical-arts': '실과·기술·가정·정보', pe: '체육', music: '음악', art: '미술', integrated: '통합교과',
  'second-language': '제2외국어', hanmun: '한문', 'middle-electives': '중학교 선택', 'liberal-arts': '고등학교 교양',
  'pe-track': '체육 계열', 'arts-track': '예술 계열',
};
const EXPECTED = { rows: 4451, uniqueCodes: 4440, subjects: 264, coreIdeas: 1133 };

class DataError extends Error {}

function parseArgs(argv) {
  const args = { out: join(REPO_ROOT, 'data', 'kr'), check: false };
  for (let i = 0; i < argv.length; i += 1) {
    const name = argv[i];
    if (name === '--check') args.check = true;
    else if (['--standards', '--kit', '--out'].includes(name)) {
      if (argv[i + 1] === undefined) throw new DataError(`${name} 뒤에 경로가 없습니다.`);
      args[name.slice(2)] = resolve(argv[i + 1]);
      i += 1;
    } else throw new DataError(`알 수 없는 옵션: ${name}`);
  }
  if (!args.standards || !args.kit) {
    throw new DataError('사용법: build-kr-data.mjs --standards <standards.json> --kit <claude-teacher/shared/curriculum> [--out <폴더>] [--check]');
  }
  return args;
}

function loadSpacingFixes() {
  const { fixes } = JSON.parse(readFileSync(join(HERE, 'spacing-fixes.json'), 'utf8'));
  return fixes;
}

function makeFixer(fixes) {
  const used = new Map(fixes.map((fix) => [fix.wrong, 0]));
  const fix = (text) => {
    let result = text;
    for (const { wrong, right } of fixes) {
      if (result.includes(wrong)) {
        used.set(wrong, used.get(wrong) + result.split(wrong).length - 1);
        result = result.split(wrong).join(right);
      }
    }
    return result;
  };
  return { fix, used };
}

const bookNumber = (book) => Number(String(book).replace(/\D/g, ''));
const subjectId = (level, group, name) => `${level}:${group}:${name}`;
const byText = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

// ---------------------------------------------------------------- 성취기준

function readUpstream(path) {
  const raw = readFileSync(path);
  const sha256 = createHash('sha256').update(raw).digest('hex');
  const rows = JSON.parse(raw.toString('utf8'));
  if (!Array.isArray(rows)) throw new DataError('standards.json 최상위가 배열이 아닙니다.');
  return { rows, sha256 };
}

function checkRow(row) {
  for (const key of ['code', 'subject_group', 'subject', 'content', 'grade_group', 'curriculum_category', 'source_book', 'source_doc']) {
    if (typeof row[key] !== 'string' || row[key] === '') throw new DataError(`${row.code ?? '코드 없음'}: '${key}' 값이 없습니다.`);
  }
  for (const key of ['area', 'explanation']) {
    if (row[key] != null && typeof row[key] !== 'string') throw new DataError(`${row.code}: '${key}' 값이 문자열이 아닙니다.`);
  }
  const group = GRADE_GROUPS.find((item) => item.id === row.grade_group);
  const prefix = row.code.match(/^\[(\d+)/)?.[1];
  if (!group || group.codePrefix !== prefix || group.schoolLevel !== SCHOOL_LEVELS[row.school_level]) {
    throw new DataError(`${row.code}: 코드 앞자리, 학년군(${row.grade_group}), 학교급(${row.school_level})이 서로 맞지 않습니다.`);
  }
}

function buildStandards(rows, fix) {
  const kept = rows.filter((row) => SCHOOL_LEVELS[row.school_level]); // 직업계 전문교과(학교급 없음)는 싣지 않는다
  kept.forEach(checkRow);
  const codeCount = new Map();
  for (const row of kept) codeCount.set(row.code, (codeCount.get(row.code) ?? 0) + 1);

  const standards = kept.map((row) => {
    const schoolLevel = SCHOOL_LEVELS[row.school_level];
    const duplicated = codeCount.get(row.code) > 1;
    return {
      id: duplicated ? `${row.code}|${row.subject}` : row.code,
      type: 'standard',
      code: row.code,
      statement: fix(row.content),
      explanation: row.explanation ? fix(row.explanation) : null,
      schoolLevel,
      gradeGroup: row.grade_group,
      subjectGroup: row.subject_group,
      subject: row.subject,
      subjectId: subjectId(schoolLevel, row.subject_group, row.subject),
      category: row.curriculum_category,
      area: row.area || null,
      curriculumVersion: '2022',
      coreIdeaIds: [],
      source: { book: row.source_book, document: row.source_doc },
      origin: 'official',
      reviewed: false,
    };
  });
  const ids = new Set(standards.map((item) => item.id));
  if (ids.size !== standards.length) throw new DataError('성취기준 id가 겹칩니다.');

  const order = (item) => [LEVEL_ORDER.indexOf(item.schoolLevel), item.subjectGroup, item.subject];
  const position = new Map(standards.map((item, index) => [item, index]));
  standards.sort((a, b) => {
    const [la, ga, sa] = order(a);
    const [lb, gb, sb] = order(b);
    return la - lb || byText(ga, gb) || byText(sa, sb) || position.get(a) - position.get(b);
  });
  const duplicatedCodes = [...codeCount].filter(([, count]) => count > 1).map(([code]) => code).sort(byText);
  return { standards, duplicatedCodes };
}

function buildSubjects(standards) {
  const subjects = new Map();
  for (const item of standards) {
    if (!subjects.has(item.subjectId)) {
      subjects.set(item.subjectId, {
        id: item.subjectId, type: 'subject', name: item.subject, schoolLevel: item.schoolLevel,
        subjectGroup: item.subjectGroup, gradeGroups: new Set(), categories: new Set(), standardCount: 0,
        areas: new Map(), books: new Map(), curriculumVersion: '2022', origin: 'official', reviewed: false,
      });
    }
    const subject = subjects.get(item.subjectId);
    subject.gradeGroups.add(item.gradeGroup);
    subject.categories.add(item.category);
    subject.standardCount += 1;
    const areaName = item.area ?? '';
    subject.areas.set(areaName, (subject.areas.get(areaName) ?? 0) + 1);
    subject.books.set(item.source.book, item.source.document);
  }
  return [...subjects.values()].map((subject) => {
    if (subject.books.size !== 1) throw new DataError(`${subject.id}: 별책이 둘 이상입니다.`);
    const [[book, document]] = [...subject.books];
    const { books, ...rest } = subject;
    return {
      ...rest,
      gradeGroups: GRADE_GROUPS.map((group) => group.id).filter((id) => subject.gradeGroups.has(id)),
      categories: CATEGORY_ORDER.filter((name) => subject.categories.has(name)),
      areas: [...subject.areas].map(([name, standardCount]) => ({ name: name || null, standardCount })),
      source: { book, document },
    };
  });
}

// ---------------------------------------------------------------- 핵심 아이디어

function parseCoreIdeaFile(slug, text) {
  const lines = text.split(/\r?\n/);
  const header = lines.find((line) => line.startsWith('- 출처:')) ?? '';
  const defaultBook = header.match(/\[별책 (\d+)\]/)?.[1];
  if (!defaultBook) throw new DataError(`core-ideas/${slug}.md: 출처 줄에서 별책 번호를 찾지 못했습니다.`);

  const items = [];
  let subject = null; // { title, name, qualifier, book, page }
  let domain = null; // { name, page }
  for (const [index, line] of lines.entries()) {
    const where = `core-ideas/${slug}.md ${index + 1}행`;
    if (line.startsWith('## ')) {
      const title = line.slice(3).trim();
      const match = title.match(/^(.*?)\s*\(([^()]*)\)$/);
      subject = { title, name: match ? match[1] : title, qualifier: match ? match[2] : null, book: defaultBook, page: null };
      domain = null;
    } else if (line.startsWith('### ')) {
      if (!subject) throw new DataError(`${where}: 과목 제목보다 영역 제목이 먼저 나왔습니다.`);
      const match = line.slice(4).trim().match(/^(.*?)\s*\(원문 (\d+)쪽\)$/);
      domain = match ? { name: match[1], page: Number(match[2]) } : { name: line.slice(4).trim(), page: null };
    } else if (/^\((원문 \d+쪽)?(, )?(별책 \d+)?\)$/.test(line) && line !== '()') {
      if (!subject) throw new DataError(`${where}: 과목 제목보다 쪽 번호가 먼저 나왔습니다.`);
      const page = line.match(/원문 (\d+)쪽/)?.[1];
      const book = line.match(/별책 (\d+)/)?.[1];
      if (page) subject.page = Number(page);
      if (book) subject.book = book;
    } else if (line.startsWith('- ') && subject) {
      items.push({
        statement: line.slice(2).trim(), subjectTitle: subject.title, subjectName: subject.name,
        qualifier: subject.qualifier, domain: domain?.name ?? null, book: subject.book,
        page: domain?.page ?? subject.page,
      });
    } else if (line.trim() !== '' && !line.startsWith('# ') && subject) {
      throw new DataError(`${where}: 해석하지 못한 줄입니다: ${line.slice(0, 40)}`);
    }
  }
  return items;
}

/** 핵심 아이디어 문서의 과목 제목이 가리키는 학교급. null 이면 학교급을 가리지 않는다. */
function qualifierLevels(qualifier) {
  if (!qualifier) return null;
  if (qualifier.includes('초등학교')) return ['elementary'];
  if (qualifier.includes('중학교')) return ['middle'];
  if (qualifier.includes('공통 교육과정')) return ['elementary', 'middle'];
  return null;
}

const squash = (text) => text.normalize('NFC').replace(/[\s⋅·･ㆍ∙•.,]/g, '');
/** "공통영어1·2"를 "공통영어1", "공통영어2"로 나눈다. 그런 꼴이 아니면 그대로 둔다. */
const splitNumbered = (name) => {
  const match = name.match(/^(.*?)(\d)·(\d)$/);
  return match ? [`${match[1]}${match[2]}`, `${match[1]}${match[3]}`] : [name];
};
/** "사회(4학년)", "기술·가정(중학교 공통)" 같은 이름에서 괄호를 떼고, "공통수학1, 공통수학2"는 나눈다. */
const subjectNameParts = (name) => name.split(', ').flatMap(splitNumbered)
  .flatMap((part) => [part, part.replace(/\(.*\)$/, '')]).map(squash);

function buildCoreIdeas(kitDir, subjects) {
  const dir = join(kitDir, 'core-ideas');
  const found = readdirSync(dir).filter((name) => name.endsWith('.md')).map((name) => name.slice(0, -3)).sort(byText);
  const unknown = found.filter((slug) => !CORE_IDEA_FILES[slug]);
  if (unknown.length) throw new DataError(`core-ideas 폴더에 모르는 파일이 있습니다: ${unknown.join(', ')}`);

  const coreIdeas = [];
  const unmatchedTitles = new Set();
  for (const slug of found) {
    const parsed = parseCoreIdeaFile(slug, readFileSync(join(dir, `${slug}.md`), 'utf8'));
    parsed.forEach((item, index) => {
      const levels = qualifierLevels(item.qualifier);
      const wanted = squash(item.subjectName);
      const subjectIds = subjects
        .filter((subject) => (!levels || levels.includes(subject.schoolLevel)) && subjectNameParts(subject.name).includes(wanted))
        .map((subject) => subject.id);
      if (subjectIds.length === 0) unmatchedTitles.add(`${slug}: ${item.subjectTitle}`);
      coreIdeas.push({
        id: `ci:${slug}:${String(index + 1).padStart(3, '0')}`,
        type: 'coreIdea',
        statement: item.statement,
        subjectTitle: item.subjectTitle,
        domain: item.domain,
        subjectIds,
        curriculumVersion: '2022',
        source: { book: `별책${item.book}`, document: null, page: item.page, file: `core-ideas/${slug}.md` },
        origin: 'official',
        reviewed: false,
      });
    });
  }
  return { coreIdeas, unmatchedTitles: [...unmatchedTitles] };
}

/** 과목이 같고 성취기준의 영역 이름이 핵심 아이디어의 영역 이름과 같으면 잇는다 (기계적인 이름 맞춤). */
function linkCoreIdeas(standards, coreIdeas) {
  const index = new Map();
  for (const idea of coreIdeas) {
    if (!idea.domain) continue;
    for (const id of idea.subjectIds) {
      const key = `${id}\u0000${squash(idea.domain)}`;
      if (!index.has(key)) index.set(key, []);
      index.get(key).push(idea.id);
    }
  }
  let linked = 0;
  const result = standards.map((item) => {
    const ids = item.area ? index.get(`${item.subjectId}\u0000${squash(item.area)}`) ?? [] : [];
    if (ids.length) linked += 1;
    return { ...item, coreIdeaIds: ids };
  });
  return { standards: result, linked };
}

// ---------------------------------------------------------------- 원본 md 대조

function parseKitMarkdown(kitDir) {
  const rows = [];
  let subjectCount = 0;
  for (const level of LEVEL_ORDER) {
    const dir = join(kitDir, '2022', level);
    for (const name of readdirSync(dir).filter((file) => file.endsWith('.md')).sort(byText)) {
      let subject = null;
      let area = null;
      let current = null; // 해설이 여러 줄일 때 이어 붙일 행
      const byCode = new Map();
      for (const line of readFileSync(join(dir, name), 'utf8').split(/\r?\n/)) {
        if (line.startsWith('# 2022 개정 / ')) {
          const [, levelName, group, ...rest] = line.slice(2).split(' / ');
          subject = { schoolLevel: SCHOOL_LEVELS[levelName], subjectGroup: group, subject: rest.join(' / ') };
          subjectCount += 1;
          byCode.clear();
          current = null;
        } else if (line.startsWith('## ')) {
          area = line.slice(3);
          current = null;
        } else if (line.startsWith('| [')) {
          const match = line.match(/^\| (\[[^|]*?\]) \| (.*) \|$/);
          if (!match) throw new DataError(`${name}: 표 행을 읽지 못했습니다: ${line.slice(0, 40)}`);
          const row = { ...subject, area: area === '영역 없음' ? null : area, code: match[1], statement: match[2].replace(/\\\|/g, '|'), explanation: null };
          rows.push(row);
          byCode.set(row.code, row);
          current = null;
        } else if (line.startsWith('- **[')) {
          const match = line.match(/^- \*\*(\[.*?\])\*\* (.*)$/);
          current = match ? byCode.get(match[1]) : null;
          if (!current) throw new DataError(`${name}: 해설 줄의 코드를 표에서 찾지 못했습니다: ${line.slice(0, 40)}`);
          current.explanation = match[2];
        } else if (current && line !== '' && !line.startsWith('#')) {
          current.explanation += `\n${line}`;
        } else if (line === '' || line.startsWith('#')) {
          current = null;
        }
      }
    }
  }
  return { rows, subjectCount };
}

function compareWithKit(standards, kit) {
  const key = (row) => `${row.schoolLevel}\u0000${row.subjectGroup}\u0000${row.subject}\u0000${row.code}`;
  const kitRows = new Map(kit.rows.map((row) => [key(row), row]));
  const problems = [];
  if (kitRows.size !== kit.rows.length) problems.push('원본 md에 (과목, 코드)가 같은 행이 있습니다.');
  for (const item of standards) {
    const row = kitRows.get(key(item));
    if (!row) { problems.push(`md에 없음: ${item.id}`); continue; }
    if (row.statement !== item.statement) problems.push(`성취기준 문장이 다름: ${item.id}`);
    if ((row.explanation ?? null) !== item.explanation) problems.push(`해설이 다름: ${item.id}`);
    if ((row.area ?? null) !== item.area) problems.push(`영역이 다름: ${item.id}`);
    kitRows.delete(key(item));
  }
  for (const row of kitRows.values()) problems.push(`변환 결과에 없음: ${row.code} (${row.subject})`);
  return problems;
}

// ---------------------------------------------------------------- 쓰기

/** 항목 하나가 한 줄이 되게 쓴다. 고친 곳이 diff 에서 한 줄로 보인다. */
function serializeCollection(kind, items) {
  const head = JSON.stringify({ schemaVersion: SCHEMA_VERSION, frameworkId: FRAMEWORK_ID, kind, count: items.length }).slice(0, -1);
  return `${head},"items":[\n${items.map((item) => JSON.stringify(item)).join(',\n')}\n]}\n`;
}

function buildFramework({ standards, subjects, coreIdeas, duplicatedCodes, linked, fixes, unmatchedTitles }) {
  const count = (list, pick) => Object.fromEntries(
    [...list.reduce((map, item) => map.set(pick(item), (map.get(pick(item)) ?? 0) + 1), new Map())],
  );
  return {
    schemaVersion: SCHEMA_VERSION,
    id: FRAMEWORK_ID,
    type: 'framework',
    country: 'KR',
    language: 'ko',
    title: '2022 개정 교육과정',
    curriculumVersion: '2022',
    scope: '초등학교, 중학교, 고등학교 (직업계 고등학교 전문 교과 제외)',
    notices: NOTICES,
    sources: [
      {
        id: 'k-curriculum-2022', role: '성취기준, 성취기준 해설', name: UPSTREAM.name, version: UPSTREAM.version,
        url: UPSTREAM.url, file: UPSTREAM.file, sha256: UPSTREAM.sha256, license: UPSTREAM.license, licenseUrl: UPSTREAM.licenseUrl,
        attribution: `${UPSTREAM.name} ${UPSTREAM.version} (${UPSTREAM.license})`,
      },
      {
        id: 'teacher-kit-core-ideas', role: '핵심 아이디어', name: 'claude-teacher shared/curriculum/core-ideas',
        version: null, url: null, file: 'core-ideas/*.md', sha256: null, license: null, licenseUrl: null,
        attribution: '교육부 고시 제2022-33호 별책 5~22의 내용 체계표에서 옮김',
      },
    ],
    citation: '2022 개정 교육과정 (교육부 고시 제2022-33호, 국가교육위원회 고시 제2024-3호). 데이터: greatsong/k-curriculum-2022 v3.0.1 (CC BY 4.0)',
    notes: [
      "초1~2 '즐거운 생활'은 국가교육위원회 고시 제2026-1호로 같은 코드에 새 문장이 정해졌지만 2028. 3. 1.부터 적용된다. 이 데이터는 현재 적용되는 문장이다.",
      '성취기준 문장은 자동 대조만 거쳤다. 학교 제출 문서에 그대로 옮길 때는 고시 원문과 대조하기를 권한다.',
      '핵심 아이디어가 이후 고시로 바뀌었는지는 대조하지 못했다.',
    ],
    schoolLevels: LEVEL_ORDER.map((id) => ({ id, label: LEVEL_LABELS[id] })),
    gradeGroups: GRADE_GROUPS,
    categories: CATEGORY_ORDER,
    files: { subjects: 'subjects.json', standards: 'standards.json', coreIdeas: 'core-ideas.json' },
    derivedLinks: [
      {
        field: 'coreIdea.subjectIds', origin: 'interpretation', reviewed: false,
        method: '핵심 아이디어 문서의 과목 제목과 성취기준 데이터의 과목 이름을 맞춤 (괄호 안 학교급 반영)',
      },
      {
        field: 'standard.coreIdeaIds', origin: 'interpretation', reviewed: false,
        method: '같은 과목에서 성취기준의 영역 이름과 핵심 아이디어의 영역 이름이 같을 때만 이음',
      },
    ],
    textCorrections: {
      description: '원문 PDF 추출 때 한 낱말 안에 들어간 띄어쓰기를 고친 곳',
      rules: fixes.length,
      list: 'packages/curriculum/scripts/spacing-fixes.json',
    },
    counts: {
      standards: standards.length,
      uniqueCodes: new Set(standards.map((item) => item.code)).size,
      duplicatedCodes: duplicatedCodes.length,
      subjects: subjects.length,
      areas: subjects.reduce((sum, subject) => sum + subject.areas.length, 0),
      standardsWithExplanation: standards.filter((item) => item.explanation).length,
      coreIdeas: coreIdeas.length,
      coreIdeasWithSubject: coreIdeas.filter((idea) => idea.subjectIds.length).length,
      subjectsWithCoreIdeas: new Set(coreIdeas.flatMap((idea) => idea.subjectIds)).size,
      standardsLinkedToCoreIdeas: linked,
      bySchoolLevel: count(standards, (item) => item.schoolLevel),
      byGradeGroup: count(standards, (item) => item.gradeGroup),
      byCategory: count(standards, (item) => item.category),
    },
    duplicatedCodes,
    unmatchedCoreIdeaSubjects: unmatchedTitles,
  };
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const log = (text) => process.stdout.write(`${text}\n`);

  const upstream = readUpstream(args.standards);
  if (upstream.sha256 !== UPSTREAM.sha256) {
    throw new DataError(`standards.json 이 ${UPSTREAM.version} 과 다릅니다 (sha256 ${upstream.sha256}). 판을 올리려면 스크립트의 UPSTREAM 을 고치세요.`);
  }
  const fixes = loadSpacingFixes();
  const fixer = makeFixer(fixes);
  const built = buildStandards(upstream.rows, fixer.fix);
  const subjects = buildSubjects(built.standards);
  const { coreIdeas, unmatchedTitles } = buildCoreIdeas(args.kit, subjects);
  const { standards, linked } = linkCoreIdeas(built.standards, coreIdeas);

  const problems = [];
  const uniqueCodes = new Set(standards.map((item) => item.code)).size;
  if (standards.length !== EXPECTED.rows) problems.push(`성취기준 행 수 ${standards.length} (기대 ${EXPECTED.rows})`);
  if (uniqueCodes !== EXPECTED.uniqueCodes) problems.push(`서로 다른 코드 수 ${uniqueCodes} (기대 ${EXPECTED.uniqueCodes})`);
  if (subjects.length !== EXPECTED.subjects) problems.push(`과목 수 ${subjects.length} (기대 ${EXPECTED.subjects})`);
  if (coreIdeas.length !== EXPECTED.coreIdeas) problems.push(`핵심 아이디어 수 ${coreIdeas.length} (기대 ${EXPECTED.coreIdeas})`);
  const unusedFixes = [...fixer.used].filter(([, count]) => count === 0).map(([wrong]) => wrong);
  if (unusedFixes.length) problems.push(`쓰이지 않은 띄어쓰기 수정: ${unusedFixes.join(' / ')}`);

  const kit = parseKitMarkdown(args.kit);
  if (kit.rows.length !== standards.length) problems.push(`원본 md 행 수 ${kit.rows.length} 와 변환 결과 ${standards.length} 가 다릅니다.`);
  if (kit.subjectCount !== subjects.length) problems.push(`원본 md 과목 수 ${kit.subjectCount} 와 변환 결과 ${subjects.length} 가 다릅니다.`);
  problems.push(...compareWithKit(standards, kit));

  const framework = buildFramework({ standards, subjects, coreIdeas, duplicatedCodes: built.duplicatedCodes, linked, fixes, unmatchedTitles });
  const outputs = {
    'framework.json': `${JSON.stringify(framework, null, 2)}\n`,
    'subjects.json': serializeCollection('subjects', subjects),
    'standards.json': serializeCollection('standards', standards),
    'core-ideas.json': serializeCollection('coreIdeas', coreIdeas),
  };

  log(`성취기준 ${standards.length}행, 서로 다른 코드 ${uniqueCodes}개, 두 과목에 겹치는 코드 ${built.duplicatedCodes.length}개`);
  log(`과목 ${subjects.length}개, 영역 ${framework.counts.areas}개, 해설 있는 성취기준 ${framework.counts.standardsWithExplanation}개`);
  log(`핵심 아이디어 ${coreIdeas.length}개 (과목과 이어진 것 ${framework.counts.coreIdeasWithSubject}개, 핵심 아이디어가 있는 과목 ${framework.counts.subjectsWithCoreIdeas}개)`);
  log(`영역 이름으로 핵심 아이디어와 이어진 성취기준 ${linked}개`);
  log(`띄어쓰기 수정 ${[...fixer.used.values()].reduce((sum, value) => sum + value, 0)}곳 (규칙 ${fixes.length}개)`);
  log(`원본 md 대조: ${kit.rows.length}행, 과목 ${kit.subjectCount}개`);
  if (unmatchedTitles.length) log(`과목을 찾지 못한 핵심 아이디어 제목 ${unmatchedTitles.length}개: ${unmatchedTitles.join(' / ')}`);

  if (problems.length) {
    log(`\n문제 ${problems.length}건:`);
    problems.slice(0, 30).forEach((problem) => log(`- ${problem}`));
    process.exitCode = 1;
    return;
  }

  const outDir = join(args.out, '2022');
  if (args.check) {
    const different = Object.entries(outputs).filter(([name, text]) => !existsSync(join(outDir, name)) || readFileSync(join(outDir, name), 'utf8') !== text);
    if (different.length) {
      log(`\n저장된 데이터와 다릅니다: ${different.map(([name]) => name).join(', ')}`);
      process.exitCode = 1;
    } else log('\n저장된 데이터와 같습니다.');
    return;
  }
  mkdirSync(outDir, { recursive: true });
  for (const [name, text] of Object.entries(outputs)) {
    writeFileSync(join(outDir, name), text, 'utf8');
    log(`쓰기: ${join(outDir, name)} (${Buffer.byteLength(text).toLocaleString('en-US')}바이트)`);
  }
}

try {
  main();
} catch (error) {
  if (!(error instanceof DataError) && error?.code !== 'ENOENT' && !(error instanceof SyntaxError)) throw error;
  process.stderr.write(`입력 오류: ${error.message}\n`);
  process.exitCode = 1;
}
