/**
 * 공식 사이트의 글 내용 (숫자 말고). 문구는 README·설치 안내·MCP 소개 페이지와 같은 사실만 쓴다.
 */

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

/**
 * 앱별 연결 방법. 상태는 설치 안내와 실제 시험(2026-12-10 ChatGPT·Antigravity, 2026-12-12 Gemini 웹)에 맞춘다.
 * 연결하기 안내에 나오는 앱. 첫 화면의 앱 칸(Works with)도 이 목록으로 만든다.
 * 회사 로고·아이콘은 쓰지 않고 이름은 글자로만 쓴다 (각 회사 상표 지침: 로고는 사전 허가 필요).
 * mode: 'url' = 앱 설정에 MCP 주소를 붙여넣기, 'plugin' = Teachwright 플러그인 설치(스킬과 교육과정 도구 함께).
 */
export const APPS = [
  { id: 'claude', name: 'Claude', blurb: '웹·데스크톱·앱 커넥터', mode: 'url', app: 'Claude (웹·데스크톱·앱)', how: '설정의 커넥터에서 사용자 지정 커넥터로 주소를 더합니다.', status: '확인 필요', ok: false },
  { id: 'chatgpt', name: 'ChatGPT', blurb: '웹·앱 사용자 지정 MCP', mode: 'url', app: 'ChatGPT (웹·앱)', how: '사이드바 <b>플러그인 → 추가 → 사용자 지정 MCP 서버 추가</b>에 주소를 넣고 인증은 <b>없음</b>으로 둡니다.', status: '확인됨 · 2026-12-10', ok: true },
  { id: 'gemini', name: 'Gemini', blurb: '웹 맞춤 커넥터', mode: 'url', app: 'Gemini 웹', how: '<b>맞춤설정 → 커넥터 → + 맞춤</b>에 주소를 넣습니다. 요청할 때 <code>@</code>로 <b>Teachwright 교육과정</b>을 불러야 도구를 씁니다.', status: '확인됨 · 2026-12-12', ok: true },
  { id: 'claude-code', name: 'Claude Code', blurb: '플러그인 하나로 스킬까지', mode: 'plugin', app: 'Claude Code', how: 'Teachwright 플러그인을 설치하면 함께 연결됩니다. <code>/mcp</code>로 확인합니다.', status: '플러그인 길은 확인 필요', ok: false },
  { id: 'codex', name: 'Codex', blurb: '플러그인 하나로 스킬까지', mode: 'plugin', app: 'Codex', how: 'Teachwright 플러그인을 설치하면 함께 연결됩니다.', status: '플러그인 길은 확인 필요', ok: false },
  { id: 'antigravity', name: 'Antigravity', blurb: 'agy 플러그인으로 스킬까지', mode: 'plugin', app: 'Antigravity (agy CLI)', how: '릴리스의 <code>teachwright-antigravity.zip</code>을 풀어 <code>agy plugin install</code>로 폴더를 설치합니다. 교육과정 도구만 붙이려면 <code>agy mcp add teachwright</code> 뒤에 주소를 넣습니다.', status: '확인됨 · 2026-12-10', ok: true },
];

/** 연결 방식 표시. */
export const APP_MODES = {
  url: '주소 붙여넣기',
  plugin: '플러그인 설치',
};

/** 상표 안내 (제휴·보증으로 보이지 않게). */
export const TRADEMARK_NOTE = 'Claude, ChatGPT, Gemini, Codex, Antigravity는 각 회사의 상표입니다. Teachwright는 이들 회사와 제휴하거나 보증받지 않은 독립 오픈소스 프로젝트이며, 이 앱들에서 쓸 수 있도록 만들었습니다.';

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

/** 저장소 docs/assets/readme 에서 사이트로 옮기는 그림. */
export const README_ASSETS = ['logo.svg', 'showcase-light.webp', 'showcase-dark.webp'];
