/* 덱 속 그림 주소를 HTML 한 파일에 넣는다.
   - 컴퓨터 안 그림 파일(덱 JSON 기준 상대 경로 또는 절대 경로) → data: 주소로 넣는다.
   - http(s) 주소는 그대로 둔다(보는 사람의 컴퓨터가 인터넷에 연결돼야 보인다) → 알림을 남긴다.
   그림 칸은 이름이 src 인 칸 가운데 그림 파일 확장자로 끝나는 값만 본다
   (장면의 src 칸은 "교과서 104쪽" 같은 근거 줄이라 건드리지 않는다). */
import fs from "node:fs";
import path from "node:path";

const MIME = { png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", webp: "image/webp", gif: "image/gif", svg: "image/svg+xml" };
const IMG_EXT = /\.(png|jpe?g|webp|gif|svg)$/i;
export const IMAGE_MAX_BYTES = 20 * 1024 * 1024;

/**
 * @param {unknown} value 덱(또는 그 일부)
 * @param {string} baseDir 상대 경로의 기준 폴더
 * @param {string[]} warnings 알림을 더할 배열
 * @returns {unknown} 그림을 넣은 새 값 (원래 값은 바꾸지 않는다)
 */
export function inlineImages(value, baseDir, warnings) {
  const walk = (v, key) => {
    /* src2: 시네마틱 사진 효과(before·after, compare 류)의 두 번째 사진 */
    if (typeof v === "string") return key === "src" || key === "src2" ? one(v) : v;
    if (Array.isArray(v)) return v.map((x) => walk(x, ""));
    if (v && typeof v === "object") {
      const out = {};
      for (const k of Object.keys(v)) out[k] = walk(v[k], k);
      return out;
    }
    return v;
  };
  const one = (src) => {
    if (/^data:/i.test(src)) return src;
    if (/^https?:\/\//i.test(src)) {
      warnings.push("인터넷 주소 그림은 인터넷에 연결돼야 보입니다: " + src);
      return src;
    }
    if (!IMG_EXT.test(src)) return src;
    const file = path.resolve(baseDir, src);
    if (!fs.existsSync(file)) { warnings.push("그림 파일이 없어 빼고 그렸습니다: " + src); return ""; }
    const size = fs.statSync(file).size;
    if (size > IMAGE_MAX_BYTES) { warnings.push("그림 파일이 너무 커서(20MB 초과) 빼고 그렸습니다: " + src); return ""; }
    const ext = path.extname(file).slice(1).toLowerCase();
    return "data:" + MIME[ext] + ";base64," + fs.readFileSync(file).toString("base64");
  };
  return walk(value, "");
}
