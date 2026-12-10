/* PPTX 장면 배치 도우미: 디자인 색 읽기, 글 표기(**굵게** ==형광펜== [글](주소)) 풀기, 글 크기 어림 맞추기,
   그림 파일 읽기, 장면 공통 틀(머리글·제목·핵심 띠·바닥글).
   좌표는 엔진과 같은 1600×900 장면 px 이고, 고정 자리는 engine/design-rules.js FRAME 값을 따른다
   (머리글 y 72~104, 제목 y 112부터 줄 높이 80, 본문 y 240(제목 두 줄이면 320)~804, 핵심 띠 y 708~804, 바닥글 y 844). */
import fs from "node:fs";
import path from "node:path";
import { SW, SH } from "./pptx-xml.js";

export const SAFE = { l: 100, r: 100, t: 72, b: 96 };
export const CONTENT_W = SW - SAFE.l - SAFE.r;   /* 1400 */
export const FRAME = { eyebrowY: 72, titleY: 112, titleLine: 80, contentTop1: 240, contentTop2: 320, bottom: 804, bandTop: 708, footY: 844 };
export const TYPE = { chrome: 20, label: 24, small: 30, body: 36, lead: 44, q: 54, title: 64, display: 96, hero: 160 };
const MIN_FS = 20;

/* ---------- 색 ---------- */
const NAMED = { white: "FFFFFF", black: "000000", transparent: null };
/** "#abc" · "#aabbcc" · "rgba(r,g,b,a)" · "rgb()" → { hex, a } 또는 null (color-mix 등 계산식은 읽지 않는다) */
export function parseColor(v) {
  const s = String(v == null ? "" : v).trim().toLowerCase();
  let m = /^#([0-9a-f]{3})$/.exec(s);
  if (m) return { hex: m[1].split("").map((c) => c + c).join("").toUpperCase(), a: 1 };
  m = /^#([0-9a-f]{6})([0-9a-f]{2})?$/.exec(s);
  if (m) return { hex: m[1].toUpperCase(), a: m[2] ? parseInt(m[2], 16) / 255 : 1 };
  m = /^rgba?\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$/.exec(s);
  if (m) {
    const hex = [m[1], m[2], m[3]].map((x) => Math.max(0, Math.min(255, +x)).toString(16).padStart(2, "0")).join("").toUpperCase();
    const a = m[4] == null ? 1 : /%$/.test(m[4]) ? parseFloat(m[4]) / 100 : +m[4];
    return { hex, a };
  }
  if (s in NAMED) return NAMED[s] ? { hex: NAMED[s], a: 1 } : null;
  return null;
}
const rgb = (hex) => [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));
const toHex = (arr) => arr.map((x) => Math.round(Math.max(0, Math.min(255, x))).toString(16).padStart(2, "0")).join("").toUpperCase();
/** 반투명 색을 바탕 색 위에 칠한 결과(불투명 색). c 가 없으면 null */
export function flatten(c, base) {
  if (!c) return null;
  if (c.a == null || c.a >= 0.995) return { hex: c.hex, a: 1 };
  const a = rgb(c.hex), b = rgb(base.hex);
  return { hex: toHex(a.map((x, i) => x * c.a + b[i] * (1 - c.a))), a: 1 };
}
/** 두 색을 t 만큼 섞는다 (0 = a, 1 = b) */
export function mix(a, b, t) { const x = rgb(a.hex), y = rgb(b.hex); return { hex: toHex(x.map((v, i) => v * (1 - t) + y[i] * t)), a: 1 }; }
function luminance(c) {
  const [r, g, b] = rgb(c.hex).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
export function contrast(a, b) { const x = luminance(a), y = luminance(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
/** 바탕 위에서 읽히는 글자 색: want 가 4.5:1 이 안 되면 검정·흰색 가운데 나은 것 */
export function readable(want, bg) {
  if (want && contrast(want, bg) >= 4.5) return want;
  const black = { hex: "111111", a: 1 }, white = { hex: "FFFFFF", a: 1 };
  return contrast(black, bg) >= contrast(white, bg) ? black : white;
}

/** 디자인 변수(vars) → PPTX 에 쓸 불투명 색 모음 */
export function paletteOf(vars) {
  const v = vars || {};
  const sheet = flatten(parseColor(v.sheet), { hex: "FFFFFF", a: 1 }) || flatten(parseColor(v.bg), { hex: "FFFFFF", a: 1 }) || { hex: "F3F5FA", a: 1 };
  const on = (k, d) => flatten(parseColor(v[k]), sheet) || d;
  const ink = on("ink", { hex: "131C2E", a: 1 });
  const accent = on("accent", { hex: "1C3F94", a: 1 });
  const card = on("card", mix(sheet, { hex: "FFFFFF", a: 1 }, 0.6));
  const pal = {
    sheet, ink, accent, card,
    bg: on("bg", sheet),
    muted: on("muted", mix(ink, sheet, 0.4)),
    line: on("line", mix(ink, sheet, 0.8)),
    accent2: on("accent2", { hex: "C7391F", a: 1 }),
    mark: on("mark", { hex: "FFD95A", a: 1 }),
    soft: mix(accent, sheet, 0.88)
  };
  pal.accentInk = readable(on("accent-ink", { hex: "FFFFFF", a: 1 }), accent);
  pal.accentText = readable(on("accent-text", accent), sheet);
  pal.accentOnCard = readable(pal.accentText, card);
  pal.pop = readable(on("cover-pop", on("pop", pal.mark)), accent);
  pal.inkOnCard = readable(ink, card);
  pal.markText = readable(ink, pal.mark);
  return pal;
}

/* ---------- 글 표기 ---------- */
/** 덱 글 → 문단 목록 [[{t,b,hl,link}]]. links 에 주소를 모아 r:id 를 붙인다 */
export function parseMarkup(text, links) {
  const lines = String(text == null ? "" : text).replace(/\r/g, "").split("\n");
  return lines.map((line) => {
    const runs = [];
    const re = /\*\*([^*]+)\*\*|==([^=]+)==|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g;
    let last = 0, m;
    while ((m = re.exec(line))) {
      if (m.index > last) runs.push({ t: line.slice(last, m.index) });
      if (m[1]) runs.push({ t: m[1], b: true, strong: true });
      else if (m[2]) runs.push({ t: m[2], mark: true });
      else runs.push({ t: m[3], link: links ? linkId(links, m[4]) : null });
      last = re.lastIndex;
    }
    if (last < line.length) runs.push({ t: line.slice(last) });
    return runs.map((r) => ({ ...r, t: tidy(r.t) })).filter((r) => r.t);
  });
}
function linkId(links, url) {
  let i = links.indexOf(url);
  if (i < 0) { links.push(url); i = links.length - 1; }
  return "rIdL" + (i + 1);
}
/* 수학 표기 {a}/{b} → a/b, 남은 표시 기호 지우기 */
function tidy(s) { return String(s).replace(/\{([^{}]*)\}\/\{([^{}]*)\}/g, "$1/$2").replace(/\*\*|==/g, ""); }
/** 표기를 뺀 맨글 */
export function plain(text) { return parseMarkup(text, null).map((rs) => rs.map((r) => r.t).join("")).join("\n"); }

/* ---------- 글 크기 어림 ---------- */
/** 화면 글 폭(글자 크기 1 기준): 한글·한자 1, 영문·숫자 0.56, 빈칸 0.3 */
export function textEm(s) {
  let n = 0;
  for (const ch of String(s || "")) n += /\s/.test(ch) ? 0.3 : /[ᄀ-ᇿ　-ヿ㄰-㆏㐀-鿿가-힣＀-￯]/.test(ch) ? 1 : 0.56;
  return n;
}
/** 상자 폭 w 에 fs 크기로 쓸 때 줄 수 어림 (낱말 단위로 꺾이는 손해를 8% 더한다) */
export function linesFor(text, w, fs) {
  return String(text || "").split("\n").reduce((sum, line) => sum + Math.max(1, Math.ceil(textEm(line) * fs * 1.08 / Math.max(10, w))), 0);
}
/** 상자(w×h)에 들어가는 가장 큰 글자 크기 (fs 부터 줄여 본다, MIN_FS 아래로는 줄이지 않는다) */
export function fitFs(text, w, h, fs, lh = 1.25, min = MIN_FS) {
  let f = fs;
  while (f > min && linesFor(text, w, f) * f * lh > h) f -= 2;
  return Math.max(min, f);
}

/* ---------- 그림 ---------- */
const IMG_EXT = /\.(png|jpe?g|gif|svg|webp)$/i;
/** 그림 파일 첫 바이트로 종류와 크기를 본다 → { ext, w, h } 또는 null */
export function sniffSize(buf) {
  if (!buf || buf.length < 24) return null;
  if (buf.readUInt32BE(0) === 0x89504e47) return { ext: "png", w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
  if (buf.toString("latin1", 0, 4) === "GIF8") return { ext: "gif", w: buf.readUInt16LE(6), h: buf.readUInt16LE(8) };
  if (buf[0] === 0xff && buf[1] === 0xd8) {
    let i = 2;
    while (i + 9 < buf.length) {
      if (buf[i] !== 0xff) { i++; continue; }
      const mk = buf[i + 1];
      if (mk >= 0xc0 && mk <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(mk)) return { ext: "jpeg", w: buf.readUInt16BE(i + 7), h: buf.readUInt16BE(i + 5) };
      i += 2 + buf.readUInt16BE(i + 2);
    }
    return { ext: "jpeg", w: 0, h: 0 };
  }
  if (buf.toString("latin1", 0, 4) === "RIFF" && buf.toString("latin1", 8, 12) === "WEBP") return { ext: "webp", w: 0, h: 0 };
  const head = buf.toString("utf8", 0, Math.min(buf.length, 4096));
  if (/<svg[\s>]/i.test(head)) {
    const tag = /<svg[^>]*>/i.exec(head)[0];
    const num = (re) => { const m = re.exec(tag); return m ? parseFloat(m[1]) : 0; };
    const vb = /viewBox\s*=\s*["']\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)/i.exec(tag);
    const w = num(/\bwidth\s*=\s*["']([\d.]+)(?:px)?["']/i) || (vb ? +vb[1] : 0);
    const h = num(/\bheight\s*=\s*["']([\d.]+)(?:px)?["']/i) || (vb ? +vb[2] : 0);
    return { ext: "svg", w, h };
  }
  return null;
}
const IMAGE_MAX_BYTES = 20 * 1024 * 1024;
/** image.src → { buf, ext, w, h } 또는 { missing: 까닭 } */
export function loadImage(src, baseDir) {
  const s = String(src || "");
  if (!s) return { missing: "" };
  let buf;
  if (/^data:image\/[\w.+-]+;base64,/i.test(s)) buf = Buffer.from(s.slice(s.indexOf(",") + 1), "base64");
  else if (/^https?:\/\//i.test(s)) return { missing: "인터넷 주소 그림은 PPTX에 넣지 못합니다(파일로 받아 경로로 쓰세요): " + s };
  else {
    if (!IMG_EXT.test(s)) return { missing: "그림 파일 확장자가 아닙니다: " + s };
    const file = path.resolve(baseDir || process.cwd(), s);
    if (!fs.existsSync(file)) return { missing: "그림 파일이 없어 빼고 만들었습니다: " + s };
    if (fs.statSync(file).size > IMAGE_MAX_BYTES) return { missing: "그림 파일이 너무 커서(20MB 초과) 빼고 만들었습니다: " + s };
    buf = fs.readFileSync(file);
  }
  const info = sniffSize(buf);
  if (!info) return { missing: "그림 파일을 읽지 못했습니다: " + s.slice(0, 80) };
  if (info.ext === "webp") return { missing: "webp 그림은 PowerPoint에서 열리지 않을 수 있어 뺐습니다. png·jpg로 바꿔 쓰세요: " + s.slice(0, 80) };
  return { buf, ext: info.ext, w: info.w || 4, h: info.h || 3 };
}
/** 그림 크기(nw×nh)를 칸 안에 비율대로 넣은 자리 */
export function containIn(box, nw, nh) {
  const k = Math.min(box.w / nw, box.h / nh), w = nw * k, h = nh * k;
  return { x: box.x + (box.w - w) / 2, y: box.y + (box.h - h) / 2, w, h };
}
