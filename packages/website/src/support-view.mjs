/** 앱마다 되는 것 표(HTML). 첫 화면과 설치 페이지가 함께 쓴다. 자료는 support-matrix.mjs 하나뿐이다. */
import { CALL_DOC_URL } from './content.mjs';
import { GET_KINDS, GET_LEVELS } from './install-guide.mjs';
import { escapeHtml as esc } from './layout.mjs';
import { SUPPORT_LEGEND, SUPPORT_NOTES, SUPPORT_ROWS } from './support-matrix.mjs';

/** 기호 한 칸. 화면 낭독기는 기호 대신 뜻을 읽는다. */
const levelCell = (level) => `<td class="sup-${level}"><span role="img" aria-label="${GET_LEVELS[level].label}">${GET_LEVELS[level].mark}</span></td>`;

function rowHtml(row, guideBase) {
  const name = row.guide ? `<a href="${guideBase}#${row.guide}">${esc(row.name)}</a>` : esc(row.name);
  return `<tr><th scope="row">${name}</th>${GET_KINDS.map((kind) => levelCell(row.gets[kind.key])).join('')}</tr>`;
}

/** guideBase: 설치 순서가 있는 페이지 주소(설치 페이지 안에서는 빈 글). */
export function supportTable({ guideBase = '' } = {}) {
  const head = GET_KINDS.map((kind) => `<th scope="col">${esc(kind.short)}</th>`).join('');
  return `<table class="support"><thead><tr><th scope="col">앱</th>${head}</tr></thead><tbody>${SUPPORT_ROWS.map((row) => rowHtml(row, guideBase)).join('')}</tbody></table>
<p class="support-legend">${SUPPORT_LEGEND}</p>
<ul class="support-notes">${SUPPORT_NOTES.map((note) => `<li>${note}</li>`).join('')}</ul>
<p class="support-legend"><a href="${CALL_DOC_URL}">앱마다 스킬 부르는 법 보기</a></p>`;
}

export const SUPPORT_CSS = `.support{width:100%;border-collapse:separate;border-spacing:0;background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;font-size:15px}
.support th,.support td{padding:10px 14px;border-bottom:1px solid var(--line);text-align:center}.support tbody tr:last-child>*{border-bottom:0}.support thead th{font-size:13px;color:var(--sub);background:var(--bg2)}.support th:first-child{text-align:left}
.support tbody th{font-weight:700}.support td{font-size:17px;font-weight:800}
.sup-yes{color:var(--ok)}.sup-lite{color:var(--purple)}.sup-untested{color:var(--sub)}.sup-no{color:var(--orange)}
.support-legend{margin:12px 0 0;font-size:13px;color:var(--sub);text-align:left}.support-notes{margin:8px 0 0;padding-left:20px;font-size:13px;color:var(--sub);text-align:left;display:grid;gap:3px}.support-notes b{color:var(--text)}
@media (max-width:640px){.support{font-size:14px}.support th,.support td{padding:9px 6px}.support th:first-child{padding-left:12px}}`;
