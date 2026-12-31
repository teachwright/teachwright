/**
 * 받은 값에 쓰이지 않고 버려질 칸이 있는지 본다. 있으면 파일을 만들지 않고, 어느 값을 어디에 넣을지 알려 준다.
 *
 * 앱은 도구 입력 형식의 additionalProperties: false 를 지키지 않기도 하고, 서버의 읽는 코드는 아는 칸만 꺼내 쓴다.
 * 그래서 Codex 가 tasks 바깥에 보낸 성취기준이 말없이 사라지고 "[확인 필요]"로 나왔다 (재시험, 2026-12-23).
 * 아는 이름은 도구 입력 형식(documents.ts)에서 그대로 읽어, 칸을 더할 때 두 곳을 고치지 않아도 된다.
 */
import { HWPX_LIMITS, HwpxInputError } from './build.js';
import { EXAM_LIMITS } from './exam.js';
import { LESSON_LIMITS } from './lesson.js';
import { RUBRIC_LIMITS } from './rubric.js';

type Fields = Record<string, unknown>;
/** 도구 입력 형식에서 여기서 보는 부분. */
interface Schema { properties?: Record<string, Schema>; required?: readonly string[]; items?: Schema; maxItems?: number }
/** 이름만 보고는 알 수 없는 자리의 안내. 열쇠는 "blocks.title" 처럼 목록 번호를 뺀 자리. */
export type Hints = Record<string, string>;

const MAX_PROBLEMS = 8;
const MAX_NAME = 40;
const MAX_PLACES = 3;
/** 이보다 깊거나 긴 값은 다 보지 않고 값이 있는 것으로 친다 (무료 요금제의 CPU 시간을 지킨다). */
const MAX_EMPTY_DEPTH = 6;
const MAX_EMPTY_ITEMS = 100;

const isFields = (value: unknown): value is Fields => typeof value === 'object' && value !== null && !Array.isArray(value);
/** 목록의 앞쪽 max 개. 넘는 것은 문서마다 있는 개수 검사가 막는다. */
const listOf = (value: unknown, max: number): unknown[] => (Array.isArray(value) ? value.slice(0, max) : []);
const trimmed = (value: unknown): string => (typeof value === 'string' || typeof value === 'number' ? String(value).trim() : '');

/** 버려져도 잃을 것이 없는 값 (앱은 쓰지 않는 칸을 null·""·[] 로 채워 보내기도 한다). 0 과 false 는 값이다. */
export function isEmpty(value: unknown, depth = 0): boolean {
  if (value === undefined || value === null) return true;
  if (typeof value === 'string') return !value.trim();
  if (typeof value !== 'object' || depth >= MAX_EMPTY_DEPTH) return false;
  const inner = Array.isArray(value) ? value : Object.values(value);
  return inner.length <= MAX_EMPTY_ITEMS && inner.every((item) => isEmpty(item, depth + 1));
}

/** 앱이 쓰지 않는 칸을 채워 보낼 때의 값. 표의 빈 칸 [["", ""]] 처럼 속에 자리가 있는 것은 아니다. */
export const isBlank = (value: unknown): boolean => value === undefined || value === null
  || (typeof value === 'string' && !value.trim()) || (Array.isArray(value) && value.length === 0);

/** 비어 있는 선택 칸을 뺀 새 값. 빼지 않으면 align: "" 이나 scale: [] 하나 때문에 파일이 안 만들어진다. keepEmptyList: [] 가 "없음"을 뜻하는 칸. */
export function withoutBlanks(value: unknown, schema: object, keepEmptyList: readonly string[] = []): unknown {
  const { properties, required = [] } = schema as Schema;
  if (!properties || !isFields(value)) return value;
  const kept = Object.entries(value).filter(([name, inner]) => {
    if (!Object.hasOwn(properties, name) || required.includes(name) || !isBlank(inner)) return true;
    return Array.isArray(inner) && keepEmptyList.includes(name);
  });
  return Object.fromEntries(kept.map(([name, inner]) => {
    const child = Object.hasOwn(properties, name) ? properties[name] : undefined;
    const { items, maxItems = MAX_EMPTY_ITEMS } = child ?? {};
    if (child?.properties) return [name, withoutBlanks(inner, child, keepEmptyList)];
    // 개수 한도를 넘은 목록은 뒤의 개수 검사가 막으므로 그대로 넘긴다
    if (!items?.properties || !Array.isArray(inner) || inner.length > maxItems) return [name, inner];
    return [name, inner.map((item) => withoutBlanks(item, items, keepEmptyList))];
  }));
}

/** 값이 든 칸 이름만. */
const filled = (fields: Fields, names: readonly string[]): string[] => names.filter((name) => Object.hasOwn(fields, name) && !isEmpty(fields[name]));
const shortName = (name: string): string => (name.length > MAX_NAME ? `${name.slice(0, MAX_NAME)}…` : name);
/** "stages 1번째 > steps 2번째의 " (맨 바깥이면 빈 글). */
const at = (path: readonly string[]): string => (path.length ? `${path.join(' > ')}의 ` : '');

/** 입력 형식 안에서 이 이름을 쓰는 자리들 ("tasks 안의 standards"). */
function placesOf(schema: Schema, name: string, path: readonly string[] = []): string[] {
  const properties = schema.properties ?? {};
  const here = Object.hasOwn(properties, name) ? [`${path.length ? path.map((step) => `${step} 안의`).join(' ') : '맨 바깥의'} ${name}`] : [];
  return here.concat(Object.entries(properties).flatMap(([key, child]) => placesOf(child.items ?? child, name, [...path, key])));
}

function advice(root: Schema, known: readonly string[], place: string, name: string, hints: Hints): string {
  const hint = Object.hasOwn(hints, place) ? hints[place] : undefined;
  if (hint) return hint;
  const places = placesOf(root, name).slice(0, MAX_PLACES);
  if (places.length) return `이 자리에서는 쓰지 않습니다. 같은 이름의 칸은 ${places.join(' 또는 ')}에 있습니다`;
  return `모르는 이름입니다. 이 자리에서 쓰는 칸: ${known.join(', ')}`;
}

/** 하나씩 내보낸다. 부르는 쪽이 몇 개만 받고 멈추면 나머지는 보지 않는다. */
function* unknownFields(value: unknown, schema: Schema, root: Schema, hints: Hints, path: readonly string[] = [], place = ''): Generator<string> {
  const { properties } = schema;
  if (!properties || !isFields(value)) return;
  const known = Object.keys(properties);
  for (const name of Object.keys(value)) {
    if (Object.hasOwn(properties, name) || isEmpty(value[name])) continue;
    yield `${at(path)}${shortName(name)}: ${advice(root, known, `${place}${name}`, name, hints)}`;
  }
  for (const [key, child] of Object.entries(properties)) {
    if (!Object.hasOwn(value, key)) continue;
    const { items } = child;
    if (!items) yield* unknownFields(value[key], child, root, hints, [...path, key], `${place}${key}.`);
    else if (items.properties) {
      const list = value[key];
      const count = Array.isArray(list) ? Math.min(list.length, child.maxItems ?? MAX_EMPTY_ITEMS) : 0;
      for (let i = 0; i < count; i += 1) yield* unknownFields((list as unknown[])[i], items, root, hints, [...path, `${key} ${i + 1}번째`], `${place}${key}.`);
    }
  }
}

/** 버려질 칸이 있으면 HwpxInputError. more 는 문서마다 따로 찾은 것 (이름은 맞지만 그 종류에서 쓰지 않는 칸). */
export function rejectLostFields(input: unknown, schema: object, hints: Hints = {}, more: readonly string[] = []): void {
  const problems: string[] = [];
  for (const line of unknownFields(input, schema as Schema, schema as Schema, hints)) {
    if (problems.push(line) > MAX_PROBLEMS) break;
  }
  problems.push(...more.slice(0, MAX_PROBLEMS + 1));
  if (!problems.length) return;
  throw new HwpxInputError([
    '넣은 값 가운데 파일에 들어가지 못하고 버려질 것이 있어 파일을 만들지 않았습니다. 아래를 고쳐 이 도구를 다시 부르세요. 값은 뜻이 같은 자리로 옮기고(그 자리에 이미 값이 있으면 덮어쓰지 말고), 맞는 자리가 없으면 뺀 뒤 무엇을 뺐는지 교사에게 알리세요.',
    ...problems.slice(0, MAX_PROBLEMS).map((line) => `- ${line}`),
    ...(problems.length > MAX_PROBLEMS ? ['- 같은 문제가 더 있습니다'] : []),
  ].join('\n'));
}

export const WORKSHEET_HINTS: Hints = {
  'blocks.title': '모르는 이름입니다. 제목 글은 heading 블록의 text에 넣으세요 (표 제목이면 표 앞에 heading이나 paragraph 블록을 하나 더 두세요)',
  'blocks.content': '모르는 이름입니다. 글은 text에, 목록은 items에, 표는 rows에 넣으세요',
};
export const RUBRIC_HINTS: Hints = {
  title: '문서 전체 제목을 넣을 자리는 없습니다. 과제 제목이면 tasks 안의 title에 있는지 보고, 있으면 이 칸은 빼세요',
  'tasks.areas.title': '모르는 이름입니다. 평가 영역 이름은 name에 넣으세요',
  'tasks.areas.elements.title': '모르는 이름입니다. 평가 요소 이름은 name에 넣으세요',
};
export const LESSON_HINTS: Hints = {
  unit: '모르는 이름입니다. 단원은 topic에 넣으세요',
  standards: 'rows에 {"label": "성취기준", "text": "[코드] 문장"}으로 넣으세요',
  teacher: '교사 이름은 선생님이 말한 때만 instructor(수업자)에 넣으세요. 교사 준비물이면 prep 안의 teacher에, 교사 활동이면 steps 안의 teacher에 넣으세요',
};
export const EXAM_HINTS: Hints = {
  points: '총점은 문항 배점을 더해 저절로 나옵니다. 이 칸은 빼세요',
  'items.number': '문항 번호는 저절로 붙습니다. 이 칸은 빼세요',
  'items.type': '선택형과 서답형은 choices가 있는지로 가립니다. 이 칸은 빼세요',
};

// ---------------------------------------------------------------- 이름은 맞지만 그 종류에서는 쓰지 않는 칸

/** lost: 내용을 잃어 막을 것. ignored: 파일은 온전해 만들되 알릴 것. */
export interface Misplaced { lost: string[]; ignored: string[] }

/** 학습지 블록 칸을 쓰는 블록 종류 (build.ts 의 checkBlock 이 읽는 것과 같다). */
const BLOCK_USERS: Record<string, readonly string[]> = {
  text: ['heading', 'paragraph'], items: ['bullets', 'numbered'], header: ['table'], rows: ['table'],
  level: ['heading'], align: ['paragraph'], start: ['numbered'], widths: ['table'], lines: ['answer_box'],
};
/** 글이 들어 있어 버려지면 내용을 잃는 칸. 나머지는 모양만 정한다. */
const BLOCK_CONTENT = ['text', 'items', 'header', 'rows'];
/** 앱이 모든 칸을 채워 보낼 때 흔한 값. 버려져도 달라지는 것이 없다. */
const BLOCK_DEFAULTS: Record<string, readonly unknown[]> = { level: [1], start: [1], align: ['justify'], lines: [1, 3] };

export function worksheetMisplaced(input: unknown): Misplaced {
  const found = listOf(isFields(input) ? input.blocks : undefined, HWPX_LIMITS.blocks).flatMap((block, i) => {
    if (!isFields(block) || typeof block.type !== 'string') return [];
    const type = block.type;
    return filled(block, Object.keys(BLOCK_USERS))
      .filter((name) => !BLOCK_USERS[name]?.includes(type) && !BLOCK_DEFAULTS[name]?.includes(block[name]))
      .map((name) => ({ name, line: `blocks ${i + 1}번째(${shortName(type)})의 ${name}: ${BLOCK_USERS[name]?.join(', ')}에서만 씁니다` }));
  });
  const lines = (content: boolean): string[] => found.filter(({ name }) => BLOCK_CONTENT.includes(name) === content).map(({ line }) => line);
  return { lost: lines(true).map((line) => `${line}. 블록을 따로 나누어 넣으세요`), ignored: lines(false) };
}

/** 양식에는 평가 방법마다 네모가 하나라, 같은 방법을 다른 글로 둘 적으면 앞의 것이 지워진다. */
export function rubricMisplaced(input: unknown): string[] {
  return listOf(isFields(input) ? input.tasks : undefined, RUBRIC_LIMITS.tasks).flatMap((task, i) => {
    const methods = [...new Set(listOf(isFields(task) ? task.methods : undefined, RUBRIC_LIMITS.methods).map(trimmed).filter(Boolean))];
    const base = (method: string): string => method.replace(/\(.*\)$/, '').trim();
    const same = methods.filter((method) => methods.some((other) => other !== method && base(other) === base(method)));
    return same.length ? [`tasks ${i + 1}번째의 methods: ${same.map((method) => `"${shortName(method)}"`).join(', ')} 가운데 하나만 나옵니다. "기타(관찰, 면담)"처럼 하나로 합치세요`] : [];
  });
}

const INTEGRATED_ONLY = ['group', 'activity', 'assess'];
const DEFAULT_LEVELS = '상,중,하';

export function lessonMisplaced(input: unknown): Misplaced {
  if (!isFields(input)) return { lost: [], ignored: [] };
  const integrated = input.layout === 'integrated';
  const lost = listOf(input.stages, LESSON_LIMITS.stages).flatMap((stage, s) => listOf(isFields(stage) ? stage.steps : undefined, LESSON_LIMITS.steps).flatMap((step, i) => {
    if (!isFields(step)) return [];
    const where = `stages ${s + 1}번째 > steps ${i + 1}번째의 `;
    if (!integrated) {
      const names = filled(step, INTEGRATED_ONLY);
      return names.length ? [`${where}${names.join(', ')}: 통합형(layout "integrated")에서만 씁니다. 분리형이면 활동은 teacher·student에, 학습 형태는 맨 바깥의 style에, 평가는 evaluation에 넣으세요`] : [];
    }
    const activity = trimmed(step.activity);
    const names = activity ? filled(step, ['teacher', 'student']).filter((name) => !activity.includes(trimmed(step[name]) || '\0')) : [];
    return names.length ? [`${where}${names.join(', ')}: activity가 있으면 쓰지 않습니다. activity 하나에 합쳐 넣으세요`] : [];
  }));
  const levels = isEmpty(input.evaluation) && !isEmpty(input.evaluation_levels) && String(listOf(input.evaluation_levels, MAX_PROBLEMS).map(trimmed)) !== DEFAULT_LEVELS;
  return { lost, ignored: levels ? ['evaluation_levels: evaluation(평가 계획)이 있을 때만 나옵니다'] : [] };
}

/** 서답형은 문두와 답 칸만 그린다 (exam.ts, make_exam_plain.py). */
const CHOICE_ONLY = ['box', 'box_label', 'bogi'];
const DEFAULT_ANSWER_LINES = 4;

function examItemLost(item: Fields, where: string): string[] {
  if (!isEmpty(item.choices)) {
    return !isEmpty(item.box_label) && isEmpty(item.box) ? [`${where}box_label: box(자료 상자)가 있을 때만 씁니다. 자료 글을 box에 넣으세요`] : [];
  }
  const material = filled(item, CHOICE_ONLY);
  const answer = trimmed(item.answer_text);
  return [
    ...(material.length ? [`${where}${material.join(', ')}: 서답형(choices 없음)에는 자료 상자가 그려지지 않습니다. 자료 글을 stem 안에 줄을 바꾸어 넣으세요`] : []),
    ...(answer && answer !== trimmed(item.answer) ? [`${where}answer_text: 서답형(choices 없음)에서는 쓰지 않습니다. 모범 답안은 answer에 넣으세요`] : []),
  ];
}

function examItemIgnored(item: Fields, where: string): string[] {
  if (isEmpty(item.choices)) return isEmpty(item.layout) || item.layout === 'auto' ? [] : [`${where}layout: 선택형에서만 씁니다`];
  return isEmpty(item.lines) || item.lines === DEFAULT_ANSWER_LINES ? [] : [`${where}lines: 서답형에서만 씁니다`];
}

export function examMisplaced(input: unknown): Misplaced {
  if (!isFields(input)) return { lost: [], ignored: [] };
  const each = (check: (item: Fields, where: string) => string[]): string[] => listOf(input.items, EXAM_LIMITS.items)
    .flatMap((item, i) => (isFields(item) ? check(item, `items ${i + 1}번째의 `) : []));
  const lost = each(examItemLost);
  // 정답·해설은 문제지와 같은 값으로 한 번 더 부르게 했으므로 문제지에서만 알린다
  if (input.part === 'answers') return { lost, ignored: [] };
  // 학년·교시·단원은 머리 모양에 따라 자리가 없다. 문항은 온전하므로 막지 않고 알린다 (Codex 가 형성평가에 학년을 함께 보냈다)
  const head = input.kind === 'quiz'
    ? filled(input, ['grade', 'period']).map((name) => `${name}: 정기시험(kind "regular") 머리에만 나옵니다`)
    : filled(input, ['unit']).map((name) => `${name}: 형성평가(kind "quiz") 머리에만 나옵니다. 형성평가·단원평가면 kind를 "quiz"로 다시 만드세요`);
  return { lost, ignored: [...head, ...each(examItemIgnored)] };
}

/** 만들기는 하되 파일에 나오지 않은 칸을 알리는 글. */
export function ignoredNotes(ignored: readonly string[]): string[] {
  if (!ignored.length) return [];
  return [`파일에 나오지 않은 값이 있습니다. 교사에게 알려 주세요: ${ignored.slice(0, MAX_PROBLEMS).join(' / ')}${ignored.length > MAX_PROBLEMS ? ' / 그 밖에 더 있음' : ''}`];
}
