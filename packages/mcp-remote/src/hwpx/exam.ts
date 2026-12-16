/**
 * 평가 문항 → 일반 2단 시험지(문제지)와 정답·해설 한글 파일. shared/scripts/make_exam_plain.py 를 그대로 옮겼다.
 *
 * 입력을 검사하고(read_exam), 문제지(exam_spec)나 정답·해설(answers_spec) 블록으로 바꾼 뒤 sheet.ts 가 본문을 만든다.
 * 학교 원안지 양식(fill_exam.py)은 무료 요금제 CPU 한도(10ms)에 들지 않아 플러그인(스킬)에서만 쓴다.
 */
import { HwpxInputError, clean, packageHwpx } from './build.js';
import { SheetError, buildSheetSection, plainText, type Cell, type CellSpec, type Layout, type SheetBlock, type SheetSpec } from './sheet.js';

export const EXAM_LIMITS = {
  items: 25, choices: 5, box: 10, notes: 6, lines: 15, chars: 1000, totalChars: 12_000, equationMarks: 150, boldMarks: 100,
} as const;   // 한도 끝 입력도 무료 요금제 CPU 10ms 안에 (실측)
// 파이썬과 JS 가 공백으로 보는 범위가 다른 글자(BOM·NEL·제어 문자)는 읽을 때 지운다 (두 쪽 본문을 같게)
const STRAY = /[\x00-\x08\x0e-\x1f\x7f\x85\ufeff]/g;
const EQUATION_MARK = /\{(?=\{)/g;
const BOLD_MARK = /\*(?=\*)/g;
const CIRCLED = [...'①②③④⑤'];
const KINDS = ['regular', 'quiz'] as const;
const LAYOUTS: readonly Layout[] = ['auto', '1x5', '2x3', '5x1'];
const DEFAULT_LINES = 4;
const BUNDLE_ITEMS = 5;
const MAX_BUNDLES = 4;
const REGULAR_NOTES = ['선택형은 답안지에 컴퓨터용 사인펜으로 표기하시오.', '서답형은 답안지의 정해진 칸에 검은색 볼펜으로 쓰시오.', '문항마다 배점이 표시되어 있습니다.'];

interface ExamItem {
  stem: string; points: number; box: string[]; boxLabel: string; bogi: string[];
  choices: string[]; layout: Layout; lines: number; answer: string; explanation: string;
}

export interface Exam {
  title: string; subject: string; grade: string; period: string; unit: string;
  kind: typeof KINDS[number]; notes: string[]; items: ExamItem[];
}

// ---------------------------------------------------------------- 입력 읽기

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null && !Array.isArray(value);
const fail = (message: string): never => { throw new HwpxInputError(message); };
const empty = (value: unknown): boolean => value === undefined || value === null || value === '';

function text(value: unknown, where: string, required = false): string {
  if (empty(value)) return required ? fail(`${where}이(가) 필요함`) : '';
  if (typeof value !== 'string' && (typeof value !== 'number' || !Number.isFinite(value))) return fail(`${where}: 글자여야 함`);
  const out = String(value).replace(STRAY, '');
  if ([...out].length > EXAM_LIMITS.chars) fail(`${where}: 글이 너무 김 (${EXAM_LIMITS.chars}자까지)`);
  return out;
}

function texts(value: unknown, where: string, limit: number): string[] {
  if (value === undefined || value === null) return [];
  const list = typeof value === 'string' ? [value] : value;
  if (!Array.isArray(list)) return fail(`${where}: 글 목록이어야 함`);
  if (list.length > limit) fail(`${where}: ${limit}개까지 받음`);
  return list.map((item, index) => text(item, `${where} ${index + 1}번째`));
}

function points(value: unknown, where: string): number {
  if (typeof value !== 'number' || !Number.isFinite(value) || !(value >= 0.1 && value <= 100)) return fail(`${where}: points는 0.1 이상 100 이하인 수여야 함`);
  if (Math.abs(value * 10 - Math.round(value * 10)) > 1e-9) fail(`${where}: points는 소수 첫째 자리까지 (예: 3.5)`);
  return value;
}

function readItem(raw: unknown, index: number): ExamItem {
  const where = `${index}번째 문항`;
  if (!isRecord(raw)) return fail(`${where}: {stem, points, …} 꼴이어야 함`);
  const choices = texts(raw.choices, `${where} choices`, EXAM_LIMITS.choices);
  if (choices.length === 1) fail(`${where}: choices는 2~${EXAM_LIMITS.choices}개 (서답형이면 choices를 빼세요)`);
  if (choices.some((choice) => !pyStrip(choice))) fail(`${where}: 빈 선지가 있음`);
  const layout = (empty(raw.layout) ? 'auto' : raw.layout) as Layout;
  if (!LAYOUTS.includes(layout)) fail(`${where}: layout은 ${LAYOUTS.join(', ')} 가운데 하나`);
  const lines = raw.lines ?? DEFAULT_LINES;
  if (typeof lines !== 'number' || !Number.isInteger(lines) || lines < 1 || lines > EXAM_LIMITS.lines) fail(`${where}: lines는 1~${EXAM_LIMITS.lines} 정수`);
  let answer = raw.answer;
  if (choices.length && typeof answer === 'number' && Number.isInteger(answer)) {
    if (answer < 1 || answer > choices.length) fail(`${where}: answer는 1~${choices.length} (선지 번호)`);
    answer = CIRCLED[answer - 1];
  }
  return {
    stem: text(raw.stem, `${where} stem`, true),
    points: points(raw.points, where),
    box: texts(raw.box, `${where} box`, EXAM_LIMITS.box),
    boxLabel: text(raw.box_label, `${where} box_label`),
    bogi: texts(raw.bogi, `${where} bogi`, EXAM_LIMITS.box),
    choices,
    layout,
    lines: lines as number,
    answer: text(answer, `${where} answer`),
    explanation: text(raw.explanation, `${where} explanation`),
  };
}

/** 받은 값을 검사한다 (make_exam_plain.read_exam). 잘못되면 교사에게 보여 줄 수 있는 HwpxInputError. */
export function readExam(raw: unknown): Exam {
  if (!isRecord(raw)) return fail('평가 문항은 {title, subject, items} 꼴이어야 함');
  const kind = (empty(raw.kind) ? 'regular' : raw.kind) as Exam['kind'];
  if (!KINDS.includes(kind)) fail('kind는 regular(정기시험) 또는 quiz(형성평가·단원평가)');
  if (!Array.isArray(raw.items) || raw.items.length === 0) fail('items에 문항이 하나 이상 있어야 함');
  const rawItems = raw.items as unknown[];
  if (rawItems.length > EXAM_LIMITS.items) fail(`문항은 ${EXAM_LIMITS.items}개까지`);
  const exam: Exam = {
    title: text(raw.title, 'title', true),
    subject: text(raw.subject, 'subject', true),
    grade: text(raw.grade, 'grade') || '○학년',
    period: text(raw.period, 'period') || '제○교시',
    unit: text(raw.unit, 'unit'),
    kind,
    notes: texts(raw.notes, 'notes', EXAM_LIMITS.notes),
    items: rawItems.map((item, index) => readItem(item, index + 1)),
  };
  checkTotals(exam);
  return exam;
}

/** 파이썬 str.strip() 과 같은 공백 (STRAY 를 지운 뒤라 \s 와 같다). */
const pyStrip = (value: string): string => value.replace(/^\s+|\s+$/g, '');

function allTexts(exam: Exam): string[] {
  const head = [exam.title, exam.subject, exam.grade, exam.period, exam.unit, ...exam.notes];
  return head.concat(exam.items.flatMap((item) => [item.stem, item.explanation, item.answer, item.boxLabel, ...item.box, ...item.bogi, ...item.choices]));
}

/** 무료 요금제 CPU 10ms 안에 들게 둔 합계 한도. '{{'·'**' 는 하나마다 줄 끝까지 짝을 찾으므로 글 길이와 따로 수를 막는다. */
function checkTotals(exam: Exam): void {
  const texts = allTexts(exam);
  const count = (pattern: RegExp): number => texts.reduce((sum, value) => sum + (value.match(pattern)?.length ?? 0), 0);
  if (texts.reduce((sum, value) => sum + [...value].length, 0) > EXAM_LIMITS.totalChars) fail(`문항 글이 모두 합쳐 너무 김 (${EXAM_LIMITS.totalChars}자까지)`);
  if (count(EQUATION_MARK) > EXAM_LIMITS.equationMarks) fail(`'{{' 가 너무 많음 (수식 ${EXAM_LIMITS.equationMarks}개까지)`);
  if (count(BOLD_MARK) > EXAM_LIMITS.boldMarks) fail(`'**' 가 너무 많음 (굵게 ${EXAM_LIMITS.boldMarks / 2}곳까지)`);
}

// ---------------------------------------------------------------- 블록 만들기

const total = (items: readonly ExamItem[]): number => Math.round(items.reduce((sum, item) => sum + item.points, 0) * 10) / 10;
const fmt = (value: number): string => String(value);
const center = (value: string, extra: Partial<CellSpec> = {}): CellSpec => ({ text: value, align: 'center', ...extra });
const label = (value: string): CellSpec => ({ text: value, shade: true, bold: true, align: 'center' });

function split(exam: Exam): [ExamItem[], ExamItem[]] {
  return [exam.items.filter((item) => item.choices.length), exam.items.filter((item) => !item.choices.length)];
}

function summary(choice: ExamItem[], written: ExamItem[]): string {
  const parts = [...(choice.length ? [`선택형 ${choice.length}문항`] : []), ...(written.length ? [`서답형 ${written.length}문항`] : [])];
  return `${parts.join(' · ')} (총 ${fmt(total([...choice, ...written]))}점)`;
}

function head(exam: Exam, choice: ExamItem[], written: ExamItem[]): SheetBlock[] {
  const all = [...choice, ...written];
  const regular = exam.kind === 'regular';
  const left = exam.unit ? `${exam.subject} · ${exam.unit}` : exam.subject;
  const first: SheetBlock = regular
    ? { type: 'table', widths: [2, 5, 2], rows: [
      [center(exam.period), center(exam.title), center(exam.grade)],
      [center(exam.subject, { colspan: 3, bold: true })],
      [center(summary(choice, written), { colspan: 3 })]] }
    : { type: 'table', widths: [3, 4, 2], rows: [[center(left), center(exam.title, { bold: true }), center(`${all.length}문항 / ${fmt(total(all))}점`)]] };
  const names = regular ? ['학년', '반', '번호', '성명', '감독 확인'] : ['학년', '반', '번호', '성명'];
  const widths = regular ? [1.2, 1, 1, 1, 1.2, 1, 1.2, 2.4, 1.8, 1.4] : [1.2, 1, 1, 1, 1.2, 1, 1.2, 3];
  const identity: SheetBlock = { type: 'table', widths, rows: [names.flatMap((name): Cell[] => [label(name), ''])] };
  const notes = exam.notes.length ? exam.notes : regular ? REGULAR_NOTES.filter((note) => written.length || !note.includes('서답형')) : [];
  const box: SheetBlock[] = notes.length ? [{ type: 'table', rows: [[notes.map((note) => `• ${note}`).join('\n')]] }] : [];
  return [first, identity, ...box];
}

function choiceBlocks(item: ExamItem, number: number): SheetBlock[] {
  const blocks: SheetBlock[] = [{ type: 'stem', number, text: item.stem, points: item.points }];
  if (item.box.length) blocks.push({ type: 'box', label: item.boxLabel, paragraphs: item.box });
  if (item.bogi.length) blocks.push({ type: 'box', label: '<보 기>', paragraphs: item.bogi });
  blocks.push({ type: 'choices', items: item.choices, layout: item.layout });
  return blocks;
}

/** 문제지 (make_exam_plain.exam_spec): 머리 블록은 1단, 문항부터 2단. 정답은 넣지 않는다. */
export function examSheet(exam: Exam): SheetSpec {
  const [choice, written] = split(exam);
  const top = head(exam, choice, written);
  const blocks = choice.flatMap((item, index) => choiceBlocks(item, index + 1));
  if (written.length) {
    blocks.push({ type: 'heading', text: '서답형', level: 2 });
    written.forEach((item, index) => {
      blocks.push({ type: 'stem', text: `**[서답형 ${index + 1}]** ${item.stem}`, points: item.points }, { type: 'answer_box', lines: item.lines });
    });
  }
  return { columns: 2, headerBlocks: top.length, blocks: [...top, ...blocks] };
}

function answerTable(choice: ExamItem[]): SheetBlock {
  const bundles = Math.min(MAX_BUNDLES, Math.ceil(choice.length / BUNDLE_ITEMS));
  const per = Math.ceil(choice.length / bundles);
  const rows: Cell[][] = [];
  for (let row = 0; row < per; row += 1) {
    const cells: Cell[] = [];
    for (let bundle = 0; bundle < bundles; bundle += 1) {
      const index = bundle * per + row;
      const item = choice[index];
      cells.push(...(item ? [center(String(index + 1)), center(fmt(item.points)), center(item.answer)] : ['', '', '']));
    }
    rows.push(cells);
  }
  return { type: 'table', header: Array.from({ length: bundles }, () => ['문항', '배점', '정답']).flat(), rows };
}

function explanations(choice: ExamItem[], written: ExamItem[]): SheetBlock[] {
  const labelled: [string, ExamItem][] = [
    ...choice.map((item, i): [string, ExamItem] => [`${i + 1}.`, item]),
    ...written.map((item, i): [string, ExamItem] => [`서답형 ${i + 1}.`, item]),
  ];
  const blocks: SheetBlock[] = labelled.filter(([, item]) => item.explanation).map(([name, item]) => ({
    type: 'paragraph',
    text: `**${name}** ${item.answer && item.choices.length ? `정답 ${item.answer}. ` : ''}${item.explanation}`,
  }));
  return blocks.length ? [{ type: 'heading', text: '문항별 해설', level: 2 }, ...blocks] : [];
}

/** 정답·해설 (make_exam_plain.answers_spec, 1단): 점수표 → 선택형 정답표 → 서답형 모범 답안 → 문항별 해설. */
export function answersSheet(exam: Exam): SheetSpec {
  const [choice, written] = split(exam);
  const names = [...(choice.length ? ['선택형'] : []), ...(written.length ? ['서답형'] : []), '합계'];
  const totals = [...(choice.length ? [total(choice)] : []), ...(written.length ? [total(written)] : []), total([...choice, ...written])];
  const blocks: SheetBlock[] = [
    { type: 'paragraph', text: `${exam.subject} · ${exam.title}`, align: 'center' },
    { type: 'table', header: names, rows: [totals.map((value) => center(`${fmt(value)}점`))] },
  ];
  if (choice.length) blocks.push({ type: 'heading', text: '선택형 정답', level: 2 }, answerTable(choice));
  if (written.length) {
    blocks.push({ type: 'heading', text: '서답형 모범 답안', level: 2 }, {
      type: 'table', header: ['문항', '모범 답안', '배점'], widths: [1.4, 6, 1],
      rows: written.map((item, i) => [center(`서답형 ${i + 1}`), item.answer, center(fmt(item.points))]),
    });
  }
  return { title: '정답 및 해설', columns: 1, headerBlocks: 0, blocks: [...blocks, ...explanations(choice, written)] };
}

// ---------------------------------------------------------------- 정답 번호와 해설 견주기

const MARKS = /\*\*|(?<!_)__(?!_)|\{\{|\}\}|\s/gu;
const MIN_CHOICE_CHARS = 2;   // 한 글자 선지(가, ㄱ, 3)는 해설 어디에나 있어 견주지 않는다

/** 해설에 글이 그대로 나온 선지 번호(0부터). 긴 선지부터 찾아 지워, 다른 선지에 든 짧은 선지를 잘못 세지 않는다. */
function mentioned(choices: readonly string[], explanation: string): number[] {
  const plain = choices.map((choice, index) => ({ index, choice: choice.replace(MARKS, '') })).sort((a, b) => [...b.choice].length - [...a.choice].length);
  const found: number[] = [];
  let rest = explanation.replace(MARKS, '');
  for (const { index, choice } of plain) {
    if ([...choice].length < MIN_CHOICE_CHARS) continue;
    const pattern = new RegExp(`(?<![A-Za-z0-9.])${choice.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')}(?![A-Za-z0-9]|\\.[0-9])`, 'gu');
    const next = rest.replace(pattern, '\n');
    if (next !== rest) found.push(index);
    rest = next;
  }
  return found;
}

/** 해설에 정답 선지의 글은 없고 다른 선지 하나의 글만 있으면 알린다 (make_exam_plain.answer_warnings). 막지는 않는다. */
export function answerWarnings(exam: Exam): string[] {
  return split(exam)[0].flatMap((item, index) => {
    const answer = CIRCLED.indexOf(item.answer);
    const found = answer >= 0 ? mentioned(item.choices, item.explanation) : [];
    if (found.length !== 1 || found[0] === answer) return [];
    return [`${index + 1}번: 정답은 ${CIRCLED[answer]}인데 해설에는 ${CIRCLED[found[0]!]}의 글만 나옵니다. 정답 번호(1부터)와 해설이 맞는지 확인하세요`];
  });
}

/** 문서 정보 제목 (make_exam_plain 의 doc_title → make_hwpx._doc_title). */
export function examDocTitle(exam: Exam, answers: boolean): string {
  return clean(plainText(`${exam.subject} ${exam.title}${answers ? ' 정답 및 해설' : ''}`));
}

/** 본문을 만든다. 배점 표기가 어긋나는 등 본문을 만들며 알게 되는 입력 오류도 HwpxInputError 로 바꾼다. */
export function examSection(exam: Exam, answers: boolean): { section: string; preview: string } {
  try {
    return buildSheetSection(answers ? answersSheet(exam) : examSheet(exam));
  } catch (error) {
    if (error instanceof SheetError) throw new HwpxInputError(error.message);
    throw error;
  }
}

/** 검사하고 본문까지 미리 만든 뒤 묶기만 남긴다 (한도 문을 지나기 전에 입력 오류를 모두 찾으려고). */
export function prepareExam(raw: unknown, answers: boolean): { exam: Exam; build(moment: Date): Promise<Uint8Array> } {
  const exam = readExam(raw);
  const { section, preview } = examSection(exam, answers);
  return { exam, build: (moment) => packageHwpx(section, preview, examDocTitle(exam, answers), moment) };
}
