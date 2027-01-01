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
import { GET_LEVELS } from './install-guide.mjs';

const row = (name, data, skills, hwpx, extra = {}) => ({ name, gets: { data, skills, hwpx }, ...extra });

export const SUPPORT_ROWS = [
  row('Claude 웹', 'yes', 'yes', 'yes', { guide: 'claude-web' }),
  row('Claude 데스크톱 앱', 'yes', 'yes', 'yes', { guide: 'claude-web' }),
  row('Claude Code', 'yes', 'yes', 'yes', { guide: 'claude-code' }),
  row('ChatGPT 웹', 'yes', 'yes', 'yes', { guide: 'chatgpt' }),
  row('ChatGPT 데스크톱 앱', 'yes', 'yes', 'yes', { guide: 'chatgpt-desktop' }),
  row('Codex', 'yes', 'yes', 'yes', { guide: 'codex' }),
  row('Gemini 웹', 'yes', 'yes', 'yes', { guide: 'gemini' }),
  row('Gemini 데스크톱 앱', 'yes', 'yes', 'yes', { guide: 'gemini' }),
  row('Antigravity', 'yes', 'yes', 'yes', { guide: 'antigravity' }),
];

/** 기호 뜻 한 줄. 표에 나온 기호만 적는다. */
export const SUPPORT_LEGEND = Object.entries(GET_LEVELS)
  .filter(([key]) => SUPPORT_ROWS.some((one) => Object.values(one.gets).includes(key)))
  .map(([, level]) => `${level.mark} ${level.label}`).join(' · ');

/** 표 아래 짧은 설명. 글은 <b>·<code> 만 쓴다. */
export const SUPPORT_NOTES = [
  'Gemini에서 교과진도평가계획과 단원 설계는 한글 파일 대신 글과 표로 나옵니다.',
  '<b>ChatGPT 웹</b>: 스킬을 먼저 골라 부르세요. 입력칸에 <code>@</code>와 스킬 이름(예: <code>@behavior</code>)을 쳐서 목록에서 고른 뒤 부탁합니다. 고르지 않으면 스킬을 건너뛰고 답할 수 있습니다. 「Instant」에서는 스킬이 제대로 돌지 않습니다. 10개 중 3개로 시험했습니다.',
  '<b>Claude·ChatGPT·Gemini 웹의 한글 파일</b>: 데이터 도구를 붙이면 링크로 받습니다.',
  '<b>Gemini</b>: 먼저 호출하고 일을 시키세요. 새 대화의 입력칸에 <code>@</code>와 스킬 이름(예: <code>@rubric</code>)을 쳐서 목록에서 스킬을 고르고, 이어서 <code>@Teach</code>를 쳐서 <b>Teachwright</b>를 고른 뒤 부탁합니다. 부르지 않으면 빈 파일이 나오거나 성취기준이 틀릴 수 있습니다.',
  '<b>Gemini 데스크톱 앱</b>: 지도안과 채점 기준표로 확인했습니다.',
];
