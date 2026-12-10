/* 엔진 파일 읽기와 Node 안에서 엔진 싣기.
   engine/ 의 파일은 브라우저용 스크립트(전역 객체에 Deck* 를 단다)다. HTML에 글 그대로 넣고,
   Node에서 쓸 때(디자인 목록, 검사, 시험)는 node:vm 의 따로 떨어진 전역에 싣는다. DOM은 흉내 내지 않는다. */
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const ENGINE_DIR = path.join(HERE, "..", "engine");

const cache = new Map();
/** 엔진 파일 하나의 글 (engine/ 기준 상대 경로) */
export function engineText(rel) {
  if (!cache.has(rel)) cache.set(rel, fs.readFileSync(path.join(ENGINE_DIR, rel), "utf8"));
  return cache.get(rel);
}

/** 디자인 묶음 파일 이름들 (pack-01.js …) */
export function packFiles() {
  return fs.readdirSync(path.join(ENGINE_DIR, "families"))
    .filter((n) => /^pack-\d+\.js$/.test(n))
    .sort()
    .map((n) => "families/" + n);
}

/* 시네마틱 장면 효과 묶음 (engine/cine/fx-<묶음>.js · .css) */
export const CINE_FX = ["text", "number", "space", "time", "photo", "mood", "class"];
/** 시네마틱 스크립트 (HTML에 넣는 차례: 모델 → 그리기 도우미 → 효과 → 발표 움직임) */
export const CINE_JS = ["cine/cine-model.js", "cine/cine-render.js", ...CINE_FX.map((g) => "cine/fx-" + g + ".js"), "cine/cine-run.js"];
export const CINE_CSS = ["cine/cine.css", "cine/cine-mood.css", ...CINE_FX.map((g) => "cine/fx-" + g + ".css")];
/** 지도 스크립트. 한반도 지도만 쓰면 세계 바탕 자료(world.js)는 넣지 않는다 */
export function mapFiles(koreaOnly) {
  return ["map-data/korea.js", "map-data/places.js"].concat(koreaOnly ? [] : ["map-data/world.js"], ["maps-names.js", "maps.js", "maps-draw.js"]);
}

/* Node 안에서 실을 차례. 시네마틱 발표 움직임(cine-run.js)은 DOM 이 필요해 싣지 않는다. 지도는 loadMaps() 로 필요할 때만 */
const NODE_ORDER = () => ["families/kit.js", ...packFiles(), "themes.js", "catalog.js", "design-rules.js", "compose.js",
  "layout.js", "sims.js", ...CINE_JS.filter((f) => f !== "cine/cine-run.js"), "free-lesson.js", "free-model.js", "free-parts.js", "free.js", "render.js"];

let shared = null;
/** 엔진을 실은 vm 전역 (DeckThemes, DeckCatalog, DeckRender, DeckRules, CineModel …). 한 번만 싣고 다시 쓴다 */
export function loadEngine() {
  if (shared) return shared;
  const ctx = vm.createContext({ console });
  /* sims.js 는 window 를 바로 쓴다: 같은 전역을 window 로도 부르게 한다 (document 는 만들지 않는다) */
  vm.runInContext("var window = this;", ctx);
  for (const rel of NODE_ORDER()) {
    vm.runInContext(engineText(rel), ctx, { filename: "engine/" + rel });
  }
  shared = ctx;
  return ctx;
}

let mapsLoaded = false;
/** 지도 엔진(TeachwrightMaps)과 바탕 자료(약 220KB)를 같은 vm 전역에 싣고 돌려준다. 지도를 쓰는 덱을 다룰 때만 부른다 */
export function loadMaps() {
  const ctx = loadEngine();
  if (!mapsLoaded) {
    for (const rel of mapFiles(false)) vm.runInContext(engineText(rel), ctx, { filename: "engine/" + rel });
    mapsLoaded = true;
  }
  if (!ctx.TeachwrightMaps || !ctx.TeachwrightMaps.render) throw new Error("지도 엔진을 읽지 못했습니다");
  return ctx.TeachwrightMaps;
}
