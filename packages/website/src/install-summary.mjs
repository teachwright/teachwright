/**
 * README.md 와 docs/guide/install.md 에 넣는 설치 요약(마크다운). 자료는 install-guide.mjs 하나뿐이고,
 * 앱 이름은 docs/guide/install.md 의 그 앱 절로 이어진다(영문 README 만 영문 사이트로, en/readme.mjs).
 * 두 파일의 START·END 표시 사이만 바꾼다(sync-guide.mjs). 시험이 두 파일이 이 결과와 같은지 본다.
 */
import {
  GET_KINDS, GET_LEVELS, GUIDES, INSTALL_PAGE_URL, RELEASE_PAGE_URL, RELEASE_TAG,
} from './install-guide.mjs';
import { SUPPORT_LEGEND, SUPPORT_NOTES, SUPPORT_ROWS } from './support-matrix.mjs';

export const SUMMARY_START = '<!-- install-guide:start · packages/website/src/install-guide.mjs 에서 만듭니다. 고칠 때는 그 파일을 고치고 npm run guide:sync -w packages/website -->';
export const SUMMARY_END = '<!-- install-guide:end -->';

export const INSTALL_DOC = 'docs/guide/install.md';
export const CALL_DOC = 'docs/guide/call-skills.md';

/** 앱마다 install.md 에서 설치 순서가 있는 절의 제목 위치. 제목을 고치면 여기도 고친다(시험이 본다). */
export const DOC_SECTIONS = {
  'claude-web': '1-claudeai-웹-데스크톱-앱',
  chatgpt: '9-1-chatgpt-웹-chatgptcom',
  'chatgpt-desktop': '9-2-chatgpt-데스크톱-앱',
  gemini: '8-gemini-웹-앱-geminigooglecom',
  'claude-code': '2-claude-code-플러그인',
  codex: '3-codex-openai',
  antigravity: '7-antigravity-agy-cli',
};

/** 자료의 글 조각(HTML)을 마크다운으로: <b> → **, <code> → `, 나머지 태그는 뺀다. */
export const htmlToMarkdown = (html) => html
  .replace(/<b>(.*?)<\/b>/g, '**$1**')
  .replace(/<code>(.*?)<\/code>/g, '`$1`')
  .replace(/<[^>]+>/g, '')
  .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
  .replace(/\|/g, '\\|');

const mark = (item) => {
  if (item.untested) return ' (시험 전)';
  return item.tested ? ` (시험함 ${item.tested})` : '';
};
const cell = (items) => items.map((item) => `${htmlToMarkdown(item.html)}${mark(item)}`).join('<br>');

/** 앱마다 되는 것을 한눈에 보는 표. 사이트의 표(support-view.mjs)와 같은 자료다. */
export function supportMarkdown() {
  return [
    '**내 앱에서 무엇이 되나요?**',
    '',
    `| 앱 | ${GET_KINDS.map((kind) => kind.short).join(' | ')} |`,
    `|---|${GET_KINDS.map(() => ':---:').join('|')}|`,
    ...SUPPORT_ROWS.map((row) => `| ${row.name} | ${GET_KINDS.map((kind) => GET_LEVELS[row.gets[kind.key]].mark).join(' | ')} |`),
    '',
    SUPPORT_LEGEND,
    '',
    ...SUPPORT_NOTES.map((note) => `- ${htmlToMarkdown(note)}`),
  ];
}

/** 두 표시 사이에 들어갈 마크다운 (표시 포함, 끝 줄바꿈 없음). path 는 이 요약을 넣을 파일이다. */
export function installSummaryMarkdown(path = 'README.md') {
  const inDoc = path === INSTALL_DOC;
  const rows = GUIDES.map((guide) => `| [${guide.name}](${inDoc ? '' : INSTALL_DOC}#${DOC_SECTIONS[guide.id]}) · ${guide.where} | ${guide.method} |`);
  const upkeep = GUIDES.map((guide) => `| ${guide.name} | ${cell(guide.update)} | ${cell(guide.remove)} |`);
  return [
    SUMMARY_START,
    ...supportMarkdown(),
    '',
    `**스킬은 먼저 골라 부르세요.** 앱마다 고르는 순서와 복사해 쓸 문장은 [스킬 부르는 법](${inDoc ? 'call-skills.md' : CALL_DOC})에 있습니다.`,
    '',
    `**어떤 앱을 쓰세요?** 앱 이름을 누르면 ${inDoc ? '이 문서' : `저장소의 [설치와 업데이트](${INSTALL_DOC}) 문서`}에서 그 앱 설치 순서로 갑니다. `
      + `복사 단추가 있는 화면은 [teachwright.dev 설치 안내](${INSTALL_PAGE_URL})에도 있습니다.`,
    '',
    '| 쓰는 앱 | 설치 방법 |',
    '|---|---|',
    ...rows,
    '',
    `내려받는 파일은 [${RELEASE_TAG} 릴리스](${RELEASE_PAGE_URL})에 있습니다.`,
    '',
    '<details>',
    '<summary><b>업데이트·지우기</b></summary>',
    '',
    '| 앱 | 업데이트 | 지우기 |',
    '|---|---|---|',
    ...upkeep,
    '',
    '</details>',
    SUMMARY_END,
  ].join('\n');
}

/** text 의 START·END 사이를 새 요약으로 바꾼 글을 돌려준다. 표시가 한 쌍이 아니면 오류. */
export function replaceSummary(text, path = 'README.md') {
  const start = text.indexOf('<!-- install-guide:start');
  const end = text.indexOf(SUMMARY_END);
  if (start < 0 || end < start || text.indexOf('<!-- install-guide:start', start + 1) >= 0) {
    throw new Error('install-guide 표시(start·end)가 한 쌍 있어야 합니다');
  }
  return text.slice(0, start) + installSummaryMarkdown(path) + text.slice(end + SUMMARY_END.length);
}
