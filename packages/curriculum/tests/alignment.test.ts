import { beforeAll, describe, expect, it } from 'vitest';

import {
  Curriculum, CurriculumInputError, MAX_ALIGNMENT_CODES, MAX_ALIGNMENT_TEXT_CHARS, checkAlignment, extractKeywords, findVerbs, loadCurriculum,
  statementVerbs, verbTableView,
} from '../src/index.js';
import { PairFilter } from '../src/text.js';

let curriculum: Curriculum;
/** 성취수준(선택 묶음) 없이 만든 엔진. 원격 Worker 와 같은 조건이다. */
let withoutLevels: Curriculum;
beforeAll(() => {
  curriculum = loadCurriculum();
  withoutLevels = loadCurriculum({ achievementLevels: false });
});

const ALIGNED_LESSON = `[10한사1-01-03] 조선의 성립과 정치 운영의 변화를 파악한다.
학습 목표: 조선의 성립 과정과 유교적 통치 체제의 정비를 설명할 수 있다.
활동 1. 조선 건국에 참여한 세력을 정리한다.
활동 2. 사림의 성장과 붕당 정치 운영의 변화를 연표로 정리하고 발표한다.`;

const signalTypes = (signals: Array<{ type: string }>): string[] => signals.map((signal) => signal.type);

describe('핵심 낱말 뽑기 (extractKeywords)', () => {
  it('조사와 어미를 떼고 흔한 말을 뺀 두 글자 이상 낱말을 남긴다', () => {
    expect(extractKeywords('조선의 성립과 정치 운영의 변화를 파악한다.')).toEqual(['조선', '성립', '정치', '운영', '변화', '파악']);
    expect(extractKeywords('과학적 탐구 방법을 다양한 사례를 통해 살펴본다.')).toEqual(['과학', '탐구']);
  });

  it('인지 수준 동사는 서술어로 쓰였을 때만 뺀다', () => {
    const stems = new Set(['파악', '분석']);
    expect(extractKeywords('변화를 파악한다.', stems)).toEqual(['변화']);
    expect(extractKeywords('자료 분석을 바탕으로 변화를 파악한다.', stems)).toEqual(['자료', '분석', '변화']);
  });

  it('받침 규칙으로 조사와 낱말의 끝 글자를 가른다', () => {
    // 국가·효과·차이·마을의 끝 글자는 앞 글자의 받침과 맞지 않아 조사가 아니다.
    expect(extractKeywords('국가 효과 차이 마을 민주주의')).toEqual(['국가', '효과', '차이', '마을', '민주주의']);
    expect(extractKeywords('국가의 효과가 차이를 마을은 민주주의의')).toEqual(['국가', '효과', '차이', '마을', '민주주의']);
    // 한 글자 낱말(수, 삶)에 조사가 붙은 것은 핵심 낱말로 보지 않는다.
    expect(extractKeywords('큰 수의 필요성과 삶과 비판적으로')).toEqual(['필요성', '비판']);
  });
});

describe('인지 수준 동사 표', () => {
  it('해석(interpretation)임을 밝히고 세 묶음으로 나눈다', () => {
    const table = verbTableView();
    expect(table.origin).toBe('interpretation');
    expect(table.note).toContain('고시가 정한 분류가 아니라');
    expect(table.groups.low.verbs).toEqual(expect.arrayContaining(['파악하다', '이해하다', '설명하다', '쓰다', '고르다']));
    expect(table.groups.mid.verbs).toEqual(expect.arrayContaining(['분석하다', '비교하다', '탐구하다']));
    expect(table.groups.high.verbs).toEqual(expect.arrayContaining(['평가하다', '설계하다', '제안하다']));
  });

  it('성취기준의 끝 동사를 찾고, 표에 없는 끝 동사는 null 로 둔다', () => {
    expect(statementVerbs('조선의 성립과 정치 운영의 변화를 파악한다.').final).toEqual({ verb: '파악하다', level: 'low' });
    expect(statementVerbs('자료를 비교⋅분석한다.')).toMatchObject({ final: { verb: '분석하다', level: 'mid' }, ending: '비교·분석한다' });
    expect(statementVerbs('해결 방안을 제안할 수 있다.')).toMatchObject({ final: { verb: '제안하다', level: 'high' }, ending: '제안할 수 있다' });
    expect(statementVerbs('넓이를 구할 수 있다.').final).toEqual({ verb: '구하다', level: 'mid' });
    // 끝 동사가 표에 없으면(듣는다) 앞의 동사(추론)를 끝 동사로 삼지 않는다.
    expect(statementVerbs('화자의 의도와 관점을 추론하며 듣는다.')).toMatchObject({ final: null, others: [{ verb: '추론하다', level: 'mid' }] });
    expect(statementVerbs('공동체 활동에 적극적으로 참여한다.').final).toBeNull();
  });

  it('글에서 활동·문항 동사를 찾되, 동사가 아닌 쓰임은 세지 않는다', () => {
    const verbs = findVerbs('1. 건국 세력을 쓰시오. 2. 옳은 것을 고르시오. 사료 분석 활동을 한다. 훈민정음 창제의 의의를 평가해 보자.');
    expect(verbs.map((item) => [item.verb, item.level])).toEqual([['쓰다', 'low'], ['고르다', 'low'], ['분석하다', 'mid'], ['평가하다', 'high']]);
    // "수행평가 과제", "비교적", "연구한다"는 평가·비교·구하다로 세지 않는다.
    expect(findVerbs('수행평가 과제 안내. 비교적 쉬운 문제. 원인을 연구한다.')).toEqual([]);
  });
});

describe('PairFilter', () => {
  it('글에 없는 2-gram 이 든 말은 없다고 답하고, 있는 말은 있을 수 있다고 답한다', () => {
    const filter = new PairFilter('조선의성립과정치운영');
    expect(filter.mayContain('정치')).toBe(true);
    expect(filter.mayContain('성립과정')).toBe(true);
    expect(filter.mayContain('광합성')).toBe(false);
  });
});

describe('checkAlignment', () => {
  it('정상 정렬: 성취기준 내용과 동사 수준이 맞으면 확인할 신호가 없다', () => {
    const result = checkAlignment(curriculum, { text: ALIGNED_LESSON, kind: 'lesson' });
    expect(result.summary).toMatchObject({ standardsChecked: 1, unknownCodes: 0, signalCount: 0 });
    expect(result.codes).toMatchObject({ usedFrom: 'text', used: ['[10한사1-01-03]'] });
    const [standard] = result.standards;
    expect(standard).toMatchObject({ code: '[10한사1-01-03]', status: 'found', standard: { subject: '한국사1', schoolLevel: '고등학교', origin: 'official' } });
    expect(standard!.content!.statement).toMatchObject({ total: 5, matchedCount: 5, ratio: 1, missing: [] });
    expect(standard!.content!.explanation!.missing).toEqual(expect.arrayContaining(['왜란', '호란']));
    expect(standard!.verbs).toMatchObject({ ending: '파악한다', final: { level: 'low', levelLabel: '낮음' }, comparison: 'ok' });
    expect(result.notice).toContain('참고용 신호');
    expect(result.notice).toContain('판단은 교사가 합니다');
    expect(result.method).toMatchObject({ deterministic: true, origin: 'interpretation' });
    expect(result.verbTable.origin).toBe('interpretation');
    expect(result.limits.length).toBeGreaterThan(3);
  });

  it('같은 입력에는 같은 결과를 낸다 (결정적)', () => {
    const input = { text: ALIGNED_LESSON, kind: 'lesson' as const };
    expect(checkAlignment(curriculum, input)).toEqual(checkAlignment(curriculum, input));
  });

  it('사슬 위쪽: 영역과 이어진 핵심 아이디어를 알려 준다 (한국사는 과목 전체 연결)', () => {
    const result = checkAlignment(curriculum, { text: ALIGNED_LESSON });
    expect(result.standards[0]!.upstream).toMatchObject({ area: '근대 이전 한국사의 이해', coreIdeaLink: 'subject', linkOrigin: 'interpretation' });
    expect(result.standards[0]!.upstream!.coreIdeaIds).toHaveLength(4);
    expect(result.coreIdeas.map((idea) => idea.statement)).toContain('한국사는 국제 질서의 변동과 맞물려 변화하였다.');
    expect(result.coreIdeas.every((idea) => idea.origin === 'official')).toBe(true);
  });

  it('핵심 아이디어 연결이 없으면 오류가 아니라 "연결 데이터 없음"으로 알린다', () => {
    const fake = Object.create(curriculum) as Curriculum;
    fake.coreIdeasForStandard = () => ({ link: 'none', coreIdeas: [] });
    const result = checkAlignment(fake, { text: ALIGNED_LESSON });
    const signal = result.standards[0]!.signals.find((item) => item.type === 'noCoreIdeaLink');
    expect(signal).toMatchObject({ severity: 'info' });
    expect(signal!.message).toContain('연결 데이터 없음');
    expect(result.summary.signalCount).toBe(0);
  });

  it('내용이 빠진 예: 성취기준 낱말이 글에 거의 없으면 신호와 빠진 낱말을 준다', () => {
    const text = '학습 목표: 식물의 광합성 과정을 설명할 수 있다. 활동: 잎의 구조를 관찰하고 정리한다.';
    const result = checkAlignment(curriculum, { text, codes: ['10한사1-01-03'], kind: 'lesson' });
    const [standard] = result.standards;
    expect(signalTypes(standard!.signals)).toContain('contentNotVisible');
    expect(standard!.content!.statement).toMatchObject({ matchedCount: 0, ratio: 0, missing: ['조선', '성립', '정치', '운영', '변화'] });
    expect(standard!.signals.find((item) => item.type === 'contentNotVisible')!.message).toContain('다른 표현으로 다뤘다면');
    expect(result.suggestions.join(' ')).toContain('빠진 낱말');
    // 인자로 준 코드가 글에 적혀 있지 않은 것은 알림(info)이다.
    expect(result.codes.requestedNotInText).toEqual(['10한사1-01-03']);
    expect(result.documentSignals.find((item) => item.type === 'requestedCodeNotInText')).toMatchObject({ severity: 'info' });
  });

  it('동사 수준 불일치: 성취기준은 "분석"인데 글의 과제가 "쓰시오·고르시오"뿐이면 조심스럽게 알린다', () => {
    const items = `[10한사1-02-03] 근대 이전 사회 구조와 신분제 문항
1. 고려 시대 신분 가운데 향리가 속한 신분을 쓰시오.
2. 조선 시대 사회 구조와 신분제에 대한 설명으로 옳은 것을 고르시오.`;
    const result = checkAlignment(curriculum, { text: items, kind: 'items' });
    const [standard] = result.standards;
    expect(standard!.verbs).toMatchObject({ ending: '분석한다', final: { verb: '분석하다', level: 'mid' }, comparison: 'documentLower' });
    expect(result.documentVerbs).toMatchObject({ highestLevel: 'low', highestLabel: '낮음' });
    const signal = standard!.signals.find((item) => item.type === 'verbLevelLower');
    expect(signal!.message).toContain("'분석한다'(중간 묶음)");
    expect(signal!.message).toContain('낮음 묶음까지');
    expect(signal!.message).toContain('실제 과제가 요구하는 사고 수준은 다를 수 있습니다');
    expect(signalTypes(standard!.signals)).not.toContain('contentNotVisible');

    const better = checkAlignment(curriculum, { text: `${items}\n3. 두 사료를 근거로 고려와 조선의 신분제를 비교하여 분석하시오.`, kind: 'items' });
    expect(better.standards[0]!.verbs!.comparison).toBe('ok');
    expect(better.summary.signalCount).toBe(0);
  });

  it('동사 비교를 못 할 때는 신호 대신 알림으로 둔다 (과잉 판정 피하기)', () => {
    // 성취기준 문장을 옮겨 적기만 한 글: 옮긴 문장의 동사는 과제 동사로 세지 않는다.
    const quoted = checkAlignment(curriculum, { text: '[10한사1-02-03] 근대 이전 사회 구조를 신분제를 중심으로 분석한다.' });
    expect(quoted.documentVerbs.found).toEqual([]);
    expect(quoted.standards[0]!.verbs!.comparison).toBe('notCompared');
    expect(quoted.standards[0]!.signals.find((item) => item.type === 'noDocumentVerbs')).toMatchObject({ severity: 'info' });
    expect(signalTypes(quoted.standards[0]!.signals)).not.toContain('verbLevelLower');
    expect(quoted.standards[0]!.verbs!.origin).toBe('interpretation');
  });

  it('성취기준 문장을 옮겨 적기만 하고 다른 내용을 다루면 내용 신호가 난다 (옮긴 문장은 빼고 본다)', () => {
    const text = '학습 목표: 조선의 성립과 정치 운영의 변화를 파악한다.\n활동: 오늘은 축구 경기 규칙을 배우고 운동장에서 달리기를 합니다.';
    const result = checkAlignment(curriculum, { text, codes: ['[10한사1-01-03]'] });
    expect(result.standards[0]!.content!.statement).toMatchObject({ matchedCount: 0, ratio: 0 });
    const signal = result.standards[0]!.signals.find((item) => item.type === 'contentNotVisible');
    expect(signal!.message).toContain('그대로 옮겨 적은 부분은 빼고');
    expect(result.limits.join(' ')).toContain('그대로 옮겨 적은 부분은 빼고');
    // 옮겨 적은 문장 말고 활동에서도 다루면 신호가 없다.
    const covered = checkAlignment(curriculum, { text: `${text}\n활동 2: 조선의 성립 과정과 정치 운영의 변화를 연표로 정리한다.`, codes: ['[10한사1-01-03]'] });
    expect(covered.standards[0]!.content!.statement.ratio).toBe(1);
    // 해설 문장을 그대로 옮긴 것도 뺀다.
    const explained = checkAlignment(curriculum, { text: '[10한사1-01-03] 아울러 왜란과 호란의 전개 과정 및 역사적 의미를 파악한다. 활동: 축구를 한다.' });
    expect(explained.standards[0]!.content!.explanation!.matched).not.toContain('왜란');
  });

  it('옮겨 적은 성취기준은 마침표가 빠지거나 줄바꿈·띄어쓰기가 달라도 빼고 본다', () => {
    const statement = '근대 이전 국제 관계와 대외 교류의 시대적 특징을 비교한다.';
    const variants = [statement, statement.replace(/\.$/, ''), statement.replace(' ', '\n'), statement.replace(/ /g, '  '), statement.replace('관계와', '관계와,')];
    for (const quoted of variants) {
      const result = checkAlignment(curriculum, { text: `[10한사1-02-01] 목표: ${quoted}\n문항: 빈칸을 채우시오.`, kind: 'items' });
      expect(result.documentVerbs.found.map((item) => item.verb), quoted).toEqual(['채우다']);
      expect(result.standards[0]!.verbs!.comparison, quoted).toBe('documentLower');
      expect(signalTypes(result.standards[0]!.signals), quoted).toEqual(expect.arrayContaining(['verbLevelLower', 'contentNotVisible']));
    }
  });

  it('코드 섞임: 학교급이나 과목이 다른 성취기준이 한 문서에 있으면 알린다', () => {
    const levels = checkAlignment(curriculum, { text: ALIGNED_LESSON, codes: ['[10한사1-01-03]', '[9과01-01]'] });
    expect(signalTypes(levels.documentSignals)).toContain('mixedSchoolLevels');
    const subjects = checkAlignment(curriculum, { text: ALIGNED_LESSON, codes: ['[10한사1-01-03]', '[10통사1-01-01]'] });
    expect(signalTypes(subjects.documentSignals)).toContain('mixedSubjects');
    expect(subjects.documentSignals.find((item) => item.type === 'mixedSubjects')!.message).toContain('융합 수업으로 의도한 것이면');
    const same = checkAlignment(curriculum, { text: ALIGNED_LESSON, codes: ['[10한사1-01-03]', '[10한사1-01-04]'] });
    expect(signalTypes(same.documentSignals)).not.toEqual(expect.arrayContaining(['mixedSubjects']));
  });

  it('없는 코드: 지어내지 말라는 신호와 비슷한 코드를 준다', () => {
    const result = checkAlignment(curriculum, { text: ALIGNED_LESSON, codes: ['[10한사1-01-99]', '[10한사1-01-03]'] });
    expect(result.summary).toMatchObject({ standardsChecked: 1, unknownCodes: 1 });
    expect(result.standards[0]).toMatchObject({ code: '[10한사1-01-99]', status: 'unknownCode' });
    expect(result.standards[0]!.similarCodes).toContain('[10한사1-01-01]');
    expect(result.standards[0]!.signals[0]!.message).toContain('지어내지 마세요');
    expect(result.standards[0]!.content).toBeUndefined();
  });

  it('두 과목에 쓰이는 코드는 둘 다 점검하고 과목을 정해 달라고 알린다', () => {
    const text = '[12스문01-01] 스포츠 문화 수업';
    const result = checkAlignment(curriculum, { text });
    expect(result.standards).toHaveLength(2);
    expect(result.standards.every((item) => signalTypes(item.signals).includes('ambiguousCode'))).toBe(true);
    const subject = result.standards[0]!.standard!.subject;
    const chosen = checkAlignment(curriculum, { text, codes: [`[12스문01-01]|${subject}`] });
    expect(chosen.standards).toHaveLength(1);
    expect(signalTypes(chosen.standards[0]!.signals)).not.toContain('ambiguousCode');
    expect(chosen.codes.requestedNotInText).toEqual([]);
  });

  it('글 속 코드 자동 추출: 대괄호가 있으면 없는 코드도 잡고, 대괄호가 없으면 실제 코드만 잡는다', () => {
    const text = '성취기준 [10한사1-01-03], 9과01-01, ［10한사1-09-99］ 을 다룬다. 2학기01-15 일정. 다시 [10한사1-01-03].';
    const result = checkAlignment(curriculum, { text });
    expect(result.codes).toMatchObject({ usedFrom: 'text', used: ['[10한사1-01-03]', '[9과01-01]', '[10한사1-09-99]'], inTextNotRequested: [] });
    expect(result.summary.unknownCodes).toBe(1);
  });

  it('글에 적힌 코드와 codes 인자의 차이를 양쪽 다 알려 준다', () => {
    const result = checkAlignment(curriculum, { text: `${ALIGNED_LESSON}\n관련: [10한사1-01-04]`, codes: ['10한사1-01-03', '10한사1-02-01'] });
    expect(result.codes).toMatchObject({ usedFrom: 'argument', inTextNotRequested: ['[10한사1-01-04]'], requestedNotInText: ['10한사1-02-01'] });
    expect(result.documentSignals.find((item) => item.type === 'codeInTextNotRequested')).toMatchObject({ severity: 'check' });
    expect(result.standards.map((item) => item.code)).toEqual(['[10한사1-01-03]', '[10한사1-02-01]']);
  });

  it('상한 초과와 빈 입력은 한국어로 거절한다', () => {
    expect(() => checkAlignment(curriculum, { text: '가'.repeat(MAX_ALIGNMENT_TEXT_CHARS + 1), codes: ['9과01-01'] })).toThrow(CurriculumInputError);
    expect(() => checkAlignment(curriculum, { text: '가'.repeat(MAX_ALIGNMENT_TEXT_CHARS + 1), codes: ['9과01-01'] })).toThrow(/글이 너무 깁니다.*최대 20,000자/);
    expect(() => checkAlignment(curriculum, { text: '가'.repeat(MAX_ALIGNMENT_TEXT_CHARS), codes: ['9과01-01'] })).not.toThrow();
    const tooMany = Array.from({ length: MAX_ALIGNMENT_CODES + 1 }, (_, index) => `9과01-${String(index + 1).padStart(2, '0')}`);
    expect(() => checkAlignment(curriculum, { text: '글', codes: tooMany })).toThrow(/코드가 너무 많습니다 \(11개, 최대 10개\)/);
    expect(() => checkAlignment(curriculum, { text: '   ' })).toThrow(/비어 있습니다/);
    expect(() => checkAlignment(curriculum, { text: '코드가 없는 글입니다.' })).toThrow(/성취기준 코드를 찾지 못했습니다/);
  });

  it('글 속 코드가 열 개를 넘으면 앞의 열 개만 점검하고 알린다', () => {
    const codes = curriculum.getSubject('high:사회:한국사1')!.areas.flatMap((area) => area.standards).map((standard) => standard.code);
    expect(codes.length).toBeGreaterThan(MAX_ALIGNMENT_CODES);
    const result = checkAlignment(curriculum, { text: codes.join(' ') });
    expect(result.codes).toMatchObject({ truncatedTo: MAX_ALIGNMENT_CODES });
    expect(result.codes.used).toHaveLength(MAX_ALIGNMENT_CODES);
    expect(result.codes.foundInText).toHaveLength(codes.length);
    expect(signalTypes(result.documentSignals)).toContain('tooManyCodesInText');
  });

  it('병적인 입력: 대괄호 코드가 수천 개여도 목록과 답 크기, 시간이 묶인다', () => {
    let fake = '';
    for (let index = 0; fake.length < 19_980; index += 1) fake += `[1가${String(Math.floor(index / 100) % 100).padStart(2, '0')}-${String(index % 100).padStart(2, '0')}] `;
    const withCodes = checkAlignment(curriculum, { text: fake.slice(0, 19_990), codes: ['[10한사1-01-03]'] });
    expect(withCodes.codes).toMatchObject({ foundInTextCount: 30, inTextNotRequestedCount: 30, textScanStopped: true, requestedNotInText: [] });
    expect(withCodes.codes.foundInText).toHaveLength(20);
    expect(withCodes.codes.inTextNotRequested).toHaveLength(20);
    const message = withCodes.documentSignals.find((item) => item.type === 'codeInTextNotRequested')!.message;
    expect(message).toContain('30개 이상');
    expect(message).not.toContain('[1가');
    expect(signalTypes(withCodes.documentSignals)).toContain('textCodeScanStopped');
    expect(JSON.stringify(withCodes, null, 2).length).toBeLessThan(12_000);

    const fromText = checkAlignment(curriculum, { text: fake.slice(0, 19_990) });
    expect(fromText.codes).toMatchObject({ usedFrom: 'text', truncatedTo: 10, foundInTextCount: 30, textScanStopped: true });
    expect(fromText.summary.unknownCodes).toBe(10);
    expect(JSON.stringify(fromText, null, 2).length).toBeLessThan(12_000);

    // 실제 코드 4,440개를 이어 붙인 글: 30개까지만 찾고 앞의 10개만 점검한다.
    const all = curriculum.listSubjects().flatMap((subject) => curriculum.getSubject(subject.id)!.areas.flatMap((area) => area.standards.map((standard) => standard.code)));
    const real = [...new Set(all)].join(' ').slice(0, 19_990);
    checkAlignment(curriculum, { text: real });
    // 한 번 잰 벽시계 값은 다른 시험 파일과 CPU 를 다툴 때 흔들리므로, CPU 시간으로 다섯 번 재어 가운데 값을 본다.
    const times: number[] = [];
    let result = checkAlignment(curriculum, { text: real, kind: 'rubric' });
    for (let run = 0; run < 5; run += 1) {
      const started = process.cpuUsage();
      result = checkAlignment(curriculum, { text: real, kind: 'rubric' });
      const used = process.cpuUsage(started);
      times.push((used.user + used.system) / 1000);
    }
    const elapsed = times.sort((x, y) => x - y)[2]!;
    expect(result.codes).toMatchObject({ foundInTextCount: 30, textScanStopped: true });
    expect(result.standards).toHaveLength(10);
    expect(JSON.stringify(result, null, 2).length).toBeLessThan(40_000);
    // 이 PC 에서 약 2 ms. 느린 시험 기계에서도 흔들리지 않게 넉넉히 잡되, 예전(코드마다 조회, 15 ms 이상)으로 돌아가면 걸리게 한다.
    expect(elapsed).toBeLessThan(40);
  });

  it('같은 코드가 수천 번 나오는 글도 한 번만 센다', () => {
    const result = checkAlignment(curriculum, { text: '[10한사1-01-03] '.repeat(1200) });
    expect(result.codes).toMatchObject({ used: ['[10한사1-01-03]'], foundInTextCount: 1 });
    expect(result.codes.textScanStopped).toBeUndefined();
  });

  it('가장 큰 입력(2만 자, 코드 10개, 루브릭)에서도 답이 4만 자를 넘지 않는다', () => {
    const codes = curriculum.getSubject('high:사회:한국사1')!.areas.flatMap((area) => area.standards).map((standard) => standard.code).slice(0, MAX_ALIGNMENT_CODES);
    const text = `${ALIGNED_LESSON}\n`.repeat(200).slice(0, MAX_ALIGNMENT_TEXT_CHARS);
    const result = checkAlignment(curriculum, { text, codes, kind: 'rubric' });
    expect(result.standards).toHaveLength(MAX_ALIGNMENT_CODES);
    expect(JSON.stringify(result, null, 2).length).toBeLessThan(40_000);
  });
});

describe('checkAlignment 성취수준 점검 (f)', () => {
  const RUBRIC_WITHOUT_LEVELS = '[10한사1-01-03] 채점 기준: 조선의 성립과 정치 운영의 변화를 서술하였는가.';
  const RUBRIC_WITH_LEVELS = `[10한사1-01-03] 채점 기준
A: 조선의 성립과 정치 운영의 변화를 역사적 맥락에서 종합적으로 파악하여 설명한다.
B: 조선의 성립과 정치 운영의 변화를 설명한다.
C: 조선의 성립과 정치 운영의 변화를 부분적으로 설명한다.`;

  it('성취수준 데이터가 있고 kind 가 rubric 이면 수준 구분이 보이는지 본다', () => {
    const without = checkAlignment(curriculum, { text: RUBRIC_WITHOUT_LEVELS, kind: 'rubric' });
    expect(without.achievementLevelsCheck).toMatchObject({ available: true, checked: true, levelMarkers: { found: false } });
    expect(signalTypes(without.documentSignals)).toContain('rubricNoLevels');
    expect(without.achievementLevelsCheck.source).toMatchObject({ publisher: '한국교육과정평가원' });

    const withLevels = checkAlignment(curriculum, { text: RUBRIC_WITH_LEVELS, kind: 'rubric' });
    expect(withLevels.achievementLevelsCheck.levelMarkers).toMatchObject({ found: true, scheme: 'A~E', markers: ['A', 'B', 'C'] });
    expect(signalTypes(withLevels.documentSignals)).not.toContain('rubricNoLevels');
    expect(withLevels.standards[0]!.achievementLevels).toMatchObject({ available: true, levelScale: 'ABCDE', levelCount: 5 });
    expect(withLevels.standards[0]!.achievementLevels!.overlap!.matched).toEqual(expect.arrayContaining(['조선', '성립']));
    // 성취수준 진술문 원문은 싣지 않는다 (get_achievement_levels 로 본다).
    expect(JSON.stringify(withLevels.standards[0]!.achievementLevels)).not.toContain('역사적 맥락에서 파악할 수 있다');
  });

  it('"A4 용지", "B5" 같은 말은 수준 표시로 보지 않는다', () => {
    const result = checkAlignment(curriculum, { text: '[10한사1-01-03] 루브릭: A4 용지에 B5 크기로 정리한다', kind: 'rubric' });
    expect(result.achievementLevelsCheck.levelMarkers).toEqual({ found: false, scheme: null, markers: [] });
  });

  it('상·중·하, 우수·보통·미흡, 점수로 나눈 것도 수준 구분으로 본다', () => {
    for (const text of ['[10한사1-01-03] 상: 잘 설명함 / 중: 설명함 / 하: 일부 설명함', '[10한사1-01-03] 우수 보통 미흡', '[10한사1-01-03] 3점 2점 1점']) {
      expect(checkAlignment(curriculum, { text, kind: 'rubric' }).achievementLevelsCheck.levelMarkers!.found, text).toBe(true);
    }
  });

  it('루브릭이 아니면 성취수준이 있는지만 알리고 견주지 않는다', () => {
    const result = checkAlignment(curriculum, { text: RUBRIC_WITHOUT_LEVELS, kind: 'lesson' });
    expect(result.achievementLevelsCheck).toMatchObject({ available: true, checked: false });
    expect(result.achievementLevelsCheck.levelMarkers).toBeUndefined();
    expect(result.standards[0]!.achievementLevels).toMatchObject({ available: true, levelCount: 5 });
    expect(result.standards[0]!.achievementLevels!.overlap).toBeUndefined();
    expect(signalTypes(result.documentSignals)).not.toContain('rubricNoLevels');
  });

  it('성취수준이 없는 성취기준(원 자료에 없는 중학교 생활 독일어)은 없다고 알리고 지어내지 말라고 한다', () => {
    const result = checkAlignment(curriculum, { text: '[9생독05-04] 채점 기준 A B C', kind: 'rubric' });
    expect(result.standards[0]!.achievementLevels).toMatchObject({ available: false });
    expect(result.standards[0]!.achievementLevels!.note).toContain('지어내지 마세요');
  });

  it('성취수준 데이터가 없는 엔진(원격)에서는 (f)를 건너뛰고 그 사실을 밝힌다', () => {
    const result = checkAlignment(withoutLevels, { text: RUBRIC_WITHOUT_LEVELS, kind: 'rubric' });
    expect(result.achievementLevelsCheck).toEqual({
      available: false, checked: false, note: '이 서버에는 성취수준 데이터가 실려 있지 않아 성취수준 점검을 건너뛰었습니다. 성취수준을 지어내지 마세요.',
    });
    expect(result.standards[0]!.achievementLevels).toBeUndefined();
    expect(signalTypes(result.documentSignals)).not.toContain('rubricNoLevels');
    // 성취수준과 무관한 점검은 그대로 한다.
    expect(result.standards[0]!.content!.statement.ratio).toBe(1);
    expect(result.standards[0]!.upstream!.coreIdeaLink).toBe('subject');
  });
});
