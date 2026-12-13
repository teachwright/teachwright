/* 지도 설정(map) 정리와 검사 도우미. Teachpod server/maps.js 의 cleanMap 을 옮겼다(DOM 측정을 쓰는 map-quality.js 는 옮기지 않았다).
   - 형식: 알려진 칸만 남기고 글 길이·개수를 한도(engine/design-rules.js OTHER_LIMITS.map)로 맞춘다.
   - 사실: 지명·지역 이름을 화면과 같은 지도 엔진(engine/maps*.js)으로 풀어 보고, 표에 없는 것은 뺀다.
           뺀 것과 한도를 넘어 옮긴 것은 notes 줄로 돌려준다(위치를 지어내지 않고, 내용을 말없이 지우지도 않는다).
   render 는 덱을 바꾸지 않는다: 이 정리는 라이브러리 함수(cleanMap)로만 쓰고, validate 는 같은 엔진으로 문제를 알린다. */
import { loadEngine, loadMaps } from "./engine.js";

export const MAP_COLORS = ["accent", "accent2", "red", "blue", "green", "orange", "purple", "teal", "yellow", "gray"];
export const MAP_BORDERS = ["시도", "남북", "없음"];
const KOREA_VIEW = /^(한반도|남한|북한|한반도와 주변|한반도 주변|대한민국|한국|전국)$/;

const isObj = (v) => !!v && typeof v === "object" && !Array.isArray(v);
const str = (v) => String(v == null ? "" : v).replace(/\s+/g, " ").trim();
const arr = (v) => (Array.isArray(v) ? v : []);
const cut = (v, n) => str(v).slice(0, n);
const stepOf = (v) => { const n = Math.round(Number(v)); return Number.isFinite(n) && n >= 0 && n <= 30 ? n : undefined; };

/** 지도 한도 (design-rules.js OTHER_LIMITS.map) */
export function mapLimits() { return loadEngine().DeckRules.OTHER_LIMITS.map; }

/** 덱 안의 지도 설정 모두: map 장면, image.map, free 장면의 map 요소. [{ map, where }] */
export function mapsOf(deck) {
  const out = [];
  arr(deck && deck.slides).forEach((s, i) => {
    if (!isObj(s)) return;
    if (isObj(s.map)) out.push({ map: s.map, where: i });
    if (isObj(s.image) && isObj(s.image.map)) out.push({ map: s.image.map, where: i });
    if (s.type === "free") arr(s.blocks).forEach((b) => { if (isObj(b) && b.kind === "map" && isObj(b.map)) out.push({ map: b.map, where: i }); });
  });
  return out;
}
/** 모든 지도가 한반도 바탕이면 true (세계 바탕 자료를 HTML에 넣지 않아도 된다) */
export function koreaOnly(maps) {
  return maps.every((m) => m.base === "korea" || (typeof m.view === "string" && KOREA_VIEW.test(m.view.trim())));
}

function lonlat(v) {
  const a = Array.isArray(v) ? v : null;
  if (!a || a.length < 2) return null;
  const lon = Number(a[0]), lat = Number(a[1]);
  return Number.isFinite(lon) && Number.isFinite(lat) && lon >= -180 && lon <= 180 && lat >= -85 && lat <= 85 ? [Math.round(lon * 1000) / 1000, Math.round(lat * 1000) / 1000] : null;
}
/* 빈 값은 적지 않는다(기본값은 엔진이 정한다) */
function compact(o) { const out = {}; Object.keys(o).forEach((k) => { const v = o[k]; if (v !== undefined && v !== "" && v !== null) out[k] = v; }); return out; }
function common(e, LIM) {
  return { color: MAP_COLORS.includes(str(e.color)) ? str(e.color) : undefined, key: cut(e.key, LIM.key), step: stepOf(e.step), text: cut(e.text, 60) };
}

/* 형식만 바로잡은 사본 */
function shape(map, LIM) {
  const m = isObj(map) ? map : {};
  const out = {};
  if (typeof m.view === "string" && str(m.view)) out.view = cut(m.view, 20);
  else if (isObj(m.view) && lonlat([arr(m.view.lon)[0], arr(m.view.lat)[0]]) && lonlat([arr(m.view.lon)[1], arr(m.view.lat)[1]])) out.view = { lon: [+m.view.lon[0], +m.view.lon[1]], lat: [+m.view.lat[0], +m.view.lat[1]] };
  if (m.base === "korea" || m.base === "world") out.base = m.base;
  if (MAP_BORDERS.includes(m.borders)) out.borders = m.borders;
  ["names", "seas", "legend", "reveal"].forEach((k) => { if (m[k] === false || m[k] === "false") out[k] = false; });
  out.points = arr(m.points).map((p) => {
    p = typeof p === "string" ? { name: p } : isObj(p) ? p : {};
    const ll = lonlat(p.at) || (p.lon != null ? lonlat([p.lon, p.lat]) : null);
    return compact({ name: cut(p.name, 24), at: ll || (typeof p.at === "string" ? cut(p.at, 24) : undefined), label: p.label === false ? false : cut(p.label, 24),
      kind: ["num", "star"].includes(p.kind) ? p.kind : undefined, ...common(p, LIM) });
  }).filter((p) => p.name || p.at);
  out.routes = arr(m.routes).map((r) => {
    r = isObj(r) ? r : {};
    return compact({ via: arr(r.via).slice(0, 12).map((v) => (typeof v === "string" ? cut(v, 24) : lonlat(v))).filter(Boolean), label: cut(r.label, 24),
      arrow: r.arrow === false || r.arrow === "false" ? false : undefined, dash: r.dash === true || r.dash === "true" ? true : undefined,
      straight: r.straight === true || r.straight === "true" ? true : undefined, ...common(r, LIM) });
  }).filter((r) => r.via.length >= 2);
  out.regions = arr(m.regions).map((r) => {
    r = typeof r === "string" ? { name: r } : isObj(r) ? r : {};
    return compact({ name: cut(r.name, 24), label: r.label === false ? false : cut(r.label, 24), ...common(r, LIM) });
  }).filter((r) => r.name);
  out.lines = arr(m.lines).slice(0, LIM.lines).map((l) => ({ lat: Number(l && l.lat), label: cut(l && l.label, 16) })).filter((l) => Number.isFinite(l.lat) && l.lat > -80 && l.lat < 80);
  out.rivers = arr(m.rivers).slice(0, 4).map((r) => cut(r, 10)).filter(Boolean);
  if (str(m.caption)) out.caption = cut(m.caption, LIM.caption);
  if (str(m.alt)) out.alt = cut(m.alt, 80);
  ["points", "routes", "regions", "lines", "rivers"].forEach((k) => { if (!out[k].length) delete out[k]; });
  return out;
}

/* 단계 차례를 날짜 순서로: 설명 줄(text)이 있는 단계가 모두 날짜로 시작할 때만 날짜가 이른 차례로 다시 매긴다.
   날짜 글 → 견줄 수(연·월·일). 달만 적은 날짜는 그 달의 날짜들 뒤로 본다 */
export function dateKey(text) {
  const s = str(text);
  let m = /^(\d{4})\s*(?:년|\.)\s*(?:(\d{1,2})\s*(?:월|\.)\s*(?:(\d{1,2})\s*(?:일|\.)?)?)?/.exec(s);
  if (m) return +m[1] * 10000 + (m[2] ? +m[2] * 100 + (m[3] ? +m[3] : 32) : 1300);
  m = /^(\d{1,2})\s*월\s*(?:(\d{1,2})\s*일)?/.exec(s);
  if (m && +m[1] >= 1 && +m[1] <= 12) return +m[1] * 100 + (m[2] ? +m[2] : 32);
  m = /^(\d{1,2})\.\s?(\d{1,2})\.?(?=\s|$)/.exec(s);
  if (m && +m[1] >= 1 && +m[1] <= 12 && +m[2] >= 1 && +m[2] <= 31) return +m[1] * 100 + +m[2];
  return null;
}
export function orderSteps(m, notes) {
  const all = [].concat(arr(m.regions), arr(m.points), arr(m.routes));
  const dated = {};
  let ok = true;
  all.forEach((e) => {
    if (!e.text || !(e.step > 0)) return;
    const k = dateKey(e.text);
    if (k == null || (dated[e.step] != null && dated[e.step] !== k)) ok = false; else dated[e.step] = k;
  });
  const steps = Object.keys(dated).map(Number).sort((a, b) => a - b);
  const withYear = steps.filter((s) => dated[s] >= 10000).length;
  if (!ok || steps.length < 2 || (withYear && withYear !== steps.length)) return m;
  const sorted = steps.slice().sort((a, b) => dated[a] - dated[b] || a - b);
  if (sorted.every((s, i) => s === steps[i])) return m;
  const to = {};
  sorted.forEach((s, i) => { to[s] = steps[i]; });
  const move = (list) => arr(list).map((e) => (to[e.step] != null && to[e.step] !== e.step ? { ...e, step: to[e.step] } : e));
  notes.push("- 지도: 설명 줄의 날짜 순서에 맞게 나타나는 차례를 바로잡았습니다.");
  return { ...m, regions: move(m.regions), points: move(m.points), routes: move(m.routes) };
}

/** 지명·지역 이름을 지도 엔진이 아는가. 돌려주는 함수 known(name), knownRegion(name) */
export function placeFinder(map) {
  const M = loadMaps();
  const m = isObj(map) ? map : {};
  const view = typeof m.view === "string" && M.resolveView(m.view) ? m.view : isObj(m.view) ? m.view : null;
  const baseId = (view && M.resolveView(view, { base: m.base }) || {}).base || m.base || "";
  const bases = (baseId ? [baseId] : ["korea", "world"]).map((id) => M.base(id)).filter(Boolean);
  const knownRegion = (name) => bases.some((b) => !!M.findRegion(b, name));
  const known = (name) => !!M.findPlace(name) || bases.some((b) => { const r = M.findRegion(b, name); return !!(r && r.c); });
  return { known, knownRegion, viewOk: (v) => !!M.resolveView(v) };
}

/**
 * 지도 설정 정리. 받은 값은 바꾸지 않는다.
 * @param {object} map
 * @returns {{map: object|null, notes: string[]}} map: 다듬은 설정(그릴 것이 없으면 null), notes: 교사 메모에 남길 줄
 */
export function cleanMap(map) {
  const LIM = mapLimits();
  const M = loadMaps(), m = shape(map, LIM), notes = [];
  if (typeof m.view === "string" && !M.resolveView(m.view)) delete m.view;
  const { known, knownRegion } = placeFinder(m);
  const lost = [];
  m.points = arr(m.points).filter((p) => { const ok = Array.isArray(p.at) || known(typeof p.at === "string" ? p.at : p.name); if (!ok) lost.push(p.label || p.name); return ok; });
  m.routes = arr(m.routes).filter((r) => { const bad = r.via.find((v) => typeof v === "string" && !known(v)); if (bad) lost.push("경로(" + r.via.filter((v) => typeof v === "string").join("→") + ")의 " + bad); return !bad; });
  m.regions = arr(m.regions).filter((r) => { const ok = knownRegion(r.name); if (!ok) lost.push(r.name); return ok; });
  if (lost.length) notes.push("- 지도: 위치를 확인하지 못해 지도에서 뺀 곳 — " + lost.join(", ") + " (지명을 고치거나 경도·위도를 적으면 다시 넣을 수 있습니다)");
  const over = (list, n, what) => {
    if (list.length <= n) return list;
    notes.push("- 지도: " + what + "이(가) 많아 " + n + "개만 그렸습니다. 남은 것 — " + list.slice(n).map((e) => e.label || e.name || arr(e.via).filter((v) => typeof v === "string").join("→")).join(", "));
    return list.slice(0, n);
  };
  m.points = over(m.points, LIM.points, "위치");
  m.routes = over(m.routes, LIM.routes, "경로");
  m.regions = over(m.regions, LIM.regions, "지역");
  m.points = m.points.map((p) => {
    if (typeof p.label !== "string" || p.label.length <= LIM.label) return p;
    notes.push("- 지도 이름표(" + (p.name || "위치") + "): " + p.label);
    const q = { ...p }; delete q.label; if (!q.name) q.label = p.label.slice(0, LIM.label);
    return q;
  });
  ["points", "routes", "regions"].forEach((k) => { if (!m[k].length) delete m[k]; });
  if (!m.points && !m.routes && !m.regions) return { map: null, notes };
  const ordered = orderSteps(m, notes);
  ["points", "routes", "regions"].forEach((k) => { if (!arr(ordered[k]).length) delete ordered[k]; });
  return { map: ordered, notes };
}

/** 지도 옆 목록에 나올 줄(설명 text) */
export function textsOf(map) {
  const m = isObj(map) ? map : {};
  return [].concat(arr(m.regions), arr(m.points), arr(m.routes)).map((e) => str(e && e.text)).filter(Boolean);
}

/** 지도 엔진이 그려 보며 낸 알림(없는 지명, 겹치는 이름표 등) */
export function mapWarnings(map, opts) {
  try { return arr(loadMaps().check(map, opts || { w: 820, h: 520, mode: "static" })); } catch (e) { return ["지도를 그려 보지 못했습니다: " + e.message]; }
}
