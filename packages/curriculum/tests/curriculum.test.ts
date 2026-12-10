import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

import { beforeAll, describe, expect, it } from 'vitest';

import {
  Curriculum, CurriculumDataError, CurriculumInputError, listCountries, listVersions, loadCurriculum, loadPack,
  normalizeCode, splitTerms, squash,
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
    expect(found).toMatchObject({ schoolLevel: 'middle', gradeGroup: '중1-3', subject: '과학', category: '공통', area: '과학과 인류의 지속가능한 삶' });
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
    const result = curriculum.search('분수', { schoolLevel: 'elementary', gradeGroup: '초3-4', subject: '수학' });
    expect(result.total).toBeGreaterThan(0);
    for (const hit of result.hits) {
      expect(hit.standard).toMatchObject({ schoolLevel: 'elementary', gradeGroup: '초3-4', subject: '수학' });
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
    expect(curriculum.listSubjects()).toHaveLength(264);
    expect(curriculum.listSubjects({ schoolLevel: 'middle' })).toHaveLength(24);
    const highMath = curriculum.listSubjects({ schoolLevel: 'high', subjectGroup: '수학' });
    expect(highMath).toHaveLength(13);
    expect(curriculum.listSubjects({ gradeGroup: '초1-2' }).map((subject) => subject.name)).toContain('바른 생활');
    expect(curriculum.listSubjectGroups({ schoolLevel: 'elementary' }).find((group) => group.name === '통합교과')?.subjectCount).toBe(3);
  });

  it('이름이 같은 과목은 모두 찾고 학교급으로 좁힌다', () => {
    expect(curriculum.findSubjects('과학').map((subject) => subject.id)).toEqual(['elementary:과학:과학', 'middle:과학:과학']);
    expect(curriculum.findSubjects('과학', { schoolLevel: 'middle' })).toHaveLength(1);
    expect(curriculum.findSubjects('middle:과학:과학')).toHaveLength(1);
    expect(curriculum.findSubjects('공통수학1').map((subject) => subject.name)).toEqual(['공통수학1, 공통수학2']);
    expect(curriculum.findSubjects('공통영어2').map((subject) => subject.name)).toEqual(['공통영어1·2']);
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
    expect(groups.map((group) => group.subjectTitle)).toEqual(['공통수학1', '공통수학2']);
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
