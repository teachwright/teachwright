/**
 * 원격 MCP 가 만드는 한글 문서 종류: 이름·설명·입력 꼴과, 받은 값을 검사하고 파일을 만드는 법.
 *
 * 문서마다 도구를 따로 둔다 (ChatGPT 가 "채점 기준표 만들어 줘"에 맞는 도구를 이름으로 고르고, 입력 꼴이 작고 분명하게).
 * 입력은 스킬 스크립트(make_rubric_form.py·make_lesson_form.py)의 JSON 과 같아서, 스킬 안내를 그대로 따를 수 있다.
 * 링크 보관·한도는 tool.ts 의 documentTool 이 모든 문서에 똑같이 붙인다.
 */
import { HWPX_LIMITS, HwpxInputError, buildWorksheetHwpx, parseWorksheetSpec } from './build.js';
import { EXAM_LIMITS, answerLines, answerWarnings, prepareExam, writtenNotice } from './exam.js';
import {
  EXAM_HINTS, LESSON_HINTS, RUBRIC_HINTS, WORKSHEET_HINTS, examMisplaced, ignoredNotes, isBlank, lessonMisplaced,
  rejectLostFields, rubricMisplaced, withoutBlanks, worksheetMisplaced,
} from './fields.js';
import { LESSON_LIMITS, lessonTitle, prepareLesson } from './lesson.js';
import { METHODS, RUBRIC_LIMITS, baseWarnings, prepareRubric, scoreNotices } from './rubric.js';

export const TOOL_NAME = 'make_worksheet_hwpx';
export const RUBRIC_TOOL_NAME = 'make_rubric_hwpx';
export const LESSON_TOOL_NAME = 'make_lesson_plan_hwpx';
export const EXAM_TOOL_NAME = 'make_exam_hwpx';

/** 검사를 마친 입력: 파일 이름과, 한도 문을 지난 뒤에 부를 만들기. */
export interface PreparedDocument {
  fileName: string;
  /** 파일은 만들되 응답에 함께 알릴 것 */
  warnings?: string[];
  /** 응답에 늘 넣는 안내 */
  notes?: string[];
  build(moment: Date): Promise<Uint8Array>;
}

export interface HwpxDocument {
  name: string;
  title: string;
  /** 오류 안내에 쓰는 문서 이름 (예: 학습지, 채점 기준표). */
  noun: string;
  /** 문서마다 다른 설명 (공통 안내는 documentTool 이 붙인다). */
  description: string[];
  inputSchema: { type: 'object'; [key: string]: unknown };
  /** 받은 값을 검사한다. 잘못된 값은 HwpxInputError. 파일은 아직 만들지 않는다. */
  prepare(input: unknown): PreparedDocument;
}

/** 파일 이름: 제목에서 경로·제어 문자를 빼고 60자까지. 없으면 fallback(기본 "학습지"). */
export function safeFileName(title: string | undefined, fallback = '학습지'): string {
  // 짝 없는 서로게이트(\p{Cs})는 링크로 바꿀 수 없어 뺀다. 60자는 코드 포인트로 세어 이모지를 반으로 가르지 않는다
  // eslint-disable-next-line no-control-regex
  const cleaned = (title ?? '').replace(/\p{Cs}/gu, '').replace(/[\\/:*?"<>|\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim();
  const base = Array.from(cleaned).slice(0, 60).join('').trim();
  return `${base || fallback}.hwpx`;
}

const STANDARD_RULE = '성취기준은 먼저 search_curriculum·get_standard 로 확인한 코드와 문장만 넣으세요.';
const EQUATION_RULE = '글 속 {{x^2+1}}, {{1 over 2}} 처럼 {{ }} 로 감싼 식은 한글 수식이 됩니다 (안쪽은 한글 수식 문법, 한글·역슬래시 금지).';
const text = (description: string): Record<string, unknown> => ({ type: 'string', description });
const texts = (description: string): Record<string, unknown> => ({ type: 'array', items: { type: 'string' }, description });

// ---------------------------------------------------------------- 학습지

const BLOCK_SCHEMA = {
  type: 'object',
  properties: {
    type: { type: 'string', enum: ['heading', 'paragraph', 'bullets', 'numbered', 'table', 'answer_box', 'blank', 'page_break'] },
    text: text('heading·paragraph 글. **굵게**, __굵게+밑줄__. 줄을 바꾸려면 실제 줄바꿈을 넣으세요'),
    level: { type: 'integer', minimum: 1, maximum: 6, description: 'heading 단계 (1 큰 글씨, 2 이상 작은 글씨)' },
    align: { type: 'string', enum: ['justify', 'left', 'center', 'right'] },
    items: { type: 'array', items: { type: 'string' }, maxItems: HWPX_LIMITS.items, description: 'bullets·numbered 항목' },
    start: { type: 'integer', minimum: 1, maximum: 99, description: 'numbered 시작 번호' },
    header: { type: 'array', items: { type: 'string' }, maxItems: HWPX_LIMITS.tableCols, description: 'table 머리행' },
    rows: { type: 'array', items: { type: 'array', items: { type: 'string' } }, maxItems: HWPX_LIMITS.tableRows, description: 'table 행 (빈 칸은 "")' },
    widths: { type: 'array', items: { type: 'number' }, description: 'table 열 너비 비율' },
    lines: { type: 'integer', minimum: 1, maximum: HWPX_LIMITS.answerLines, description: 'answer_box 줄 수 (학생이 답을 쓰는 빈 칸)' },
  },
  required: ['type'],
};

const WORKSHEET_SCHEMA: HwpxDocument['inputSchema'] = {
  type: 'object',
  properties: {
    title: text('맨 위 가운데 큰 제목 (파일 이름에도 씀)'),
    blocks: { type: 'array', items: BLOCK_SCHEMA, minItems: 1, maxItems: HWPX_LIMITS.blocks, description: '위에서부터 차례로 놓을 블록' },
  },
  required: ['blocks'],
  additionalProperties: false,
};

export const WORKSHEET_DOCUMENT: HwpxDocument = {
  name: TOOL_NAME,
  title: '학습지 한글 파일 만들기',
  noun: '학습지',
  description: [
    '학습지 내용을 받아 한글(hwpx) 파일을 만들고, 1시간 동안 받을 수 있는 링크를 돌려줍니다.',
    '앱에서 한글 파일을 직접 만들 수 없을 때 씁니다. 성취기준은 먼저 search_curriculum·get_standard 로 확인한 문장만 넣으세요.',
  ],
  inputSchema: WORKSHEET_SCHEMA,
  prepare(input) {
    const { lost, ignored } = worksheetMisplaced(input);
    rejectLostFields(input, WORKSHEET_SCHEMA, WORKSHEET_HINTS, lost);
    const spec = parseWorksheetSpec(withoutBlanks(input, WORKSHEET_SCHEMA));
    return { fileName: safeFileName(spec.title), notes: ignoredNotes(ignored), build: (moment) => buildWorksheetHwpx(spec, moment) };
  },
};

// ---------------------------------------------------------------- 수행평가 채점 기준표

const SCORE_OR_TEXT = { anyOf: [{ type: 'number' }, { type: 'string' }] };

const RUBRIC_TASK_SCHEMA = {
  type: 'object',
  properties: {
    title: text('표 위 제목. 번호까지 그대로 씁니다 (예: "1. 생활 속 명제 발표하기")'),
    standards: { ...texts(`성취기준 한 줄씩 ("[10공수2-02-04] 명제와 조건의 뜻을 …"). ${STANDARD_RULE} 성취기준 사이에 "~"만 쓴 줄을 두면 가운데 정렬`), maxItems: RUBRIC_LIMITS.standards },
    methods: { ...texts(`■로 칠할 평가 방법: ${METHODS.join(', ')} 가운데에서. "기타(관찰)"처럼 괄호를 붙일 수 있음`), maxItems: RUBRIC_LIMITS.methods },
    timing: text('평가 시기 (예: "5월 3주"). 선생님이 말한 때만. 주면 평가 방법 아래에 행이 생긴다'),
    areas: {
      type: 'array',
      minItems: 1,
      maxItems: RUBRIC_LIMITS.areas,
      description: '평가 영역. 선생님이 만점을 말하면 그 점수로, 말하지 않으면 모든 요소 만점의 합이 30점이 되게 나누고 답에서 만점 30점이 맞는지 물어보세요 (점수를 쓰지 않는 초등 표는 단계 이름만). 영역 만점은 요소 만점의 합, 요소 만점은 수준 점수 가운데 가장 큰 값 (자동 계산)',
      items: {
        type: 'object',
        properties: {
          name: text('평가 영역 이름'),
          elements: {
            type: 'array',
            minItems: 1,
            maxItems: RUBRIC_LIMITS.elements,
            items: {
              type: 'object',
              properties: {
                name: text('평가 요소 이름'),
                levels: {
                  type: 'array',
                  minItems: 1,
                  maxItems: RUBRIC_LIMITS.levels,
                  items: { type: 'array', items: SCORE_OR_TEXT, minItems: 2, maxItems: 2 },
                  description: '수준별 [기준 문장, 점수] 목록. 높은 수준부터, 점수는 수 (예: [["…을 근거와 함께 설명함", 10], ["…을 설명함", 8]]). 점수를 쓰지 않는 초등은 점수 자리에 단계 이름 (예: [["…을 설명함", "잘함"], ["…을 말함", "보통"]]). 둘을 섞지 않음',
                },
                feedback: text('가장 낮은 수준 학생에게 줄 다음 행동 (선택). 있으면 표 아래 "피드백 계획"에 한 줄'),
              },
              required: ['name', 'levels'],
            },
          },
        },
        required: ['name', 'elements'],
      },
    },
    base: {
      type: 'array',
      items: { type: 'array', items: { type: 'string' }, minItems: 2, maxItems: 2 },
      maxItems: RUBRIC_LIMITS.base,
      description: '기본점수·예외 행 [글, 점수 글]. 점수는 학교 규정이 정하므로 선생님이 준 값만 적고, 모르면 지어내지 말고 "○점 [확인 필요]"로 적은 뒤 답변에서도 확인할 값으로 알리세요 (예: ["수행과정 미참여 또는 미제출 (기본점수)", "○점 [확인 필요]"]). 없으면 행을 뺌',
    },
    notes: { ...texts('학생 유의사항 줄 (선택). 없으면 양식의 AI 활용 유의사항 4줄, 빈 목록 []이면 유의사항을 넣지 않음'), maxItems: RUBRIC_LIMITS.notes },
    scale: { type: 'array', items: SCORE_OR_TEXT, maxItems: RUBRIC_LIMITS.scale, description: '학교가 정한 평가 척도가 있을 때만 적습니다. 보통 비워 두세요: 서버가 요소별 수준 점수를 더해 실제로 나올 수 있는 합을 큰 것부터 모두 적습니다. 「30~25」 같은 구간으로 묶어 적지 마세요' },
  },
  required: ['title', 'areas'],
};

const RUBRIC_SCHEMA: HwpxDocument['inputSchema'] = {
  type: 'object',
  properties: { tasks: { type: 'array', items: RUBRIC_TASK_SCHEMA, minItems: 1, maxItems: RUBRIC_LIMITS.tasks, description: '수행평가 과제마다 제목과 표 하나' } },
  required: ['tasks'],
  additionalProperties: false,
};

/** 과제 하나를 tasks 없이 준 꼴 ({title, areas, …}). parseRubric 이 그대로 받으므로 칸 검사도 과제 하나로 본다. */
const isSingleTask = (input: unknown): input is Record<string, unknown> => typeof input === 'object' && input !== null && 'areas' in input && isBlank((input as Record<string, unknown>).tasks);
/** 빈 tasks 를 함께 채워 보낸 과제 하나도 {tasks: [과제]} 로 맞춘다. */
function rubricSpec(input: unknown): unknown {
  if (!isSingleTask(input)) return input;
  const { tasks: _blank, ...task } = input;
  return { tasks: [task] };
}

export const RUBRIC_DOCUMENT: HwpxDocument = {
  name: RUBRIC_TOOL_NAME,
  title: '수행평가 채점 기준표 한글 파일 만들기',
  noun: '채점 기준표',
  description: [
    '수행평가 세부 계획(채점 기준표)을 학교 양식 그대로 한글(hwpx) 파일로 만들고, 1시간 동안 받을 수 있는 링크를 돌려줍니다.',
    '성취기준·평가 방법·평가 영역·요소·수준별 기준과 점수, 평가 척도, 기본점수, 피드백 계획, 학생 유의사항이 한 표에 들어가고, 영역·요소 칸은 세로로 합쳐집니다.',
    '선생님이 만점을 말하지 않았으면 만점 30점으로 만들고, 답에서 만점이 30점이 맞는지 꼭 물어보세요. 평가 척도는 실제로 나올 수 있는 합을 서버가 모두 적습니다.',
    `과제가 여럿이면 tasks 에 차례로 넣습니다. ${STANDARD_RULE}`,
  ],
  inputSchema: RUBRIC_SCHEMA,
  prepare(input) {
    const spec = rubricSpec(input);
    rejectLostFields(spec, RUBRIC_SCHEMA, RUBRIC_HINTS, rubricMisplaced(spec));
    const { tasks, build } = prepareRubric(withoutBlanks(spec, RUBRIC_SCHEMA, ['notes']));
    const { notes, warnings } = scoreNotices(tasks);
    return { fileName: safeFileName(`채점기준표 ${tasks[0]?.title ?? ''}`), warnings: [...baseWarnings(tasks), ...warnings], notes, build };
  },
};

// ---------------------------------------------------------------- 수업지도안

const STEP_SCHEMA = {
  type: 'object',
  properties: {
    content: text('학습내용 (분리형의 둘째 칸. 통합형이면 활동 첫 줄에 "◉ 학습내용"으로 들어감)'),
    teacher: text('교사 활동. 줄마다 실제 줄바꿈으로 나누고, 주요 활동은 "◉ ", 발문은 "○ “…?”"'),
    student: text('학생 예상 반응. 줄마다 "- "'),
    materials: text('자료 및 유의점. 한 줄에 하나씩: "▣ PPT", 다음 줄에 "※ 유의점"'),
    time: text('시간 (예: "5\'")'),
    group: text('통합형: 학습 형태 (전체·모둠·짝·개인)'),
    activity: text('통합형: 교수·학습 활동 한 칸 (한 줄에 하나씩 "◉ 활동", "○ “발문?”", "- 학생 반응". 줄은 실제 줄바꿈으로). 없으면 teacher 다음 줄에 student 를 이어 씀'),
    assess: text('통합형: 평가 방법 (없으면 비움)'),
  },
};

const LESSON_SCHEMA: HwpxDocument['inputSchema'] = {
  type: 'object',
  properties: {
    title: text('맨 위 상자 옆 제목 줄 (예: "Ⅱ. 집합과 명제 – 2. 명제")'),
    mark: text('제목 앞 상자 글 (선택, 기본 Ⅰ)'),
    topic: text('대주제 (단원)'),
    period: text('차시 (지금 차시/전체 차시, 예: "1/○"). 전체 차시를 모르면 ○'),
    target: text('대상 (예: "2학년 3반(25명)"). 선생님이 말한 때만. 주면 행이 생긴다'),
    date: text('수업 일시 (예: "2026. 5. 12.(화) 3교시"). 선생님이 말한 때만. 주면 행이 생긴다'),
    instructor: text('수업자. 선생님이 말한 때만. 주면 행이 생긴다'),
    subtopic: text('소주제 (예: "01 명제와 조건"). 교과서 쪽수는 선생님이 준 때만'),
    time: text('수업 시간. 선생님이 말하지 않았으면 초 "40분", 중 "45분", 고 "50분"'),
    goals: { ...texts('학습 목표 (번호는 자동)'), maxItems: LESSON_LIMITS.goals },
    rows: {
      type: 'array',
      maxItems: LESSON_LIMITS.rows,
      items: { type: 'object', properties: { label: text('머리칸 (예: 성취기준, 탐구 질문)'), text: text('내용') }, required: ['label'] },
      description: `학습 목표 아래에 더할 행 (선택). ${STANDARD_RULE}`,
    },
    style: text('수업 형태 (예: "전체 → 짝 → 개인")'),
    prep: { type: 'object', properties: { teacher: text('교사 준비물'), student: text('학생 준비물') } },
    layout: {
      type: 'string',
      enum: ['split', 'integrated'],
      description: '활동표 형식. split(분리형, 기본): 단계|학습내용|교사|학생|자료 및 유의점|시간. integrated(통합형, 초등): 단계|학습 형태|교수·학습 활동|시간|자료 및 유의점|평가',
    },
    stages: {
      type: 'array',
      minItems: 1,
      maxItems: LESSON_LIMITS.stages,
      items: { type: 'object', properties: { name: text('단계 (도입·전개·정리 등)'), steps: { type: 'array', minItems: 1, maxItems: LESSON_LIMITS.steps, items: STEP_SCHEMA } }, required: ['name', 'steps'] },
      description: `단계마다 활동 행. 단계 칸은 세로로 합쳐짐. 활동 행은 모두 ${LESSON_LIMITS.totalSteps}개까지`,
    },
    evaluation: {
      type: 'array',
      maxItems: LESSON_LIMITS.evaluation,
      items: {
        type: 'object',
        properties: {
          element: text('평가 요소'),
          method: text('평가 방법'),
          levels: { type: 'array', items: { type: 'string' }, description: '평가 단계 순서대로 기준 (상·중·하). 한 문장만 주면 칸을 합쳐 씀 (가치·태도 등)' },
          feedback: text('가장 낮은 단계 학생에게 줄 다음 행동'),
        },
      },
      description: '평가 계획표 (선택). 없으면 표를 만들지 않음. 빈 칸은 [확인 필요]',
    },
    evaluation_levels: texts('평가 단계 이름 (선택, 기본 ["상", "중", "하"], 5개까지)'),
  },
  required: ['title', 'stages'],
  additionalProperties: false,
};

export const LESSON_DOCUMENT: HwpxDocument = {
  name: LESSON_TOOL_NAME,
  title: '수업지도안 한글 파일 만들기',
  noun: '수업지도안',
  description: [
    '교수·학습 과정안(수업지도안 약안)을 학교 양식 그대로 한글(hwpx) 파일로 만들고, 1시간 동안 받을 수 있는 링크를 돌려줍니다.',
    '머리 띠, 수업 정보표(단원·차시·학습 목표·수업 형태·준비물), 단계별 교수·학습 활동표, 평가 계획표가 들어가고, 단계 칸은 세로로 합쳐집니다.',
    `${EQUATION_RULE} ${STANDARD_RULE}`,
  ],
  inputSchema: LESSON_SCHEMA,
  prepare(input) {
    const { lost, ignored } = lessonMisplaced(input);
    rejectLostFields(input, LESSON_SCHEMA, LESSON_HINTS, lost);
    const { spec, build } = prepareLesson(withoutBlanks(input, LESSON_SCHEMA));
    return { fileName: safeFileName(`수업지도안 ${lessonTitle(spec)}`), notes: ignoredNotes(ignored), build };
  },
};

// ---------------------------------------------------------------- 평가 문항 (문제지·정답 해설)

const EXAM_ITEM_SCHEMA = {
  type: 'object',
  properties: {
    stem: text('문두 (번호·배점은 자동으로 붙음). 빈칸은 ___'),
    points: { type: 'number', exclusiveMinimum: 0, maximum: 100, description: '배점 (소수 첫째 자리까지, 예: 3.5)' },
    choices: { ...texts('선지 2~5개 (①~⑤는 자동). 없으면 서답형 문항'), maxItems: EXAM_LIMITS.choices },
    layout: { type: 'string', enum: ['auto', '1x5', '2x3', '5x1'], description: '선지 배치. auto(기본)는 가장 긴 선지로 고름: 1x5 한 줄 5칸, 2x3 세 칸씩, 5x1 한 줄에 하나' },
    box: { ...texts('자료 상자 문단 (선택형에서만, 선택). 서답형이면 자료 글을 stem에 줄을 바꾸어 넣으세요. 상자는 문두 아래에 놓이므로 문두에서 "위 실험"이 아니라 "다음 실험", "아래 자료"처럼 가리키세요. "ㄱ. "으로 시작하면 내어쓰기'), maxItems: EXAM_LIMITS.box },
    box_label: text('자료 상자 맨 위 가운데 이름 (box를 채운 문항에서만, 예: "<자료>", "<사례>")'),
    bogi: { ...texts('<보 기> 상자 문단 (선택, 예: ["ㄱ. …", "ㄴ. …"]). ㄱ, ㄴ, ㄷ에서 고르게 할 때만 쓰고, 사례·자료·실험 글은 box에 넣으세요'), maxItems: EXAM_LIMITS.box },
    answer: { anyOf: [{ type: 'integer' }, { type: 'string' }], description: '정답. 선택형은 정답 선지의 번호(첫 선지가 1). 문항 번호가 아니고 0부터 세지 않음. 서답형은 모범 답안. 문제지에는 들어가지 않고 정답·해설 파일에만 들어감' },
    answer_text: text('선택형이면 꼭: 정답 선지의 글을 choices 에 적은 그대로. answer 번호의 선지와 다르거나 없으면 정답·해설 파일을 만들지 않음'),
    explanation: text('해설 (정답·해설 파일에만)'),
    lines: { type: 'integer', minimum: 1, maximum: EXAM_LIMITS.lines, description: '서답형 답 칸 줄 수 (기본 4)' },
  },
  required: ['stem', 'points'],
};

/** 도구 설명에만 두었더니 ChatGPT 답변에 이 말이 빠졌다 (호환 시험 문제 36, 2026-12-17). */
const EXAM_CHECK = '교사에게 꼭 알려 주세요: 쓰기 전에 선생님이 문항·정답·배점을 꼭 한 번 직접 확인해야 합니다.';

const EXAM_SCHEMA: HwpxDocument['inputSchema'] = {
  type: 'object',
  properties: {
    part: { type: 'string', enum: ['exam', 'answers'], description: 'exam(기본): 학생용 문제지. answers: 정답·해설' },
    title: text('시험 이름 (예: "○○○○학년도 ○학기 정기시험", 형성평가면 "Ⅱ단원 형성평가"). 학년도·학기·회차는 선생님이 준 값만, 모르면 ○'),
    subject: text('과목 (예: "공통수학1")'),
    kind: { type: 'string', enum: ['regular', 'quiz'], description: 'regular(기본): 정기시험 머리(교시·학년·문항 수·감독 확인). quiz: 형성평가·단원평가의 가벼운 머리' },
    grade: text('학년 (정기시험 머리, 예: "○학년"). 모르면 비움(○로 나옴)'),
    period: text('교시 (정기시험 머리, 예: "제○교시"). 선생님이 준 때만, 모르면 비움(○로 나옴)'),
    unit: text('단원 (형성평가 머리, 예: "Ⅱ. 집합과 명제")'),
    notes: { ...texts('유의사항 (선택). 정기시험은 없으면 기본 문장'), maxItems: EXAM_LIMITS.notes },
    items: {
      type: 'array',
      minItems: 1,
      maxItems: EXAM_LIMITS.items,
      items: EXAM_ITEM_SCHEMA,
      description: `문항 (${EXAM_LIMITS.items}개까지, 글은 머리 글까지 모두 ${EXAM_LIMITS.totalChars.toLocaleString('ko-KR')}자, 수식은 ${EXAM_LIMITS.equationMarks}개까지). 선택형이 먼저 1번부터, 서답형은 뒤에 "[서답형 1]"로 번호가 붙음`,
    },
  },
  required: ['title', 'subject', 'items'],
  additionalProperties: false,
};

export const EXAM_DOCUMENT: HwpxDocument = {
  name: EXAM_TOOL_NAME,
  title: '평가 문항(시험지)·정답 해설 한글 파일 만들기',
  noun: '시험지',
  description: [
    '평가 문항으로 2단 시험지(머리 띠·학년 반 번호 성명 칸·유의사항, 문항·자료 상자·<보기>·선지, 서답형 답 칸, 쪽 번호)나',
    '정답·해설(점수표·선택형 정답표·서답형 모범 답안·문항별 해설)을 한글(hwpx) 파일로 만들고, 1시간 동안 받을 수 있는 링크를 돌려줍니다.',
    '정기시험(중간·기말고사)이면 만들기 전에 난이도(쉬움·보통·어려움 비율)를 선생님께 먼저 물어보고, 답을 들은 뒤에 이 도구를 부르세요. 이미 말한 난이도와 형성평가·단원평가는 묻지 않습니다.',
    'part 를 "exam"(학생용 문제지, 정답 없음)으로 한 번, 같은 items 로 "answers"(정답·해설)로 한 번 더 불러 두 파일을 따로 만드세요.',
    '선택형은 문항마다 다시 풀어 answer(선지 번호)와 answer_text(정답 선지의 글)를 함께 적으세요.',
    `${EQUATION_RULE} 같은 지문을 여러 문항이 함께 쓰는 공통 지문, 그림은 넣을 수 없습니다.`,
    '이 도구는 일반 2단 시험지입니다. 학교 원안지 양식(정답 형광펜·결재란이 있는 양식)은 Claude Code·Codex 플러그인(Teachwright 스킬)에서 만들 수 있다고 교사에게 알려 주세요(https://teachwright.dev/install).',
    '파일을 준 뒤에는 선생님이 꼭 한 번 문항·정답·배점을 직접 확인하고 쓰시라고 알려 주세요.',
  ],
  inputSchema: EXAM_SCHEMA,
  prepare(input) {
    const answers = isAnswersPart(input);
    const { lost, ignored } = examMisplaced(input);
    rejectLostFields(input, EXAM_SCHEMA, EXAM_HINTS, lost);
    const { exam, build } = prepareExam(withoutBlanks(input, EXAM_SCHEMA), answers);
    const told = answers ? answerLines(exam) : [];
    return {
      fileName: safeFileName(`${exam.subject} ${exam.title}${answers ? ' 정답 및 해설' : ''}`, '시험지'),
      warnings: answerWarnings(exam),
      notes: [...(told.length ? [`정답 확인 (문항을 다시 풀어 맞는지 보고, 틀렸으면 고쳐 다시 만드세요): ${told.join(' / ')}`] : []), ...ignoredNotes(ignored), [EXAM_CHECK, writtenNotice(exam)].filter(Boolean).join(' ')],
      build,
    };
  },
};

/** part 값을 읽는다 (exam 이 기본). 다른 값은 교사에게 보여 줄 수 있는 오류. */
function isAnswersPart(input: unknown): boolean {
  const part = typeof input === 'object' && input !== null ? (input as Record<string, unknown>).part : undefined;
  if (part === undefined || part === null || part === '' || part === 'exam') return false;
  if (part === 'answers') return true;
  throw new HwpxInputError('part 는 exam(문제지) 또는 answers(정답·해설)');
}

/** 원격 MCP 가 내놓는 한글 파일 도구 전부 (이 차례로 목록에 나온다). */
export const HWPX_DOCUMENTS: readonly HwpxDocument[] = [WORKSHEET_DOCUMENT, RUBRIC_DOCUMENT, LESSON_DOCUMENT, EXAM_DOCUMENT];
