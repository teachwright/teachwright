import { describe, expect, it } from 'vitest';
import { fileURLToPath } from 'node:url';
import { checkDocument, findLevelEvidence, loadCurriculum } from '../src/index.js';

const curriculum = loadCurriculum({ dataDir: fileURLToPath(new URL('../../../data', import.meta.url)) });

/** 예전 과목 id → 지금 과목 id. 교과(군) 이름만 바뀐 것은 대표만 적는다. */
const FORMER_IDS: Array<[string, string[]]> = [
  ['elementary:사회:사회(4학년)', ['elementary:사회:사회']],
  ['elementary:사회:사회(5~6학년)', ['elementary:사회:사회']],
  ['elementary:실과:실과(초등 5~6학년)', ['elementary:실과:실과']],
  ['middle:기술·가정:기술·가정(중학교 공통)', ['middle:기술·가정:기술·가정']],
  ['middle:정보:정보(중학교 공통)', ['middle:정보:정보']],
  ['high:과학:유전', ['high:과학:생물의 유전']],
  ['high:국어:공통국어1, 공통국어2', ['high:국어:공통국어1', 'high:국어:공통국어2']],
  ['high:수학:공통수학1, 공통수학2', ['high:수학:공통수학1', 'high:수학:공통수학2']],
  ['high:수학:기본수학1, 기본수학2', ['high:수학:기본수학1', 'high:수학:기본수학2']],
  ['high:영어:공통영어1·2', ['high:영어:공통영어1', 'high:영어:공통영어2']],
  ['high:영어:기본영어1·2', ['high:영어:기본영어1', 'high:영어:기본영어2']],
  ['high:기술·가정:기술·가정(고등 일반선택)', ['high:기술·가정:기술·가정']],
  ['high:기술·가정:로봇과 공학세계(진로선택)', ['high:기술·가정:로봇과 공학세계']],
  ['high:기술·가정:생활과학 탐구(진로선택)', ['high:기술·가정:생활과학 탐구']],
  ['high:기술·가정:생애 설계와 자립(융합선택)', ['high:기술·가정:생애 설계와 자립']],
  ['high:기술·가정:아동발달과 부모(융합선택)', ['high:기술·가정:아동발달과 부모']],
  ['high:기술·가정:지식 재산 일반(융합선택)', ['high:기술·가정:지식 재산 일반']],
  ['high:기술·가정:창의 공학 설계(융합선택)', ['high:기술·가정:창의 공학 설계']],
  ['high:정보:정보(고등 일반선택)', ['high:정보:정보']],
  ['high:정보:데이터 과학(진로선택)', ['high:정보:데이터 과학']],
  ['high:정보:인공지능 기초(진로선택)', ['high:정보:인공지능 기초']],
  ['high:정보:소프트웨어와 생활(융합선택)', ['high:정보:소프트웨어와 생활']],
  ['high:과학계열전문:고급 물리학', ['high:과학 계열:고급 물리학']],
  ['high:체육계열전문:육상', ['high:체육 계열:육상']],
  ['high:예술계열전문:음악 이론', ['high:예술 계열:음악 이론']],
  ['high:외국어계열전문:심화 영어Ⅰ', ['high:외국어 계열:심화 영어Ⅰ']],
  ['high:국제계열전문:국제 경제', ['high:국제 계열:국제 경제']],
  ['elementary:통합교과:바른 생활', ['elementary:바른 생활:바른 생활']],
  ['middle:교양:환경', ['middle:선택:환경']],
];

describe('예전 과목 이름과 id', () => {
  it.each(FORMER_IDS)('예전 id %s 로 지금 과목을 찾는다', (former, now) => {
    expect(curriculum.findSubjects(former).map((subject) => subject.id)).toEqual(now);
    expect(curriculum.getSubject(former)?.subject.id).toBe(now.length === 1 ? now[0] : undefined);
  });

  it.each(FORMER_IDS)('%s 의 예전 이름으로 물어도 그 과목이 나온다', (former, now) => {
    const [level = '', , name = ''] = former.split(':');
    const found = curriculum.findSubjects(name, { schoolLevel: level }).map((subject) => subject.id);
    expect(found).toEqual(expect.arrayContaining(now));
    const hits = curriculum.search(name, { schoolLevel: level, limit: 50 });
    expect(hits.hits.some((hit) => now.includes(hit.standard.subjectId)), name).toBe(true);
  });

  it('예전 교과(군) 이름을 조건으로 받는다', () => {
    const count = (subjectGroup: string, schoolLevel?: string) => curriculum.listSubjects({ subjectGroup, ...(schoolLevel ? { schoolLevel } : {}) }).length;
    expect(['과학계열전문', '체육계열전문', '예술계열전문', '외국어계열전문', '국제계열전문', '통합교과'].map((name) => count(name))).toEqual([15, 13, 49, 48, 11, 3]);
    expect([count('교양', 'middle'), count('선택', 'middle'), count('교양'), count('교양', 'high')]).toEqual([3, 3, 13, 10]);
    expect(curriculum.search('운동', { subjectGroup: '체육계열전문' }).total).toBe(curriculum.search('운동', { subjectGroup: '체육 계열' }).total);
  });

  it('예전 교양은 학년(군)이나 구분만 함께 주어도 중학교 과목을 찾고, 다른 교과를 섞지 않는다', () => {
    expect(curriculum.listSubjects({ subjectGroup: '교양', gradeGroup: '중1-3' }).map((subject) => subject.name).sort()).toEqual(['보건', '진로와 직업', '환경']);
    expect(curriculum.search('환경', { subjectGroup: '교양', gradeGroup: '중1-3' }).total).toBeGreaterThan(0);
    expect(new Set(curriculum.listSubjects({ subjectGroup: '교양' }).map((subject) => subject.subjectGroup))).toEqual(new Set(['교양', '선택']));
  });

  it.each([['공통수학1', '공통수학2'], ['공통국어1', '공통국어2'], ['공통영어1', '공통영어2'], ['기본수학1', '기본수학2'], ['기본영어1', '기본영어2']])('나뉜 과목 %s 와 %s 는 서로의 검색에 섞이지 않는다', (first, second) => {
    for (const expand of [false, true]) {
      const names = (query: string) => new Set(curriculum.search(query, { limit: 50, expand }).hits.filter((hit) => hit.matchedIn.includes('subject')).map((hit) => hit.standard.subject)); // 해설이 옆 과목을 말하는 것은 원문대로다
      expect(names(first).has(second)).toBe(false);
      expect(names(second).has(first)).toBe(false);
    }
  });

  it.each([
    ['9정01-01', '정보(중학교 공통)'], ['9정01-01', 'middle:정보:정보(중학교 공통)'], ['12유전01-01', '유전'],
    ['10공수1-01-01', '공통수학1, 공통수학2'], ['10공영1-01-01', '공통영어1·2'], ['4사01-01', '사회(4학년)'],
  ])('코드 %s 에 예전 과목 %s 을 붙여도 받는다', (code, subject) => {
    expect(curriculum.getStandard(`${code}|${subject}`)).toHaveLength(1);
    expect(findLevelEvidence(curriculum, { code, subject, evidence: '스스로 설명할 수 있다.' }).code).toContain(code);
  });

  it('다른 과목의 예전 이름은 받지 않는다', () => {
    expect(curriculum.getStandard('9정01-01|정보(고등 일반선택)')).toEqual([]);
  });

  it('나뉜 예전 이름으로 빠진 성취기준을 물으면 고를 과목 id 를 알려 준다', () => {
    expect(() => checkDocument(curriculum, { text: '[10공수1-01-01]', subject: '공통수학1, 공통수학2', coverage: true })).toThrow('high:수학:공통수학1, high:수학:공통수학2');
  });

  it.each([['초1-2', '초등학교 1~2학년'], ['초3-4', '초등학교 3~4학년'], ['초5-6', '초등학교 5~6학년'], ['중1-3', '중학교 1~3학년'], ['고공통', '고등학교 공통 과목'], ['고선택', '고등학교 선택 과목']])('예전 학년(군) %s 는 %s 와 같은 답을 준다', (former, now) => {
    expect(curriculum.listSubjects({ gradeGroup: former })).toEqual(curriculum.listSubjects({ gradeGroup: now }));
    const { hits, total } = curriculum.search('이해', { gradeGroup: former });
    expect(total).toBeGreaterThan(0);
    expect(new Set(hits.map((hit) => hit.standard.gradeGroup))).toEqual(new Set([now]));
  });

  it('데이터의 과목 이름과 id 에는 예전 이름이 남아 있지 않다', () => {
    const subjects = curriculum.listSubjects();
    const ids = new Set(subjects.map((subject) => subject.id));
    expect(FORMER_IDS.filter(([former]) => ids.has(former))).toEqual([]);
    expect(subjects.filter((subject) => /[()]|\d[·,]|계열전문|통합교과/.test(subject.id))).toEqual([]);
  });
});
