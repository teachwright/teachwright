/**
 * 앱별 설치 안내의 단 하나의 자료. 사이트의 설치 페이지(install.html)와
 * README.md · docs/guide/install.md 의 요약 묶음(sync-guide.mjs)이 모두 여기서 나온다.
 *
 * 쓰는 근거는 두 가지뿐이다.
 * - 실제 시험: docs/research/agent-compat.md, docs/guide/install.md 에 적힌 시험 기록. 날짜(tested)를 둔다.
 * - 회사 공식 도움말: sources 에 주소를 둔다.
 * 시험하지 않은 것은 untested: true 로 표시하고, 화면에는 「시험 전」이 붙는다.
 * 글 조각(html)은 이 파일에서만 쓰는 믿을 수 있는 HTML 이다. 복사할 값(copy)은 그리는 쪽에서 이스케이프한다.
 */
import { REMOTE_MCP_URL, REPO_URL, SITE_ORIGIN, SKILLS } from './content.mjs';

export const RELEASE_TAG = 'v1.1.0';
export const RELEASE_PAGE_URL = `${REPO_URL}/releases/tag/${RELEASE_TAG}`;
export const INSTALL_PAGE_URL = `${SITE_ORIGIN}/install`;
export const releaseFile = (name) => `${REPO_URL}/releases/download/${RELEASE_TAG}/${name}`;

/** RELEASE_TAG 릴리스에 올라간 파일 (SHA256SUMS.txt 와 같은 목록). 내려받기 단추는 이 안에서만 고른다. */
export const RELEASE_ASSETS = [
  ...SKILLS.map((skill) => `${skill.id}.zip`),
  'teachwright-agent-skills.zip', 'teachwright-antigravity.zip', 'teachwright-chatgpt-plugin.zip',
  'teachwright-claude-plugin.zip', 'teachwright-codex-plugin.zip', 'teachwright-gemini-web.zip', 'SHA256SUMS.txt',
];

const COMPAT_URL = `${REPO_URL}/blob/main/docs/research/agent-compat.md`;
const INSTALL_DOC_URL = `${REPO_URL}/blob/main/docs/guide/install.md`;
const OFFICIAL = {
  claudeSkills: 'https://support.claude.com/en/articles/12512180',
  claudeConnectors: 'https://support.claude.com/en/articles/11175166',
  openaiMcp: 'https://help.openai.com/en/articles/12584461',
  openaiDesktop: 'https://help.openai.com/en/articles/20001276',
  openaiPlugins: 'https://help.openai.com/en/articles/20001256',
  openaiSkills: 'https://help.openai.com/en/articles/20001066',
  openaiBuildSkills: 'https://learn.chatgpt.com/docs/build-skills',
  geminiSkills: 'https://support.google.com/gemini/answer/18977944',
  geminiApps: 'https://support.google.com/gemini/answer/17209137',
};

/** 앱마다 받는 것 세 가지. */
export const GET_KINDS = [
  { key: 'data', title: '교육과정 데이터 도구', short: '데이터 도구', line: '성취기준·성취수준을 원문과 출처로 찾아 줍니다.' },
  { key: 'skills', title: '교사용 스킬 10개', short: '스킬', line: '지도안·학습지·평가·학생부 초안을 정해진 순서로 만듭니다.' },
  { key: 'hwpx', title: '한글(hwpx) 파일 만들기', short: '한글 파일', line: '결과를 한글 파일로 내려받습니다. 플러그인은 자기 PC에서 만들어 한도가 없고, 웹 앱이 데이터 도구 주소로 받는 링크는 무료 서버라 하루 한도가 있습니다(차면 글로 보여 줍니다).' },
];

/** 받는 것의 정도. mark 는 글자로 쓰는 표시라 색을 못 봐도 읽힌다. */
export const GET_LEVELS = {
  yes: { label: '됨', mark: 'O' },
  lite: { label: '일부만 됨', mark: '△' },
  no: { label: '안 됨', mark: 'X' },
  untested: { label: '아직 확인 전', mark: '-' },
};

const copy = (label, value) => ({ label, value });
const SAMPLE_PLAN = '지도안: 중2 과학 물질의 구성 1차시';
const SAMPLE_STANDARD = '중학교 과학 광합성 성취기준 알려줘';

/**
 * 앱별 안내. 순서가 곧 「어떤 앱을 쓰세요?」의 순서다.
 * - where: 쓰는 곳, kind: 'web' | 'cli', method: 한 줄 설치 방법(요약 표)
 * - gets: { data, skills, hwpx } 각각 GET_LEVELS 의 키, getsNote: 받는 것 설명
 * - tested: 대표 시험 날짜(시험 기록에 있어야 함). 직접 시험하지 않고 회사 공식 도움말만으로 쓴 앱은
 *   tested 대신 official: true 를 두고, 근거(sources)는 공식 도움말 주소만 쓴다.
 * - needs: 필요한 것, steps: 설치 순서({ html, copy?, downloads? })
 * - verify: { ask, expect }, troubles: [{ q, a, copy? }], update / remove: [{ html, tested? | untested? }]
 */
export const GUIDES = [
  {
    id: 'claude-web', name: 'Claude', where: 'claude.ai 웹 · 데스크톱 앱', kind: 'web', tested: '2026-12-26',
    method: '스킬 zip을 설정의 Skills에 올리기 · 커넥터에 데이터 도구 주소 넣기',
    gets: { data: 'yes', skills: 'yes', hwpx: 'yes' },
    getsNote: '스킬 10개를 골라 올립니다. 스킬 안에 성취기준 자료가 들어 있어 데이터 도구 없이도 됩니다. 한글 파일은 데이터 도구를 붙이면 받기 링크(1시간)로 받습니다(2026-12-26 웹에서 확인). 올린 스킬만으로 한글 파일을 만드는 길은 아직 시험 전입니다.',
    needs: [
      'Claude 계정. Anthropic 도움말은 스킬을 Free·Pro·Max·Team·Enterprise 요금제에서 쓸 수 있다고 안내합니다(무료 요금제는 문서마다 달라 확인 필요).',
      '설정의 <b>클라우드에서 코드 실행</b>이 켜져 있어야 합니다. 꺼져 있으면 스킬이 파일을 만들지 못합니다.',
      '컴퓨터의 웹 브라우저나 데스크톱 앱.',
    ],
    steps: [
      { html: '왼쪽 아래 <b>내 이름 → 설정 → 기능</b>에서 <b>클라우드에서 코드 실행</b> 스위치를 켭니다(파란색이 켜짐).' },
      {
        html: '쓸 스킬의 zip을 내려받습니다. 처음이면 <b>수업지도안(lesson-plan.zip)</b>은 꼭 받으세요(교사 프로필도 이 스킬이 만듭니다). <b>압축은 풀지 않습니다.</b>',
        downloads: SKILLS.map((skill) => ({ file: `${skill.id}.zip`, label: skill.title })),
      },
      { html: '<b>설정 → Skills</b>(사용자 지정 아래) → <b>+ 추가 → Skill 업로드</b>를 누르고 zip 하나를 고릅니다. 받은 zip마다 되풀이합니다.' },
      { html: '목록에 <code>lesson-plan</code>처럼 스킬 이름이 보이고 오른쪽 스위치가 켜져 있으면 끝입니다. 새 대화를 엽니다.' },
    ],
    optional: {
      title: '교육과정 데이터 도구와 한글 파일 받기도 붙이려면 (선택)',
      html: 'Anthropic 도움말: <b>Customize → Connectors → + Add → Add custom connector</b>에 주소를 넣고 로그인 없이 연결합니다. 무료 요금제는 사용자 지정 커넥터 1개까지입니다. 붙인 뒤 「Teachwright 도구로 … 학습지를 한글 파일로 만들어 줘」처럼 부탁합니다. 2026-12-26 웹에서 도구 16개가 보였고, [9과12-01]~[9과12-03] 원문과 출처가 맞았으며, 받은 학습지(학생용·교사용)가 한글 2024에서 열렸습니다. 데스크톱 앱에서도 수업지도안 한글 파일 만들기를 확인했습니다(2026-12-26).',
      copy: copy('MCP 주소', REMOTE_MCP_URL),
      tested: '2026-12-26',
    },
    verify: { ask: '지도안: 초5 사회 국토의 위치 1차시', expect: '스킬이 학교급·차시 같은 빠진 정보를 묻거나, 바로 지도안을 만들기 시작합니다. 일반적인 답만 오면 스킬이 꺼져 있는 것입니다.' },
    troubles: [
      { q: '올릴 때 오류가 나요', a: '파일 이름이 <code>lesson-plan.zip</code>처럼 스킬 이름인지 보세요. <code>teachwright-</code>로 시작하는 묶음과 <code>Source code</code>는 claude.ai에 올릴 수 없습니다.' },
      { q: 'zip 대신 폴더가 받아졌어요 (Mac Safari)', a: 'Safari 설정 → 일반에서 <b>다운로드 후 안전한 파일 열기</b>를 끄고 다시 받으세요. Chrome·Edge는 풀지 않습니다.' },
      { q: '파일이 만들어지지 않아요', a: '설정 → 기능의 <b>클라우드에서 코드 실행</b>이 켜져 있는지 보고 새 대화에서 다시 부탁하세요.' },
      { q: 'Skills 메뉴가 안 보여요', a: '화면이 바뀌었을 수 있습니다. 설정 창 위쪽 검색칸에 Skills를 입력해 보세요.' },
    ],
    update: [{ html: '새 zip을 받아 <b>설정 → Skills → 스킬 이름 → ⋯ → 교체</b>로 같은 이름의 zip을 올립니다.' }],
    remove: [{ html: '<b>Skills</b> 목록에서 스위치를 끄면 쓰지 않습니다. 완전히 지우는 메뉴는 시험하지 않았습니다.', untested: true }],
    sources: [{ label: 'Anthropic 도움말: 스킬', url: OFFICIAL.claudeSkills }, { label: 'Anthropic 도움말: 사용자 지정 커넥터', url: OFFICIAL.claudeConnectors }, { label: '시험 기록', url: INSTALL_DOC_URL }],
  },
  {
    id: 'chatgpt', name: 'ChatGPT', where: '웹 (chatgpt.com)', kind: 'web', tested: '2026-12-26',
    method: '설정에 데이터 도구 주소 붙여넣기 · (선택) 스킬 zip 올리기',
    gets: { data: 'yes', skills: 'yes', hwpx: 'yes' },
    getsNote: '교육과정 데이터 도구를 붙입니다. 성취기준을 원문과 출처로 답하고, 학습지·수행평가 채점 기준표·수업지도안·시험지(정답·해설)는 한글 파일 받기 링크(1시간)로도 줍니다. 무료 서버라 한글 파일은 하루 한도가 있습니다. 스킬은 zip을 하나씩 올려 쓰며, 생각 단계를 「높음」으로 올려 <b>Work</b>로 바뀐 대화에서 됐습니다. 「Instant」에서는 스킬의 스크립트를 쓰지 못했습니다(2026-12-26).',
    needs: [
      'ChatGPT 계정과 컴퓨터의 웹 브라우저. OpenAI 도움말은 Business·Enterprise/Edu 요금제 기준으로 설명하지만, 2026-12-10 개인 Plus 요금제 웹에서도 메뉴가 보였고 연결됐습니다.',
    ],
    steps: [
      { html: '웹에서 사이드바의 <b>플러그인 → 추가 → 사용자 지정 MCP 서버 추가</b>를 누릅니다.' },
      { html: '주소 칸에 아래 주소를 붙여 넣고, 인증은 <b>없음</b>으로 둡니다.', copy: copy('MCP 주소', REMOTE_MCP_URL) },
      { html: '저장한 뒤 <b>연결</b>을 누릅니다. 상태에 DEVELOPMENT라고 보여도 정상입니다.' },
      { html: '새 대화에서 <b>Teachwright</b>를 골라 물어봅니다.' },
    ],
    optional: {
      title: '스킬도 쓰려면 (선택)',
      html: '<b>플러그인 → 스킬 → 추가 → 컴퓨터에서 업로드</b>에서 스킬 zip(예: <code>lesson-plan.zip</code>)을 풀지 않고 하나씩 올립니다. 새 대화에서 입력칸 오른쪽의 모델 선택을 <b>높음</b>으로 올리고(입력칸에 「ChatGPT로 Work 시작」이 보임), <code>@lesson</code>처럼 쳐서 스킬을 고른 뒤 부탁합니다. 학교 한글 양식(hwpx)을 함께 올리면 그 양식에 채웁니다. 2026-12-26 Plus 요금제 웹에서 v0.1.1 학습지와 수업지도안 두 스킬로 시험했습니다. 직접 만든 예시 양식의 표와 글자 모양이 그대로였고, 파일이 모두 한글 2024에서 열렸습니다. 학습지 zip은 시험 도구의 크기 제한 때문에 장면 그림 묶음을 뺀 판으로 시험했습니다. 나머지 8개 스킬은 v0.1.1로는 시험 전입니다. zip은 ' + RELEASE_TAG + ' 릴리스에서 받습니다.',
      tested: '2026-12-26',
    },
    verify: { ask: SAMPLE_STANDARD, expect: '[9과12-01]~[9과12-03] 세 성취기준 문장이 원문 그대로 나오고, 끝에 고시 번호와 데이터 출처가 붙습니다(2026-12-10 확인).' },
    troubles: [
      { q: '학습지를 한글 파일로 받고 싶어요', a: '「Teachwright 도구로 학습지를 한글 파일로 만들어 링크를 줘」처럼 부탁합니다. 2026-12-13 Plus 요금제 웹(Chat 모드)에서 한 번 시험했고, 받기 링크가 보였고 눌러 받은 파일이 한글 2024에서 열렸습니다. 링크는 만든 뒤 1시간 동안만 받을 수 있습니다. 학생 이름 같은 개인정보는 넣지 마세요.' },
      { q: '채점 기준표나 수업지도안도 한글 파일로 받고 싶어요', a: '「Teachwright 도구로 ○○ 수행평가 채점 기준표를 한글 파일로 만들어 링크를 줘」, 「… 수업지도안 약안을 한글 파일로 만들어 링크를 줘」처럼 부탁합니다. 학교 양식 그대로 칸이 합쳐지고, 수업지도안의 수식은 한글 수식으로 들어갑니다. 2026-12-13 Plus 요금제 웹에서 문서마다 한 번 시험했고, 받은 파일이 한글 2024에서 열렸습니다.' },
      { q: '시험지(평가 문항)도 한글 파일로 받고 싶어요', a: '「Teachwright 도구로 ○○ 단원평가 시험지를 한글 파일로 만들어 링크를 줘. 같은 문항으로 정답·해설 파일도 줘」처럼 부탁합니다(make_exam_hwpx). 일반 2단 시험지(머리 띠·학년 반 번호 성명 칸·<보기> 상자·서답형 답 칸·쪽 번호)와 정답·해설(점수표·정답표·모범 답안·해설)이 따로 나옵니다. 2026-12-13 Plus 요금제 웹에서 한 번 시험했고, 두 파일이 한글 2024에서 열렸습니다. 문항은 25개까지이고, 공통 지문·그림은 넣을 수 없습니다. 학교 원안지 양식(정답 형광펜·결재란)은 Claude Code·Codex 플러그인에서만 만들 수 있습니다. 선생님이 꼭 한 번 문항·정답·배점을 직접 확인한 뒤 쓰세요.' },
      { q: '「make_worksheet_hwpx 도구가 보이지 않습니다」라고 해요', a: '2026-12-13 전에 연결했다면 <b>설정 → 플러그인 → Teachwright → 도구 새로 고침</b>을 한 번 누르세요. 누르기 전에는 새 도구가 보이지 않았습니다(2026-12-13 확인). 채점 기준표(make_rubric_hwpx)·수업지도안(make_lesson_plan_hwpx)·시험지(make_exam_hwpx) 도구도 같은 방법으로 생깁니다. 연결은 그대로 남습니다.' },
      { q: 'ChatGPT가 직접 만든 hwpx가 안 열려요', a: 'Teachwright 도구를 쓰지 않으면 ChatGPT가 자체 코드로 hwpx를 만들기도 합니다. 2026-12-13 시험에서 그렇게 만든 파일은 한글 2024에서 열리지 않았습니다. 「Teachwright 도구로」 만들어 달라고 다시 부탁하세요.' },
      { q: '「오늘 한글 파일 한도가 찼습니다」라고 해요', a: '무료로 운영하는 서버라 하루에 만들 수 있는 한글 파일 수가 정해져 있습니다. 한국 시간 오전 9시에 다시 생깁니다. 그동안은 ChatGPT가 글로 보여 주는 내용을 한글에 붙여 넣거나, 자기 PC에서 만드는 Claude Code·Codex 플러그인을 쓰세요.' },
      { q: '메뉴가 안 보여요', a: '메뉴 이름은 요금제와 화면에 따라 다를 수 있습니다. 웹(chatgpt.com)에서 찾아보세요.' },
      { q: '「연결」 창이 로딩에서 멈춰요', a: '2026-12-10 시험 때 자동화용 브라우저에서 멈췄고, 평소 쓰는 브라우저에서 다시 누르니 됐습니다.' },
      { q: '스킬도 쓰고 싶어요', a: '위 「스킬도 쓰려면」처럼 스킬 zip을 <b>하나씩</b> 올리세요. 스킬 10개를 묶은 플러그인 zip은 2026-12-11 한 번 올려 봤지만, 스킬 규칙을 따르지 않고 PDF와 글로 답해 권하지 않습니다.' },
      { q: '스킬의 스크립트를 확인할 수 없다고 해요', a: '모델 선택이 <b>Instant</b>이면 그렇습니다(2026-12-26 확인). <b>높음</b>으로 올리고 새 대화에서 다시 부탁하세요.' },
    ],
    update: [{ html: '데이터 도구는 서버 쪽에서 새 판으로 바뀝니다. 새 도구가 생기면(예: 2026-12-13 학습지·채점 기준표·수업지도안·시험지 한글 파일) <b>설정 → 플러그인 → Teachwright → 도구 새로 고침</b>을 한 번 눌러야 보입니다.' }],
    remove: [{ html: '플러그인 목록에서 Teachwright를 지웁니다.', untested: true }],
    sources: [{ label: 'OpenAI 도움말: 사용자 지정 MCP', url: OFFICIAL.openaiMcp }, { label: '시험 기록', url: COMPAT_URL }],
  },
  {
    id: 'chatgpt-desktop', name: 'ChatGPT', where: '데스크톱 앱 (Windows · macOS)', kind: 'web', tested: '2026-12-26',
    method: '웹에서 데이터 도구를 연결한 뒤 앱에서 쓰기',
    gets: { data: 'yes', skills: 'yes', hwpx: 'yes' },
    getsNote: '웹에서 연결한 데이터 도구를 데스크톱 앱에서 그대로 씁니다. 2026-12-26 앱에서 성취기준 찾기와 수업지도안 한글 파일 만들기를 확인했습니다.',
    needs: [
      'OpenAI 도움말: 새 ChatGPT 데스크톱 앱은 Windows와 macOS에서 <b>Chat · Work · Codex</b>를 함께 담고 있습니다. 옛 앱은 「ChatGPT Classic」이라 부르며, 새 기능은 새 앱에만 나올 수 있다고 안내합니다.',
      'OpenAI 도움말은 사용자 지정 MCP 서버 연결을 <b>Business · Enterprise/Edu 요금제의 ChatGPT 웹</b> 기준으로 설명합니다. 그래서 연결은 웹에서 먼저 합니다.',
      '스킬은 Business · Enterprise · Healthcare · Edu 요금제에서 쓸 수 있고, 설치·동기화는 제품과 화면마다 다를 수 있다고 안내합니다(OpenAI 도움말).',
    ],
    steps: [
      { html: '먼저 위 <b>ChatGPT 웹</b> 순서대로 웹에서 데이터 도구를 연결합니다. 데스크톱 앱에서 바로 연결하는 방법은 도움말에 없습니다.' },
      { html: '데스크톱 앱에 같은 계정으로 로그인하고 새 대화를 엽니다.' },
      { html: '「Teachwright로 …」처럼 이름을 넣어 물어봅니다. 도움말은 입력칸에 <code>@</code>를 쳐서 플러그인을 고르는 방법도 안내합니다.' },
    ],
    verify: { ask: 'Teachwright로 중학교 과학 광합성 성취기준을 찾아서 코드와 출처를 알려줘', expect: '성취기준 코드와 문장, 출처가 나옵니다(2026-12-26 데스크톱 앱에서 확인).' },
    troubles: [
      { q: '어떤 모드에서 쓸 수 있나요', a: 'OpenAI 도움말: 플러그인은 ChatGPT의 Chat · Work · Codex에서 동작합니다. 딥리서치는 사용자 지정 앱을 읽기(read/fetch)로만 씁니다. 사용자 지정 MCP 서버가 Work에서 되는지는 도움말에 따로 적혀 있지 않습니다.' },
      { q: '앱에 Work나 Plugins가 안 보여요', a: '옛 앱(ChatGPT Classic)일 수 있습니다. 도움말은 새 기능이 새 데스크톱 앱에만 나올 수 있다고 안내합니다.' },
      { q: '한글 파일도 만들 수 있나요', a: '네. 2026-12-26 데스크톱 앱에서 「지도안: 중2 과학 광합성 1차시, 한글 파일로 만들어 줘」로 확인했습니다.' },
    ],
    update: [{ html: '데이터 도구는 서버 쪽에서 새 판으로 바뀝니다. 데스크톱 앱에서 따로 할 일이 있는지는 도움말에 없습니다.', untested: true }],
    remove: [{ html: '데스크톱 앱에서 연결을 지우는 방법은 도움말에 따로 없습니다.', untested: true }],
    sources: [
      { label: 'OpenAI 도움말: 새 데스크톱 앱', url: OFFICIAL.openaiDesktop },
      { label: 'OpenAI 도움말: 사용자 지정 MCP', url: OFFICIAL.openaiMcp },
      { label: 'OpenAI 도움말: 플러그인', url: OFFICIAL.openaiPlugins },
      { label: 'OpenAI 도움말: 스킬', url: OFFICIAL.openaiSkills },
      { label: 'OpenAI 문서: 스킬 만들기', url: OFFICIAL.openaiBuildSkills },
      { label: '시험 기록', url: COMPAT_URL },
    ],
  },
  {
    id: 'gemini', name: 'Gemini', where: '웹 (gemini.google.com)', kind: 'web', tested: '2026-12-26',
    method: '커넥터에 주소 + 가벼운 판 스킬 zip 올리기',
    gets: { data: 'yes', skills: 'yes', hwpx: 'yes' },
    getsNote: '한글 파일은 데이터 도구(커넥터)가 만들어 받기 링크로 줍니다. 2026-12-26 웹에서 학습지·지도안·채점 기준표·시험지, 데스크톱 앱에서 지도안·채점 기준표로 확인했습니다. Gemini에서 교과진도평가계획과 단원 설계는 한글 파일 대신 글과 표로 나옵니다.',
    needs: [
      '만 18세 이상 <b>개인 Google 계정</b>. 직장·학교 계정은 아직 안 됩니다(Google 도움말).',
      '컴퓨터의 웹 브라우저. 스킬 올리기는 웹과 Mac 앱에서만 됩니다(Google 도움말).',
      'Google 도움말에는 맞춤 앱에 「미국 거주·영어」 조건이 있지만, 2026-12-12 한국에서 쓰는 개인 계정(Pro 요금제, 한국어 화면)에서 됐습니다. 다른 계정·요금제에서는 다를 수 있습니다.',
    ],
    steps: [
      { html: '<b>데이터 도구</b>: 왼쪽 메뉴 <b>맞춤설정 → 커넥터 → + 맞춤</b>에 주소를 넣습니다. 인증은 없습니다.', copy: copy('MCP 주소', REMOTE_MCP_URL) },
      { html: '「Google이 검토하지 않은 앱에 정보를 보내도록 허용」 안내에 동의합니다. <b>맞춤 앱</b>에 「Teachwright 교육과정」이 보이면 연결된 것입니다.' },
      { html: '<b>스킬</b>: 아래 묶음을 내려받아 <b>압축을 풉니다</b>. 안에 스킬 zip 10개가 있습니다.', downloads: [{ file: 'teachwright-gemini-web.zip', label: 'Gemini용 스킬 묶음' }] },
      { html: '<b>맞춤설정 → 스킬 → 만들기 → 업로드하기</b>에서 스킬 zip 하나를 고릅니다(이 zip은 풀지 않습니다). 내용이 채워지면 <b>만들기</b>를 누르고 「기능 생성됨」을 확인합니다. 10개를 하나씩 올립니다.' },
      { html: '<b>먼저 호출하고 일을 시킵니다.</b> 새 대화의 입력칸에 <code>@</code>와 스킬 이름(예: <code>@rubric</code>)을 쳐서 목록에서 스킬을 고르고, 이어서 <code>@Teach</code>를 쳐서 <b>Teachwright 교육과정</b>을 고른 뒤 부탁합니다. 부르지 않으면 Gemini가 한글 파일을 직접 만들어 <b>빈 파일</b>이 나올 수 있습니다. 파일 도구를 써도 되는지 물으면 <b>한 번 허용</b>을 누릅니다.' },
    ],
    verify: { ask: '@Teachwright 교육과정 중1 과학 상태 변화 성취기준 알려줘', expect: '[9과04-03]·[9과04-04]처럼 맞는 코드와 원문이 나오고, 끝에 「Teachwright Curriculum Atlas (교육부 고시 원문 기반)」 같은 출처가 붙습니다. 출처가 없으면 도구를 쓰지 않은 답입니다.' },
    troubles: [
      { q: '성취기준 코드가 틀려요', a: '<code>@</code>로 부르지 않으면 Gemini가 도구 없이 기억으로 답합니다. 시험에서 상태 변화 단원에 다른 단원 코드 [9과02-01]을 붙였습니다. 꼭 <code>@</code>로 <b>Teachwright 교육과정</b>을 부르세요.' },
      { q: '<code>/</code>로 스킬이 안 불려요', a: '2026년 12월 화면에서 <code>/</code>가 <code>@</code>로 바뀌었습니다. <code>@</code> 뒤에 이름을 치고 목록에서 그 스킬을 눌러 고릅니다. 바로 Enter를 누르면 목록 맨 위의 다른 스킬이 골라질 수 있습니다.' },
      { q: '한글 파일이 비어 있거나 안 나와요', a: '새 대화에서 스킬과 <b>Teachwright 교육과정</b>을 먼저 고르고, 끝에 「파일은 직접 만들지 말고 Teachwright 도구로 만들어서 받기 링크를 줘」를 붙여 보내세요. 「오류가 발생한 것 같습니다」가 나오면 <b>다시 시도</b>를 누릅니다. 2026-12-26까지 받은 묶음을 올리셨다면 위 단추로 다시 내려받아 스킬을 새로 올리세요. 그 묶음의 평가 문항 스킬은 오류가 날 수 있습니다. 표로만 답하면 <code>@Teach</code>로 <b>Teachwright 교육과정</b>을 골랐는지 보고 다시 부탁하세요. Gemini에서 교과진도평가계획과 단원 설계는 한글 파일 대신 글과 표로 나옵니다. 도구를 못 부른 답은 성취기준도 틀릴 수 있습니다. 수업 PPT는 캔버스의 <b>내보내기</b>로 가져갈 수 있었습니다.' },
      { q: '학생부 글자 수·바이트가 맞나요', a: 'Gemini에서는 세는 스크립트가 없어 어림값입니다. NEIS 입력 칸에서 꼭 확인하세요.' },
      { q: '같은 이름이라 저장이 안 돼요', a: '스킬 카드 메뉴의 <b>기능 바꾸기</b>로 새 zip을 올립니다(2026-12-26 확인). 오류가 나면 옛 스킬을 <b>삭제</b>한 뒤 다시 올립니다.' },
    ],
    update: [
      { html: '스킬: 옛 스킬을 삭제하고 새 zip을 올립니다.', tested: '2026-12-12' },
      { html: '데이터 도구: 할 일이 없습니다. 서버 쪽에서 새 판으로 바뀝니다.' },
    ],
    remove: [
      { html: '스킬: <b>맞춤설정 → 스킬</b>의 카드 메뉴에서 삭제합니다.', tested: '2026-12-12' },
      { html: '데이터 도구: <b>맞춤설정 → 커넥터</b>에서 맞춤 앱을 지웁니다.', untested: true },
    ],
    sources: [{ label: 'Google 도움말: 스킬 올리기', url: OFFICIAL.geminiSkills }, { label: 'Google 도움말: 맞춤 앱', url: OFFICIAL.geminiApps }, { label: '시험 기록', url: INSTALL_DOC_URL }],
  },
  {
    id: 'claude-code', name: 'Claude Code', where: '터미널', kind: 'cli', tested: '2026-12-26',
    method: '명령 두 줄로 플러그인 설치',
    gets: { data: 'yes', skills: 'yes', hwpx: 'yes' },
    getsNote: '플러그인 하나로 스킬 10개, 데이터 도구, 한글 파일 만들기를 모두 받습니다.',
    needs: [
      '컴퓨터에 설치한 Claude Code.',
      '한글·PPT 파일을 만들려면 <b>Python 3.11 이상</b>이 필요합니다. 수업 PPT 생성기는 <code>python-pptx</code>도 씁니다.',
    ],
    steps: [
      { html: '터미널에서 Teachwright 마켓플레이스를 더합니다.', copy: copy('명령', 'claude plugin marketplace add teachwright/teachwright') },
      { html: '플러그인을 설치합니다. 스킬 10개와 데이터 도구가 함께 들어갑니다.', copy: copy('명령', 'claude plugin install teachwright@teachwright') },
      { html: 'Claude Code를 다시 시작합니다. Claude Code 안에서 하려면 두 명령의 <code>claude plugin</code> 대신 <code>/plugin</code>을 씁니다(이 길은 시험 전).' },
    ],
    verify: { ask: SAMPLE_PLAN, expect: '스킬이 빠진 정보를 묻거나 지도안을 만들기 시작합니다. 데이터 도구는 터미널의 <code>claude mcp list</code>에서 teachwright가 Connected로 보이면 연결된 것입니다(2026-12-26 확인).' },
    troubles: [
      { q: '한글 파일이 안 만들어져요', a: '<code>python --version</code>으로 3.11 이상인지 보세요. 없으면 Python을 설치한 뒤 다시 부탁합니다.' },
      { q: '같은 스킬이 여러 개 보여요', a: 'claude.ai에 올린 스킬이 같은 이름으로 동기화되어 겹칠 수 있습니다(2026-12-10 시험에서 관찰). 한쪽만 켜 두세요.' },
    ],
    update: [{ html: '<code>claude plugin marketplace update teachwright</code> 뒤 <code>claude plugin update teachwright@teachwright</code>를 하고 다시 시작합니다. 2026-12-26까지 1.1.0을 설치하셨다면 버전이 같아 「already at the latest version」만 나옵니다. <code>claude plugin uninstall teachwright@teachwright</code> 뒤 <code>claude plugin install teachwright@teachwright</code>로 지우고 다시 설치하세요.', tested: '2026-12-26' }],
    remove: [{ html: '터미널에서 <code>claude plugin uninstall teachwright@teachwright</code>를 입력합니다.', tested: '2026-12-26' }],
    sources: [{ label: '시험 기록', url: INSTALL_DOC_URL }],
  },
  {
    id: 'codex', name: 'Codex', where: '터미널 (Codex CLI)', kind: 'cli', tested: '2026-12-26',
    method: '명령 두 줄로 플러그인 설치',
    gets: { data: 'yes', skills: 'yes', hwpx: 'yes' },
    getsNote: '플러그인 하나로 스킬 10개, 데이터 도구, 한글 파일 만들기를 받습니다. 데이터 도구는 1.0.0부터 저절로 연결됩니다. Windows에서는 Python 권한 설정이 한 번 필요합니다.',
    needs: [
      '컴퓨터에 설치한 Codex CLI.',
      '한글·PPT 파일을 만들려면 <b>Python 3.11 이상</b>.',
      'Windows는 아래 「자주 막히는 곳」의 Python 권한 설정을 한 번 합니다.',
    ],
    steps: [
      { html: '터미널에서 Teachwright 마켓플레이스를 더합니다.', copy: copy('명령', 'codex plugin marketplace add teachwright/teachwright') },
      { html: '플러그인을 설치합니다. 스킬 10개와 데이터 도구가 함께 들어갑니다.', copy: copy('명령', 'codex plugin add teachwright@teachwright') },
      { html: '<code>codex</code>를 <b>새로</b> 실행해 새 세션에서 씁니다.' },
    ],
    verify: { ask: SAMPLE_PLAN, expect: '스킬이 잡혀 빠진 정보를 묻거나 한글 지도안 파일을 만듭니다. 2026-12-11 플러그인 시험에서 지도안·학습지·단원 설계 hwpx가 만들어졌습니다. 2026-12-26에는 1.0.0에 넣은 고친 플러그인으로 데이터 도구 16개가 실리고 대화에서 불리는 것을 확인했습니다.' },
    troubles: [
      { q: '0.1.1을 쓰는데 데이터 도구가 안 보여요', a: '0.1.1 플러그인에는 도구 연결 파일이 빠져 있었습니다. 아래 명령으로 1.1.0으로 올리고 새 세션을 여세요. <code>codex mcp add</code>로 따로 연결해 두셨다면 그대로 두어도 겹쳐 보이지 않고, <code>codex mcp remove teachwright</code>로 빼도 됩니다.', copy: copy('명령', 'codex plugin marketplace upgrade') },
      { q: 'Windows에서 「Unable to create process」가 나요', a: 'Codex 샌드박스가 사용자 폴더의 Python을 못 엽니다. PowerShell에서 아래 명령을 한 번 실행하세요(Python 폴더 이름은 설치에 맞게). 2026-12-10 이 설정 뒤 hwpx가 만들어졌습니다.', copy: copy('PowerShell', 'icacls "$env:LOCALAPPDATA\\Programs\\Python\\Python314" /grant "CodexSandboxUsers:(OI)(CI)(RX)"') },
      { q: '<code>/plugins</code> 화면에서 설치해도 되나요', a: 'Codex 안의 <code>/plugins</code> 화면으로도 고를 수 있다고 안내되지만, 우리는 터미널 명령으로만 시험했습니다.' },
    ],
    update: [{ html: '<code>codex plugin marketplace upgrade</code>를 하고 새 세션을 엽니다.', tested: '2026-12-26' }],
    remove: [{ html: '<code>codex plugin remove teachwright@teachwright</code>를 먼저 하고 <code>codex plugin marketplace remove teachwright</code>를 합니다. 데이터 도구를 따로 연결했다면 <code>codex mcp remove teachwright</code>도 합니다. 둘째 명령만 하면 플러그인 파일과 설정이 남습니다.', tested: '2026-12-26' }],
    sources: [{ label: '시험 기록', url: COMPAT_URL }],
  },
  {
    id: 'antigravity', name: 'Antigravity', where: '터미널 (agy CLI)', kind: 'cli', tested: '2026-12-10',
    method: 'zip을 풀어 폴더째 플러그인 설치',
    gets: { data: 'yes', skills: 'yes', hwpx: 'yes' },
    getsNote: '플러그인 폴더 하나로 스킬 10개, 데이터 도구, 한글 파일 만들기를 받습니다.',
    needs: [
      '컴퓨터에 설치한 Antigravity CLI(<code>agy</code>).',
      '한글·PPT 파일을 만들려면 <b>Python 3.11 이상</b>.',
    ],
    steps: [
      { html: '아래 묶음을 내려받아 <b>압축을 풉니다</b>. <code>teachwright</code> 폴더가 나옵니다. <code>agy</code>는 zip째로는 설치하지 못합니다.', downloads: [{ file: 'teachwright-antigravity.zip', label: 'Antigravity 플러그인' }] },
      { html: '그 폴더가 있는 곳에서 터미널을 열고 설치합니다.', copy: copy('명령', 'agy plugin install ./teachwright') },
      { html: '설치됐는지 봅니다. 목록에 teachwright가 보이면 됩니다.', copy: copy('명령', 'agy plugin list') },
    ],
    verify: { ask: SAMPLE_STANDARD, expect: '처음 도구를 쓸 때 허락을 묻습니다. 허락하면 [9과12-01]~[9과12-03] 원문과 출처로 답합니다. 2026-12-10 agy 1.5.27에서 확인했습니다.' },
    troubles: [
      { q: '「Individual quota reached」가 나와요', a: 'Teachwright가 아니라 Antigravity 계정의 사용 한도입니다(2026-12-11 시험에서 만남). 한도가 풀릴 때까지 기다립니다.' },
      { q: '<code>agy -p</code>로 돌리면 답이 비어요', a: '묻지 못하는 모드라 도구가 거부됩니다. 이번 실행에만 허용 규칙을 붙입니다.', copy: copy('옵션', '--settings \'{"permissions":{"allow":["mcp(teachwright_teachwright/*)"]}}\'') },
      { q: '설치할 때 「24,000바이트를 넘는다」 경고가 나요', a: '긴 스킬의 앞부분만 읽힌다는 경고입니다. 시험에서는 에이전트가 파일을 직접 열어 문제없었지만, 끝부분 규칙이 빠질 수 있는지는 아직 확인하지 못했습니다.' },
    ],
    update: [{ html: '새 zip을 풀어 같은 <code>agy plugin install</code>을 다시 합니다.', tested: '2026-12-26' }],
    remove: [{ html: '<code>agy plugin uninstall teachwright</code>', tested: '2026-12-10' }],
    sources: [{ label: '시험 기록', url: COMPAT_URL }],
  },
];

/** 받는 것 한 칸의 글자: 「O 됨」 */
export const getText = (level) => `${GET_LEVELS[level].mark} ${GET_LEVELS[level].label}`;
