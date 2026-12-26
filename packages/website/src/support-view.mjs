/** 앱마다 되는 것 표(HTML). 첫 화면과 설치 페이지가 함께 쓴다. 자료는 support-matrix.mjs 하나뿐이다. */
import { GET_KINDS } from './install-guide.mjs';
import { escapeHtml as esc } from './layout.mjs';
import { SUPPORT_LEVELS, SUPPORT_NOTES, SUPPORT_PLACES, SUPPORT_ROWS, noteNumber, supportText } from './support-matrix.mjs';

function cellHtml(row, place, guideBase) {
  const item = row.cells[place.id];
  const label = item.name ?? place.title;
  const title = item.guide ? `<a href="${guideBase}#${item.guide}">${esc(label)}</a>` : esc(label);
  const note = item.note ? `<sup>${noteNumber(item.note)}</sup>` : '';
  const levels = GET_KINDS.map((kind) => `<li class="sup sup-${item.gets[kind.key]}"><span>${kind.short}</span><b>${supportText(item.gets[kind.key])}</b></li>`).join('');
  return `<td><p class="sup-place">${title}${note}</p><ul>${levels}</ul></td>`;
}

/** guideBase: 설치 순서가 있는 페이지 주소(설치 페이지 안에서는 빈 글). */
export function supportTable({ guideBase = '' } = {}) {
  const head = SUPPORT_PLACES.map((place) => `<th scope="col">${esc(place.title)}</th>`).join('');
  const rows = SUPPORT_ROWS.map((row) => `<tr><th scope="row">${esc(row.company)}</th>${SUPPORT_PLACES.map((place) => cellHtml(row, place, guideBase)).join('')}</tr>`).join('');
  const legend = Object.entries(SUPPORT_LEVELS).map(([key, level]) => `<li class="sup-${key}"><b>${supportText(key)}</b> ${esc(level.meaning)}</li>`).join('');
  const notes = SUPPORT_NOTES.map((note) => `<li>${note.html}${(note.sources ?? []).map((url, index, all) => ` <a href="${url}">공식 도움말${all.length > 1 ? ` ${index + 1}` : ''}</a>`).join('')}</li>`).join('');
  return `<table class="support"><thead><tr><th scope="col">회사</th>${head}</tr></thead><tbody>${rows}</tbody></table>
<ul class="support-legend" aria-label="표시 뜻">${legend}</ul>
<ol class="support-notes">${notes}</ol>`;
}

export const SUPPORT_CSS = `.support{width:100%;border-collapse:separate;border-spacing:0;table-layout:fixed;background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;text-align:left;font-size:14px}
.support th,.support td{padding:12px 14px;border-bottom:1px solid var(--line);vertical-align:top}.support tbody tr:last-child>*{border-bottom:0}.support thead th{font-size:13px;color:var(--sub);background:var(--bg2)}.support thead th:first-child{width:104px}
.support tbody th{font-size:18px;letter-spacing:-.01em}.sup-place{margin:0 0 6px;font-weight:800}.sup-place sup{margin-left:3px;font-size:11px;color:var(--sub)}.support ul{list-style:none;margin:0;padding:0;display:grid;gap:4px}
.sup{display:flex;justify-content:space-between;gap:8px;font-size:13px}.sup span{color:var(--sub)}.sup b{white-space:nowrap}
.sup-yes b{color:var(--ok)}.sup-lite b{color:var(--purple)}.sup-official b{color:var(--blue)}.sup-untested b{color:var(--orange)}.sup-no b{color:var(--sub)}
.support-legend{list-style:none;margin:12px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13px;color:var(--sub);text-align:left}.support-notes{margin:10px 0 0;padding-left:20px;font-size:13px;color:var(--sub);text-align:left;display:grid;gap:3px}.support-notes b{color:var(--text)}
@media (max-width:760px){.support,.support tbody{display:block}.support thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}.support tbody tr{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
.support tbody th{grid-column:1/-1;background:var(--bg2);padding:8px 12px}.support td{padding:10px 12px}.support td:nth-child(even){border-right:1px solid var(--line)}.support tbody tr:last-child>*{border-bottom:1px solid var(--line)}.support tbody tr:last-child>td:nth-last-child(-n+2){border-bottom:0}.sup{gap:4px;font-size:12px;letter-spacing:-.02em}}`;
