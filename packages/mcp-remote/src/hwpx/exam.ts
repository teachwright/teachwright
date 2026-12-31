/**
 * 평가 문항 → 일반 2단 시험지(문제지)와 정답·해설 한글 파일. shared/scripts/make_exam_plain.py 를 그대로 옮겼다.
 *
 * 입력을 검사하고(read_exam), 문제지(exam_spec)나 정답·해설(answers_spec) 블록으로 바꾼 뒤 sheet.ts 가 본문을 만든다.
 * 학교 원안지 양식(fill_exam.py)은 무료 요금제 CPU 한도(10ms)에 들지 않아 플러그인(스킬)에서만 쓴다.
 */
import { HwpxInputError, clean, packageHwpx } from './build.js';
import { CIRCLED, MARKS, bare, findChoice, listedChoice, namesAll, readNumbers } from './choice-text.js';
import { SheetError, buildSheetSection, plainText, type Cell, type CellSpec, type Layout, type SheetBlock, type SheetSpec } from './sheet.js';

export const EXAM_LIMITS = {
  items: 25, choices: 5, box: 10, notes: 6, lines: 15, chars: 1000, totalChars: 12_000, equationMarks: 150, boldMarks: 100,
} as const;   // 한도 끝 입력도 무료 요금제 CPU 10ms 안에 (실측)
// 파이썬과 JS 가 공백으로 보는 범위가 다른 글자(BOM·NEL·제어 문자)는 읽을 때 지운다 (두 쪽 본문을 같게)
const STRAY = /[\x00-\x08\x0e-\x1f\x7f\x85\ufeff]/g;
const EQUATION_MARK = /\{(?=\{)/g;
const BOLD_MARK = /\*(?=\*)/g;
const KINDS = ['regular', 'quiz'] as const;
const LAYOUTS: readonly Layout[] = ['auto', '1x5', '2x3', '5x1'];
const DEFAULT_LINES = 4;
const BUNDLE_ITEMS = 5;
const MAX_BUNDLES = 4;
const REGULAR_NOTES = ['선택형은 답안지에 컴퓨터용 사인펜으로 표기하시오.', '서답형은 답안지의 정해진 칸에 검은색 볼펜으로 쓰시오.', '문항마다 배점이 표시되어 있습니다.'];

interface ExamItem {
  stem: string; points: number; box: string[]; boxLabel: string; bogi: string[];
  choices: string[]; layout: Layout; lines: number; answer: string; explanation: string;
  /** 정답 선지의 글을 받았는지 */
  stated: boolean;
  /** 정답 번호와 글이 다를 때 고칠 말 */
  problem: string;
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

// ---------------------------------------------------------------- 정답 번호와 정답 선지의 글 (문제 35: 선지 번호 자리에 문항 번호를 적음)

const ECHO_CHARS = 40;
const SEVERAL_GUIDE = '정답이 둘 이상이면 "②, ④"처럼 번호만 적습니다';

const short = (value: string): string => {
  const letters = [...value];
  return letters.length <= ECHO_CHARS ? value : `${letters.slice(0, ECHO_CHARS).join('')}…`;
};

/** answer 가 가리키는 선지 번호들과, 선지의 글까지 적었는지. */
function pointed(choices: readonly string[], answer: unknown, where: string): { numbers: number[]; stated: boolean } {
  if (Array.isArray(answer)) return fail(`${where}: answer는 선지 번호 하나여야 함. ${SEVERAL_GUIDE}`);
  const written = pyStrip(text(answer, `${where} answer`));
  if (!written) return { numbers: [], stated: false };
  const { numbers: same, head } = findChoice(choices, written);
  const numbers = readNumbers(written);
  const listed = numbers.length > 1 ? listedChoice(choices, written) : 0;
  if (listed) return { numbers: [listed], stated: true };       // 선지의 글이 "2, 3"처럼 수를 늘어놓은 것
  if (numbers.length && numbers.every((number) => number >= 1 && number <= choices.length)) {
    return { numbers, stated: numbers.length > 1 || (same.length === 1 && same[0] === numbers[0]) };
  }
  // 범위 밖의 수를 선지의 글로 읽으면 문항 번호가 지나간다
  if (Number.isInteger(answer) || (numbers.length && !same.length)) fail(`${where}: answer는 1~${choices.length} (선지 번호). 문항 번호가 아닙니다. ${SEVERAL_GUIDE}`);
  if (!same.length) fail(`${where}: answer "${short(written)}"와 같은 선지가 없음. 선지 번호(첫 선지가 1)나 정답 선지의 글을 그대로 적어 주세요. ${SEVERAL_GUIDE}`);
  if (head && !same.includes(head)) fail(`${where}: answer "${short(written)}"의 글은 ${same[0]}번 선지임. 문항을 다시 풀어 번호와 글을 맞춰 주세요`);
  return { numbers: same.slice(0, 1), stated: true };
}

type Answer = Pick<ExamItem, 'answer' | 'stated' | 'problem'>;

function choiceAnswer(choices: readonly string[], raw: Record<string, unknown>, where: string): Answer {
  const given = pyStrip(text(raw.answer_text, `${where} answer_text`));
  const { numbers, stated } = pointed(choices, raw.answer, where);
  if (numbers.length > 1) {
    const shown = numbers.map((one) => CIRCLED[one - 1]).join(', ');
    if (!given || namesAll(choices, numbers, given)) return { answer: shown, stated: true, problem: '' };
    return { answer: '', stated: false, problem: `${where}: answer는 ${shown}인데 answer_text는 "${short(given)}"임. 문항을 다시 풀어 맞는 쪽으로 고치고, `
      + '정답이 둘 이상이면 answer_text에 그 선지들의 글을 쉼표로 이어 모두 적어 주세요' };
  }
  const number = numbers[0] ?? 0;
  if (!given) return { answer: number ? CIRCLED[number - 1]! : '', stated, problem: '' };
  const { numbers: same, head } = findChoice(choices, given);
  const wrong = (problem: string): Answer => ({ answer: '', stated: false, problem: `${where}: ${problem}` });
  const mine = number ? ` (answer ${number}번 선지는 "${short(choices[number - 1]!)}")` : '';
  if (!same.length) return wrong(`answer_text "${short(given)}"와 같은 선지가 없음${mine}. 정답 선지의 글을 choices에 적은 그대로 적어 주세요`);
  if (head && !same.includes(head)) return wrong(`answer_text "${short(given)}"의 글은 ${same[0]}번 선지임. 문항을 다시 풀어 번호와 글을 맞춰 주세요`);
  if (number && !same.includes(number)) {
    return wrong(`answer는 ${number}번(${short(choices[number - 1]!)})인데 answer_text는 ${same[0]}번 선지의 글임. 문항을 다시 풀어 맞는 쪽으로 고쳐 주세요. `
      + 'answer는 문항 번호가 아니라 선지 번호(첫 선지가 1)입니다. 해설도 그 답과 맞는지 보세요');
  }
  return { answer: CIRCLED[(number || same[0]!) - 1]!, stated: true, problem: '' };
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
  const answer = choices.length ? choiceAnswer(choices, raw, where) : { answer: text(raw.answer, `${where} answer`), stated: true, problem: '' };
  return {
    stem: text(raw.stem, `${where} stem`, true),
    points: points(raw.points, where),
    box: texts(raw.box, `${where} box`, EXAM_LIMITS.box),
    boxLabel: text(raw.box_label, `${where} box_label`),
    bogi: texts(raw.bogi, `${where} bogi`, EXAM_LIMITS.box),
    choices,
    layout,
    lines: lines as number,
    ...answer,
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
  const problems = exam.items.map((item) => item.problem).filter(Boolean);
  if (problems.length) fail(problems.join('\n'));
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
  if (choice.length && written.length) {
    return `선택형 ${choice.length}문항(${fmt(total(choice))}점) · 서답형 ${written.length}문항(${fmt(total(written))}점) · 총점 ${fmt(total([...choice, ...written]))}점`;
  }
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

/** 서답형이 있으면 늘 붙이는 선생님 확인 안내 (written_notice.py 와 같은 문장). 서답형이 없으면 빈 글. */
export function writtenNotice(exam: Exam): string {
  const numbers = split(exam)[1].map((_, index) => index + 1);
  return numbers.length ? `서답형 ${numbers.join(', ')}번은 자료에 답이 드러나지 않는지 선생님이 확인해 주세요.` : '';
}

/** 정답·해설 (make_exam_plain.answers_spec, 1단): 서답형 확인 안내 → 점수표 → 선택형 정답표 → 서답형 모범 답안 → 문항별 해설. */
export function answersSheet(exam: Exam): SheetSpec {
  const [choice, written] = split(exam);
  const names = [...(choice.length ? ['선택형'] : []), ...(written.length ? ['서답형'] : []), '합계'];
  const totals = [...(choice.length ? [total(choice)] : []), ...(written.length ? [total(written)] : []), total([...choice, ...written])];
  const blocks: SheetBlock[] = [
    { type: 'paragraph', text: `${exam.subject} · ${exam.title}`, align: 'center' },
    ...(written.length ? [{ type: 'paragraph', text: writtenNotice(exam) } as const] : []),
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

const MIN_CHOICE_CHARS = 2;   // 한 글자 선지(가, ㄱ, 3)는 해설 어디에나 있어 견주지 않는다

/** 해설에 글이 그대로 나온 선지 번호(0부터). 긴 선지부터 찾아 지워, 다른 선지에 든 짧은 선지를 잘못 세지 않는다. */
function mentioned(choices: readonly string[], explanation: string): number[] {
  const plain = choices.map((choice, index) => ({ index, choice: choice.replace(MARKS, '') })).sort((a, b) => [...b.choice].length - [...a.choice].length);
  const found: number[] = [];
  let rest = explanation.replace(MARKS, '');
  for (const { index, choice } of plain) {
    if ([...choice].length < MIN_CHOICE_CHARS) continue;
    const pattern = new RegExp(`(?<![A-Za-z0-9])(?<![0-9]\\.)${choice.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')}(?![A-Za-z0-9]|\\.[0-9])`, 'gu');
    const next = rest.replace(pattern, '\n');
    if (next !== rest) found.push(index);
    rest = next;
  }
  return found;
}

const NEGATIVE_STEM = /않은|않는|아닌|틀린|없는|잘못/u;
const DENIES = /아니|아닌|않|없|무관|틀리|틀린|잘못/u;

/** "해당하지 않는 것"을 묻는데 해설이 정답까지 넣어 하나만 빼고 다 말하면, 빠진 선지(0부터)가 정답일 수 있다. 없으면 -1. */
function leftOut(item: ExamItem, answer: number, found: readonly number[]): number {
  const left = item.choices.map((_, index) => index).filter((index) => !found.includes(index));
  if (item.choices.length < 3 || left.length !== 1 || left[0] === answer || !NEGATIVE_STEM.test(item.stem)) return -1;
  const denied = item.explanation.split(/[.!?\n]/u).some((line) => DENIES.test(line) && mentioned([item.choices[answer]!], line).length > 0);
  return denied || [...bare(item.choices[left[0]!]!)].length < MIN_CHOICE_CHARS ? -1 : left[0]!;
}

/** 해설이 다른 선지를 정답으로 보는 듯하면 알린다 (make_exam_plain.answer_warnings). 추측이라 막지는 않는다. */
export function answerWarnings(exam: Exam): string[] {
  return split(exam)[0].flatMap((item, index) => {
    const answer = CIRCLED.indexOf(item.answer);
    const found = answer >= 0 ? mentioned(item.choices, item.explanation) : [];
    if (found.length === 1 && found[0] !== answer) {
      return [`${index + 1}번: 정답은 ${CIRCLED[answer]}인데 해설에는 ${CIRCLED[found[0]!]}의 글만 나옵니다. 정답 번호(1부터)와 해설이 맞는지 확인하세요`];
    }
    const left = found.length ? leftOut(item, answer, found) : -1;
    if (left < 0) return [];
    return [`${index + 1}번: 정답은 ${CIRCLED[answer]}인데 해설은 ${CIRCLED[left]}만 빼고 나머지 선지를 모두 말합니다. "않는 것"을 묻는 문항이면 ${CIRCLED[left]}가 정답일 수 있으니 다시 풀어 확인하세요`];
  });
}

/** 정답·해설은 정답 선지의 글까지 받아야 만든다. 번호만으로는 문항 번호를 잘못 적어도 알 수 없다. */
export function answerTextGate(exam: Exam): void {
  const missing = split(exam)[0].flatMap((item, index) => (item.answer && !item.stated ? [`${index + 1}번`] : []));
  if (missing.length) {
    fail(`정답·해설을 만들려면 선택형마다 정답 선지의 글이 필요함 (${missing.join(', ')}). 문항을 다시 풀고 "answer_text"에 정답 선지의 글을 choices에 적은 그대로 더해 주세요. `
      + 'answer_text를 넣을 수 없으면 answer에 "④ 정답 선지의 글"처럼 기호와 글을 함께 적어도 됩니다');
  }
}

/** 선택형 정답을 선지의 글과 함께 되돌린다 (AI와 교사가 번호만 보고 지나치지 않게). */
export function answerLines(exam: Exam): string[] {
  return split(exam)[0].flatMap((item, index) => {
    if (!item.answer) return [];
    const choice = item.choices[CIRCLED.indexOf(item.answer)];
    return [`${index + 1}번 ${item.answer}${choice === undefined ? '' : ` ${short(choice)}`}`];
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
  if (answers) answerTextGate(exam);
  const { section, preview } = examSection(exam, answers);
  return { exam, build: (moment) => packageHwpx(section, preview, examDocTitle(exam, answers), moment) };
}
