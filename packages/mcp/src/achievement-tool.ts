/**
 * get_achievement_levels: 성취수준(한국교육과정평가원, 비상업 조건) 조회 도구.
 * 엔진에 성취수준 묶음이 실렸을 때만 tools/list 에 나온다 (requires). 원격 Worker 는 이 묶음을 싣지 않는다.
 */
import {
  squash,
  type AreaAchievementLevels, type Curriculum, type Standard, type StandardAchievementLevels, type Subject,
} from '@teachwright/curriculum/core';

import { MAX_CANDIDATES, SUBJECT_ID, flag, schema, subjectView, text, type ToolDefinition } from './tools.js';
import { ToolInputError, type ToolArguments } from './validate.js';

/** 한 번에 물을 수 있는 성취기준 코드 수. */
export const MAX_LEVEL_CODES = 10;
/** 답(JSON 글자 수) 상한. 넘으면 내용 대신 나눠 부르라는 안내를 준다. */
export const MAX_LEVELS_RESPONSE_CHARS = 40_000;

const SCOPE = '성취수준 데이터는 고등학교 2022 개정 공통·선택과목만 있습니다 (초등학교·중학교, 외국어·국제 계열 선택과목 등은 없음).';
const DO_NOT_INVENT = '성취수준을 지어내지 마세요.';
const CONDITIONS = [
  '비상업적 목적으로만 쓸 수 있습니다 (공공누리 제2유형으로 추정, 한국교육과정평가원 확인 전).',
  '다시 쓸 때는 attribution 의 출처를 함께 밝힙니다.',
  '사람이 원문과 전수 대조하지 않았습니다 (reviewed: false). 학교 제출 문서에 옮길 때는 원문(documents 의 url)과 대조하세요.',
];

type Levelled = { source: StandardAchievementLevels['source']; reviewed: boolean };

/** 모든 답에 붙이는 성취수준 출처와 이용 조건. documents 는 이 답에 쓰인 원 자료만. */
function levelsSource(curriculum: Curriculum, used: readonly Levelled[]): Record<string, unknown> {
  const info = curriculum.achievementLevelsInfo();
  const documents = new Map(used.map(({ source }) => [source.id, {
    id: source.id, document: source.document, url: source.url, publisher: source.publisher, year: source.year,
  }]));
  return {
    publisher: '한국교육과정평가원',
    documents: [...documents.values()],
    license: info?.license.name ?? null,
    licenseUrl: info?.license.url ?? null,
    attribution: info?.license.attribution ?? null,
    conditions: CONDITIONS,
    reviewed: used.length > 0 && used.every((item) => item.reviewed),
  };
}

const levelLabel = (curriculum: Curriculum, id: string): string => (
  curriculum.framework.schoolLevels.find((level) => level.id === id)?.label ?? id
);

function foundView(standard: Standard, levels: StandardAchievementLevels): Record<string, unknown> {
  return {
    code: standard.code,
    status: 'found',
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
    schoolLevel: levelLabel(curriculum, standard.schoolLevel),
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
function capped(payload: Record<string, unknown>, advice: string, extra: Record<string, unknown>): Record<string, unknown> {
  const size = JSON.stringify(payload).length;
  if (size <= MAX_LEVELS_RESPONSE_CHARS) return payload;
  return {
    mode: payload.mode,
    tooLarge: true,
    responseChars: size,
    limit: MAX_LEVELS_RESPONSE_CHARS,
    notice: `답이 너무 큽니다 (약 ${size.toLocaleString('ko-KR')}자, 상한 ${MAX_LEVELS_RESPONSE_CHARS.toLocaleString('ko-KR')}자). ${advice}`,
    ...extra,
  };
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
        notice: `성취기준 코드 '${code}'을(를) 찾지 못했습니다. ${DO_NOT_INVENT}`,
        ...(similar.length ? { similarCodes: similar } : {}),
      });
      continue;
    }
    for (const standard of standards) {
      const levels = curriculum.standardLevelsFor(standard);
      if (!levels) { results.push(noDataView(curriculum, standard)); continue; }
      results.push(foundView(standard, levels));
      used.push(levels);
      if (withAreas) for (const area of curriculum.areaLevelsFor(standard)) areas.set(area.id, area);
    }
  }
  used.push(...areas.values());
  const foundCount = results.filter((item) => item.status === 'found').length;
  const payload = {
    mode: 'codes',
    requested: codes.length,
    foundCount,
    ...(foundCount === 0 ? { notice: `요청한 코드의 성취수준 데이터가 없습니다. ${SCOPE} ${DO_NOT_INVENT}` } : {}),
    results,
    ...(withAreas ? { areaLevels: [...areas.values()].map(areaView) } : {}),
    achievementLevelsSource: levelsSource(curriculum, used),
  };
  return capped(payload, withAreas ? 'include_area_levels 를 끄거나 codes 를 나눠 다시 불러 주세요.' : 'codes 를 나눠 다시 불러 주세요.', {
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
    if (!detail) throw new ToolInputError(`subject_id '${id}'인 과목이 없습니다. list_subjects 로 과목 id를 확인해 주세요 (예: high:사회:한국사1).`);
    return { subject: detail.subject };
  }
  const name = String(args.subject);
  const found = curriculum.findSubjects(name);
  if (found.length === 0) throw new ToolInputError(`'${name}' 과목을 찾지 못했습니다. list_subjects 로 과목 이름을 확인해 주세요.`);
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
      notice: `'${name}'에 맞는, 성취수준이 있는 과목이 ${withLevels.length}개입니다. 아래 후보에서 하나를 골라 subject_id 에 그 id를 넣어 다시 불러 주세요.` +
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
  const all = (curriculum.getSubject(subject.id)?.areas ?? []).flatMap((area) => area.standards);
  let selected = all;
  if (args.area !== undefined) {
    const wanted = squash(String(args.area));
    const codesInArea = new Set(areaLevels.filter((area) => squash(area.area ?? '').includes(wanted)).flatMap((area) => area.standardCodes));
    selected = all.filter((standard) => squash(standard.area ?? '').includes(wanted) || codesInArea.has(standard.code));
    if (selected.length === 0) {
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
    results.push(foundView(standard, levels));
    used.push(levels);
  }
  const selectedCodes = new Set(selected.map((standard) => standard.code));
  const areas = withAreas ? areaLevels.filter((area) => area.standardCodes.some((code) => selectedCodes.has(code))) : [];
  used.push(...areas);
  const payload = {
    mode: 'subject',
    subject: view,
    ...(args.area === undefined ? {} : { areaFilter: String(args.area) }),
    count: results.length,
    results,
    ...(withoutLevels.length ? {
      withoutLevels,
      withoutLevelsNotice: `이 코드들은 원 자료에 성취수준이 없습니다. ${DO_NOT_INVENT}`,
    } : {}),
    ...(withAreas ? { areaLevels: areas.map(areaView) } : {}),
    achievementLevelsSource: levelsSource(curriculum, used),
  };
  return capped(payload, 'area 에 영역 이름을 넣어 영역별로 나눠 불러 주세요.', {
    subject: view,
    areas: subject.areas.map((area) => ({ name: area.name, standardCount: area.standardCount })),
    achievementLevelsSource: levelsSource(curriculum, []),
  });
}

export const ACHIEVEMENT_LEVELS_TOOL: ToolDefinition = {
  name: 'get_achievement_levels',
  title: '성취수준',
  requires: 'achievementLevels',
  description: [
    '성취기준별 성취수준(A~E, 일부 과목 A~C)의 수준별 진술문과 영역별 성취수준을 한국교육과정평가원 자료 원문 그대로 가져온다. 평가 기준·수준별 피드백을 만들 때 쓴다.',
    '고등학교 2022 개정 교육과정(공통·선택과목)만 있음. 초등학교·중학교, 외국어·국제 계열 선택과목 등은 없으며, 없으면 없다고 답하니 성취수준을 지어내지 않는다.',
    `성취기준 코드(code 하나 또는 codes 최대 ${MAX_LEVEL_CODES}개)로 찾거나, 과목(subject 또는 subject_id)과 영역(area)으로 찾는다. 영역별 성취수준은 include_area_levels 를 켜면 준다.`,
    '답마다 achievementLevelsSource(출처, 이용 조건: 비상업·출처 표시·사람 검토 전 reviewed:false)가 붙는다. 성취수준을 보여 줄 때 이 출처와 조건을 함께 밝힌다.',
    'Get achievement level descriptors for Korean 2022 high school standards (non-commercial use only).',
  ].join('\n'),
  inputSchema: schema({
    code: text('성취기준 코드 하나 (예: [10한사1-01-03], 대괄호 없어도 됨)'),
    codes: {
      type: 'array',
      description: `성취기준 코드 여러 개 (최대 ${MAX_LEVEL_CODES}개, 예: ["[10한사1-01-01]", "[10한사1-01-02]"])`,
      items: { type: 'string', minLength: 1, maxLength: 200 },
      minItems: 1,
      maxItems: MAX_LEVEL_CODES,
    },
    subject: text('과목 이름 (예: 한국사1, 공통수학1). 코드 대신 과목 전체를 볼 때'),
    subject_id: SUBJECT_ID,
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
      if (args.area !== undefined) throw new ToolInputError("'area' 는 subject 나 subject_id 와 함께 씁니다.");
      return byCodes(curriculum, codes, withAreas);
    }
    if (!bySubjectAsked) {
      throw new ToolInputError("성취기준 코드('code' 또는 'codes')나 과목('subject' 또는 'subject_id') 중 하나가 필요합니다.");
    }
    return bySubject(curriculum, args, withAreas);
  },
};
