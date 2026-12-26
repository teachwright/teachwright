/**
 * 설치 안내 페이지(install.html → /install)를 그린다. 자료는 install-guide.mjs 하나뿐이다.
 * 「어떤 앱을 쓰세요?」에서 앱을 누르면 그 앱의 설치 순서(#앱 id)로 간다. 스크립트 없이도 모두 읽힌다.
 * 회사 로고·아이콘은 쓰지 않고 앱 이름은 글자로만 쓴다.
 */
import { REMOTE_MCP_URL } from './content.mjs';
import { ARROW, escapeHtml as esc, pageBottom, pageTop } from './layout.mjs';
import {
  GET_KINDS, GET_LEVELS, GUIDES, RELEASE_PAGE_URL, RELEASE_TAG, getText, releaseFile,
} from './install-guide.mjs';
import { SUPPORT_CSS, supportTable } from './support-view.mjs';
import { TEACHER_KIT } from './teacher-kit-guide.mjs';

const KIND_LABELS = { web: '웹 · 앱', cli: '터미널' };
const INSTALL_DOC_URL = 'https://github.com/teachwright/teachwright/blob/main/docs/guide/install.md';
export const UNTESTED_TAG = '<span class="tag-untested">시험 전</span>';
/** 직접 시험하지 않고 공식 도움말만으로 쓴 앱의 머리 표시. */
export const OFFICIAL_ONLY_TAG = '<span class="tag-untested">시험 전 · 공식 도움말만</span>';

const testedTag = (date) => `<span class="tag-tested">시험함 · ${date}</span>`;
const markTag = (item) => {
  if (item.untested) return ` ${UNTESTED_TAG}`;
  return item.tested ? ` ${testedTag(item.tested)}` : '';
};

/** 복사 상자. id 는 페이지 안에서 하나뿐이어야 한다(시험이 확인). */
function copyBox(id, { label, value }) {
  return `<div class="cmd"><span class="cmd-label">${esc(label)}</span><code id="${id}">${esc(value)}</code>`
    + `<button type="button" data-copy="${esc(value)}" data-target="${id}" aria-label="${esc(label)} 복사">복사</button></div>`;
}

function getChips(gets) {
  return `<ul class="gets">${GET_KINDS.map((kind) => `<li class="get get-${gets[kind.key]}">`
    + `<span class="get-name">${kind.short}</span><span class="get-level">${getText(gets[kind.key])}</span></li>`).join('')}</ul>`;
}

function chooser() {
  const cards = GUIDES.map((guide) => `<li><a class="pick pick-${guide.kind}" href="#${guide.id}">`
    + `<span class="pick-top"><b>${esc(guide.name)}</b><span class="pick-where">${esc(guide.where)}</span></span>`
    + `<span class="pick-how">${esc(guide.method)}</span>${getChips(guide.gets)}`
    + `<span class="pick-go">설치 순서 보기 ${ARROW}</span></a></li>`).join('');
  return `<section id="choose" class="wrap choose" aria-labelledby="choose-title">
<h2 id="choose-title">어떤 앱을 쓰세요?</h2>
<p class="sub">쓰시는 앱을 누르면 그 앱의 설치 순서로 갑니다. 앱마다 받는 것이 다릅니다.</p>
<ul class="picks">${cards}</ul>
<p class="sub moving"><a href="#${TEACHER_KIT.id}">teacher-kit을 쓰고 계셨나요? 옮겨 오기 안내 ${ARROW}</a></p>
</section>`;
}

function supportSection() {
  return `<section id="support" class="wrap choose" aria-labelledby="support-title">
<h2 id="support-title">내 앱에서 무엇이 되나요?</h2>
<p class="sub">이름을 누르면 그 앱의 설치 순서로 갑니다.</p>
${supportTable()}
</section>`;
}

function compareTable() {
  const head = GET_KINDS.map((kind) => `<th scope="col">${kind.title}</th>`).join('');
  const rows = GUIDES.map((guide) => `<tr><th scope="row"><a href="#${guide.id}">${esc(guide.name)}</a> <span class="muted">${esc(guide.where)}</span></th>`
    + GET_KINDS.map((kind) => `<td class="get-${guide.gets[kind.key]}">${getText(guide.gets[kind.key])}</td>`).join('') + '</tr>').join('');
  const legend = Object.entries(GET_LEVELS).map(([key, level]) => `<li class="get-${key}"><b>${level.mark} ${level.label}</b></li>`).join('');
  const kinds = GET_KINDS.map((kind) => `<li><b>${kind.title}</b>: ${kind.line}</li>`).join('');
  return `<section id="compare" class="band"><div class="wrap">
<h2>앱마다 받는 것</h2>
<p class="sub">같은 Teachwright라도 앱이 허락하는 만큼만 받습니다.</p>
<ul class="kinds">${kinds}</ul>
<div class="table-wrap"><table class="compare"><thead><tr><th scope="col">앱</th>${head}</tr></thead><tbody>${rows}</tbody></table></div>
<ul class="legend" aria-label="표시 뜻">${legend}<li>「△ 가벼운 판」은 스크립트·한글 양식을 뺀 스킬, 「? 시험 전」은 만들었지만 아직 직접 확인하지 못한 것입니다.</li></ul>
</div></section>`;
}

function downloads(items) {
  return `<ul class="dl">${items.map((item) => `<li><a class="dl-btn" href="${releaseFile(item.file)}" download>`
    + `<b>${esc(item.label)}</b><code>${esc(item.file)}</code></a></li>`).join('')}</ul>`;
}

function steps(guide) {
  return `<ol class="howto">${guide.steps.map((step, index) => `<li><span class="no" aria-hidden="true">${index + 1}</span><div><p>${step.html}</p>`
    + (step.copy ? copyBox(`${guide.id}-step${index + 1}`, step.copy) : '')
    + (step.downloads ? downloads(step.downloads) : '') + '</div></li>').join('')}</ol>`;
}

function optional(guide) {
  const extra = guide.optional;
  if (!extra) return '';
  return `<div class="optional"><h4>${esc(extra.title)}${extra.untested ? ` ${UNTESTED_TAG}` : ''}</h4><p>${extra.html}</p>`
    + (extra.copy ? copyBox(`${guide.id}-optional`, extra.copy) : '') + '</div>';
}

function verify(guide) {
  return `<div class="chat"><div class="ask"><span class="who">이렇게 물어보면</span><code id="${guide.id}-ask">${esc(guide.verify.ask)}</code>`
    + `<button type="button" data-copy="${esc(guide.verify.ask)}" data-target="${guide.id}-ask" aria-label="질문 복사">복사</button></div>`
    + `<div class="answer"><span class="who">이런 답이 나옵니다</span><p>${guide.verify.expect}</p></div></div>`;
}

function troubles(guide) {
  return `<dl class="faq">${guide.troubles.map((item, index) => `<div><dt>${item.q}</dt><dd>${item.a}`
    + (item.copy ? copyBox(`${guide.id}-fix${index + 1}`, item.copy) : '') + '</dd></div>').join('')}</dl>`;
}

function upkeep(guide) {
  const list = (items) => `<ul>${items.map((item) => `<li>${item.html}${markTag(item)}</li>`).join('')}</ul>`;
  return `<div class="upkeep"><div><h3>업데이트</h3>${list(guide.update)}</div><div><h3>지우기</h3>${list(guide.remove)}</div></div>`;
}

function guideSection(guide, index) {
  const sources = guide.sources.map((source) => `<a href="${source.url}">${esc(source.label)}</a>`).join(' · ');
  return `<section id="${guide.id}" class="guide guide-${guide.kind}${index % 2 ? ' band' : ''}" aria-labelledby="${guide.id}-title"><div class="wrap">
<header class="guide-head"><div><p class="kicker">${KIND_LABELS[guide.kind]}</p><h2 id="${guide.id}-title">${esc(guide.name)} <span class="where">${esc(guide.where)}</span></h2></div>${guide.official ? OFFICIAL_ONLY_TAG : testedTag(guide.tested)}</header>
<div class="receive"><b>받는 것</b>${getChips(guide.gets)}<p>${guide.getsNote}</p></div>
<div class="guide-grid">
<div class="part part-needs"><h3><span class="pno">1</span>필요한 것</h3><ul class="needs">${guide.needs.map((need) => `<li>${need}</li>`).join('')}</ul></div>
<div class="part part-steps"><h3><span class="pno">2</span>설치 순서</h3>${steps(guide)}${optional(guide)}</div>
<div class="part part-verify"><h3><span class="pno">3</span>설치 확인</h3>${verify(guide)}</div>
<div class="part part-faq"><h3><span class="pno">4</span>자주 막히는 곳</h3>${troubles(guide)}</div>
</div>
${upkeep(guide)}
<p class="guide-foot"><span>근거: ${sources}</span><a href="#choose">↑ 다른 앱 고르기</a></p>
</div></section>`;
}

/** teacher-kit(이전 이름의 플러그인)에서 옮겨 오기. 앱 고르기(GUIDES)와 따로 둔다. */
function teacherKitSection() {
  const { id, title, lead, web, code, same, changed } = TEACHER_KIT;
  const part = (key, item) => `<div class="part"><h3>${esc(item.title)}${markTag(item)}</h3>${steps({ id: `${id}-${key}`, steps: item.steps })}</div>`;
  const list = (heading, items) => `<div><h3>${heading}</h3><ul>${items.map((item) => `<li>${item}</li>`).join('')}</ul></div>`;
  return `<section id="${id}" class="guide guide-web" aria-labelledby="${id}-title"><div class="wrap">
<header class="guide-head"><div><p class="kicker">이미 쓰고 계셨다면</p><h2 id="${id}-title">${esc(title)}</h2></div></header>
<div class="receive"><p>${lead}</p></div>
<div class="moving-grid">${part('web', web)}${part('code', code)}</div>
<div class="upkeep">${list('그대로 쓰는 것', same)}${list('달라진 점', changed)}</div>
<p class="guide-foot"><a href="#choose">↑ 다른 앱 고르기</a></p>
</div></section>`;
}

function intro() {
  return `<header class="install-hero"><div class="wrap">
<p class="eyebrow"><span class="dot"></span>${RELEASE_TAG} 기준 설치 안내</p>
<h1>내 AI 앱에 Teachwright 설치하기</h1>
<p class="lead">개발을 몰라도 따라 할 수 있게 앱마다 같은 순서로 적었습니다. <b>필요한 것 → 설치 순서 → 설치 확인 → 자주 막히는 곳</b>.</p>
<p class="muted">적힌 내용은 Teachwright가 직접 시험한 것과 회사 공식 도움말에 있는 것뿐입니다. 시험하지 않은 것에는 ${UNTESTED_TAG}를 붙였습니다. 내려받는 파일은 <a href="${RELEASE_PAGE_URL}">${RELEASE_TAG} 릴리스</a>에 있습니다.</p>
</div></header>`;
}

export const INSTALL_CSS = `${SUPPORT_CSS}
.install-hero{padding:56px 0 8px}.install-hero h1{font-size:44px;line-height:1.15;letter-spacing:-.03em;margin:14px 0 12px}.install-hero .lead{margin:0 0 10px;max-width:760px}.install-hero .muted{max-width:760px;margin:0;font-size:15px}
.choose{padding-top:40px}.picks{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.pick{display:flex;flex-direction:column;gap:8px;height:100%;background:var(--card);border:1px solid var(--line);border-top:4px solid var(--kind);border-radius:16px;padding:18px;color:var(--text);transition:transform .15s,border-color .15s,box-shadow .15s}
.pick:hover{text-decoration:none;transform:translateY(-2px);border-color:var(--kind);box-shadow:0 10px 24px rgba(20,32,74,.12)}.pick-web{--kind:var(--blue)}.pick-cli{--kind:var(--orange)}
.pick-top{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}.pick-top b{font-size:21px;letter-spacing:-.01em}.pick-where{font-size:13px;font-weight:700;color:var(--sub)}.pick-how{font-size:14px;color:var(--sub)}.pick-go{margin-top:auto;font-size:14px;font-weight:800;color:var(--kind)}
.gets{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px}.get{display:inline-flex;gap:6px;align-items:center;font-size:12.5px;border-radius:8px;padding:3px 8px;border:1px solid var(--line);background:var(--bg)}.get-name{color:var(--sub);font-weight:700}.get-level{font-weight:800}
.get-yes .get-level,td.get-yes,.legend .get-yes b{color:var(--ok)}.get.get-yes{background:var(--okbg);border-color:transparent}.get-lite .get-level,td.get-lite,.legend .get-lite b{color:var(--purple)}
.get-untested .get-level,td.get-untested,.legend .get-untested b{color:var(--orange)}.get.get-untested{border-style:dashed}.get-no .get-level,td.get-no,.legend .get-no b{color:var(--sub)}
.kinds{margin:0 0 18px;padding-left:20px;color:var(--sub);font-size:15px}.kinds b{color:var(--text)}
.table-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:16px;background:var(--card)}.compare{width:100%;border-collapse:collapse;font-size:15px;min-width:560px}.compare th,.compare td{padding:12px 14px;border-bottom:1px solid var(--line);text-align:left}.compare tbody tr:last-child>*{border-bottom:0}
.compare thead th{font-size:13px;color:var(--sub);background:var(--bg2)}.compare tbody th{font-weight:700}.compare tbody th .muted{display:block;font-weight:600;font-size:12.5px}.compare td{font-weight:800;white-space:nowrap}
.legend{list-style:none;margin:14px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:var(--sub)}.legend li:last-child{flex-basis:100%}
.guide{padding:64px 0;scroll-margin-top:60px}.guide-cli{--kind:var(--orange)}.guide-web{--kind:var(--blue)}.guide-head{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap;margin-bottom:16px}.guide-head .kicker{color:var(--kind)}.guide-head h2{margin:0}.where{font-size:18px;font-weight:700;color:var(--sub);letter-spacing:0}
.tag-tested,.tag-untested{display:inline-block;font-size:12px;font-weight:800;border-radius:999px;padding:2px 9px;white-space:nowrap;vertical-align:middle;letter-spacing:0}.tag-tested{background:var(--okbg);color:var(--ok)}.tag-tested::before{content:"✓ "}.tag-untested{border:1px dashed var(--orange);color:var(--orange)}
.receive{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--kind);border-radius:14px;padding:14px 16px;display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;margin-bottom:18px}.receive>b{font-size:14px}.receive p{flex-basis:100%;margin:0;font-size:14.5px;color:var(--sub)}
.guide-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);grid-template-rows:auto auto 1fr;grid-auto-flow:column;gap:16px}.part{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:20px;min-width:0}.part-steps{grid-column:2;grid-row:1/4}.part-needs{grid-column:1;grid-row:1}.part-verify{grid-column:1;grid-row:2}.part-faq{grid-column:1;grid-row:3;align-self:start}.part h3{display:flex;align-items:center;gap:10px;font-size:18px;margin:0 0 12px}
.pno{flex:none;width:26px;height:26px;border-radius:8px;display:grid;place-items:center;font-size:13px;font-weight:800;color:var(--kind);background:color-mix(in srgb,var(--kind) 15%,transparent)}
.needs{margin:0;padding-left:20px;display:grid;gap:8px;font-size:15px}.howto{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:minmax(0,1fr);gap:14px}.howto>li{display:flex;gap:12px}.howto p{margin:2px 0 0;font-size:15px}.howto>li>div{flex:1;min-width:0}
.no{flex:none;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;font-weight:800;font-size:14px;color:#fff;background:linear-gradient(135deg,#1f3a8a,#5a2d82)}
.cmd{display:flex;align-items:center;gap:8px;margin-top:8px;background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:6px 6px 6px 12px;min-width:0}.cmd-label{font-size:11.5px;font-weight:800;color:var(--sub);white-space:nowrap}.cmd code{flex:1;min-width:0;background:none;padding:2px 0;font-size:13.5px;white-space:normal;overflow-wrap:anywhere;word-break:break-all}.cmd button{padding:7px 12px;font-size:14px}
.dl{list-style:none;margin:10px 0 0;padding:0;display:grid;grid-template-columns:repeat(2,1fr);gap:8px}.dl-btn{display:flex;flex-direction:column;gap:1px;border:1px solid var(--line);border-radius:10px;padding:8px 11px;background:var(--bg);color:var(--text)}.dl-btn:hover{text-decoration:none;border-color:var(--blue)}.dl-btn b{font-size:14px}.dl-btn code{background:none;padding:0;font-size:12px;color:var(--blue)}.dl-btn code::before{content:"↓ "}
.optional{margin-top:16px;border-top:1px dashed var(--line);padding-top:14px}.optional h4,.upkeep h3{margin:0 0 6px;font-size:15px}.optional p{margin:0;font-size:14.5px;color:var(--sub)}
.chat{display:grid;grid-template-columns:minmax(0,1fr);gap:10px}.who{display:block;font-size:12px;font-weight:800;color:var(--sub);margin-bottom:4px}.ask{background:var(--soft);border-radius:14px 14px 4px 14px;padding:10px 12px;display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}.ask .who{flex-basis:100%;margin:0}.ask code{flex:1;min-width:0;background:none;padding:0;font-family:inherit;font-weight:700;font-size:15px;white-space:normal}.ask button{padding:6px 12px;font-size:13.5px}
.answer{border:1px solid var(--line);border-radius:14px 14px 14px 4px;padding:10px 12px}.answer p{margin:0;font-size:14.5px}
.faq{margin:0;display:grid;grid-template-columns:minmax(0,1fr);gap:12px}.faq dt{font-weight:800;font-size:15px}.faq dt::before{content:"Q. ";color:var(--kind)}.faq dd{margin:3px 0 0;font-size:14.5px;color:var(--sub)}
.upkeep{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px;margin-top:16px}.upkeep>div{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}.upkeep ul{margin:0;padding-left:18px;font-size:14.5px;display:grid;gap:6px}
.guide-foot{display:flex;justify-content:space-between;gap:8px 16px;flex-wrap:wrap;margin:16px 0 0;font-size:13px;color:var(--sub)}.guide-foot a{font-weight:700}
.moving{margin:20px 0 0;font-weight:700}.moving-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.finale-mini{padding:40px 24px 56px}.nav-links a[aria-current]{color:var(--text)}
@media (max-width:960px){.moving-grid{grid-template-columns:minmax(0,1fr)}.picks{grid-template-columns:repeat(2,1fr)}.guide-grid{grid-template-columns:minmax(0,1fr);grid-template-rows:none;grid-auto-flow:row}.part-steps,.part-needs,.part-verify,.part-faq{grid-column:auto;grid-row:auto}}
@media (max-width:640px){.install-hero{padding:36px 0 0}.install-hero h1{font-size:32px}.picks{grid-template-columns:1fr}.guide{padding:44px 0}.where{display:block;font-size:15px;margin-top:2px}.part{padding:16px}.dl{grid-template-columns:1fr}.upkeep{grid-template-columns:minmax(0,1fr)}.cmd-label{display:none}.compare{font-size:14px}}`;

/** 설치 안내 페이지 HTML. */
export function renderInstallPage({ version }) {
  const description = `Claude·ChatGPT·Gemini·Claude Code·Codex·Antigravity에서 Teachwright를 설치하는 순서. 앱마다 필요한 것, 설치 확인, 자주 막히는 곳. ${RELEASE_TAG} 기준.`;
  return `${pageTop({ title: '설치 안내 · Teachwright', description, path: '/install', css: INSTALL_CSS })}
<main id="top">
${intro()}
${supportSection()}
${chooser()}
${compareTable()}
${GUIDES.map(guideSection).join('\n')}
${teacherKitSection()}
<section class="wrap finale-mini"><p class="muted">교육과정 데이터 도구 주소는 모든 앱에서 같습니다: <code>${REMOTE_MCP_URL}</code>. 더 자세한 기록은 <a href="${INSTALL_DOC_URL}">설치와 업데이트 문서</a>에 있습니다.</p></section>
</main>
${pageBottom(version)}`;
}
