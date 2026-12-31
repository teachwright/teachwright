/**
 * 수행평가 세부 계획(채점 기준표) 한글(hwpx). skills/rubric/scripts/make_rubric_form.py 를 그대로 옮겼다.
 *
 * 기본 양식(forms/rubric.json = skills/rubric/assets/rubric_form.hwpx)의 칸을 복제해 평가 영역·요소·수준 수에 맞게
 * 행을 늘리고 줄인다. 같은 입력이면 파이썬 스크립트와 본문이 글자 하나까지 같다 (tests/hwpx-forms.test.ts 가 본다).
 */
import FORM_JSON from './forms/rubric.json' with { type: 'json' };
import { clean } from './build.js';
import {
  FormError, HEADER, PREVIEW, SECTION, checkCount, checkSize, findAll, get, group, indexOf, isRecord, or, packForm, pyStr, replaceEvery, replaceOnce,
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
export interface RubricTask { title: string; standards: string[]; methods: unknown[]; timing: string; areas: Area[]; stages: boolean; base: [string, string][]; notes: string[]; scale: unknown }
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
  const timing = task.timing;
  if (timing !== undefined && timing !== null && typeof timing !== 'string') throw new FormError(`${where}: 'timing'(평가 시기)은 글이어야 함`);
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
    title: needText(task.title, `${where} 제목`), standards: standards as string[], methods, timing: strip(timing ?? ''),
    areas, stages: usesStages(areas, where), base: (base as unknown[][]).map((row) => [pyStr(row[0]), pyStr(row[1])]),
    notes: notes === undefined || notes === null ? [...DEFAULT_NOTES] : notes as string[], scale: task.scale,
  };
}

/** make_rubric_form.py 의 SCALE_SUMS·SCALE_PER_LINE 과 같다. */
const SCALE_SUMS = 400;
const SCALE_PER_LINE = 4;

const elementsOf = (task: RubricTask): Element[] => task.areas.flatMap((area) => area.elements);
/** 파이썬 round(값, 4). 소수 점수를 더할 때 생기는 0.30000000000000004 같은 값을 하나로 본다. */
const round4 = (value: number): number => Number(value.toFixed(4));

/** 요소마다 수준 하나씩 고를 때 나올 수 있는 합 (큰 것부터). */
function sums(task: RubricTask): number[] {
  let totals = new Set<number>([0]);
  for (const element of elementsOf(task)) {
    const next = new Set<number>();
    for (const sum of totals) for (const [, points] of element.levels) next.add(round4(sum + Number(points)));
    totals = next;
    if (totals.size > SCALE_SUMS) throw new FormError("나올 수 있는 점수 합이 너무 많아 평가 척도를 셀 수 없음. 수준 점수의 소수를 줄이거나 'scale'로 직접 적어 주세요");
  }
  return [...totals].sort((x, y) => y - x);
}

/** 평가 척도: 학교가 정한 'scale'이 있으면 준 대로, 없으면 실제로 나올 수 있는 합을 큰 것부터 빠짐없이. 구간으로 묶지 않는다. */
function scaleOf(task: RubricTask): string[] {
  if (task.scale !== undefined && task.scale !== null) {
    if (!Array.isArray(task.scale) || task.scale.length === 0) throw new FormError("'scale'은 점수 목록이어야 함");
    checkCount(task.scale, RUBRIC_LIMITS.scale, "'scale'");
    return task.scale.map((value: unknown) => (typeof value === 'string' ? value : fmt(score(value, 'scale'))));
  }
  if (task.stages) return [...new Set(elementsOf(task).flatMap((element) => element.levels.map(([, mark]) => String(mark))))];
  return [...new Set(sums(task).map(fmt))];
}

/** 학교가 준 척도 가운데 요소 점수를 더해 나올 수 없는 점수. "9~6" 같은 글은 양 끝 수를 본다. */
function impossible(task: RubricTask): string[] {
  if (task.scale === undefined || task.scale === null || task.stages) return [];
  const possible = new Set(sums(task).map(fmt));
  const numbers = scaleOf(task).flatMap((value) => findAll(/[0-9]+(?:\.[0-9]+)?/, value));
  return [...new Set(numbers.map((number) => fmt(Number(number))))].filter((number) => !possible.has(number));
}

/** 척도 칸의 줄. 한 줄에 하나씩, 칸 높이를 넘치면 칸 너비에 들어가는 만큼 한 줄에 여러 점수. */
function scaleLines(task: RubricTask, width: number, height: number): string[] {
  const values = scaleOf(task);
  if (task.stages) return values;
  const room = Math.max(1, Math.floor((height - 400) / LINE_PITCH));
  let lines = values;
  for (let count = 2; count <= SCALE_PER_LINE; count += 1) {
    const packed = Array.from({ length: Math.ceil(values.length / count) }, (_, i) => values.slice(i * count, (i + 1) * count).join(', '));
    if (lines.length <= room || packed.some((line) => linesIn(line, width) > 1)) break;
    lines = packed;
  }
  return lines;
}

/** 나올 수 없는 점수 알림. 학교가 척도를 주었으면 합을 다 세지 못해도 파일은 만든다. */
function scaleWarning(task: RubricTask): string[] {
  const title = clean(task.title);
  let wrong: string[];
  try {
    wrong = impossible(task);
  } catch (error) {
    if (!(error instanceof FormError)) throw error;
    return [`「${title}」 나올 수 있는 합이 너무 많아, 주신 평가 척도에 나올 수 없는 점수가 있는지 확인하지 못했습니다. 선생님에게 알리세요`];
  }
  return wrong.length ? [`「${title}」 평가 척도에 요소 점수를 더해 나올 수 없는 점수가 있습니다 (${wrong.join(', ')}). 학교가 정한 척도면 그대로 두고 선생님에게 알리고, 아니면 scale 을 빼고 다시 만드세요`] : [];
}

/** 만든 뒤 AI 가 답에서 묻거나 알릴 점: 만점, 나올 수 없는 척도 점수. */
export function scoreNotices(tasks: RubricTask[]): { notes: string[]; warnings: string[] } {
  const scored = tasks.filter((task) => !task.stages);
  return {
    notes: scored.map((task) => `「${clean(task.title)}」 만점: ${fmt(total(elementsOf(task).map(maxScore)))}점. 선생님이 만점을 말하지 않았으면 답에서 이 만점이 맞는지 꼭 물어보세요`),
    warnings: scored.flatMap(scaleWarning),
  };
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
  const heights = [stdH, MIN_ROW];
  if (task.timing) {
    const h = rowHeight(task.timing, widthOf(at(2, 1)));
    heights.push(h);
    rows.push(cell(at(0, 1), 2, h, texts(at(0, 1), ['평가 시기'])) + cell(at(2, 1), 2, h, texts(at(2, 1), [task.timing])));
  }
  const headerH = Number(group(/height="(\d+)"/, group(/<hp:cellSz [^>]*>/, at(2, 2)), 1));
  return [rows, [...heights, headerH]];
}

const maxScore = (element: Element): number => Math.max(...element.levels.map(([, s]) => Number(s)));
/** 이름 아래 줄의 만점 "(9점)". 단계 이름만 쓰면 없다. "(100점)"처럼 칸보다 길어 "점)"만 넘어가면 괄호를 뺀다. */
function pointsLine(elements: Element[], stages: boolean, width: number): string[] {
  if (stages) return [];
  const points = `${fmt(total(elements.map(maxScore)))}점`;
  return [linesIn(`(${points})`, width) > 1 ? points : `(${points})`];
}

const BORDER_RE = /borderFillIDRef="(\d+)"/;
/** tc 칸의 테두리만 other 칸의 것으로. */
const bordered = (tc: string, other: string): string => subFirst(tc, BORDER_RE, () => group(BORDER_RE, other));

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
  const written = plan.map(({ text, mark, kind }) => Math.max(rowHeight(text, widthOf(at(2, kind))), rowHeight(mark, widthOf(at(3, kind)))));
  const scale = scaleLines(task, widthOf(at(4, 3)), total(written));
  // 그래도 넘치면 모든 행을 고르게 늘린다 (한글은 마지막 행만 늘린다)
  const lacking = task.stages ? 0 : Math.max(0, scale.length * LINE_PITCH + 400 - total(written));
  const heights = written.map((height) => height + Math.ceil(lacking / written.length));
  // 양식의 영역 칸(0, 3)은 머리행과 맞닿아 위쪽이 두 줄이다. 둘째 영역부터는 위쪽이 한 줄인 기본점수 칸(0, 19)의 테두리를 쓴다
  const laterArea = bordered(at(0, 3), at(0, 19));
  const spanHeight = (from: number, span: number): number => total(heights.slice(from, from + span));
  const rows = plan.map(({ area, element, e, l, text, mark, kind }, position) => {
    const rowNo = start + position;
    const height = heights[position] ?? 0;
    let cells = '';
    if (e === 0 && l === 0) {
      const span = total(area.elements.map((item) => item.levels.length));
      const source = position === 0 ? at(0, 3) : laterArea;
      cells += cell(source, rowNo, spanHeight(position, span), texts(source, [area.name, ...pointsLine(area.elements, task.stages, widthOf(source))]), span);
    }
    if (l === 0) {
      const span = element.levels.length;
      const source = kind === 3 ? at(1, 3) : at(1, 7);
      cells += cell(source, rowNo, spanHeight(position, span), texts(source, [element.name, ...pointsLine([element], task.stages, widthOf(source))]), span);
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
  const [body, bodyH] = bodyRows(at, task, headH.length);
  const [tail, tailH] = tailRows(at, task, headH.length + body.length);
  const rows = [...head, subAll(header, ADDR_RE, (_, start) => `${start}${head.length}`), ...body, ...tail];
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

/** 표마다 맨 아래 선을 바깥 선(0.4 mm)으로 (파이썬 _close_tables). 양식에 그런 테두리가 없으면 머리 정보에 하나 더한다. */
function closeTables(source: string, header: string): [string, string] {
  const fills = new Map(findAll(/<hh:borderFill id="\d+".*?<\/hh:borderFill>/s, header).map((fill) => [group(/id="(\d+)"/, fill, 1), fill]));
  const top = Math.max(...[...fills.keys()].map(Number));
  const added = new Map<string, string>();
  const extra: string[] = [];
  const closed = (id: string): string => {
    const old = fills.get(id) ?? '';
    const fill = subFirst(old, /<hh:bottomBorder type="\w+" width="[^"]+"/, () => '<hh:bottomBorder type="SOLID" width="0.4 mm"');
    if (fill === old) return id;
    const known = added.get(id);
    if (known !== undefined) return known;
    const next = String(top + added.size + 1);
    added.set(id, next);
    extra.push(replaceOnce(fill, `id="${id}"`, `id="${next}"`));
    return next;
  };
  const body = subAll(source, TABLE_RE, (found) => {
    const rows = Number(group(/rowCnt="(\d+)"/, found, 1));
    return subAll(found, CELL_RE, (tc) => {
      const end = Number(group(/rowAddr="(\d+)"/, tc, 1)) + Number(group(/rowSpan="(\d+)"/, tc, 1));
      return end === rows ? subFirst(tc, BORDER_RE, (_, id) => `borderFillIDRef="${closed(id ?? '')}"`) : tc;
    });
  });
  if (!extra.length) return [body, header];
  const counted = subFirst(header, /(<hh:borderFills itemCnt=")\d+/, (_, head) => `${head}${fills.size + extra.length}`);
  return [body, replaceOnce(counted, '</hh:borderFills>', `${extra.join('')}</hh:borderFills>`)];
}

/** 바뀐 항목: 본문(section0.xml)과 미리 보기 글, 테두리를 더했으면 머리 정보(header.xml). */
export function rubricTexts(tasks: RubricTask[]): Record<string, string> {
  const original = FORM.entries[HEADER]?.text ?? '';
  const [body, header] = closeTables(section(FORM.entries[SECTION]?.text ?? '', tasks), original);
  return {
    [SECTION]: body,
    ...(header === original ? {} : { [HEADER]: header }),
    [PREVIEW]: tasks.map((task) => clean(task.title)).join('\r\n'),
  };
}

export async function buildRubricHwpx(tasks: RubricTask[], moment: Date = new Date()): Promise<Uint8Array> {
  return packForm(FORM, rubricTexts(tasks), moment);
}
