/**
 * README.md 와 docs/guide/install.md 에 넣는 설치 요약(마크다운). 자료는 install-guide.mjs 하나뿐이고,
 * 앱 이름은 사이트 설치 페이지의 그 앱 절(teachwright.dev/install#앱)로 이어진다.
 * 두 파일의 START·END 표시 사이만 바꾼다(sync-guide.mjs). 시험이 두 파일이 이 결과와 같은지 본다.
 */
import { GET_KINDS, GET_LEVELS, GUIDES, INSTALL_PAGE_URL, RELEASE_PAGE_URL, RELEASE_TAG, getText } from './install-guide.mjs';
import { SUPPORT_LEVELS, SUPPORT_NOTES, SUPPORT_PLACES, SUPPORT_ROWS, noteNumber, supportText } from './support-matrix.mjs';

export const SUMMARY_START = '<!-- install-guide:start · packages/website/src/install-guide.mjs 에서 만듭니다. 고칠 때는 그 파일을 고치고 npm run guide:sync -w packages/website -->';
export const SUMMARY_END = '<!-- install-guide:end -->';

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
  const cellText = (item, place) => [
    `**${item.name ?? place.title}**${item.note ? `<sup>${noteNumber(item.note)}</sup>` : ''}`,
    ...GET_KINDS.map((kind) => `${kind.short} ${supportText(item.gets[kind.key])}`),
  ].join('<br>');
  const notes = SUPPORT_NOTES.map((note, index) => `${index + 1}. ${htmlToMarkdown(note.html)}`
    + (note.sources ?? []).map((url, at, all) => ` [공식 도움말${all.length > 1 ? ` ${at + 1}` : ''}](${url})`).join(''));
  return [
    '**내 앱에서 무엇이 되나요?**',
    '',
    `| | ${SUPPORT_PLACES.map((place) => place.title).join(' | ')} |`,
    `|---|${SUPPORT_PLACES.map(() => '---').join('|')}|`,
    ...SUPPORT_ROWS.map((row) => `| **${row.company}** | ${SUPPORT_PLACES.map((place) => cellText(row.cells[place.id], place)).join(' | ')} |`),
    '',
    `${Object.entries(SUPPORT_LEVELS).map(([key, level]) => `${supportText(key)}(${level.meaning})`).join(' · ')}`,
    '',
    ...notes,
  ];
}

/** 두 표시 사이에 들어갈 마크다운 (표시 포함, 끝 줄바꿈 없음). */
export function installSummaryMarkdown() {
  const head = `| 쓰는 앱 | 설치 방법 | ${GET_KINDS.map((kind) => kind.short).join(' | ')} | 시험 |`;
  const line = `|---|---|${GET_KINDS.map(() => '---').join('|')}|---|`;
  const rows = GUIDES.map((guide) => `| [${guide.name}](${INSTALL_PAGE_URL}#${guide.id}) · ${guide.where} | ${guide.method} | `
    + `${GET_KINDS.map((kind) => getText(guide.gets[kind.key])).join(' | ')} | ${guide.official ? '시험 전 (공식 도움말만)' : guide.tested} |`);
  const legend = Object.values(GET_LEVELS).map((level) => `${level.mark} ${level.label}`).join(' · ');
  const upkeep = GUIDES.map((guide) => `| ${guide.name} | ${cell(guide.update)} | ${cell(guide.remove)} |`);
  return [
    SUMMARY_START,
    ...supportMarkdown(),
    '',
    `**어떤 앱을 쓰세요?** 앱 이름을 누르면 [teachwright.dev 설치 안내](${INSTALL_PAGE_URL})의 그 앱 설치 순서로 갑니다. `
      + '앱마다 **필요한 것 → 설치 순서(복사 단추) → 설치 확인 → 자주 막히는 곳**을 같은 틀로 적었습니다.',
    '',
    head,
    line,
    ...rows,
    '',
    `${legend}. 「△ 가벼운 판」은 스크립트·한글 양식을 뺀 스킬입니다. 내려받는 파일은 [${RELEASE_TAG} 릴리스](${RELEASE_PAGE_URL})에 있습니다. `
      + '적힌 내용은 직접 시험한 것과 회사 공식 도움말에 있는 것뿐입니다.',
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
export function replaceSummary(text) {
  const start = text.indexOf('<!-- install-guide:start');
  const end = text.indexOf(SUMMARY_END);
  if (start < 0 || end < start || text.indexOf('<!-- install-guide:start', start + 1) >= 0) {
    throw new Error('install-guide 표시(start·end)가 한 쌍 있어야 합니다');
  }
  return text.slice(0, start) + installSummaryMarkdown() + text.slice(end + SUMMARY_END.length);
}
