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
export const CALL_DOC_URL = `${REPO_URL}/blob/main/docs/guide/call-skills.md`;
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
  { id: 'subject-record', title: '세특', desc: '교과 세부능력 및 특기사항 쓰기와 초안 고치기' },
  { id: 'activity-record', title: '창체', desc: '창의적 체험활동 특기사항 쓰기와 초안 고치기' },
  { id: 'behavior-record', title: '행특', desc: '행동특성 및 종합의견 쓰기와 초안 고치기' },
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

/**
 * 생기부 예시: 지어낸 학생의 행발 초안과, 행특 스킬이 그 초안을 고쳐 낸 답(문장과 「바꾼 곳」 표)을 그대로 옮긴 것.
 * README 「생기부 예시」와 같은 문구(시험이 확인). 글을 손으로 다듬지 않는다. 바꾸려면 스킬을 다시 돌려 옮긴다.
 */
export const RECORD_SAMPLE = {
  lead: '세특, 창체, 행특을 새로 쓰고, 이미 써 둔 초안도 고칩니다. 선생님이 적은 사실만 씁니다.',
  facts: [
    { title: '초안 고치기', desc: '써 둔 글을 붙이고 "다듬어 줘"라고 하면 사실은 그대로 두고 문장만 고칩니다.' },
    { title: '행발 마무리', desc: '여러 장면을 묶어 어떤 학생인지로 글을 맺습니다. 앞에서 한 말을 되풀이하지 않습니다.' },
    { title: '근거 구절과 바꾼 곳 표', desc: '평가하는 말마다 근거가 된 구절을 보여 주고, 말만 다듬은 곳까지 바꾼 곳과 까닭을 표로 알려 줍니다.' },
    { title: '공동교육과정은 초안 그대로', desc: '공동교육과정과 학교 밖 교육 내용은 고치지 않고, 고칠 점이 보이면 알려만 줍니다.' },
  ],
  before: '차분하고 생각이 깊은 학생으로 학급 토의에서 의견이 갈리면 양쪽의 말을 끝까지 듣고 공통점을 칠판 한쪽에 적어 두며, 전학 온 친구에게 교실 이동 시간표를 그려 주고 첫 주 동안 함께 이동하는 등 따뜻한 마음을 지님. 과학 실험에서 결과가 예상과 다르게 나오면 조건을 하나씩 바꾸어 다시 해 보고, 바꾼 조건을 실험 공책에 표로 남김. 학급 텃밭의 상추가 시들자 물 주는 시간을 아침으로 옮기자고 하고 당번표를 새로 만들었으며, 방학에도 일주일에 한 번 나와 텃밭을 돌봄.',
  after: '학급 토의에서 의견이 갈리면 양쪽의 말을 차분히 끝까지 듣고 공통점을 칠판 한쪽에 적어 둠. 친구에게 교실 이동 시간표를 그려 주고 첫 주 동안 함께 이동하며 따뜻한 마음을 보여 줌. 과학 실험에서 결과가 예상과 다르게 나오면 조건을 하나씩 바꾸어 다시 실험하고 바꾼 조건을 실험 공책에 표로 남김. 학급 텃밭의 상추가 시들자 물 주는 시간을 아침으로 옮기자고 제안하고 당번표를 새로 만듦. 방학에도 일주일에 한 번 나와 텃밭을 돌봄. 주변을 세심하게 살피고 필요한 일을 찾아 실천하는 생각 깊은 학생임.',
  changes: [
    ['양쪽의 말을 끝까지 듣고', '양쪽의 말을 차분히 끝까지 듣고', '차분한 태도를 토의 장면에 담음'],
    ['조건을 하나씩 바꾸어 다시 해 보고', '조건을 하나씩 바꾸어 다시 실험하고', '반복한 행동을 분명히 함'],
    ['아침으로 옮기자고 하고', '아침으로 옮기자고 제안하고', '학생의 제안을 분명히 함'],
    ['(다른 학생을 설명한 말)에게', '친구에게', '친구의 이력을 드러내는 표현을 덜어 냄'],
    ['차분하고 생각이 깊은 학생으로', '(다른 자리로 옮김)', '말만 다듬음'],
    ['두며,', '둠', '말만 다듬음'],
    ['이동하는 등', '이동하며', '말만 다듬음'],
    ['지님', '보여 줌', '도구가 찾은 곳임. 뜻이 같은지 보아 주세요'],
    ['만들었으며,', '만듦', '말만 다듬음'],
    ['(없음)', '주변을 세심하게 살피고 필요한 일을 찾아 실천하는 생각 깊은 학생임', '도구가 찾은 곳임. 더한 글이 맞는지 보아 주세요'],
  ],
  caption: '지어낸 학생의 초안을 Codex에서 행특 스킬로 고친 답입니다(2027-01-01). 264자(638바이트)에서 282자(684바이트)가 됐습니다. 표는 같은 글을 1.2.1 도구로 다시 점검한 것입니다.',
  note: '고친 글도 초안입니다. 선생님이 본 사실과 맞는지 확인하고 고쳐서 입력해 주세요.',
};

/** 저장소 docs/assets/readme 에서 사이트로 옮기는 그림. */
export const README_ASSETS = ['logo.svg', 'showcase-light.webp', 'showcase-dark.webp', ...EXAM_SAMPLE.images.map((image) => image.src)];
