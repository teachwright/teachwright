/* 글꼴: 패키지에 넣은 글꼴(fonts/)을 HTML 안에 @font-face(data 주소)로 넣는다.
   넣지 않은 글꼴을 쓰는 디자인은, 그 글꼴이 PC에 있으면 그것으로, 없으면 아래 SUBSTITUTE 의 넣은 글꼴로 보인다.
   글꼴 파일은 자르지(서브셋) 않고 통째로 넣는다(OFL 수정본이 되지 않게, 외부 도구 없이). */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const FONTS_DIR = path.join(HERE, "..", "fonts");

let manifest = null;
/** fonts/fonts.json: [{ key, family, license, files:[{file, format, weight, style}] }] */
export function bundledFonts() {
  if (!manifest) manifest = JSON.parse(fs.readFileSync(path.join(FONTS_DIR, "fonts.json"), "utf8"));
  return manifest;
}
const byKey = (k) => bundledFonts().find((f) => f.key === k) || null;

/* 넣지 않은 글꼴 → 대신 쓸 넣은 글꼴 (모양이 가까운 것) */
export const SUBSTITUTE = {
  noto: "pretendard", malgun: "pretendard", nanumgothic: "pretendard", gothica1: "pretendard", jejugothic: "pretendard", dotum: "pretendard",
  gowunbatang: "myeongjo", kopubbatang: "myeongjo", batang: "myeongjo", gungsuh: "myeongjo", songmyung: "myeongjo", diphylleia: "hahmlet", grandifloraone: "hahmlet",
  gaegu: "singleday", nanumpenscript: "singleday", poorstory: "singleday", cutefont: "singleday", nanumbrushscript: "singleday",
  yeonsung: "singleday", eastseadokdo: "singleday", dokdo: "singleday", kiranghaerang: "singleday", dongle: "jua",
  bagelfatone: "blackhan", gasoekone: "blackhan", jejuhallasan: "blackhan", nanumgothiccoding: "plexmono"
};

/* 발표 화면의 단추·메모 글꼴(player.css)과 자료 읽기 장면(source)의 명조 */
const ALWAYS = ["pretendard"];

/**
 * 덱과 테마에 필요한 글꼴 열쇠(넣은 글꼴만)와, 대신 쓰기 표
 * @param {object} deck
 * @param {{display?:string, body?:string}} fonts 테마 글꼴 열쇠
 * @returns {{keys:string[], swaps:Record<string,string>}} swaps: 넣지 않은 열쇠 → 대신 쓸 넣은 열쇠
 */
export function planFonts(deck, fonts) {
  const want = new Set(ALWAYS);
  if (fonts.display) want.add(fonts.display);
  if (fonts.body) want.add(fonts.body);
  if ((deck.slides || []).some((s) => s && s.type === "source")) want.add("myeongjo");
  const keys = new Set(), swaps = {};
  for (const k of want) {
    if (byKey(k)) { keys.add(k); continue; }
    const sub = SUBSTITUTE[k] || "pretendard";
    swaps[k] = sub;
    keys.add(sub);
  }
  return { keys: [...keys], swaps };
}

/** 넣은 글꼴의 @font-face CSS (파일을 base64로) */
export function fontFaceCss(keys) {
  const rules = [];
  for (const k of keys) {
    const f = byKey(k);
    if (!f) continue;
    for (const file of f.files) {
      const data = fs.readFileSync(path.join(FONTS_DIR, file.file)).toString("base64");
      const mime = file.format === "woff2" ? "font/woff2" : "font/woff";
      rules.push("@font-face{font-family:\"" + f.family + "\";font-style:" + (file.style || "normal") + ";font-weight:" + file.weight +
        ";font-display:swap;src:url(data:" + mime + ";base64," + data + ") format(\"" + file.format + "\")}");
    }
  }
  return rules.join("\n");
}

/** themes.js 의 글꼴 표(DeckThemes.FONTS)에 대신 쓸 글꼴 이름을 끼워 넣는 작은 스크립트.
    "원래 글꼴, 대신 쓸 글꼴, 나머지…" 차례가 되어 PC에 원래 글꼴이 있으면 그것을 쓴다 */
export function swapScript(swaps) {
  const table = {};
  for (const [k, sub] of Object.entries(swaps)) { const f = byKey(sub); if (f) table[k] = "\"" + f.family + "\""; }
  if (!Object.keys(table).length) return "";
  return "(function(F,M){Object.keys(M).forEach(function(k){if(!F[k])return;var i=F[k].indexOf(',');F[k]=i<0?F[k]+','+M[k]:F[k].slice(0,i+1)+M[k]+','+F[k].slice(i+1);});})(DeckThemes.FONTS," + JSON.stringify(table) + ");";
}
