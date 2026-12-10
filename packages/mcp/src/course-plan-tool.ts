/**
 * get_course_plan_context: 교과진도평가계획(학기·학년 단위)에 필요한 과목 전체 맥락을 한 번에 준다.
 * 과목의 성취기준(영역별), 핵심 아이디어, 영역별 '성취기준 적용 시 고려 사항', 교수⋅학습의 방향·방법, 평가의 방향·방법, 성취수준 개요.
 * 엔진의 조회 함수를 묶기만 한다. 고려 사항과 교수⋅학습·평가는 고시 원문 줄을 고치지 않고 그대로 싣는다.
 */
import {
  normalizeCode,
  type AreaConsiderations, type Curriculum, type Standard, type Subject, type TeachingAssessment, type TeachingGroup,
} from '@teachwright/curriculum/core';

import {
  SCHOOL_LEVEL, SUBJECT_ID, SUBJECT_NAME, capResponse, coreIdeaSource, coreIdeaView, flag, resolveSubject, schema, subjectView,
  type ToolDefinition,
} from './tools.js';
import { levelsOverview } from './unit-context-tool.js';
import type { ToolArguments } from './validate.js';

/** 골라 받을 수 있는 부분. 안 주면 전부. */
export const COURSE_PLAN_SECTIONS = ['standards', 'considerations', 'teaching', 'assessment', 'levels'] as const;
export type CoursePlanSection = typeof COURSE_PLAN_SECTIONS[number];
/**
 * 답(실제로 내보내는 글자 수: 출처 포함, 들여쓴 JSON) 상한. 넘으면 내용 대신 sections 로 나눠 부르라는 안내를 준다.
 * 다른 도구와 같은 4만 자다. 과목 열에 아홉은 전부를 한 번에 받고, 어느 과목이든 부분 하나씩은 이 안에 들어온다 (시험이 확인한다).
 */
export const MAX_COURSE_PLAN_RESPONSE_CHARS = 40_000;

const DO_NOT_INVENT = '고려 사항이나 교수⋅학습·평가 방향을 지어내지 말고 고시 원문을 확인해 주세요.';
const NO_DATA = `이 서버에는 교수⋅학습 및 평가 데이터가 실려 있지 않습니다. ${DO_NOT_INVENT}`;

const unavailable = (notice: string): Record<string, unknown> => ({ available: false, notice });

function standardsPart(curriculum: Curriculum, subject: Subject, withExplanation: boolean): Record<string, unknown> {
  const { areas } = curriculum.getSubject(subject.id)!;
  return {
    standardCount: subject.standardCount,
    areas: areas.map((area) => ({
      name: area.name,
      standardCount: area.standards.length,
      standards: area.standards.map((standard) => ({
        code: standard.code,
        statement: standard.statement,
        ...(withExplanation ? { explanation: standard.explanation } : { hasExplanation: standard.explanation !== null }),
        gradeGroup: standard.gradeGroup,
      })),
    })),
  };
}

function coreIdeasPart(curriculum: Curriculum, subject: Subject): Record<string, unknown> {
  const groups = curriculum.getCoreIdeas(subject.id);
  if (groups.length === 0) {
    return { count: 0, notice: '이 과목의 핵심 아이디어는 데이터에 없습니다. 지어내지 말고 고시 원문(교육과정 내용 체계표)을 확인해 주세요.', groups: [] };
  }
  return {
    count: groups.reduce((sum, group) => sum + group.coreIdeas.length, 0),
    linkNote: '핵심 아이디어 문장은 고시 원문입니다. 과목과의 연결은 과목 이름으로 맞춘 것입니다 (linkOrigin: interpretation).',
    groups: groups.map((group) => ({
      domain: group.domain,
      source: coreIdeaSource(group.coreIdeas[0]!),
      coreIdeas: group.coreIdeas.map(coreIdeaView),
    })),
  };
}

/**
 * 이 과목의 영역만 고른다. 원문 과목 하나가 여러 과목에 걸칠 때(초·중학교 공통 교육과정, 한국사1·한국사2)
 * 영역 제목의 첫·끝 코드가 이 과목 성취기준이면 이 과목 영역이다. 코드가 데이터에 없는 영역은 가릴 수 없어 남긴다.
 */
function areasOfSubject(curriculum: Curriculum, subject: Subject, item: TeachingAssessment): AreaConsiderations[] {
  if (item.subjectIds.length <= 1) return item.considerations;
  const codes = new Set(curriculum.getSubject(subject.id)!.areas.flatMap((area) => area.standards.map((standard) => normalizeCode(standard.code))));
  return item.considerations.filter((area) => {
    const ends = [area.firstCode, area.lastCode];
    return ends.some((code) => codes.has(normalizeCode(code))) || ends.every((code) => curriculum.getStandard(code).length === 0);
  });
}

function considerationsPart(curriculum: Curriculum, subject: Subject, items: readonly TeachingAssessment[]): Record<string, unknown> {
  const areas = items.flatMap((item) => areasOfSubject(curriculum, subject, item));
  const total = items.reduce((sum, item) => sum + item.considerations.length, 0);
  if (areas.length === 0) return unavailable(`이 과목의 영역별 '성취기준 적용 시 고려 사항'은 데이터에 없습니다. ${DO_NOT_INVENT}`);
  return {
    available: true,
    areaCount: areas.length,
    ...(areas.length < total ? { notice: `원문 과목(${items.map((item) => item.subjectTitle).join(', ')})의 영역 ${total}곳 가운데 이 과목 성취기준 코드가 적힌 ${areas.length}곳만 실었습니다.` } : {}),
    areas: areas.map((area) => ({
      number: area.number, area: area.area, firstCode: area.firstCode, lastCode: area.lastCode, paragraphs: area.paragraphs,
    })),
  };
}

/** "가. 교수⋅학습" 또는 "나. 평가" 묶음들을 소제목 구조 그대로 싣는다. */
function groupPart(groups: readonly TeachingGroup[]): Record<string, unknown> {
  const views = groups.map((group) => ({
    heading: group.heading,
    ...(group.paragraphs.length > 0 ? { paragraphs: group.paragraphs } : {}),
    sections: group.sections.map((section) => ({ kind: section.kind, heading: section.heading, paragraphs: section.paragraphs })),
  }));
  return { available: true, ...(views.length === 1 ? views[0] : { parts: views }) };
}

/** 교수⋅학습 및 평가 원문의 출처 (별책, 원문 과목 제목, 과목을 이은 근거). */
function teachingSource(items: readonly TeachingAssessment[]): Record<string, unknown> {
  return {
    notice: '교육부 고시 제2022-33호',
    documents: items.map((item) => ({
      id: item.id, book: item.source.book, subjectTitle: item.subjectTitle, origin: item.origin, reviewed: item.reviewed, subjectLink: item.subjectLink,
    })),
    note: '고려 사항과 교수⋅학습·평가의 방향·방법은 고시 원문 줄을 그대로 옮긴 것입니다 (표는 [표 n] 아래 칸을 " | " 로 나눈 줄, 그림은 없음). ' +
      '과목과의 연결은 과목 제목과 영역 코드로 이은 것이고(linkOrigin: interpretation), 사람이 원문과 대조하지 않았습니다 (reviewed: false).',
  };
}

function wantedSections(args: ToolArguments): CoursePlanSection[] {
  const given = args.sections as CoursePlanSection[] | undefined;
  return COURSE_PLAN_SECTIONS.filter((section) => given === undefined || given.includes(section));
}

export const COURSE_PLAN_CONTEXT_TOOL: ToolDefinition = {
  name: 'get_course_plan_context',
  title: '교과진도평가계획 맥락',
  description: [
    '교과진도평가계획(학기·학년 수업과 평가 계획)에 필요한 과목 전체 맥락을 한 번에 준다: 과목 정보, 영역별 성취기준(코드·고시 원문), 핵심 아이디어,',
    "영역별 '성취기준 적용 시 고려 사항', 교수⋅학습의 방향·방법, 평가의 방향·방법(모두 고시 원문 그대로), 성취수준 개요(있는지와 개수), 출처.",
    `sections 로 필요한 부분만 고를 수 있다 (${COURSE_PLAN_SECTIONS.join(', ')}. 안 주면 전부). 답이 상한을 넘으면 내용 대신 부분별 크기와 나눠 부르라는 안내를 준다.`,
    '이름이 여러 과목과 맞으면 후보 과목의 요약을 주니, 그중 하나를 subject_id 로 다시 부른다.',
    '성취수준은 진술문을 싣지 않는다. 본문은 get_achievement_levels 로 본다. 교수⋅학습 및 평가 데이터가 없는 서버·과목에서는 없다고 알리니 지어내지 않는다.',
    'Get everything needed for a course syllabus and assessment plan in one call: standards by area, core ideas, official notes on applying the standards, and the directions and methods of teaching and assessment.',
  ].join('\n'),
  inputSchema: schema({
    subject: SUBJECT_NAME('한국사1, 과학'),
    subject_id: SUBJECT_ID,
    school_level: SCHOOL_LEVEL,
    sections: {
      type: 'array',
      description: '받을 부분: standards(성취기준과 핵심 아이디어), considerations(영역별 고려 사항), teaching(교수⋅학습의 방향·방법), assessment(평가의 방향·방법), levels(성취수준 개요). 안 주면 전부',
      items: { type: 'string', enum: COURSE_PLAN_SECTIONS },
      minItems: 1,
      maxItems: COURSE_PLAN_SECTIONS.length,
    },
    include_explanation: flag('성취기준 해설도 함께 받을지 (과목이 크면 답이 길어짐)', false),
  }),
  run(curriculum, args) {
    const choice = resolveSubject(curriculum, args);
    if ('candidates' in choice) return choice.candidates;
    const { subject } = choice;
    const sections = wantedSections(args);
    const items = curriculum.teachingAssessmentFor(subject.id);
    const missing = !curriculum.hasTeachingAssessment() ? NO_DATA
      : items.length === 0 ? `이 과목의 교수⋅학습 및 평가는 데이터에 없습니다. ${DO_NOT_INVENT}` : null;
    const standards: Standard[] = curriculum.getSubject(subject.id)!.areas.flatMap((area) => area.standards);
    const builders: Record<CoursePlanSection, () => Record<string, unknown>> = {
      standards: () => ({
        standards: standardsPart(curriculum, subject, args.include_explanation === true),
        coreIdeas: coreIdeasPart(curriculum, subject),
      }),
      considerations: () => ({ considerations: missing ? unavailable(missing) : considerationsPart(curriculum, subject, items) }),
      teaching: () => ({ teaching: missing ? unavailable(missing) : groupPart(items.map((item) => item.teachingLearning)) }),
      assessment: () => ({ assessment: missing ? unavailable(missing) : groupPart(items.map((item) => item.assessment)) }),
      levels: () => ({ achievementLevels: levelsOverview(curriculum, subject, standards) }),
    };
    const parts = sections.map((section) => [section, builders[section]()] as const);
    const view = subjectView(curriculum, subject);
    const usesTeaching = !missing && sections.some((section) => section !== 'standards' && section !== 'levels');
    const payload = {
      subject: view,
      sections,
      ...Object.assign({}, ...parts.map(([, part]) => part)) as Record<string, unknown>,
      ...(usesTeaching ? { teachingAssessmentSource: teachingSource(items) } : {}),
    };
    return capResponse(
      curriculum, payload, MAX_COURSE_PLAN_RESPONSE_CHARS,
      'sections 로 나눠 다시 불러 주세요 (sectionChars 는 부분별 글자 수). include_explanation 을 켰다면 꺼서 줄일 수 있습니다.',
      {
        subject: view,
        sections,
        sectionChars: Object.fromEntries(parts.map(([section, part]) => [section, JSON.stringify(part, null, 2).length])),
      },
    );
  },
};
