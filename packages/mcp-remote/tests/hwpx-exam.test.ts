import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

import { HwpxInputError } from '../src/hwpx/build.js';
import { answerLines, answerTextGate, answerWarnings, examSection, readExam, writtenNotice } from '../src/hwpx/exam.js';
import { EXAM_DOCUMENT } from '../src/hwpx/documents.js';
import { plainText } from '../src/hwpx/sheet.js';

// 기준 파일은 python tools/export_hwpx_template.py 가 shared/scripts/make_exam_plain.py + make_hwpx.py 로 만든 것
const fixture = (name: string): string => readFileSync(new URL(`./fixtures/${name}`, import.meta.url), 'utf8');
const json = (name: string): unknown => JSON.parse(fixture(`${name}.json`));
const lf = (value: string): string => value.replace(/\r\n/g, '\n');

describe('평가 문항: 파이썬 make_exam_plain.py 와 같은 본문', () => {
  for (const [name, answers] of [['hwpx-exam', false], ['hwpx-exam', true], ['hwpx-exam-quiz', false]] as const) {
    const stem = answers ? `${name}.answers` : name;
    it(`${stem}: 본문·미리 보기가 글자 하나까지 같다`, () => {
      const { section, preview } = examSection(readExam(json(name)), answers);
      expect(section).toBe(fixture(`${stem}.section0.xml`));
      expect(lf(`${preview}\r\n`)).toBe(lf(fixture(`${stem}.preview.txt`)));
    });
  }
});

describe('시험지 도구 설명', () => {
  it('사례 글은 bogi가 아니라 box에 넣게 알린다 (2026-12-31 Gemini 웹이 box_label과 bogi만 채워 막혔다)', () => {
    const schema = JSON.stringify(EXAM_DOCUMENT.inputSchema);
    expect(schema).toContain('box를 채운 문항에서만');
    expect(schema).toContain('사례·자료·실험 글은 box에');
  });

  it('정기시험은 만들기 전에 난이도를 먼저 묻게 한다 (스킬 없이 도구만 붙인 앱)', () => {
    expect(EXAM_DOCUMENT.description.join(' ')).toMatch(/정기시험.*만들기 전에 난이도.*먼저 물/);
  });
});

describe('선지 칸', () => {
  it('마지막 줄 아래 줄 간격을 칸 여백으로 둔다 (한글이 칸을 늘려도 다음 선지와 겹치지 않게)', () => {
    const choices = ['엽록체에서 빛에너지를 이용해 양분을 만든다.', '나'];
    const { section } = examSection(readExam({ title: '형성평가', subject: '과학', items: [{ stem: '옳은 것은?', points: 5, choices, answer: 1, layout: '5x1' }] }), false);
    const cells = [...section.matchAll(/borderFillIDRef="\d+"><hp:subList(?:(?!<\/hp:tc>).)*[①②](?:(?!<\/hp:tc>).)*<hp:cellMargin [^>]*bottom="(\d+)"/gs)];
    expect(cells.map((cell) => cell[1])).toEqual(['660', '660']);
  });
});

describe('평가 문항 입력 검사', () => {
  const item = { stem: '옳은 것은?', points: 4, choices: ['가', '나', '다', '라', '마'], answer: 3 };
  const exam = (extra: Record<string, unknown> = {}, items: unknown[] = [item]) => ({ title: '중간고사', subject: '수학', items, ...extra });

  it('잘못된 입력은 교사가 읽을 수 있는 오류', () => {
    expect(() => readExam({})).toThrow(HwpxInputError);
    expect(() => readExam(exam({ subject: '' }))).toThrow('subject이(가) 필요함');
    expect(() => readExam(exam({}, []))).toThrow('items에 문항이 하나 이상');
    expect(() => readExam(exam({}, [{ ...item, points: 3.25 }]))).toThrow('소수 첫째 자리까지');
    expect(() => readExam(exam({}, [{ ...item, answer: 6 }]))).toThrow('answer는 1~5');
    expect(() => readExam(exam({}, [{ ...item, choices: ['하나'] }]))).toThrow('choices는 2~5개');
    expect(() => readExam(exam({}, [{ ...item, layout: '3x2' }]))).toThrow('layout은');
    expect(() => readExam(exam({}, Array(26).fill(item)))).toThrow('25개까지');
    expect(() => readExam(exam({ kind: 'final' }))).toThrow('kind는');
    expect(() => readExam(exam({}, [{ ...item, stem: '가'.repeat(1001) }]))).toThrow('1000자까지');
    expect(() => readExam(exam({}, Array(25).fill({ ...item, stem: '가'.repeat(480) })))).toThrow('12000자까지');
    // 한도는 머리 글·box_label 까지 센다
    expect(() => readExam(exam({ title: '가'.repeat(1000) }, Array(12).fill({ ...item, box_label: '가'.repeat(1000) })))).toThrow('12000자까지');
    // '{{'·'**' 는 하나마다 줄 끝까지 짝을 찾으므로 수를 막는다 (글자 수 한도 안에서도 CPU 를 크게 씀)
    expect(() => readExam(exam({}, [{ ...item, stem: '{'.repeat(152) }]))).toThrow('수식 150개까지');
    expect(() => readExam(exam({}, [{ ...item, stem: ' **a'.repeat(101) }]))).toThrow('굵게 50곳까지');
    expect(() => readExam(exam({}, [{ ...item, choices: [' \u3000', '나'] }]))).toThrow('빈 선지');
    expect(() => readExam(exam({}, [{ ...item, points: 1e-12 }]))).toThrow('0.1 이상');
    // 파이썬과 공백 범위가 다른 글자는 지운다
    const cleaned = readExam(exam({}, [{ ...item, stem: '\ufeff문제\x85 [4점]\x00', choices: ['\ufeff가', '나'], answer: 1 }]));
    expect(cleaned.items[0]!.stem).toBe('문제 [4점]');
    expect(cleaned.items[0]!.choices[0]).toBe('가');
  });

  it('문두의 배점과 points 가 다르면 본문을 만들 때 알린다', () => {
    const wrong = readExam(exam({}, [{ ...item, stem: '옳은 것은? [3점]' }]));
    expect(() => examSection(wrong, false)).toThrow(HwpxInputError);
    expect(() => examSection(wrong, false)).toThrow('하나로 맞춰');
    const same = readExam(exam({}, [{ ...item, stem: '옳은 것은?[4점]' }]));
    expect(examSection(same, false).preview).toContain('1. 옳은 것은? [4점]');
  });

  it('문제지에는 정답이 없고, 정답·해설에만 있다', () => {
    const parsed = readExam(exam({}, [{ ...item, explanation: '다가 맞다' }]));
    expect(examSection(parsed, false).preview).not.toContain('다가 맞다');
    expect(examSection(parsed, true).preview).toContain('1. 정답 ③. 다가 맞다');
  });
});

describe('서답형 확인 안내 (written_notice.py 와 같은 문장)', () => {
  const choice = { stem: '옳은 것은?', points: 5, choices: ['가나', '다라'], answer: 1, answer_text: '가나' };
  const written = { stem: '까닭을 쓰시오.', points: 5, answer: '빛이 필요하다.' };
  const input = (items: unknown[]) => ({ title: '정기시험', subject: '과학', items });
  const end = '자료에 답이 드러나지 않는지 선생님이 확인해 주세요.';

  for (const [name, items, told] of [
    ['서답형만', [written], `서답형 1번은 ${end}`],
    ['섞임', [written, choice, written], `서답형 1, 2번은 ${end}`],
  ] as const) {
    it(`${name}: 정답·해설과 두 응답에 나오고 문제지에는 없다`, () => {
      const exam = readExam(input([...items]));
      expect(writtenNotice(exam)).toBe(told);
      expect(examSection(exam, true).preview).toContain(told);
      const paper = examSection(exam, false);
      expect(paper.section + paper.preview).not.toContain(end);
      for (const part of ['exam', 'answers']) {
        const notes = EXAM_DOCUMENT.prepare({ ...input([...items]), part }).notes!;
        expect(notes.filter((line) => line.includes(told))).toHaveLength(1);
        expect(notes.at(-1)).toMatch(/^교사에게 꼭 알려 주세요/);
      }
    });
  }

  it('선택형만 있으면 어디에도 없다', () => {
    const exam = readExam(input([choice]));
    expect(writtenNotice(exam)).toBe('');
    expect(examSection(exam, true).section).not.toContain(end);
    for (const part of ['exam', 'answers']) expect(EXAM_DOCUMENT.prepare({ ...input([choice]), part }).notes!.join()).not.toContain(end);
  });
});

describe('밑줄 빈칸', () => {
  const BLANKS = ['학년 ____ 반 ____ 번호 ____ 이름 ____', '학년 ___ 반 ___ 번호 ___ 이름 ________', '이름: ____________', '학년: ___ 반: ___ 번호: ___ 성명: ______'];

  it('세 개 이상 이어진 밑줄은 글자 그대로 두고, 두 개짜리 짝만 표기로 읽는다', () => {
    for (const line of BLANKS) expect(plainText(line)).toBe(line);
    expect(plainText('__강조__ 는 이름 ____')).toBe('강조 는 이름 ____');
  });
});

describe('정답 번호와 해설 견주기 (make_exam_plain.answer_warnings 와 같은 자료)', () => {
  const cases = JSON.parse(readFileSync(new URL('./fixtures/hwpx-exam-warnings.json', import.meta.url), 'utf8')) as { name: string; item: object; warnings: string[] }[];
  for (const { name, item, warnings } of cases) {
    it(name, () => {
      const written = { stem: '쓰시오.', points: 5, answer: '모범 답안', explanation: '해설' };
      expect(answerWarnings(readExam({ title: '시험', subject: '과학', items: [written, { stem: '고르시오.', points: 4, ...item }] }))).toEqual(warnings);
    });
  }
});

describe('정답 번호와 정답 선지의 글 견주기 (make_exam_plain 과 같은 자료, 문제 35)', () => {
  const cases = JSON.parse(readFileSync(new URL('./fixtures/hwpx-exam-answer-text.json', import.meta.url), 'utf8')) as { name: string; item: object; answer?: string; error?: string; missing?: boolean }[];
  const base = { stem: '환경 요인에 해당하지 않는 것은?', points: 4, choices: ['빛의 세기', '이산화탄소 농도', '온도', '토양의 산성도'] };
  const read = (...items: object[]) => readExam({ title: '시험', subject: '과학', items: items.map((item) => ({ ...base, ...item })) });
  for (const { name, item, answer, error, missing } of cases) {
    it(name, () => {
      if (error) return expect(() => read(item)).toThrow(error);
      const parsed = read(item);
      expect(parsed.items[0]!.answer).toBe(answer);
      if (missing) expect(() => answerTextGate(parsed)).toThrow('answer_text');
      else expect(() => answerTextGate(parsed)).not.toThrow();
    });
  }

  it('틀린 곳을 한 번에 모두 알리고, 정답을 선지 글과 함께 되돌린다', () => {
    const wrong = () => read({ answer: 1, answer_text: '온도' }, { answer: 2, answer_text: '온도' });
    expect(wrong).toThrow('1번째 문항');
    expect(wrong).toThrow('2번째 문항');
    expect(answerLines(read({ answer: 4, answer_text: '토양의 산성도' }, { choices: ['가'.repeat(60), '나'], answer: 1 }))).toEqual(['1번 ④ 토양의 산성도', `2번 ① ${'가'.repeat(40)}…`]);
  });
});
