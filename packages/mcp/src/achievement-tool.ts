/**
 * get_achievement_levels: 성취수준(한국교육과정평가원) 조회 도구.
 * 엔진에 성취수준 묶음이 실렸을 때만 tools/list 에 나온다 (requires). 원격 Worker 도 이 묶음을 함께 싣는다.
 */
import {
  normalizeCode, squash,
  type AreaAchievementLevels, type Curriculum, type Standard, type StandardAchievementLevels, type Subject,
  currentGradeGroup,
} from '@teachwright/curriculum/core';

import {
  GRADE_GROUP, MAX_CANDIDATES, SCHOOL_LEVEL, SUBJECT_ID, areaKey, checkSubjectSchoolLevel, capResponse, flag, levelLabel, schema, schoolLevelId, subjectNotFoundMessage, unknownSubjectIdMessage, subjectView, text,
  unknownCodeMessage,
  type ToolDefinition,
} from './tools.js';
import { levelsSource } from './levels-source.js';
import { ToolInputError, type ToolArguments } from './validate.js';

export { levelsSource } from './levels-source.js';

/** 한 번에 물을 수 있는 성취기준 코드 수. */
export const MAX_LEVEL_CODES = 10;
/** 답(실제로 내보내는 글자 수: 출처 포함, 들여쓴 JSON) 상한. 넘으면 내용 대신 나눠 부르라는 안내를 준다. */
export const MAX_LEVELS_RESPONSE_CHARS = 40_000;

const SCOPE = '성취수준 데이터는 2022 개정 초등학교(1~2·3~4·5~6학년군)·중학교·고등학교(공통·선택과목, 외국어·국제 계열 포함) 모든 과목에 있습니다 (원 자료에 없는 성취기준 몇 개는 없음).';
const DO_NOT_INVENT = '성취수준을 지어내지 마세요.';
type Levelled = Parameters<typeof levelsSource>[1][number];

/** 학년군(grade_group)과 학교급(school_level)을 읽는다. 학년군을 주면 학교급은 그 학년군의 것이고, 둘이 어긋나면 오류다. */
export function levelScope(curriculum: Curriculum, args: ToolArguments): { schoolLevel?: string; gradeGroup?: string } {
  const schoolLevel = schoolLevelId(curriculum, args.school_level);
  if (args.grade_group === undefined) return schoolLevel ? { schoolLevel } : {};
  const gradeGroup = currentGradeGroup(String(args.grade_group));
  const group = curriculum.framework.gradeGroups.find((item) => item.id === gradeGroup);
  if (!group) {
    throw new ToolInputError(`'grade_group' 값 '${gradeGroup}'을(를) 알 수 없습니다. 쓸 수 있는 값: ${curriculum.framework.gradeGroups.map((item) => item.id).join(', ')}`);
  }
  if (schoolLevel && schoolLevel !== group.schoolLevel) {
    throw new ToolInputError(`'grade_group' ${gradeGroup} 은(는) ${levelLabel(curriculum, group.schoolLevel)} 학년군이라 'school_level' ${String(args.school_level)} 과(와) 맞지 않습니다. 둘 중 하나를 고치거나 빼 주세요.`);
  }
  return { schoolLevel: group.schoolLevel, gradeGroup };
}

/** 성취기준 하나의 성취수준 (get_achievement_levels 결과 한 줄, get_standard 에도 쓴다). */
export function foundView(curriculum: Curriculum, standard: Standard, levels: StandardAchievementLevels): Record<string, unknown> {
  return {
    code: standard.code,
    status: 'found',
    schoolLevel: levelLabel(curriculum, standard.schoolLevel),
    gradeGroup: standard.gradeGroup,
    subject: standard.subject,
    subjectId: standard.subjectId,
    sourceSubject: levels.sourceSubject,
    area: standard.area,
    levelScale: levels.levelScale,
    levels: levels.levels,
    sourceId: levels.source.id,
    origin: levels.origin,
    reviewed: levels.reviewed,
  };
}

function noDataView(curriculum: Curriculum, standard: Standard): Record<string, unknown> {
  return {
    code: standard.code,
    status: 'noData',
    subject: standard.subject,
    subjectId: standard.subjectId,
    schoolLevel: levelLabel(curriculum, standard.schoolLevel),
    gradeGroup: standard.gradeGroup,
    notice: `이 코드의 성취수준 데이터가 없습니다. ${SCOPE} ${DO_NOT_INVENT}`,
  };
}

function areaView(area: AreaAchievementLevels): Record<string, unknown> {
  return {
    id: area.id,
    subjectId: area.subjectId,
    sourceSubject: area.sourceSubject,
    area: area.area,
    areaIndex: area.areaIndex,
    standardCodes: area.standardCodes,
    levelScale: area.levelScale,
    levels: area.levels,
    sourceId: area.source.id,
    origin: area.origin,
    reviewed: area.reviewed,
  };
}

/** 내용을 다 만든 뒤 글자 수가 상한을 넘으면 내용 대신 나눠 부르라는 안내로 바꾼다. */
function capped(curriculum: Curriculum, payload: Record<string, unknown>, advice: string, extra: Record<string, unknown>): Record<string, unknown> {
  return capResponse(curriculum, payload, MAX_LEVELS_RESPONSE_CHARS, advice, { mode: payload.mode, ...extra });
}

function requestedCodes(args: ToolArguments): string[] {
  const list = [...(args.code === undefined ? [] : [String(args.code)]), ...((args.codes as string[] | undefined) ?? [])];
  const unique = [...new Set(list)];
  if (unique.length > MAX_LEVEL_CODES) {
    throw new ToolInputError(`성취기준 코드가 너무 많습니다 (${unique.length}개, 최대 ${MAX_LEVEL_CODES}개). 나눠서 다시 불러 주세요.`);
  }
  return unique;
}

function byCodes(curriculum: Curriculum, codes: readonly string[], withAreas: boolean): Record<string, unknown> {
  const results: Array<Record<string, unknown>> = [];
  const used: Levelled[] = [];
  const areas = new Map<string, AreaAchievementLevels>();
  for (const code of codes) {
    const standards = curriculum.getStandard(code);
    if (standards.length === 0) {
      const similar = curriculum.suggestCodes(code);
      results.push({
        code,
        status: 'unknownCode',
        notice: `${unknownCodeMessage(curriculum, code)} ${DO_NOT_INVENT}`,
        ...(similar.length ? { similarCodes: similar } : {}),
      });
      continue;
    }
    for (const standard of standards) {
      const levels = curriculum.standardLevelsFor(standard);
      // 고시 코드와 다른 꼴로 물었으면(성취수준 자료의 [12독회Ⅰ01-01] 등) 물은 꼴을 함께 적는다.
      const asked = normalizeCode(code.split('|')[0] ?? '') === normalizeCode(standard.code) ? {} : { requestedCode: code };
      results.push({ ...(levels ? foundView(curriculum, standard, levels) : noDataView(curriculum, standard)), ...asked });
      if (levels) used.push(levels);
      // 성취기준별 성취수준이 원 자료에 없어도 그 영역의 영역별 성취수준은 있을 수 있다.
      if (withAreas) for (const area of curriculum.areaLevelsFor(standard)) areas.set(area.id, area);
    }
  }
  used.push(...areas.values());
  const foundCount = results.filter((item) => item.status === 'found').length;
  const payload = {
    mode: 'codes',
    requested: codes.length,
    foundCount,
    ...(foundCount === 0 ? {
      notice: areas.size > 0
        ? `요청한 코드의 성취기준별 성취수준은 원 자료에 없고, 그 성취기준이 든 영역의 영역별 성취수준(areaLevels)만 있습니다. ${DO_NOT_INVENT}`
        : `요청한 코드의 성취수준 데이터가 없습니다. ${SCOPE} ${DO_NOT_INVENT}`,
    } : {}),
    results,
    ...(withAreas ? { areaLevels: [...areas.values()].map(areaView) } : {}),
    achievementLevelsSource: levelsSource(curriculum, used),
  };
  return capped(curriculum, payload, withAreas ? 'include_area_levels 를 끄거나 codes 를 나눠 다시 불러 주세요.' : 'codes 를 나눠 다시 불러 주세요.', {
    achievementLevelsSource: levelsSource(curriculum, []),
  });
}

type LevelSubjectChoice = { subject: Subject } | { answer: Record<string, unknown> };

const hasLevels = (curriculum: Curriculum, subject: Subject): boolean => {
  const { standardLevels, areaLevels } = curriculum.subjectAchievementLevels(subject.id);
  return standardLevels.length + areaLevels.length > 0;
};

/** 과목을 고른다. 이름이 여러 과목과 맞으면 성취수준이 있는 과목만 후보로 준다. */
function resolveLevelSubject(curriculum: Curriculum, args: ToolArguments): LevelSubjectChoice {
  if (args.subject_id !== undefined) {
    const id = String(args.subject_id);
    const detail = curriculum.getSubject(id);
    if (!detail) throw new ToolInputError(unknownSubjectIdMessage(curriculum, id, 'high:사회:한국사1'));
    checkSubjectSchoolLevel(curriculum, args, detail.subject);
    return { subject: detail.subject };
  }
  const name = String(args.subject);
  const { schoolLevel } = levelScope(curriculum, args);
  const found = curriculum.findSubjects(name, schoolLevel ? { schoolLevel } : {});
  if (found.length === 0) throw new ToolInputError(subjectNotFoundMessage(curriculum, name, schoolLevel));
  const withLevels = found.filter((subject) => hasLevels(curriculum, subject));
  if (withLevels.length === 1) return { subject: withLevels[0]! };
  if (withLevels.length === 0) {
    return {
      answer: {
        mode: 'subject',
        available: false,
        matchedSubjects: found.slice(0, MAX_CANDIDATES).map((subject) => `${subject.name} (${levelLabel(curriculum, subject.schoolLevel)})`),
        notice: `'${name}'에 맞는 과목의 성취수준 데이터가 없습니다. ${SCOPE} ${DO_NOT_INVENT}`,
        achievementLevelsSource: levelsSource(curriculum, []),
      },
    };
  }
  const shown = withLevels.slice(0, MAX_CANDIDATES);
  return {
    answer: {
      mode: 'subject',
      matchCount: withLevels.length,
      notice: `'${name}'에 맞는, 성취수준이 있는 과목이 ${withLevels.length}개입니다. 아래 후보에서 하나를 골라 subject_id 에 그 id를 넣거나 school_level·grade_group 으로 좁혀 다시 불러 주세요.` +
        (withLevels.length > shown.length ? ` (앞의 ${shown.length}개만 보여 줍니다. 이름을 더 정확히 써 주세요.)` : ''),
      candidates: shown.map((subject) => ({
        ...subjectView(curriculum, subject),
        areas: subject.areas.map((area) => area.name),
        achievementLevelCount: curriculum.subjectAchievementLevels(subject.id).standardLevels.length,
      })),
      achievementLevelsSource: levelsSource(curriculum, []),
    },
  };
}

function bySubject(curriculum: Curriculum, args: ToolArguments, withAreas: boolean): Record<string, unknown> {
  const choice = resolveLevelSubject(curriculum, args);
  if ('answer' in choice) return choice.answer;
  const { subject } = choice;
  const view = subjectView(curriculum, subject);
  const { areaLevels } = curriculum.subjectAchievementLevels(subject.id);
  if (!hasLevels(curriculum, subject)) {
    return {
      mode: 'subject', subject: view, available: false,
      notice: `이 과목의 성취수준 데이터가 없습니다. ${SCOPE} ${DO_NOT_INVENT}`,
      achievementLevelsSource: levelsSource(curriculum, []),
    };
  }
  const { gradeGroup } = levelScope(curriculum, args);
  const inSubject = (curriculum.getSubject(subject.id)?.areas ?? []).flatMap((area) => area.standards);
  const all = gradeGroup ? inSubject.filter((standard) => standard.gradeGroup === gradeGroup) : inSubject;
  if (all.length === 0) {
    throw new ToolInputError(`'${subject.name}' 과목에는 ${String(gradeGroup)} 성취기준이 없습니다. 이 과목의 학년군: ${subject.gradeGroups.join(', ')}. grade_group 을 고르거나 빼 주세요.`);
  }
  let selected = all;
  if (args.area !== undefined) {
    const wanted = areaKey(args.area)!;
    const inArea = (standard: Standard, codes: ReadonlySet<string>): boolean => squash(standard.area ?? '').includes(wanted) || codes.has(standard.code);
    const codesInArea = new Set(areaLevels.filter((area) => squash(area.area ?? '').includes(wanted)).flatMap((area) => area.standardCodes));
    selected = all.filter((standard) => inArea(standard, codesInArea));
    if (selected.length === 0) {
      // 영역은 있는데 고른 학년군에 그 영역의 성취기준이 없는 경우는 영역이 없다고 하지 않고 어느 학년군에 있는지 알린다.
      const elsewhere = [...new Set(inSubject.filter((standard) => inArea(standard, codesInArea)).map((standard) => standard.gradeGroup))];
      if (gradeGroup !== undefined && elsewhere.length > 0) {
        throw new ToolInputError(`'${subject.name}' 과목의 '${String(args.area)}' 영역은 ${gradeGroup} 에는 없고 ${elsewhere.join(', ')} 에 있습니다. grade_group 을 ${elsewhere.join(' 또는 ')} 로 바꾸거나 빼 주세요.`);
      }
      throw new ToolInputError(
        `'${subject.name}' 과목에 '${String(args.area)}' 영역이 없습니다. 있는 영역: ${subject.areas.map((area) => area.name ?? '(영역 없음)').join(', ')}`,
      );
    }
  }
  const results: Array<Record<string, unknown>> = [];
  const used: Levelled[] = [];
  const withoutLevels: string[] = [];
  for (const standard of selected) {
    const levels = curriculum.standardLevelsFor(standard);
    if (!levels) { withoutLevels.push(standard.code); continue; }
    results.push(foundView(curriculum, standard, levels));
    used.push(levels);
  }
  const selectedCodes = new Set(selected.map((standard) => standard.code));
  const areas = withAreas ? areaLevels.filter((area) => area.standardCodes.some((code) => selectedCodes.has(code))) : [];
  used.push(...areas);
  const payload = {
    mode: 'subject',
    subject: view,
    ...(args.area === undefined ? {} : { areaFilter: String(args.area) }),
    ...(gradeGroup === undefined ? {} : { gradeGroupFilter: gradeGroup }),
    count: results.length,
    results,
    ...(withoutLevels.length ? {
      withoutLevels,
      withoutLevelsNotice: `이 코드들은 원 자료에 성취수준이 없습니다. ${DO_NOT_INVENT}`,
    } : {}),
    ...(withAreas ? { areaLevels: areas.map(areaView) } : {}),
    achievementLevelsSource: levelsSource(curriculum, used),
  };
  return capped(curriculum, payload, splitAdvice(args, subject, gradeGroup, withAreas), {
    subject: view,
    areas: subject.areas.map((area) => ({ name: area.name, standardCount: area.standardCount })),
    ...(subject.gradeGroups.length > 1 ? { gradeGroups: subject.gradeGroups } : {}),
    achievementLevelsSource: levelsSource(curriculum, []),
  });
}

/**
 * 과목 답이 너무 클 때 어떻게 나눠 부를지. 영역으로 나눠도 큰 곳(초등 수학 도형과 측정: 세 학년군 57개)이 있어
 * 그다음은 학년군(grade_group)으로 나누게 한다. 안내대로 부르면 상한 안의 답에 닿는다.
 */
function splitAdvice(args: ToolArguments, subject: Subject, gradeGroup: string | undefined, withAreas: boolean): string {
  const groups = subject.gradeGroups.length > 1 ? subject.gradeGroups : [];
  if (args.area === undefined) {
    return 'area 에 영역 이름을 넣어 영역별로 나눠 불러 주세요.' +
      (groups.length ? ` 영역으로 나눠도 크면 grade_group(${groups.join(', ')})도 함께 주세요.` : '');
  }
  if (gradeGroup === undefined && groups.length) {
    return `이 영역도 큽니다. area 와 함께 grade_group(${groups.join(', ')})을 주어 학년군별로 나눠 불러 주세요.`;
  }
  return withAreas ? 'include_area_levels 를 끄거나 codes 로 몇 개씩 나눠 불러 주세요.' : 'codes 로 몇 개씩 나눠 불러 주세요.';
}

export const ACHIEVEMENT_LEVELS_TOOL: ToolDefinition = {
  name: 'get_achievement_levels',
  title: '성취수준',
  requires: 'achievementLevels',
  description: [
    '성취기준별 성취수준(A~E, 초등학교와 일부 과목 A~C)의 수준별 진술문과 영역별 성취수준을 한국교육과정평가원 자료 원문 그대로 가져온다. 평가 기준·수준별 피드백을 만들 때 쓴다.',
    '2022 개정 교육과정 초등학교·중학교·고등학교(공통·선택과목, 외국어·국제 계열 포함) 모든 과목이 있음. 원 자료에 없는 성취기준 몇 개는 없으며, 없으면 없다고 답하니 성취수준을 지어내지 않는다.',
    `성취기준 코드(code 하나 또는 codes 최대 ${MAX_LEVEL_CODES}개)로 찾거나, 과목(subject 또는 subject_id)과 영역(area)으로 찾는다. 과목 이름이 여러 학교급에 있으면(예: 과학) school_level 로 고르고, grade_group(예: 초등학교 3~4학년)을 주면 그 학년군 성취기준만 준다. 영역별 성취수준은 include_area_levels 를 켜면 준다.`,
    '결과마다 학교급(schoolLevel)·학년군(gradeGroup)·수준 체계(levelScale: 초등은 A~C)를 함께 준다.',
    '답마다 achievementLevelsSource(출처, 출처 표시 문구)가 붙는다. 성취수준을 보여 줄 때 이 출처를 함께 밝힌다.',
    'Get achievement level descriptors for Korean 2022 elementary, middle and high school standards (with source attribution).',
  ].join('\n'),
  inputSchema: schema({
    code: text('성취기준 코드 하나 (예: [2국01-01], [9과01-01], [10한사1-01-03], 대괄호 없어도 됨)'),
    codes: {
      type: 'array',
      description: `성취기준 코드 여러 개 (최대 ${MAX_LEVEL_CODES}개, 예: ["[10한사1-01-01]", "[10한사1-01-02]"])`,
      items: { type: 'string', minLength: 1, maxLength: 200 },
      minItems: 1,
      maxItems: MAX_LEVEL_CODES,
    },
    subject: text('과목 이름 (예: 한국사1, 공통수학1). 코드 대신 과목 전체를 볼 때'),
    subject_id: SUBJECT_ID,
    school_level: SCHOOL_LEVEL,
    grade_group: GRADE_GROUP,
    area: text('영역 이름 또는 그 일부 (subject·subject_id 와 함께). 과목 전체가 너무 길 때 나눠 본다'),
    include_area_levels: flag('영역별 성취수준도 함께 받을지', false),
  }),
  run(curriculum, args) {
    const codes = requestedCodes(args);
    const bySubjectAsked = args.subject !== undefined || args.subject_id !== undefined;
    const withAreas = args.include_area_levels === true;
    if (codes.length > 0 && bySubjectAsked) {
      throw new ToolInputError('code·codes(코드로 찾기)와 subject·subject_id(과목으로 찾기)는 함께 쓸 수 없습니다. 하나만 주세요.');
    }
    if (codes.length > 0) {
      if (args.area !== undefined) throw new ToolInputError("'area' 는 subject 나 subject_id 와 함께 씁니다. 과목을 함께 주거나 area 를 빼 주세요.");
      if (args.school_level !== undefined || args.grade_group !== undefined) {
        throw new ToolInputError("'school_level'·'grade_group' 은 subject 나 subject_id 와 함께 씁니다 (코드에는 학교급이 들어 있음). 과목을 함께 주거나 이 인자를 빼 주세요.");
      }
      return byCodes(curriculum, codes, withAreas);
    }
    if (!bySubjectAsked) {
      throw new ToolInputError("성취기준 코드('code' 또는 'codes')나 과목('subject' 또는 'subject_id') 중 하나가 필요합니다. 코드를 모르면 search_curriculum 으로 찾고, 과목 이름을 모르면 list_subjects 로 확인해 주세요.");
    }
    return bySubject(curriculum, args, withAreas);
  },
};
