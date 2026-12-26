/**
 * 앱을 쓰는 환경(웹 · 앱 · CLI)과 환경별 연결 방법.
 *
 * 쓰는 근거는 두 가지뿐이다.
 * - 실제 시험: docs/research/agent-compat.md, docs/guide/install.md 에 적힌 시험 기록 (status: 'tested')
 * - 회사 공식 도움말 (status: 'official' 또는 'limited'): source 에 주소를 둔다.
 *   - Anthropic: https://support.claude.com/en/articles/11175166
 *   - OpenAI: https://help.openai.com/en/articles/12584461
 *   - Google: https://support.google.com/gemini/answer/17209137
 * 회사 로고·아이콘은 쓰지 않고 이름은 글자로만 쓴다 (로고 사용은 각 회사 사전 허가가 필요하다).
 */

export const ENVIRONMENTS = [
  {
    id: 'web',
    title: '웹',
    tag: '브라우저',
    line: '브라우저의 설정 화면에 주소 하나를 붙여 교육과정 도구를 씁니다.',
    how: '설정에 주소 붙여넣기',
  },
  {
    id: 'app',
    title: '앱',
    tag: '데스크톱 · 모바일',
    line: '앱 안에서는 직접 붙이기보다, 웹에서 붙인 연결을 이어 쓰는 방식입니다.',
    how: '웹에서 붙인 연결을 앱에서',
  },
  {
    id: 'cli',
    title: 'CLI',
    tag: '터미널',
    line: '터미널 에이전트에 플러그인이나 명령 한 줄로 스킬과 도구를 함께 붙입니다.',
    how: '플러그인 · 명령 한 줄',
  },
];

export const STATUS_LABELS = {
  tested: '시험함',
  official: '공식 안내 · 시험 전',
  limited: '공식 안내상 제한',
};

const SOURCES = {
  anthropic: 'https://support.claude.com/en/articles/11175166',
  openai: 'https://help.openai.com/en/articles/12584461',
  google: 'https://support.google.com/gemini/answer/17209137',
};

/**
 * env: ENVIRONMENTS 의 id. name 은 회사 제품 이름(글자). tile 은 첫 화면 칸의 한 줄, detail 은 연결하기 안내의 설명(HTML).
 * date 는 시험한 날(tested 일 때만).
 */
export const APPS = [
  {
    env: 'web', id: 'chatgpt-web', name: 'ChatGPT', surface: '웹', status: 'tested', date: '2026-12-10',
    tile: '플러그인 → 사용자 지정 MCP 서버',
    detail: '사이드바 <b>플러그인 → 추가 → 사용자 지정 MCP 서버 추가</b>에 주소를 넣고 인증은 <b>없음</b>으로 둡니다. 2026-12-10 Plus 요금제 웹에서 성취기준 답을 확인했습니다. 공식 도움말은 Business·Enterprise/Edu 요금제 기준으로 설명합니다.',
    source: SOURCES.openai,
  },
  {
    env: 'web', id: 'gemini-web', name: 'Gemini', surface: '웹', status: 'tested', date: '2026-12-12',
    tile: '맞춤설정 → 커넥터 → + 맞춤',
    detail: '<b>맞춤설정 → 커넥터 → + 맞춤</b>에 주소를 넣습니다. 요청할 때 <code>@</code>로 <b>Teachwright 교육과정</b>을 불러야 도구를 씁니다. 2026-12-12 개인 계정·데스크톱 Chrome에서 시험했습니다.',
    source: SOURCES.google,
  },
  {
    env: 'web', id: 'claude-web', name: 'Claude', surface: '웹', status: 'tested', date: '2026-12-26',
    tile: 'Customize → Connectors → 사용자 지정',
    detail: '<b>Customize → Connectors → + Add → Add custom connector</b>에 주소를 넣고 로그인 방식은 <b>No sign-in</b>을 고릅니다(Anthropic 도움말). 무료 요금제는 사용자 지정 커넥터 1개까지입니다. 2026-12-26 웹에서 성취기준 찾기와 한글 파일 받기를 확인했습니다.',
    source: SOURCES.anthropic,
  },
  {
    env: 'app', id: 'chatgpt-desktop-app', name: 'ChatGPT', surface: '데스크톱 앱', status: 'tested', date: '2026-12-26',
    tile: '웹에서 연결한 뒤 앱에서 사용',
    detail: '먼저 ChatGPT 웹에서 주소를 연결합니다. 데스크톱 앱에 같은 계정으로 로그인하고 「Teachwright로 …」처럼 물어봅니다. 2026-12-26 앱에서 성취기준 찾기를 확인했습니다.',
    source: SOURCES.openai,
  },
  {
    env: 'app', id: 'claude-desktop', name: 'Claude', surface: '데스크톱 앱', status: 'official',
    tile: '웹에서 붙인 커넥터를 씀',
    detail: 'Anthropic 도움말은 사용자 지정 커넥터를 Claude Desktop에서도 쓸 수 있다고 안내합니다. 추가는 웹 설정에서 합니다. 모바일 앱에서 쓸 수 있는지는 도움말에 분명히 적혀 있지 않습니다. 아직 시험하지 않았습니다.',
    source: SOURCES.anthropic,
  },
  {
    env: 'app', id: 'gemini-mobile', name: 'Gemini', surface: '모바일 앱', status: 'official',
    tile: '웹에서 붙인 맞춤 앱을 씀',
    detail: 'Google 도움말: 맞춤 앱은 Gemini 웹에서만 추가할 수 있고, 추가한 뒤에는 Gemini 모바일 앱에서도 쓸 수 있습니다. 아직 시험하지 않았습니다.',
    source: SOURCES.google,
  },
  {
    env: 'app', id: 'chatgpt-app', name: 'ChatGPT', surface: '모바일 앱', status: 'limited',
    tile: '모바일에서는 연결 불가 (웹 전용)',
    detail: 'OpenAI 도움말: 사용자 지정 MCP 서버는 모바일에서 연결할 수 없고 웹에서만 됩니다. 시험하지 않았습니다.',
    source: SOURCES.openai,
  },
  {
    env: 'cli', id: 'claude-code', name: 'Claude Code', surface: 'CLI', status: 'tested', date: '2026-12-26',
    tile: '플러그인으로 스킬까지',
    detail: '<code>claude plugin marketplace add teachwright/teachwright</code> 뒤 <code>claude plugin install teachwright@teachwright</code>로 스킬 10개와 원격 도구가 함께 들어갑니다. 2026-12-26 설치하고 <code>claude mcp list</code>에서 연결됨을 확인했습니다.',
  },
  {
    env: 'cli', id: 'codex', name: 'Codex', surface: 'CLI', status: 'tested', date: '2026-12-26',
    tile: '플러그인으로 스킬까지',
    detail: '<code>codex plugin marketplace add teachwright/teachwright</code> 뒤 <code>codex plugin add teachwright@teachwright</code>로 스킬 10개와 원격 도구가 함께 들어갑니다(도구는 1.0.0부터). 2026-12-26 1.0.0에 넣은 고친 플러그인으로 도구 16개를 확인했습니다. Windows에서 스킬 스크립트를 돌리려면 Python 폴더 권한 설정이 한 번 필요합니다.',
  },
  {
    env: 'cli', id: 'antigravity', name: 'Antigravity', surface: 'CLI (agy)', status: 'tested', date: '2026-12-10',
    tile: 'agy 플러그인으로 스킬까지',
    detail: '릴리스의 <code>teachwright-antigravity.zip</code>을 풀어 <code>agy plugin install</code>로 폴더를 설치합니다. 교육과정 도구만 붙이려면 <code>agy mcp add teachwright</code> 뒤에 주소를 넣습니다. 2026-12-10 agy 1.5.27에서 시험했습니다.',
  },
];

/** 상표 안내 (제휴·보증으로 보이지 않게). */
export const TRADEMARK_NOTE = 'Claude, ChatGPT, Gemini, Codex, Antigravity는 각 회사의 상표입니다. Teachwright는 이들 회사와 제휴하거나 보증받지 않은 독립 오픈소스 프로젝트이며, 이 앱들에서 쓸 수 있도록 만들었습니다.';

export const statusText = (item) => (item.status === 'tested' ? `${STATUS_LABELS.tested} · ${item.date}` : STATUS_LABELS[item.status]);
