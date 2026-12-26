/**
 * 짧게 부르는 말 ("성취기준: 중2 과학 광합성"). 스킬 없이 데이터 도구만 연결한 앱에서도 첫마디로 알맞은 도구를 고르게 한다.
 * 서버 안내문(server.ts), 도구 설명, 사이트와 README 의 「이렇게 부르세요」 표가 모두 이 목록을 쓴다.
 * 같은 말을 쓰는 스킬(skills/*)이 있으면 스킬이 먼저다.
 */
export interface CallWord {
  /** 부르는 말 (쌍점은 뺀 것) */
  word: string;
  /** 표에 싣는 예시 */
  example: string;
  /** 받는 것 (표에 싣는 말) */
  result: string;
  /** 부를 도구. 첫 도구가 이 말의 대표 도구이고, 서버에 그 도구가 있을 때만 안내한다. */
  tools: readonly string[];
  /** AI 에게 주는 짧은 순서 */
  guide: string;
  /** 같은 말을 쓰는 스킬 */
  skill?: string;
}

export const CALL_WORDS: readonly CallWord[] = [
  {
    word: '성취기준', example: '성취기준: 중2 과학 광합성', result: '성취기준 코드와 원문, 출처',
    tools: ['search_curriculum', 'get_standard'],
    guide: 'search_curriculum (학교급은 school_level, 과목은 subject, 나머지 낱말은 query. 코드를 주면 get_standard)',
  },
  {
    word: '성취수준', example: '성취수준: [9과12-01]', result: '수준별(A~E) 문장과 출처',
    tools: ['get_achievement_levels', 'search_curriculum'],
    guide: 'get_achievement_levels (코드가 없으면 search_curriculum 으로 먼저 찾기)',
  },
  {
    word: '점검', example: '점검: (지도안이나 평가계획 글 붙여 넣기)', result: '틀린 코드, 원문과 다른 문장이 있는 곳',
    tools: ['check_document', 'check_alignment'],
    guide: 'check_document (성취기준과 활동·문항이 맞는지 물으면 check_alignment)',
  },
  {
    word: '학습지', example: '학습지: 중2 과학 광합성 1차시', result: '학습지 한글 파일 링크',
    tools: ['make_worksheet_hwpx'], guide: 'make_worksheet_hwpx', skill: 'worksheet',
  },
  {
    word: '수행평가', example: '수행평가: 중2 과학 광합성 탐구 보고서', result: '채점 기준표 한글 파일 링크',
    tools: ['make_rubric_hwpx'], guide: 'make_rubric_hwpx', skill: 'rubric',
  },
  {
    word: '지도안', example: '지도안: 중2 과학 광합성 1차시', result: '수업지도안 한글 파일 링크',
    tools: ['make_lesson_plan_hwpx'], guide: 'make_lesson_plan_hwpx', skill: 'lesson-plan',
  },
  {
    word: '문항', example: '문항: 중2 과학 광합성 형성평가 5문항', result: '시험지와 정답·해설 한글 파일 링크',
    tools: ['make_exam_hwpx'], guide: 'make_exam_hwpx', skill: 'assessment-items',
  },
];

/** 이 서버에 있는 도구로 부를 수 있는 말만 고른다. */
const usable = (toolNames: ReadonlySet<string>): CallWord[] => CALL_WORDS.filter((item) => toolNames.has(item.tools[0] ?? ''));

/** 서버 안내문에 넣는 글. 부를 수 있는 말이 없으면 빈 문자열. */
export function callWordInstructions(toolNames: ReadonlySet<string>): string {
  const words = usable(toolNames);
  if (words.length === 0) return '';
  const lines = words.map((item) => `"${item.word}:" → ${item.guide}`).join('; ');
  const files = words.some((item) => item.skill);
  return `사용자의 말이 아래 부르는 말로 시작하면 되묻지 말고 그 도구를 쓰세요. ${lines}.`
    + (files ? ' 한글 파일 도구는 먼저 search_curriculum 으로 성취기준을 확인한 뒤 내용을 채워 부릅니다.' : '')
    + ' 같은 말로 시작하는 스킬이 있으면 스킬이 먼저이고, 도구는 그 스킬의 안내에 따라 씁니다.';
}

/** 도구 설명 끝에 붙이는 한 줄. 이 도구가 대표인 부르는 말이 없으면 빈 문자열. */
export function callWordNote(toolName: string): string {
  const item = CALL_WORDS.find((word) => word.tools[0] === toolName);
  if (!item) return '';
  return `"${item.word}:"으로 시작하는 말이면 이 도구를 쓴다 (예: "${item.example}").`
    + (item.skill ? ' 같은 말로 시작하는 스킬이 있으면 스킬을 먼저 쓴다.' : '');
}

/** 도구 설명에 부르는 말을 붙인다. 이름과 입력은 그대로다. */
export function withCallWord(toolName: string, description: string): string {
  const note = callWordNote(toolName);
  return note ? `${description}\n${note}` : description;
}
