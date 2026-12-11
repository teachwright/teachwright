/**
 * get_unit_context: 단원 설계에 필요한 맥락(과목, 영역, 성취기준과 해설, 이어진 핵심 아이디어, 성취수준 개요)을 한 번에 준다.
 * 엔진의 조회 함수를 묶기만 한다. 성취수준은 진술문 대신 있는지와 개수만 알려 주고, 본문은 get_achievement_levels 로 보게 한다.
 */
import { normalizeCode, squash, type CoreIdea, type Curriculum, type Standard, type Subject } from '@teachwright/curriculum/core';

import {
  CORE_IDEA_LINK_NOTES, SCHOOL_LEVEL, SUBJECT_ID, SUBJECT_NAME, areaKey, capResponse, coreIdeaSource, coreIdeaView, flag, resolveSubject, schema, subjectView, text,
  unknownCodeMessage,
  type ToolDefinition,
} from './tools.js';
import { ToolInputError, type ToolArguments } from './validate.js';

/** 한 번에 줄 수 있는 성취기준 코드 수. */
export const MAX_UNIT_CODES = 10;
/** 답(실제로 내보내는 글자 수: 출처 포함, 들여쓴 JSON) 상한. 넘으면 내용 대신 나눠 부르라는 안내를 준다 (get_achievement_levels 와 같은 방식). */
export const MAX_UNIT_RESPONSE_CHARS = 40_000;

const DO_NOT_INVENT = '성취수준을 지어내지 마세요.';

type SubjectChoice = { subject: Subject } | { answer: Record<string, unknown> };

/** codes 만 받았을 때 그 코드들이 든 과목을 정한다. 여러 과목에 걸치면 과목을 정해 달라고 알린다. */
function subjectFromCodes(curriculum: Curriculum, codes: readonly string[]): Subject {
  const subjectIds = new Set<string>();
  for (const code of codes) {
    const found = curriculum.getStandard(code);
    if (found.length === 0) throw new ToolInputError(unknownCodeMessage(curriculum, code));
    for (const standard of found) subjectIds.add(standard.subjectId);
  }
  if (subjectIds.size > 1) {
    throw new ToolInputError(`코드가 여러 과목에 걸쳐 있습니다 (${[...subjectIds].join(', ')}). 한 과목의 코드만 주거나 subject_id 를 함께 주세요.`);
  }
  return curriculum.getSubject([...subjectIds][0]!)!.subject;
}

function chooseSubject(curriculum: Curriculum, args: ToolArguments, codes: readonly string[]): SubjectChoice {
  if (args.subject === undefined && args.subject_id === undefined) {
    if (codes.length === 0) throw new ToolInputError("'subject'(과목 이름), 'subject_id'(과목 id), 'codes'(성취기준 코드) 중 하나가 필요합니다. 과목 이름을 모르면 list_subjects 로 확인해 주세요.");
    return { subject: subjectFromCodes(curriculum, codes) };
  }
  const choice = resolveSubject(curriculum, args);
  return 'candidates' in choice ? { answer: choice.candidates } : choice;
}

function requestedCodes(args: ToolArguments): string[] {
  // 대괄호·공백만 다른 같은 코드("9과01-01", "[9과01-01]")는 하나로 본다. "코드|과목" 은 과목까지 같아야 같다.
  const byKey = new Map(((args.codes as string[] | undefined) ?? []).map((code) => {
    const [codePart = '', subjectPart] = code.split('|');
    return [`${normalizeCode(codePart)}|${squash(subjectPart ?? '')}`, code] as const;
  }));
  const unique = [...byKey.values()];
  if (unique.length > MAX_UNIT_CODES) {
    throw new ToolInputError(`성취기준 코드가 너무 많습니다 (${unique.length}개, 최대 ${MAX_UNIT_CODES}개). 나눠서 다시 불러 주세요.`);
  }
  return unique;
}

interface UnitArea { name: string | null; total: number; standards: Standard[] }

/** 영역 이름(일부)과 코드로 단원에 들 성취기준을 고른다. 맞는 것이 없으면 있는 영역이나 빠진 코드를 알려 준다. */
function selectAreas(curriculum: Curriculum, subject: Subject, args: ToolArguments, codes: readonly string[]): UnitArea[] {
  const detail = curriculum.getSubject(subject.id)!;
  const wanted = areaKey(args.area);
  const inArea = detail.areas.filter((area) => wanted === null || squash(area.name ?? '').includes(wanted));
  if (inArea.length === 0) {
    throw new ToolInputError(
      `'${subject.name}' 과목에 '${String(args.area)}' 영역이 없습니다. 있는 영역: ${detail.areas.map((area) => area.name ?? '(영역 없음)').join(', ')}`,
    );
  }
  if (codes.length === 0) return inArea.map((area) => ({ name: area.name, total: area.standards.length, standards: area.standards }));
  const keys = new Set(codes.map((code) => normalizeCode(code.split('|')[0] ?? '')));
  const selected = inArea
    .map((area) => ({ name: area.name, total: area.standards.length, standards: area.standards.filter((standard) => keys.has(normalizeCode(standard.code))) }))
    .filter((area) => area.standards.length > 0);
  const foundKeys = new Set(selected.flatMap((area) => area.standards.map((standard) => normalizeCode(standard.code))));
  const missing = codes.filter((code) => !foundKeys.has(normalizeCode(code.split('|')[0] ?? '')));
  if (missing.length > 0) {
    throw new ToolInputError(
      `'${subject.name}' 과목${wanted === null ? '' : `의 '${String(args.area)}' 영역`}에 없는 코드입니다: ${missing.join(', ')}. get_standard 로 코드의 과목과 영역을 확인해 주세요.`,
    );
  }
  return selected;
}

/** 영역 하나에 이어진 핵심 아이디어 (그 영역 성취기준들의 연결을 모은 것). */
function areaCoreIdeas(curriculum: Curriculum, standards: readonly Standard[]): Record<string, unknown> {
  const ideas = new Map<string, CoreIdea>();
  let link: 'area' | 'subject' | 'none' = 'none';
  for (const standard of standards) {
    const linked = curriculum.coreIdeasForStandard(standard);
    if (linked.link !== 'none') link = linked.link;
    for (const idea of linked.coreIdeas) ideas.set(idea.id, idea);
  }
  return {
    link,
    linkNote: link === 'none' ? '연결 데이터 없음: 이 영역에 이을 핵심 아이디어가 데이터에 없습니다 (오류가 아님). get_core_ideas 로 과목 전체를 확인하세요.' : CORE_IDEA_LINK_NOTES[link],
    linkOrigin: 'interpretation',
    items: [...ideas.values()].map((idea) => ({ ...coreIdeaView(idea), domain: idea.domain, source: coreIdeaSource(idea) })),
  };
}

/** 성취수준 개요: 진술문은 싣지 않고, 있는지와 개수, 보는 방법만 알린다. */
export function levelsOverview(curriculum: Curriculum, subject: Subject, standards: readonly Standard[]): Record<string, unknown> {
  if (!curriculum.hasAchievementLevels()) {
    return { available: false, notice: `이 서버에는 성취수준 데이터가 실려 있지 않습니다 (로컬 서버 teachwright-mcp 에만 있음). ${DO_NOT_INVENT}` };
  }
  const withLevels = standards.filter((standard) => curriculum.standardLevelsFor(standard) !== undefined);
  if (withLevels.length === 0) {
    return { available: false, notice: `이 성취기준들의 성취수준 데이터가 없습니다 (2022 개정 초·중·고 모든 과목에 있으나, 원 자료에 없는 성취기준 몇 개는 없음). ${DO_NOT_INVENT}` };
  }
  const codes = new Set(standards.map((standard) => standard.code));
  const info = curriculum.achievementLevelsInfo();
  return {
    available: true,
    standardsWithLevels: withLevels.length,
    standardsWithoutLevels: standards.length - withLevels.length,
    areaLevelCount: curriculum.subjectAchievementLevels(subject.id).areaLevels.filter((area) => area.standardCodes.some((code) => codes.has(code))).length,
    howToGet: `수준별 진술문은 get_achievement_levels 로 봅니다 (subject_id: "${subject.id}" 와 area, 또는 codes).`,
    license: info?.license.name ?? null,
    attribution: info?.license.attribution ?? null,
    conditions: '다시 쓸 때는 출처를 함께 밝힙니다. 자세한 출처는 get_achievement_levels 답의 achievementLevelsSource.',
  };
}

function standardEntry(curriculum: Curriculum, standard: Standard, withExplanation: boolean): Record<string, unknown> {
  const levels = curriculum.standardLevelsFor(standard);
  return {
    code: standard.code,
    statement: standard.statement,
    ...(withExplanation ? { explanation: standard.explanation } : { hasExplanation: standard.explanation !== null }),
    gradeGroup: standard.gradeGroup,
    origin: standard.origin,
    reviewed: standard.reviewed,
    ...(curriculum.hasAchievementLevels() ? { achievementLevels: levels ? { levelScale: levels.levelScale, levelCount: levels.levels.length } : null } : {}),
  };
}

export const UNIT_CONTEXT_TOOL: ToolDefinition = {
  name: 'get_unit_context',
  title: '단원 맥락',
  description: [
    '단원 설계에 필요한 맥락을 한 번에 준다: 과목 정보, 영역, 그 영역의 성취기준(코드·고시 원문·해설), 이어진 핵심 아이디어, 성취수준 개요(있는지와 개수), 출처.',
    'area 없이 부르면 영역 목록만 준다. 그중 하나를 area 에 넣어 다시 부른다 (영역 이름이 없는 과목은 영역을 고를 수 없으니 과목 전체를 준다). codes 를 주면 그 성취기준만 준다 (codes 만 줘도 과목을 찾아 준다).',
    '이름이 여러 과목과 맞으면 후보 과목의 요약을 주니, 그중 하나를 subject_id 로 다시 부른다.',
    '성취수준은 진술문을 싣지 않는다. 본문은 get_achievement_levels 로 본다 (성취수준 데이터가 없는 서버에서는 없다고 알린다). 핵심 아이디어와의 연결은 이름으로 이은 해석이다.',
    'Get everything needed to design a unit in one call: subject, area, standards with explanations, linked core ideas, and an overview of achievement levels.',
  ].join('\n'),
  inputSchema: schema({
    subject: SUBJECT_NAME('한국사1, 과학'),
    subject_id: SUBJECT_ID,
    school_level: SCHOOL_LEVEL,
    area: text('영역 이름 또는 그 일부 (예: 근대 이전 한국사의 이해). 안 주면 영역 목록만 준다'),
    codes: {
      type: 'array',
      description: `단원에 넣을 성취기준 코드 (최대 ${MAX_UNIT_CODES}개). 주면 그 성취기준만 준다`,
      items: { type: 'string', minLength: 1, maxLength: 200 },
      minItems: 1,
      maxItems: MAX_UNIT_CODES,
    },
    include_explanation: flag('성취기준 해설도 함께 받을지 (답이 너무 크면 꺼서 줄인다)', true),
  }),
  run(curriculum, args) {
    const codes = requestedCodes(args);
    const choice = chooseSubject(curriculum, args, codes);
    if ('answer' in choice) return choice.answer;
    const { subject } = choice;
    const view = subjectView(curriculum, subject);
    const areaList = subject.areas.map((area) => ({ name: area.name, standardCount: area.standardCount }));
    // 영역 이름이 하나도 없는 과목(직업계 전문 교과 등)은 고를 영역이 없으니 과목 전체를 단원으로 준다.
    const unnamedOnly = subject.areas.every((area) => area.name === null);
    if (args.area === undefined && codes.length === 0 && !unnamedOnly) {
      const all = curriculum.getSubject(subject.id)!.areas.flatMap((area) => area.standards);
      return {
        mode: 'areas',
        subject: view,
        notice: '영역 목록입니다. 단원이 속한 영역 이름을 area 에 넣어 다시 부르면 그 영역의 성취기준·해설·핵심 아이디어를 줍니다.' +
          (areaList.some((area) => area.name === null) ? ' 이름이 없는 영역(name: null)은 area 로 고를 수 없으니 codes 로 성취기준을 골라 부르세요.' : ''),
        areas: areaList,
        coreIdeaDomains: curriculum.getCoreIdeas(subject.id).map((group) => ({ domain: group.domain ?? '(과목 전체)', count: group.coreIdeas.length })),
        achievementLevels: levelsOverview(curriculum, subject, all),
      };
    }
    const areas = selectAreas(curriculum, subject, args, codes);
    const standards = areas.flatMap((area) => area.standards);
    const withExplanation = args.include_explanation === true;
    const payload = {
      mode: 'unit',
      subject: view,
      ...(args.area === undefined ? {} : { areaFilter: String(args.area) }),
      ...(codes.length === 0 ? {} : { codeFilter: codes }),
      standardCount: standards.length,
      areas: areas.map((area) => ({
        name: area.name,
        standardCount: area.total,
        returned: area.standards.length,
        standards: area.standards.map((standard) => standardEntry(curriculum, standard, withExplanation)),
        coreIdeas: areaCoreIdeas(curriculum, area.standards),
      })),
      achievementLevels: levelsOverview(curriculum, subject, standards),
      nextSteps: '초안을 쓴 뒤 check_alignment 에 글과 이 코드들을 넣으면 성취기준과의 정렬을 참고용으로 점검합니다.',
    };
    return capResponse(curriculum, payload, MAX_UNIT_RESPONSE_CHARS, 'area 를 더 좁히거나 codes 로 나누거나 include_explanation 을 꺼서 다시 불러 주세요.', {
      mode: 'unit',
      subject: view,
      areas: areaList,
    });
  },
};
