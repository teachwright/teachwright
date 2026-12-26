/** 「이렇게 부르세요」 표. 자료는 서버가 쓰는 부르는 말(teachwright-mcp 의 CALL_WORDS) 하나뿐이다. */
import { CALL_WORDS } from 'teachwright-mcp';

export const CALL_START = '<!-- call-words:start · packages/mcp/src/call-words.ts 에서 만듭니다. 고칠 때는 그 파일을 고치고 npm run guide:sync -w packages/website -->';
export const CALL_END = '<!-- call-words:end -->';
export const CALL_INTRO = '첫마디를 부르는 말로 시작하면 알맞은 도구가 불립니다. 스킬을 설치했다면 학습지·수행평가·지도안·문항은 스킬이 먼저 받습니다.';
/** 직접 해 본 앱과 아직인 앱. ChatGPT 는 서버에 올린 뒤에만 시험할 수 있다. */
export const CALL_TESTED = 'Claude Code와 Codex에서 시험했습니다. ChatGPT는 시험 전입니다.';

const escapeHtml = (text) => text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

export const callWordsHtml = () => `<div class="card calls" id="call"><h3>이렇게 부르세요</h3><p class="muted">${CALL_INTRO}</p>
<table><thead><tr><th scope="col">부르는 말</th><th scope="col">예시</th><th scope="col">결과</th></tr></thead><tbody>${CALL_WORDS.map((item) => (
  `<tr><th scope="row"><kbd>${escapeHtml(item.word)}:</kbd></th><td>${escapeHtml(item.example)}</td><td>${escapeHtml(item.result)}</td></tr>`)).join('')}</tbody></table>
<p class="muted small">${CALL_TESTED}</p></div>`;

export const callWordsMarkdown = () => [
  CALL_START,
  CALL_INTRO,
  '',
  '| 부르는 말 | 예시 | 결과 |',
  '|---|---|---|',
  ...CALL_WORDS.map((item) => `| \`${item.word}:\` | ${item.example} | ${item.result} |`),
  '',
  CALL_TESTED,
  CALL_END,
].join('\n');

/** 글에서 두 표시 사이를 지금 자료로 바꾼다. 표시가 없으면 오류. */
export function replaceCallWords(text) {
  const start = text.indexOf(CALL_START);
  const end = text.indexOf(CALL_END);
  if (start < 0 || end < start) throw new Error('「이렇게 부르세요」 표시를 찾지 못했습니다.');
  return `${text.slice(0, start)}${callWordsMarkdown()}${text.slice(end + CALL_END.length)}`;
}
