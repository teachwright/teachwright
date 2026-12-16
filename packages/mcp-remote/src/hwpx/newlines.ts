/**
 * 줄바꿈 대신 들어온 글자 "\n"(역슬래시와 n)을 진짜 줄바꿈으로 바꾼다 (Gemini 웹 호환 시험, 2026-12-15).
 * 수식 {{ }}, 함수에 넣은 코드 글 ("…\n"), 따옴표 바로 앞, LaTeX 명령(\nu, \neq)은 그대로 둔다.
 * shared/scripts/make_hwpx_text.py 의 real_newlines 와 같은 규칙이고, 같은 자료로 시험한다.
 */
const TYPED_NEWLINE = /\{\{.*?\}\}|\(["'][^"'\n]*["']|\\(?:r\\)?n(?!["']|(?:u|e|eq|i|ot|otin|eg|abla|mid|ewline)(?![A-Za-z]))/g;
const MAX_DEPTH = 64;

export function realNewlines(value: unknown, depth = 0): unknown {
  if (typeof value === 'string') return value.includes('\\n') ? value.replace(TYPED_NEWLINE, (found) => (found.startsWith('\\') ? '\n' : found)) : value;
  if (depth >= MAX_DEPTH || typeof value !== 'object' || value === null) return value;
  if (Array.isArray(value)) return value.map((item) => realNewlines(item, depth + 1));
  return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, realNewlines(item, depth + 1)]));
}
