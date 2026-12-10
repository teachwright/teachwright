/* 시네마틱 연출 검사. 값 규칙의 원본은 engine/cine/cine-model.js(CineModel)이고, 여기서는 그 함수로 덱을 재 보고 알린다.
   Teachpod 는 앱 화면의 "연출: 시네마틱" 선택(req.cinema)으로 deck.cine 을 켰다. Teachwright 는 덱 JSON 의 cine 칸으로 켠다(기본 꺼짐).
   설명: docs/schema.md "시네마틱 연출". */
import { loadEngine } from "./engine.js";

const isObj = (v) => !!v && typeof v === "object" && !Array.isArray(v);
const model = () => loadEngine().CineModel;

/** 장면 효과 이름 목록 */
export function sceneNames() { return Object.keys(model().SCENE); }
/** 덱이 시네마틱을 켰는가 (cine: true 또는 cine.on === true) */
export function cineOn(deck) { const c = model().cleanDeckCine(deck && deck.cine); return !!(c && c.on); }

/** deck.cine 칸 검사 → 오류 글 목록 */
export function deckCineErrors(c) {
  if (c == null || c === true || c === false) return [];
  if (!isObj(c)) return ["cine은 { \"on\": true, \"mood\": \"soft\"|\"off\", \"auto\": false } 꼴이어야 합니다."];
  const out = [];
  if (c.on != null && typeof c.on !== "boolean") out.push("cine.on은 true나 false여야 합니다.");
  if (c.mood != null && !["soft", "off"].includes(c.mood)) out.push("cine.mood는 \"soft\"(분위기 표시) 또는 \"off\"여야 합니다.");
  if (c.auto != null && typeof c.auto !== "boolean") out.push("cine.auto는 true나 false여야 합니다.");
  return out;
}

/**
 * 장면의 anim 속 시네마틱 칸 검사.
 * @param {object} s 장면
 * @param {boolean} on 덱이 시네마틱을 켰는가
 * @param {(m:string)=>void} e 오류
 * @param {(m:string)=>void} w 알림
 */
export function slideCineCheck(s, on, e, w) {
  const M = model(), a = s.anim;
  if (!isObj(a)) return;
  const used = M.CINE_KEYS.filter((k) => a[k] != null);
  if (!used.length) return;
  if (!on) { w("anim의 시네마틱 칸(" + used.join(", ") + ")은 덱에 \"cine\": {\"on\": true}가 없어 무시됩니다(시네마틱은 기본 꺼짐)."); return; }
  const pic = M.slideHasPic(s) || (isObj(s.image) && typeof s.image.src === "string" && !!s.image.src);
  const ctx = { hasPic: pic, type: s.type };
  if (a.scene != null) {
    const sc = a.scene;
    if (!isObj(sc) || !M.SCENE[sc.name]) e("anim.scene.name \"" + (isObj(sc) ? sc.name : sc) + "\"는 없는 장면 효과입니다. 'teachwright-slides schema' 의 시네마틱 효과 표에서 고르세요.");
    else {
      const def = M.SCENE[sc.name];
      if (def.need === "pic" && !pic) w("anim.scene \"" + sc.name + "\"는 사진(image.src)이 있는 장면에만 그려집니다.");
      else if (!M.cleanScene(sc, ctx)) w("anim.scene \"" + sc.name + "\"의 재료가 모자라거나 맞지 않아 그리지 않습니다. 필요한 재료: " + fieldList(def.f) + ".");
      else if (M.needsSlot(sc.name) && M.noPanel(s.type)) w("표지·장 표지·마무리·kinetic 장면에는 화면을 덮는 효과 \"" + sc.name + "\"를 그리지 않습니다" + (sc.name === "letters" ? "(제목 글자 흐림 blurText로 바뀝니다)." : "."));
    }
  }
  if (a.picMood != null && !pic) w("anim.picMood(사진 분위기)는 사진이 있는 장면에만 쓰입니다.");
  if (Array.isArray(a.picMood) && a.picMood.some((v) => !M.MOODS.includes(v))) w("anim.picMood 값은 " + M.MOODS.map((m) => "\"" + m + "\"").join("|") + " 가운데 하나여야 합니다(모르는 값은 무시).");
  if (a.stamp != null && !(isObj(a.stamp) && typeof a.stamp.t === "string" && a.stamp.t.trim())) e("anim.stamp는 {t: 결론 한 마디(8자), s: 클릭 차례} 꼴이어야 합니다.");
  else if (isObj(a.stamp) && [...a.stamp.t].length > 8) w("anim.stamp.t가 " + [...a.stamp.t].length + "자입니다(8자까지만 보입니다).");
  if (a.focus != null && !Array.isArray(a.focus)) e("anim.focus는 [{s: 클릭 차례, keep: [요소 번호]}] 배열이어야 합니다.");
  if (a.until != null && !Array.isArray(a.until)) e("anim.until은 요소마다 몇 번째 클릭까지 보일지 적은 수 배열이어야 합니다.");
  if (a.quiet === true && (a.scene || a.stamp || a.picMood)) w("anim.quiet(무거운 내용)이면 장면 효과·도장·사진 분위기는 그리지 않습니다.");
}

function fieldList(f) {
  return Object.keys(f).filter((k) => f[k].t !== "p").map((k) => k + (f[k].req ? "(필수)" : "")).join(", ") || "없음";
}

/** schema 문서용 효과 표 ("이름 — 효과 (뜻) {재료}") */
export function effectTable() { return model().ruleTable(); }
