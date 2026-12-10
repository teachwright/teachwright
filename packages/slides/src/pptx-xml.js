/* 조각(글 상자·도형·선·그림·표) 목록을 PowerPoint 파일(.pptx)로 묶는다. 외부 패키지 없이 zip과 XML을 직접 쓴다.
   Teachpod server/pptx-build.js(zip 쓰기, 도형·글·그림 XML, 마스터·노트)와 server/pptx-anim.js(클릭 등장 → p:timing)를 옮겼다.
   바꾼 것: 입력이 DOM에서 읽은 조각이 아니라 pptx-scenes.js 가 덱 JSON으로 만든 조각이다. 표(a:tbl)·선·링크를 더했고,
   글꼴 넣기(pptx-fonts.js)는 뺐다(맑은 고딕). 장면 좌표는 1600×900 px, 1px = 7620 EMU, 글자 pt = px × 0.6. */
import zlib from "node:zlib";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";

export const SW = 1600, SH = 900;
const EMU_W = 12192000, EMU_H = 6858000;
const EMU_PX = 7620;
export const PT_PER_PX = 0.6;
export const FONT = "맑은 고딕";
const NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main";
const NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
const NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main";
const REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
const XML_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';

/* ---------- 작은 ZIP 쓰기 (CRC32 정확히) ---------- */
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
  return t;
})();
export function crc32(buf) {
  if (typeof zlib.crc32 === "function") return zlib.crc32(buf) >>> 0;
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
/** files: [{ name, data: Buffer, store?: true }] → zip Buffer. 그림은 이미 압축돼 있어 store, XML은 deflate */
export function writeZip(files) {
  const locals = [], centrals = [];
  let offset = 0;
  const dosTime = 0, dosDate = (1 << 5) | 1;
  for (const f of files) {
    const name = Buffer.from(f.name, "utf8");
    const raw = f.data;
    const crc = crc32(raw);
    const method = f.store ? 0 : 8;
    const body = f.store ? raw : zlib.deflateRawSync(raw, { level: 9 });
    const lh = Buffer.alloc(30);
    lh.writeUInt32LE(0x04034b50, 0); lh.writeUInt16LE(20, 4); lh.writeUInt16LE(0x0800, 6); lh.writeUInt16LE(method, 8);
    lh.writeUInt16LE(dosTime, 10); lh.writeUInt16LE(dosDate, 12); lh.writeUInt32LE(crc, 14);
    lh.writeUInt32LE(body.length, 18); lh.writeUInt32LE(raw.length, 22); lh.writeUInt16LE(name.length, 26); lh.writeUInt16LE(0, 28);
    locals.push(lh, name, body);
    const ch = Buffer.alloc(46);
    ch.writeUInt32LE(0x02014b50, 0); ch.writeUInt16LE(20, 4); ch.writeUInt16LE(20, 6); ch.writeUInt16LE(0x0800, 8); ch.writeUInt16LE(method, 10);
    ch.writeUInt16LE(dosTime, 12); ch.writeUInt16LE(dosDate, 14); ch.writeUInt32LE(crc, 16);
    ch.writeUInt32LE(body.length, 20); ch.writeUInt32LE(raw.length, 24); ch.writeUInt16LE(name.length, 28);
    ch.writeUInt32LE(offset, 42);
    centrals.push(ch, name);
    offset += lh.length + name.length + body.length;
  }
  const cd = Buffer.concat(centrals);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(files.length, 8); end.writeUInt16LE(files.length, 10);
  end.writeUInt32LE(cd.length, 12); end.writeUInt32LE(offset, 16);
  return Buffer.concat([...locals, cd, end]);
}

/* ---------- XML 도우미 ---------- */
export function esc(s) {
  return String(s == null ? "" : s)
    .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f￾￿]/g, "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
function relsXml(list) {
  return XML_HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
    list.map((r) => '<Relationship Id="' + r[0] + '" Type="' + (r[1].startsWith("http") ? r[1] : REL + "/" + r[1]) + '" Target="' + esc(r[2]) + '"' +
      (r[3] ? ' TargetMode="External"' : "") + "/>").join("") + "</Relationships>";
}
const emu = (px) => Math.round(px * EMU_PX);
const pt100 = (px) => Math.max(100, Math.round(px * PT_PER_PX * 100));

/* ---------- 색·채우기·선 ---------- */
function alphaXml(a) { return a != null && a < 0.995 ? '<a:alpha val="' + Math.max(0, Math.round(a * 100000)) + '"/>' : ""; }
function clr(c) { return '<a:srgbClr val="' + c.hex + '">' + alphaXml(c.a) + "</a:srgbClr>"; }
function fillXml(c) { return c ? "<a:solidFill>" + clr(c) + "</a:solidFill>" : "<a:noFill/>"; }
function lineXml(l) {
  if (!l || !l.c) return "<a:ln><a:noFill/></a:ln>";
  return '<a:ln w="' + emu(l.w || 2) + '">' + fillXml(l.c) + (l.dash ? '<a:prstDash val="' + l.dash + '"/>' : "") +
    (l.head ? '<a:tailEnd type="triangle" w="med" len="med"/>' : "") + "</a:ln>";
}
function xfrmXml(it, flip) {
  return "<a:xfrm" + (flip && flip.h ? ' flipH="1"' : "") + (flip && flip.v ? ' flipV="1"' : "") + '><a:off x="' + emu(it.x) + '" y="' + emu(it.y) +
    '"/><a:ext cx="' + Math.max(1, emu(it.w)) + '" cy="' + Math.max(1, emu(it.h)) + '"/></a:xfrm>';
}
function geomXml(g, adj) {
  return '<a:prstGeom prst="' + (g || "rect") + '"><a:avLst>' + (adj != null ? '<a:gd name="adj" fmla="val ' + Math.round(adj) + '"/>' : "") + "</a:avLst></a:prstGeom>";
}

/* ---------- 글 ---------- */
/* run: { t, b, i, u, c(색), hl(형광 색), link(rId) }. 문단: { runs, align, fs, c, b, lh } */
function runXml(r, p) {
  const fs = r.fs || p.fs;
  const b = r.b != null ? r.b : p.b;
  const c = r.c || p.c;
  const attrs = ' lang="ko-KR" altLang="en-US" sz="' + pt100(fs) + '" b="' + (b ? 1 : 0) + '"' + (r.i ? ' i="1"' : "") + (r.u || r.link ? ' u="sng"' : "") + ' dirty="0"';
  return "<a:rPr" + attrs + ">" + (c ? fillXml(c) : "") + (r.hl ? "<a:highlight>" + clr({ hex: r.hl.hex }) + "</a:highlight>" : "") +
    '<a:latin typeface="' + FONT + '"/><a:ea typeface="' + FONT + '"/><a:cs typeface="' + FONT + '"/>' +
    (r.link ? '<a:hlinkClick r:id="' + r.link + '"/>' : "") + "</a:rPr>";
}
function paraXml(p) {
  const lh = Math.round((p.lh || 1.2) * 100000 / 1.2);   /* 맑은 고딕 한 줄 기본 높이가 약 1.2배: 그 비율로 */
  const ppr = '<a:pPr algn="' + (p.align || "l") + '" marL="0" indent="0"><a:lnSpc><a:spcPct val="' + lh + '"/></a:lnSpc>' +
    '<a:spcBef><a:spcPts val="' + Math.round((p.before || 0) * PT_PER_PX * 100) + '"/></a:spcBef><a:spcAft><a:spcPts val="0"/></a:spcAft><a:buNone/></a:pPr>';
  const runs = (p.runs || []).filter((r) => r.t);
  if (!runs.length) return "<a:p>" + ppr + '<a:endParaRPr lang="ko-KR" sz="' + pt100(p.fs) + '"/></a:p>';
  return "<a:p>" + ppr + runs.map((r) => "<a:r>" + runXml(r, p) + "<a:t>" + esc(r.t) + "</a:t></a:r>").join("") + "</a:p>";
}
function txBodyXml(tx) {
  const ins = emu(tx.pad == null ? 12 : tx.pad);
  return '<p:txBody><a:bodyPr wrap="square" lIns="' + ins + '" tIns="' + ins + '" rIns="' + ins + '" bIns="' + ins + '" rtlCol="0" anchor="' +
    (tx.valign || "t") + '"><a:normAutofit/></a:bodyPr><a:lstStyle/>' + tx.paras.map(paraXml).join("") + "</p:txBody>";
}

/* ---------- 조각 → XML ---------- */
function boxXml(it, id) {
  const nv = it.title
    ? '<p:nvSpPr><p:cNvPr id="' + id + '" name="제목 ' + id + '"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
    : '<p:nvSpPr><p:cNvPr id="' + id + '" name="' + esc(it.name || (it.text && !it.fill ? "글 상자 " : "도형 ") + id) + '"/><p:cNvSpPr' + (it.text && !it.fill && !it.line ? ' txBox="1"' : "") + "/><p:nvPr/></p:nvSpPr>";
  return "<p:sp>" + nv + "<p:spPr>" + xfrmXml(it) + geomXml(it.geom, it.adj) + fillXml(it.fill) + lineXml(it.line) + "</p:spPr>" +
    (it.text ? txBodyXml(it.text) : "") + "</p:sp>";
}
function lineShapeXml(it, id) {
  const x = Math.min(it.x1, it.x2), y = Math.min(it.y1, it.y2);
  const box = { x, y, w: Math.abs(it.x2 - it.x1), h: Math.abs(it.y2 - it.y1) };
  const flip = { h: it.x2 < it.x1, v: it.y2 < it.y1 };
  return '<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="' + id + '" name="선 ' + id + '"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr>' + xfrmXml(box, flip) +
    geomXml("line") + lineXml({ c: it.c, w: it.w, dash: it.dash, head: it.head }) + "</p:spPr></p:cxnSp>";
}
function picXml(it, id, rid) {
  return '<p:pic><p:nvPicPr><p:cNvPr id="' + id + '" name="그림 ' + id + '" descr="' + esc(it.alt || "") + '"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>' +
    '<p:blipFill><a:blip r:embed="' + rid.main + '">' +
    (rid.svg ? '<a:extLst><a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}"><asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" r:embed="' + rid.svg + '"/></a:ext></a:extLst>' : "") +
    "</a:blip><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>" + xfrmXml(it) + geomXml("rect") + "</p:spPr></p:pic>";
}
function cellXml(cell, tbl) {
  const bd = tbl.border ? '<a:ln w="' + emu(1.5) + '">' + fillXml(tbl.border) + "</a:ln>" : '<a:ln w="0"><a:noFill/></a:ln>';
  const sides = ["lnL", "lnR", "lnT", "lnB"].map((k) => bd.replace("<a:ln", "<a:" + k).replace("</a:ln>", "</a:" + k + ">")).join("");
  const ins = emu(10);
  return '<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>' + cell.paras.map(paraXml).join("") + '</a:txBody><a:tcPr marL="' + ins + '" marR="' + ins +
    '" marT="' + ins + '" marB="' + ins + '" anchor="ctr">' + sides + fillXml(cell.fill) + "</a:tcPr></a:tc>";
}
function tableXml(it, id) {
  const cols = it.colW.map((w) => '<a:gridCol w="' + emu(w) + '"/>').join("");
  const rows = it.rows.map((r) => '<a:tr h="' + emu(it.rowH) + '">' + r.map((c) => cellXml(c, it)).join("") + "</a:tr>").join("");
  return '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="' + id + '" name="표 ' + id + '"/><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>' +
    '<p:xfrm><a:off x="' + emu(it.x) + '" y="' + emu(it.y) + '"/><a:ext cx="' + emu(it.w) + '" cy="' + emu(it.rowH * it.rows.length) + '"/></p:xfrm>' +
    '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr firstRow="1" bandRow="1"/><a:tblGrid>' + cols + "</a:tblGrid>" + rows +
    "</a:tbl></a:graphicData></a:graphic></p:graphicFrame>";
}

/* ---------- 움직임 (Teachpod pptx-anim.js) ----------
   an = { s(클릭 번째, 0이면 자동), fx, delay(ms), dur(ms) }. 같은 s 의 첫 조각은 '클릭할 때', 나머지는 '앞 효과와 함께' */
const dx = (px) => (px / SW).toFixed(4), dy = (px) => (px / SH).toFixed(4);
const FX = {
  rise: { fade: 1, y: "+" + dy(18), preset: [2, 4] },
  fade: { fade: 1, preset: [10, 0] },
  left: { fade: 1, x: "-" + dx(90), preset: [2, 8] },
  right: { fade: 1, x: "+" + dx(90), preset: [2, 2] },
  pop: { fade: 1, scale: 0.4, preset: [53, 16] },
  zoom: { fade: 1, scale: 1.25, preset: [53, 16] },
  wipe: { wipe: "left", preset: [22, 8] },
  grow: { wipe: "down", preset: [22, 4] },
  "pic-fade": { fade: 1, preset: [10, 0] },
  "pic-zoom": { fade: 1, scale: 1.18, preset: [53, 16] },
  "pic-left": { fade: 1, x: "-" + dx(140), preset: [2, 8] },
  "pic-right": { fade: 1, x: "+" + dx(140), preset: [2, 2] },
  "pic-rise": { fade: 1, y: "+" + dy(90), preset: [2, 4] },
  "pic-wipe": { wipe: "left", preset: [22, 8] },
  "pic-blur": { fade: 1, preset: [10, 0] },
  "pic-pop": { fade: 1, scale: 0.55, preset: [53, 16] },
  "kt-rise": { fade: 1, y: "+" + dy(30), preset: [2, 4] },
  "kt-pop": { fade: 1, scale: 0.15, preset: [53, 16] },
  "kt-type": { wipe: "left", preset: [22, 8] },
  "kt-stamp": { fade: 1, scale: 2.6, preset: [53, 16] }
};
export const ANIM_FX = Object.keys(FX);

function setVisible(id, next) {
  return '<p:set><p:cBhvr><p:cTn id="' + next() + '" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="' + id +
    '"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>';
}
function animEffect(id, filter, dur, next) {
  return '<p:animEffect transition="in" filter="' + filter + '"><p:cBhvr><p:cTn id="' + next() + '" dur="' + dur + '"/><p:tgtEl><p:spTgt spid="' + id + '"/></p:tgtEl></p:cBhvr></p:animEffect>';
}
function animAttr(id, attr, from, to, dur, next) {
  return '<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="' + next() + '" dur="' + dur + '" fill="hold"/><p:tgtEl><p:spTgt spid="' + id +
    '"/></p:tgtEl><p:attrNameLst><p:attrName>' + attr + '</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst><p:tav tm="0"><p:val><p:strVal val="' + from +
    '"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="' + to + '"/></p:val></p:tav></p:tavLst></p:anim>';
}
function effectXml(it, node, next, isSp) {
  const an = it.an, def = FX[an.fx] || FX.fade, dur = Math.max(50, Math.round(an.dur || 500)), id = it._id;
  const [pid, sub] = def.preset, cid = next();
  let body = setVisible(id, next);
  if (def.wipe) body += animEffect(id, "wipe(" + def.wipe + ")", dur, next);
  if (def.fade) body += animEffect(id, "fade", dur, next);
  if (def.x) body += animAttr(id, "ppt_x", "#ppt_x" + def.x, "#ppt_x", dur, next);
  if (def.y) body += animAttr(id, "ppt_y", "#ppt_y" + def.y, "#ppt_y", dur, next);
  if (def.scale) { body += animAttr(id, "ppt_w", "#ppt_w*" + def.scale, "#ppt_w", dur, next); body += animAttr(id, "ppt_h", "#ppt_h*" + def.scale, "#ppt_h", dur, next); }
  return '<p:par><p:cTn id="' + cid + '" presetID="' + pid + '" presetClass="entr" presetSubtype="' + sub + '" fill="hold"' + (isSp ? ' grpId="0"' : "") +
    ' nodeType="' + node + '"><p:stCondLst><p:cond delay="' + Math.max(0, Math.round(an.delay || 0)) + '"/></p:stCondLst><p:childTnLst>' + body + "</p:childTnLst></p:cTn></p:par>";
}
/** items: 슬라이드 조각(_id 있음), spKinds: p:sp 로 쓴 번호 → "shape" → <p:timing> 또는 "" */
export function timingXml(items, spKinds) {
  const anim = items.filter((it) => it.an && it._id && (it.an.s > 0 || it.an.auto));
  if (!anim.length) return "";
  let n = 2;
  const next = () => ++n;
  const steps = [...new Set(anim.filter((it) => it.an.s > 0).map((it) => it.an.s))].sort((a, b) => a - b);
  const auto = anim.filter((it) => !(it.an.s > 0));
  const blocks = [];
  const block = (list, cond, firstNode) => {
    const outer = next(), inner = next();
    const eff = list.map((it, k) => effectXml(it, k === 0 ? firstNode : "withEffect", next, !!spKinds[it._id])).join("");
    blocks.push('<p:par><p:cTn id="' + outer + '" fill="hold"><p:stCondLst>' + cond + '</p:stCondLst><p:childTnLst><p:par><p:cTn id="' + inner +
      '" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>' + eff + "</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>");
  };
  if (auto.length) block(auto, '<p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>', "withEffect");
  steps.forEach((s) => block(anim.filter((it) => it.an.s === s), '<p:cond delay="indefinite"/>', "clickEffect"));
  const bld = Object.keys(spKinds).filter((id) => anim.some((it) => String(it._id) === id))
    .map((id) => '<p:bldP spid="' + id + '" grpId="0" animBg="1"/>').join("");
  return '<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>' +
    blocks.join("") + '</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>' +
    (bld ? "<p:bldLst>" + bld + "</p:bldLst>" : "") + "</p:timing>";
}
/** 장면 넘김: 덱 trans → p:transition (쓰지 않으면 넘김 효과 없음) */
export function transitionXml(trans) {
  switch (trans) {
    case "fade": case "morph": return '<p:transition spd="med"><p:fade/></p:transition>';
    case "zoom": return '<p:transition spd="med"><p:zoom dir="in"/></p:transition>';
    case "push": return '<p:transition spd="med"><p:push dir="l"/></p:transition>';
    default: return "";
  }
}

/* ---------- 테마·마스터·노트 ---------- */
function themeXml(th) {
  const c = (v, d) => (v && v.hex) || d;
  return XML_HEAD + '<a:theme xmlns:a="' + NS_A + '" name="Teachwright"><a:themeElements>' +
  '<a:clrScheme name="Teachwright"><a:dk1><a:srgbClr val="000000"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="' + c(th.ink, "1F2937") + '"/></a:dk2><a:lt2><a:srgbClr val="' + c(th.sheet, "F3F4F6") + '"/></a:lt2>' +
  '<a:accent1><a:srgbClr val="' + c(th.accent, "2563EB") + '"/></a:accent1><a:accent2><a:srgbClr val="' + c(th.accent2, "F59E0B") + '"/></a:accent2><a:accent3><a:srgbClr val="' + c(th.mark, "10B981") + '"/></a:accent3><a:accent4><a:srgbClr val="' + c(th.muted, "6B7280") + '"/></a:accent4><a:accent5><a:srgbClr val="' + c(th.card, "FFFFFF") + '"/></a:accent5><a:accent6><a:srgbClr val="' + c(th.line, "D1D5DB") + '"/></a:accent6>' +
  '<a:hlink><a:srgbClr val="' + c(th.accent, "2563EB") + '"/></a:hlink><a:folHlink><a:srgbClr val="' + c(th.accent2, "8B5CF6") + '"/></a:folHlink></a:clrScheme>' +
  '<a:fontScheme name="Teachwright"><a:majorFont><a:latin typeface="Malgun Gothic"/><a:ea typeface="' + FONT + '"/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Malgun Gothic"/><a:ea typeface="' + FONT + '"/><a:cs typeface=""/></a:minorFont></a:fontScheme>' +
  '<a:fmtScheme name="Office"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>' +
  '<a:lnStyleLst><a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>' +
  '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>' +
  '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme>' +
  "</a:themeElements></a:theme>";
}
const GRP = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>';
const CLRMAP = '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>';
const ROOT_NS = 'xmlns:a="' + NS_A + '" xmlns:r="' + NS_R + '" xmlns:p="' + NS_P + '"';
const TITLE_BOX = '<a:xfrm><a:off x="762000" y="853440"/><a:ext cx="9906000" cy="609600"/></a:xfrm>';
const MASTER_XML = XML_HEAD + "<p:sldMaster " + ROOT_NS + '><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree>' + GRP +
  '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title Placeholder 1"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr><p:spPr>' + TITLE_BOX +
  '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR"/><a:t>제목</a:t></a:r></a:p></p:txBody></p:sp>' +
  "</p:spTree></p:cSld>" + CLRMAP + '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>' +
  '<p:txStyles><p:titleStyle><a:lvl1pPr><a:defRPr sz="3800"><a:latin typeface="+mj-lt"/><a:ea typeface="+mj-ea"/></a:defRPr></a:lvl1pPr></p:titleStyle><p:bodyStyle><a:lvl1pPr><a:defRPr sz="2200"/></a:lvl1pPr></p:bodyStyle><p:otherStyle><a:lvl1pPr><a:defRPr sz="1800"/></a:lvl1pPr></p:otherStyle></p:txStyles></p:sldMaster>';
const LAYOUT_XML = XML_HEAD + "<p:sldLayout " + ROOT_NS + ' type="titleOnly" preserve="1"><p:cSld name="제목만"><p:spTree>' + GRP +
  '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title 1"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr><p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR"/><a:t>제목</a:t></a:r></a:p></p:txBody></p:sp>' +
  '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>';
const NOTES_MASTER_XML = XML_HEAD + "<p:notesMaster " + ROOT_NS + '><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>' + GRP +
  '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder 1"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/></p:cNvSpPr><p:nvPr><p:ph type="sldImg" idx="2"/></p:nvPr></p:nvSpPr>' +
  '<p:spPr><a:xfrm><a:off x="685800" y="1143000"/><a:ext cx="5486400" cy="3086100"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln w="12700"><a:solidFill><a:prstClr val="black"/></a:solidFill></a:ln></p:spPr></p:sp>' +
  '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" sz="quarter" idx="3"/></p:nvPr></p:nvSpPr>' +
  '<p:spPr><a:xfrm><a:off x="685800" y="4400550"/><a:ext cx="5486400" cy="3600450"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR"/><a:t>메모</a:t></a:r></a:p></p:txBody></p:sp>' +
  "</p:spTree></p:cSld>" + CLRMAP + '<p:notesStyle><a:lvl1pPr marL="0" algn="l"><a:defRPr sz="1200"/></a:lvl1pPr></p:notesStyle></p:notesMaster>';

function slideXml(slide, n, ridFor) {
  let id = 10, body = "", hasTitle = false;
  const spKinds = {};
  for (const it of slide.items) {
    if (it.t === "box") { if (it.title) hasTitle = true; it._id = id; spKinds[id] = "shape"; body += boxXml(it, id++); }
    else if (it.t === "line") { it._id = id; body += lineShapeXml(it, id++); }
    else if (it.t === "table") { it._id = id; body += tableXml(it, id++); }
    else if (it.t === "pic") { const r = ridFor(it); if (r) { it._id = id; body += picXml(it, id++, r); } }
  }
  /* 제목 자리가 없는 장면(표지·움직이는 글)도 PowerPoint 개요·화면 읽기에서 장면 이름이 보이게 화면 밖에 제목을 둔다 */
  if (!hasTitle) {
    body += '<p:sp><p:nvSpPr><p:cNvPr id="2" name="제목 ' + n + '"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>' +
      '<p:spPr><a:xfrm><a:off x="0" y="' + (EMU_H + 100000) + '"/><a:ext cx="6000000" cy="400000"/></a:xfrm></p:spPr>' +
      '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR" sz="1200"/><a:t>' + esc(slide.name) + "</a:t></a:r></a:p></p:txBody></p:sp>";
  }
  return XML_HEAD + "<p:sld " + ROOT_NS + "><p:cSld><p:bg><p:bgPr>" + fillXml(slide.bg) + "<a:effectLst/></p:bgPr></p:bg><p:spTree>" + GRP + body +
    "</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>" + transitionXml(slide.trans) + timingXml(slide.items, spKinds) + "</p:sld>";
}
function notesXml(text) {
  const lines = String(text || "").replace(/\r/g, "").split("\n").map((l) => l.replace(/\*\*|__|==/g, ""));
  const paras = lines.map((l) => l ? '<a:p><a:r><a:rPr lang="ko-KR"/><a:t>' + esc(l) + "</a:t></a:r></a:p>" : '<a:p><a:endParaRPr lang="ko-KR"/></a:p>').join("");
  return XML_HEAD + "<p:notes " + ROOT_NS + "><p:cSld><p:spTree>" + GRP +
    '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder 1"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/></p:cNvSpPr><p:nvPr><p:ph type="sldImg"/></p:nvPr></p:nvSpPr><p:spPr/></p:sp>' +
    '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/>' +
    "<p:txBody><a:bodyPr/><a:lstStyle/>" + paras + "</p:txBody></p:sp></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>";
}

/* 그림이 없는 자리에 svg 를 넣을 때 함께 넣는 1×1 투명 PNG (PowerPoint 2016 이전은 이 그림을 본다) */
function blankPng() {
  const chunk = (type, data) => {
    const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
    const td = Buffer.concat([Buffer.from(type, "latin1"), data]);
    const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
    return Buffer.concat([len, td, crc]);
  };
  const ihdr = Buffer.from([0, 0, 0, 1, 0, 0, 0, 1, 8, 6, 0, 0, 0]);
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), chunk("IHDR", ihdr),
    chunk("IDAT", zlib.deflateSync(Buffer.from([0, 0, 0, 0, 0]))), chunk("IEND", Buffer.alloc(0))]);
}

const CT = "application/vnd.openxmlformats-officedocument.presentationml.";
/**
 * @param {{title:string, theme:object, slides:{name:string, bg:object, items:object[], notes:string, trans?:string, links?:string[]}[]}} doc
 * @returns {Buffer} .pptx
 */
export function packPptx(doc) {
  const n = doc.slides.length;
  const files = [];
  const add = (name, data, store) => files.push({ name, data: Buffer.isBuffer(data) ? data : Buffer.from(data, "utf8"), store: !!store });
  let types = XML_HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' +
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>' +
    '<Default Extension="png" ContentType="image/png"/><Default Extension="jpeg" ContentType="image/jpeg"/><Default Extension="gif" ContentType="image/gif"/><Default Extension="svg" ContentType="image/svg+xml"/>' +
    '<Override PartName="/ppt/presentation.xml" ContentType="' + CT + 'presentation.main+xml"/>' +
    '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="' + CT + 'slideMaster+xml"/>' +
    '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="' + CT + 'slideLayout+xml"/>' +
    '<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="' + CT + 'notesMaster+xml"/>' +
    '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>' +
    '<Override PartName="/ppt/theme/theme2.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>' +
    '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>' +
    '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>';
  for (let i = 1; i <= n; i++) {
    types += '<Override PartName="/ppt/slides/slide' + i + '.xml" ContentType="' + CT + 'slide+xml"/>' +
      '<Override PartName="/ppt/notesSlides/notesSlide' + i + '.xml" ContentType="' + CT + 'notesSlide+xml"/>';
  }
  add("[Content_Types].xml", types + "</Types>");
  add("_rels/.rels", relsXml([["rId1", "officeDocument", "ppt/presentation.xml"],
    ["rId2", "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml"], ["rId3", "extended-properties", "docProps/app.xml"]]));
  const now = (doc.date || new Date()).toISOString().replace(/\.\d+Z$/, "Z");
  add("docProps/core.xml", XML_HEAD + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">' +
    "<dc:title>" + esc(doc.title || "슬라이드") + "</dc:title><dc:creator>Teachwright</dc:creator>" +
    '<dcterms:created xsi:type="dcterms:W3CDTF">' + now + '</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">' + now + "</dcterms:modified></cp:coreProperties>");
  add("docProps/app.xml", XML_HEAD + '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>Teachwright slides</Application><Slides>' + n + "</Slides><Notes>" + n + "</Notes></Properties>");
  let sldIds = "";
  const presRels = [["rId1", "slideMaster", "slideMasters/slideMaster1.xml"], ["rId2", "notesMaster", "notesMasters/notesMaster1.xml"], ["rId3", "theme", "theme/theme1.xml"]];
  for (let i = 1; i <= n; i++) { sldIds += '<p:sldId id="' + (255 + i) + '" r:id="rId' + (3 + i) + '"/>'; presRels.push(["rId" + (3 + i), "slide", "slides/slide" + i + ".xml"]); }
  add("ppt/presentation.xml", XML_HEAD + "<p:presentation " + ROOT_NS + ' saveSubsetFonts="1"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>' +
    '<p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst><p:sldIdLst>' + sldIds + "</p:sldIdLst>" +
    '<p:sldSz cx="' + EMU_W + '" cy="' + EMU_H + '"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>');
  add("ppt/_rels/presentation.xml.rels", relsXml(presRels));
  add("ppt/slideMasters/slideMaster1.xml", MASTER_XML);
  add("ppt/slideMasters/_rels/slideMaster1.xml.rels", relsXml([["rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"], ["rId2", "theme", "../theme/theme1.xml"]]));
  add("ppt/slideLayouts/slideLayout1.xml", LAYOUT_XML);
  add("ppt/slideLayouts/_rels/slideLayout1.xml.rels", relsXml([["rId1", "slideMaster", "../slideMasters/slideMaster1.xml"]]));
  add("ppt/notesMasters/notesMaster1.xml", NOTES_MASTER_XML);
  add("ppt/notesMasters/_rels/notesMaster1.xml.rels", relsXml([["rId1", "theme", "../theme/theme2.xml"]]));
  add("ppt/theme/theme1.xml", themeXml(doc.theme || {}));
  add("ppt/theme/theme2.xml", themeXml({}));

  /* 같은 그림은 덱 전체에서 한 번만 넣고 장면마다 그 파일을 가리킨다 */
  let mediaN = 0;
  const deckMedia = new Map();
  const mediaName = (buf, ext) => {
    const fp = crypto.createHash("sha1").update(buf).digest("hex") + "." + ext;
    let name = deckMedia.get(fp);
    if (!name) { name = "image" + (++mediaN) + "." + ext; add("ppt/media/" + name, buf, ext !== "svg"); deckMedia.set(fp, name); }
    return name;
  };
  let blank = null;
  doc.slides.forEach((sl, k) => {
    const i = k + 1;
    const rels = [["rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"], ["rId2", "notesSlide", "../notesSlides/notesSlide" + i + ".xml"]];
    (sl.links || []).forEach((url, j) => rels.push(["rIdL" + (j + 1), "hyperlink", url, true]));
    const media = new Map();
    const relFor = (name) => {
      let rid = media.get(name);
      if (!rid) { rid = "rId" + (rels.length + 1); rels.push([rid, "image", "../media/" + name]); media.set(name, rid); }
      return rid;
    };
    const ridFor = (it) => {
      if (!it.buf) return null;
      if (it.ext === "svg") {
        blank = blank || blankPng();
        return { main: relFor(mediaName(blank, "png")), svg: relFor(mediaName(it.buf, "svg")) };
      }
      return { main: relFor(mediaName(it.buf, it.ext)) };
    };
    add("ppt/slides/slide" + i + ".xml", slideXml(sl, i, ridFor));
    add("ppt/slides/_rels/slide" + i + ".xml.rels", relsXml(rels));
    add("ppt/notesSlides/notesSlide" + i + ".xml", notesXml(sl.notes));
    add("ppt/notesSlides/_rels/notesSlide" + i + ".xml.rels", relsXml([["rId1", "notesMaster", "../notesMasters/notesMaster1.xml"], ["rId2", "slide", "../slides/slide" + i + ".xml"]]));
  });
  return writeZip(files);
}

/* ===== 배치 도우미 =====
PPTX 장면 배치 도우미: 디자인 색 읽기, 글 표기(**굵게** ==형광펜== [글](주소)) 풀기, 글 크기 어림 맞추기,
   그림 파일 읽기, 장면 공통 틀(머리글·제목·핵심 띠·바닥글).
   좌표는 엔진과 같은 1600×900 장면 px 이고, 고정 자리는 engine/design-rules.js FRAME 값을 따른다
   (머리글 y 72~104, 제목 y 112부터 줄 높이 80, 본문 y 240(제목 두 줄이면 320)~804, 핵심 띠 y 708~804, 바닥글 y 844). */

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
