/**
 * 앱마다 스킬을 골라 부르는 법. 첫 화면의 「스킬 부르는 법」 절과 설치 안내의 앱마다 절이 함께 쓴다.
 * 자세한 글은 docs/guide/call-skills.md 에 있고, 앱 이름과 시험한 날짜가 그 문서와 같은지 시험이 본다.
 * tested 는 직접 해 본 날짜. 해 보지 않은 것은 state 에 그대로 적는다. 글 조각(how·state)은 믿을 수 있는 HTML 이다.
 */
import { CALL_DOC_URL } from './content.mjs';
import { ARROW, escapeHtml as esc } from './layout.mjs';

export const CALL_LEAD = '"다듬어 줘"처럼 짧게만 부탁하면 AI가 스킬을 쓰지 않고 바로 답하기도 합니다. 스킬을 먼저 고르고 부탁하세요.';
export const CALL_CHECK = '생기부라면 답 맨 위에 안내 글이 있고, 글자 수와 「바꾼 곳」 표가 나오는지 보세요. 없으면 스킬을 건너뛴 답입니다.';

/** guides 는 이 안내를 함께 쓰는 install-guide.mjs 의 앱 id. */
export const CALL_APPS = [
  {
    name: 'Claude 웹 · 데스크톱 앱', guides: ['claude-web'],
    how: '첫마디를 <code>행특:</code>처럼 부르는 말로 시작하거나, "행특 스킬로 다듬어 줘"라고 이름을 넣습니다.',
    state: '데스크톱 앱에서 <code>지도안:</code>은 됐습니다(2026-12-26). 생기부 스킬은 아직 해 보지 않았습니다.',
  },
  {
    name: 'Claude Code', guides: ['claude-code'],
    how: '맨 앞에 <code>/teachwright:behavior-record</code>처럼 <code>/teachwright:</code>와 스킬 이름을 칩니다.',
    state: '됐습니다(2027-01-01).',
  },
  {
    name: 'ChatGPT 웹', guides: ['chatgpt', 'chatgpt-desktop'],
    how: '입력칸에 <code>@behavior</code>처럼 <code>@</code>와 스킬 이름을 치고, 뜨는 목록에서 눌러 고릅니다.',
    state: '고르면 됐고, 고르지 않으면 스킬을 건너뛰었습니다(2027-01-01). 데스크톱 앱에서 고르는 것은 아직 해 보지 않았습니다.',
  },
  {
    name: 'Codex', guides: ['codex'],
    how: '맨 앞에 <code>$behavior-record</code>처럼 <code>$</code>와 스킬 이름을 칩니다.',
    state: '됐습니다(2027-01-01). 스킬 폴더를 넣어 시험했고, 플러그인으로 설치한 상태에서는 아직 해 보지 않았습니다.',
  },
  {
    name: 'Gemini 웹', guides: ['gemini'],
    how: '입력칸에 <code>@behavior</code>처럼 <code>@</code>와 스킬 이름을 치고, 이름을 확인하며 목록에서 눌러 고릅니다.',
    state: '됐습니다(2027-01-01). 글자 수는 어림값입니다.',
  },
  {
    name: 'Antigravity', guides: ['antigravity'],
    how: '"행특 스킬로 다듬어 줘"처럼 부탁하는 말에 스킬 이름을 넣습니다.',
    state: '됐습니다(2027-01-01).',
  },
];

/** 첫 화면의 표. */
export function callSkillsSection() {
  const rows = CALL_APPS.map((app) => `<tr><th scope="row">${esc(app.name)}</th><td>${app.how}</td><td>${app.state}</td></tr>`).join('');
  return `<section id="call" class="band"><div class="wrap">
<p class="kicker">How to call</p>
<h2>스킬 부르는 법</h2>
<p class="sub">${CALL_LEAD}</p>
<div class="card call-card"><table class="call-table"><thead><tr><th scope="col">앱</th><th scope="col">스킬 고르기</th><th scope="col">해 본 결과</th></tr></thead><tbody>${rows}</tbody></table></div>
<p class="muted">${CALL_CHECK}</p>
<p class="center"><a class="btn ghost" href="${CALL_DOC_URL}">스킬마다 복사해 쓸 부탁 문장 보기 ${ARROW}</a></p>
</div></section>`;
}

/** 설치 안내에서 그 앱 절에 넣는 짧은 안내. */
export function callSkillsNote(guideId) {
  const app = CALL_APPS.find((one) => one.guides.includes(guideId));
  return `<div class="call-note"><span class="who">스킬 고르기</span><p>${app.how}</p><p class="muted">${app.state}</p><p><a href="${CALL_DOC_URL}">스킬 부르는 법</a></p></div>`;
}

export const CALL_CSS = `.call-card{padding:6px 18px}.call-table{width:100%;border-collapse:collapse;font-size:15px}.call-table :is(th,td){text-align:left;vertical-align:top;padding:12px 10px;border-top:1px solid var(--line)}.call-table thead th{border-top:0;color:var(--sub);font-size:13px}.call-table tbody th{width:19%}.call-table td:last-child{width:30%;color:var(--sub);font-size:14px}
.call-note{margin-top:14px;border-top:1px dashed var(--line);padding-top:12px}.call-note p{margin:0 0 4px;font-size:14.5px}
@media (max-width:640px){.call-card{padding:4px 14px}.call-table thead{display:none}.call-table :is(tr,th,td){display:block}.call-table :is(tbody th,td:last-child){width:auto}.call-table tr{border-top:1px solid var(--line);padding:12px 0}.call-table tr:first-child{border-top:0}.call-table :is(th,td){border:0;padding:2px 0}}`;
