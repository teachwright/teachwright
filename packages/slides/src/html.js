/* 덱 JSON → 열어 볼 수 있는 HTML 한 파일 (발표 넘기기 포함, 인터넷 없이 열림).
   Teachpod server/export.js 의 buildHTML 을 바탕으로 했다. 장면 배치는 DOM 측정이 필요하므로
   Node에서 그리지 않고, 엔진 JS를 파일 안에 넣어 보는 사람의 브라우저가 그린다. */
import path from "node:path";
import { engineText } from "./engine.js";
import { DEFAULT_DESIGN, resolveDesign, familyDef, themeFonts, isDesign, suggestDesigns } from "./designs.js";
import { planFonts, fontFaceCss, swapScript } from "./fonts.js";
import { inlineImages } from "./images.js";
import { studentCopy } from "./student.js";

export const GENERATOR = "Teachwright slides";

const LT_ESC = String.fromCharCode(92) + "u003c";
/** <script> 안에 넣어도 안전한 JSON */
function jsonScript(obj) {
  return JSON.stringify(obj).split("<").join(LT_ESC).split(String.fromCharCode(8232)).join("\\u2028").split(String.fromCharCode(8233)).join("\\u2029");
}
function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

const hasType = (deck, t) => (deck.slides || []).some((s) => s && s.type === t);
/* 움직이는 그림(image.sim, free 의 sim 요소)을 쓰는 덱인가 */
function hasSim(deck) {
  return JSON.stringify(deck.slides || []).includes("\"sim\":{");
}

/** 그리기 전에 엔진이 기대하는 최소 꼴로 맞춘다(새 덱을 돌려준다): 장면 id, 장 번호, 장 목록 */
export function prepareDeck(deck) {
  const chapters = Array.isArray(deck.chapters) && deck.chapters.length ? deck.chapters.map(String) : [""];
  const slides = (deck.slides || []).map((s, i) => {
    const o = { ...s };
    if (typeof o.id !== "string" || !/^[\w-]{1,40}$/.test(o.id)) o.id = "s" + (i + 1);
    const ch = Number.isInteger(+o.ch) ? +o.ch : 0;
    o.ch = Math.max(0, Math.min(ch, chapters.length - 1));
    return o;
  });
  return { ...deck, id: typeof deck.id === "string" && deck.id ? deck.id : "teachwright-deck", chapters, slides };
}

/**
 * @param {object} deck 덱 JSON
 * @param {{design?:string, fonts?:"embed"|"none", student?:boolean, baseDir?:string}} [opts]
 * @returns {{html:string, warnings:string[], design:string, fontKeys:string[], swaps:Record<string,string>}}
 */
export function buildHtml(deck, opts = {}) {
  const warnings = [];
  const design = opts.design || deck.theme || DEFAULT_DESIGN;
  if (!isDesign(design)) {
    throw new Error("모르는 디자인입니다: " + design + " (비슷한 것: " + suggestDesigns(design).join(", ") + "). 'teachwright-slides designs'로 목록을 보세요.");
  }
  const theme = resolveDesign(design);
  const base = prepareDeck({ ...deck, theme: design });
  const d = inlineImages(opts.student ? studentCopy(base) : base, opts.baseDir || process.cwd(), warnings);
  if (hasType(d, "map") || JSON.stringify(d.slides).includes("\"map\":{")) warnings.push("지도(map)는 이 버전에서 그리지 않습니다. 지도 자리에 '지도를 그리지 못했습니다'가 보입니다.");
  if (hasType(d, "embed")) warnings.push("영상·웹(embed) 장면은 인터넷에 연결돼야 보입니다.");

  const fam = familyDef(theme);
  const fontMode = opts.fonts || "embed";
  const plan = planFonts(d, themeFonts(theme));
  const fontCss = fontMode === "none" ? "" : fontFaceCss(plan.keys);
  const free = hasType(d, "free");

  const css = ["deck.css", "deck-types.css"].concat(free ? ["free.css", "free-lesson.css"] : [], ["player.css"]).map(engineText).join("\n");
  const js = [
    engineText("families/kit.js"),
    fam ? "var DeckFamilies=[" + jsonScript(fam) + "];" : "",
    engineText("themes.js"),
    fontMode === "none" ? "" : swapScript(plan.swaps),
    hasSim(d) ? engineText("sims.js") : "",
    engineText("design-rules.js"),
    engineText("compose.js"),
    engineText("layout.js"),
    free ? ["free-lesson.js", "free-model.js", "free-parts.js", "free.js"].map(engineText).join("\n") : "",
    engineText("render.js"),
    engineText("player.js")
  ].filter(Boolean).join("\n");

  const html = "<!doctype html>\n<html lang=\"ko\"><head><meta charset=\"utf-8\">\n" +
    "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1,viewport-fit=cover\">\n" +
    "<meta name=\"generator\" content=\"" + esc(GENERATOR) + "\">\n" +
    "<meta name=\"deck-design\" content=\"" + esc(design) + "\">\n" +
    "<title>" + esc(d.title || "슬라이드") + (opts.student ? " (학생용)" : "") + "</title>\n" +
    (fontCss ? "<style id=\"deck-fonts\">\n" + fontCss + "\n</style>\n" : "") +
    "<style>\n" + css + "\n</style>\n</head><body>\n<div id=\"app\"></div>\n" +
    "<script>\n" + js + "\n</script>\n" +
    "<script type=\"application/json\" id=\"deck-data\">" + jsonScript(d) + "</script>\n" +
    "<script>\nvar DECK=JSON.parse(document.getElementById('deck-data').textContent);\nvar THEME=" + jsonScript(theme) + ";\n" +
    "DeckPlayer.mount(document.getElementById('app'),DECK,THEME," + JSON.stringify({ student: !!opts.student }) + ");\n</script>\n" +
    "<!-- Teachwright slides로 만든 파일입니다. 크롬이나 엣지로 여세요. 방향키·스페이스로 넘기고, 글꼴이 파일 안에 들어 있어 인터넷 없이도 같은 모양으로 보입니다. -->\n" +
    "</body></html>\n";
  return { html, warnings, design, fontKeys: fontMode === "none" ? [] : plan.keys, swaps: plan.swaps };
}

/** 덱 파일 경로 기준 폴더 */
export function deckDir(file) { return path.dirname(path.resolve(file)); }
