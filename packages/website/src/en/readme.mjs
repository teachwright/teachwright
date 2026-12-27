/** README.md 를 README.en.md 로 옮긴다. 줄마다 영어 짝을 찾고, 표는 칸마다 찾는다. 짝이 없으면 오류. */
import { DOC_SECTIONS, INSTALL_DOC, htmlToMarkdown } from '../install-summary.mjs';
import { HANGUL, translateHtml, translator } from './translate.mjs';

const EN_INSTALL = 'https://teachwright.dev/en/install';
const SITE_INSTALL = 'https://teachwright.dev/install';
/** 저장소에 영문 설치 문서가 없어, 앱 이름 링크는 사이트의 그 앱 절로 바꾼다. */
const toSiteLinks = (text) => Object.entries(DOC_SECTIONS).reduce(
  (out, [id, anchor]) => out.replaceAll(`](${INSTALL_DOC}#${anchor})`, `](${SITE_INSTALL}#${id})`), text);
const stripMarks = (html) => html.replace(/<span lang="ko">(.*?)<\/span>/g, '$1');

/** 표 한 칸. 「[앱](주소) · 쓰는 곳」, 여러 줄(<br>), 시험 날짜 꼬리를 나누어 찾는다. */
function translateCell(cell, find) {
  if (!HANGUL.test(cell)) return cell;
  const link = /^(\[[^\]]+\]\(https:\/\/teachwright\.dev\/install#[^)]+\) · )(.+)$/.exec(cell);
  if (link) return link[1] + find(link[2]);
  if (/^<|<sub>/.test(cell) || !/<br>| \(시험/.test(cell)) return find(cell);
  return cell.split('<br>').map((part) => {
    const [, text, state, date] = /^(.*?)(?: \((시험 전|시험함)(?: ([\d-]+))?\))?$/.exec(part);
    const mark = state ? ` (${find(state)}${date ? ` ${date}` : ''})` : '';
    return find(text) + mark;
  }).join('<br>');
}

function translateLine(line, find) {
  if (!HANGUL.test(line)) return line;
  const [, prefix, body] = /^(\s*(?:[-#>]+ )?)(.*)$/.exec(line);
  if (body.startsWith('| ')) return `| ${body.slice(2, -2).split(' | ').map((cell) => translateCell(cell, find)).join(' | ')} |`;
  if (/^<(?!!--|a |b>)/.test(body)) return prefix + stripMarks(translateHtml(body, find));
  return prefix + find(body);
}

/** readme: README.md 글. pairs: 사이트와 함께 쓰는 짝(HTML), own: README 에만 있는 줄의 짝, notes: 영문판에만 넣는 용어 풀이. */
export function toEnglishReadme(readme, { shared, own, notes, used = new Set() }) {
  const map = new Map([...shared].map(([source, english]) => [htmlToMarkdown(source), htmlToMarkdown(english)]));
  for (const [source, english] of own) map.set(source, english);
  const { find, finish, used: found } = translator(map);
  const text = toSiteLinks(readme.replace(/\r\n/g, '\n')).split('\n').map((line) => translateLine(line, find)).join('\n')
    .replaceAll(SITE_INSTALL, EN_INSTALL)
    .replaceAll(`badge/${encodeURIComponent('릴리스')}-`, 'badge/release-');
  finish();
  for (const source of found) used.add(source);
  const at = text.indexOf('\n## ');
  return `<!-- Generated from README.md and packages/website/src/en by "npm run guide:sync -w packages/website". Do not edit by hand. -->\n${text.slice(0, at)}\n${notes}\n${text.slice(at)}`;
}
export { translateLine };
