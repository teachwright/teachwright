import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

import { HwpxInputError } from '../src/hwpx/build.js';
import { equationWidth, roundHalfEven, splitEquations } from '../src/hwpx/equation.js';
import { FORM_LIMITS, HEADER, PREVIEW, SECTION } from '../src/hwpx/form.js';
import { buildLessonHwpx, lessonTexts, parseLesson } from '../src/hwpx/lesson.js';
import RUBRIC_FORM from '../src/hwpx/forms/rubric.json' with { type: 'json' };
import { buildRubricHwpx, fmt, parseRubric, rubricTexts, scoreNotices } from '../src/hwpx/rubric.js';

// 기준 파일은 python tools/export_hwpx_forms.py 가 스킬 스크립트로 만든 것 (pytest 가 지금 스크립트와 같은지 본다)
const fixture = (name: string): string => readFileSync(new URL(`./fixtures/${name}`, import.meta.url), 'utf8');
const json = (name: string): unknown => JSON.parse(fixture(`${name}.json`));
const lf = (value: string): string => value.replace(/\r\n/g, '\n');

describe('수행평가 채점 기준표: 파이썬 make_rubric_form.py 와 같은 결과', () => {
  it('본문·미리 보기가 글자 하나까지 같다 (과제 둘, 칸 합치기, 기본점수, 피드백, 척도)', () => {
    const texts = rubricTexts(parseRubric(json('hwpx-rubric')));
    expect(texts[SECTION]).toBe(fixture('hwpx-rubric.section0.xml'));
    // 머리 정보는 양식 그대로 둔다 (파이썬도 고치지 않는다)
    expect(texts[HEADER]).toBeUndefined();
    expect((RUBRIC_FORM as { entries: Record<string, { text?: string }> }).entries[HEADER]?.text).toBe(fixture('hwpx-rubric.header.xml'));
    expect(lf(texts[PREVIEW] ?? '')).toBe(lf(fixture('hwpx-rubric.preview.txt')));
  });

  it('100점 만점, 유의사항 없는 표: 한 줄에 여러 점수, 새 아래 테두리까지 파이썬과 같다', () => {
    const texts = rubricTexts(parseRubric(json('hwpx-rubric-100')));
    expect(texts[SECTION]).toBe(fixture('hwpx-rubric-100.section0.xml'));
    expect(texts[HEADER]).toBe(fixture('hwpx-rubric-100.header.xml'));
  });

  it('점수 대신 단계 이름을 주면 파이썬과 같은 점수 없는 표가 되고, 섞으면 오류', () => {
    const section = rubricTexts(parseRubric(json('hwpx-rubric-stages')))[SECTION] ?? '';
    expect(section).toBe(fixture('hwpx-rubric-stages.section0.xml'));
    expect(section).not.toMatch(/\(\d+점\)|배점/);
    const mixed = { title: '과제', areas: [{ name: '영역', elements: [{ name: '요소', levels: [['기준', '잘함'], ['기준', 1]] }] }] };
    expect(() => parseRubric(mixed)).toThrow('단계 이름과 점수를 섞어 쓸 수 없음');
  });

  it('과제 하나만 주어도 된다', () => {
    const one = (json('hwpx-rubric') as { tasks: unknown[] }).tasks[1];
    expect(parseRubric(one)).toHaveLength(1);
  });

  it('잘못된 입력은 교사가 읽을 수 있는 오류', () => {
    expect(() => parseRubric({ tasks: [] })).toThrow("'tasks'는 과제 목록이어야 함");
    expect(() => parseRubric({ title: '과제', areas: [] })).toThrow("'areas'(평가 영역 목록)가 필요함");
    expect(() => parseRubric({ title: '과제', methods: ['관찰'], areas: [] })).toThrow("평가 방법 '관찰'는 양식에 없음");
    const bad = { title: '과제', areas: [{ name: '영역', elements: [{ name: '요소', levels: [['기준', -1]] }] }] };
    expect(() => parseRubric(bad)).toThrow('점수는 0 이상의 수여야 함');
    expect(() => parseRubric(bad)).toThrow(HwpxInputError);
    const decimal = { title: '과제', areas: [{ name: '영역', elements: [{ name: '요소', levels: [['기준', 2.5], ['기준', 1]] }] }] };
    expect(rubricTexts(parseRubric(decimal))[SECTION]).toContain('<hp:t>2.5</hp:t>');   // 소수 점수도 척도를 센다
  });

  it('점수 글자는 파이썬 %g 와 같다', () => {
    expect([fmt(8), fmt(9.5), fmt(0.1 + 0.2), fmt(12.25)]).toEqual(['8', '9.5', '0.3', '12.25']);
  });

  it('hwpx 묶음: mimetype 이 맨 앞에 압축 없이', async () => {
    const bytes = await buildRubricHwpx(parseRubric(json('hwpx-rubric')));
    expect(new TextDecoder().decode(bytes.slice(30, 38))).toBe('mimetype');
    expect(new TextDecoder().decode(bytes.slice(38, 57))).toBe('application/hwp+zip');
  });
});

describe('수업지도안: 파이썬 make_lesson_form.py 와 같은 결과', () => {
  for (const name of ['hwpx-lesson-split', 'hwpx-lesson-integrated', 'hwpx-lesson-long']) {
    it(`${name}: 본문·머리 정보(늘린 문단 모양)·미리 보기가 글자 하나까지 같다`, () => {
      const texts = lessonTexts(parseLesson(json(name)));
      expect(texts[SECTION]).toBe(fixture(`${name}.section0.xml`));
      expect(texts[HEADER]).toBe(fixture(`${name}.header.xml`));
      expect(lf(texts[PREVIEW] ?? '')).toBe(lf(fixture(`${name}.preview.txt`)));
    });
  }

  it('수식이 한글 수식 개체로 들어가고 특수 문자는 바뀐다', () => {
    const section = lessonTexts(parseLesson(json('hwpx-lesson-split')))[SECTION] ?? '';
    expect(section).toContain('<hp:script>x^{2}-1=0</hp:script>');
    expect(section).toContain('&amp; 진리집합 &lt;예시&gt;');
  });

  it('잘못된 입력은 교사가 읽을 수 있는 오류', () => {
    expect(() => parseLesson({})).toThrow("'stages'(단계 목록: 도입·전개·정리 등)가 필요함");
    expect(() => parseLesson({ stages: [{ name: '도입', steps: [] }] })).toThrow("'steps'(활동 목록)가 필요함");
    expect(() => parseLesson({ stages: [{ name: '도입', steps: [{}] }], layout: 'wide' })).toThrow("'layout'(활동표 형식)");
    expect(() => parseLesson({ stages: [{ name: '도입', steps: [{}] }], evaluation: [{ levels: ['a', 'b'] }] })).toThrow('단계 수(3개');
  });

  it('hwpx 묶음을 만든다', async () => {
    const bytes = await buildLessonHwpx(parseLesson(json('hwpx-lesson-integrated')));
    expect(bytes.length).toBeGreaterThan(10_000);
  });
});

describe('수식 너비 어림 (make_hwpx_equation.py 와 같은 값)', () => {
  it('파이썬 round 처럼 반은 짝수 쪽으로', () => {
    expect([roundHalfEven(0.5), roundHalfEven(1.5), roundHalfEven(2.5), roundHalfEven(2.6)]).toEqual([0, 2, 2, 3]);
  });

  it('한 줄 안의 {{ }} 만 수식이고, 한글이 든 것은 글로 남는다', () => {
    expect(splitEquations('값 {{x^{2}}} 와 {{한글}}')).toEqual([['값 ', false], ['x^{2}', true], [' 와 {{한글}}', false]]);
    expect(equationWidth('{1} over {2}')).toBeGreaterThan(equationWidth('1'));
  });
});

describe('입력 크기 상한', () => {
  it('글이 너무 길면 만들기 전에 거절한다', () => {
    const long = 'a'.repeat(FORM_LIMITS.totalChars + 1);
    expect(() => parseRubric({ title: long })).toThrow('문서 전체 글이 너무 깁니다');
    expect(() => parseLesson({ title: long })).toThrow('문서 전체 글이 너무 깁니다');
  });

  const taskOf = (levels: number[][], scale?: unknown[]) => parseRubric({ tasks: [{ title: 'T', scale, notes: [], areas: [{ name: '가', elements: levels.map((scores, i) => ({ name: `요소${i}`, levels: scores.map((s) => ['글', s]) })) }] }] });
  const scaleCell = (levels: number[][], scale?: unknown[]): string[] => {
    const cells = [...(rubricTexts(taskOf(levels, scale))[SECTION] ?? '').matchAll(/<hp:tc .*?<\/hp:tc>/gs)].map(([tc]) => tc);
    const cell = cells.find((tc) => tc.includes('colAddr="4" rowAddr="3"')) ?? '';
    return [...cell.matchAll(/<hp:t>([^<]*)<\/hp:t>/g)].flatMap((m) => (m[1] ?? '').split(', '));
  };

  it('평가 척도는 나올 수 있는 합을 큰 것부터 모두 적고, 구간으로 묶지 않는다 (make_rubric_form.py 와 같은 값)', () => {
    const reachable = (levels: number[][]): number[] => [...new Set(levels
      .reduce((sums, scores) => sums.flatMap((sum) => scores.map((s) => sum + s)), [0]).map((sum) => Number(sum.toFixed(4))))].sort((a, b) => b - a);
    for (const levels of [
      [[10, 6], [5, 3]],
      Array.from({ length: 3 }, () => [10, 8, 6, 5]),
      [[40, 32, 24, 20], [35, 28, 21, 18], [25, 20, 15, 12]],
      Array.from({ length: 10 }, () => [10, 0]),
      [[8, 6, 4], [12, 9.5, 7], [10, 8]],
      [[0.1, 0], [0.2, 0], [0.3, 0]],
    ]) expect(scaleCell(levels).map(Number)).toEqual(reachable(levels));
  });

  it('학교가 준 척도는 그대로 두고, 나올 수 없는 점수와 만점을 알린다', () => {
    expect(scaleCell([[10, 5]], [10, '9~6', 5])).toEqual(['10', '9~6', '5']);
    expect(scoreNotices(taskOf([[10, 5]], [10, 7, 5])).warnings.join()).toContain('(7)');
    expect(scoreNotices(taskOf([[10, 5]], [10, 5])).warnings).toEqual([]);
    // 합이 400가지를 넘어도 학교 척도를 주었으면 만든다
    const odd = [[20, 16.3, 12.1, 8.7, 4.9], [20, 15.8, 11.6, 7.3, 3.2], [20, 17.1, 13.4, 9.2, 5.5], [20, 14.9, 10.7, 6.1, 2.4], [20, 18.2, 12.9, 8.3, 1.6]];
    expect(scaleCell(odd, [100, 90, 80])).toEqual(['100', '90', '80']);
    expect(scoreNotices(taskOf(odd, [100, 90, 80])).warnings.join()).toContain('확인하지 못했습니다');
    expect(() => scaleCell(odd)).toThrow("'scale'로 직접");
    expect(scoreNotices(taskOf([[10, 8], [10, 8], [10, 8]])).notes.join()).toContain('만점: 30점');
  });
});
