/**
 * 앱마다 되는 것을 한눈에 보는 표의 자료: 회사(줄) × 웹 · 데스크톱 앱 · 모바일 앱 · CLI(칸).
 * README(install-summary.mjs), 첫 화면, 설치 페이지(support-view.mjs)가 모두 이 파일로 표를 만든다.
 *
 * 쓰는 근거는 두 가지뿐이다.
 * - yes·lite: 직접 시험한 것. guide 에 적은 install-guide.mjs 의 앱과 표시가 같아야 한다(시험이 확인).
 *   그 앱의 「시험 전」 가운데 공식 도움말에 된다고 적힌 것만 official 로 쓴다.
 * - official: 회사 공식 도움말에 된다고 적힌 것(직접 시험은 전). no 는 시험했거나 공식 도움말에 안 된다고 적힌 것.
 * 어느 쪽도 없으면 untested. 표에 쓴 도움말은 sources 에 둔다.
 * 회사 로고·아이콘은 쓰지 않고 이름은 글자로만 쓴다.
 */
export const SUPPORT_LEVELS = {
  yes: { mark: '✓', label: '됨', meaning: '직접 시험함' },
  lite: { mark: '△', label: '일부', meaning: '직접 시험함, 일부만 됨' },
  official: { mark: '○', label: '공식 안내', meaning: '회사 도움말에는 된다고 적혀 있고 직접 시험은 전' },
  untested: { mark: '?', label: '시험 전', meaning: '아직 모름' },
  no: { mark: '—', label: '안 됨', meaning: '시험 결과나 회사 도움말에서 안 됨' },
};

export const SUPPORT_PLACES = [
  { id: 'web', title: '웹' },
  { id: 'desktop', title: '데스크톱 앱' },
  { id: 'mobile', title: '모바일 앱' },
  { id: 'cli', title: 'CLI (터미널)' },
];

const cell = (data, skills, hwpx, extra = {}) => ({ gets: { data, skills, hwpx }, ...extra });

/** cells 의 note 는 SUPPORT_NOTES 의 id, name 은 칸에 적는 제품 이름, guide 는 설치 순서가 있는 앱. */
export const SUPPORT_ROWS = [
  {
    company: 'Claude',
    cells: {
      web: cell('yes', 'yes', 'yes', { guide: 'claude-web', note: 'claude-web' }),
      desktop: cell('official', 'untested', 'untested', { note: 'claude-app' }),
      mobile: cell('untested', 'untested', 'untested', { note: 'claude-app' }),
      cli: cell('yes', 'yes', 'yes', { guide: 'claude-code', name: 'Claude Code' }),
    },
  },
  {
    company: 'ChatGPT',
    cells: {
      web: cell('yes', 'yes', 'yes', { guide: 'chatgpt', note: 'chatgpt-web' }),
      desktop: cell('yes', 'official', 'untested', { guide: 'chatgpt-desktop', note: 'chatgpt-app' }),
      mobile: cell('no', 'untested', 'untested', { note: 'chatgpt-app' }),
      cli: cell('yes', 'yes', 'yes', { guide: 'codex', name: 'Codex' }),
    },
  },
  {
    company: 'Gemini',
    cells: {
      web: cell('yes', 'lite', 'no', { guide: 'gemini', note: 'gemini-web' }),
      desktop: cell('no', 'official', 'untested', { note: 'gemini-app' }),
      mobile: cell('official', 'official', 'untested', { note: 'gemini-app' }),
      cli: cell('yes', 'yes', 'yes', { guide: 'antigravity', name: 'Antigravity' }),
    },
  },
];

/** 표 아래 조건. 번호는 이 차례대로 붙는다. 글은 <b>·<code> 만 쓴다. */
export const SUPPORT_NOTES = [
  { id: 'claude-web', html: '<b>Claude 웹</b>: 한글 파일은 데이터 도구(커넥터)를 붙이면 받기 링크로 받습니다.' },
  {
    id: 'claude-app',
    html: '<b>Claude 앱</b>: 도움말은 사용자 지정 커넥터를 데스크톱 앱에서 쓸 수 있다고 안내합니다. 모바일 앱에서 되는지는 분명히 적혀 있지 않습니다.',
    sources: ['https://support.claude.com/en/articles/11175166', 'https://support.claude.com/en/articles/11176164'],
  },
  { id: 'chatgpt-web', html: '<b>ChatGPT 웹</b>: 스킬은 생각 단계를 「높음」으로 올려야 됩니다. 스킬 10개 가운데 학습지와 수업지도안 두 개로 시험했습니다.' },
  {
    id: 'chatgpt-app',
    html: '<b>ChatGPT 앱</b>: 데이터 도구는 웹에서 연결한 뒤 데스크톱 앱에서 씁니다(2026-12-26 확인). 도움말은 스킬을 데스크톱 앱에서 쓸 수 있다고 안내합니다. 모바일 앱에서는 데이터 도구를 연결할 수 없습니다.',
    sources: ['https://learn.chatgpt.com/docs/build-skills', 'https://help.openai.com/en/articles/12584461'],
  },
  { id: 'gemini-web', html: '<b>Gemini 웹</b>: 스킬은 스크립트와 한글 양식을 뺀 가벼운 판입니다. 한글 파일 대신 표와 글로 답합니다.' },
  {
    id: 'gemini-app',
    html: '<b>Gemini 앱</b>: 도움말은 데이터 도구를 웹에서 붙인 뒤 모바일 앱에서도 쓸 수 있고, 스킬은 Mac 앱과 모바일 앱에서 쓸 수 있다고 안내합니다. 올린다면 가벼운 판을 쓰세요.',
    sources: ['https://support.google.com/gemini/answer/17209137', 'https://support.google.com/gemini/answer/17094296'],
  },
];

export const noteNumber = (id) => SUPPORT_NOTES.findIndex((note) => note.id === id) + 1;
export const supportText = (level) => `${SUPPORT_LEVELS[level].mark} ${SUPPORT_LEVELS[level].label}`;
