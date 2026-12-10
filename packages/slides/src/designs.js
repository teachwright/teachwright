/* 디자인(테마) 목록과 id → 테마 객체.
   - 기본 테마: classroom, archive, board … (engine/themes.js BUILTIN)
   - 디자인 묶음: "fm-<분류>-<번호>-c<색 번호>" (engine/families/pack-*.js, 색마다 하나씩, 약 980개)
   - 옛 id "v-<분류>-<색><틀>" 도 읽는다(목록에는 없다) */
import { loadEngine } from "./engine.js";

export const DEFAULT_DESIGN = "classroom";

/**
 * 고를 수 있는 디자인 목록
 * @returns {{id:string,name:string,group:string,groupLabel:string,sub:string,subLabel:string,family:string,desc:string,builtin:boolean}[]}
 */
export function listDesigns() {
  const E = loadEngine();
  const C = E.DeckCatalog, T = E.DeckThemes;
  const groupLabel = Object.fromEntries(C.GROUPS.map((g) => [g.key, g.label]));
  const builtin = T.BUILTIN.filter((b) => !C.HIDDEN_BUILTIN[b.id]).map((b) => ({
    id: b.id, name: b.name, group: "basic", groupLabel: groupLabel.basic || "기본", sub: "", subLabel: "",
    family: b.id, desc: b.desc || "", builtin: true
  }));
  const fams = C.list().map((m) => ({
    id: m.id, name: m.name, group: m.group, groupLabel: groupLabel[m.group] || m.group, sub: m.sub || "", subLabel: m.subLabel || "",
    family: m.family || m.base, desc: m.desc || "", builtin: false
  }));
  return [...builtin, ...fams];
}

/** id가 그릴 수 있는 디자인인가 */
export function isDesign(id) {
  const E = loadEngine();
  if (typeof id !== "string" || !id) return false;
  return E.DeckThemes.BUILTIN.some((b) => b.id === id) || E.DeckCatalog.isCatalog(id);
}

/**
 * 디자인 id → player.js 가 받는 테마 객체 ({id} 또는 {id, base, vars, fonts})
 * @param {string} id
 * @returns {object|null} 모르는 id면 null
 */
export function resolveDesign(id) {
  const E = loadEngine();
  if (E.DeckThemes.BUILTIN.some((b) => b.id === id)) return { id };
  const t = E.DeckCatalog.get(id);
  return t ? JSON.parse(JSON.stringify(t)) : null;
}

/** 디자인 묶음 정의(HTML에 하나만 넣는다). 기본 테마면 null */
export function familyDef(theme) {
  if (!theme || !theme.base) return null;
  const f = loadEngine().DeckCatalog.family(theme.base);
  return f ? JSON.parse(JSON.stringify(f)) : null;
}

/** 이 테마가 쓰는 글꼴 열쇠 { display, body } */
export function themeFonts(theme) {
  const T = loadEngine().DeckThemes;
  const base = T.byId((theme && (theme.base || theme.id)) || DEFAULT_DESIGN);
  return Object.assign({}, base.fonts || {}, (theme && theme.fonts) || {});
}

/** 비슷한 id 몇 개 (모르는 id를 받았을 때 안내용) */
export function suggestDesigns(id, max = 5) {
  const want = String(id || "").toLowerCase();
  const all = listDesigns();
  const prefix = want.replace(/-c\d$/, "");
  const hits = all.filter((d) => d.id.startsWith(prefix) || d.id.includes(want) || d.name.includes(id));
  return (hits.length ? hits : all.filter((d) => d.builtin)).slice(0, max).map((d) => d.id);
}
