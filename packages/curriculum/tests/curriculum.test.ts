import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

import { beforeAll, describe, expect, it } from 'vitest';

import {
  Curriculum, CurriculumDataError, CurriculumInputError, curriculumFromData, listCountries, listVersions, editionOf, loadCurriculum, loadPack,
  normalizeCode, romanHyphenFreeCode, splitTerms, squash,
} from '../src/index.js';

let curriculum: Curriculum;
beforeAll(() => {
  curriculum = loadCurriculum();
});

describe('글자 정규화', () => {
  it('코드에서 대괄호와 공백을 떼고 전각 문자를 바꾼다', () => {
    expect(normalizeCode('[9과01-01]')).toBe('9과01-01');
    expect(normalizeCode(' 9과01-01 ')).toBe('9과01-01');
    expect(normalizeCode('［９과０１－０１］')).toBe('9과01-01');
  });

  it('띄어쓰기와 가운뎃점 차이를 없앤다', () => {
    expect(squash('듣기⋅말하기')).toBe(squash('듣기·말하기'));
    expect(squash('지속 가능')).toBe('지속가능');
    expect(splitTerms('  기후   변화, 기후 ')).toEqual(['기후', '변화']);
  });

  it('문장부호가 붙은 낱말도 나눈다', () => {
    expect(splitTerms('광합성.')).toEqual(['광합성']);
    expect(splitTerms('광합성/호흡')).toEqual(['광합성', '호흡']);
    expect(splitTerms('광합성(명반응)?')).toEqual(['광합성', '명반응']);
    expect(splitTerms('9사(일사)01-01 3.1 운동')).toEqual(['9사(일사)01-01', '3.1', '운동']);
    expect(splitTerms('[9사(일사)01-01]/사회화')).toEqual(['[9사(일사)01-01]', '사회화']);
    expect(splitTerms('[9사(일사)01-01].')).toEqual(['[9사(일사)01-01]']);
  });
});

describe('나라 팩 읽기', () => {
  it('기본으로 한국의 가장 새 판을 읽는다', () => {
    expect(curriculum.country).toBe('kr');
    expect(curriculum.version).toBe('2022');
    expect(listCountries()).toContain('kr');
    expect(listVersions('kr')).toEqual(['2022']);
  });

  it('없는 나라나 판은 쓸 수 있는 값을 알려 주며 거절한다', () => {
    expect(() => loadPack({ country: 'jp' })).toThrow(CurriculumInputError);
    expect(() => loadPack({ country: 'jp' })).toThrow(/쓸 수 있는 나라: kr/);
    expect(() => loadPack({ country: 'kr', version: '2015' })).toThrow(/쓸 수 있는 판: 2022/);
    expect(() => loadPack({ country: 'korea' })).toThrow(/두 글자/);
  });

  it('다른 나라 팩을 같은 형식으로 끼울 수 있다', () => {
    const dataDir = mkdtempSync(join(tmpdir(), 'teachwright-pack-'));
    const dir = join(dataDir, 'zz', '2030');
    mkdirSync(dir, { recursive: true });
    const head = { schemaVersion: 1, frameworkId: 'zz-2030' };
    const source = { book: '별책1', document: null };
    const subject = {
      id: 'middle:Science:Science', type: 'subject', name: 'Science', schoolLevel: 'middle', subjectGroup: 'Science',
      gradeGroups: ['G7'], categories: ['core'], standardCount: 1, areas: [{ name: 'Energy', standardCount: 1 }],
      curriculumVersion: '2030', source, origin: 'official', reviewed: true,
    };
    const standard = {
      id: 'SC.7.1', type: 'standard', code: 'SC.7.1', statement: 'Explain energy transfer.', explanation: null,
      schoolLevel: 'middle', gradeGroup: 'G7', subjectGroup: 'Science', subject: 'Science', subjectId: subject.id,
      category: 'core', area: 'Energy', curriculumVersion: '2030', coreIdeaIds: [], source, origin: 'official', reviewed: true,
    };
    writeFileSync(join(dir, 'framework.json'), JSON.stringify({
      schemaVersion: 1, id: 'zz-2030', type: 'framework', country: 'ZZ', language: 'en', title: 'Test Curriculum 2030',
      curriculumVersion: '2030', scope: 'test', notices: [{ id: 'Notice 1', issuer: 'Ministry', date: null, title: null }],
      sources: [{ id: 's', role: 'standards', name: 'test', version: '1', url: null, license: 'CC0', licenseUrl: null, attribution: 'test 1' }],
      citation: 'Test Curriculum 2030 (Notice 1)', notes: [], schoolLevels: [{ id: 'middle', label: 'Middle school' }],
      gradeGroups: [], categories: ['core'], files: { subjects: 'subjects.json', standards: 'standards.json', coreIdeas: 'core-ideas.json' },
      counts: { standards: 1, subjects: 1, coreIdeas: 0 }, duplicatedCodes: [],
    }));
    writeFileSync(join(dir, 'subjects.json'), JSON.stringify({ ...head, kind: 'subjects', count: 1, items: [subject] }));
    writeFileSync(join(dir, 'standards.json'), JSON.stringify({ ...head, kind: 'standards', count: 1, items: [standard] }));
    writeFileSync(join(dir, 'core-ideas.json'), JSON.stringify({ ...head, kind: 'coreIdeas', count: 0, items: [] }));

    const other = loadCurriculum({ country: 'zz', dataDir });
    expect(other.getStandard('sc.7.1')[0]?.statement).toBe('Explain energy transfer.');
    expect(other.search('energy').total).toBe(1);
    expect(other.citation().notices).toEqual(['Notice 1']);
  });

  it('개수가 맞지 않는 데이터 파일은 읽지 않는다', () => {
    const dataDir = mkdtempSync(join(tmpdir(), 'teachwright-bad-'));
    const dir = join(dataDir, 'zz', '1');
    mkdirSync(dir, { recursive: true });
    writeFileSync(join(dir, 'framework.json'), JSON.stringify({
      schemaVersion: 1, id: 'zz-1', type: 'framework', files: { subjects: 's.json', standards: 's.json', coreIdeas: 's.json' }, counts: {},
    }));
    writeFileSync(join(dir, 's.json'), JSON.stringify({ schemaVersion: 1, frameworkId: 'zz-1', kind: 'subjects', count: 3, items: [] }));
    expect(() => loadPack({ country: 'zz', dataDir })).toThrow(CurriculumDataError);
    writeFileSync(join(dir, 'framework.json'), '{ 깨진 JSON');
    expect(() => loadPack({ country: 'zz', dataDir })).toThrow(/JSON 형식이 아닙니다/);
  });
});

describe('코드로 조회', () => {
  it('대괄호가 있든 없든 같은 성취기준을 찾는다', () => {
    const [found] = curriculum.getStandard('[9과01-01]');
    expect(found?.statement).toBe('과학적 탐구 방법을 이해하고, 일상생활의 문제에 대한 과학적 해결 방안을 제안할 수 있다.');
    expect(found).toMatchObject({ schoolLevel: 'middle', gradeGroup: '중학교 1~3학년', subject: '과학', category: '공통', area: '과학과 인류의 지속가능한 삶' });
    expect(found?.source).toEqual({ book: '별책9', document: '[별책9] 과학과 교육과정' });
    expect(curriculum.getStandard('9과01-01')).toEqual([found]);
  });

  it('두 과목에 쓰인 코드는 둘 다 돌려주고, "코드|과목"으로 하나를 고를 수 있다', () => {
    const both = curriculum.getStandard('[12심독01-01]');
    expect(both.map((item) => item.subject).sort()).toEqual(['심화 독일어', '심화 영어 독해와 작문']);
    expect(both[0]?.statement).not.toBe(both[1]?.statement);
    const one = curriculum.getStandard('[12심독01-01]|심화 독일어');
    expect(one).toHaveLength(1);
    expect(one[0]?.subjectGroup).toBe('제2외국어');
  });

  it('없는 코드는 빈 배열을 주고 비슷한 코드를 제안한다', () => {
    expect(curriculum.getStandard('[9과99-99]')).toEqual([]);
    expect(curriculum.suggestCodes('[9과01-99]')).toContain('[9과01-01]');
    expect(curriculum.suggestCodes('')).toEqual([]);
  });

  it('외국어·국제 계열(다른 고시에서 들여온 과목)은 로마 숫자 뒤 하이픈을 빼거나 넣어 적어도 찾는다', () => {
    expect(romanHyphenFreeCode('[12독회Ⅰ-01-01]')).toBe('12독회i01-01');
    expect(romanHyphenFreeCode('［12독회II－01－01］')).toBe('12독회ii01-01');
    expect(romanHyphenFreeCode('[10한사1-01-01]')).toBe('10한사1-01-01');
    // 성취수준 자료(NCIC 1847~1856)의 꼴 → 고시 원문(별책23)의 꼴
    expect(curriculum.getStandard('[12독회Ⅰ01-01]').map((item) => item.code)).toEqual(['[12독회Ⅰ-01-01]']);
    expect(curriculum.getStandard('12독회II01-01').map((item) => item.code)).toEqual(['[12독회Ⅱ-01-01]']);
    // 거꾸로, 하이픈 없는 영어 계열 코드에 하이픈을 넣어 적어도 찾는다
    expect(curriculum.getStandard('[12심영Ⅰ-01-01]').map((item) => item.code)).toEqual(['[12심영Ⅰ01-01]']);
  });

  it('2022 개정 별책 과목의 하이픈 없는 꼴은 잇지 않고 (2015 개정 영어Ⅰ 코드와 같은 꼴) 맞는 코드를 첫 제안으로 준다', () => {
    expect(curriculum.getStandard('[12영Ⅰ01-01]')).toEqual([]);
    expect(curriculum.getStandard('[12미적Ⅱ02-11]')).toEqual([]);
    expect(curriculum.suggestCodes('[12영Ⅰ01-03]')[0]).toBe('[12영Ⅰ-01-03]');
    expect(curriculum.suggestCodes('[12미적Ⅱ02-11]')[0]).toBe('[12미적Ⅱ-02-11]');
  });
});

describe('낱말 검색', () => {
  it('문장에 낱말이 든 성취기준을 찾고 문장 일치를 해설 일치보다 앞에 둔다', () => {
    const result = curriculum.search('광합성', { limit: 50 });
    expect(result.matchMode).toBe('all');
    expect(result.total).toBeGreaterThan(3);
    const firstExplanationOnly = result.hits.findIndex((hit) => !hit.matchedIn.includes('statement') && !hit.matchedIn.includes('area'));
    const lastStatement = result.hits.map((hit) => hit.matchedIn.includes('statement')).lastIndexOf(true);
    if (firstExplanationOnly !== -1) expect(firstExplanationOnly).toBeGreaterThan(lastStatement);
    expect(result.hits[0]?.standard.statement).toContain('광합성');
  });

  it('띄어쓰기가 달라도 찾는다', () => {
    const spaced = curriculum.search('지속 가능한 삶', { schoolLevel: 'middle', subject: '과학' });
    expect(spaced.hits.map((hit) => hit.standard.code)).toContain('[9과01-03]');
    expect(curriculum.search('지속가능').total).toBeGreaterThan(0);
  });

  it('학교급, 학년군, 과목, 구분으로 좁힌다', () => {
    const result = curriculum.search('분수', { schoolLevel: 'elementary', gradeGroup: '초등학교 3~4학년', subject: '수학' });
    expect(result.total).toBeGreaterThan(0);
    for (const hit of result.hits) {
      expect(hit.standard).toMatchObject({ schoolLevel: 'elementary', gradeGroup: '초등학교 3~4학년', subject: '수학' });
    }
    const elective = curriculum.search('기후', { category: '융합선택', limit: 50 });
    expect(elective.hits.every((hit) => hit.standard.category === '융합선택')).toBe(true);
  });

  it('코드를 검색어로 넣으면 그 성취기준이 맨 앞에 온다', () => {
    expect(curriculum.search('9과01-02').hits[0]?.standard.code).toBe('[9과01-02]');
  });

  it('모든 낱말이 든 것이 없으면 낱말 하나라도 든 것으로 넓힌다', () => {
    const result = curriculum.search('광합성 삼각함수');
    expect(result.matchMode).toBe('any');
    expect(result.total).toBeGreaterThan(0);
  });

  it('개수와 시작 위치를 지킨다', () => {
    const first = curriculum.search('이해', { limit: 5 });
    const next = curriculum.search('이해', { limit: 5, offset: 5 });
    expect(first.hits).toHaveLength(5);
    expect(next.hits[0]?.standard.id).not.toBe(first.hits[0]?.standard.id);
    expect(curriculum.search('이해', { limit: 9999 }).hits).toHaveLength(50);
    expect(curriculum.search('없는낱말없는낱말').total).toBe(0);
  });

  it('빈 검색어는 거절한다', () => {
    expect(() => curriculum.search('   ')).toThrow(CurriculumInputError);
  });
});

describe('과목·학년·영역 탐색', () => {
  it('학교급과 교과(군)로 과목을 나열한다', () => {
    expect(curriculum.listSubjects()).toHaveLength(327);
    expect(curriculum.listSubjects({ schoolLevel: 'middle' })).toHaveLength(24);
    const highMath = curriculum.listSubjects({ schoolLevel: 'high', subjectGroup: '수학' });
    expect(highMath).toHaveLength(15);
    expect(curriculum.listSubjects({ gradeGroup: '초등학교 1~2학년' }).map((subject) => subject.name)).toContain('바른 생활');
    expect(curriculum.listSubjectGroups({ schoolLevel: 'elementary' }).map((group) => group.name)).toContain('슬기로운 생활');
  });

  it('이름이 같은 과목은 모두 찾고 학교급으로 좁힌다', () => {
    expect(curriculum.findSubjects('과학').map((subject) => subject.id)).toEqual(['elementary:과학:과학', 'middle:과학:과학']);
    expect(curriculum.findSubjects('과학', { schoolLevel: 'middle' })).toHaveLength(1);
    expect(curriculum.findSubjects('middle:과학:과학')).toHaveLength(1);
    expect(curriculum.findSubjects('공통수학1').map((subject) => subject.name)).toEqual(['공통수학1']);
    expect(curriculum.findSubjects('공통영어2').map((subject) => subject.name)).toEqual(['공통영어2']);
    expect(curriculum.findSubjects('없는과목')).toEqual([]);
  });

  it('과목의 성취기준을 영역 순서대로 묶는다', () => {
    const detail = curriculum.getSubject('middle:과학:과학');
    expect(detail?.subject.standardCount).toBe(87);
    expect(detail?.areas[0]?.name).toBe('과학과 인류의 지속가능한 삶');
    expect(detail?.areas[0]?.standards.map((item) => item.code)).toEqual(['[9과01-01]', '[9과01-02]', '[9과01-03]']);
    expect(detail?.areas.reduce((sum, area) => sum + area.standards.length, 0)).toBe(87);
    expect(curriculum.getSubject('없음')).toBeUndefined();
  });

  it('학교급 이름을 id로 바꾼다', () => {
    expect(curriculum.resolveSchoolLevel('중학교')).toBe('middle');
    expect(curriculum.resolveSchoolLevel('고')).toBe('high');
    expect(curriculum.resolveSchoolLevel('Elementary')).toBe('elementary');
    expect(curriculum.resolveSchoolLevel('대학교')).toBeUndefined();
  });
});

describe('핵심 아이디어', () => {
  it('과목의 핵심 아이디어를 영역별로 묶는다', () => {
    const groups = curriculum.getCoreIdeas('middle:수학:수학');
    expect(groups.map((group) => group.domain)).toEqual(['수와 연산', '변화와 관계', '도형과 측정', '자료와 가능성']);
    expect(groups[0]?.coreIdeas).toHaveLength(3);
    expect(groups[0]?.source).toMatchObject({ book: '별책8', page: 7 });
    expect(curriculum.getCoreIdeas('middle:수학:수학', '자료와 가능성')).toHaveLength(1);
  });

  it('영역이 없는 과목은 과목 전체의 핵심 아이디어를 준다', () => {
    const [subject] = curriculum.findSubjects('공통수학1');
    const groups = curriculum.getCoreIdeas(subject!.id);
    expect(groups.map((group) => group.subjectTitle)).toEqual(['공통수학1']);
    expect(groups.every((group) => group.domain === null)).toBe(true);
  });

  it('성취기준에서 핵심 아이디어로 갈 수 있다', () => {
    const [byArea] = curriculum.getStandard('[9수01-01]');
    const linked = curriculum.coreIdeasForStandard(byArea!);
    expect(linked.link).toBe('area');
    expect(linked.coreIdeas.every((idea) => idea.domain === '수와 연산')).toBe(true);

    const [subjectWide] = curriculum.getStandard('[10공수1-01-01]');
    expect(curriculum.coreIdeasForStandard(subjectWide!).link).toBe('subject');
  });

  it('핵심 아이디어 문장을 검색한다', () => {
    const found = curriculum.searchCoreIdeas('불확실성 확률');
    expect(found.length).toBeGreaterThan(0);
    expect(found[0]?.statement).toContain('확률');
    expect(() => curriculum.searchCoreIdeas('')).toThrow(CurriculumInputError);
  });
});

describe('교수⋅학습 및 평가 (선택 묶음)', () => {
  it('패키지 데이터에 실려 있고, 과목 id 로 원문 과목의 고려 사항과 교수⋅학습·평가를 준다', () => {
    expect(curriculum.hasTeachingAssessment()).toBe(true);
    const [item, ...rest] = curriculum.teachingAssessmentFor('high:사회:한국사1');
    expect(rest).toEqual([]);
    expect(item).toMatchObject({ id: 'ta:social:003', subjectTitle: '한국사1, 한국사2', origin: 'official', reviewed: false });
    expect(item!.considerations[0]).toMatchObject({ number: 1, area: '근대 이전 한국사의 이해', firstCode: '[10한사1-01-01]' });
    expect(item!.teachingLearning.sections.map((section) => section.kind)).toEqual(['direction', 'method']);
    expect(curriculum.teachingAssessmentFor('high:사회:한국사2')[0]).toBe(item);
    expect(curriculum.teachingAssessmentFor('없는 과목')).toEqual([]);
  });

  it('교수⋅학습 및 평가 없이도 엔진이 그대로 돈다 (읽지 않기, 데이터 객체에 안 넣기)', () => {
    const without = loadCurriculum({ teachingAssessment: false });
    expect(without.hasTeachingAssessment()).toBe(false);
    expect(without.teachingAssessmentFor('high:사회:한국사1')).toEqual([]);
    expect(without.search('광합성').total).toBe(curriculum.search('광합성').total);
    expect(without.hasAchievementLevels()).toBe(true);
    const pack = loadPack({ country: 'kr', teachingAssessment: false, achievementLevels: false });
    expect(pack.teachingAssessment).toBeNull();
    const data = { country: pack.country, version: pack.version, framework: pack.framework, files: {
      'subjects.json': { schemaVersion: 1, frameworkId: 'kr-2022', kind: 'subjects', count: pack.subjects.length, items: pack.subjects },
      'standards.json': { schemaVersion: 1, frameworkId: 'kr-2022', kind: 'standards', count: pack.standards.length, items: pack.standards },
      'core-ideas.json': { schemaVersion: 1, frameworkId: 'kr-2022', kind: 'coreIdeas', count: pack.coreIdeas.length, items: pack.coreIdeas },
    } };
    expect(curriculumFromData(data).hasTeachingAssessment()).toBe(false);
    const item = curriculum.teachingAssessmentFor('high:사회:한국사1')[0]!;
    const head = { schemaVersion: 1, frameworkId: 'kr-2022', kind: 'teachingAssessment' };
    const fromData = curriculumFromData({ ...data, teachingAssessment: { ...head, count: 1, items: [item] } });
    expect(fromData.teachingAssessmentFor('high:사회:한국사1')).toEqual([item]);
    expect(fromData.teachingAssessmentFor('middle:과학:과학')).toEqual([]);

    expect(() => curriculumFromData({ ...data, teachingAssessment: {} })).toThrow(/items 배열이 없습니다/);
    expect(() => curriculumFromData({ ...data, teachingAssessment: { ...head, kind: 'x', count: 0, items: [] } })).toThrow(CurriculumDataError);
    expect(() => curriculumFromData({ ...data, teachingAssessment: { ...head, count: 2, items: [item] } })).toThrow(/개수/);
    expect(() => curriculumFromData({ ...data, teachingAssessment: { ...head, count: 1, items: [{ ...item, assessment: null }] } })).toThrow(/형식이 맞지 않습니다/);
    expect(() => curriculumFromData({ ...data, teachingAssessment: { ...head, count: 1, items: [{ ...item, subjectIds: ['없는:과목:id'] }] } })).toThrow(/가리키는 과목/);
  });
});

describe('성취수준 (선택 묶음)', () => {
  it('패키지 데이터에 성취수준이 실려 있고, 성취기준 하나의 수준별 진술문을 준다', () => {
    expect(curriculum.hasAchievementLevels()).toBe(true);
    const [standard] = curriculum.getStandard('[10한사1-01-03]');
    const levels = curriculum.standardLevelsFor(standard!);
    expect(levels?.levelScale).toBe('ABCDE');
    expect(levels?.levels.map((item) => item.level)).toEqual(['A', 'B', 'C', 'D', 'E']);
    expect(levels?.levels[0]?.statement).toBe('조선의 성립과 정치 운영의 변화를 역사적 맥락에서 파악할 수 있다.');
    expect(levels?.reviewed).toBe(false);
    expect(curriculum.areaLevelsFor(standard!).map((area) => area.id)).toEqual(['al:area:10한사1-01']);
    const info = curriculum.achievementLevelsInfo();
    expect(info?.license.name).toContain('공공누리 제2유형');
    expect(info?.license.attribution).toContain('한국교육과정평가원');
    expect(info?.sources).toHaveLength(71);
  });

  it('초등학교(3수준)·중학교(5수준) 성취기준도 성취수준을 준다', () => {
    const elementary = curriculum.standardLevelsFor(curriculum.getStandard('[2국01-01]')[0]!);
    expect(elementary).toMatchObject({ subjectId: 'elementary:국어:국어', levelScale: 'ABC' });
    expect(elementary?.levels.map((item) => item.level)).toEqual(['A', 'B', 'C']);
    expect(elementary?.levels[0]?.statement).toBe('중요한 내용이나 일이 일어난 순서를 정확하게 파악하며 듣고, 중요한 내용이나 일이 일어난 순서가 명확히 드러나게 말할 수 있다.');
    expect(elementary?.source.id).toBe('ncic-761-12');
    const middle = curriculum.standardLevelsFor(curriculum.getStandard('[9과01-01]')[0]!);
    expect(middle).toMatchObject({ subjectId: 'middle:과학:과학', levelScale: 'ABCDE' });
    expect(middle?.levels[0]?.statement).toBe('일상생활의 문제를 인식하여 탐구 문제를 발견하고 과학적 탐구 방법으로 지속적인 탐구를 수행하여 결론을 도출하며, 과학적인 해결 방안을 제안할 수 있다.');
    expect(middle?.source.id).toBe('ncic-767');
    expect(curriculum.areaLevelsFor(curriculum.getStandard('[9과01-01]')[0]!).map((area) => area.id)).toEqual(['al:area:9과-01']);
  });

  it('원 자료에 없는 성취기준은 성취수준이 없다', () => {
    expect(curriculum.standardLevelsFor(curriculum.getStandard('[9생독05-04]')[0]!)).toBeUndefined();
    expect(curriculum.standardLevelsFor(curriculum.getStandard('[12심리02-04]')[0]!)).toBeUndefined();
  });

  it('과목의 성취기준별·영역별 성취수준을 준다', () => {
    const { standardLevels, areaLevels } = curriculum.subjectAchievementLevels('high:사회:한국사1');
    expect(standardLevels.length).toBe(curriculum.getSubject('high:사회:한국사1')!.subject.standardCount);
    expect(areaLevels.length).toBeGreaterThan(0);
    const middle = curriculum.subjectAchievementLevels('middle:과학:과학');
    expect(middle.standardLevels.length).toBe(curriculum.getSubject('middle:과학:과학')!.subject.standardCount);
    expect(middle.areaLevels.length).toBeGreaterThan(0);
  });

  it('성취수준 없이도 엔진이 그대로 돈다 (읽지 않기, 데이터 객체에 안 넣기)', () => {
    const without = loadCurriculum({ achievementLevels: false });
    expect(without.hasAchievementLevels()).toBe(false);
    expect(without.achievementLevelsInfo()).toBeNull();
    const [standard] = without.getStandard('[10한사1-01-03]');
    expect(standard?.statement).toBe(curriculum.getStandard('[10한사1-01-03]')[0]?.statement);
    expect(without.standardLevelsFor(standard!)).toBeUndefined();
    expect(without.areaLevelsFor(standard!)).toEqual([]);
    expect(without.search('광합성')).toEqual(curriculum.search('광합성'));
    expect(loadPack({ country: 'kr', achievementLevels: false }).achievementLevels).toBeNull();
  });

  it('형식이 맞지 않는 성취수준 데이터는 읽지 않는다', () => {
    const pack = loadPack({ country: 'kr', achievementLevels: false });
    const data = { country: 'kr', version: '2022', framework: pack.framework, files: {
      'subjects.json': { schemaVersion: 1, frameworkId: 'kr-2022', kind: 'subjects', count: pack.subjects.length, items: pack.subjects },
      'standards.json': { schemaVersion: 1, frameworkId: 'kr-2022', kind: 'standards', count: pack.standards.length, items: pack.standards },
      'core-ideas.json': { schemaVersion: 1, frameworkId: 'kr-2022', kind: 'coreIdeas', count: pack.coreIdeas.length, items: pack.coreIdeas },
    } };
    const head = { schemaVersion: 1, frameworkId: 'kr-2022', kind: 'achievementLevels', sources: [] };
    const license = { name: 'n', url: 'u', attribution: 'a' };
    expect(curriculumFromData(data).hasAchievementLevels()).toBe(false);
    expect(() => curriculumFromData({ ...data, achievementLevels: { ...head, license, count: 1, items: [] } })).toThrow(/개수/);
    expect(() => curriculumFromData({ ...data, achievementLevels: { ...head, count: 0, items: [] } })).toThrow(/이용 조건/);
    expect(() => curriculumFromData({ ...data, achievementLevels: { ...head, kind: 'x', license, count: 0, items: [] } })).toThrow(CurriculumDataError);
    const orphan = { id: 'al:[없는99-99]', type: 'standardLevels' };
    expect(() => curriculumFromData({ ...data, achievementLevels: { ...head, license, count: 1, items: [orphan] } })).toThrow(/가리키는 성취기준이 없습니다/);
    expect(() => curriculumFromData({ ...data, achievementLevels: { ...head, license, count: 1, items: [{ id: 'x', type: 'y' }] } })).toThrow(/종류/);
    expect(curriculumFromData({ ...data, achievementLevels: { ...head, license, count: 0, items: [] } }).hasAchievementLevels()).toBe(true);
  });
});

describe('개정 표시와 넓은 과목 이름 (도구가 쓰는 확장 검색)', () => {
  const engine = loadCurriculum();

  it('과학처럼 교과 이름을 넣으면 그 교과의 고등학교 과목까지 찾는다', () => {
    const subjects = new Set(engine.search('에너지', { subject: '과학', expand: true, limit: 50 }).hits.map((hit) => hit.standard.subjectGroup));
    expect([...subjects]).toEqual(['과학']);
    const high = engine.search('에너지', { subject: '과학', schoolLevel: 'high', expand: true, limit: 50 });
    expect(high.hits.map((hit) => hit.standard.subject)).toContain('물리학');
    expect(high.total).toBeGreaterThan(engine.search('에너지', { subject: '과학', schoolLevel: 'high' }).total);
  });

  it('맞춘 낱말 수가 같으면 2022 문장을 2015 고시의 문장보다 먼저 보여 준다', () => {
    const { hits } = engine.search('독일어', { expand: true, limit: 50 });
    const all = hits.map((hit) => editionOf(hit.standard));
    expect(all).toEqual([...all].sort((a, b) => b.localeCompare(a)));
    expect(engine.listSubjects({}).some((subject) => editionOf(subject) === '2015')).toBe(true);
  });
});
