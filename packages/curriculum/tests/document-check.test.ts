import { beforeAll, describe, expect, it } from 'vitest';

import { Curriculum, CurriculumInputError, MAX_DOCUMENT_TEXT_CHARS, checkDocument, diffWords, loadCurriculum } from '../src/index.js';

let curriculum: Curriculum;
beforeAll(() => { curriculum = loadCurriculum(); });

const S1 = '[9과12-01] 광합성 과정을 이해하고, 환경 요인과 광합성의 관계를 탐구하는 실험을 설계할 수 있다.';
const kinds = (text: string, extra: Record<string, unknown> = {}): string[] => checkDocument(curriculum, { text, ...extra }).findings.map((item) => item.kind);

describe('checkDocument: 원문과 같은 문장', () => {
  it('원문 그대로면 발견이 없다', () => {
    const result = checkDocument(curriculum, { text: S1 });
    expect(result.findings).toEqual([]);
    expect(result.summary).toMatchObject({ codesFound: 1, uniqueCodes: 1, errors: 0, warnings: 0, infos: 0 });
    expect(result.notice).toContain('교사가 정합니다');
  });

  it('띄어쓰기·마침표·줄바꿈만 다르면 발견이 없다', () => {
    expect(kinds('[9과12-01] 광합성 과정을 이해하고 환경 요인과 광합성의 관계를 탐구하는 실험을 설계할 수 있다')).toEqual([]);
    expect(kinds('[9과12-01] 광합성과정을 이해하고,환경요인과 광합성의관계를 탐구하는 실험을 설계할 수 있다.')).toEqual([]);
    expect(kinds('[9과12-01]\n광합성 과정을 이해하고,\n환경 요인과 광합성의 관계를 탐구하는\n실험을 설계할 수 있다.')).toEqual([]);
  });

  it('원문 뒤에 교사가 덧붙인 말이 있어도 발견이 없다', () => {
    expect(kinds(`${S1} 평가: 서술형 2문항`)).toEqual([]);
  });
});

describe('checkDocument: 바뀐 문장', () => {
  it('일부를 바꾸면 statement_changed 와 낱말 차이를 준다', () => {
    const text = '[9과12-01] 광합성 과정을 이해하고, 광합성에 영향을 주는 요인을 조사하는 실험을 설계할 수 있다.';
    const result = checkDocument(curriculum, { text });
    const changed = result.findings.filter((item) => item.kind === 'statement_changed');
    expect(changed).toHaveLength(1);
    expect(changed[0]).toMatchObject({ severity: 'warn', line: 1, code: '[9과12-01]' });
    expect(changed[0]!.diff!.some((item) => item.op === 'removed')).toBe(true);
    expect(changed[0]!.diff!.some((item) => item.op === 'added')).toBe(true);
    expect(changed[0]!.official).toContain('환경 요인과 광합성의 관계를');
  });

  it('같은 코드인데 문장이 전혀 다르면 statement_mismatch', () => {
    const text = '[9과12-01] 우리 고장의 지리적 특성과 생활 모습의 관계를 조사하여 발표할 수 있다.';
    expect(kinds(text)).toEqual(['statement_mismatch']);
  });

  it('짧은 글은 인용이 아니라고 보고 넘어간다', () => {
    expect(kinds('[9과12-01] 광합성 실험')).toEqual([]);
  });
});

describe('checkDocument: 코드와 문장 짝짓기', () => {
  it('한 줄에 코드가 여럿이고 다음 줄들에 문장이 오면 각각 짝짓는다', () => {
    const text = [
      '[9과12-01], [9과12-02]',
      '광합성 과정을 이해하고, 환경 요인과 광합성의 관계를 탐구하는 실험을 설계할 수 있다.',
      '식물의 호흡과 광합성의 관계를 이해하고, 호흡과 광합성 과정에서 출입하는 에너지와 물질의 변화를 분석할 수 있다.',
    ].join('\n');
    expect(kinds(text)).toEqual([]);
  });

  it('한 줄에 코드와 문장이 여럿이면 각 코드 뒤~다음 코드 앞을 견준다', () => {
    const text = '[9과12-01] 광합성 과정을 이해하고, 환경 요인과 광합성의 관계를 탐구하는 실험을 설계할 수 있다. [9과12-03] 광합성 산물의 저장과 이용 과정을 이해하고, 모형으로 설명할 수 있다.';
    expect(kinds(text)).toEqual([]);
  });

  it('표 형식(칸 구분 |)도 짝짓는다', () => {
    const text = [
      '| 코드 | 성취기준 |',
      '| [9과12-03] | 광합성 산물의 저장과 이용 과정을 이해하고, 모형으로 설명할 수 있다. |',
      '| [9과12-02] |',
      '| 식물의 호흡과 광합성의 관계를 이해하고, 호흡과 광합성 과정에서 출입하는 에너지와 물질의 변화를 분석할 수 있다. |',
    ].join('\n');
    expect(kinds(text)).toEqual([]);
  });

  it('표에서 바뀐 문장은 줄 번호와 함께 알린다', () => {
    const text = '| 단원 | 성취기준 |\n| 1 | [9과12-03] | 광합성 산물의 저장과 이용 과정을 이해하고, 그림으로 설명할 수 있다. |';
    const found = checkDocument(curriculum, { text }).findings;
    expect(found.map((item) => [item.kind, item.line])).toEqual([['statement_changed', 2]]);
  });
});

describe('checkDocument: 없는 코드', () => {
  it('2022 에 없는 코드는 error 와 비슷한 코드 후보를 준다', () => {
    const result = checkDocument(curriculum, { text: '수업 목표: [9과99-01]을 달성한다.' });
    const [finding] = result.findings;
    expect(finding).toMatchObject({ kind: 'unknown_code', severity: 'error', line: 1, code: '[9과99-01]' });
    expect(finding!.suggestions!.length).toBeGreaterThanOrEqual(1);
    expect(finding!.suggestions!.every((code) => code.startsWith('[9과'))).toBe(true);
    expect(result.summary.errors).toBe(1);
  });

  it('2015 개정 꼴 코드는 2015 개정일 수 있다고 알린다', () => {
    const [finding] = checkDocument(curriculum, { text: '[12국어01-01] 담화의 특성을 이해한다.' }).findings;
    expect(finding).toMatchObject({ kind: 'unknown_code', severity: 'error' });
    expect(finding!.message).toContain('2015');
  });

  it('약칭이 2022 에 있는 코드는 2015 라는 말을 하지 않는다', () => {
    const [finding] = checkDocument(curriculum, { text: '[9과99-01] 가상' }).findings;
    expect(finding!.message).not.toContain('2015');
  });
});

describe('checkDocument: 두 과목이 같은 코드를 쓸 때', () => {
  const shared = (): { code: string; subjects: string[] } => {
    for (const subject of curriculum.listSubjects()) {
      for (const area of curriculum.getSubject(subject.id)!.areas) {
        for (const standard of area.standards) {
          const all = curriculum.getStandard(standard.code);
          if (all.length >= 2 && all[0]!.statement !== all[1]!.statement) return { code: standard.code, subjects: all.map((item) => item.subject) };
        }
      }
    }
    throw new Error('시험에 쓸 공유 코드가 데이터에 없습니다');
  };

  it('없는 코드로 알리지 않고, 두 과목 중 한쪽 문장과 맞으면 발견이 없다', () => {
    const { code } = shared();
    for (const standard of curriculum.getStandard(code)) {
      expect(kinds(`${code} ${standard.statement}`)).toEqual([]);
    }
  });

  it('subject 를 주면 그 과목 문장과 견준다', () => {
    const { code, subjects } = shared();
    const [first, second] = curriculum.getStandard(code);
    const text = `${code} ${first!.statement}`;
    expect(kinds(text, { subject: first!.subject })).toEqual([]);
    expect(checkDocument(curriculum, { text, subject: second!.subject }).findings.map((item) => item.kind)).not.toEqual([]);
    expect(subjects.length).toBeGreaterThanOrEqual(2);
  });
});

describe('checkDocument: 과목·학교급 섞임, 겹침', () => {
  it('다른 과목·학교급 코드를 알린다', () => {
    const found = checkDocument(curriculum, { text: '[10공국1-01-01] 가상', subject: '과학', schoolLevel: '중학교' }).findings.map((item) => item.kind);
    expect(found).toContain('subject_mismatch');
    expect(found).toContain('school_level_mismatch');
  });

  it('맞는 과목이면 알리지 않는다', () => {
    expect(kinds(S1, { subject: '과학', schoolLevel: '중학교' })).toEqual([]);
  });

  it('모르는 과목·학교급은 입력 오류', () => {
    expect(() => checkDocument(curriculum, { text: S1, subject: '없는과목XYZ' })).toThrow(CurriculumInputError);
    expect(() => checkDocument(curriculum, { text: S1, schoolLevel: '대학교' })).toThrow(CurriculumInputError);
  });

  it('같은 코드가 세 번 나오면 duplicate_code info 와 줄 번호', () => {
    const text = `${S1}\n\n${S1}\n[9과12-01]`;
    const result = checkDocument(curriculum, { text });
    const duplicate = result.findings.find((item) => item.kind === 'duplicate_code');
    expect(duplicate).toMatchObject({ severity: 'info', code: '[9과12-01]', lines: [1, 3, 4] });
    expect(result.summary).toMatchObject({ codesFound: 3, uniqueCodes: 1, infos: 1 });
  });
});

describe('checkDocument: 빠진 성취기준 (coverage)', () => {
  it('과목의 성취기준 중 글에 없는 것을 영역별로 준다', () => {
    const text = `${S1}\n[9과12-02] 식물의 호흡과 광합성의 관계를 이해하고, 호흡과 광합성 과정에서 출입하는 에너지와 물질의 변화를 분석할 수 있다.`;
    const result = checkDocument(curriculum, { text, subject: '과학', schoolLevel: '중학교', coverage: true });
    const subject = curriculum.findSubjects('과학', { schoolLevel: 'middle' })[0]!;
    expect(result.coverage).toMatchObject({ subjectId: subject.id, covered: 2, total: subject.standardCount });
    const missing = result.coverage!.missingByArea.flatMap((area) => area.codes);
    expect(missing).toHaveLength(subject.standardCount - 2);
    expect(missing).not.toContain('[9과12-01]');
  });

  it('과목이 없거나 여럿이면 입력 오류', () => {
    expect(() => checkDocument(curriculum, { text: S1, coverage: true })).toThrow(/coverage 에는 과목 하나가 필요합니다/);
    expect(() => checkDocument(curriculum, { text: S1, subject: '과학', coverage: true })).toThrow(/coverage 에는 과목 하나가 필요합니다/);
  });

  it('coverage 를 안 켜면 coverage 블록이 없다', () => {
    expect(checkDocument(curriculum, { text: S1 }).coverage).toBeUndefined();
  });
});

describe('checkDocument: 입력 상한과 결정성', () => {
  it('6만 자를 넘으면 입력 오류', () => {
    expect(MAX_DOCUMENT_TEXT_CHARS).toBe(60_000);
    expect(() => checkDocument(curriculum, { text: 'a'.repeat(60_001) })).toThrow(CurriculumInputError);
    expect(() => checkDocument(curriculum, { text: 'a'.repeat(60_000) })).not.toThrow();
  });

  it('같은 입력은 같은 결과', () => {
    const text = `${S1}\n[9과99-01]\n[9과12-03] 광합성 산물을 저장한다.`;
    expect(checkDocument(curriculum, { text })).toEqual(checkDocument(curriculum, { text }));
  });
});

describe('diffWords', () => {
  it('바뀐 낱말만 removed·added 로 보인다', () => {
    expect(diffWords('가 나 다', '가 라 다')).toEqual([
      { op: 'same', text: '가' }, { op: 'removed', text: '나' }, { op: 'added', text: '라' }, { op: 'same', text: '다' },
    ]);
  });

  it('연속한 같은 op 는 합친다', () => {
    expect(diffWords('가 나 다 라', '가 마 바 라')).toEqual([
      { op: 'same', text: '가' }, { op: 'removed', text: '나 다' }, { op: 'added', text: '마 바' }, { op: 'same', text: '라' },
    ]);
  });
});
