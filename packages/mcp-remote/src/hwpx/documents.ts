/**
 * 원격 MCP 가 만드는 한글 문서 종류: 이름·설명·입력 꼴과, 받은 값을 검사하고 파일을 만드는 법.
 *
 * 문서마다 도구를 따로 둔다 (ChatGPT 가 "채점 기준표 만들어 줘"에 맞는 도구를 이름으로 고르고, 입력 꼴이 작고 분명하게).
 * 입력은 스킬 스크립트(make_rubric_form.py·make_lesson_form.py)의 JSON 과 같아서, 스킬 안내를 그대로 따를 수 있다.
 * 링크 보관·한도는 tool.ts 의 documentTool 이 모든 문서에 똑같이 붙인다.
 */
import { HWPX_LIMITS, buildWorksheetHwpx, parseWorksheetSpec } from './build.js';
import { LESSON_LIMITS, lessonTitle, prepareLesson } from './lesson.js';
import { METHODS, RUBRIC_LIMITS, prepareRubric } from './rubric.js';

export const TOOL_NAME = 'make_worksheet_hwpx';
export const RUBRIC_TOOL_NAME = 'make_rubric_hwpx';
export const LESSON_TOOL_NAME = 'make_lesson_plan_hwpx';

/** 검사를 마친 입력: 파일 이름과, 한도 문을 지난 뒤에 부를 만들기. */
export interface PreparedDocument {
  fileName: string;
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
    text: text('heading·paragraph 글. **굵게**, __굵게+밑줄__, 줄바꿈 \\n'),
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

export const WORKSHEET_DOCUMENT: HwpxDocument = {
  name: TOOL_NAME,
  title: '학습지 한글 파일 만들기',
  noun: '학습지',
  description: [
    '학습지 내용을 받아 한글(hwpx) 파일을 만들고, 1시간 동안 받을 수 있는 링크를 돌려줍니다.',
    '앱에서 한글 파일을 직접 만들 수 없을 때 씁니다. 성취기준은 먼저 search_curriculum·get_standard 로 확인한 문장만 넣으세요.',
  ],
  inputSchema: {
    type: 'object' as const,
    properties: {
      title: text('맨 위 가운데 큰 제목 (파일 이름에도 씀)'),
      blocks: { type: 'array', items: BLOCK_SCHEMA, minItems: 1, maxItems: HWPX_LIMITS.blocks, description: '위에서부터 차례로 놓을 블록' },
    },
    required: ['blocks'],
    additionalProperties: false,
  },
  prepare(input) {
    const spec = parseWorksheetSpec(input);
    return { fileName: safeFileName(spec.title), build: (moment) => buildWorksheetHwpx(spec, moment) };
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
    areas: {
      type: 'array',
      minItems: 1,
      maxItems: RUBRIC_LIMITS.areas,
      description: '평가 영역. 영역 만점은 요소 만점의 합, 요소 만점은 수준 점수 가운데 가장 큰 값 (자동 계산)',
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
                  description: '수준별 [기준 문장, 점수] 목록. 높은 수준부터, 점수는 수 (예: [["…을 근거와 함께 설명함", 10], ["…을 설명함", 8]])',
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
      description: '기본점수·예외 행 [글, 점수 글] (예: ["수행과정 미참여 또는 미제출 (기본점수)", "9(30%)"]). 없으면 행을 뺌',
    },
    notes: { ...texts('학생 유의사항 줄 (선택). 없으면 양식의 AI 활용 유의사항 4줄'), maxItems: RUBRIC_LIMITS.notes },
    scale: { type: 'array', items: SCORE_OR_TEXT, maxItems: RUBRIC_LIMITS.scale, description: '평가 척도. 보통 비워 두세요: 서버가 나올 수 있는 합을 계산해 10가지 이하면 하나씩, 넘으면 수준 수(3~5)만큼 점수 구간("100~91")으로 적습니다. 학교가 정한 척도가 있을 때만 적고, 수만 10개 넘게 주면 같은 규칙으로 묶습니다' },
  },
  required: ['title', 'areas'],
};

export const RUBRIC_DOCUMENT: HwpxDocument = {
  name: RUBRIC_TOOL_NAME,
  title: '수행평가 채점 기준표 한글 파일 만들기',
  noun: '채점 기준표',
  description: [
    '수행평가 세부 계획(채점 기준표)을 학교 양식 그대로 한글(hwpx) 파일로 만들고, 1시간 동안 받을 수 있는 링크를 돌려줍니다.',
    '성취기준·평가 방법·평가 영역·요소·수준별 기준과 점수, 평가 척도, 기본점수, 피드백 계획, 학생 유의사항이 한 표에 들어가고, 영역·요소 칸은 세로로 합쳐집니다.',
    `과제가 여럿이면 tasks 에 차례로 넣습니다. ${STANDARD_RULE}`,
  ],
  inputSchema: {
    type: 'object' as const,
    properties: { tasks: { type: 'array', items: RUBRIC_TASK_SCHEMA, minItems: 1, maxItems: RUBRIC_LIMITS.tasks, description: '수행평가 과제마다 제목과 표 하나' } },
    required: ['tasks'],
    additionalProperties: false,
  },
  prepare(input) {
    const { tasks, build } = prepareRubric(input);
    return { fileName: safeFileName(`채점기준표 ${tasks[0]?.title ?? ''}`), build };
  },
};

// ---------------------------------------------------------------- 수업지도안

const STEP_SCHEMA = {
  type: 'object',
  properties: {
    content: text('학습내용 (분리형의 둘째 칸. 통합형이면 활동 첫 줄에 "◉ 학습내용"으로 들어감)'),
    teacher: text('교사 활동. 줄마다 \\n, 주요 활동은 "◉ ", 발문은 "○ “…?”"'),
    student: text('학생 예상 반응. 줄마다 "- "'),
    materials: text('자료 및 유의점. "▣ PPT\\n※ 유의점"'),
    time: text('시간 (예: "5\'")'),
    group: text('통합형: 학습 형태 (전체·모둠·짝·개인)'),
    activity: text('통합형: 교수·학습 활동 한 칸 ("◉ 활동\\n○ “발문?”\\n- 학생 반응"). 없으면 teacher 다음 줄에 student 를 이어 씀'),
    assess: text('통합형: 평가 방법 (없으면 비움)'),
  },
};

const LESSON_SCHEMA: HwpxDocument['inputSchema'] = {
  type: 'object',
  properties: {
    title: text('맨 위 상자 옆 제목 줄 (예: "Ⅱ. 집합과 명제 – 2. 명제")'),
    mark: text('제목 앞 상자 글 (선택, 기본 Ⅰ)'),
    topic: text('대주제 (단원)'),
    period: text('차시 (예: "1/8")'),
    subtopic: text('소주제 (예: "01 명제와 조건 (p.77~79)")'),
    time: text('수업 시간 (예: "50분")'),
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
    const { spec, build } = prepareLesson(input);
    return { fileName: safeFileName(`수업지도안 ${lessonTitle(spec)}`), build };
  },
};

/** 원격 MCP 가 내놓는 한글 파일 도구 전부 (이 차례로 목록에 나온다). */
export const HWPX_DOCUMENTS: readonly HwpxDocument[] = [WORKSHEET_DOCUMENT, RUBRIC_DOCUMENT, LESSON_DOCUMENT];
