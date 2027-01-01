/**
 * 사이트 모든 페이지(첫 화면 · 설치 안내)가 함께 쓰는 머리글 · 메뉴 · 바닥글 · 스타일 · 복사 단추 스크립트.
 * 외부 스크립트·글꼴·추적 코드는 쓰지 않는다.
 */
import { GALLERY_URL, REPO_URL, SITE_ORIGIN } from './content.mjs';
import { TRADEMARK_NOTE } from './apps.mjs';

export const escapeHtml = (text) => String(text)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');

export const GITHUB_ICON = '<svg viewBox="0 0 16 16" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>';
export const ARROW = '<span aria-hidden="true">→</span>';

/** 쓰는 언어. 한국어판이 원본이고 영문판은 en/ 의 사전으로 만든다. */
export const LANGS = { ko: { prefix: '', name: '한국어' }, en: { prefix: '/en', name: 'English' } };
/** 같은 페이지의 그 언어판 주소. path 는 한국어판 주소. */
export const langPath = (lang, path) => (lang === 'ko' ? path : `${LANGS[lang].prefix}${path === '/' ? '' : path}`);
/** 다른 언어의 같은 페이지로 가는 링크 (모든 페이지의 메뉴 줄에 둔다). */
export function langLink(lang, path) {
  const other = lang === 'ko' ? 'en' : 'ko';
  return `<a class="nav-lang" href="${langPath(other, path)}" hreflang="${other}" lang="${other}">${LANGS[other].name}</a>`;
}

/** 설치 안내 페이지의 사이트 안 주소 (Workers 정적 파일이 install.html 을 /install 로 준다). */
export const INSTALL_PATH = '/install';

export const BASE_CSS = `:root{color-scheme:light dark;--bg:#f6f8fd;--bg2:#eef2fb;--card:#fff;--line:#dde3f1;--text:#14204a;--sub:#5b6489;--blue:#2f5bd3;--purple:#6b3fa0;--orange:#e07a2f;--track:#e6ebf7;--soft:#eef2ff;--code:#eef1f8;--ok:#237a45;--okbg:#e3f4ea;--glow1:rgba(47,91,211,.22);--glow2:rgba(224,122,47,.16);--nav:rgba(246,248,253,.78)}
@media (prefers-color-scheme:dark){:root{--bg:#0b1126;--bg2:#0f1733;--card:#141d3d;--line:#28335f;--text:#f1f4ff;--sub:#a9b3da;--blue:#82a2ff;--purple:#bb94f2;--orange:#f4a261;--track:#243058;--soft:#18224a;--code:#1d2852;--ok:#7fd8a0;--okbg:#173a2a;--glow1:rgba(130,162,255,.22);--glow2:rgba(244,162,97,.14);--nav:rgba(11,17,38,.78)}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%;scroll-behavior:smooth;scroll-padding-top:72px}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.65 Pretendard,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",system-ui,sans-serif;word-break:keep-all;overflow-wrap:anywhere}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}code{font:.86em ui-monospace,SFMono-Regular,Consolas,monospace;background:var(--code);padding:.1em .4em;border-radius:6px}img{max-width:100%;height:auto}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}
nav.top{position:sticky;top:0;z-index:10;background:var(--nav);backdrop-filter:saturate(1.6) blur(12px);-webkit-backdrop-filter:saturate(1.6) blur(12px);border-bottom:1px solid var(--line)}
nav.top .wrap{display:flex;align-items:center;gap:20px;height:60px}.brand{display:flex;align-items:center;gap:10px;font-weight:800;color:var(--text);font-size:17px}.brand img{width:28px;height:28px}.brand:hover{text-decoration:none}
.nav-links{display:flex;gap:22px;margin-left:auto;font-weight:600;font-size:15px}.nav-links a{color:var(--sub)}.nav-links a:hover{color:var(--text);text-decoration:none}
.nav-gh{display:inline-flex;align-items:center;gap:6px;font-weight:700;font-size:14px;color:var(--text);border:1px solid var(--line);border-radius:10px;padding:6px 12px;background:var(--card)}.nav-gh:hover{text-decoration:none;border-color:var(--sub)}
.nav-lang{font-weight:700;font-size:14px;color:var(--text);white-space:nowrap}.gloss{color:var(--sub);font-weight:400}
html[lang=en] body{overflow-wrap:break-word}html[lang=en] code{overflow-wrap:anywhere}html[lang=en] .calls kbd{white-space:normal}q .gloss{display:block}.ask .gloss{flex-basis:100%;font-size:13.5px}.terms{margin:0 0 72px;display:grid;gap:12px}.terms dt{font-weight:800}.terms dd{margin:2px 0 0;color:var(--sub);font-size:15px}.en-note{max-width:760px;margin:0 0 14px;padding:12px 16px;border-left:4px solid var(--blue);background:var(--card);border-radius:12px;font-size:15px}
.audience{font-size:24px;font-weight:800;letter-spacing:-.02em;line-height:1.35;margin:0 0 12px;color:var(--text)}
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
.calls{margin-top:20px}.calls table{width:100%;border-collapse:collapse;margin-top:12px}.calls th,.calls td{text-align:left;padding:9px 10px;border-top:1px solid var(--line);vertical-align:top;overflow-wrap:anywhere}.calls thead th{border-top:0;color:var(--sub);font-size:14px}.calls kbd{font:inherit;font-weight:700;white-space:nowrap}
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
#exam{padding-top:76px;padding-bottom:76px}.exam-facts li:last-child{grid-column:1/-1}.exam-pages{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}.exam img:hover{transform:none}.exam-facts{list-style:none;margin:28px 0 18px;padding:0;display:grid;grid-template-columns:repeat(2,1fr);gap:18px 32px}.exam-fact{display:block;font-size:17px}.exam-facts span{color:var(--sub);font-size:15px}
.finale{text-align:center;padding:96px 0;background:radial-gradient(600px 260px at 50% 0,var(--glow1),transparent 70%)}.finale .sub{margin:0 auto}
footer{border-top:1px solid var(--line);padding:32px 0 48px;color:var(--sub);font-size:13px}footer .wrap{display:flex;gap:16px 32px;flex-wrap:wrap;justify-content:space-between}footer p{margin:4px 0}.foot-links{display:flex;gap:18px;flex-wrap:wrap}
@media (max-width:960px){.skills{grid-template-columns:repeat(2,1fr)}.mcp-grid{grid-template-columns:minmax(0,1fr)}.g4{grid-template-columns:repeat(2,1fr)}.slides{grid-template-columns:repeat(2,1fr)}}
@media (max-width:640px){.nav-links{display:none}.nav-lang{margin-left:auto}html[lang=en] .calls thead{display:none}html[lang=en] .calls :is(tr,th,td){display:block}html[lang=en] .calls tr{border-top:1px solid var(--line);padding:10px 0}html[lang=en] .calls :is(th,td){border:0;padding:2px 0}nav.top .wrap{gap:14px}.audience{font-size:19px}.hero{padding:44px 0 28px}.hero h1{font-size:44px}.lead{font-size:17px}.strip{grid-template-columns:repeat(2,1fr)}.strip b{font-size:28px}
section{padding:56px 0}h2{font-size:28px}.sub{font-size:16px}.g2,.g3,.g4,.tools{grid-template-columns:minmax(0,1fr)}.apps code{overflow-wrap:anywhere}.sheets{grid-template-columns:repeat(2,1fr)}.exam-pages,.exam-facts{grid-template-columns:minmax(0,1fr)}.big{font-size:36px}.copy-label{display:none}.copy{padding-left:14px}.copy code{font-size:13.5px}.showcase img{margin-top:32px;border-radius:12px}.btn{padding:11px 16px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}`;

/** 복사 단추. 클립보드를 못 쓰면 주소를 골라 두어 직접 복사하게 한다. */
export const COPY_SCRIPT = "document.querySelectorAll('[data-copy]').forEach(function(b){b.addEventListener('click',function(){"
  + "var t=b.getAttribute('data-copy'),d=function(m){b.textContent=m;setTimeout(function(){b.textContent='복사'},1600)};"
  + "if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(function(){d('복사됨')},function(){d('직접 복사해 주세요')})}"
  + "else{var r=document.createRange();r.selectNodeContents(document.getElementById(b.getAttribute('data-target')));var s=getSelection();s.removeAllRanges();s.addRange(r);d('골라 두었습니다')}})})";

/**
 * 문서 머리부터 메뉴까지. path 는 '/' 또는 '/install'(한국어판 주소), lang 은 'ko' 또는 'en'. home 이 아니면 첫 화면 절 링크 앞에 '/' 를 붙인다.
 */
export function pageTop({ title, description, path, css, lang = 'ko' }) {
  const home = path === '/';
  const base = home ? '' : '/';
  const link = (href, label) => `<a href="${href}"${href === path ? ' aria-current="page"' : ''}>${label}</a>`;
  return `<!DOCTYPE html>
<html lang="${lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${escapeHtml(title)}</title>
<meta name="description" content="${escapeHtml(description)}">
<link rel="canonical" href="${SITE_ORIGIN}${langPath(lang, path)}">
<link rel="alternate" hreflang="ko" href="${SITE_ORIGIN}${path}">
<link rel="alternate" hreflang="en" href="${SITE_ORIGIN}${langPath('en', path)}">
<link rel="alternate" hreflang="x-default" href="${SITE_ORIGIN}${path}">
<link rel="icon" href="/img/logo.svg" type="image/svg+xml">
<meta name="theme-color" content="#f6f8fd" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b1126" media="(prefers-color-scheme: dark)">
<meta property="og:title" content="${escapeHtml(title)}">
<meta property="og:description" content="${escapeHtml(description)}">
<meta property="og:url" content="${SITE_ORIGIN}${langPath(lang, path)}">
<meta property="og:image" content="${SITE_ORIGIN}/img/showcase-light.webp">
<style>${BASE_CSS}
${css}</style>
</head>
<body>
<nav class="top" aria-label="주 메뉴"><div class="wrap"><a class="brand" href="${home ? '#top' : '/'}"><img src="/img/logo.svg" width="28" height="28" alt="">Teachwright</a>
<div class="nav-links">${link(INSTALL_PATH, '설치')}<a href="${base}#skills">스킬</a><a href="${base}#call">부르는 법</a><a href="${base}#mcp">MCP</a><a href="${base}#data">데이터</a><a href="${base}#gallery">갤러리</a></div>
${langLink(lang, path)}<a class="nav-gh" href="${REPO_URL}">${GITHUB_ICON}GitHub</a></div></nav>`;
}

/** 바닥글부터 문서 끝까지. */
export function pageBottom(version) {
  return `<footer><div class="wrap">
<div><p><b>Teachwright</b> ${escapeHtml(version)} · 코드 MIT · 교육과정 데이터 Teachwright Curriculum Atlas (교육부 고시 원문 기반), CC BY 4.0</p>
<p>성취수준은 한국교육과정평가원 자료로 이용 조건이 따로 있습니다. 이 사이트는 쿠키·광고 추적·외부 글꼴을 쓰지 않습니다. 방문 수는 쿠키를 쓰지 않는 Cloudflare Web Analytics로만 셉니다.</p>
<p>${escapeHtml(TRADEMARK_NOTE)}</p></div>
<div class="foot-links"><a href="${REPO_URL}">GitHub</a><a href="${INSTALL_PATH}">설치 안내</a><a href="${GALLERY_URL}">양식 갤러리</a><a href="https://mcp.teachwright.dev/">MCP 서버</a></div>
</div></footer>
<script>${COPY_SCRIPT}</script>
</body>
</html>
`;
}
