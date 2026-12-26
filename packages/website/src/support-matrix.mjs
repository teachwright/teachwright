/**
 * 앱마다 되는 것을 한눈에 보는 표의 자료: 한 줄에 앱 하나.
 * README·docs/guide/install.md(install-summary.mjs), 첫 화면과 설치 페이지(support-view.mjs)가 모두 이 파일로 표를 만든다.
 * 칸의 기호와 뜻은 install-guide.mjs 의 GET_LEVELS 를 쓴다.
 *
 * - yes·lite: 직접 시험한 것만. guide 에 적은 install-guide.mjs 의 앱과 표시가 같아야 한다(시험이 확인).
 * - no: 시험했거나 회사 공식 도움말에 안 된다고 적힌 것. 설치 순서(guide)가 없는 앱이면 근거를 source 에 둔다.
 * - untested: 시험하지 않은 것. 회사 도움말에만 된다고 적힌 것도 여기에 넣는다.
 * 모바일 앱은 대상이 아니라 넣지 않는다. 회사 로고·아이콘은 쓰지 않고 이름은 글자로만 쓴다.
 */
const row = (name, data, skills, hwpx, extra = {}) => ({ name, gets: { data, skills, hwpx }, ...extra });

export const SUPPORT_ROWS = [
  row('Claude 웹', 'yes', 'yes', 'yes', { guide: 'claude-web' }),
  row('Claude 데스크톱 앱', 'yes', 'yes', 'yes', { guide: 'claude-web' }),
  row('Claude Code', 'yes', 'yes', 'yes', { guide: 'claude-code' }),
  row('ChatGPT 웹', 'yes', 'yes', 'yes', { guide: 'chatgpt' }),
  row('ChatGPT 데스크톱 앱', 'yes', 'yes', 'yes', { guide: 'chatgpt-desktop' }),
  row('Codex', 'yes', 'yes', 'yes', { guide: 'codex' }),
  row('Gemini 웹', 'yes', 'lite', 'yes', { guide: 'gemini' }),
  row('Gemini 데스크톱 앱', 'yes', 'untested', 'yes', { guide: 'gemini', untested: ['skills'] }),
  row('Antigravity', 'yes', 'yes', 'yes', { guide: 'antigravity' }),
];

/** 표 아래 짧은 설명. 글은 <b>·<code> 만 쓴다. */
export const SUPPORT_NOTES = [
  '<b>Gemini 웹 스킬(△)</b>: 스크립트와 한글 양식을 뺀 가벼운 판입니다. 한글 파일까지 되는 것은 학습지·수업지도안·채점 기준표 스킬입니다(2026-12-26).',
  '<b>ChatGPT 웹 스킬</b>: 생각 단계를 「높음」으로 올려야 됩니다. 10개 중 2개로 시험했습니다.',
  '<b>Claude·ChatGPT·Gemini 웹의 한글 파일</b>: 데이터 도구를 붙이면 링크로 받습니다.',
  '<b>Gemini</b>: 입력칸에 <code>@Teach</code>를 쳐서 <b>Teachwright 교육과정</b>을 먼저 고르고 부탁하세요. 고르지 않으면 Gemini가 한글 파일을 직접 만들어 빈 파일이 나올 수 있습니다.',
  '<b>Gemini가 표로만 답하면</b>: <code>@Teach</code>로 <b>Teachwright 교육과정</b>을 골랐는지 보고 다시 부탁하세요.',
  '<b>Gemini 평가 문항</b>: 스킬은 고르지 말고 <code>@Teach</code>로 <b>Teachwright 교육과정</b>만 골라 부탁하세요.',
];
