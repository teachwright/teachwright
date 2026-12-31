import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

import { EXAM_DOCUMENT, HWPX_DOCUMENTS, LESSON_DOCUMENT, RUBRIC_DOCUMENT, WORKSHEET_DOCUMENT, type HwpxDocument } from '../src/hwpx/documents.js';
import { documentTool, type HwpxFileStore } from '../src/hwpx/tool.js';

// 재시험(2026-12-23)에서 Codex 가 성취기준·평가 방법을 tasks 바깥에 보냈고, 서버가 말없이 버린 채 파일을 만들었다.
const fixture = (name: string): Record<string, unknown> => JSON.parse(readFileSync(new URL(`./fixtures/${name}.json`, import.meta.url), 'utf8')) as Record<string, unknown>;

const AREAS = [{ name: '탐구', elements: [{ name: '설계', levels: [['설계함', 10], ['일부 설계함', 8]] }] }];
const TASK = { title: '1. 실험 설계하기', areas: AREAS };
const STEP = { content: '동기 유발', teacher: '◉ 묻는다', student: '- 답한다', time: "45'" };
const LESSON = { title: '식물과 에너지', stages: [{ name: '도입', steps: [STEP] }] };
const CHOICE = { stem: '옳은 것은?', points: 50, choices: ['가', '나'], answer: 1, answer_text: '가' };
const WRITTEN = { stem: '까닭을 쓰시오.', points: 50, answer: '빛이 필요하다.' };
const EXAM = { title: '형성평가', subject: '과학', kind: 'quiz', items: [CHOICE, WRITTEN] };
const SHEET = { title: '학습지', blocks: [{ type: 'paragraph', text: '글' }] };
const VALID: [HwpxDocument, Record<string, unknown>][] = [[WORKSHEET_DOCUMENT, SHEET], [RUBRIC_DOCUMENT, { tasks: [TASK] }], [LESSON_DOCUMENT, LESSON], [EXAM_DOCUMENT, EXAM]];

/** 막힌 까닭. 막히지 않으면 빈 글. */
function refusal(doc: HwpxDocument, input: unknown): string {
  try {
    doc.prepare(input);
    return '';
  } catch (error) {
    return (error as Error).message;
  }
}

describe('모르는 이름의 칸', () => {
  it('한글 도구는 모두 이 검사를 거친다', () => {
    expect(VALID.map(([doc]) => doc.name).sort()).toEqual(HWPX_DOCUMENTS.map((doc) => doc.name).sort());
    for (const [doc, input] of VALID) {
      expect(refusal(doc, input)).toBe('');
      const message = refusal(doc, { ...input, memo: '버려질 글' });
      expect(message).toContain('파일을 만들지 않았습니다');
      expect(message).toContain('memo: 모르는 이름');
      for (const known of Object.keys(doc.inputSchema.properties as object)) expect(message).toContain(known);
    }
  });

  it('안쪽 칸도 몇 번째인지와 함께 알린다', () => {
    expect(refusal(WORKSHEET_DOCUMENT, { blocks: [SHEET.blocks[0], { type: 'paragraph', text: '글', content: '버려질 글' }] })).toContain('blocks 2번째의 content: 모르는 이름');
    expect(refusal(LESSON_DOCUMENT, { ...LESSON, stages: [{ name: '도입', steps: [{ ...STEP, question: '발문' }] }] })).toContain('stages 1번째 > steps 1번째의 question: 모르는 이름');
    expect(refusal(LESSON_DOCUMENT, { ...LESSON, prep: { teachers: 'PPT' } })).toContain('prep의 teachers: 모르는 이름');
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, items: [{ ...CHOICE, solution: '풀이' }] })).toContain('items 1번째의 solution: 모르는 이름');
    expect(refusal(RUBRIC_DOCUMENT, { tasks: [{ ...TASK, areas: [{ ...AREAS[0], weight: 30 }] }] })).toContain('tasks 1번째 > areas 1번째의 weight: 모르는 이름');
  });

  it('빈 값은 버려질 것이 없어 막지 않는다', () => {
    for (const [doc, input] of VALID) expect(refusal(doc, { ...input, memo: null, note: '', list: [], box: { a: '' } })).toBe('');
  });

  it('0과 false 는 빈 값이 아니다', () => {
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, total: 0 })).toContain('total: 모르는 이름');
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, shuffle: false })).toContain('shuffle: 모르는 이름');
  });

  it('객체에 원래 있는 이름과 아주 긴 이름, 아주 많은 칸도 견딘다', () => {
    expect(refusal(EXAM_DOCUMENT, JSON.parse('{"title":"가","subject":"나","items":[],"constructor":"값","__proto__":"값"}'))).toMatch(/constructor: 모르는 이름[^]*__proto__: 모르는 이름/);
    const many = Object.fromEntries(Array.from({ length: 500 }, (_, i) => [`${'가'.repeat(300)}${i}`, '값']));
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, ...many }).length).toBeLessThan(3000);
  });
});

describe('틀린 자리에 온 칸', () => {
  it('Codex 가 보낸 꼴: tasks 바깥의 성취기준·평가 방법·유의사항·기본점수는 tasks 안으로 안내한다', () => {
    const message = refusal(RUBRIC_DOCUMENT, { title: '채점 기준표', standards: ['[9과12-01] …'], methods: ['실험·실습'], notes: ['유의'], base: [['미제출', '○점 [확인 필요]']], tasks: [TASK] });
    for (const key of ['standards', 'methods', 'notes', 'base']) expect(message).toContain(`${key}: 이 자리에서는 쓰지 않습니다. 같은 이름의 칸은 tasks 안의 ${key}에`);
    expect(message).toContain('title: 문서 전체 제목을 넣을 자리는 없습니다');        // 따르다가 과제 제목을 덮어쓰지 않게
    expect(message).toContain('덮어쓰지 말고');
  });

  it('과제 하나를 tasks 없이 주는 꼴은 그대로 받는다', () => {
    expect(refusal(RUBRIC_DOCUMENT, { ...TASK, standards: ['[9과12-01] …'], methods: ['실험·실습'] })).toBe('');
    expect(refusal(RUBRIC_DOCUMENT, { ...TASK, memo: '글' })).toContain('memo: 모르는 이름');
  });

  it('다른 도구도 맞는 자리를 알려 준다', () => {
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, explanation: '해설' })).toContain('explanation: 이 자리에서는 쓰지 않습니다. 같은 이름의 칸은 items 안의 explanation에');
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, items: [{ ...CHOICE, unit: '단원' }] })).toContain('items 1번째의 unit: 이 자리에서는 쓰지 않습니다. 같은 이름의 칸은 맨 바깥의 unit에');
    expect(refusal(LESSON_DOCUMENT, { ...LESSON, materials: 'PPT' })).toContain('materials: 이 자리에서는 쓰지 않습니다. 같은 이름의 칸은 stages 안의 steps 안의 materials에');
    expect(refusal(WORKSHEET_DOCUMENT, { ...SHEET, rows: [['칸']] })).toContain('rows: 이 자리에서는 쓰지 않습니다. 같은 이름의 칸은 blocks 안의 rows에');
  });
});

describe('이름만 같고 뜻이 다른 자리로 보내지 않는다', () => {
  it('흔한 것은 할 일을 바로 알려 준다', () => {
    expect(refusal(WORKSHEET_DOCUMENT, { blocks: [{ type: 'heading', title: '1. 활동', text: '글' }] })).toMatch(/blocks 1번째의 title: .*text에/);
    expect(refusal(RUBRIC_DOCUMENT, { tasks: [{ ...TASK, areas: [{ name: '탐구', elements: [{ ...AREAS[0]?.elements[0], title: '설계' }] }] }] })).toMatch(/elements 1번째의 title: .*name에/);
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, points: 100 })).toMatch(/points: 총점은 .*빼세요/);
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, items: [{ ...CHOICE, number: 1 }] })).toMatch(/number: .*빼세요/);
    expect(refusal(LESSON_DOCUMENT, { ...LESSON, teacher: '교사 이름' })).toContain('teacher: 교사 이름은 선생님이 말한 때만 instructor');
    expect(refusal(LESSON_DOCUMENT, { ...LESSON, unit: '식물과 에너지' })).toMatch(/unit: .*topic에/);
    expect(refusal(LESSON_DOCUMENT, { ...LESSON, standards: ['[9과12-01] …'] })).toMatch(/standards: rows에 .*성취기준/);
  });
});

describe('크거나 깊은 입력', () => {
  const nested = (depth: number): unknown => JSON.parse(`${'['.repeat(depth)}1${']'.repeat(depth)}`);

  it('깊이 겹친 값도 안내로 끝난다', () => {
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, memo: nested(5000) })).toContain('memo: 모르는 이름');
    expect(refusal(RUBRIC_DOCUMENT, { tasks: [{ ...TASK, scale: nested(5000) }] })).not.toContain('call stack');
  });

  it('틀린 칸이 아주 많아도 다 모으지 않고 멈춘다', () => {
    const many = (item: object) => Array.from({ length: 50_000 }, () => item);
    let reads = 0;
    const counted = new Proxy(many({ q: 1 }), { get(target, key, self) { if (typeof key === 'string' && /^\d+$/.test(key)) reads += 1; return Reflect.get(target, key, self) as unknown; } });
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, items: counted })).toContain('같은 문제가 더 있습니다');
    expect(reads).toBeLessThan(100);
    // 개수 한도를 넘은 목록은 앞쪽만 보고, 뒤의 개수 검사가 막는다
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, items: many({}) })).toContain('25개까지');
  });
});

describe('이름은 맞지만 그 종류에서는 쓰지 않는 칸', () => {
  it('학습지: 글이 든 칸은 막고 쓸 블록을 알려 준다', () => {
    expect(refusal(WORKSHEET_DOCUMENT, { blocks: [{ type: 'bullets', text: '제목', items: ['가'] }] })).toContain('blocks 1번째(bullets)의 text: heading, paragraph에서만');
    expect(refusal(WORKSHEET_DOCUMENT, { blocks: [{ type: 'answer_box', lines: 3, text: '까닭을 쓰세요' }] })).toContain('blocks 1번째(answer_box)의 text');
    expect(refusal(WORKSHEET_DOCUMENT, { blocks: [{ type: 'paragraph', text: '표', rows: [['칸']] }] })).toContain('rows: table에서만');
  });

  it('학습지: 모양만 정하는 칸은 만들되 알린다', () => {
    const { notes = [] } = WORKSHEET_DOCUMENT.prepare({ blocks: [{ type: 'heading', text: '제목', align: 'center' }] });
    expect(notes.join()).toContain('blocks 1번째(heading)의 align: paragraph에서만');
    // 앱이 모든 칸을 기본값으로 채워 보낸 것은 알릴 것이 없다
    expect(WORKSHEET_DOCUMENT.prepare({ blocks: [{ type: 'paragraph', text: '글', level: 1, start: 1, align: 'justify', lines: 3 }] }).notes).toEqual([]);
    expect(WORKSHEET_DOCUMENT.prepare(SHEET).notes ?? []).toEqual([]);
  });

  it('지도안: 표 형식에 없는 칸은 막는다', () => {
    const step = (layout: string | undefined, extra: object) => refusal(LESSON_DOCUMENT, { ...LESSON, layout, stages: [{ name: '도입', steps: [{ ...STEP, ...extra }] }] });
    expect(step(undefined, { activity: '◉ 활동' })).toContain('stages 1번째 > steps 1번째의 activity: 통합형');
    expect(step('split', { assess: '관찰' })).toContain('assess: 통합형');
    expect(step('integrated', { group: '전체', assess: '관찰' })).toBe('');             // teacher·student 를 이어 쓴다
    expect(step('integrated', { activity: '◉ 활동' })).toContain('teacher, student: activity');
    expect(step('integrated', { activity: '◉ 묻는다\n- 답한다' })).toBe('');           // 이미 activity 에 다 들어 있다
    expect(step(undefined, { group: '모둠' })).toContain('style');
    expect((LESSON_DOCUMENT.prepare({ ...LESSON, evaluation_levels: ['잘함', '보통'] }).notes ?? []).join()).toContain('evaluation_levels');
  });

  it('채점 기준표: 같은 평가 방법을 둘 적으면 앞의 것이 지워지므로 막는다', () => {
    expect(refusal(RUBRIC_DOCUMENT, { tasks: [{ ...TASK, methods: ['기타(관찰)', '기타(면담)'] }] })).toContain('tasks 1번째의 methods: "기타(관찰)", "기타(면담)"');
    expect(refusal(RUBRIC_DOCUMENT, { tasks: [{ ...TASK, methods: ['실험·실습', '실험·실습'] }] })).toBe('');
    expect(refusal(RUBRIC_DOCUMENT, { ...TASK, methods: ['기타(관찰)', '기타(면담)'] })).toContain('methods');
  });

  it('시험지: 버려질 정답 글과 상자 이름은 막고, 머리에 나오지 않는 학년·교시는 알린다', () => {
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, items: [{ ...WRITTEN, answer_text: '모범 답안' }] })).toContain('items 1번째의 answer_text: 서답형');
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, items: [{ ...WRITTEN, box_label: '<자료>' }] })).toContain('items 1번째의 box_label');
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, items: [{ ...CHOICE, box_label: '<자료>' }] })).toContain('items 1번째의 box_label: box');
    expect(refusal(EXAM_DOCUMENT, { ...EXAM, items: [{ ...WRITTEN, answer_text: ` ${WRITTEN.answer} ` }] })).toBe('');      // answer 와 같아 잃는 글이 없다
    const { notes = [] } = EXAM_DOCUMENT.prepare({ ...EXAM, grade: '1학년', period: '제2교시' });
    expect(notes.join('\n')).toMatch(/grade[^]*period/);
    expect((EXAM_DOCUMENT.prepare({ ...EXAM, kind: 'regular', grade: '1학년' }).notes ?? []).join()).not.toContain('grade');
    expect(notes.join('\n')).toContain('교사에게 알려');
    expect((EXAM_DOCUMENT.prepare({ ...EXAM, kind: undefined, unit: 'Ⅱ. 단원' }).notes ?? []).join()).toMatch(/unit: .*quiz/);
    expect((EXAM_DOCUMENT.prepare({ ...EXAM, items: [{ ...CHOICE, lines: 7 }, { ...WRITTEN, layout: '1x5' }] }).notes ?? []).join()).toMatch(/items 1번째의 lines.*items 2번째의 layout/);
    // 정답·해설은 문제지와 같은 값으로 한 번 더 부르게 했으므로 되풀이해 알리지 않는다
    expect((EXAM_DOCUMENT.prepare({ ...EXAM, part: 'answers', grade: '1학년' }).notes ?? []).join()).not.toContain('grade');
  });

  it('시험지: 서답형의 자료는 그려지지 않으므로 막고 문두에 넣게 한다', () => {
    for (const part of ['exam', 'answers']) {
      const message = refusal(EXAM_DOCUMENT, { ...EXAM, part, items: [{ ...WRITTEN, box: ['자료 글'], box_label: '<자료>', bogi: ['ㄱ. 보기'] }] });
      expect(message).toContain('items 1번째의 box, box_label, bogi: 서답형');
      expect(message).toContain('stem');
    }
  });
});

describe('도구로 불렀을 때', () => {
  const store = (): HwpxFileStore & { puts: number } => ({
    puts: 0,
    async put() { this.puts += 1; },
    async getWithMetadata() { return { value: null, metadata: null }; },
  });

  it('막히면 저장도, 한도 세기도 하지 않고 고칠 자리를 돌려준다', async () => {
    const files = store();
    let counted = 0;
    const tool = documentTool(RUBRIC_DOCUMENT, files, 'https://example.test', undefined, () => { counted += 1; return null; });
    const result = await tool.call({ standards: ['[9과12-01] …'], tasks: [TASK] }) as { isError?: boolean; content: { text: string }[] };
    expect(result.isError).toBe(true);
    expect(result.content[0]?.text).toContain('tasks 안의 standards에');
    expect([files.puts, counted]).toEqual([0, 0]);
  });

  it('기준 예시는 모두 그대로 만들어진다', () => {
    for (const name of ['hwpx-rubric', 'hwpx-rubric-stages']) expect(refusal(RUBRIC_DOCUMENT, fixture(name))).toBe('');
  });

  it('시험지 도구 설명에 자료가 문두 아래에 놓인다고 적혀 있다', () => {
    const items = (EXAM_DOCUMENT.inputSchema.properties as { items: { items: { properties: { box: { description: string } } } } }).items;
    expect(items.items.properties.box.description).toContain('문두 아래에 놓');
  });
});

describe('빈 값으로 채운 선택 칸', () => {
  const made = async (document: typeof RUBRIC_DOCUMENT, input: unknown) => {
    const prepared = document.prepare(input);
    return { file: await prepared.build(new Date(0)), fileName: prepared.fileName, notes: prepared.notes };
  };

  it('빼고 보낸 것과 같은 파일이 된다', async () => {
    const block = { type: 'paragraph', text: '글' };
    for (const blank of [null, '', []]) {
      expect(await made(WORKSHEET_DOCUMENT, { title: blank, blocks: [{ ...block, align: blank, level: blank, items: blank }] })).toEqual(await made(WORKSHEET_DOCUMENT, { blocks: [block] }));
      expect(await made(RUBRIC_DOCUMENT, { tasks: [{ ...TASK, scale: blank }] })).toEqual(await made(RUBRIC_DOCUMENT, { tasks: [TASK] }));
      expect(await made(LESSON_DOCUMENT, { ...LESSON, evaluation_levels: blank, mark: blank })).toEqual(await made(LESSON_DOCUMENT, LESSON));
      expect(await made(EXAM_DOCUMENT, { ...EXAM, grade: blank, items: [{ ...CHOICE, layout: blank, box: blank, lines: blank }] })).toEqual(await made(EXAM_DOCUMENT, { ...EXAM, items: [CHOICE] }));
      expect(await made(RUBRIC_DOCUMENT, { ...TASK, tasks: blank })).toEqual(await made(RUBRIC_DOCUMENT, { tasks: [TASK] }));
    }
  });

  it('표의 빈 칸은 그대로 두고, 채점 기준표의 notes: [] 는 유의사항 없음으로 둔다', async () => {
    const table = { type: 'table', header: ['가', '나'], rows: [['', '']] };
    expect(refusal(WORKSHEET_DOCUMENT, { blocks: [table] })).toBe('');
    const { notes: _notes, ...plain } = TASK as typeof TASK & { notes?: string[] };
    expect(await made(RUBRIC_DOCUMENT, { tasks: [{ ...plain, notes: [] }] })).not.toEqual(await made(RUBRIC_DOCUMENT, { tasks: [plain] }));
  });
});
