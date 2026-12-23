/**
 * 수행평가 세부 계획(채점 기준표) 한글(hwpx). skills/rubric/scripts/make_rubric_form.py 를 그대로 옮겼다.
 *
 * 기본 양식(forms/rubric.json = skills/rubric/assets/rubric_form.hwpx)의 칸을 복제해 평가 영역·요소·수준 수에 맞게
 * 행을 늘리고 줄인다. 같은 입력이면 파이썬 스크립트와 본문이 글자 하나까지 같다 (tests/hwpx-forms.test.ts 가 본다).
 */
import FORM_JSON from './forms/rubric.json' with { type: 'json' };
import { clean } from './build.js';
import {
  FormError, PREVIEW, SECTION, checkCount, checkSize, findAll, get, group, indexOf, isRecord, or, packForm, pyStr, replaceEvery, replaceOnce,
  rfind, strip, subAll, subFirst, textUnits, xml, type FormPackage,
} from './form.js';

const FORM = FORM_JSON as FormPackage;
export const METHODS = ['서술·논술', '구술·발표', '토의·토론', '프로젝트', '실험·실습', '포트폴리오', '기타'];
const DEFAULT_NOTES = [
  '수행평가 과정에서 AI, 전자기기, 인터넷 사용은 교사가 허용한 범위 내에서만 활용해야 하며, 그 외의 경우 적발 시 부정행위로 간주함',
  'AI 입력창에 본인이나 타인의 학번, 이름, 학교명 등 개인정보를 입력해서는 안됨',
  'AI 활용 시에는 수행평가 과제 활동지의 서식에 맞게 활용 과정을 표기해야 함',
  'AI 생성물을 출처 표기없이 그대로 제출하거나, 결과물의 내용을 묻는 교사의 질의에 적절한 답변을 하지 못하는 경우, '
    + '해당 내용은 채점에서 제외될 수 있음',
];
const LINE_PITCH = 1600;
const CELL_PAD = 1020;
const MIN_ROW = 1848;
const TABLE_RE = /<hp:tbl .*?<\/hp:tbl>/s;
const CELL_RE = /<hp:tc .*?<\/hp:tc>/s;
const PARA_RE = /<hp:p .*?<\/hp:p>/s;
const ADDR_RE = /(<hp:cellAddr colAddr="\d+" rowAddr=")\d+/;
const LINESEG_RE = /<hp:linesegarray>.*?<\/hp:linesegarray>/s;

/** [기준 문장, 점수 또는 단계 이름]. 단계 이름은 점수를 쓰지 않는 초등 표에 쓴다 */
type Level = [string, number | string];
interface Element { name: string; levels: Level[]; feedback: string | null }
interface Area { name: string; elements: Element[] }
export interface RubricTask { title: string; standards: string[]; methods: unknown[]; areas: Area[]; stages: boolean; base: [string, string][]; notes: string[]; scale: unknown }
type Get = (col: number, row: number) => string;

const total = (values: readonly number[]): number => values.reduce((a, b) => a + b, 0);

// ---------------------------------------------------------------- 칸

function cellsOf(table: string): Get {
  const found = new Map<string, string>();
  for (const tc of findAll(CELL_RE, table)) {
    const col = group(/<hp:cellAddr colAddr="(\d+)" rowAddr="(\d+)"/, tc, 1);
    const row = group(/<hp:cellAddr colAddr="(\d+)" rowAddr="(\d+)"/, tc, 2);
    found.set(`${Number(col)},${Number(row)}`, tc);
  }
  return (col, row) => {
    const tc = found.get(`${col},${row}`);
    if (tc === undefined) throw new Error(`양식 표에 (${col}, ${row}) 칸이 없음`);
    return tc;
  };
}

function para(template: string, innerXml: string): string {
  const opening = group(/^<hp:p [^>]*>/, template);
  const char = group(/<hp:run charPrIDRef="(\d+)"/, template, 1);
  return `${opening}<hp:run charPrIDRef="${char}"><hp:t>${innerXml}</hp:t></hp:run></hp:p>`;
}

function texts(tc: string, lines: string[], styles?: string[]): string[] {
  const templates = findAll(PARA_RE, tc);
  return lines.map((line, i) => para(styles ? (styles[i] ?? '') : (templates[Math.min(i, templates.length - 1)] ?? ''), xml(line)));
}

function cell(tc: string, row: number, height: number, paragraphs: string[], rowspan = 1): string {
  const body = /(<hp:subList [^>]*>).*(<\/hp:subList>)/s.exec(tc);
  if (!body) throw new Error('양식 칸에 subList 가 없음');
  let out = tc.slice(0, body.index) + body[1] + paragraphs.join('') + body[2] + tc.slice(body.index + body[0].length);
  out = subFirst(out, ADDR_RE, (_, head) => `${head}${row}`);
  out = subFirst(out, /(<hp:cellSpan colSpan="\d+" rowSpan=")\d+/, (_, head) => `${head}${rowspan}`);
  return subFirst(out, /(<hp:cellSz width="\d+" height=")\d+/, (_, head) => `${head}${height}`);
}

const widthOf = (tc: string): number => Number(group(/<hp:cellSz width="(\d+)"/, tc, 1));

/** 칸 너비에 글이 몇 줄로 들어갈지 어림. */
const linesIn = (value: string, width: number): number => Math.max(1, Math.ceil(textUnits(value) / Math.max(1000, width - CELL_PAD)));
const rowHeight = (value: string, width: number): number => Math.max(MIN_ROW, linesIn(value, width) * LINE_PITCH + 400);

// ---------------------------------------------------------------- 입력 검사

const pyRepr = (value: unknown): string => (typeof value === 'string' ? `'${value}'` : pyStr(value));

function needText(value: unknown, where: string): string {
  if (typeof value !== 'string' || !strip(value)) throw new FormError(`${where}: 글이 필요함 (받은 값: ${pyRepr(value)})`);
  return strip(value);
}

function score(value: unknown, where: string): number {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) throw new FormError(`${where}: 점수는 0 이상의 수여야 함 (받은 값: ${pyRepr(value)})`);
  return value;
}

/** 파이썬 _fmt: 정수면 정수로, 아니면 %g (유효 숫자 6자리). */
export const fmt = (value: number): string => (Number.isInteger(value) ? String(value) : String(Number(value.toPrecision(6))));

function checkLevels(levels: unknown, place: string): Level[] {
  if (!Array.isArray(levels) || levels.length === 0) throw new FormError(`${place}: 'levels'([기준 문장, 점수] 목록)가 필요함`);
  checkCount(levels, RUBRIC_LIMITS.levels, `${place} 수준`);
  return levels.map((level: unknown, i) => {
    if (!Array.isArray(level) || level.length !== 2) throw new FormError(`${place} 수준 ${i + 1}: [기준 문장, 점수] 꼴이어야 함`);
    return [needText(level[0], `${place} 수준 ${i + 1}`), (typeof level[1] === 'string' ? needText : score)(level[1], `${place} 수준 ${i + 1}`)];
  });
}

/** 점수 대신 단계 이름을 쓰는 과제인지. 한 과제 안에서 섞으면 오류. */
function usesStages(areas: Area[], where: string): boolean {
  const kinds = new Set(areas.flatMap((area) => area.elements.flatMap((element) => element.levels.map(([, mark]) => typeof mark === 'string'))));
  if (kinds.size > 1) throw new FormError(`${where}: 단계 이름과 점수를 섞어 쓸 수 없음. 모든 수준을 단계 이름이나 점수 한 가지로 적어 주세요`);
  return kinds.has(true);
}

function checkFeedback(value: unknown, where: string): string | null {
  return value === undefined || value === null ? null : needText(value, where);
}

function checkAreas(areas: unknown, where: string): Area[] {
  if (!Array.isArray(areas) || areas.length === 0) throw new FormError(`${where}: 'areas'(평가 영역 목록)가 필요함`);
  checkCount(areas, RUBRIC_LIMITS.areas, `${where} 평가 영역`);
  return areas.map((area: unknown, a) => {
    const spot = `${where} 영역 ${a + 1}`;
    const elements = isRecord(area) ? area.elements : undefined;
    if (!Array.isArray(elements) || elements.length === 0) throw new FormError(`${spot}: 'elements'(평가 요소 목록)가 필요함`);
    checkCount(elements, RUBRIC_LIMITS.elements, `${spot} 평가 요소`);
    return {
      name: needText(get(area, 'name'), `${spot} 이름`),
      elements: elements.map((element: unknown, e) => ({
        name: needText(isRecord(element) ? element.name : undefined, `${spot} 요소 ${e + 1} 이름`),
        levels: checkLevels(get(element, 'levels'), `${spot} 요소 ${e + 1}`),
        feedback: checkFeedback(get(element, 'feedback'), `${spot} 요소 ${e + 1} 피드백`),
      })),
    };
  });
}

/** 서버가 받는 개수 상한 (도구 입력 형식의 maxItems 와 같음). 파이썬 스크립트에는 없고, Worker CPU 시간을 지키려고 둔다. */
export const RUBRIC_LIMITS = { tasks: 6, areas: 10, elements: 10, levels: 10, rows: 60, standards: 20, methods: 10, methodChars: 40, base: 10, notes: 20, scale: 100 } as const;

/** "기타(관찰)" → "기타" (양식 칸 이름). */
const methodName = (method: unknown): string => strip(pyStr(method).replace(/\(.*\)$/, ''));

function checkTask(task: unknown, where: string): RubricTask {
  if (!isRecord(task)) throw new FormError(`${where}: 과제는 객체여야 함`);
  const methods = or(task.methods, []);
  if (!Array.isArray(methods)) throw new FormError(`${where}: 'methods'는 목록이어야 함`);
  checkCount(methods, RUBRIC_LIMITS.methods, `${where} 평가 방법`);
  for (const method of methods) {
    if (pyStr(method).length > RUBRIC_LIMITS.methodChars) throw new FormError(`${where}: 평가 방법은 ${RUBRIC_LIMITS.methodChars}자까지 (예: "기타(관찰)")`);
    if (!METHODS.includes(methodName(method))) throw new FormError(`${where}: 평가 방법 '${pyStr(method)}'는 양식에 없음. 쓸 수 있는 것: ${METHODS.join(', ')}`);
  }
  const standards = or(task.standards, []);
  if (!Array.isArray(standards) || !standards.every((line) => typeof line === 'string')) throw new FormError(`${where}: 'standards'는 글 목록이어야 함`);
  checkCount(standards, RUBRIC_LIMITS.standards, `${where} 성취기준 줄`);
  const base = or(task.base, []);
  if (!Array.isArray(base) || base.some((row) => !Array.isArray(row) || row.length !== 2)) throw new FormError(`${where}: 'base'는 [글, 점수] 목록이어야 함`);
  checkCount(base, RUBRIC_LIMITS.base, `${where} 기본점수 행`);
  const notes = task.notes;
  if (notes !== undefined && notes !== null && (!Array.isArray(notes) || !notes.every((n) => typeof n === 'string'))) {
    throw new FormError(`${where}: 'notes'는 글 목록이어야 함`);
  }
  if (Array.isArray(notes)) checkCount(notes, RUBRIC_LIMITS.notes, `${where} 유의사항 줄`);
  const areas = checkAreas(task.areas, where);
  return {
    title: needText(task.title, `${where} 제목`), standards: standards as string[], methods,
    areas, stages: usesStages(areas, where), base: (base as unknown[][]).map((row) => [pyStr(row[0]), pyStr(row[1])]),
    notes: notes === undefined || notes === null ? [...DEFAULT_NOTES] : notes as string[], scale: task.scale,
  };
}

/** make_rubric_form.py 의 SCALE_ROWS·SCALE_BANDS·SCALE_SUMS 와 같다. */
const SCALE_ROWS = 10;
const SCALE_BANDS = [3, 5] as const;
const SCALE_SUMS = 400;

/** 요소마다 수준 하나씩 고를 때 나올 수 있는 합 (큰 것부터). */
function sums(elements: Element[]): number[] {
  let totals = new Set<number>([0]);
  for (const element of elements) {
    const next = new Set<number>();
    for (const total of totals) for (const [, points] of element.levels) next.add(total + Number(points));
    totals = next;
    if (totals.size > SCALE_SUMS) throw new FormError("나올 수 있는 점수 합이 너무 많아 평가 척도를 셀 수 없음. 'scale'로 직접 적어 주세요");
  }
  return [...totals].sort((x, y) => y - x);
}

/** 점수 목록(큰 것부터)을 10개 이하면 그대로, 넘으면 수준 수(3~5)만큼 같은 폭의 구간으로 ("100~93"). */
function bandsOf(values: number[], elements: Element[]): string[] {
  if (values.length <= SCALE_ROWS) return values.map(fmt);
  const bands = Math.min(Math.max(Math.max(...elements.map((element) => element.levels.length)), SCALE_BANDS[0]), SCALE_BANDS[1]);
  const top = values[0] ?? 0;
  const width = (top - (values.at(-1) ?? 0)) / bands;
  const groups: number[][] = Array.from({ length: bands }, () => []);
  for (const value of values) groups[Math.min(bands - 1, Math.floor((top - value) / width))]?.push(value);
  return groups.filter((group) => group.length).map((group) => (group.length === 1 ? fmt(group[0]!) : `${fmt(group[0]!)}~${fmt(group.at(-1)!)}`));
}

/** 평가 척도: 'scale'이 없으면 나올 수 있는 합. 수만으로 된 긴 'scale'도 같은 규칙으로 묶고, 글이 섞이면 준 대로 쓴다. */
function scaleOf(task: RubricTask): string[] {
  const elements = task.areas.flatMap((area) => area.elements);
  if (task.scale !== undefined && task.scale !== null) {
    if (!Array.isArray(task.scale) || task.scale.length === 0) throw new FormError("'scale'은 점수 목록이어야 함");
    checkCount(task.scale, RUBRIC_LIMITS.scale, "'scale'");
    if (task.scale.some((value: unknown) => typeof value === 'string')) {
      return task.scale.map((value: unknown) => (typeof value === 'string' ? value : fmt(score(value, 'scale'))));
    }
    const given = [...new Set(task.scale.map((value: unknown) => score(value, 'scale')))].sort((x, y) => y - x);
    return bandsOf(given, elements);
  }
  if (task.stages) return [...new Set(elements.flatMap((element) => element.levels.map(([, mark]) => String(mark))))];
  return bandsOf(sums(elements), elements);
}

// ---------------------------------------------------------------- 표

function methodsLine(methods: unknown[]): string {
  const chosen = new Map<string, string>();
  for (const method of methods) chosen.set(methodName(method), pyStr(method));
  return METHODS.map((name) => (chosen.has(name) ? '■' : '□') + (chosen.get(name) ?? name)).join('  ');
}

function headRows(at: Get, task: RubricTask): [string[], number[]] {
  const stdTc = at(2, 0);
  const templates = findAll(PARA_RE, stdTc);
  const lines = task.standards.length ? task.standards : ['[확인 필요]'];
  const styles = lines.map((line) => (['~', '∼'].includes(strip(line)) && templates.length > 1 ? templates[1] ?? '' : templates[0] ?? ''));
  const stdH = Math.max(MIN_ROW, total(lines.map((line) => linesIn(line, widthOf(stdTc)))) * LINE_PITCH + 400);
  const rows = [
    cell(at(0, 0), 0, stdH, texts(at(0, 0), ['성취기준'])) + cell(stdTc, 0, stdH, texts(stdTc, lines, styles)),
    cell(at(0, 1), 1, MIN_ROW, texts(at(0, 1), ['평가 방법'])) + cell(at(2, 1), 1, MIN_ROW, texts(at(2, 1), [methodsLine(task.methods)])),
  ];
  const headerH = Number(group(/height="(\d+)"/, group(/<hp:cellSz [^>]*>/, at(2, 2)), 1));
  return [rows, [stdH, MIN_ROW, headerH]];
}

const maxScore = (element: Element): number => Math.max(...element.levels.map(([, s]) => Number(s)));
/** 이름 아래 줄의 만점 "(9점)". 단계 이름만 쓰면 없다. */
const pointsLine = (elements: Element[], stages: boolean): string[] => (stages ? [] : [`(${fmt(total(elements.map(maxScore)))}점)`]);

function bodyRows(at: Get, task: RubricTask, start: number): [string[], number[]] {
  const plan: { area: Area; element: Element; e: number; l: number; text: string; mark: string; kind: number }[] = [];
  for (const area of task.areas) {
    area.elements.forEach((element, e) => {
      element.levels.forEach(([text, points], l) => {
        const kind = plan.length === 0 ? 3 : l === 0 ? 7 : 4;
        plan.push({ area, element, e, l, text, mark: typeof points === 'string' ? points : fmt(points), kind });
      });
    });
  }
  const heights = plan.map(({ text, mark, kind }) => Math.max(rowHeight(text, widthOf(at(2, kind))), rowHeight(mark, widthOf(at(3, kind)))));
  const scale = scaleOf(task);
  const spanHeight = (from: number, span: number): number => total(heights.slice(from, from + span));
  const rows = plan.map(({ area, element, e, l, text, mark, kind }, position) => {
    const rowNo = start + position;
    const height = heights[position] ?? 0;
    let cells = '';
    if (e === 0 && l === 0) {
      const span = total(area.elements.map((item) => item.levels.length));
      cells += cell(at(0, 3), rowNo, spanHeight(position, span), texts(at(0, 3), [area.name, ...pointsLine(area.elements, task.stages)]), span);
    }
    if (l === 0) {
      const span = element.levels.length;
      const source = kind === 3 ? at(1, 3) : at(1, 7);
      cells += cell(source, rowNo, spanHeight(position, span), texts(source, [element.name, ...pointsLine([element], task.stages)]), span);
    }
    cells += cell(at(2, kind), rowNo, height, texts(at(2, kind), [text]));
    cells += cell(at(3, kind), rowNo, height, texts(at(3, kind), [mark]));
    if (position === 0) cells += cell(at(4, 3), rowNo, total(heights), texts(at(4, 3), scale), plan.length);
    return cells;
  });
  return [rows, heights];
}

function listBlock(at: Get, heading: string, lines: readonly string[], rowNo: number): [string[], number[]] {
  const listTc = at(0, 22);
  const template = findAll(PARA_RE, listTc)[0] ?? '';
  const height = total(lines.map((line) => linesIn(`‣ ${line}`, widthOf(listTc)))) * LINE_PITCH + 600;
  return [[cell(at(0, 21), rowNo, 1282, texts(at(0, 21), [heading])),
    cell(listTc, rowNo + 1, height, lines.map((line) => para(template, `‣<hp:fwSpace/>${xml(line)}`)))], [1282, height]];
}

function tailRows(at: Get, task: RubricTask, start: number): [string[], number[]] {
  const rows: string[] = [];
  const heights: number[] = [];
  let rowNo = start;
  task.base.forEach(([text, points], index) => {
    const source = index === 0 ? 19 : 20;
    const height = rowHeight(text, widthOf(at(0, source)));
    rows.push(cell(at(0, source), rowNo, height, texts(at(0, source), [text])) + cell(at(4, source), rowNo, height, texts(at(4, source), [points])));
    heights.push(height);
    rowNo += 1;
  });
  const feedback = task.areas.flatMap((area) => area.elements).filter((element) => element.feedback).map((element) => `${element.name}: ${element.feedback ?? ''}`);
  for (const [heading, lines] of [['피드백 계획', feedback], ['학생 유의사항', task.notes]] as const) {
    if (lines.length) {
      const [block, blockH] = listBlock(at, heading, lines, rowNo);
      rows.push(...block);
      heights.push(...blockH);
      rowNo += 2;
    }
  }
  return [rows, heights];
}

function table(baseTable: string, task: RubricTask, tableId: number): string {
  const at = cellsOf(baseTable);
  const [head, headH] = headRows(at, task);
  const baseHeader = Array.from(baseTable.matchAll(/<hp:tr>(.*?)<\/hp:tr>/gs), (found) => found[1] ?? '')[2] ?? '';
  const header = task.stages ? replaceEvery(baseHeader, '채점 기준 및 배점', '채점 기준') : baseHeader;
  const [body, bodyH] = bodyRows(at, task, 3);
  const [tail, tailH] = tailRows(at, task, 3 + body.length);
  const rows = [head[0] ?? '', head[1] ?? '', subAll(header, ADDR_RE, (_, start) => `${start}2`), ...body, ...tail];
  const heights = [...headH, ...bodyH, ...tailH];
  let opening = group(/^<hp:tbl [^>]*>/, baseTable);
  opening = subAll(opening, /rowCnt="\d+"/, () => `rowCnt="${rows.length}"`);
  opening = subAll(opening, /<hp:tbl id="\d+"/, () => `<hp:tbl id="${tableId}"`);
  let sizes = group(/<hp:sz [^>]*\/>.*?<hp:inMargin [^>]*\/>/s, baseTable);
  sizes = subFirst(sizes, /(<hp:sz width="\d+" widthRelTo="\w+" height=")\d+/, (_, start) => `${start}${total(heights)}`);
  return opening + sizes + rows.map((row) => `<hp:tr>${row}</hp:tr>`).join('') + '</hp:tbl>';
}

// ---------------------------------------------------------------- 문서

function section(source: string, tasks: RubricTask[]): string {
  const baseTable = group(TABLE_RE, source);
  const tableAt = indexOf(source, '<hp:tbl ');
  const titles = Array.from(source.slice(0, tableAt).matchAll(/<hp:t>([^<]+)<\/hp:t>/g));
  const titleMatch = titles[titles.length - 1];
  if (titleMatch === undefined) throw new FormError('양식의 제목 문단을 찾지 못함');
  const titleStart = rfind(source, '<hp:p ', titleMatch.index);
  const holderStart = rfind(source, '<hp:p ', tableAt);
  const holderEnd = indexOf(source, '</hp:p>', indexOf(source, '</hp:tbl>')) + '</hp:p>'.length;
  const titlePara = source.slice(titleStart, holderStart);
  const holder = source.slice(holderStart, holderEnd);
  const stripLines = (value: string): string => subAll(value, LINESEG_RE, () => '');
  const pieces: string[] = [];
  tasks.forEach((task, index) => {
    let title = replaceOnce(titlePara, titleMatch[0], `<hp:t>${xml(task.title)}</hp:t>`);
    if (index) {          // 둘째 과제부터: 구역 정의를 빼고, 앞 표와 한 줄 띄운다
      title = subAll(title, /<hp:run charPrIDRef="\d+"><hp:secPr.*?<\/hp:ctrl><\/hp:run>/s, () => '');
      pieces.push(subFirst(stripLines(title), /<hp:t>[^<]*<\/hp:t>/, () => '<hp:t/>'));
    }
    pieces.push(stripLines(title) + stripLines(replaceEvery(holder, baseTable, table(baseTable, task, 1238186782 + index))));
  });
  return source.slice(0, titleStart) + pieces.join('') + source.slice(holderEnd);
}

/** 받은 값을 검사해 과제 목록으로. 잘못되면 FormError. {tasks: [...]} 또는 과제 하나. */
export function parseRubric(spec: unknown): RubricTask[] {
  checkSize(spec);
  const raw = isRecord(spec) && 'tasks' in spec ? spec.tasks : [spec];
  if (!Array.isArray(raw) || raw.length === 0) throw new FormError("'tasks'는 과제 목록이어야 함");
  checkCount(raw, RUBRIC_LIMITS.tasks, '과제');
  const tasks = raw.map((task: unknown, i) => checkTask(task, `과제 ${i + 1}`));
  const rows = tasks.flatMap((task) => task.areas.flatMap((area) => area.elements.flatMap((element) => element.levels)));
  checkCount(rows, RUBRIC_LIMITS.rows, '모든 과제의 수준 행');
  return tasks;
}

/** 검사를 마치고 본문까지 만든 뒤, 묶기만 남긴다 (본문을 만들다 나는 입력 오류도 한도를 세기 전에 나온다). */
export function prepareRubric(spec: unknown): { tasks: RubricTask[]; build: (moment: Date) => Promise<Uint8Array> } {
  const tasks = parseRubric(spec);
  const texts = rubricTexts(tasks);
  return { tasks, build: (moment) => packForm(FORM, texts, moment) };
}

/** 기본점수·예외 행에 수가 있으면 알린다. 선생님이 준 값인지 서버는 알 수 없어 막지 않는다. 요청에 없던 "9(30%)"가 그대로 나온 일이 있다. */
export function baseWarnings(tasks: RubricTask[]): string[] {
  const given = tasks.flatMap((task) => task.base).filter(([, score]) => /\d/.test(score)).map(([label, score]) => `${clean(label)}: ${clean(score)}`);
  if (!given.length) return [];
  return [`기본점수·예외 점수가 학교 학업성적관리규정과 맞는지 선생님이 확인해야 합니다 (${[...new Set(given)].join(' / ')}). 선생님이 준 값이 아니면 "○점 [확인 필요]"로 바꿔 다시 만드세요`];
}

/** 바뀐 항목: 본문(section0.xml)과 미리 보기 글. */
export function rubricTexts(tasks: RubricTask[]): Record<string, string> {
  return {
    [SECTION]: section(FORM.entries[SECTION]?.text ?? '', tasks),
    [PREVIEW]: tasks.map((task) => clean(task.title)).join('\r\n'),
  };
}

export async function buildRubricHwpx(tasks: RubricTask[], moment: Date = new Date()): Promise<Uint8Array> {
  return packForm(FORM, rubricTexts(tasks), moment);
}
