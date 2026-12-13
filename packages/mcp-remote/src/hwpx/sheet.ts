/**
 * 시험지 용지(page "sheet")의 본문을 만든다. 평가 문항 도구(exam.ts)가 쓴다.
 *
 * shared/scripts/make_hwpx.py 의 SectionWriter 가운데 문제지에 쓰는 부분(표·합친 칸·답 칸·소제목·문단, 문두 stem·
 * 선지 choices·자료 상자 box, 2단 나누기, 쪽 번호 꼬리말)을 그대로 옮겼다. 높이·너비 어림까지 같아야 한글에서 같은 모양이 되므로
 * 시험(tests/hwpx-exam.test.ts)은 같은 입력으로 만든 본문이 파이썬 본문과 글자 하나까지 같은지 본다.
 * 경고(긴 수식·넓은 낱말)는 파일 모양과 상관없어 옮기지 않았다.
 */
import { TEMPLATE, clean, escapeXml, type CharName, type ParaName } from './build.js';
import { equationXml, splitEquations } from './equation.js';

export type CellAlign = 'left' | 'center' | 'right';
export interface CellSpec { text: string; colspan?: number; bold?: boolean; shade?: boolean; align?: CellAlign }
export type Cell = string | CellSpec;
export type Layout = 'auto' | '1x5' | '2x3' | '5x1';
export type SheetBlock =
  | { type: 'table'; header?: string[]; rows: Cell[][]; widths?: number[] }
  | { type: 'stem'; number?: number; text: string; points?: number }
  | { type: 'box'; label: string; paragraphs: string[] }
  | { type: 'choices'; items: string[]; layout: Layout }
  | { type: 'heading'; text: string; level: number }
  | { type: 'paragraph'; text: string; align?: 'center' }
  | { type: 'answer_box'; lines: number };

export interface SheetSpec {
  title?: string;
  columns: 1 | 2;
  headerBlocks: number;
  blocks: SheetBlock[];
}

const N = TEMPLATE.numbers;
const NBSP = ' ';
const EM = 1100;                        // 문제지 본문 글자 11pt
const STEM_HANG = EM;
const CHOICE_HANG = 1430;
const CHOICE_PAD_RIGHT = 141;
const LINE_HEIGHT = 1760;
const BOX_PAD_X = 825;
const BOX_PAD_TOP = 990;
const BOX_PAD_BOTTOM = 660;
const CIRCLED = [...'①②③④⑤⑥⑦⑧⑨⑩'];
const LATIN_WRAP_MARGIN = 0.12;
const CELL_FULL = 1000;
const CELL_HALF = 500;
const CELL_LINE_HEIGHT = 1300;
const NARROW = new Set(" .,:;'\"()[]·-/|!?");
const POINTS_AT_END = /\[\s*\p{Nd}+(?:\.\p{Nd}+)?\s*점\s*\]\s*$/u;
const BOX_MARKER = /^[ㄱ-ㅎ]\.\s/u;
// 영문·숫자에 붙은 짝(2**3**4)은 표기가 아니다 (make_hwpx.MARKUP 과 같다)
const MARKUP = /(?<![A-Za-z0-9])\*\*(.+?)\*\*(?![A-Za-z0-9])|(?<![A-Za-z0-9])__(.+?)__(?![A-Za-z0-9])/gsu;
const BOLD_OF: Partial<Record<CharName, CharName>> = { body: 'bold', cell: 'cell_bold' };
const UNDERLINE_OF: Partial<Record<CharName, CharName>> = { body: 'body_ul', cell: 'cell_ul' };
const BOLD_CHARS: ReadonlySet<CharName> = new Set(['bold', 'body_ul', 'title', 'h1', 'h2', 'cell_bold', 'cell_ul']);
const GREEK = ['alpha', 'beta', 'gamma', 'delta', 'epsilon', 'varepsilon', 'zeta', 'eta', 'theta', 'vartheta', 'iota', 'kappa', 'lambda', 'mu', 'nu',
  'xi', 'omicron', 'pi', 'rho', 'sigma', 'tau', 'upsilon', 'phi', 'varphi', 'chi', 'psi', 'omega', 'inf'];
// 긴 이름부터 (같은 길이끼리 순서는 결과에 영향이 없다: 같은 길이의 두 이름이 한 자리에서 함께 맞을 수 없다)
const GREEK_PATTERN = [...new Set([...GREEK, ...GREEK.map((name) => name.toUpperCase())])].sort((a, b) => b.length - a.length).join('|');
const SCRIPT_TOKEN = new RegExp(`([\\^_])([-+]?(?:\\p{Nd}+(?:\\.\\p{Nd}+)?|(?:${GREEK_PATTERN})(?![A-Za-z])|[A-Za-z]))`, 'gu');
const FRACTION = /(?<![\p{Nd}/.])(\p{Nd}+(?:\.\p{Nd}+)?)\s*\/\s*(\p{Nd}+(?:\.\p{Nd}+)?)(?![\p{Nd}/]|\.\p{Nd})/gu;

export class SheetError extends Error {}

// ---------------------------------------------------------------- 글

const xmlText = (value: string): string => escapeXml(clean(value).replace(/\\/g, '＼')).replace(/\n/g, '<hp:lineBreak/>');
const words = (value: string): string[] => value.split(/\s+/u).filter(Boolean);
const sum = (values: readonly number[]): number => values.reduce((a, b) => a + b, 0);

/** {{ }} 안쪽을 한글 수식 문법으로 (make_hwpx_equation.equation_script). */
export function equationScript(content: string): string {
  return words(content).join(' ').replace(SCRIPT_TOKEN, '$1{$2}').replace(FRACTION, '{$1} over {$2}');
}

/** 미리 보기 글: {{2/3}} 을 2/3 으로 (make_hwpx_equation.equation_preview). */
export function equationPreview(value: string): string {
  return splitEquations(value).map(([part, isEquation]) => (isEquation ? words(part).join(' ') : part)).join('');
}

/** 미리 보기·문서 정보용 글 (make_hwpx.plain_text). */
export const plainText = (value: string): string => equationPreview(value.replace(MARKUP, (_, bold, under) => bold ?? under));
const examPlain = (value: string): string => equationPreview(value.replace(/\*\*|__/g, ''));

function wordWidth(value: string): number {
  let width = 0;
  for (const ch of value) width += EM * (NARROW.has(ch) ? 0.35 : (ch.codePointAt(0) ?? 0) > 0x2e7f ? 1 : 0.5);
  return width;
}

const textWidth = (value: string): number => wordWidth(examPlain(value));

function wrapWidth(value: string): number {
  const chars = [...examPlain(value)];
  const latin = chars.filter((ch) => /^[A-Za-z]$/.test(ch)).length;
  return textWidth(value) * (1 + LATIN_WRAP_MARGIN * (chars.length ? latin / chars.length : 0));
}

function linesNeeded(value: string, first: number, rest: number): number {
  const width = wrapWidth(value);
  return width <= first ? 1 : 1 + Math.ceil((width - first) / Math.max(rest, EM));
}

/** 칸 글자 줄 수 어림 (make_hwpx_cells._text_lines). */
function textLines(value: string, width: number): number {
  const usable = Math.max(width - 2 * N.cellMarginX, CELL_FULL);
  let lines = 0;
  for (const part of value.split('\n')) {
    let used = 0;
    for (const ch of part) {
      const code = ch.codePointAt(0) ?? 0;
      if (!(code >= 0xe000 && code <= 0xe00f) && code < 0xf0000) used += code < 0x1100 ? CELL_HALF : CELL_FULL;
    }
    lines += Math.max(1, Math.ceil(used / usable));
  }
  return lines;
}

/** 끝의 배점 앞을 빈칸 하나로, 없으면 덧붙인다 (make_hwpx_exam.keep_points). 글의 배점과 points 가 다르면 오류. */
export function keepPoints(body: string, points?: number): string {
  const found = POINTS_AT_END.exec(body);
  const label = points === undefined ? '' : `[${points}점]`;
  if (!found) return points === undefined ? body : `${body.trimEnd()} ${label}`;
  if (points !== undefined && found[0].replace(/\s/gu, '') !== label) {
    throw new SheetError(`문두의 배점 ${found[0].trim()}과 points ${points}가 다름. 하나로 맞춰 주세요`);
  }
  if (body.slice(found.index).includes('\n')) return body;
  return `${body.slice(0, found.index).trimEnd()} ${body.slice(found.index).trim()}`;
}

function splitWidths(total: number, ratios: readonly number[]): number[] {
  const whole = sum(ratios);
  const widths = ratios.map((ratio) => Math.trunc((total * ratio) / whole));
  widths[widths.length - 1] = (widths.at(-1) ?? 0) + total - sum(widths);
  return widths;
}

interface PlacedCell { text: string; row: number; col: number; colspan: number; header: boolean; shade: boolean; bold: boolean; align: CellAlign }

/** 합친 칸을 HTML 표처럼 배치한다 (make_hwpx_cells.layout_table 의 colspan 부분). */
function layoutTable(rows: Cell[][], headerRows: number): [PlacedCell[], number] {
  const cells: PlacedCell[] = [];
  let cols = 0;
  rows.forEach((row, r) => {
    let c = 0;
    for (const raw of row) {
      const spec: CellSpec = typeof raw === 'string' ? { text: raw } : raw;
      const header = r < headerRows;
      const colspan = spec.colspan ?? 1;
      cells.push({ text: spec.text, row: r, col: c, colspan, header, shade: spec.shade ?? header, bold: spec.bold ?? header, align: spec.align ?? (header ? 'center' : 'left') });
      c += colspan;
    }
    if (r === 0) cols = c;
    else if (c !== cols) throw new SheetError(`${r + 1}행의 칸 수가 맞지 않음: ${c}칸 / 표는 ${cols}칸`);
  });
  return [cells, cols];
}

/** 배치 이름 → 한 줄 칸 수. auto 는 가장 긴 선지가 들어가는 가장 좁은 배치 (make_hwpx_exam._column_count). */
function columnCount(layout: Layout, widths: number[], room: number): number {
  const count = widths.length;
  const options = { '1x5': count, '2x3': Math.ceil(count / 2), '5x1': 1 };
  if (layout !== 'auto') return options[layout];
  const longest = Math.max(...widths);
  for (const cols of new Set(Object.values(options))) {
    if (longest <= Math.floor(room / cols) - CHOICE_HANG - CHOICE_PAD_RIGHT) return cols;
  }
  return 1;
}

// ---------------------------------------------------------------- 본문 쓰기

class SheetWriter {
  private paraId = 0;
  private tableId = 0;
  private tableWidth: number;
  readonly preview: string[] = [];

  constructor(bodyWidth: number) {
    this.tableWidth = bodyWidth - 2 * N.tableOutMargin;
  }

  setBodyWidth(bodyWidth: number): void {
    this.tableWidth = bodyWidth - 2 * N.tableOutMargin;
  }

  private get bodyWidth(): number {
    return this.tableWidth + 2 * N.tableOutMargin;
  }

  runs(value: string, char: CharName = 'body'): string {
    const pieces: [string, CharName][] = [];
    let position = 0;
    for (const match of value.matchAll(MARKUP)) {
      pieces.push([value.slice(position, match.index), char]);
      pieces.push(match[1] !== undefined ? [match[1], BOLD_OF[char] ?? char] : [match[2] ?? '', UNDERLINE_OF[char] ?? BOLD_OF[char] ?? char]);
      position = (match.index ?? 0) + match[0].length;
    }
    pieces.push([value.slice(position), char]);
    const runs = pieces.filter(([part]) => part).map(([part, style]) => this.plainRuns(part, style)).join('');
    return runs || `<hp:run charPrIDRef="${TEMPLATE.char[char]}"><hp:t/></hp:run>`;
  }

  private plainRuns(value: string, style: CharName): string {
    const id = TEMPLATE.char[style];
    return splitEquations(value).map(([part, isEquation]) => {
      if (!isEquation) return `<hp:run charPrIDRef="${id}"><hp:t>${xmlText(part)}</hp:t></hp:run>`;
      this.tableId += 1;
      return `<hp:run charPrIDRef="${id}">${equationXml(this.tableId, equationScript(clean(part)), '#000000', BOLD_CHARS.has(style))}<hp:t/></hp:run>`;
    }).join('');
  }

  private examRuns(value: string): string {
    return this.runs(value).replaceAll(NBSP, '<hp:nbSpace/>');
  }

  paragraph(runs: string, para: ParaName = 'body'): string {
    this.paraId += 1;
    return `<hp:p id="${this.paraId}" paraPrIDRef="${TEMPLATE.para[para]}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">${runs}</hp:p>`;
  }

  private textParagraph(value: string, para: ParaName, char: CharName = 'body'): string {
    this.preview.push(clean(plainText(value)));
    return this.paragraph(this.runs(value, char), para);
  }

  private cell(cell: PlacedCell, width: number, height: number, valign: string): string {
    const border = cell.shade ? TEMPLATE.headerBorder : TEMPLATE.border;
    const para: ParaName = cell.align === 'center' ? 'cell_center' : cell.align === 'right' ? 'cell_right' : 'cell';
    const content = this.paragraph(this.runs(cell.text, cell.bold ? 'cell_bold' : 'cell'), para);
    return `<hp:tc name="" header="${Number(cell.header)}" hasMargin="0" protect="0" editable="0" dirty="0" borderFillIDRef="${border}">`
      + `<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="${valign}" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">${content}</hp:subList>`
      + `<hp:cellAddr colAddr="${cell.col}" rowAddr="${cell.row}"/><hp:cellSpan colSpan="${cell.colspan}" rowSpan="1"/>`
      + `<hp:cellSz width="${width}" height="${height}"/>`
      + `<hp:cellMargin left="${N.cellMarginX}" right="${N.cellMarginX}" top="${N.cellMarginY}" bottom="${N.cellMarginY}"/></hp:tc>`;
  }

  /** make_hwpx SectionWriter.table 의 기본 경우 (실선, 보통 간격). */
  table(header: string[] | undefined, rows: Cell[][], widths?: number[], rowHeight = N.rowHeight, valign = 'CENTER', splittable = true): string {
    const all: Cell[][] = [...(header ? [header] : []), ...rows];
    const [cells, cols] = layoutTable(all, header ? 1 : 0);
    if (widths && widths.length !== cols) throw new SheetError(`widths는 열 수와 같은 ${cols}개여야 함`);
    const colWidths = splitWidths(this.tableWidth, widths ?? Array<number>(cols).fill(1));
    const heights = all.map(() => rowHeight);
    const span = (cell: PlacedCell): number => sum(colWidths.slice(cell.col, cell.col + cell.colspan));
    const byRow = all.map((_, r) => cells.filter((cell) => cell.row === r));
    const trs = byRow.map((row, r) => `<hp:tr>${row.map((cell) => this.cell(cell, span(cell), heights[r] ?? rowHeight, valign)).join('')}</hp:tr>`).join('');
    for (const row of byRow) this.preview.push(clean(equationPreview(row.map((cell) => cell.text).join(' | '))));
    const estimated = [...heights];
    for (const cell of cells) estimated[cell.row] = Math.max(estimated[cell.row] ?? 0, textLines(cell.text, span(cell)) * CELL_LINE_HEIGHT + 2 * N.cellMarginY);
    const limit = all.length === 1 ? N.inlineOneRowMaxHeight : header ? N.inlineHeadedTableMaxHeight : N.inlineTableMaxHeight;
    const inline = !splittable || sum(estimated) <= limit;
    const pageBreak = inline ? 'NONE' : Math.max(...estimated) > N.rowSplitLimit ? 'CELL' : 'TABLE';
    this.tableId += 1;
    const table = `<hp:tbl id="${this.tableId}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" pageBreak="${pageBreak}" `
      + `repeatHeader="${Number(cells.some((cell) => cell.header))}" rowCnt="${all.length}" colCnt="${cols}" cellSpacing="0" borderFillIDRef="${TEMPLATE.border}" noAdjust="0">`
      + `<hp:sz width="${this.tableWidth}" widthRelTo="ABSOLUTE" height="${sum(heights)}" heightRelTo="ABSOLUTE" protect="0"/>`
      + `<hp:pos treatAsChar="${Number(inline)}" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" vertRelTo="PARA" horzRelTo="COLUMN" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>`
      + `<hp:outMargin left="${N.tableOutMargin}" right="${N.tableOutMargin}" top="${N.tableOutMarginV}" bottom="${N.tableOutMarginV}"/>`
      + `<hp:inMargin left="${N.cellMarginX}" right="${N.cellMarginX}" top="${N.cellMarginY}" bottom="${N.cellMarginY}"/>${trs}</hp:tbl>`;
    const anchor = this.paragraph(`<hp:run charPrIDRef="${TEMPLATE.char.body}">${table}<hp:t/></hp:run>`, 'left');
    return inline ? anchor : anchor + this.paragraph(this.runs('', 'spacer'), 'spacer');
  }

  // ------------------------------------------------------------ 문제지 블록 (make_hwpx_exam.py)

  private examCell(content: string, col: number, row: number, size: [number, number], border: number, margins: [number, number, number, number]): string {
    const [left, right, top, bottom] = margins;
    return `<hp:tc name="" header="0" hasMargin="1" protect="0" editable="0" dirty="0" borderFillIDRef="${border}">`
      + '<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="TOP" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
      + `${content}</hp:subList><hp:cellAddr colAddr="${col}" rowAddr="${row}"/><hp:cellSpan colSpan="1" rowSpan="1"/>`
      + `<hp:cellSz width="${size[0]}" height="${size[1]}"/><hp:cellMargin left="${left}" right="${right}" top="${top}" bottom="${bottom}"/></hp:tc>`;
  }

  private anchoredTable(rows: string[], widths: number[], heights: number[], border: number, anchor: ParaName): string {
    this.tableId += 1;
    const table = `<hp:tbl id="${this.tableId}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" pageBreak="NONE" repeatHeader="0" `
      + `rowCnt="${heights.length}" colCnt="${widths.length}" cellSpacing="0" borderFillIDRef="${border}" noAdjust="0">`
      + `<hp:sz width="${sum(widths)}" widthRelTo="ABSOLUTE" height="${sum(heights)}" heightRelTo="ABSOLUTE" protect="0"/>`
      + '<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" vertRelTo="PARA" horzRelTo="COLUMN" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
      + '<hp:outMargin left="0" right="0" top="0" bottom="0"/><hp:inMargin left="0" right="0" top="0" bottom="0"/>'
      + rows.map((row) => `<hp:tr>${row}</hp:tr>`).join('') + '</hp:tbl>';
    return this.paragraph(`<hp:run charPrIDRef="${TEMPLATE.char.body}">${table}<hp:t/></hp:run>`, anchor);
  }

  private stem(number: number | undefined, value: string, points: number | undefined): string {
    const text = keepPoints(`${number === undefined ? '' : `**${number}.** `}${value}`, points);
    this.preview.push(clean(examPlain(text).replaceAll(NBSP, ' ')));
    return this.paragraph(this.examRuns(text), 'stem');
  }

  private choices(items: string[], layout: Layout): string {
    const texts = items.map((item, index) => {
      const value = item.trim();
      const first = [...value][0] ?? '';
      return CIRCLED.includes(first) ? `${first}${NBSP}${value.slice(first.length).trimStart()}` : `${CIRCLED[index] ?? ''}${NBSP}${value}`;
    });
    const room = this.bodyWidth - STEM_HANG;
    const cols = columnCount(layout, texts.map(textWidth), room);
    const column = Math.floor(room / cols);
    const widths = [...Array<number>(cols - 1).fill(column), room - column * (cols - 1)];
    const rows: string[][] = [];
    for (let start = 0; start < texts.length; start += cols) rows.push(texts.slice(start, start + cols));
    const inner = column - CHOICE_HANG - CHOICE_PAD_RIGHT;
    const heights = rows.map((row) => LINE_HEIGHT * Math.max(...row.map((text) => linesNeeded(text, inner + CHOICE_HANG, inner))));
    const rowsXml = rows.map((row, r) => widths.map((width, c) => {
      const content = this.paragraph(this.examRuns(row[c] ?? ''), 'choice_cell');
      return this.examCell(content, c, r, [width, heights[r] ?? LINE_HEIGHT], TEMPLATE.noBorder, [0, CHOICE_PAD_RIGHT, 0, 0]);
    }).join(''));
    for (const row of rows) this.preview.push(clean(row.map((text) => examPlain(text).replaceAll(NBSP, ' ')).join('  ')));
    return this.anchoredTable(rowsXml, widths, heights, TEMPLATE.noBorder, 'choice_anchor');
  }

  private box(label: string, paragraphs: string[]): string {
    const width = this.bodyWidth - STEM_HANG;
    const inner = width - 2 * BOX_PAD_X;
    const content = (label ? [this.paragraph(this.examRuns(label), 'box_label')] : [])
      .concat(paragraphs.map((text) => this.paragraph(this.examRuns(text), BOX_MARKER.test(text) ? 'box_item' : 'box_text'))).join('');
    const lines = Number(Boolean(label)) + sum(paragraphs.map((text) => linesNeeded(text, inner, inner)));
    const height = lines * LINE_HEIGHT + BOX_PAD_TOP + BOX_PAD_BOTTOM;
    for (const text of [label, ...paragraphs]) if (text) this.preview.push(clean(examPlain(text)));
    const cell = this.examCell(content, 0, 0, [width, height], TEMPLATE.border, [BOX_PAD_X, BOX_PAD_X, BOX_PAD_TOP, BOX_PAD_BOTTOM]);
    return this.anchoredTable([cell], [width], [height], TEMPLATE.border, 'box_anchor_keep');
  }

  block(block: SheetBlock, keep: boolean): string {
    switch (block.type) {
      case 'table': return this.table(block.header, block.rows, block.widths);
      case 'stem': return this.stem(block.number, block.text, block.points);
      case 'box': return this.box(block.label, block.paragraphs);
      case 'choices': return this.choices(block.items, block.layout);
      case 'heading': return this.textParagraph(block.text, 'heading', block.level === 1 ? 'h1' : 'h2');
      case 'paragraph': {
        const para = block.align === 'center' ? 'center' : 'body';
        return this.textParagraph(block.text, keep ? `${para}_keep` : para);
      }
      case 'answer_box': return this.table(undefined, [['']], undefined, N.answerLineHeight * block.lines, 'TOP', false);
    }
  }

  /** 다단 나누기: body 첫 문단 맨 앞에 2단 설정(구분선 있음)을 넣는다 (SectionWriter.column_switch). */
  columnSwitch(body: string): string {
    const attrs = `id="" type="NEWSPAPER" layout="LEFT" colCount="2" sameSz="1" sameGap="${N.columnGap}"`;
    const run = `<hp:run charPrIDRef="${TEMPLATE.char.body}"><hp:ctrl><hp:colPr ${attrs}>${TEMPLATE.columnLine}</hp:colPr></hp:ctrl></hp:run>`;
    if (!body.startsWith('<hp:p ')) return this.paragraph(run) + body;
    const end = body.indexOf('>') + 1;
    return body.slice(0, end) + run + body.slice(end);
  }

  /** "쪽 / 전체 쪽" 가운데 꼬리말 run (SectionWriter.page_number_footer). */
  pageNumberFooter(textWidth: number): string {
    const format = '<hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar="" supscript="0"/>';
    const runs = `<hp:run charPrIDRef="${TEMPLATE.char.body}"><hp:ctrl><hp:autoNum num="1" numType="PAGE">${format}</hp:autoNum></hp:ctrl>`
      + `<hp:t> / </hp:t><hp:ctrl><hp:autoNum num="1" numType="TOTAL_PAGE">${format}</hp:autoNum></hp:ctrl></hp:run>`;
    return `<hp:run charPrIDRef="${TEMPLATE.char.body}"><hp:ctrl><hp:footer id="1" applyPageType="BOTH"><hp:subList id="" textDirection="HORIZONTAL" `
      + `lineWrap="BREAK" vertAlign="BOTTOM" linkListIDRef="0" linkListNextIDRef="0" textWidth="${textWidth}" textHeight="${N.footerHeight}" hasTextRef="0" hasNumRef="0">`
      + `${this.paragraph(runs, 'center')}</hp:subList></hp:footer></hp:ctrl></hp:run>`;
  }
}

/** 표·답 칸 바로 앞 문단은 다음 블록과 같은 쪽에 둔다 (make_hwpx_lint.with_auto_keep). */
const keepFlags = (blocks: readonly SheetBlock[]): boolean[] => blocks.map((block, i) => (
  block.type === 'paragraph' && ['table', 'answer_box'].includes(blocks[i + 1]?.type ?? '')));

/** section0.xml 글과 미리 보기 글 (make_hwpx.build_section 의 시험지 용지·가운데 쪽 번호 경우). */
export function buildSheetSection(spec: SheetSpec): { section: string; preview: string } {
  const fullWidth = TEMPLATE.sheetBodyWidth;
  const writer = new SheetWriter(fullWidth);
  const secRun = TEMPLATE.sheetSectionRun + writer.pageNumberFooter(fullWidth);
  const title = spec.title ?? '';
  if (title) writer.preview.push(clean(title));
  const first = `<hp:p id="0" paraPrIDRef="${TEMPLATE.para[title ? 'title' : 'body']}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">`
    + `${secRun}${writer.runs(title, title ? 'title' : 'body')}</hp:p>`;
  const keep = keepFlags(spec.blocks);
  const render = (from: number, to: number): string => spec.blocks.slice(from, to).map((block, i) => writer.block(block, keep[from + i] ?? false)).join('');
  let body: string;
  if (spec.columns === 1) {
    body = render(0, spec.blocks.length);
  } else {
    const head = render(0, spec.headerBlocks);
    writer.setBodyWidth(Math.floor((fullWidth - N.columnGap) / 2));
    body = head + writer.columnSwitch(render(spec.headerBlocks, spec.blocks.length));
  }
  return {
    section: `${TEMPLATE.sectionOpening}${first}${body}</hs:sec>`,
    preview: writer.preview.join('\r\n').slice(0, N.previewLimit),
  };
}
