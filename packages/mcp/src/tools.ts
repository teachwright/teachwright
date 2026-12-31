import {
  DEFAULT_SEARCH_LIMIT, MAX_SEARCH_LIMIT, MAX_SEARCH_TERMS, editionOf, looksLikeOtherEditionCode, normalizeCode, squash,
  type CoreIdea, type Curriculum, type SearchFilters, type Standard, type StandardAchievementLevels, type Subject,
  FORMER_GRADE_GROUPS, GRADE_GROUPS, currentGradeGroup,
} from '@teachwright/curriculum/core';

import { levelsSource } from './levels-source.js';

import { ToolInputError, type InputSchema, type PropertySpec, type ToolArguments } from './validate.js';

export interface ToolDefinition {
  name: string;
  title: string;
  description: string;
  inputSchema: InputSchema;
  /** 이 도구에 필요한 선택 데이터 묶음. 엔진에 그 묶음이 없으면 tools/list 에 내놓지 않는다 */
  requires?: 'achievementLevels' | 'prerequisiteGraph';
  run: (curriculum: Curriculum, args: ToolArguments) => Record<string, unknown>;
}

const MAX_TEXT_LENGTH = 200;
/** 답(실제로 내보내는 글자 수: 출처 포함, 들여쓴 JSON) 상한. 넘으면 내용 대신 나눠 부르라는 안내를 준다 (모든 도구가 같은 4만 자). */
export const MAX_LIST_RESPONSE_CHARS = 40_000;
export const MAX_SUBJECT_RESPONSE_CHARS = 40_000;

const countBy = (names: readonly string[]): Array<{ name: string; subjectCount: number }> => {
  const counts = new Map<string, number>();
  for (const name of names) counts.set(name, (counts.get(name) ?? 0) + 1);
  return [...counts].map(([name, subjectCount]) => ({ name, subjectCount }));
};
export const MAX_CANDIDATES = 20;

export const text = (description: string, extra: Partial<PropertySpec> = {}): PropertySpec => (
  { type: 'string', description, minLength: 1, maxLength: MAX_TEXT_LENGTH, ...extra }
);
export const flag = (description: string, value: boolean): PropertySpec => ({ type: 'boolean', description, default: value });
export const schema = (properties: Record<string, PropertySpec>, required: string[] = []): InputSchema => (
  { type: 'object', properties, required, additionalProperties: false }
);

export const SCHOOL_LEVEL = text('학교급: 초등학교, 중학교, 고등학교 (elementary, middle, high 도 됨)');
export const GRADE_GROUP = text('학년(군). 뒤의 줄임 표기 여섯 개는 예전 값이며 그대로 받는다', { enum: [...GRADE_GROUPS, ...FORMER_GRADE_GROUPS] });
const CATEGORY = text('과목 구분', { enum: ['공통', '선택', '일반선택', '진로선택', '융합선택'] });
const SUBJECT_GROUP = text('교과(군) 이름 (예: 국어, 과학, 제2외국어). 정확한 이름은 list_subjects 로 확인');

export function schoolLevelId(curriculum: Curriculum, value: ToolArguments[string]): string | undefined {
  if (value === undefined) return undefined;
  const id = curriculum.resolveSchoolLevel(String(value));
  if (!id) {
    const labels = curriculum.framework.schoolLevels.map((level) => level.label).join(', ');
    throw new ToolInputError(`'school_level' 값 '${String(value)}'을(를) 알 수 없습니다. 쓸 수 있는 값: ${labels}`);
  }
  return id;
}

/** 학년(군)과 학교급을 함께 주었을 때 둘이 맞는지 본다. 어긋나면 어느 값이 어긋났는지 알린다. */
export function checkGradeGroupLevel(curriculum: Curriculum, args: ToolArguments): void {
  const schoolLevel = schoolLevelId(curriculum, args.school_level);
  if (!schoolLevel || args.grade_group === undefined) return;
  const group = curriculum.framework.gradeGroups.find((item) => item.id === currentGradeGroup(String(args.grade_group)));
  if (group && group.schoolLevel !== schoolLevel) {
    throw new ToolInputError(`'grade_group' ${String(args.grade_group)} 은(는) ${levelLabel(curriculum, group.schoolLevel)} 학년군이라 'school_level' ${String(args.school_level)} 과(와) 맞지 않습니다. 둘 중 하나를 고치거나 빼 주세요.`);
  }
}

/**
 * 없는 성취기준 코드를 물었을 때의 안내. 비슷한 코드, 다른 개정판(2015 등) 코드일 가능성, 다음에 할 일을 함께 알린다.
 * "코드|과목" 에서 코드는 있는데 과목이 맞지 않는 경우는 그 코드가 쓰이는 과목을 알린다. 모든 코드 도구가 같은 문구를 쓴다.
 */
export function unknownCodeMessage(curriculum: Curriculum, code: string): string {
  const [codePart = '', subjectPart] = code.split('|');
  const elsewhere = subjectPart === undefined ? [] : curriculum.getStandard(codePart);
  if (subjectPart !== undefined && subjectPart.trim() === '' && codePart.trim() !== '') {
    return `성취기준 코드 '${code.trim()}' 의 '|' 뒤에 과목 이름이 없습니다. '코드|과목' 꼴로 과목 이름을 넣거나, 과목 없이 코드만 넣어 주세요.`;
  }
  if (elsewhere.length > 0) {
    return `성취기준 코드 '${codePart.trim()}' 은(는) ${elsewhere.map((item) => `'${item.subject}'`).join(', ')} 과목의 코드라 '${subjectPart!.trim()}' 과목과 맞지 않습니다. ` +
      "'코드|과목' 의 과목 이름을 고치거나, 과목 없이 코드만 넣어 주세요.";
  }
  const similar = curriculum.suggestCodes(codePart);
  const other = looksLikeOtherEditionCode(curriculum, codePart)
    ? ' 2015 개정 등 다른 개정판의 코드일 수 있습니다.' : '';
  return `성취기준 코드 '${code.trim()}'을(를) 찾지 못했습니다.${similar.length ? ` 비슷한 코드: ${similar.join(', ')}.` : ''}${other} ` +
    '이 데이터는 2022 개정 교육과정(초·중·고, 직업계 전문 교과 제외)만 담고 있습니다. ' +
    '코드를 모르면 search_curriculum 으로 낱말을 찾아 코드를 확인하세요. 없는 성취기준을 지어내지 마세요.';
}

/** 검색 결과가 없을 때의 안내. 코드 꼴 검색어나 없는 과목·교과(군) 이름이면 그 사정을 알린다. */
function emptySearchNotice(curriculum: Curriculum, query: string, args: ToolArguments): string {
  const reasons: string[] = [];
  if (/^\d{1,2}[가-힣]/.test(normalizeCode(query)) && /\d-\d/.test(normalizeCode(query))) {
    reasons.push(`'${query}' 는 성취기준 코드 꼴인데 2022 개정 데이터에 없습니다.${looksLikeOtherEditionCode(curriculum, query) ? ' 2015 개정 등 다른 개정판의 코드일 수 있습니다.' : ''}`);
  }
  if (args.subject !== undefined && curriculum.findSubjects(String(args.subject), {}).length === 0) {
    reasons.push(`subject '${String(args.subject)}' 과목이 없습니다 (list_subjects 로 과목 이름을 확인하세요).`);
  }
  if (args.subject_group !== undefined && curriculum.listSubjects({ subjectGroup: String(args.subject_group) }).length === 0) {
    reasons.push(`subject_group '${String(args.subject_group)}' 교과(군)가 없습니다 (list_subjects 를 입력 없이 불러 교과(군) 이름을 확인하세요).`);
  }
  const filtered = ['school_level', 'grade_group', 'subject', 'subject_group', 'category'].some((name) => args[name] !== undefined);
  return `${reasons.length ? `${reasons.join(' ')} ` : ''}찾은 성취기준이 없습니다. ` +
    `${filtered ? '조건(학교급·학년군·과목·교과·구분)을 줄이거나 ' : ''}낱말을 줄이거나 다른 말로 바꿔 보세요. 없는 성취기준을 지어내지 마세요.`;
}

function filtersFrom(curriculum: Curriculum, args: ToolArguments): SearchFilters {
  const filters: SearchFilters = {};
  checkGradeGroupLevel(curriculum, args);
  const schoolLevel = schoolLevelId(curriculum, args.school_level);
  if (schoolLevel) filters.schoolLevel = schoolLevel;
  if (args.grade_group !== undefined) filters.gradeGroup = currentGradeGroup(String(args.grade_group));
  if (args.subject_group !== undefined) filters.subjectGroup = String(args.subject_group);
  if (args.category !== undefined) filters.category = String(args.category);
  if (args.subject !== undefined) filters.subject = String(args.subject);
  return filters;
}

export const levelLabel = (curriculum: Curriculum, id: string): string => (
  curriculum.framework.schoolLevels.find((level) => level.id === id)?.label ?? id
);

/** 어느 개정의 문장인지. 2015 고시의 문장도 2022 개정 교육과정에서 쓰는 것이라 그 사정을 함께 적는다. */
const editionLabel = (item: Standard | Subject): string => (
  editionOf(item) === '2015' ? '2015 개정 고시의 문장 (2022 개정 교육과정에서 그대로 쓰는 과목)' : '2022 개정'
);

function standardView(curriculum: Curriculum, standard: Standard, withExplanation: boolean): Record<string, unknown> {
  return {
    id: standard.id,
    code: standard.code,
    statement: standard.statement,
    curriculumEdition: editionLabel(standard),
    ...(withExplanation ? { explanation: standard.explanation } : { hasExplanation: standard.explanation !== null }),
    schoolLevel: levelLabel(curriculum, standard.schoolLevel),
    gradeGroup: standard.gradeGroup,
    subjectGroup: standard.subjectGroup,
    subject: standard.subject,
    category: standard.category,
    area: standard.area,
    origin: standard.origin,
    reviewed: standard.reviewed,
    sourceDocument: standard.source.document ?? standard.source.book,
  };
}

export function subjectView(curriculum: Curriculum, subject: Subject): Record<string, unknown> {
  return {
    id: subject.id,
    name: subject.name,
    curriculumEdition: editionLabel(subject),
    schoolLevel: levelLabel(curriculum, subject.schoolLevel),
    subjectGroup: subject.subjectGroup,
    gradeGroups: subject.gradeGroups,
    categories: subject.categories,
    standardCount: subject.standardCount,
    sourceDocument: subject.source.document ?? subject.source.book,
  };
}

export function coreIdeaView(idea: CoreIdea): Record<string, unknown> {
  return { id: idea.id, statement: idea.statement, origin: idea.origin, reviewed: idea.reviewed };
}

export const coreIdeaSource = (idea: CoreIdea): string => (
  `교육부 고시 제2022-33호 [${idea.source.book}]${idea.source.page ? ` 원문 ${idea.source.page}쪽` : ''}`
);

/** 모든 답에 붙이는 출처 (고시 번호, 데이터 출처, 라이선스). */
export function sourceView(curriculum: Curriculum): Record<string, unknown> {
  const citation = curriculum.citation();
  return {
    curriculum: citation.framework,
    notices: citation.notices,
    dataSource: citation.dataSource,
    dataSourceUrl: citation.dataSourceUrl,
    license: citation.license,
    citation: citation.text,
    notes: citation.notes,
  };
}

/** 도구 결과를 실제로 내보내는 글자열로 만든다 (출처를 붙이고 들여쓴 JSON). 크기 상한도 이 글자열로 잰다. */
export function renderResult(curriculum: Curriculum, payload: Record<string, unknown>): string {
  return JSON.stringify({ ...payload, source: sourceView(curriculum) }, null, 2);
}

/**
 * 내용을 다 만든 뒤 실제로 내보낼 글자열(renderResult: 출처 포함, 들여쓴 JSON)이 상한을 넘으면 내용 대신 나눠 부르라는 안내로 바꾼다.
 * advice 는 어떻게 나눠 부를지, extra 는 안내와 함께 남길 값(과목, 영역 목록 등)이다.
 */
export function capResponse(
  curriculum: Curriculum, payload: Record<string, unknown>, limit: number, advice: string, extra: Record<string, unknown>,
): Record<string, unknown> {
  const size = renderResult(curriculum, payload).length;
  if (size <= limit) return payload;
  return {
    tooLarge: true,
    responseChars: size,
    limit,
    notice: `답이 너무 큽니다 (약 ${size.toLocaleString('ko-KR')}자, 상한 ${limit.toLocaleString('ko-KR')}자). ${advice}`,
    ...extra,
  };
}

/**
 * 영역 이름 입력을 비교용으로 바꾼다. 안 줬으면 null.
 * "·" 처럼 띄어쓰기·가운뎃점뿐이라 정규화하면 비는 값은 모든 영역과 맞아 버리므로 입력 오류로 본다.
 */
export function areaKey(value: ToolArguments[string]): string | null {
  if (value === undefined) return null;
  const key = squash(String(value));
  if (key === '') throw new ToolInputError(`'area' 값 '${String(value)}'에 영역 이름이 없습니다. 영역 이름이나 그 일부를 넣어 주세요.`);
  return key;
}

/** 성취기준과 핵심 아이디어를 이은 방식(link)마다 붙이는 설명. 연결은 고시가 정한 것이 아니라 이름으로 이은 것이다. */
export const CORE_IDEA_LINK_NOTES: Readonly<Record<'area' | 'subject' | 'none', string>> = {
  area: '과목과 영역 이름이 같아 기계적으로 이은 것입니다. 고시가 성취기준마다 정한 연결은 아닙니다.',
  subject: '이 과목은 영역별 핵심 아이디어가 따로 없어 과목 전체의 핵심 아이디어를 보여 줍니다.',
  none: '이 성취기준의 영역과 이름이 같은 핵심 아이디어 영역이 없습니다. get_core_ideas 로 과목 전체를 확인하세요.',
};

export const SUBJECT_NAME = (example: string): PropertySpec => text(`과목 이름 (예: ${example}). subject 나 subject_id 중 하나는 꼭 준다`);
export const SUBJECT_ID = text('과목 id (예: middle:과학:과학). list_subjects 나 후보 목록에서 확인한 값. 주면 subject 보다 먼저 쓴다');

export type SubjectChoice = { subject: Subject } | { candidates: Record<string, unknown> };

/** subject_id 로 고른 과목과 school_level(주었을 때)의 학교급이 같은지 검사한다. 다르면 어느 값이 어긋났는지 알린다. */
export function checkSubjectSchoolLevel(curriculum: Curriculum, args: ToolArguments, subject: Subject): void {
  const schoolLevel = schoolLevelId(curriculum, args.school_level);
  if (schoolLevel && schoolLevel !== subject.schoolLevel) {
    throw new ToolInputError(`'subject_id' ${String(args.subject_id)} 은(는) ${levelLabel(curriculum, subject.schoolLevel)} 과목이라 'school_level' ${String(args.school_level)} 과(와) 맞지 않습니다. 둘 중 하나를 고치거나 빼 주세요.`);
  }
}

/** 과목 이름으로 과목을 찾지 못했을 때의 안내. 교과(군) 이름을 과목 이름으로 쓴 경우(통합교과 등)는 그렇다고 알린다. */
export function subjectNotFoundMessage(curriculum: Curriculum, name: string, schoolLevel?: string): string {
  const where = schoolLevel ? ` (${levelLabel(curriculum, schoolLevel)})` : '';
  const isGroup = squash(name) !== '' && curriculum.listSubjects({ subjectGroup: name, ...(schoolLevel ? { schoolLevel } : {}) }).length > 0;
  return `'${name}' 과목을 찾지 못했습니다${where}. ` + (isGroup
    ? `'${name}' 은(는) 교과(군) 이름입니다. list_subjects 에 subject_group: '${name}' 을 주어 그 교과(군)의 과목 이름이나 id 를 확인한 뒤 다시 불러 주세요.`
    : 'list_subjects 로 과목 이름을 확인해 주세요 (입력 없이 부르면 교과(군) 목록, school_level 이나 subject_group 을 주면 과목 목록).');
}

/** 없는 과목 id 의 안내. 두 과목으로 나뉜 예전 id(공통영어1·2 등)면 지금 id 들을 알려 준다. */
export function unknownSubjectIdMessage(curriculum: Curriculum, id: string, example: string): string {
  const now = id.includes(':') ? curriculum.findSubjects(id) : [];
  return now.length > 1
    ? `subject_id '${id}' 은(는) 예전 id 이고 지금은 과목이 나뉘어 있습니다. ${now.map((subject) => subject.id).join(', ')} 중 하나로 다시 불러 주세요.`
    : `subject_id '${id}'인 과목이 없습니다. list_subjects 로 과목 id를 확인해 주세요 (예: ${example}).`;
}

/**
 * 과목 하나를 고른다. 이름이 여러 과목과 맞으면 오류를 내지 않고 후보들의 요약을 돌려준다
 * (통합사회1·통합사회2처럼 학교급으로도 가를 수 없는 경우가 있다).
 */
export function resolveSubject(curriculum: Curriculum, args: ToolArguments): SubjectChoice {
  if (args.subject_id !== undefined) {
    const id = String(args.subject_id);
    const detail = curriculum.getSubject(id);
    if (!detail) {
      throw new ToolInputError(unknownSubjectIdMessage(curriculum, id, 'middle:과학:과학'));
    }
    checkSubjectSchoolLevel(curriculum, args, detail.subject);
    return { subject: detail.subject };
  }
  if (args.subject === undefined) throw new ToolInputError("'subject'(과목 이름) 또는 'subject_id'(과목 id) 중 하나가 필요합니다. 과목 이름을 모르면 list_subjects 로 확인해 주세요.");
  const name = String(args.subject);
  const schoolLevel = schoolLevelId(curriculum, args.school_level);
  const found = curriculum.findSubjects(name, schoolLevel ? { schoolLevel } : {});
  if (found.length === 1) return { subject: found[0]! };
  if (found.length === 0) throw new ToolInputError(subjectNotFoundMessage(curriculum, name, schoolLevel));
  const shown = found.slice(0, MAX_CANDIDATES);
  return {
    candidates: {
      matchCount: found.length,
      notice: `'${name}'에 맞는 과목이 ${found.length}개입니다. 아래 후보에서 하나를 골라 subject_id 에 그 id를 넣어 다시 불러 주세요.` +
        (found.length > shown.length ? ` (앞의 ${shown.length}개만 보여 줍니다. 이름을 더 정확히 쓰거나 school_level 로 좁혀 보세요.)` : ''),
      candidates: shown.map((subject) => ({ ...subjectView(curriculum, subject), areas: subject.areas.map((area) => area.name) })),
    },
  };
}

const LEVELS_HINT = '이 성취기준의 성취수준(수준별 진술문)은 get_achievement_levels 로 볼 수 있습니다.';

/** get_standard 에 붙이는 성취수준: 성취기준 정보는 이미 위에 있으니 수준 부분만. 영역별 성취수준은 get_achievement_levels 로. */
function levelsInStandard(levels: StandardAchievementLevels): Record<string, unknown> {
  return {
    sourceSubject: levels.sourceSubject,
    levelScale: levels.levelScale,
    levels: levels.levels,
    sourceId: levels.source.id,
    origin: levels.origin,
    reviewed: levels.reviewed,
    areaLevels: '영역별 성취수준은 get_achievement_levels (include_area_levels: true) 로 볼 수 있습니다.',
  };
}

/** 교육과정 조회 기본 도구 다섯 개. 단원 맥락·정렬 점검·성취수준 도구는 따로 있고, 전체 목록은 server.ts 의 TOOLS. */
export const BASE_TOOLS: ToolDefinition[] = [
  {
    name: 'search_curriculum',
    title: '성취기준 검색',
    description: [
      '2022 개정 교육과정(초·중·고)의 성취기준을 낱말로 찾는다. 성취기준을 인용하거나 수업·평가를 설계하기 전에 반드시 이 도구로 실제 문장과 코드를 확인한다.',
      '낱말이 성취기준 문장, 영역, 과목, 해설, 코드에 들어 있는지 보고 점수순으로 돌려준다. 여러 낱말은 띄어 쓴다 (모두 든 것 우선).',
      '결과마다 어느 개정의 문장인지(curriculumEdition), 코드, 고시 원문 문장, 학교급, 학년(군), 과목, 영역이 있고, 답 전체에 출처(고시 번호, 데이터 출처)가 붙는다.',
      'Search achievement standards of the Korean 2022 national curriculum by keyword.',
    ].join('\n'),
    inputSchema: schema({
      query: text(`찾을 낱말 (예: "광합성", "분수 덧셈", "기후 변화"). 낱말은 ${MAX_SEARCH_TERMS}개까지`),
      school_level: SCHOOL_LEVEL,
      grade_group: GRADE_GROUP,
      subject: text('과목 이름 또는 그 일부 (예: 공통수학1). "과학", "사회"처럼 교과 이름을 넣으면 그 교과의 과목(통합과학1, 물리학 등)을 모두 찾는다'),
      subject_group: SUBJECT_GROUP,
      category: CATEGORY,
      include_explanation: flag('성취기준 해설도 함께 받을지', false),
      limit: { type: 'integer', description: '받을 개수', minimum: 1, maximum: MAX_SEARCH_LIMIT, default: DEFAULT_SEARCH_LIMIT },
      offset: { type: 'integer', description: '건너뛸 개수 (다음 쪽을 볼 때)', minimum: 0, maximum: 10000, default: 0 },
    }, ['query']),
    run(curriculum, args) {
      const filters = filtersFrom(curriculum, args);
      const result = curriculum.search(String(args.query), { ...filters, limit: Number(args.limit), offset: Number(args.offset), expand: true });
      return {
        query: result.query,
        matchMode: result.matchMode,
        ...(result.matchMode === 'any' && result.total > 0
          ? { notice: '모든 낱말이 들어 있는 성취기준이 없어, 낱말이 하나라도 든 것을 보여 줍니다.' } : {}),
        ...(result.total === 0 ? { notice: emptySearchNotice(curriculum, String(args.query), args) } : {}),
        total: result.total,
        offset: result.offset,
        returned: result.hits.length,
        results: result.hits.map((hit) => ({
          ...standardView(curriculum, hit.standard, args.include_explanation === true),
          score: hit.score,
          matchedIn: hit.matchedIn,
        })),
      };
    },
  },
  {
    name: 'get_standard',
    title: '성취기준 조회',
    description: [
      '성취기준 코드(예: [9과01-01], 대괄호는 없어도 됨)로 고시 원문 문장과 해설, 학교급, 과목, 영역, 이어진 핵심 아이디어를 가져온다.',
      '코드 하나가 두 과목에 쓰인 경우(11개)에는 둘 다 돌려준다. 없는 코드면 비슷한 코드를 알려 준다.',
      '성취수준 데이터가 실린 서버에서는 그 성취기준의 성취수준(수준 체계와 수준별 진술문, 한국교육과정평가원 자료)도 함께 주고 achievementLevelsSource 에 출처를 붙인다. 보여 줄 때 이 출처를 함께 밝힌다. include_achievement_levels 를 끄면 한 줄 안내만 준다.',
      'Get one achievement standard of the Korean 2022 national curriculum by its code.',
    ].join('\n'),
    inputSchema: schema({
      code: text('성취기준 코드 (예: [9과01-01], 9과01-01). "코드|과목"으로 과목을 지정할 수 있음'),
      include_core_ideas: flag('이어진 핵심 아이디어도 함께 받을지', true),
      include_achievement_levels: flag('성취수준(수준별 진술문)도 함께 받을지 (성취수준 데이터가 실린 서버에서만)', true),
    }, ['code']),
    run(curriculum, args) {
      const code = String(args.code);
      const found = curriculum.getStandard(code);
      if (found.length === 0) {
        throw new ToolInputError(unknownCodeMessage(curriculum, code));
      }
      const withLevels = args.include_achievement_levels !== false;
      const used = found.flatMap((standard) => {
        const levels = curriculum.standardLevelsFor(standard);
        return levels ? [levels] : [];
      });
      return {
        count: found.length,
        ...(found.length > 1 ? { notice: '이 코드는 두 과목에 함께 쓰입니다. 과목을 확인하고 맞는 것을 고르세요.' } : {}),
        ...(withLevels && used.length > 0 ? { achievementLevelsSource: levelsSource(curriculum, used) } : {}),
        standards: found.map((standard) => {
          const levels = curriculum.standardLevelsFor(standard);
          const view = {
            ...standardView(curriculum, standard, true),
            ...(levels ? { achievementLevels: withLevels ? levelsInStandard(levels) : LEVELS_HINT } : {}),
          };
          if (args.include_core_ideas !== true) return view;
          const linked = curriculum.coreIdeasForStandard(standard);
          return {
            ...view,
            coreIdeas: {
              link: linked.link,
              linkNote: CORE_IDEA_LINK_NOTES[linked.link],
              linkOrigin: 'interpretation',
              items: linked.coreIdeas.map((idea) => ({ ...coreIdeaView(idea), domain: idea.domain, source: coreIdeaSource(idea) })),
            },
          };
        }),
      };
    },
  },
  {
    name: 'list_subjects',
    title: '과목 목록',
    description: [
      '2022 개정 교육과정의 과목 목록(327개)을 학교급, 교과(군), 과목 구분, 학년(군)으로 좁혀 보여 준다. 과목마다 id, 학년(군), 구분, 성취기준 수가 있다.',
      '입력 없이 부르면 학교급별 교과(군) 요약만 준다 (전체 목록은 길어서). 과목 이름이나 id를 확인한 뒤 get_subject 를 쓴다.',
      'List subjects of the Korean 2022 national curriculum.',
    ].join('\n'),
    inputSchema: schema({
      school_level: SCHOOL_LEVEL,
      subject_group: SUBJECT_GROUP,
      category: CATEGORY,
      grade_group: GRADE_GROUP,
    }),
    run(curriculum, args) {
      const filters = filtersFrom(curriculum, args);
      if (Object.keys(filters).length === 0) {
        return {
          notice: '전체 과목은 327개입니다. school_level 이나 subject_group 을 주면 과목 목록을 받습니다.',
          totalSubjects: curriculum.listSubjects().length,
          schoolLevels: curriculum.framework.schoolLevels.map((level) => ({
            schoolLevel: level.label,
            subjectCount: curriculum.listSubjects({ schoolLevel: level.id }).length,
            subjectGroups: curriculum.listSubjectGroups({ schoolLevel: level.id }),
          })),
        };
      }
      const subjects = curriculum.listSubjects(filters);
      const payload = {
        count: subjects.length,
        ...(subjects.length === 0 ? { notice: '조건에 맞는 과목이 없습니다. 입력 없이 불러 교과(군) 이름을 확인해 보세요.' } : {}),
        subjects: subjects.map((subject) => subjectView(curriculum, subject)),
      };
      // 고등학교 전체(285개)처럼 길면 과목 대신 교과(군)별 개수를 주고 좁혀 부르게 한다.
      return capResponse(curriculum, payload, MAX_LIST_RESPONSE_CHARS, 'subject_group(교과군)이나 category(과목 구분), grade_group 을 더 주어 좁혀 다시 불러 주세요.', {
        count: subjects.length,
        subjectGroups: countBy(subjects.map((subject) => `${levelLabel(curriculum, subject.schoolLevel)} ${subject.subjectGroup}`)),
      });
    },
  },
  {
    name: 'get_subject',
    title: '과목의 성취기준',
    description: [
      '과목 하나의 성취기준 전체를 영역별로 묶어 보여 준다 (단원 설계, 진도 계획, 평가 계획에 쓴다).',
      '이름이 여러 과목과 맞으면(초등·중학교 "과학", "통합사회" → 통합사회1·통합사회2) 오류 대신 후보 과목의 요약(id, 학년군, 구분, 성취기준 수, 영역)을 준다. 그중 하나를 subject_id 로 다시 부른다. area 를 주면 그 영역만 준다.',
      'Get all achievement standards of one subject, grouped by area.',
    ].join('\n'),
    inputSchema: schema({
      subject: SUBJECT_NAME('과학, 공통수학1'),
      subject_id: SUBJECT_ID,
      school_level: SCHOOL_LEVEL,
      area: text('영역 이름 또는 그 일부 (예: 생물의 구성과 다양성)'),
      include_explanation: flag('성취기준 해설도 함께 받을지 (과목이 크면 답이 길어짐)', false),
    }),
    run(curriculum, args) {
      const choice = resolveSubject(curriculum, args);
      if ('candidates' in choice) return choice.candidates;
      const { subject } = choice;
      const detail = curriculum.getSubject(subject.id)!;
      const wanted = areaKey(args.area);
      const areas = detail.areas.filter((area) => wanted === null || squash(area.name ?? '').includes(wanted));
      if (areas.length === 0) {
        throw new ToolInputError(
          `'${subject.name}' 과목에 '${String(args.area)}' 영역이 없습니다. 있는 영역: ${detail.areas.map((area) => area.name ?? '(영역 없음)').join(', ')}`,
        );
      }
      const view = subjectView(curriculum, subject);
      const payload = {
        subject: view,
        areaCount: areas.length,
        areas: areas.map((area) => ({
          name: area.name,
          standardCount: area.standards.length,
          standards: area.standards.map((standard) => ({
            code: standard.code,
            statement: standard.statement,
            ...(args.include_explanation === true ? { explanation: standard.explanation } : {}),
            gradeGroup: standard.gradeGroup,
          })),
        })),
      };
      return capResponse(curriculum, payload, MAX_SUBJECT_RESPONSE_CHARS, 'area 에 영역 이름을 넣어 영역별로 나눠 부르거나 include_explanation 을 꺼서 줄여 주세요.', {
        subject: view,
        areas: areas.map((area) => ({ name: area.name, standardCount: area.standards.length })),
      });
    },
  },
  {
    name: 'get_core_ideas',
    title: '핵심 아이디어',
    description: [
      '과목의 핵심 아이디어(교육과정 내용 체계표의 문장)를 영역별로 보여 준다. 단원의 큰 개념과 탐구 질문을 잡을 때 쓴다.',
      '문장은 고시 원문이고, 과목과의 연결은 과목 이름으로 맞춘 것이다. 데이터에 없는 과목이면 없다고 답하니 지어내지 않는다.',
      '이름이 여러 과목과 맞으면 후보 과목의 요약을 주니, 그중 하나를 subject_id 로 다시 부른다.',
      'Get the core ideas (big ideas) of a subject in the Korean 2022 national curriculum.',
    ].join('\n'),
    inputSchema: schema({
      subject: SUBJECT_NAME('수학, 통합과학1'),
      subject_id: SUBJECT_ID,
      school_level: SCHOOL_LEVEL,
      domain: text('내용 영역 이름 (예: 수와 연산). 안 주면 과목 전체'),
    }),
    run(curriculum, args) {
      const choice = resolveSubject(curriculum, args);
      if ('candidates' in choice) return choice.candidates;
      const { subject } = choice;
      const all = curriculum.getCoreIdeas(subject.id);
      const groups = args.domain === undefined ? all : curriculum.getCoreIdeas(subject.id, String(args.domain));
      if (all.length === 0) {
        return {
          subject: subjectView(curriculum, subject),
          count: 0,
          notice: '이 과목의 핵심 아이디어는 데이터에 없습니다. 지어내지 말고 고시 원문(교육과정 내용 체계표)을 확인해 주세요.',
          groups: [],
        };
      }
      if (groups.length === 0) {
        throw new ToolInputError(
          `'${subject.name}' 과목에 '${String(args.domain)}' 영역의 핵심 아이디어가 없습니다. 있는 영역: ${all.map((group) => group.domain ?? '(과목 전체)').join(', ')}`,
        );
      }
      return {
        subject: subjectView(curriculum, subject),
        count: groups.reduce((sum, group) => sum + group.coreIdeas.length, 0),
        linkNote: '핵심 아이디어 문장은 고시 원문입니다. 과목과의 연결은 과목 이름으로 맞춘 것입니다 (linkOrigin: interpretation).',
        groups: groups.map((group) => ({
          subjectTitle: group.subjectTitle,
          domain: group.domain,
          source: coreIdeaSource(group.coreIdeas[0]!),
          coreIdeas: group.coreIdeas.map(coreIdeaView),
        })),
      };
    },
  },
];
