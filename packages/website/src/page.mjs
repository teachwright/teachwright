/**
 * 공식 사이트(teachwright.dev) 첫 화면 HTML 을 만든다. 같은 입력에는 같은 결과.
 * 외부 스크립트·글꼴·추적 코드는 쓰지 않는다. 그림은 같은 사이트의 img/ 아래 파일과 이 파일 안의 SVG 뿐이다.
 */
import {
  AUDIENCE, EXAM_SAMPLE, GALLERY_SHEETS, GALLERY_SLIDES, GALLERY_URL, RECORD_SAMPLE, RELEASES_URL, REMOTE_MCP_URL, REPO_URL, SKILLS, TOOL_EXAMPLES,
} from './content.mjs';
import { callWordsHtml } from './call-view.mjs';
import { termsSection } from './en/notes.mjs';
import { APPS_CSS, connectList, worksWith } from './apps-view.mjs';
import { RELEASE_TAG } from './install-guide.mjs';
import { ARROW, GITHUB_ICON, INSTALL_PATH, escapeHtml, langLink, pageBottom, pageTop } from './layout.mjs';
import { CALL_CSS, callSkillsSection } from './skill-call.mjs';
import { percent } from './stats.mjs';

const LEVEL_LABELS = [['elementary', '초등학교'], ['middle', '중학교'], ['high', '고등학교']];

const num = (value) => value.toLocaleString('en-US');


function copyBox(id) {
  return `<div class="copy"><span class="copy-label">MCP 주소</span><code id="${id}">${REMOTE_MCP_URL}</code>`
    + `<button type="button" data-copy="${REMOTE_MCP_URL}" data-target="${id}" aria-label="MCP 주소 복사">복사</button></div>`;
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
<p class="eyebrow"><span class="dot"></span>오픈소스 · MIT · ${RELEASE_TAG}</p>
<img class="hero-logo" src="img/logo.svg" width="72" height="72" alt="">
<h1>Teachwright</h1>
<p class="audience">${AUDIENCE}</p>
<p class="lead">교육과정 MCP와 교사용 스킬을 Claude, ChatGPT, Gemini, Codex 같은 여러 AI 에이전트에서 똑같이 쓰게 하는 오픈소스 도구 모음</p>
<div class="cta-row"><a class="btn primary" href="${INSTALL_PATH}">내 앱에 설치하기 ${ARROW}</a><a class="btn ghost" href="${REPO_URL}">${GITHUB_ICON}GitHub</a></div>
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
<p class="sub">한글(hwpx) 파일로 만듭니다. 수업 PPT는 .pptx·HTML로, 세특·창체·행특은 대화 글로 냅니다. 성취기준은 교육과정 원문에서 가져와 확인합니다.</p>
<ul class="skills">${cards}</ul>
</section>`;
}

function examSection() {
  const pages = EXAM_SAMPLE.images.map((image) => `<img src="img/${image.src}" width="1100" height="1440" loading="lazy" alt="${escapeHtml(image.alt)}">`).join('');
  const facts = EXAM_SAMPLE.facts.map((fact) => `<li><b class="exam-fact">${escapeHtml(fact.title)}</b><span>${escapeHtml(fact.desc)}</span></li>`).join('');
  return `<section id="exam" class="wrap">
<p class="kicker">Exam</p>
<h2>시험지 예시</h2>
<p class="sub">${EXAM_SAMPLE.lead}</p>
<figure class="exam"><div class="exam-pages">${pages}</div><figcaption>${EXAM_SAMPLE.caption}</figcaption></figure>
<ul class="exam-facts">${facts}</ul>
<p class="muted">${EXAM_SAMPLE.where}</p>
</section>`;
}

function recordSection() {
  const facts = RECORD_SAMPLE.facts.map((fact) => `<li><b class="exam-fact">${escapeHtml(fact.title)}</b><span>${escapeHtml(fact.desc)}</span></li>`).join('');
  const rows = RECORD_SAMPLE.changes.map((cells) => `<tr>${cells.map((cell) => `<td>${escapeHtml(cell)}</td>`).join('')}</tr>`).join('');
  return `<section id="record" class="wrap">
<p class="kicker">School record</p>
<h2>생기부 예시</h2>
<p class="sub">${RECORD_SAMPLE.lead}</p>
<ul class="exam-facts">${facts}</ul>
<div class="record-pair"><div class="card"><h3>고치기 전</h3><p>${escapeHtml(RECORD_SAMPLE.before)}</p></div><div class="card record-after"><h3>고친 뒤</h3><p>${escapeHtml(RECORD_SAMPLE.after)}</p></div></div>
<div class="card record-changes"><h3>바꾼 곳</h3><table><thead><tr><th scope="col">초안</th><th scope="col">고친 글</th><th scope="col">까닭</th></tr></thead><tbody>${rows}</tbody></table></div>
<p class="muted">${RECORD_SAMPLE.caption}</p>
<p class="muted">${RECORD_SAMPLE.note}</p>
</section>`;
}

const RECORD_CSS = `#record{padding-top:0}#record .exam-facts{margin-top:0;margin-bottom:28px}#record .exam-facts li:last-child{grid-column:auto}.record-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.record-pair p{margin:0;font-size:15px}.record-after{border-top:4px solid var(--blue)}
.record-changes{margin:16px 0}.record-changes table{width:100%;border-collapse:collapse;font-size:14.5px}.record-changes :is(th,td){text-align:left;vertical-align:top;padding:9px 10px 9px 0;border-top:1px solid var(--line);width:33%}.record-changes thead th{border-top:0;color:var(--sub);font-size:13px}
@media (max-width:640px){.record-pair{grid-template-columns:minmax(0,1fr)}.record-changes table{font-size:13.5px}}`;

function mcpSection(tools) {
  const toolItems = tools.map((tool) => `<li><div><b>${escapeHtml(tool.title)}</b><code>${escapeHtml(tool.name)}</code></div>`
    + `<q>${escapeHtml(TOOL_EXAMPLES[tool.name] ?? '')}</q></li>`).join('');
  return `<section id="mcp" class="band"><div class="wrap">
<p class="kicker">Curriculum MCP</p>
<h2>AI가 성취기준을 지어내지 않게</h2>
<p class="sub">2022 개정 교육과정 원문과 성취수준을 출처와 함께 내주는 MCP 서버입니다. 인증 없이 쓰는 읽기 전용 원격 서버가 있고, 내 컴퓨터에서 돌리는 로컬 서버도 있습니다.</p>
<div class="mcp-grid">
<div class="card connect"><h3>연결하기</h3><p class="muted">앱의 커넥터(사용자 지정 MCP) 설정에 이 주소를 넣습니다.</p>${copyBox('mcp-url')}
${connectList()}
<p class="muted small">메뉴 이름은 앱 판과 요금제에 따라 다를 수 있습니다. 로컬 서버와 단계별 안내는 <a href="${INSTALL_PATH}">앱별 설치 안내</a>에 있습니다.</p></div>
<div><h3 class="tools-title">도구 ${tools.length}개 <span class="muted">· 이렇게 물어보세요</span></h3><ul class="tools">${toolItems}</ul></div>
</div>
${callWordsHtml()}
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
<div class="card node accent-o"><b>스킬 ${SKILLS.length}개</b><span>지도안 · 학습지 · 수업 PPT · 평가 · 학생부</span></div>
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
<div class="cta-row"><a class="btn primary" href="${INSTALL_PATH}">앱별 설치 안내 ${ARROW}</a><a class="btn ghost" href="${RELEASES_URL}">릴리스 내려받기</a><a class="btn ghost" href="${REPO_URL}">${GITHUB_ICON}GitHub</a></div>
</div></section>`;
}


/** 첫 화면 HTML. tools 는 teachwright-mcp 의 TOOLS 에서 name·title 만 쓴다. */
export function renderPage({ stats, templates, tools, version, lang = 'ko' }) {
  const description = `${AUDIENCE}. 교육과정 MCP와 교사용 스킬 ${SKILLS.length}개를 여러 AI 에이전트에서 똑같이 쓰게 하는 오픈소스 도구 모음. 2022 개정 성취기준 ${num(stats.standards)}개.`;
  return `${pageTop({ title: 'Teachwright · 교사를 위한 교육과정 AI 도구', description, path: '/', css: `${APPS_CSS}\n${CALL_CSS}\n${RECORD_CSS}`, lang })}
<main id="top">
${hero(stats, templates, tools.length)}${lang === 'en' ? `\n${termsSection()}` : ''}
${skillsSection()}
${callSkillsSection()}
${examSection()}
${recordSection()}
${mcpSection(tools)}
${dataSection(stats)}
${howSection()}
${gallerySection(templates)}
${finale()}
</main>
${pageBottom(version)}`;
}

/** 없는 주소에 보여 줄 짧은 안내 페이지. */
export function renderNotFound(lang = 'ko') {
  return `<!DOCTYPE html>
<html lang="${lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>없는 페이지 · Teachwright</title>
<link rel="icon" href="/img/logo.svg" type="image/svg+xml">
<style>:root{color-scheme:light dark}body{margin:0;min-height:100vh;display:grid;place-items:center;font:16px/1.6 Pretendard,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",system-ui,sans-serif;background:#f6f8fd;color:#14204a;text-align:center;padding:24px}
@media (prefers-color-scheme:dark){body{background:#0b1126;color:#f1f4ff}a{color:#82a2ff}}a{color:#2f5bd3;font-weight:700}</style></head>
<body><div><p>${langLink(lang, '/')}</p><img src="/img/logo.svg" width="64" height="64" alt=""><h1>없는 페이지입니다</h1><p><a href="/">Teachwright 첫 화면으로</a></p></div></body></html>
`;
}
