/**
 * 글 속 {{수식}} 을 한글 수식 개체로. shared/scripts/make_hwpx_equation.py 의 split_equations·equation_width·
 * equation_xml 을 그대로 옮겼다 (수업지도안 JS 판이 쓴다). 너비 어림값까지 파이썬과 같아야 한글에서 같은 모양이 된다.
 */
import { escapeXml } from './form.js';

const HANGUL = /[가-힣]/u;
const GREEK_NAMES = ['alpha', 'beta', 'gamma', 'delta', 'epsilon', 'varepsilon', 'zeta', 'eta', 'theta', 'vartheta',
  'iota', 'kappa', 'lambda', 'mu', 'nu', 'xi', 'omicron', 'pi', 'rho', 'sigma', 'tau', 'upsilon',
  'phi', 'varphi', 'chi', 'psi', 'omega', 'inf'];
const EQUATION_BASE_UNIT = 1100;
const EQUATION_CHAR_WIDTH = 600;
const EQUATION_HEIGHT = 1300;
const FRACTION_HEIGHT = 2500;
const EQUATION_MARGIN = 56;
const DEFAULT_COLOR = '#000000';

function closingIndex(value: string, start: number): number | null {
  let depth = 0;
  for (let index = start; index < value.length; index += 1) {
    const ch = value[index];
    if (ch === '\n') return null;
    if (ch === '{') depth += 1;
    else if (ch === '}') {
      if (depth) depth -= 1;
      else if (value.slice(index + 1, index + 2) === '}') return index;
    }
  }
  const lineEnd = value.indexOf('\n', start);
  const first = value.indexOf('}}', start);
  return first !== -1 && (lineEnd === -1 || first < lineEnd) ? first : null;
}

/** {{수식}} 의 (시작, 끝, 안쪽 글) 목록. 한 줄 안이고 비어 있지 않으며 한글이 없을 때만 수식이다. */
export function equationSpans(value: string): [number, number, string][] {
  const spans: [number, number, string][] = [];
  let position = 0;
  for (;;) {
    const start = value.indexOf('{{', position);
    if (start === -1) return spans;
    const end = closingIndex(value, start + 2);
    const content = end !== null ? value.slice(start + 2, end) : '';
    if (end === null || !content.trim() || HANGUL.test(content)) {
      position = start + 1;
      continue;
    }
    spans.push([start, end + 2, content]);
    position = end + 2;
  }
}

/** 글을 (조각, 수식인지) 목록으로 나눈다. 빈 글 조각은 뺀다. */
export function splitEquations(value: string): [string, boolean][] {
  const pieces: [string, boolean][] = [];
  let position = 0;
  for (const [start, end, content] of equationSpans(value)) {
    pieces.push([value.slice(position, start), false]);
    pieces.push([content, true]);
    position = end;
  }
  pieces.push([value.slice(position), false]);
  return pieces.filter(([part]) => part);
}

const EQ_TOKEN = /[A-Za-z]+|\d+(?:\.\d+)?|\S/gu;
const EQ_WORDS: Record<string, number> = { LEQ: 1050, GEQ: 1050, NEQ: 1050, leq: 1050, geq: 1050, times: 1120, cdot: 700,
  inf: 900, INF: 900, le: 1050, ge: 1050, pm: 1120, therefore: 900, because: 900 };
const EQ_ROMAN = new Set(['sin', 'cos', 'tan', 'log', 'ln', 'lim', 'max', 'min', 'sum', 'int', 'exp', 'det']);
const EQ_STYLES = new Set(['bold', 'it', 'rm']);
const EQ_SPACE: Record<string, number> = { '`': 250, '~': 500 };
const EQ_SYMBOLS: Record<string, number> = { '×': 1120, '÷': 1120, '±': 1120, '≤': 1050, '≥': 1050, '≠': 1050, '→': 1200, '∞': 900, '°': 400,
  '+': 1120, '-': 1120, '=': 1200, '<': 1200, '>': 1200, '(': 420, ')': 420, '[': 420, ']': 420,
  ',': 500, '|': 400, '.': 300, ':': 400, '!': 400 };
const EQ_DIGIT = 525;
const EQ_LOWER = 620;
const EQ_UPPER = 780;
const EQ_OTHER = 650;
const SCRIPT_RATIO = 0.7;
const FRACTION_PAD = 450;
const SQRT_EXTRA = 800;
const WIDTH_SAFETY = 1.03;

/** 파이썬 str.isupper(): 대소문자가 있는 글자가 하나 이상이고 모두 대문자. */
const isUpper = (value: string): boolean => value === value.toUpperCase() && value !== value.toLowerCase();
/** 파이썬 str.isdigit() 의 첫 글자 판단 (위·아래 첨자 숫자, 동그라미 숫자도 숫자로 본다). */
const isDigit = (ch: string): boolean => /^[\p{Nd}²³¹⁰⁴-⁹₀-₉①-⑨⓵-⓽❶-❾➀-➈➊-➒]/u.test(ch);
const isAlpha = (ch: string): boolean => /^\p{L}/u.test(ch);
const sum = (values: readonly number[]): number => values.reduce((a, b) => a + b, 0);

function tokenWidth(token: string): number {
  const word = EQ_WORDS[token];
  if (word !== undefined) return word;
  if (EQ_ROMAN.has(token)) return 500 * Array.from(token).length;
  if (GREEK_NAMES.includes(token) || GREEK_NAMES.includes(token.toLowerCase())) return isUpper(token) ? EQ_UPPER : EQ_LOWER;
  const first = Array.from(token)[0] ?? '';
  if (isDigit(first)) return EQ_DIGIT * Array.from(token.replace(/\./g, '')).length + (token.includes('.') ? (EQ_SYMBOLS['.'] ?? 0) : 0);
  if (isAlpha(first)) return sum(Array.from(token, (ch) => (isUpper(ch) ? EQ_UPPER : EQ_LOWER)));
  return EQ_SYMBOLS[token] ?? EQ_SPACE[token] ?? EQ_OTHER;
}

function oneItem(tokens: string[], index: number): [number, number] {
  if (index >= tokens.length) return [0, index];
  if (tokens[index] === '{') {
    const [inner, next] = widthItems(tokens, index + 1, true);
    return [sum(inner), next];
  }
  return [tokenWidth(tokens[index] ?? ''), index + 1];
}

function widthItems(tokens: string[], start: number, nested = false): [number[], number] {
  const items: number[] = [];
  let index = start;
  while (index < tokens.length) {
    const token = tokens[index] ?? '';
    index += 1;
    if (token === '}') {
      if (nested) break;
      continue;
    }
    if (EQ_STYLES.has(token)) continue;
    if (token === '{') {
      const [inner, next] = widthItems(tokens, index, true);
      items.push(sum(inner));
      index = next;
    } else if (token === 'over' && items.length) {
      const [following, next] = oneItem(tokens, index);
      items[items.length - 1] = Math.max(items[items.length - 1] ?? 0, following) + FRACTION_PAD;
      index = next;
    } else if (token === '^' || token === '_') {
      const [following, next] = oneItem(tokens, index);
      items.push(following * SCRIPT_RATIO);
      index = next;
    } else if (token === 'sqrt') {
      const [following, next] = oneItem(tokens, index);
      items.push(following + SQRT_EXTRA);
      index = next;
    } else {
      items.push(tokenWidth(token));
    }
  }
  return [items, index];
}

/** 파이썬 round(): 딱 반이면 짝수 쪽으로. */
export function roundHalfEven(value: number): number {
  const floor = Math.floor(value);
  const diff = value - floor;
  if (diff > 0.5) return floor + 1;
  if (diff < 0.5) return floor;
  return floor % 2 === 0 ? floor : floor + 1;
}

/** 수식 너비 어림 (HWPUNIT). 한글 2024 는 열 때 다시 재지 않으므로 파이썬과 같은 값을 쓴다. */
export function equationWidth(script: string, baseUnit = EQUATION_BASE_UNIT): number {
  const [items] = widthItems(script.match(EQ_TOKEN) ?? [], 0);
  return Math.max(roundHalfEven((sum(items) * WIDTH_SAFETY * baseUnit) / 1000), Math.floor((EQUATION_CHAR_WIDTH * baseUnit) / 1000));
}

/** 글자처럼 취급하는(treatAsChar) 한글 수식 개체. */
export function equationXml(equationId: number, script: string, color = DEFAULT_COLOR, bold = false, baseUnit = EQUATION_BASE_UNIT): string {
  const width = equationWidth(script, baseUnit);
  const height = /\bover\b/.test(script) ? FRACTION_HEIGHT : EQUATION_HEIGHT;
  const body = bold ? `bold {${script}}` : script;
  return `<hp:equation id="${equationId}" zOrder="0" numberingType="EQUATION" textWrap="TOP_AND_BOTTOM" `
    + 'textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" version="Equation Version 60" baseLine="66" '
    + `textColor="${color}" baseUnit="${baseUnit}" lineMode="CHAR" font="HancomEQN">`
    + `<hp:sz width="${width}" widthRelTo="ABSOLUTE" height="${height}" heightRelTo="ABSOLUTE" protect="0"/>`
    + '<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
    + 'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
    + `<hp:outMargin left="${EQUATION_MARGIN}" right="${EQUATION_MARGIN}" top="0" bottom="0"/>`
    + `<hp:shapeComment>수식입니다.</hp:shapeComment><hp:script>${escapeXml(body)}</hp:script></hp:equation>`;
}
