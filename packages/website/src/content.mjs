/**
 * 공식 사이트의 글 내용 (숫자 말고). 문구는 README·설치 안내·MCP 소개 페이지와 같은 사실만 쓴다.
 */

/** 누구를 위한 도구인지 밝히는 문장. 사이트 첫 화면과 README 맨 위가 함께 쓴다. */
export const AUDIENCE = '한국의 학교 선생님들을 위해 만들었습니다';

export const SITE_ORIGIN = 'https://teachwright.dev';
export const REMOTE_MCP_URL = 'https://mcp.teachwright.dev/mcp';
export const REPO_URL = 'https://github.com/teachwright/teachwright';
export const GALLERY_URL = `${REPO_URL}/blob/main/docs/gallery/README.md`;
export const INSTALL_URL = `${REPO_URL}/blob/main/docs/guide/install.md`;
export const QUICK_START_URL = `${REPO_URL}/blob/main/docs/guide/quick-start.md`;
export const RELEASES_URL = `${REPO_URL}/releases`;

/** 스킬 10개 (README "무엇을 하나" 표와 같은 순서·문구). */
export const SKILLS = [
  { id: 'unit-design', title: '단원 설계', desc: '백워드 설계로 단원 설계서' },
  { id: 'lesson-plan', title: '수업지도안', desc: '약안·세안, 공개수업용 지도안' },
  { id: 'class-slides', title: '수업 PPT', desc: '설명·확인·연습이 이어지는 수업 슬라이드' },
  { id: 'worksheet', title: '학습지', desc: '학생용·교사용 학습지와 활동지' },
  { id: 'rubric', title: '수행평가 채점기준표', desc: '과제의 채점 기준표(루브릭)' },
  { id: 'assessment-items', title: '시험 문항', desc: '문항, 정답·해설, 문항정보표' },
  { id: 'course-plan', title: '교과진도평가계획', desc: '한 과목 한 학기 진도·평가 계획' },
  { id: 'subject-record', title: '세특', desc: '교과 세부능력 및 특기사항 초안' },
  { id: 'activity-record', title: '창체', desc: '창의적 체험활동 특기사항 초안' },
  { id: 'behavior-record', title: '행특', desc: '행동특성 및 종합의견 초안' },
];

// 앱·환경별 연결 방법과 상표 안내는 apps.mjs 에 있다.
/** 도구마다 교사가 할 만한 질문 예시 (MCP 소개 페이지와 같은 문구). 새 도구가 생기면 여기에도 더한다 (시험이 잡는다). */
export const TOOL_EXAMPLES = {
  search_curriculum: '중학교 과학 광합성 성취기준 찾아 줘',
  get_standard: '[9과12-03] 원문과 해설 보여 줘',
  list_subjects: '고등학교 사회 교과 과목 목록 알려 줘',
  get_subject: '중학교 수학 성취기준을 영역별로 정리해 줘',
  get_core_ideas: '초등 사회 핵심 아이디어가 뭐야?',
  get_unit_context: "중학교 과학 '식물과 에너지' 단원 설계 자료 모아 줘",
  get_course_plan_context: '공통수학1 진도·평가 계획에 쓸 자료 정리해 줘',
  check_alignment: '이 지도안이 [9과12-01]과 맞는지 봐 줘',
  get_achievement_levels: '[9과04-03]의 성취수준을 수준별로 보여 줘',
  check_document: '이 평가계획서에 틀린 성취기준 코드 있어?',
  find_level_evidence: '이 관찰 기록이 어느 수준 문장과 가까워?',
  find_prerequisites: '[9과04-03]을 배우기 전에 무엇을 배웠어?',
};

/** 갤러리에서 고른 견본 (docs/gallery/img 아래 경로, 이름은 갤러리 README 와 같다). */
export const GALLERY_SLIDES = [
  { src: 'slides/classroom.webp', name: '교실 라이트' },
  { src: 'slides/board.webp', name: '칠판' },
  { src: 'slides/textbook.webp', name: '교과서 지면' },
  { src: 'slides/elementary.webp', name: '초등 파스텔' },
  { src: 'slides/archive.webp', name: '기록 보관소' },
  { src: 'slides/galaxy.webp', name: '우주 글래스' },
  { src: 'slides/lab.webp', name: '실험 노트' },
  { src: 'slides/papercraft.webp', name: '종이 공작' },
];
export const GALLERY_SHEETS = [
  { src: 'frames/f01.webp', name: '개념 정리 노트형' },
  { src: 'frames/f04.webp', name: '형성평가지형' },
  { src: 'frames/f07.webp', name: '활동북형' },
  { src: 'frames/f12.webp', name: '수행 과제형' },
];

/** 시험지 예시: 시험 문항 스킬이 만든 파일을 한글에서 열어 뽑은 그림과, 해 본 것만 적은 설명. README 「시험지 예시」와 같은 문구. */
export const EXAM_SAMPLE = {
  lead: '정기고사 문제를 자료와 그림이 있는 수능형으로 냅니다. 시험지 겉모습은 학교 원안지 그대로입니다.',
  images: [
    { src: 'exam-1.webp', alt: '시험지 예시 1쪽: 학교 원안지 머리 표 아래에 강연 장면, 편지, 해설사와 게시판이 든 문항' },
    { src: 'exam-2.webp', alt: '시험지 예시 2쪽: 칠판 앞 토의 장면, 신문, 표, 두 학생의 대화가 든 문항' },
  ],
  caption: '예시로 만든 통합사회 13문항 시험지의 1쪽과 2쪽입니다. 한글 2014에서 열어 뽑았습니다.',
  facts: [
    { title: '자료 틀 13가지', desc: '칠판, 전자칠판, 스크린, 신문, 포스터, 편지, 안내장, 보고서, 검색 화면, 휴대폰, 게시판, 카드, 책 모양에 자료를 담습니다.' },
    { title: '장면과 그림 155장', desc: '설명, 토의, 강연 장면을 말풍선과 함께 넣습니다. 교사와 학생, 역사 인물, 실험 기구, 소품 그림이 들어 있습니다.' },
    { title: '난이도를 먼저 묻기', desc: '정기고사는 만들기 전에 쉽게, 보통, 어렵게, 직접 정하기 가운데 무엇으로 할지 묻습니다.' },
    { title: '한글에서 바로 고치기', desc: '글을 고치면 칸과 말풍선이 함께 커집니다.' },
    { title: '한 벌 안에서 겹치지 않기', desc: '같은 인물, 장면, 틀이 겹치면 시험지를 만들지 않고 문항 번호를 알려 줍니다. 겹친 문항을 바꿔 다시 만듭니다.' },
  ],
  where: '그림과 틀은 스크립트를 돌릴 수 있는 앱에서 됩니다. Claude Code에서 시험지를 만들어 한글 2014에서 열고 고쳐 보았습니다. 다른 앱과 다른 한글 버전은 시험 전입니다. Gemini 웹 앱과 교육과정 도구로 만드는 시험지에는 아직 없습니다.',
};

/** 저장소 docs/assets/readme 에서 사이트로 옮기는 그림. */
export const README_ASSETS = ['logo.svg', 'showcase-light.webp', 'showcase-dark.webp', ...EXAM_SAMPLE.images.map((image) => image.src)];
