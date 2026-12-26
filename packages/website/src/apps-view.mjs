/**
 * 첫 화면의 환경별 앱 칸(웹 · 앱 · CLI)과 MCP 절의 연결하기 안내를 그린다. page.mjs 가 부른다.
 * 아이콘은 회사 표시가 아닌 일반 모양(지구본·화면·터미널)이고, 앱 이름은 글자로만 쓴다.
 */
import { APPS, ENVIRONMENTS, STATUS_LABELS, TRADEMARK_NOTE, statusText } from './apps.mjs';
import { REMOTE_MCP_URL } from './content.mjs';
import { SUPPORT_CSS, supportTable } from './support-view.mjs';

const esc = (text) => String(text)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

const ICON_PATHS = {
  web: '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
  app: '<rect x="2" y="4" width="14" height="10" rx="1.5"/><path d="M6 18h6M9 14v4"/><rect x="17" y="8" width="5" height="11" rx="1.2"/>',
  cli: '<rect x="2.5" y="4" width="19" height="16" rx="2.5"/><path d="M7 10l3 2.5L7 15M12.5 15.5H17"/>',
};

/** 환경 아이콘: 선으로만 그린 일반 모양. */
export const envIcon = (id) => `<svg class="env-icon-svg" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICON_PATHS[id]}</svg>`;

const appsOf = (envId) => APPS.filter((item) => item.env === envId);

function tile(item) {
  return `<li><a class="tile" href="#app-${item.id}">`
    + `<span class="tile-top"><b class="tile-name">${esc(item.name)}</b><span class="tile-surface">${esc(item.surface)}</span></span>`
    + `<span class="tile-desc">${esc(item.tile)}</span>`
    + `<span class="st st-${item.status}">${esc(statusText(item))}</span></a></li>`;
}

function envGroup(env) {
  return `<div class="env env-${env.id}">
<div class="env-head"><span class="env-icon">${envIcon(env.id)}</span><div><b class="env-title">${esc(env.title)}</b><span class="env-tag">${esc(env.tag)}</span></div></div>
<p class="env-line">${esc(env.line)}</p>
<p class="env-how"><span>연결 방식</span>${esc(env.how)}</p>
<ul class="tiles">${appsOf(env.id).map(tile).join('')}</ul>
</div>`;
}

/** 주소 하나 복사 → AI 앱에 붙여넣기 → 바로 사용. 특정 앱 화면을 흉내 내지 않은 일반 모형이다. */
function flowSteps() {
  const host = REMOTE_MCP_URL.replace(/^https:\/\//, '');
  return `<ol class="steps">
<li class="step"><span class="step-no">1</span><div><b>주소 하나 복사</b><span class="mock mock-copy"><code>${host}</code><i>복사</i></span></div></li>
<li class="step"><span class="step-no">2</span><div><b>AI 앱에 붙여넣기</b><span class="mock mock-field"><small>커넥터 · 사용자 지정 MCP</small><code>${host}</code></span></div></li>
<li class="step"><span class="step-no">3</span><div><b>바로 사용</b><span class="mock mock-chat"><span class="ask">중2 과학 광합성 성취기준 찾아 줘</span><span class="answer">[9과12-03] 원문과 해설을 출처와 함께</span></span></div></li>
</ol>`;
}

/** 첫 화면의 Works with 묶음. */
export function worksWith() {
  return `<div class="works" id="works-with">
<div id="support" class="works-support"><p class="works-title">내 앱에서 무엇이 되나요? <span>· 이름을 누르면 설치 순서로 갑니다</span></p>
${supportTable({ guideBase: '/install' })}</div>
<p class="works-title">Works with <span>· 쓰는 환경에 따라 연결 방식이 다릅니다</span></p>
<div class="envs">${ENVIRONMENTS.map(envGroup).join('')}</div>
<div class="works-flow"><p class="works-title">웹에서 주소로 연결하기 <span>· 세 단계</span></p>${flowSteps()}</div>
<p class="works-hint">칸을 누르면 그 앱의 연결 방법으로 갑니다. 「${STATUS_LABELS.tested}」은 Teachwright가 직접 시험한 것, 「${STATUS_LABELS.official}」은 회사 도움말에 적힌 내용입니다. <a href="#mcp">연결하기 안내 전체 보기</a></p>
<p class="tm-note">${esc(TRADEMARK_NOTE)}</p>
</div>`;
}

function connectItem(item) {
  const source = item.source ? ` <a class="src" href="${item.source}">공식 도움말</a>` : '';
  return `<li id="app-${item.id}"><div class="app-head"><b>${esc(item.name)} <span class="muted">${esc(item.surface)}</span></b>`
    + `<span class="st st-${item.status}">${esc(statusText(item))}</span></div><p>${item.detail}${source}</p></li>`;
}

/** MCP 절의 연결하기 안내: 환경별로 묶는다. */
export function connectList() {
  return ENVIRONMENTS.map((env) => `<p class="apps-env env-${env.id}">${envIcon(env.id)}<b>${esc(env.title)}</b> <span>${esc(env.tag)} · ${esc(env.how)}</span></p>`
    + `<ul class="apps">${appsOf(env.id).map(connectItem).join('')}</ul>`).join('');
}

export const APPS_CSS = `${SUPPORT_CSS}
.works-support{margin-bottom:28px;scroll-margin-top:84px}.env-web{--env:var(--blue)}.env-app{--env:var(--purple)}.env-cli{--env:var(--orange)}
.works{margin:36px auto 0;text-align:left}.works-title{margin:0 0 12px;font-weight:800;font-size:15px}.works-title span{color:var(--sub);font-weight:600}
.envs{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.env{background:var(--card);border:1px solid var(--line);border-top:4px solid var(--env);border-radius:18px;padding:18px;display:flex;flex-direction:column}
.env-head{display:flex;align-items:center;gap:12px}.env-icon{flex:none;width:42px;height:42px;border-radius:12px;display:grid;place-items:center;color:var(--env);background:color-mix(in srgb,var(--env) 15%,transparent)}
.env-title{display:block;font-size:22px;line-height:1.15;color:var(--env)}.env-tag{font-size:13px;font-weight:700;color:var(--sub)}
.env-line{margin:12px 0 10px;font-size:14px;color:var(--sub);line-height:1.5}
.env-how{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:0 0 14px;font-size:13.5px;font-weight:800;color:var(--text)}.env-how span{font-size:11.5px;font-weight:800;letter-spacing:.04em;color:var(--env);border:1.5px solid var(--env);border-radius:6px;padding:1px 6px}
.tiles{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.tile{display:flex;flex-direction:column;gap:4px;padding:11px 13px;border-radius:12px;border:1px solid var(--line);border-left:3px solid var(--env);background:var(--bg);color:var(--text);transition:transform .15s,border-color .15s,box-shadow .15s}
.tile:hover{text-decoration:none;transform:translateY(-2px);border-color:var(--env);box-shadow:0 10px 24px rgba(20,32,74,.12)}
.tile-top{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}.tile-name{font-size:17px;letter-spacing:-.01em}.tile-surface{font-size:12.5px;font-weight:700;color:var(--sub)}
.tile-desc{font-size:13px;color:var(--sub);line-height:1.45}
.st{align-self:flex-start;font-size:11.5px;font-weight:700;padding:2px 8px;border-radius:999px;white-space:nowrap}.st-tested{background:var(--okbg);color:var(--ok)}.st-tested::before{content:"✓ "}
.st-official{background:var(--track);color:var(--sub)}.st-limited{border:1px dashed var(--sub);color:var(--sub)}
.works-flow{margin-top:14px;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:18px}
.steps{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.step{display:flex;gap:12px;align-items:flex-start}
.step-no{flex:none;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font-weight:800;font-size:14px;color:#fff;background:linear-gradient(135deg,#1f3a8a,#5a2d82)}
.step div{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px;padding-top:3px}.step b{font-size:15px}
.mock{display:flex;align-items:center;gap:8px;border:1px solid var(--line);border-radius:10px;padding:7px 10px;background:var(--bg);font-size:13px;min-width:0}.mock code{background:none;padding:0;font-size:12.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1}
.mock-copy i{font-style:normal;font-size:12px;font-weight:700;background:var(--text);color:var(--bg);border-radius:7px;padding:2px 8px}
.mock-field{flex-direction:column;align-items:stretch;gap:2px}.mock-field small{font-size:11.5px;color:var(--sub);font-weight:700}.mock-field code{border-bottom:2px solid var(--blue);padding-bottom:2px}
.mock-chat{flex-direction:column;align-items:stretch;gap:6px}.ask{align-self:flex-end;background:#2f5bd3;color:#fff;border-radius:12px 12px 4px 12px;padding:4px 10px;font-size:12.5px}.answer{align-self:flex-start;background:var(--soft);border-radius:12px 12px 12px 4px;padding:4px 10px;font-size:12.5px}
.works-hint{margin:14px 0 0;font-size:13px;color:var(--sub);text-align:center}.tm-note{margin:6px 0 0;font-size:12px;color:var(--sub);text-align:center}
.apps-env{display:flex;align-items:center;gap:8px;margin:16px 0 6px;color:var(--env);font-size:15px}.apps-env b{font-size:16px}.apps-env span{color:var(--sub);font-size:13px;font-weight:600}
.apps{list-style:none;margin:0;padding:0;display:grid;gap:10px}.apps li{border-top:1px solid var(--line);padding-top:10px;scroll-margin-top:84px;border-radius:10px;transition:background .3s}.apps li:target{background:var(--soft);box-shadow:0 0 0 8px var(--soft)}
.apps p{margin:4px 0 0;font-size:14px;color:var(--sub)}.app-head{display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap}.src{font-size:13px;white-space:nowrap}
@media (max-width:960px){.envs{grid-template-columns:1fr}.tiles{grid-template-columns:repeat(3,1fr)}.steps{grid-template-columns:1fr}}
@media (max-width:640px){.tiles{grid-template-columns:1fr}.env{padding:16px}.works-flow{padding:16px}.env-title{font-size:20px}.tile{flex-direction:row;flex-wrap:wrap;align-items:center;column-gap:10px}.tile-desc{flex-basis:100%;order:3}.tile-top{flex:1 1 0;min-width:0;column-gap:6px}.st{order:2;margin-left:auto}.works-hint,.tm-note{text-align:left}}`;
