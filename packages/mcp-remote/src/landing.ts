/**
 * 브라우저로 mcp.teachwright.dev 첫 화면(/)을 열었을 때 보여 주는 소개 페이지.
 * - 숫자는 Worker 에 묶은 데이터(src/data.ts)에서 시작할 때 한 번 센다. 손으로 적은 숫자는 없다.
 * - 외부 스크립트·글꼴·그림·추적 코드는 쓰지 않는다. 글꼴은 기기에 있는 것을 쓰고, 그림은 이 파일 안의 SVG 다.
 * - JSON 상태 응답(/health, Accept 가 HTML 이 아닌 /)과 /mcp 는 handler.ts 가 그대로 처리한다.
 */
import type { PackData } from '@teachwright/curriculum/core';

/** 원격 MCP 주소 (복사 단추와 앱별 안내에 쓴다). */
export const REMOTE_MCP_URL = 'https://mcp.teachwright.dev/mcp';
const REPO_URL = 'https://github.com/teachwright/teachwright';
const GALLERY_URL = `${REPO_URL}/blob/main/docs/gallery/README.md`;
const INSTALL_URL = `${REPO_URL}/blob/main/docs/guide/install.md`;
const QUICK_START_URL = `${REPO_URL}/blob/main/docs/guide/quick-start.md`;

type Level = 'elementary' | 'middle' | 'high';
const LEVELS: ReadonlyArray<{ key: Level; label: string }> = [
  { key: 'elementary', label: '초등학교' },
  { key: 'middle', label: '중학교' },
  { key: 'high', label: '고등학교' },
];

export interface LevelStats { subjects: number; standards: number; withLevels: number }
export interface LandingStats {
  levels: Record<Level, LevelStats>;
  standards: number;
  subjects: number;
  coreIdeas: number;
  withLevels: number;
  levelStatements: number;
  teachingAssessmentSubjects: number;
  graphLinks: number;
  graphSubjectGroups: number;
}

/** 소개 페이지에 싣는 도구 정보 (teachwright-mcp 의 ToolDefinition 에서 필요한 것만). */
export interface LandingTool { name: string; title: string }

/** 도구마다 교사가 할 만한 질문 예시. 새 도구가 생기면 여기에도 더한다 (시험이 빠진 것을 잡는다). */
export const TOOL_EXAMPLES: Readonly<Record<string, string>> = {
  search_curriculum: '중학교 과학 광합성 성취기준 찾아 줘',
  get_standard: '[9과12-03] 원문과 해설 보여 줘',
  list_subjects: '고등학교 사회 교과 과목 목록 알려 줘',
  get_subject: '중학교 수학 성취기준을 영역별로 정리해 줘',
  get_core_ideas: '초등 사회 핵심 아이디어가 뭐야?',
  get_unit_context: "중학교 과학 '식물과 에너지' 단원 설계 자료 모아 줘",
  get_course_plan_context: '공통수학1 진도·평가 계획에 쓸 자료 정리해 줘',
  check_alignment: '이 지도안이 [9과12-01]과 맞는지 봐 줘',
  get_achievement_levels: '[9과04-03]의 성취수준을 수준별로 보여 줘',
  check_document: '이 평가계획서에 틀린 성취기준 코드 있어?',
  find_level_evidence: '이 관찰 기록이 어느 수준 문장과 가까워?',
  find_prerequisites: '[9과04-03]을 배우기 전에 무엇을 배웠어?',
};

type Item = Record<string, unknown>;

/** { items: [...] } 꼴 파일에서 항목 배열을 꺼낸다. 모양이 다르면 빈 배열. */
function itemsOf(file: unknown): Item[] {
  const items = (file as { items?: unknown } | null | undefined)?.items;
  return Array.isArray(items) ? items.filter((item): item is Item => typeof item === 'object' && item !== null) : [];
}

const listOf = (value: unknown): unknown[] => (Array.isArray(value) ? value : []);

/** 묶은 데이터에서 소개 페이지 숫자를 센다. graphData 는 graph/prerequisites.json 의 값. */
export function landingStats(pack: PackData, graphData: unknown): LandingStats {
  const standards = itemsOf(pack.files['standards.json']);
  const subjects = itemsOf(pack.files['subjects.json']);
  const leveled = new Set(itemsOf(pack.achievementLevels)
    .filter((item) => item.type === 'standardLevels')
    .map((item) => String(item.standardCode)));
  const subjectIds = new Set(subjects.map((subject) => String(subject.id)));
  const taSubjects = new Set<string>();
  for (const entry of itemsOf(pack.teachingAssessment)) {
    for (const id of listOf(entry.subjectIds)) if (subjectIds.has(String(id))) taSubjects.add(String(id));
  }
  const counts = (pack.achievementLevels as { counts?: { statements?: unknown } } | undefined)?.counts;
  const graph = (graphData ?? {}) as { edges?: unknown; crossSubjectEdges?: unknown; subjectGroups?: unknown };
  const levels = {} as Record<Level, LevelStats>;
  for (const { key } of LEVELS) {
    const inLevel = standards.filter((standard) => standard.schoolLevel === key);
    levels[key] = {
      subjects: subjects.filter((subject) => subject.schoolLevel === key).length,
      standards: inLevel.length,
      withLevels: inLevel.filter((standard) => leveled.has(String(standard.code))).length,
    };
  }
  return {
    levels,
    standards: standards.length,
    subjects: subjects.length,
    coreIdeas: itemsOf(pack.files['core-ideas.json']).length,
    withLevels: standards.filter((standard) => leveled.has(String(standard.code))).length,
    levelStatements: typeof counts?.statements === 'number' ? counts.statements : 0,
    teachingAssessmentSubjects: taSubjects.size,
    graphLinks: listOf(graph.edges).length + listOf(graph.crossSubjectEdges).length,
    graphSubjectGroups: listOf(graph.subjectGroups).length,
  };
}

const escapeHtml = (text: string): string => text
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
const num = (value: number): string => value.toLocaleString('en-US');

/** 비율(%)을 소수 첫째 자리로 반올림한다. 다 차지 않았으면 반올림해도 99.9% 를 넘기지 않는다. */
export function percent(part: number, whole: number): string {
  if (whole <= 0) return '0%';
  if (part >= whole) return '100%';
  return `${Math.min(99.9, Math.round((part / whole) * 1000) / 10).toFixed(1)}%`;
}

const LOGO = '<svg class="logo" viewBox="0 0 120 120" aria-hidden="true"><defs><linearGradient id="lm" x1="0" y1="0" x2="1" y2="1">'
  + '<stop offset="0" stop-color="#1f3a8a"/><stop offset="1" stop-color="#5a2d82"/></linearGradient><linearGradient id="la" x1="0" y1="0" x2="1" y2="0">'
  + '<stop offset="0" stop-color="#f4a261"/><stop offset="1" stop-color="#e76f51"/></linearGradient></defs>'
  + '<rect width="120" height="120" rx="28" fill="url(#lm)"/><path d="M24 44c12-6 24-6 36 2v46c-12-8-24-8-36-2z" fill="#fff" fill-opacity=".95"/>'
  + '<path d="M96 44c-12-6-24-6-36 2v46c12-8 24-8 36-2z" fill="#dfe6ff"/>'
  + '<rect x="70" y="18" width="12" height="48" rx="3" transform="rotate(35 76 42)" fill="url(#la)"/></svg>';

/** 앱별 연결 방법. 상태는 설치 안내와 실제 시험(2026-12-10 ChatGPT, 2026-12-12 Gemini 웹)에 맞춘다. */
const APPS: ReadonlyArray<{ app: string; how: string; status: string; ok: boolean }> = [
  { app: 'ChatGPT (웹·앱)', how: '사이드바 <b>플러그인 → 추가 → 사용자 지정 MCP 서버 추가</b>에 주소를 넣고 인증은 <b>없음</b>으로 둡니다.', status: '확인됨 · 2026-12-10', ok: true },
  { app: 'Gemini 웹', how: '<b>맞춤설정 → 커넥터 → + 맞춤</b>에 주소를 넣습니다. 요청할 때 입력칸에 <code>@</code>를 쳐서 <b>Teachwright 교육과정</b>을 불러야 도구를 씁니다.', status: '확인됨 · 2026-12-12', ok: true },
  { app: 'Claude (웹·데스크톱·앱)', how: '설정의 커넥터에서 사용자 지정 커넥터로 주소를 더합니다.', status: '확인 필요', ok: false },
  { app: 'Claude Code', how: 'Teachwright 플러그인을 설치하면 함께 연결됩니다. <code>/mcp</code>로 확인합니다.', status: '플러그인 길은 확인 필요', ok: false },
  { app: 'Codex', how: 'Teachwright 플러그인을 설치하면 함께 연결됩니다.', status: '플러그인 길은 확인 필요', ok: false },
];

function levelCards(stats: LandingStats): string {
  return LEVELS.map(({ key, label }) => {
    const level = stats.levels[key];
    const width = level.standards > 0 ? Math.min(100, (level.withLevels / level.standards) * 100) : 0;
    return `<div class="card ${key}"><div class="lv"><i></i>${label}</div><div class="big">${num(level.standards)}</div>`
      + `<div class="muted">성취기준 · ${num(level.subjects)}과목</div>`
      + `<div class="meter"><span>성취수준 연결</span><b>${percent(level.withLevels, level.standards)}</b></div>`
      + `<div class="bar"><i style="width:${width.toFixed(1)}%"></i></div></div>`;
  }).join('');
}

function shareBar(stats: LandingStats): string {
  return LEVELS.map(({ key, label }) => {
    const share = stats.standards > 0 ? (stats.levels[key].standards / stats.standards) * 100 : 0;
    return `<i class="${key}" style="width:${share.toFixed(2)}%" title="${label} ${num(stats.levels[key].standards)}"></i>`;
  }).join('');
}

function toolRows(tools: readonly LandingTool[]): string {
  return tools.map((tool) => `<li><div><b>${escapeHtml(tool.title)}</b><code>${escapeHtml(tool.name)}</code></div>`
    + `<q>${escapeHtml(TOOL_EXAMPLES[tool.name] ?? '')}</q></li>`).join('');
}

const CSS = `:root{color-scheme:light dark;--bg:#f6f8fd;--card:#fff;--line:#dde3f1;--text:#14204a;--sub:#5b6489;--blue:#2f5bd3;--purple:#6b3fa0;--orange:#e07a2f;--track:#e6ebf7;--soft:#eef2ff;--code:#eef1f8;--ok:#237a45;--okbg:#e3f4ea}
@media (prefers-color-scheme:dark){:root{--bg:#0b1126;--card:#141d3d;--line:#28335f;--text:#f1f4ff;--sub:#a9b3da;--blue:#82a2ff;--purple:#bb94f2;--orange:#f4a261;--track:#243058;--soft:#18224a;--code:#1d2852;--ok:#7fd8a0;--okbg:#173a2a}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 Pretendard,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",system-ui,sans-serif;word-break:keep-all;overflow-wrap:anywhere}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}code{font:.86em ui-monospace,SFMono-Regular,Consolas,monospace;background:var(--code);padding:.1em .4em;border-radius:6px}
.wrap{max-width:1040px;margin:0 auto;padding:0 20px}header.wrap{padding:72px 20px 36px;text-align:center}.logo{width:76px;height:76px}
h1{font-size:44px;line-height:1.15;margin:18px 0 10px;letter-spacing:-.02em}.lead{font-size:19px;color:var(--sub);max-width:640px;margin:0 auto}
.links{margin:20px 0 0;display:flex;gap:8px 18px;justify-content:center;flex-wrap:wrap;font-weight:600}
.copy{display:flex;align-items:center;gap:8px;max-width:560px;margin:32px auto 0;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:8px 8px 8px 18px;box-shadow:0 8px 30px rgba(20,32,74,.08)}
.copy code{background:none;padding:0;font-size:16px;flex:1;text-align:left;overflow:auto;white-space:nowrap}
button{font:inherit;font-weight:700;border:0;border-radius:11px;padding:10px 18px;background:linear-gradient(135deg,#1f3a8a,#5a2d82);color:#fff;cursor:pointer;white-space:nowrap}button:focus-visible{outline:3px solid var(--orange);outline-offset:2px}
.hint{color:var(--sub);font-size:14px;margin-top:10px}section{padding:44px 0}h2{font-size:28px;margin:0 0 6px;letter-spacing:-.01em}.sec-sub{color:var(--sub);margin:0 0 24px}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px}.grid{display:grid;gap:14px}.g3{grid-template-columns:repeat(3,1fr)}.g2{grid-template-columns:repeat(2,1fr)}
.apps{list-style:none;margin:0;padding:0;display:grid;gap:12px}.apps li{display:grid;grid-template-columns:190px 1fr auto;gap:16px;align-items:center}
.apps .name{font-weight:700}.pill{font-size:13px;font-weight:700;padding:4px 10px;border-radius:999px;white-space:nowrap;background:var(--track);color:var(--sub)}.pill.ok{background:var(--okbg);color:var(--ok)}
.elementary{--c:var(--blue)}.middle{--c:var(--purple)}.high{--c:var(--orange)}.share{display:flex;gap:3px;height:14px;margin:10px 0 18px}.share i{border-radius:7px;background:var(--c)}
.lv{font-weight:700;display:flex;align-items:center;gap:8px}.lv i{width:11px;height:11px;border-radius:50%;background:var(--c)}.big{font-size:42px;font-weight:800;line-height:1.1;margin:10px 0 2px;letter-spacing:-.02em}
.muted{color:var(--sub);font-size:14px}.meter{display:flex;justify-content:space-between;margin-top:16px;font-size:14px;color:var(--sub)}.meter b{color:var(--text)}
.bar{height:9px;border-radius:5px;background:var(--track);margin-top:6px;overflow:hidden}.bar i{display:block;height:100%;background:var(--c);border-radius:5px}
.stat{background:var(--soft);border-color:transparent}.stat .big{font-size:30px}.tools{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
.tools li{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px 18px}.tools div{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px}.tools code{font-size:12.5px;color:var(--sub)}
.tools q{display:block;color:var(--sub);margin-top:6px;font-size:15px}
.flow{display:grid;gap:14px}.node{text-align:center;padding:18px}.node b{display:block;font-size:17px}.node span{color:var(--sub);font-size:14px}.down{text-align:center;color:var(--sub);font-size:14px;line-height:1}
.teacher{max-width:220px;margin:0 auto;background:var(--text);border-color:transparent;border-radius:999px;padding:12px}.teacher b{color:var(--bg)}
.accent-p{border-top:4px solid var(--purple)}.accent-o{border-top:4px solid var(--orange)}.accent-b{border-top:4px solid var(--blue)}
.cta{display:flex;gap:12px;flex-wrap:wrap}.cta a{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 18px;font-weight:700;flex:1 1 220px}.cta a span{display:block;color:var(--sub);font-weight:400;font-size:14px}
footer.wrap{color:var(--sub);font-size:13px;padding:28px 20px 56px;border-top:1px solid var(--line);margin-top:24px}footer p{margin:6px 0}
@media (max-width:760px){header.wrap{padding:48px 20px 28px}h1{font-size:32px}.lead{font-size:17px}.g3,.g2,.tools{grid-template-columns:1fr}.apps li{grid-template-columns:1fr;gap:6px}.apps .pill{justify-self:start}section{padding:30px 0}h2{font-size:24px}.big{font-size:36px}.copy{padding-left:14px}.copy code{font-size:14px}}`;

/** 복사 단추. 클립보드를 못 쓰면 주소를 골라 두어 직접 복사하게 한다. */
const SCRIPT = "document.querySelectorAll('[data-copy]').forEach(function(b){b.addEventListener('click',function(){"
  + "var t=b.getAttribute('data-copy'),d=function(m){b.textContent=m;setTimeout(function(){b.textContent='복사'},1600)};"
  + "if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(function(){d('복사됨')},function(){d('직접 복사해 주세요')})}"
  + "else{var r=document.createRange();r.selectNodeContents(document.getElementById('mcp-url'));var s=getSelection();s.removeAllRanges();s.addRange(r);d('골라 두었습니다')}})})";

/** 소개 페이지 HTML 을 만든다. 같은 입력에는 같은 결과. */
export function renderLanding(stats: LandingStats, tools: readonly LandingTool[], version: string): string {
  const appRows = APPS.map((item) => `<li class="card"><span class="name">${item.app}</span><span>${item.how}</span>`
    + `<span class="pill${item.ok ? ' ok' : ''}">${item.status}</span></li>`).join('');
  return `<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Teachwright 교육과정 MCP</title>
<meta name="description" content="2022 개정 교육과정 성취기준·성취수준을 AI 앱에 출처와 함께 내주는 원격 MCP 서버. 주소: ${REMOTE_MCP_URL}">
<style>${CSS}</style>
</head>
<body>
<header class="wrap">
${LOGO}
<h1>Teachwright 교육과정 MCP</h1>
<p class="lead">AI 앱이 성취기준을 지어내지 않도록, 2022 개정 교육과정 원문과 성취수준을 출처와 함께 내주는 원격 MCP 서버입니다.</p>
<div class="copy"><code id="mcp-url">${REMOTE_MCP_URL}</code><button type="button" data-copy="${REMOTE_MCP_URL}" aria-label="MCP 주소 복사">복사</button></div>
<p class="hint">인증 없이 씁니다 · 읽기 전용 · 모든 답에 고시 출처</p>
<nav class="links" aria-label="바로 가기"><a href="#connect">연결하기</a><a href="#data">담긴 데이터</a><a href="#tools">도구</a><a href="${REPO_URL}">GitHub 저장소</a><a href="${GALLERY_URL}">양식 갤러리</a></nav>
</header>
<main class="wrap">
<section id="connect">
<h2>연결하기</h2>
<p class="sec-sub">앱의 커넥터(사용자 지정 MCP) 설정에 위 주소를 넣습니다. 메뉴 이름은 앱 판과 요금제에 따라 다를 수 있습니다.</p>
<ul class="apps">${appRows}</ul>
<p class="hint">단계별 그림과 로컬 서버 연결은 <a href="${INSTALL_URL}">설치와 업데이트</a>에 있습니다. 처음이면 <a href="${QUICK_START_URL}">5분 설치 안내</a>부터 보세요.</p>
</section>
<section id="data">
<h2>담긴 데이터</h2>
<p class="sec-sub">2022 개정 교육과정 · 이 서버에 실린 데이터에서 센 숫자입니다.</p>
<div class="card"><b>성취기준 ${num(stats.standards)}개 · 과목 ${num(stats.subjects)}개</b><div class="share" role="img" aria-label="학교급별 성취기준 비율">${shareBar(stats)}</div>
<div class="grid g3">${levelCards(stats)}</div></div>
<div class="grid g2" style="margin-top:14px">
<div class="card stat"><div class="muted">성취수준 연결</div><div class="big">${percent(stats.withLevels, stats.standards)}</div><div class="muted">성취기준 ${num(stats.withLevels)}개 · 수준별 문장 ${num(stats.levelStatements)}개</div></div>
<div class="card stat"><div class="muted">핵심 아이디어</div><div class="big">${num(stats.coreIdeas)}</div><div class="muted">교육과정 내용 체계표 문장</div></div>
<div class="card stat"><div class="muted">교수·학습 및 평가</div><div class="big">${num(stats.teachingAssessmentSubjects)}과목</div><div class="muted">고려 사항·교수·학습·평가 방법 (고시 원문)</div></div>
<div class="card stat"><div class="muted">선수·후속 성취기준 연결</div><div class="big">${num(stats.graphLinks)}</div><div class="muted">${num(stats.graphSubjectGroups)}개 교과 · 규칙으로 만든 참고용</div></div>
</div>
</section>
<section id="tools">
<h2>도구 ${tools.length}개</h2>
<p class="sec-sub">AI 앱이 알아서 고릅니다. 이렇게 물어보세요.</p>
<ul class="tools">${toolRows(tools)}</ul>
</section>
<section id="how">
<h2>어떻게 이어지나</h2>
<p class="sec-sub">교사의 요청부터 한글·PowerPoint 파일까지.</p>
<div class="flow">
<div class="card node teacher"><b>교사</b></div>
<div class="down">↓ 요청 · ↑ 결과 파일</div>
<div class="card node accent-b"><b>AI 앱</b><span>Claude · ChatGPT · Gemini · Codex · Antigravity</span></div>
<div class="down">↓ 도구 호출 · 스킬 실행</div>
<div class="grid g2">
<div class="card node accent-p"><b>교육과정 MCP</b><span>원격 mcp.teachwright.dev (Cloudflare Worker) · 로컬 node (stdio)</span></div>
<div class="card node accent-o"><b>스킬 10개</b><span>지도안 · 학습지 · 수업 PPT · 평가 · 학생부 초안</span></div>
<div class="card node accent-p"><b>교육과정 데이터</b><span>성취기준 · 성취수준 · 핵심 아이디어 · 교수·학습</span></div>
<div class="card node accent-o"><b>결과 파일</b><span>한글 hwpx · PowerPoint pptx · HTML 발표 자료</span></div>
</div>
</div>
</section>
<section id="more">
<h2>더 알아보기</h2>
<div class="cta"><a href="${REPO_URL}">GitHub 저장소<span>스킬 10개, 슬라이드 엔진, 이 서버의 코드</span></a><a href="${GALLERY_URL}">양식 갤러리<span>슬라이드 디자인과 학습지 틀을 그림으로</span></a><a href="${INSTALL_URL}">설치와 업데이트<span>앱별 자세한 연결 방법</span></a></div>
</section>
</main>
<footer class="wrap">
<p>teachwright-mcp ${escapeHtml(version)} · 코드 MIT · 교육과정 데이터 Teachwright Curriculum Atlas (교육부 고시 원문 기반), CC BY 4.0 · 성취수준은 한국교육과정평가원 자료로 이용 조건이 따로 있습니다.</p>
<p>상태 확인(JSON): <a href="/health">/health</a> · 이 페이지는 쿠키·추적 코드·외부 파일을 쓰지 않습니다.</p>
</footer>
<script>${SCRIPT}</script>
</body>
</html>
`;
}

/** 소개 페이지 응답에 붙이는 보안 머리글. 외부에서 아무것도 불러오지 않으므로 출처를 모두 막는다. */
export const LANDING_HEADERS: Readonly<Record<string, string>> = {
  'Content-Type': 'text/html; charset=utf-8',
  'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'no-referrer',
  'Cache-Control': 'public, max-age=300',
  Vary: 'Accept',
};

/**
 * 첫 화면(/)을 HTML 로 줄지 정한다. 브라우저는 Accept 에 text/html 을 넣는다.
 * Accept 가 없거나 *\/* 만 있거나(curl 등) application/json 을 text/html 보다 먼저 적으면 기존 JSON 상태 응답을 준다.
 */
export function wantsHtml(request: Request): boolean {
  const accept = (request.headers.get('accept') ?? '').toLowerCase();
  const htmlAt = accept.indexOf('text/html');
  if (htmlAt === -1) return false;
  const jsonAt = accept.indexOf('application/json');
  return jsonAt === -1 || htmlAt < jsonAt;
}
