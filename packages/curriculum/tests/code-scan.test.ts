import { beforeAll, describe, expect, it } from 'vitest';

import { Curriculum, checkAlignment, checkDocument, loadCurriculum } from '../src/index.js';

let curriculum: Curriculum;
beforeAll(() => { curriculum = loadCurriculum(); });

const S1 = '9과12-01] 광합성 과정을 이해하고, 환경 요인과 광합성의 관계를 탐구하는 실험을 설계할 수 있다.';
const unknownCodes = (text: string): Array<string | null> => checkDocument(curriculum, { text }).findings.filter((item) => item.kind === 'unknown_code').map((item) => item.code);

describe('checkDocument: 여러 괄호·전각·괄호 없는 코드', () => {
  it('둥근·겹낫표·거북등·꺾쇠 괄호로 싼 없는 코드도 잡는다', () => {
    for (const text of ['(10통사01-01) 문장', '【10통사01-01】', '〔10통사01-01〕', '<10통사01-01>', '〈10통사01-01〉', '（10통사01-01）']) {
      expect(unknownCodes(text), text).toEqual(['[10통사01-01]']);
    }
  });

  it('전각 숫자·전각 하이픈·괄호 안 공백이 있어도 코드로 본다', () => {
    const fullWidth = checkDocument(curriculum, { text: '［１０한사１－０１－０３］' });
    expect(fullWidth.summary.codesFound).toBe(1);
    expect(fullWidth.findings.map((item) => item.kind)).not.toContain('unknown_code');
    expect(unknownCodes('［１０통사０１－０１］')).toEqual(['[10통사01-01]']);
    const spaced = checkDocument(curriculum, { text: '[ 9과 01-01 ]' });
    expect(spaced.summary.codesFound).toBe(1);
    expect(spaced.findings).toEqual([]);
    expect(unknownCodes('[ 9과 99-01 ]')).toEqual(['[9과99-01]']);
  });

  it('괄호 없는 없는 코드도 줄 안에서 잡는다', () => {
    expect(unknownCodes('10통사01-01 문장')).toEqual(['[10통사01-01]']);
    expect(unknownCodes('관련: 12생윤03-01, 10통사01-01을 다룸')).toEqual(['[12생윤03-01]', '[10통사01-01]']);
  });

  it('학년·학기 같은 말, 낱말 중간, 없는 학년, 띄어 쓴 괄호 없는 꼴은 잡지 않는다 (오탐 막기)', () => {
    for (const text of ['2학기01-15 일정', '3학년01-02 반', '6월01-02 행사', 'A10통사01-01', '가10통사01-01', '10통사01-012', '7과01-01 문장', '9과 99-01 띄어 쓴 없는 코드']) {
      expect(checkDocument(curriculum, { text }).summary.codesFound, text).toBe(0);
    }
  });

  it('여러 괄호 뒤 문장 짝짓기는 대괄호와 같다', () => {
    for (const [open, close] of [['(', ')'], ['【', '】'], ['〔', '〕'], ['<', '>']] as const) {
      expect(checkDocument(curriculum, { text: `${open}${S1.replace(']', close)}` }).findings, open).toEqual([]);
    }
  });
});

describe('checkAlignment: 글 속 코드 추출도 같은 규칙', () => {
  it('여러 괄호·전각·괄호 안 공백·괄호 없는 2015 코드를 잡고 학기 표기는 잡지 않는다', () => {
    const text = '(10통사01-01) 【9과01-01】 ［１０한사１－０１－０３］ [ 9과 01-02 ] 12생윤03-01 을 다룬다. 2학기01-15 일정.';
    const result = checkAlignment(curriculum, { text });
    expect(result.codes.used).toEqual(['[10통사01-01]', '[9과01-01]', '[10한사1-01-03]', '[9과01-02]', '[12생윤03-01]']);
    expect(result.summary.unknownCodes).toBe(2);
  });
});

describe('괄호 종류·과목 약칭으로 오탐 막기', () => {
  const FALSE_ALARMS = ['기간(12월 01-05)', '(2쪽 01-02)', '(9번01-01)', '<6학년 03-01>', '「4장 01-03」', '10과01-02쪽', '2단계01-02',
    '4주차01-02', '2층01-01호', '12개01-12', '2세트01-03', '2분기01-02', '10대01-01'];

  it('대괄호가 아닌 괄호 안 일정·번호와 약칭이 아닌 괄호 없는 꼴은 없는 코드로 잡지 않는다', () => {
    for (const text of FALSE_ALARMS) {
      expect(checkDocument(curriculum, { text }).summary.codesFound, text).toBe(0);
      expect(() => checkAlignment(curriculum, { text }), text).toThrow('코드를 찾지 못했습니다');
    }
  });

  it('여러 괄호·전각·문장 속·2015 약칭 코드는 잡는다', () => {
    const cases: Array<[string, string]> = [['(10통사01-01)', '[10통사01-01]'], ['【9과01-01】', '[9과01-01]'],
      ['［１０통사０１－０１］', '[10통사01-01]'], ['[ 9과 01-01 ]', '[9과01-01]'], ['관련 10통사01-01 을 다룸', '[10통사01-01]'],
      ['[10통사01-01]', '[10통사01-01]'], ['[9국01-02]', '[9국01-02]'], ['12언매01-01 을 다룸', '[12언매01-01]'],
      ['9역01-02 를 다룸', '[9역01-02]']];
    for (const [text, code] of cases) {
      expect(checkAlignment(curriculum, { text }).codes.used, text).toEqual([code]);
      expect(checkDocument(curriculum, { text }).summary.codesFound, text).toBe(1);
    }
  });
});
