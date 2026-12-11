import { loadCurriculum } from '@teachwright/curriculum';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

import { COURSE_PLAN_SECTIONS, MAX_COURSE_PLAN_RESPONSE_CHARS, TOOLS, availableTools, callTool } from '../src/server.js';

const curriculum = loadCurriculum();
/** 성취수준 없이 만든 엔진 (원격 Worker 와 같은 조건). */
const withoutLevels = loadCurriculum({ achievementLevels: false });
/** 교수⋅학습 및 평가 묶음 없이 만든 엔진. */
const withoutTeaching = loadCurriculum({ teachingAssessment: false });
const NAME = 'get_course_plan_context';

function run(input?: unknown, engine = curriculum): { isError: boolean; text: string; data: any } {
  const result = callTool(engine, NAME, input);
  const first = result.content[0];
  const text = first?.type === 'text' ? first.text : '';
  return { isError: result.isError === true, text, data: result.isError ? null : JSON.parse(text) };
}

interface SourceItem {
  id: string; subjectTitle: string; trailing: string[];
  considerations: Array<{ area: string; firstCode: string; paragraphs: string[] }>;
  teachingLearning: { heading: string; sections: Array<{ heading: string; paragraphs: string[] }> };
}
const sourceItems = (JSON.parse(readFileSync(new URL('../../../data/kr/2022/teaching-assessment.json', import.meta.url), 'utf8')) as { items: SourceItem[] }).items;

describe('get_course_plan_context', () => {
  it('도구 설명과 입력 형식: 과목 이름이나 id, 학교급, 받을 부분(sections), 해설 여부', () => {
    const tool = TOOLS.find((item) => item.name === NAME)!;
    expect(tool.description).toContain('교과진도평가계획');
    expect(tool.description).toContain('고시 원문 그대로');
    expect(tool.requires).toBeUndefined();
    expect(Object.keys(tool.inputSchema.properties)).toEqual(['subject', 'subject_id', 'school_level', 'sections', 'include_explanation']);
    expect(tool.inputSchema.properties.sections).toMatchObject({ type: 'array', minItems: 1, maxItems: 5, items: { enum: COURSE_PLAN_SECTIONS } });
    expect(COURSE_PLAN_SECTIONS).toEqual(['standards', 'considerations', 'teaching', 'assessment', 'levels']);
  });

  it('정상 과목(한국사1): 과목, 영역별 성취기준, 핵심 아이디어, 고려 사항, 교수⋅학습·평가, 성취수준 개요, 출처를 한 번에 준다', () => {
    const { isError, data } = run({ subject: '한국사1' });
    expect(isError).toBe(false);
    expect(data.subject).toMatchObject({ id: 'high:사회:한국사1', name: '한국사1', standardCount: 13 });
    expect(data.sections).toEqual(COURSE_PLAN_SECTIONS);
    expect(data.standards.areas.map((area: any) => area.name)).toEqual(['근대 이전 한국사의 이해', '근대 이전 한국사의 탐구', '근대 국가 수립의 노력']);
    expect(data.standards.areas[0].standards[0]).toMatchObject({ code: '[10한사1-01-01]', hasExplanation: true, gradeGroup: '고공통' });
    expect(data.standards.areas[0].standards[0].explanation).toBeUndefined();
    expect(data.coreIdeas.count).toBeGreaterThan(0);
    expect(data.coreIdeas.groups[0].source).toContain('별책7');
    expect(data.considerations).toMatchObject({ available: true, areaCount: 3 });
    expect(data.considerations.areas[0]).toMatchObject({ number: 1, area: '근대 이전 한국사의 이해', firstCode: '[10한사1-01-01]', lastCode: '[10한사1-01-04]' });
    expect(data.teaching).toMatchObject({ available: true, heading: '가. 교수⋅학습' });
    expect(data.teaching.sections.map((section: any) => [section.kind, section.heading])).toEqual([
      ['direction', '(1) 교수⋅학습의 방향'], ['method', '(2) 교수⋅학습의 방법'],
    ]);
    expect(data.assessment.sections.map((section: any) => section.kind)).toEqual(['direction', 'method']);
    expect(data.achievementLevels).toMatchObject({ available: true, standardsWithLevels: 13 });
    expect(data.achievementLevels.howToGet).toContain('get_achievement_levels');
    expect(JSON.stringify(data.achievementLevels)).not.toContain('조선의 성립과 정치 운영의 변화를 역사적 맥락에서');
    expect(data.teachingAssessmentSource.notice).toBe('교육부 고시 제2022-33호');
    expect(data.teachingAssessmentSource.documents).toEqual([
      { id: 'ta:social:003', book: '별책7', subjectTitle: '한국사1, 한국사2', origin: 'official', reviewed: false, subjectLink: 'name+codes' },
    ]);
    expect(data.source.notices).toEqual(['교육부 고시 제2022-33호', '국가교육위원회 고시 제2024-3호', '교육부 고시 제2015-74호', '국가교육위원회 고시 제2024-1호']);
  });

  it('원문 줄을 한 글자도 고치지 않고 싣는다 (JSON 원천과 같다)', () => {
    const source = sourceItems.find((item) => item.id === 'ta:social:003')!;
    const { data } = run({ subject: '한국사1', sections: ['considerations', 'teaching'] });
    expect(data.considerations.areas.map((area: any) => area.paragraphs)).toEqual(source.considerations.slice(0, 3).map((area) => area.paragraphs));
    expect(data.teaching.sections.map((section: any) => section.paragraphs)).toEqual(source.teachingLearning.sections.map((section) => section.paragraphs));
  });

  it('원문 과목 하나가 여러 과목에 걸치면 이 과목 성취기준 코드가 적힌 영역만 싣는다', () => {
    const history2 = run({ subject: '한국사2', sections: ['considerations'] }).data.considerations;
    expect(history2.areas.every((area: any) => area.firstCode.startsWith('[10한사2-'))).toBe(true);
    expect(history2.notice).toContain('원문 과목(한국사1, 한국사2)');
    const middle = run({ subject: '과학', school_level: '중학교', sections: ['considerations'] }).data.considerations;
    expect(middle.areaCount).toBe(23);
    expect(middle.areas.every((area: any) => area.firstCode.startsWith('[9과'))).toBe(true);
    const elementary = run({ subject_id: 'elementary:과학:과학', sections: ['considerations'] }).data.considerations;
    expect(elementary.areaCount + middle.areaCount).toBe(55);
    // 원문 제목은 '실과 (초등학교)'지만 그 아래에 중학교 기술·가정 영역도 있다. 코드로 이어 준다.
    const technology = run({ subject_id: 'middle:기술·가정:기술·가정(중학교 공통)', sections: ['considerations'] }).data;
    expect(technology.considerations.areas.map((area: any) => area.firstCode)).toEqual(['[9기가01-01]', '[9기가02-01]', '[9기가03-01]', '[9기가04-01]']);
    expect(technology.teachingAssessmentSource.documents[0]).toMatchObject({ subjectTitle: '실과 (초등학교)', subjectLink: 'codes' });
  });

  it('모호한 과목 이름은 오류 대신 후보를 주고 subject_id 를 안내한다', () => {
    const { isError, data } = run({ subject: '과학' });
    expect(isError).toBe(false);
    expect(data.matchCount).toBe(2);
    expect(data.notice).toContain('subject_id');
    expect(data.candidates.map((item: any) => item.id)).toEqual(['elementary:과학:과학', 'middle:과학:과학']);
    expect(data.standards).toBeUndefined();
    expect(run({ subject: '통합사회', school_level: '고등학교' }).data.candidates).toHaveLength(2);
    expect(run({ subject: '과학', school_level: '중학교' }).data.subject.id).toBe('middle:과학:과학');
  });

  it('sections 로 필요한 부분만 받는다 (순서와 중복은 상관없다)', () => {
    const { data } = run({ subject: '한국사1', sections: ['assessment', 'teaching', 'teaching'] });
    expect(data.sections).toEqual(['teaching', 'assessment']);
    expect(Object.keys(data)).toEqual(['subject', 'sections', 'teaching', 'assessment', 'teachingAssessmentSource', 'source']);
    const standardsOnly = run({ subject: '한국사1', sections: ['standards'], include_explanation: true }).data;
    expect(Object.keys(standardsOnly)).toEqual(['subject', 'sections', 'standards', 'coreIdeas', 'source']);
    expect(standardsOnly.standards.areas[0].standards[0].explanation).toContain('고조선');
    expect(Object.keys(run({ subject: '한국사1', sections: ['levels'] }).data)).toEqual(['subject', 'sections', 'achievementLevels', 'source']);
  });

  it('잘못된 입력은 한국어로 알린다', () => {
    expect(run({ subject: '한국사1', sections: ['goals'] }).text).toContain("'sections[0]' 값 'goals'은(는) 쓸 수 없습니다. 쓸 수 있는 값: standards, considerations, teaching, assessment, levels");
    expect(run({ subject: '한국사1', sections: [] }).text).toContain("'sections' 값이 비어 있습니다");
    expect(run({ subject: '한국사1', sections: 'teaching' }).text).toContain('글자 배열');
    expect(run({}).text).toContain("'subject'(과목 이름) 또는 'subject_id'(과목 id) 중 하나가 필요합니다");
    expect(run({ subject: '없는과목' }).text).toContain("'없는과목' 과목을 찾지 못했습니다");
    expect(run({ subject_id: 'middle:없음:없음' }).text).toContain('인 과목이 없습니다');
    expect(run({ subject: '한국사1', school_level: '대학교' }).text).toContain("'school_level' 값 '대학교'을(를) 알 수 없습니다");
    expect(run({ subject: '한국사1', area: '근대' }).text).toContain('모르는 입력 이름입니다: area');
    for (const input of [{ subject: '없는과목' }, { subject: '한국사1', sections: ['goals'] }]) expect(run(input).isError).toBe(true);
  });

  it('크기 상한: 답이 4만 자를 넘으면 내용 대신 부분별 크기와 나눠 부르라는 안내를 준다', () => {
    expect(MAX_COURSE_PLAN_RESPONSE_CHARS).toBe(40_000);
    const { isError, data, text } = run({ subject: '과학', school_level: '중학교' });
    expect(isError).toBe(false);
    expect(data.tooLarge).toBe(true);
    expect(data.responseChars).toBeGreaterThan(MAX_COURSE_PLAN_RESPONSE_CHARS);
    expect(data.notice).toContain('sections 로 나눠 다시 불러 주세요');
    expect(data.subject.id).toBe('middle:과학:과학');
    expect(Object.keys(data.sectionChars)).toEqual(COURSE_PLAN_SECTIONS);
    expect(data.standards).toBeUndefined();
    expect(text.length).toBeLessThan(2_000);
    // 안내대로 나눠 부르면 내용이 온다. 부분별 크기(sectionChars)는 그 부분만 불렀을 때의 내용 크기다.
    const parts = run({ subject: '과학', school_level: '중학교', sections: ['considerations', 'teaching', 'assessment'] });
    expect(parts.data.tooLarge).toBeUndefined();
    expect(parts.data.considerations.areaCount).toBe(23);
    expect(parts.text.length).toBeLessThanOrEqual(MAX_COURSE_PLAN_RESPONSE_CHARS);
    expect(data.sectionChars.standards).toBeLessThan(run({ subject: '과학', school_level: '중학교', sections: ['standards'] }).text.length);
  });

  it('어느 과목이든 실제 출력이 상한을 넘지 않고, 부분 하나씩은(해설을 켜도) 안내가 아니라 내용이 온다', () => {
    let tooLarge = 0;
    for (const engine of [curriculum, withoutLevels]) {
      for (const subject of engine.listSubjects()) {
        for (const include_explanation of [false, true]) {
          const all = run({ subject_id: subject.id, include_explanation }, engine);
          expect(all.text.length, subject.id).toBeLessThanOrEqual(MAX_COURSE_PLAN_RESPONSE_CHARS);
          if (all.data.tooLarge) tooLarge += 1;
        }
        for (const section of COURSE_PLAN_SECTIONS) {
          const one = run({ subject_id: subject.id, sections: [section], include_explanation: true }, engine);
          expect(one.isError, `${subject.id} ${section}`).toBe(false);
          expect(one.data.tooLarge, `${subject.id} ${section}`).toBeUndefined();
          expect(one.text.length, `${subject.id} ${section}`).toBeLessThanOrEqual(MAX_COURSE_PLAN_RESPONSE_CHARS);
        }
      }
    }
    expect(tooLarge).toBeGreaterThan(0);
    expect(tooLarge).toBeLessThan(40);  // 323과목 × 2(해설) × 2(엔진) 가운데 큰 과목 몇 개만 나눠 불러야 한다
  });

  it('2022 개정 별책 과목 264개 모두 교수⋅학습과 평가가 있고, 고려 사항이 없는 과목은 없다고 알린다 (평가 뒤에 딸려 온 다른 절은 싣지 않는다)', () => {
    const noConsiderations: string[] = [];
    const track: string[] = [];
    for (const subject of curriculum.listSubjects()) {
      const part = (section: string): any => run({ subject_id: subject.id, sections: [section] }).data[section];
      if (['외국어계열전문', '국제계열전문'].includes(subject.subjectGroup)) {  // 2015 개정 별책 원문: 교수⋅학습 및 평가를 아직 옮기지 않았다
        track.push(subject.id);
        expect(part('teaching').available, subject.id).toBe(false);
        continue;
      }
      expect(part('teaching').available, subject.id).toBe(true);
      expect(part('assessment').available, subject.id).toBe(true);
      if (part('considerations').available !== true) noConsiderations.push(subject.id);
    }
    expect(noConsiderations).toEqual(['high:영어:세계 문화와 영어']);
    expect(track).toHaveLength(59);
    expect(run({ subject_id: 'high:영어:세계 문화와 영어', sections: ['considerations'] }).data.considerations.notice).toContain('지어내지 말고');
    const german = sourceItems.find((item) => item.subjectTitle === '생활 독일어')!;
    expect(german.trailing[0]).toBe('가. 내용 체계');
    const text = run({ subject: '생활 독일어' }).text;
    expect(text).not.toContain('가. 내용 체계');
    expect(text).not.toContain(german.trailing[5]);
  });

  it('성취수준 없는 엔진(원격과 같은 조건)에서는 수준 개요만 없다고 알리고 나머지는 같다', () => {
    const remote = run({ subject: '한국사1' }, withoutLevels).data;
    const local = run({ subject: '한국사1' }).data;
    expect(remote.achievementLevels.available).toBe(false);
    expect(remote.achievementLevels.notice).toContain('성취수준을 지어내지 마세요');
    for (const part of ['standards', 'coreIdeas', 'considerations', 'teaching', 'assessment', 'teachingAssessmentSource']) {
      expect(remote[part], part).toEqual(local[part]);
    }
    const middle = run({ subject: '과학', school_level: '중학교', sections: ['levels'] }).data;
    expect(middle.achievementLevels.available).toBe(true);  // 초·중학교 성취수준도 있다
    const psychology = run({ subject: '인간과 심리', sections: ['levels'] }).data;
    expect(psychology.achievementLevels).toMatchObject({ available: true, standardsWithoutLevels: 3 });  // 원 자료에 없는 성취기준 3개
  });
});

describe('교수⋅학습 및 평가 데이터가 없는 엔진', () => {
  it('도구 목록은 그대로이고 다른 도구도 그대로 동작한다', () => {
    expect(withoutTeaching.hasTeachingAssessment()).toBe(false);
    expect(withoutTeaching.teachingAssessmentFor('high:사회:한국사1')).toEqual([]);
    expect(availableTools(withoutTeaching).map((tool) => tool.name)).toEqual(availableTools(curriculum).map((tool) => tool.name));
    for (const [name, input] of [['get_subject', { subject: '한국사1' }], ['get_unit_context', { subject: '한국사1' }], ['search_curriculum', { query: '광합성' }]] as const) {
      expect(callTool(withoutTeaching, name, input)).toEqual(callTool(curriculum, name, input));
    }
  });

  it('get_course_plan_context 는 성취기준과 성취수준 개요는 주고, 고려 사항과 교수⋅학습·평가는 없다고 알린다', () => {
    const { isError, data } = run({ subject: '한국사1' }, withoutTeaching);
    expect(isError).toBe(false);
    expect(data.standards).toEqual(run({ subject: '한국사1' }).data.standards);
    expect(data.achievementLevels.available).toBe(true);
    for (const part of ['considerations', 'teaching', 'assessment']) {
      expect(data[part].available, part).toBe(false);
      expect(data[part].notice, part).toContain('교수⋅학습 및 평가 데이터가 실려 있지 않습니다');
      expect(data[part].notice, part).toContain('지어내지 말고');
    }
    expect(data.teachingAssessmentSource).toBeUndefined();
  });
});
