/**
 * 교수·학습 과정안(수업지도안 약안) 한글(hwpx). skills/lesson-plan/scripts/make_lesson_form.py 를 그대로 옮겼다.
 *
 * 기본 양식(forms/lesson.json = skills/lesson-plan/assets/lesson_plan_form.hwpx)의 머리 띠·수업 정보표·활동표를 바탕으로
 * 칸과 행을 내용에 맞게 바꾸고, 단계 칸은 세로로 합친다. 글 속 {{x^2+1}} 은 한글 수식이 된다.
 * 같은 입력이면 파이썬 스크립트와 본문·머리 정보가 글자 하나까지 같다 (tests/hwpx-forms.test.ts 가 본다).
 */
import FORM_JSON from './forms/lesson.json' with { type: 'json' };
import { clean } from './build.js';
import { equationXml, splitEquations } from './equation.js';
import { equationScript } from './sheet.js';
import {
  FormError, HEADER, PREVIEW, SECTION, checkCount, checkSize, escapeXml, findAll, get, group, indexOf, isRecord, or, packForm, pyStr,
  replaceOnce, stringsIn, strip, subAll, subFirst, textUnits, type FormPackage,
} from './form.js';

const FORM = FORM_JSON as FormPackage;
const TABLE_RE = /<hp:tbl .*?<\/hp:tbl>/s;
const CELL_RE = /<hp:tc .*?<\/hp:tc>/s;
const GOAL_NUMBER = /^\s*\d+[.)](?!\d)\s*/; // "3.1 운동", "2.5배"의 숫자는 번호가 아니다
const OPTIONAL_ROWS = [['target', '대상'], ['date', '일시'], ['instructor', '수업자']] as const; // 값을 줄 때만 생기는 행
const COLUMNS = [3800, 6000, 14400, 10600, 9700, 3694];
const INTEGRATED_COLUMNS = [3800, 4400, 23000, 3694, 8300, 5000];
type Layout = 'split' | 'integrated';
const BODY_CELLS: Record<Layout, [number, string][]> = {
  split: [[1, 'content'], [2, 'teacher'], [3, 'student'], [4, 'materials'], [5, 'time']],
  integrated: [[1, 'group'], [2, 'activity'], [4, 'time'], [4, 'materials'], [5, 'assess']],
};
export const LAYOUTS: Layout[] = ['split', 'integrated'];
const INTEGRATED_HEAD: [number, string | null][] = [[0, null], [1, '학습\n형태'], [2, null], [4, '소요\n시간'], [4, null], [5, '평가']];
const CENTER_KEYS = ['content', 'group', 'time', 'assess'];
const EVAL_COLUMNS = [7400, 6200, 25400, 9194] as const;
const DEFAULT_LEVELS = ['상', '중', '하'];
const MAX_LEVELS = 5;
const UNKNOWN = '[확인 필요]';
const STAGE_PARA = '3';
const STAGE_CHAR = '1';
const CONTENT_PARA = '13';
const CONTENT_CHAR = '3';
const BODY_CHAR = '0';
const TIME_PARA = '13';
const LEFT_PARA = '16';
const INFO_PARA = '2';
const INFO_CHAR = '14';
const GOAL_PARA = '16';
const GOAL_CHAR = '2';
const PREP_PARA = '4';
const PREP_CHAR = '15';
const LABEL_PARA = '3';
const LABEL_CHAR = '13';
const HANG = 1000;
const LINE = 1300;
const PAD = 600;

interface EvalItem { element: string; method: string; feedback: string; levels: string[] }
export interface LessonSpec {
  raw: Record<string, unknown>;
  goals: string[];
  rows: Record<string, unknown>[];
  prep: Record<string, unknown>;
  layout: Layout;
  stages: { name: unknown; steps: Record<string, unknown>[] }[];
  evaluation: EvalItem[];
  evaluationLevels: string[];
}

const total = (values: readonly number[]): number => values.reduce((a, b) => a + b, 0);
/** 파이썬 str(value) (글이면 그대로). */
const pyText = (value: unknown): string => (typeof value === 'string' ? value : pyStr(value));

// ---------------------------------------------------------------- 글

class Writer {
  private nextId = 1700000001;
  header: string;
  private count: number;
  private readonly made = new Map<string, string>();
  readonly hangPara: string;

  constructor(header: string) {
    this.header = header;
    this.count = Number(group(/<hh:paraProperties itemCnt="(\d+)"/, header, 1));
    this.hangPara = this.wordWrap(LEFT_PARA, HANG);
  }

  /** para 문단 모양을 본떠, 왼쪽 정렬·어절 단위 줄바꿈(·내어쓰기)인 새 모양 번호를 돌려준다. */
  wordWrap(paraId: string, hang = 0): string {
    const key = `${paraId},${hang}`;
    const known = this.made.get(key);
    if (known !== undefined) return known;
    const base = group(new RegExp(`<hh:paraPr id="${paraId}".*?</hh:paraPr>`, 's'), this.header);
    const newId = String(this.count);
    let shape = replaceOnce(base, `<hh:paraPr id="${paraId}"`, `<hh:paraPr id="${newId}"`);
    shape = replaceOnce(shape, 'breakNonLatinWord="KEEP_WORD"', 'breakNonLatinWord="BREAK_WORD"');
    shape = replaceOnce(shape, 'horizontal="JUSTIFY"', 'horizontal="LEFT"');
    if (hang) {
      const parts = shape.split('<hp:default>');
      if (parts.length !== 2) throw new Error('양식 문단 모양의 꼴이 바뀜');
      const head = subFirst(parts[0] ?? '', /<hc:intent value="-?\d+"/, () => `<hc:intent value="-${hang}"`);
      const tail = subFirst(parts[1] ?? '', /<hc:intent value="-?\d+"/, () => `<hc:intent value="-${hang * 2}"`);
      shape = `${head}<hp:default>${tail}`;
    }
    this.header = replaceOnce(this.header, '</hh:paraProperties>', `${shape}</hh:paraProperties>`);
    this.count += 1;
    this.header = subFirst(this.header, /<hh:paraProperties itemCnt="\d+"/, () => `<hh:paraProperties itemCnt="${this.count}"`);
    this.made.set(key, newId);
    return newId;
  }

  runs(value: string, char: string): string {
    const pieces: string[] = [];
    for (const [piece, isEquation] of splitEquations(value)) {
      if (isEquation) {
        pieces.push(`<hp:run charPrIDRef="${char}">${equationXml(this.nextId, equationScript(clean(piece)))}<hp:t/></hp:run>`);
        this.nextId += 1;
      } else if (clean(piece)) {
        pieces.push(`<hp:run charPrIDRef="${char}"><hp:t>${escapeXml(clean(piece))}</hp:t></hp:run>`);
      }
    }
    return pieces.join('') || `<hp:run charPrIDRef="${char}"/>`;
  }

  paragraphs(value: unknown, paraId: string, char: string): string {
    return pyText(or(value, '')).split('\n').map((line) => `<hp:p id="0" paraPrIDRef="${paraId}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">`
      + `${this.runs(line, char)}</hp:p>`).join('');
  }
}

function linesIn(value: unknown, width: number): number {
  let count = 0;
  for (const line of pyText(or(value, '')).split('\n')) {
    count += Math.max(1, Math.ceil(textUnits(line.replace(/\{\{.*?\}\}/g, '수수')) / Math.max(1000, width - 1020)));
  }
  return count;
}

// ---------------------------------------------------------------- 칸

interface CellOptions { colSpan?: number; rowSpan?: number; header?: boolean }

function cell(tc: string, col: number, row: number, width: number, height: number, body: string, options: CellOptions = {}): string {
  const found = /(<hp:subList [^>]*>).*(<\/hp:subList>)/s.exec(tc);
  if (!found) throw new Error('양식 칸에 subList 가 없음');
  let out = tc.slice(0, found.index) + found[1] + body + found[2] + tc.slice(found.index + found[0].length);
  out = subFirst(out, /<hp:cellAddr colAddr="\d+" rowAddr="\d+"\/>/, () => `<hp:cellAddr colAddr="${col}" rowAddr="${row}"/>`);
  out = subFirst(out, /<hp:cellSpan colSpan="\d+" rowSpan="\d+"\/>/, () => `<hp:cellSpan colSpan="${options.colSpan ?? 1}" rowSpan="${options.rowSpan ?? 1}"/>`);
  out = subFirst(out, /<hp:cellSz width="\d+" height="\d+"\/>/, () => `<hp:cellSz width="${width}" height="${height}"/>`);
  return subFirst(out, /(<hp:tc [^>]*?)header="\d"/, (_, start) => `${start}header="${Number(options.header === true)}"`);
}

type Cells = (col: number, row: number) => string;

function cellsOf(table: string): Cells {
  const found = new Map<string, string>();
  for (const tc of findAll(CELL_RE, table)) {
    const address = /colAddr="(\d+)" rowAddr="(\d+)"/.exec(tc);
    if (address) found.set(`${Number(address[1])},${Number(address[2])}`, tc);
  }
  return (col, row) => {
    const tc = found.get(`${col},${row}`);
    if (tc === undefined) throw new Error(`양식 표에 (${col}, ${row}) 칸이 없음`);
    return tc;
  };
}

const bodyOf = (tc: string): string => group(/<hp:subList [^>]*>(.*)<\/hp:subList>/s, tc, 1);

function sizeOf(tc: string): [number, number] {
  const found = /<hp:cellSz width="(\d+)" height="(\d+)"/.exec(tc);
  if (!found) throw new Error('양식 칸에 cellSz 가 없음');
  return [Number(found[1]), Number(found[2])];
}

/** 정보표 높이 어림이 이보다 크면 한 쪽에 들지 못할 수 있다 (본문 높이 71,435. 한글이 그린 높이는 어림보다 클 수 있다). */
const LONG_INFO = 45000;
/** 표 하나를 담는 문단의 시작 */
const HOLDER = '<hp:p id="0" paraPrIDRef="2" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0"><hp:run charPrIDRef="6">';

function resize(table: string, rows: string[], heights: number[], inline = false): string {
  const opening = subAll(group(/^<hp:tbl [^>]*>/, table), /rowCnt="\d+"/, () => `rowCnt="${rows.length}"`);
  let sizes = group(/<hp:sz [^>]*\/>.*?<hp:inMargin [^>]*\/>/s, table);
  sizes = subFirst(sizes, /(<hp:sz width="\d+" widthRelTo="\w+" height=")\d+/, (_, start) => `${start}${total(heights)}`);
  if (inline) {          // 문단 바로 아래에 붙여 쪽을 넘어 나뉘게 한다 (글자처럼 놓은 표는 나뉘지 않는다)
    sizes = subFirst(sizes, /treatAsChar="\d"/, () => 'treatAsChar="0"');
    sizes = subFirst(sizes, /vertOffset="\d+"/, () => 'vertOffset="0"');
  }
  return opening + sizes + rows.map((row) => `<hp:tr>${row}</hp:tr>`).join('') + '</hp:tbl>';
}

// ---------------------------------------------------------------- 입력 검사

function textOf(spec: unknown, key: string): string {
  const value = get(spec, key, '');
  if (value === undefined || value === null) return '';
  if (typeof value !== 'string' && typeof value !== 'number') throw new FormError(`'${key}'는 글이어야 함 (받은 값: ${pyStr(value)})`);
  return String(value);
}

function checkEvaluation(spec: Record<string, unknown>): [string[], EvalItem[]] {
  const names = 'evaluation_levels' in spec ? spec.evaluation_levels : [...DEFAULT_LEVELS];
  if (!Array.isArray(names) || names.length < 1 || names.length > MAX_LEVELS || !names.every((name) => typeof name === 'string' && strip(name))) {
    throw new FormError(`'evaluation_levels'(평가 단계 이름)는 글 1~${MAX_LEVELS}개 목록이어야 함 (예: ["상", "중", "하"])`);
  }
  const evaluation = or(spec.evaluation, []);
  if (!Array.isArray(evaluation) || !evaluation.every(isRecord)) {
    throw new FormError('\'evaluation\'(평가 계획)은 {"element": …, "method": …, "levels": […], "feedback": …} 목록이어야 함');
  }
  checkCount(evaluation, LESSON_LIMITS.evaluation, '평가 요소');
  const items = evaluation.map((item: Record<string, unknown>, i) => {
    let levels = or(item.levels, []);
    if (typeof levels === 'string') levels = [levels];
    if (!Array.isArray(levels) || ![0, 1, names.length].includes(levels.length)) {
      throw new FormError(`평가 요소 ${i + 1}: 'levels'는 단계 수(${names.length}개, ${names.join('·')} 순서)만큼 또는 한 문장(칸을 합쳐 씀)이어야 함`);
    }
    if (!levels.every((level) => typeof level === 'string' || typeof level === 'number')) throw new FormError(`평가 요소 ${i + 1}: 'levels'는 글 목록이어야 함`);
    const strings = levels.map(String);
    return { element: textOf(item, 'element'), method: textOf(item, 'method'), feedback: textOf(item, 'feedback'), levels: strings.length ? strings : [''] };
  });
  return [(names as string[]).map(strip), items];
}

/** 서버가 받는 개수 상한 (도구 입력 형식의 maxItems 와 같음). 파이썬 스크립트에는 없고, Worker CPU 시간을 지키려고 둔다. */
export const LESSON_LIMITS = { stages: 12, steps: 20, totalSteps: 40, goals: 20, rows: 20, evaluation: 20, equationMarks: 60 } as const;

/** 받은 값을 검사한다. 잘못되면 FormError. */
export function parseLesson(spec: unknown): LessonSpec {
  checkSize(spec);
  if (!isRecord(spec)) throw new FormError('입력은 JSON 객체여야 함');
  // "{{" 하나마다 줄 끝까지 짝을 찾으므로, 수가 많으면 시간이 제곱으로 는다
  const marks = stringsIn(spec).reduce((sum, text) => sum + (text.match(/\{(?=\{)/g)?.length ?? 0), 0);
  if (marks > LESSON_LIMITS.equationMarks) throw new FormError(`'{{' 가 너무 많습니다 (수식 ${LESSON_LIMITS.equationMarks}개까지)`);
  const stages = spec.stages;
  if (!Array.isArray(stages) || stages.length === 0) throw new FormError("'stages'(단계 목록: 도입·전개·정리 등)가 필요함");
  checkCount(stages, LESSON_LIMITS.stages, '단계');
  checkCount(stages.flatMap((stage: unknown) => (Array.isArray(get(stage, 'steps')) ? get(stage, 'steps') as unknown[] : [])), LESSON_LIMITS.totalSteps, '모든 단계의 활동 행');
  stages.forEach((stage: unknown, i) => {
    if (!isRecord(stage) || !strip(pyText(get(stage, 'name', '')))) throw new FormError(`단계 ${i + 1}: 'name'(단계 이름)이 필요함`);
    const steps = stage.steps;
    if (!Array.isArray(steps) || steps.length === 0 || !steps.every(isRecord)) {
      throw new FormError(`단계 ${i + 1}(${pyText(stage.name)}): 'steps'(활동 목록)가 필요함`);
    }
    checkCount(steps, LESSON_LIMITS.steps, `단계 ${i + 1} 활동 행`);
  });
  let goals = or(spec.goals, []);
  if (typeof goals === 'string') goals = [goals];
  if (!Array.isArray(goals) || !goals.every((goal) => typeof goal === 'string')) throw new FormError("'goals'(학습 목표)는 글 목록이어야 함");
  checkCount(goals, LESSON_LIMITS.goals, '학습 목표');
  const rows = or(spec.rows, []);
  if (!Array.isArray(rows) || !rows.every((row) => isRecord(row) && strip(pyText(get(row, 'label', ''))))) {
    throw new FormError('\'rows\'는 {"label": 이름, "text": 내용} 목록이어야 함');
  }
  checkCount(rows, LESSON_LIMITS.rows, "'rows'");
  const prep = or(spec.prep, {});
  if (!isRecord(prep)) throw new FormError('\'prep\'은 {"teacher": …, "student": …} 객체여야 함');
  const layout = or(spec.layout, LAYOUTS[0]);
  if (!LAYOUTS.includes(layout as Layout)) {
    throw new FormError(`'layout'(활동표 형식)은 "split"(분리형, 기본) 또는 "integrated"(통합형)여야 함 (받은 값: ${pyStr(layout)})`);
  }
  const [levels, evaluation] = checkEvaluation(spec);
  return {
    raw: spec, goals: goals as string[], rows: rows as Record<string, unknown>[], prep, layout: layout as Layout,
    stages: stages as LessonSpec['stages'], evaluation, evaluationLevels: levels,
  };
}

// ---------------------------------------------------------------- 표

function titleTable(writer: Writer, table: string, spec: LessonSpec): string {
  const at = cellsOf(table);
  const ids = [bodyOf(at(0, 0)), bodyOf(at(2, 0))].flatMap((body) => [group(/paraPrIDRef="(\d+)"/, body, 1), group(/charPrIDRef="(\d+)"/, body, 1)]);
  const row = cell(at(0, 0), 0, 0, ...sizeOf(at(0, 0)), writer.paragraphs(textOf(spec.raw, 'mark') || 'Ⅰ', ids[0] ?? '', ids[1] ?? ''))
    + at(1, 0)
    + cell(at(2, 0), 2, 0, ...sizeOf(at(2, 0)), writer.paragraphs(textOf(spec.raw, 'title'), ids[2] ?? '', ids[3] ?? ''));
  return resize(table, [row], [sizeOf(at(0, 0))[1]]);
}

/** 정보표 머리칸: 한글 네 글자는 양식처럼 "성 취\n기 준"으로, 나머지는 그대로. */
function label(value: string): string {
  const plain = Array.from(value.replace(/ /g, ''));
  if (plain.length === 4 && plain.every((ch) => (ch.codePointAt(0) ?? 0) > 0x2e7f)) return `${plain[0]} ${plain[1]}\n${plain[2]} ${plain[3]}`;
  return value;
}

/** 정보표를 넣는다. 짧으면 양식처럼 제목과 한 문단에, 길면 제목 아래 새 문단에 두어 쪽을 넘어 나뉘게 한다. */
function placeInfo(head: string, info: string, made: string): string {
  if (!made.slice(0, made.indexOf('<hp:tr>')).includes('treatAsChar="0"')) return replaceOnce(head, info, made);
  return `${replaceOnce(head, info, '')}${HOLDER}${made}<hp:t/></hp:run></hp:p>`;
}

function infoTable(writer: Writer, table: string, spec: LessonSpec): string {
  const at = cellsOf(table);
  const labelW = sizeOf(at(0, 2))[0];
  const valueW = sizeOf(at(1, 2))[0];
  const goals = spec.goals.map((goal, n) => `${n + 1}. ${goal.replace(GOAL_NUMBER, '')}`);
  const rows: string[] = [];
  const heights: number[] = [];
  const textRow = (labelTc: string, labelBody: string, value: string, paraId: string, char: string): void => {
    const row = rows.length;
    const h = Math.max(1565, linesIn(value, valueW) * 1600 + PAD);
    rows.push(cell(labelTc, 0, row, labelW, h, labelBody) + cell(at(1, 2), 1, row, valueW, h, writer.paragraphs(value, paraId, char), { colSpan: 6 }));
    heights.push(h);
  };
  const pairs: [string, string][] = [[textOf(spec.raw, 'topic'), textOf(spec.raw, 'period')], [textOf(spec.raw, 'subtopic'), textOf(spec.raw, 'time')]];
  pairs.forEach(([left, right], row) => {
    const [s0, s1, s2, s3] = [at(0, row), at(1, row), at(5, row), at(6, row)];
    const h = sizeOf(s0)[1];
    rows.push(s0 + cell(s1, 1, row, sizeOf(s1)[0], h, writer.paragraphs(left, writer.wordWrap(INFO_PARA), INFO_CHAR), { colSpan: 4 })
      + s2 + cell(s3, 6, row, sizeOf(s3)[0], h, writer.paragraphs(right, LABEL_PARA, INFO_CHAR)));
    heights.push(h);
  });
  for (const [key, name] of OPTIONAL_ROWS) {
    const value = textOf(spec.raw, key);
    if (strip(value) !== '') textRow(at(0, 2), bodyOf(at(0, 0)).replace('대주제', name), value, writer.wordWrap(INFO_PARA), INFO_CHAR);
  }
  textRow(at(0, 2), bodyOf(at(0, 2)), (goals.length ? goals : ['']).join('\n'), writer.wordWrap(GOAL_PARA), GOAL_CHAR);
  for (const extra of spec.rows) {
    const labelBody = writer.paragraphs(label(pyText(extra.label)), LABEL_PARA, LABEL_CHAR);
    textRow(at(0, 2), labelBody, pyText(or(get(extra, 'text', ''), '')), writer.wordWrap(GOAL_PARA), GOAL_CHAR);
  }
  textRow(at(0, 3), bodyOf(at(0, 3)), textOf(spec.raw, 'style'), writer.wordWrap(INFO_PARA), INFO_CHAR);
  const prepRow = rows.length;
  ([['teacher', 4], ['student', 5]] as const).forEach(([key, sourceRow], offset) => {
    const value = pyText(or(get(spec.prep, key, ''), ''));
    const h = Math.max(1571, linesIn(value, sizeOf(at(2, sourceRow))[0]) * 1600 + PAD);
    let rowXml = '';
    if (offset === 0) rowXml += cell(at(0, 4), 0, prepRow, labelW, 0, bodyOf(at(0, 4)), { rowSpan: 2 });
    rowXml += cell(at(1, sourceRow), 1, prepRow + offset, ...sizeOf(at(1, sourceRow)), bodyOf(at(1, sourceRow)));
    rowXml += cell(at(2, sourceRow), 2, prepRow + offset, sizeOf(at(2, sourceRow))[0], h,
      writer.paragraphs(value, writer.wordWrap(PREP_PARA), PREP_CHAR), { colSpan: 5 });
    rows.push(rowXml);
    heights.push(h);
  });
  const both = (heights[prepRow] ?? 0) + (heights[prepRow + 1] ?? 0);
  rows[prepRow] = subFirst(rows[prepRow] ?? '', /(<hp:cellSz width="\d+" height=")0"/, (_, start) => `${start}${both}"`);
  return resize(table, rows, heights, total(heights) > LONG_INFO);
}

function labelParagraphs(value: string): string {
  return value.split('\n').map((line) => `<hp:p id="0" paraPrIDRef="${LABEL_PARA}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">`
    + `<hp:run charPrIDRef="${LABEL_CHAR}"><hp:t>${escapeXml(clean(line))}</hp:t></hp:run></hp:p>`).join('');
}

function activityHead(at: Cells, layout: Layout): [string[], number[]] {
  if (layout === 'integrated') {
    const row = INTEGRATED_HEAD.map(([source, value], col) => cell(at(source, 0), col, 0, INTEGRATED_COLUMNS[col] ?? 0, 564,
      value === null ? bodyOf(at(source, 0)) : labelParagraphs(value), { header: true })).join('');
    return [[row], [564]];
  }
  const w = COLUMNS;
  const head0 = cell(at(0, 0), 0, 0, w[0] ?? 0, 564, bodyOf(at(0, 0)), { rowSpan: 2, header: true })
    + cell(at(1, 0), 1, 0, w[1] ?? 0, 564, bodyOf(at(1, 0)), { rowSpan: 2, header: true })
    + cell(at(2, 0), 2, 0, (w[2] ?? 0) + (w[3] ?? 0), 282, bodyOf(at(2, 0)), { colSpan: 2, header: true })
    + cell(at(4, 0), 4, 0, w[4] ?? 0, 564, bodyOf(at(4, 0)), { rowSpan: 2, header: true })
    + cell(at(5, 0), 5, 0, w[5] ?? 0, 564, bodyOf(at(5, 0)), { rowSpan: 2, header: true });
  const head1 = cell(at(2, 1), 2, 1, w[2] ?? 0, 282, bodyOf(at(2, 1)), { header: true })
    + cell(at(3, 1), 3, 1, w[3] ?? 0, 282, bodyOf(at(3, 1)), { header: true });
  return [[head0, head1], [282, 282]];
}

/** 통합형에는 학습내용 칸이 없으므로 학습내용을 활동 첫 줄에 "◉ 학습내용"으로 넣는다. */
function withContentLine(content: string, activity: string): string {
  const line = content.split(/\s+/u).filter(Boolean).join(' ');
  if (!line) return activity;
  const marked = line.startsWith('◉') ? line : `◉ ${line}`;
  return strip(activity) ? `${marked}\n${activity}` : marked;
}

/** 활동 한 행의 글. 통합형 칸(activity)을 주지 않으면 교사 글 다음 줄에 학생 글을 잇는다. */
function stepTexts(step: Record<string, unknown>): Record<string, string> {
  const keys = ['content', 'teacher', 'student', 'materials', 'time', 'group', 'activity', 'assess'];
  const texts: Record<string, string> = Object.fromEntries(keys.map((key) => [key, pyText(or(get(step, key, ''), ''))]));
  const activity = strip(texts.activity ?? '') ? texts.activity ?? '' : [texts.teacher ?? '', texts.student ?? ''].filter((value) => strip(value)).join('\n');
  return { ...texts, activity: withContentLine(texts.content ?? '', activity) };
}

function bodyStyle(writer: Writer, key: string): [string, string] {
  if (key === 'content') return [CONTENT_PARA, CONTENT_CHAR];
  if (CENTER_KEYS.includes(key)) return [TIME_PARA, BODY_CHAR];
  return [writer.hangPara, BODY_CHAR];
}

function activityTable(writer: Writer, table: string, spec: LessonSpec): string {
  const at = cellsOf(table);
  const { layout } = spec;
  const w = layout === 'integrated' ? INTEGRATED_COLUMNS : COLUMNS;
  const body = BODY_CELLS[layout].map((entry, i) => [entry, w[i + 1] ?? 0] as const);
  const [rows, heights] = activityHead(at, layout);
  spec.stages.forEach((stage, s) => {
    // 테두리는 양식의 첫 단계(도입)·가운데 단계(전개)·끝 단계(정리) 행을 본뜬다
    const source = s === 0 ? 2 : s === spec.stages.length - 1 ? 4 : 3;
    const steps = stage.steps.map(stepTexts);
    const stepHeights = steps.map((texts) => Math.max(1500,
      Math.max(...body.filter(([[, key]]) => key !== 'time').map(([[, key], width]) => linesIn(texts[key] ?? '', width))) * LINE + PAD));
    steps.forEach((texts, t) => {
      const rowNo = rows.length;
      const h = stepHeights[t] ?? 0;
      let row = '';
      if (t === 0) {
        row += cell(at(0, source), 0, rowNo, w[0] ?? 0, total(stepHeights),
          writer.paragraphs(pyText(stage.name), STAGE_PARA, STAGE_CHAR), { rowSpan: steps.length });
      }
      body.forEach(([[formCol, key], width], i) => {
        row += cell(at(formCol, source), i + 1, rowNo, width, h, writer.paragraphs(texts[key] ?? '', ...bodyStyle(writer, key)));
      });
      rows.push(row);
      heights.push(h);
    });
  });
  const resized = resize(table, rows, heights, true);
  return subFirst(resized, /colCnt="\d+"/, () => `colCnt="${w.length}"`);
}

// ---------------------------------------------------------------- 평가 계획표

function levelWidths(count: number): number[] {
  const base = Math.floor(EVAL_COLUMNS[2] / count);
  return [...Array<number>(count - 1).fill(base), EVAL_COLUMNS[2] - base * (count - 1)];
}

function evalHead(at: Cells, names: string[]): string[] {
  const w = EVAL_COLUMNS;
  const last = 2 + names.length;
  const head = (source: [number, number], col: number, row: number, width: number, height: number, value: string, options: CellOptions = {}): string => (
    cell(at(...source), col, row, width, height, labelParagraphs(value), { ...options, header: true }));
  const row0 = head([0, 0], 0, 0, w[0], 564, '평가 요소', { rowSpan: 2 }) + head([1, 0], 1, 0, w[1], 564, '평가 방법', { rowSpan: 2 })
    + head([2, 0], 2, 0, w[2], 282, '평가 기준', { colSpan: names.length })
    + head([5, 0], last, 0, w[3], 564, `피드백(${names[names.length - 1] ?? ''})`, { rowSpan: 2 });
  const widths = levelWidths(names.length);
  const row1 = names.map((name, i) => head([2, 1], 2 + i, 1, widths[i] ?? 0, 282, name)).join('');
  return [row0, row1];
}

function evalRow(writer: Writer, at: Cells, source: number, rowNo: number, names: string[], item: EvalItem): [string, number] {
  const merged = item.levels.length === 1 && 1 < names.length;          // 한 문장이면 단계 칸을 합친다 (가치·태도 등)
  const widthsOfLevels = merged ? [EVAL_COLUMNS[2]] : levelWidths(names.length);
  const texts = [item.element, item.method, ...item.levels, item.feedback].map((value) => (strip(clean(value)) ? value : UNKNOWN));
  const widths = [EVAL_COLUMNS[0], EVAL_COLUMNS[1], ...widthsOfLevels, EVAL_COLUMNS[3]];
  const h = Math.max(1500, Math.max(...texts.map((value, i) => linesIn(value, widths[i] ?? 0))) * LINE + PAD);
  let row = cell(at(0, source), 0, rowNo, widths[0] ?? 0, h, writer.paragraphs(texts[0], CONTENT_PARA, CONTENT_CHAR))
    + cell(at(1, source), 1, rowNo, widths[1] ?? 0, h, writer.paragraphs(texts[1], CONTENT_PARA, BODY_CHAR));
  texts.slice(2, -1).forEach((value, index) => {
    row += cell(at(2, source), 2 + index, rowNo, widthsOfLevels[index] ?? 0, h, writer.paragraphs(value, CONTENT_PARA, BODY_CHAR),
      { colSpan: merged ? names.length : 1 });
  });
  row += cell(at(5, source), 2 + names.length, rowNo, widths[widths.length - 1] ?? 0, h, writer.paragraphs(texts[texts.length - 1], CONTENT_PARA, BODY_CHAR));
  return [row, h];
}

function evaluationTable(writer: Writer, table: string, spec: LessonSpec): string {
  const at = cellsOf(table);
  const names = spec.evaluationLevels;
  const items = spec.evaluation;
  const rows = evalHead(at, names);
  const heights = [282, 282];
  items.forEach((item, index) => {
    const source = index === items.length - 1 ? 4 : index === 0 ? 2 : 3;    // 끝 행은 아래 굵은 바깥선
    const [row, height] = evalRow(writer, at, source, rows.length, names, item);
    rows.push(row);
    heights.push(height);
  });
  let resized = resize(table, rows, heights, true);
  resized = subFirst(resized, /colCnt="\d+"/, () => `colCnt="${3 + names.length}"`);
  return subFirst(resized, /<hp:tbl id="(\d+)" zOrder="\d+"/, (_, id) => `<hp:tbl id="${Number(id) + 1}" zOrder="3"`);
}

// ---------------------------------------------------------------- 문서

/** 바뀐 항목: 본문(section0.xml), 머리 정보(header.xml), 미리 보기 글. */
export function lessonTexts(spec: LessonSpec): Record<string, string> {
  const section = FORM.entries[SECTION]?.text ?? '';
  const writer = new Writer(FORM.entries[HEADER]?.text ?? '');
  const tables = findAll(TABLE_RE, section);
  if (tables.length !== 3) throw new Error('기본 양식의 표 구성이 바뀜 (표 3개여야 함)');
  const [activity, title, info] = tables as [string, string, string];
  const first = indexOf(section, '<hp:p ');
  const end = indexOf(section, '</hp:p>', indexOf(section, info) + info.length) + '</hp:p>'.length;
  let head = replaceOnce(section.slice(first, end), activity, '');
  const titleXml = titleTable(writer, title, spec);        // 파이썬과 같은 차례로 만든다 (수식 번호·문단 모양 번호가 이 차례로 붙음)
  head = replaceOnce(head, title, titleXml);
  const infoXml = infoTable(writer, info, spec);
  head = placeInfo(head, info, infoXml);
  head = subAll(head, /<hp:linesegarray>.*?<\/hp:linesegarray>/s, () => '');
  let body = `${HOLDER}${activityTable(writer, activity, spec)}<hp:t/></hp:run></hp:p>`;
  if (spec.evaluation.length) {          // 빈 줄 하나를 두고 평가 계획표
    body += `${HOLDER}<hp:t/></hp:run></hp:p>${HOLDER}${evaluationTable(writer, activity, spec)}<hp:t/></hp:run></hp:p>`;
  }
  return {
    [SECTION]: section.slice(0, first) + head + body + section.slice(end),
    [HEADER]: writer.header,
    [PREVIEW]: clean(textOf(spec.raw, 'title')),
  };
}

export async function buildLessonHwpx(spec: LessonSpec, moment: Date = new Date()): Promise<Uint8Array> {
  return packForm(FORM, lessonTexts(spec), moment);
}

/** 검사를 마치고 본문·머리 정보까지 만든 뒤, 묶기만 남긴다 (칸 글 꼴 오류도 한도를 세기 전에 나온다). */
export function prepareLesson(input: unknown): { spec: LessonSpec; build: (moment: Date) => Promise<Uint8Array> } {
  const spec = parseLesson(input);
  const texts = lessonTexts(spec);
  return { spec, build: (moment) => packForm(FORM, texts, moment) };
}

export const lessonTitle = (spec: LessonSpec): string => clean(textOf(spec.raw, 'title'));
