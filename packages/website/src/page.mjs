/**
 * 공식 사이트(teachwright.dev) 첫 화면 HTML 을 만든다. 같은 입력에는 같은 결과.
 * 외부 스크립트·글꼴·추적 코드는 쓰지 않는다. 그림은 같은 사이트의 img/ 아래 파일과 이 파일 안의 SVG 뿐이다.
 */
import {
  APP_MODES, APPS, GALLERY_SHEETS, GALLERY_SLIDES, GALLERY_URL, INSTALL_URL, QUICK_START_URL, RELEASES_URL,
  REMOTE_MCP_URL, REPO_URL, SITE_ORIGIN, SKILLS, TOOL_EXAMPLES, TRADEMARK_NOTE,
} from './content.mjs';
import { percent } from './stats.mjs';

const LEVEL_LABELS = [['elementary', '초등학교'], ['middle', '중학교'], ['high', '고등학교']];

export const escapeHtml = (text) => String(text)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
const num = (value) => value.toLocaleString('en-US');

const GITHUB_ICON = '<svg viewBox="0 0 16 16" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>';
const ARROW = '<span aria-hidden="true">→</span>';

function copyBox(id) {
  return `<div class="copy"><span class="copy-label">MCP 주소</span><code id="${id}">${REMOTE_MCP_URL}</code>`
    + `<button type="button" data-copy="${REMOTE_MCP_URL}" data-target="${id}" aria-label="MCP 주소 복사">복사</button></div>`;
}

/** 앱 칸: 이름은 글자로만, 회사 로고·아이콘이나 그 모양은 쓰지 않는다. 누르면 연결하기 안내의 그 앱으로 간다. */
function appTiles() {
  return APPS.map((item) => `<li><a class="tile" href="#app-${item.id}">`
    + `<span class="tile-top"><b class="tile-name">${escapeHtml(item.name)}</b>${item.ok ? '<span class="tile-ok" title="실제로 시험함">✓ 시험함</span>' : ''}</span>`
    + `<span class="tile-desc">${escapeHtml(item.blurb)}</span>`
    + `<span class="mode ${item.mode}">${APP_MODES[item.mode]}</span></a></li>`).join('');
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

function worksWith() {
  return `<div class="works" id="works-with">
<div class="works-apps"><p class="works-title">Works with <span>· 이 앱들에서 바로 씁니다</span></p><ul class="tiles">${appTiles()}</ul><p class="works-hint">칸을 누르면 그 앱의 연결 방법으로 갑니다. <a href="#mcp">연결하기 안내 전체 보기</a></p></div>
<div class="works-flow"><p class="works-title">주소로 연결하는 앱은 <span>· 세 단계</span></p>${flowSteps()}</div>
<p class="tm-note">${escapeHtml(TRADEMARK_NOTE)}</p>
</div>`;
}

function hero(stats, templates, toolCount) {
  const strip = [
    [String(SKILLS.length), '교사용 스킬'],
    [String(toolCount), 'MCP 도구'],
    [num(stats.standards), '성취기준'],
    [num(templates.slideDesigns), '슬라이드 디자인'],
  ].map(([value, label]) => `<div><b>${value}</b><span>${label}</span></div>`).join('');
  return `<header class="hero">
<div class="glow" aria-hidden="true"></div>
<div class="wrap">
<p class="eyebrow"><span class="dot"></span>오픈소스 · MIT · v0.1.0 개발 중</p>
<img class="hero-logo" src="img/logo.svg" width="72" height="72" alt="">
<h1>Teachwright</h1>
<p class="lead">교육과정 MCP와 교사용 스킬을 Claude, ChatGPT, Gemini, Codex 같은 여러 AI 에이전트에서 똑같이 쓰게 하는 오픈소스 도구 모음</p>
<div class="cta-row"><a class="btn primary" href="${QUICK_START_URL}">시작하기 ${ARROW}</a><a class="btn ghost" href="${REPO_URL}">${GITHUB_ICON}GitHub</a></div>
${copyBox('hero-url')}
${worksWith()}
<picture class="showcase">
<source srcset="img/showcase-dark.webp" media="(prefers-color-scheme: dark)">
<img src="img/showcase-light.webp" width="1600" height="860" alt="Teachwright로 만든 수업 슬라이드와 학습지 견본">
</picture>
<div class="strip">${strip}</div>
</div>
</header>`;
}

function skillsSection() {
  const cards = SKILLS.map((skill, index) => `<li class="skill"><span class="idx">${String(index + 1).padStart(2, '0')}</span>`
    + `<b>${escapeHtml(skill.title)}</b><span>${escapeHtml(skill.desc)}</span><code>${skill.id}</code></li>`).join('');
  return `<section id="skills" class="wrap">
<p class="kicker">Skills</p>
<h2>교사용 스킬 ${SKILLS.length}개</h2>
<p class="sub">한글(hwpx) 파일로 만듭니다. 수업 PPT는 .pptx·HTML로 만듭니다. 성취기준은 교육과정 원문에서 가져와 확인합니다.</p>
<ul class="skills">${cards}</ul>
</section>`;
}

function mcpSection(tools) {
  const apps = APPS.map((item) => `<li id="app-${item.id}"><div class="app-head"><b>${item.app}</b><span class="pill${item.ok ? ' ok' : ''}">${item.status}</span></div><p>${item.how}</p></li>`).join('');
  const toolItems = tools.map((tool) => `<li><div><b>${escapeHtml(tool.title)}</b><code>${escapeHtml(tool.name)}</code></div>`
    + `<q>${escapeHtml(TOOL_EXAMPLES[tool.name] ?? '')}</q></li>`).join('');
  return `<section id="mcp" class="band"><div class="wrap">
<p class="kicker">Curriculum MCP</p>
<h2>AI가 성취기준을 지어내지 않게</h2>
<p class="sub">2022 개정 교육과정 원문과 성취수준을 출처와 함께 내주는 MCP 서버입니다. 인증 없이 쓰는 읽기 전용 원격 서버가 있고, 내 컴퓨터에서 돌리는 로컬 서버도 있습니다.</p>
<div class="mcp-grid">
<div class="card connect"><h3>연결하기</h3><p class="muted">앱의 커넥터(사용자 지정 MCP) 설정에 이 주소를 넣습니다.</p>${copyBox('mcp-url')}
<ul class="apps">${apps}</ul>
<p class="muted small">메뉴 이름은 앱 판과 요금제에 따라 다를 수 있습니다. 로컬 서버와 단계별 안내는 <a href="${INSTALL_URL}">설치와 업데이트</a>에 있습니다.</p></div>
<div><h3 class="tools-title">도구 ${tools.length}개 <span class="muted">· 이렇게 물어보세요</span></h3><ul class="tools">${toolItems}</ul></div>
</div>
</div></section>`;
}

function dataSection(stats) {
  const share = LEVEL_LABELS.map(([key, label]) => {
    const width = stats.standards > 0 ? (stats.levels[key].standards / stats.standards) * 100 : 0;
    return `<i class="${key}" style="width:${width.toFixed(2)}%" title="${label} ${num(stats.levels[key].standards)}"></i>`;
  }).join('');
  const cards = LEVEL_LABELS.map(([key, label]) => {
    const level = stats.levels[key];
    const width = level.standards > 0 ? Math.min(100, (level.withLevels / level.standards) * 100) : 0;
    return `<div class="card level ${key}"><div class="lv"><i></i>${label}</div><div class="big">${num(level.standards)}</div>`
      + `<div class="muted">성취기준 · ${num(level.subjects)}과목</div>`
      + `<div class="meter"><span>성취수준 연결</span><b>${percent(level.withLevels, level.standards)}</b></div>`
      + `<div class="bar"><i style="width:${width.toFixed(1)}%"></i></div></div>`;
  }).join('');
  const small = [
    ['성취수준 연결', percent(stats.withLevels, stats.standards), `성취기준 ${num(stats.withLevels)}개 · 수준별 문장 ${num(stats.levelStatements)}개`],
    ['핵심 아이디어', num(stats.coreIdeas), '교육과정 내용 체계표 문장'],
    ['교수·학습 및 평가', `${num(stats.teachingAssessmentSubjects)}과목`, '고려 사항·교수·학습·평가 방법 (고시 원문)'],
    ['선수·후속 성취기준 연결', num(stats.graphLinks), `${num(stats.graphSubjectGroups)}개 교과 · 규칙으로 만든 참고용`],
  ].map(([label, value, note]) => `<div class="card stat"><div class="muted">${label}</div><div class="big">${value}</div><div class="muted">${note}</div></div>`).join('');
  return `<section id="data" class="wrap">
<p class="kicker">Data</p>
<h2>담긴 데이터</h2>
<p class="sub">2022 개정 교육과정 · 저장소 데이터(data/kr/2022)에서 센 숫자입니다.</p>
<div class="card"><b>성취기준 ${num(stats.standards)}개 · 과목 ${num(stats.subjects)}개</b><div class="share" role="img" aria-label="학교급별 성취기준 비율">${share}</div>
<div class="grid g3">${cards}</div></div>
<div class="grid g4">${small}</div>
</section>`;
}

function howSection() {
  return `<section id="how" class="band"><div class="wrap">
<p class="kicker">Architecture</p>
<h2>어떻게 이어지나</h2>
<p class="sub">교사의 요청부터 한글·PowerPoint 파일까지.</p>
<div class="flow">
<div class="node teacher"><b>교사</b></div>
<div class="down">↓ 요청 · ↑ 결과 파일</div>
<div class="card node accent-b"><b>AI 앱</b><span>Claude · ChatGPT · Gemini · Codex · Antigravity</span></div>
<div class="down">↓ 도구 호출 · 스킬 실행</div>
<div class="grid g2">
<div class="card node accent-p"><b>교육과정 MCP</b><span>원격 mcp.teachwright.dev (Cloudflare Worker) · 로컬 node (stdio)</span></div>
<div class="card node accent-o"><b>스킬 ${SKILLS.length}개</b><span>지도안 · 학습지 · 수업 PPT · 평가 · 학생부 초안</span></div>
<div class="card node accent-p"><b>교육과정 데이터</b><span>성취기준 · 성취수준 · 핵심 아이디어 · 교수·학습</span></div>
<div class="card node accent-o"><b>결과 파일</b><span>한글 hwpx · PowerPoint pptx · HTML 발표 자료</span></div>
</div>
</div>
</div></section>`;
}

function gallerySection(templates) {
  const slide = (item) => `<figure><img src="img/gallery/${item.src}" width="240" height="135" loading="lazy" alt="${escapeHtml(item.name)}"><figcaption>${escapeHtml(item.name)}</figcaption></figure>`;
  const sheet = (item) => `<figure><img src="img/gallery/${item.src}" width="180" height="254" loading="lazy" alt="${escapeHtml(item.name)}"><figcaption>${escapeHtml(item.name)}</figcaption></figure>`;
  return `<section id="gallery" class="wrap">
<p class="kicker">Gallery</p>
<h2>양식 갤러리</h2>
<p class="sub">슬라이드 디자인 ${num(templates.slideDesigns)}종, 학습지 틀 ${num(templates.worksheetFrames)}종, 컬러 디자인 ${num(templates.colorDesigns)}종, 4세대 디자인 ${num(templates.gen4Designs)}종을 이름으로 고릅니다. 요청에 "디자인은 &quot;칠판&quot;으로"처럼 넣으면 됩니다.</p>
<div class="slides">${GALLERY_SLIDES.map(slide).join('')}</div>
<div class="sheets">${GALLERY_SHEETS.map(sheet).join('')}</div>
<p class="center"><a class="btn ghost" href="${GALLERY_URL}">양식 갤러리 전체 보기 ${ARROW}</a></p>
</section>`;
}

function finale() {
  return `<section class="finale"><div class="wrap">
<h2>지금 쓰는 AI에 붙여 보세요</h2>
<p class="sub">플러그인·스킬 묶음은 릴리스에서, 교육과정 도구는 주소 하나로 연결합니다.</p>
<div class="cta-row"><a class="btn primary" href="${QUICK_START_URL}">5분 설치 안내 ${ARROW}</a><a class="btn ghost" href="${RELEASES_URL}">릴리스 내려받기</a><a class="btn ghost" href="${REPO_URL}">${GITHUB_ICON}GitHub</a></div>
</div></section>`;
}

const CSS = `:root{color-scheme:light dark;--bg:#f6f8fd;--bg2:#eef2fb;--card:#fff;--line:#dde3f1;--text:#14204a;--sub:#5b6489;--blue:#2f5bd3;--purple:#6b3fa0;--orange:#e07a2f;--track:#e6ebf7;--soft:#eef2ff;--code:#eef1f8;--ok:#237a45;--okbg:#e3f4ea;--glow1:rgba(47,91,211,.22);--glow2:rgba(224,122,47,.16);--nav:rgba(246,248,253,.78)}
@media (prefers-color-scheme:dark){:root{--bg:#0b1126;--bg2:#0f1733;--card:#141d3d;--line:#28335f;--text:#f1f4ff;--sub:#a9b3da;--blue:#82a2ff;--purple:#bb94f2;--orange:#f4a261;--track:#243058;--soft:#18224a;--code:#1d2852;--ok:#7fd8a0;--okbg:#173a2a;--glow1:rgba(130,162,255,.22);--glow2:rgba(244,162,97,.14);--nav:rgba(11,17,38,.78)}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%;scroll-behavior:smooth;scroll-padding-top:72px}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.65 Pretendard,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",system-ui,sans-serif;word-break:keep-all;overflow-wrap:anywhere}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}code{font:.86em ui-monospace,SFMono-Regular,Consolas,monospace;background:var(--code);padding:.1em .4em;border-radius:6px}img{max-width:100%;height:auto}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}
nav.top{position:sticky;top:0;z-index:10;background:var(--nav);backdrop-filter:saturate(1.6) blur(12px);-webkit-backdrop-filter:saturate(1.6) blur(12px);border-bottom:1px solid var(--line)}
nav.top .wrap{display:flex;align-items:center;gap:20px;height:60px}.brand{display:flex;align-items:center;gap:10px;font-weight:800;color:var(--text);font-size:17px}.brand img{width:28px;height:28px}.brand:hover{text-decoration:none}
.nav-links{display:flex;gap:22px;margin-left:auto;font-weight:600;font-size:15px}.nav-links a{color:var(--sub)}.nav-links a:hover{color:var(--text);text-decoration:none}
.nav-gh{display:inline-flex;align-items:center;gap:6px;font-weight:700;font-size:14px;color:var(--text);border:1px solid var(--line);border-radius:10px;padding:6px 12px;background:var(--card)}.nav-gh:hover{text-decoration:none;border-color:var(--sub)}
.hero{position:relative;overflow:hidden;text-align:center;padding:72px 0 40px}.glow{position:absolute;inset:-200px 0 auto;height:720px;background:radial-gradient(600px 320px at 30% 30%,var(--glow1),transparent 70%),radial-gradient(520px 300px at 72% 24%,var(--glow2),transparent 70%);pointer-events:none}
.hero .wrap{position:relative}.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:13px;font-weight:700;color:var(--sub);background:var(--card);border:1px solid var(--line);border-radius:999px;padding:5px 12px;margin:0 0 24px}.dot{width:8px;height:8px;border-radius:50%;background:var(--ok)}
.hero-logo{display:block;margin:0 auto}.hero h1{font-size:64px;line-height:1.1;letter-spacing:-.035em;margin:18px 0 14px;padding-bottom:4px;background:linear-gradient(135deg,var(--text) 30%,var(--blue) 70%,var(--purple));-webkit-background-clip:text;background-clip:text;color:transparent}
.lead{font-size:20px;color:var(--sub);max-width:680px;margin:0 auto}
.cta-row{display:flex;gap:12px;justify-content:center;flex-wrap:wrap;margin-top:28px}.btn{display:inline-flex;align-items:center;gap:8px;font-weight:700;border-radius:12px;padding:12px 20px;font-size:16px}.btn:hover{text-decoration:none}
.btn.primary{background:linear-gradient(135deg,#1f3a8a,#5a2d82);color:#fff;box-shadow:0 8px 24px rgba(31,58,138,.28)}.btn.primary:hover{filter:brightness(1.1)}.btn.ghost{background:var(--card);color:var(--text);border:1px solid var(--line)}.btn.ghost:hover{border-color:var(--sub)}
.copy{display:flex;align-items:center;gap:10px;max-width:600px;margin:24px auto 0;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:7px 7px 7px 16px;text-align:left}
.copy-label{font-size:12px;font-weight:800;color:var(--sub);white-space:nowrap;letter-spacing:.04em}.copy code{background:none;padding:0;font-size:15px;flex:1;overflow:auto;white-space:nowrap}
button{font:inherit;font-weight:700;border:0;border-radius:10px;padding:9px 16px;background:var(--text);color:var(--bg);cursor:pointer;white-space:nowrap}button:focus-visible,.btn:focus-visible,a:focus-visible{outline:3px solid var(--orange);outline-offset:2px}
.showcase img{display:block;margin:48px auto 0;border-radius:18px;border:1px solid var(--line);box-shadow:0 30px 80px rgba(20,32,74,.18)}
.strip{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:36px auto 0;max-width:880px}.strip div{display:flex;flex-direction:column;align-items:center;padding:6px}.strip b{font-size:34px;letter-spacing:-.02em;line-height:1.1}.strip span{color:var(--sub);font-size:14px}
section{padding:84px 0}.band{background:var(--bg2);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.kicker{font-size:13px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--blue);margin:0 0 8px}h2{font-size:38px;line-height:1.2;letter-spacing:-.025em;margin:0 0 10px}h3{font-size:20px;margin:0 0 6px}
.sub{color:var(--sub);font-size:17px;max-width:720px;margin:0 0 36px}.muted{color:var(--sub);font-size:14px}.small{font-size:13px;margin:14px 0 0}.center{text-align:center;margin-top:32px}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px}.grid{display:grid;gap:14px}.g2{grid-template-columns:repeat(2,1fr)}.g3{grid-template-columns:repeat(3,1fr)}.g4{grid-template-columns:repeat(4,1fr);margin-top:14px}
.skills{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(5,1fr);gap:12px}
.skill{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;display:flex;flex-direction:column;gap:4px;transition:transform .15s,border-color .15s}.skill:hover{transform:translateY(-2px);border-color:var(--blue)}
.skill .idx{font:700 12px ui-monospace,Consolas,monospace;color:var(--orange)}.skill b{font-size:17px}.skill span:not(.idx){color:var(--sub);font-size:14px;flex:1}.skill code{align-self:flex-start;font-size:12px;color:var(--sub);margin-top:8px}
.mcp-grid{display:grid;grid-template-columns:5fr 6fr;gap:20px;align-items:start}.connect .copy{margin:14px 0 18px;max-width:none}
.apps{list-style:none;margin:0;padding:0;display:grid;gap:10px}.apps li{border-top:1px solid var(--line);padding-top:10px}.apps p{margin:4px 0 0;font-size:14px;color:var(--sub)}.app-head{display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap}
.pill{font-size:12px;font-weight:700;padding:3px 9px;border-radius:999px;white-space:nowrap;background:var(--track);color:var(--sub)}.pill.ok{background:var(--okbg);color:var(--ok)}
.tools-title{margin-bottom:12px}.tools{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,1fr);gap:10px}.tools li{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:13px 15px}
.tools div{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 8px}.tools b{font-size:15px}.tools code{font-size:11.5px;color:var(--sub)}.tools q{display:block;color:var(--sub);margin-top:4px;font-size:14px}
.elementary{--c:var(--blue)}.middle{--c:var(--purple)}.high{--c:var(--orange)}.share{display:flex;gap:3px;height:14px;margin:10px 0 18px}.share i{border-radius:7px;background:var(--c)}
.lv{font-weight:700;display:flex;align-items:center;gap:8px}.lv i{width:11px;height:11px;border-radius:50%;background:var(--c)}.big{font-size:42px;font-weight:800;line-height:1.1;margin:10px 0 2px;letter-spacing:-.02em}
.meter{display:flex;justify-content:space-between;margin-top:16px;font-size:14px;color:var(--sub)}.meter b{color:var(--text)}.bar{height:9px;border-radius:5px;background:var(--track);margin-top:6px;overflow:hidden}.bar i{display:block;height:100%;background:var(--c);border-radius:5px}
.stat{background:var(--soft);border-color:transparent}.stat .big{font-size:30px}
.flow{display:grid;gap:14px;max-width:880px;margin:0 auto}.node{text-align:center;padding:18px}.node b{display:block;font-size:17px}.node span{color:var(--sub);font-size:14px}.down{text-align:center;color:var(--sub);font-size:14px;line-height:1}
.teacher{max-width:200px;margin:0 auto;background:var(--text);border-radius:999px;padding:12px}.teacher b{color:var(--bg)}.accent-p{border-top:4px solid var(--purple)}.accent-o{border-top:4px solid var(--orange)}.accent-b{border-top:4px solid var(--blue)}
.slides{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}.sheets{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:22px auto 0;max-width:760px}
figure{margin:0}figure img{display:block;width:100%;border-radius:12px;border:1px solid var(--line);background:var(--card);transition:transform .15s}figure img:hover{transform:scale(1.02)}figcaption{font-size:13px;color:var(--sub);margin-top:6px;text-align:center}
.finale{text-align:center;padding:96px 0;background:radial-gradient(600px 260px at 50% 0,var(--glow1),transparent 70%)}.finale .sub{margin:0 auto}
footer{border-top:1px solid var(--line);padding:32px 0 48px;color:var(--sub);font-size:13px}footer .wrap{display:flex;gap:16px 32px;flex-wrap:wrap;justify-content:space-between}footer p{margin:4px 0}.foot-links{display:flex;gap:18px;flex-wrap:wrap}
.works{display:grid;grid-template-columns:7fr 5fr;gap:18px;margin:36px auto 0;text-align:left}.works-title{margin:0 0 12px;font-weight:800;font-size:15px}.works-title span{color:var(--sub);font-weight:600}
.works-apps,.works-flow{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:20px}
.tiles{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.tile{display:flex;flex-direction:column;gap:6px;height:100%;padding:14px 14px 12px;border-radius:14px;border:1px solid var(--line);background:var(--bg);color:var(--text);transition:transform .15s,border-color .15s,box-shadow .15s}
.tile:hover{text-decoration:none;transform:translateY(-2px);border-color:var(--blue);box-shadow:0 10px 24px rgba(20,32,74,.12)}
.tile-top{display:flex;justify-content:space-between;align-items:baseline;gap:6px;flex-wrap:wrap}.tile-name{font-size:18px;letter-spacing:-.01em}.tile-ok{font-size:11.5px;font-weight:700;color:var(--ok)}
.tile-desc{font-size:13.5px;color:var(--sub);flex:1;line-height:1.45}
.mode{align-self:flex-start;font-size:12px;font-weight:700;padding:3px 9px;border-radius:999px}.mode.url{background:var(--soft);color:var(--blue)}.mode.plugin{background:var(--track);color:var(--purple)}
.steps{list-style:none;margin:0;padding:0;display:grid;gap:10px}.step{position:relative;display:flex;gap:12px;align-items:flex-start}
.step:not(:last-child)::after{content:"";position:absolute;left:14px;top:34px;bottom:-12px;border-left:2px dashed var(--line)}
.step-no{flex:none;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font-weight:800;font-size:14px;color:#fff;background:linear-gradient(135deg,#1f3a8a,#5a2d82)}
.step div{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px;padding-top:3px}.step b{font-size:15px}
.mock{display:flex;align-items:center;gap:8px;border:1px solid var(--line);border-radius:10px;padding:7px 10px;background:var(--bg);font-size:13px;min-width:0}.mock code{background:none;padding:0;font-size:12.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1}
.mock-copy i{font-style:normal;font-size:12px;font-weight:700;background:var(--text);color:var(--bg);border-radius:7px;padding:2px 8px}
.mock-field{flex-direction:column;align-items:stretch;gap:2px}.mock-field small{font-size:11.5px;color:var(--sub);font-weight:700}.mock-field code{border-bottom:2px solid var(--blue);padding-bottom:2px}
.mock-chat{flex-direction:column;align-items:stretch;gap:6px}.ask{align-self:flex-end;background:#2f5bd3;color:#fff;border-radius:12px 12px 4px 12px;padding:4px 10px;font-size:12.5px}.answer{align-self:flex-start;background:var(--soft);border-radius:12px 12px 12px 4px;padding:4px 10px;font-size:12.5px}
.works-hint{margin:14px 0 0;font-size:13px;color:var(--sub)}.tm-note{grid-column:1/-1;margin:2px 0 0;font-size:12px;color:var(--sub);text-align:center}
.apps li{scroll-margin-top:84px;border-radius:10px;transition:background .3s}.apps li:target{background:var(--soft);box-shadow:0 0 0 8px var(--soft)}
@media (max-width:960px){.works{grid-template-columns:1fr}.skills{grid-template-columns:repeat(2,1fr)}.mcp-grid{grid-template-columns:1fr}.g4{grid-template-columns:repeat(2,1fr)}.slides{grid-template-columns:repeat(2,1fr)}}
@media (max-width:640px){.nav-links{display:none}.nav-gh{margin-left:auto}.hero{padding:44px 0 28px}.hero h1{font-size:44px}.lead{font-size:17px}.strip{grid-template-columns:repeat(2,1fr)}.strip b{font-size:28px}
section{padding:56px 0}h2{font-size:28px}.sub{font-size:16px}.g2,.g3,.g4,.tools{grid-template-columns:1fr}.sheets{grid-template-columns:repeat(2,1fr)}.big{font-size:36px}.copy-label{display:none}.tiles{grid-template-columns:repeat(2,1fr)}.works-apps,.works-flow{padding:16px}.tile-name{font-size:16.5px}.tile-top{flex-direction:column;align-items:flex-start;gap:0}.copy{padding-left:14px}.copy code{font-size:13.5px}.showcase img{margin-top:32px;border-radius:12px}.btn{padding:11px 16px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}`;

/** 복사 단추. 클립보드를 못 쓰면 주소를 골라 두어 직접 복사하게 한다. */
const SCRIPT = "document.querySelectorAll('[data-copy]').forEach(function(b){b.addEventListener('click',function(){"
  + "var t=b.getAttribute('data-copy'),d=function(m){b.textContent=m;setTimeout(function(){b.textContent='복사'},1600)};"
  + "if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(function(){d('복사됨')},function(){d('직접 복사해 주세요')})}"
  + "else{var r=document.createRange();r.selectNodeContents(document.getElementById(b.getAttribute('data-target')));var s=getSelection();s.removeAllRanges();s.addRange(r);d('골라 두었습니다')}})})";

/** 첫 화면 HTML. tools 는 teachwright-mcp 의 TOOLS 에서 name·title 만 쓴다. */
export function renderPage({ stats, templates, tools, version }) {
  const description = `교육과정 MCP와 교사용 스킬 ${SKILLS.length}개를 여러 AI 에이전트에서 똑같이 쓰게 하는 오픈소스 도구 모음. 2022 개정 성취기준 ${num(stats.standards)}개.`;
  return `<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Teachwright · 교사를 위한 교육과정 AI 도구</title>
<meta name="description" content="${escapeHtml(description)}">
<link rel="canonical" href="${SITE_ORIGIN}/">
<link rel="icon" href="img/logo.svg" type="image/svg+xml">
<meta name="theme-color" content="#f6f8fd" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b1126" media="(prefers-color-scheme: dark)">
<meta property="og:title" content="Teachwright">
<meta property="og:description" content="${escapeHtml(description)}">
<meta property="og:url" content="${SITE_ORIGIN}/">
<meta property="og:image" content="${SITE_ORIGIN}/img/showcase-light.webp">
<style>${CSS}</style>
</head>
<body>
<nav class="top" aria-label="주 메뉴"><div class="wrap"><a class="brand" href="#top"><img src="img/logo.svg" width="28" height="28" alt="">Teachwright</a>
<div class="nav-links"><a href="#skills">스킬</a><a href="#mcp">MCP</a><a href="#data">데이터</a><a href="#gallery">갤러리</a><a href="${QUICK_START_URL}">문서</a></div>
<a class="nav-gh" href="${REPO_URL}">${GITHUB_ICON}GitHub</a></div></nav>
<main id="top">
${hero(stats, templates, tools.length)}
${skillsSection()}
${mcpSection(tools)}
${dataSection(stats)}
${howSection()}
${gallerySection(templates)}
${finale()}
</main>
<footer><div class="wrap">
<div><p><b>Teachwright</b> ${escapeHtml(version)} · 코드 MIT · 교육과정 데이터 CC BY 4.0 (greatsong/k-curriculum-2022)</p>
<p>성취수준은 한국교육과정평가원 자료로 이용 조건이 따로 있습니다. 이 사이트는 쿠키·추적 코드·외부 글꼴을 쓰지 않습니다.</p>
<p>${escapeHtml(TRADEMARK_NOTE)}</p></div>
<div class="foot-links"><a href="${REPO_URL}">GitHub</a><a href="${INSTALL_URL}">설치 안내</a><a href="${GALLERY_URL}">양식 갤러리</a><a href="https://mcp.teachwright.dev/">MCP 서버</a></div>
</div></footer>
<script>${SCRIPT}</script>
</body>
</html>
`;
}

/** 없는 주소에 보여 줄 짧은 안내 페이지. */
export function renderNotFound() {
  return `<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>없는 페이지 · Teachwright</title>
<link rel="icon" href="/img/logo.svg" type="image/svg+xml">
<style>:root{color-scheme:light dark}body{margin:0;min-height:100vh;display:grid;place-items:center;font:16px/1.6 Pretendard,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",system-ui,sans-serif;background:#f6f8fd;color:#14204a;text-align:center;padding:24px}
@media (prefers-color-scheme:dark){body{background:#0b1126;color:#f1f4ff}a{color:#82a2ff}}a{color:#2f5bd3;font-weight:700}</style></head>
<body><div><img src="/img/logo.svg" width="64" height="64" alt=""><h1>없는 페이지입니다</h1><p><a href="/">Teachwright 첫 화면으로</a></p></div></body></html>
`;
}
