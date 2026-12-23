/**
 * 정답으로 적은 글이 몇 번 선지인지 찾는다. shared/scripts/choice_text.py 를 그대로 옮겼다.
 *
 * AI 가 선지 번호 자리에 문항 번호를 적은 정답지가 나와(호환 시험 문제 35, 2026-12-17), 정답 선지의 글도 함께 받아 번호와 견준다.
 */
export const CIRCLED = [...'①②③④⑤⑥⑦⑧⑨⑩'];
export const MARKS = /\*\*|(?<!_)__(?!_)|\{\{|\}\}|\s/gu;
const LABEL = /^\s*(?:([①②③④⑤⑥⑦⑧⑨⑩])(?:\s*번)?|\(([0-9]{1,2})\)|([0-9]{1,2})(?:\s*번|[.)](?![0-9])))\s*[:：.]?\s*(?=\S)/u;
const ONE_NUMBER = '(?:[①②③④⑤⑥⑦⑧⑨⑩]|(?<![0-9])[0-9]{1,2}(?![0-9]))(?:\\s*번)?';
const NUMBERS = new RegExp(`^\\s*${ONE_NUMBER}(?:(?:\\s*(?:,|·|와|과|및|또는)\\s*|\\s*(?=[①②③④⑤⑥⑦⑧⑨⑩]))${ONE_NUMBER})*\\s*$`, 'u');
const EACH_NUMBER = /[①②③④⑤⑥⑦⑧⑨⑩]|[0-9]+/gu;
// 뜻이 같은데 앱마다 다르게 적는 글자
const FOLDS: readonly (readonly [RegExp, string])[] = [
  [/[−–—‐‑]/gu, '-'], [/[’‘´`]/gu, "'"], [/[“”]/gu, '"'], [/[ㆍ・･‧•]/gu, '·'], [/[∼〜～]/gu, '~'], [/×/gu, 'x'], [/[$^]/gu, ''],
  [/(?<=[0-9]),(?=[0-9]{3}(?![0-9]))/gu, ''], [/(?<=[0-9a-zA-Z)])over(?=[0-9a-zA-Z(])/gu, '/'],
];

const toNumber = (mark: string): number => (CIRCLED.includes(mark) ? CIRCLED.indexOf(mark) + 1 : Number(mark));

/** 번호만 적은 글의 번호들 ("②, ④" → [2, 4]). 아니면 빈 목록. */
export function readNumbers(value: string): number[] {
  return NUMBERS.test(value) ? [...new Set((value.match(EACH_NUMBER) ?? []).map(toNumber))] : [];
}

/** 띄어쓰기와 굵게·밑줄·수식 표지를 걷은 글. */
export const bare = (value: string): string => value.replace(MARKS, '');
const loose = (value: string): string => FOLDS.reduce((text, [pattern, plain]) => text.replace(pattern, plain), bare(value)).normalize('NFKC').replace(/[.。]+$/u, '');
const unlabeled = (value: string): string => loose(value.replace(LABEL, ''));

/** 그대로 같은 선지부터 찾고, 없으면 표기 차이를 조금씩 걷는다. 표기를 걷어 여럿이 같아지면 어느 것인지 모르니 없는 것으로 본다. */
function same(choices: readonly string[], value: string, forms: readonly ((text: string) => string)[] = [bare, loose, unlabeled]): number[] {
  const exact = choices.flatMap((choice, index) => (choice.trim() === value.trim() ? [index + 1] : []));
  if (exact.length) return exact;
  for (const form of forms) {
    const want = form(value);
    const found = choices.flatMap((choice, index) => (want && form(choice) === want ? [index + 1] : []));
    if (found.length) return found.length === 1 ? found : [];
  }
  return [];
}

/** 글이 같은 선지 번호들과, 글 앞에 붙은 번호(없으면 0). 선지 글에 든 번호("1번 염색체")는 앞 번호로 보지 않는다. */
export function findChoice(choices: readonly string[], value: string): { numbers: number[]; head: number } {
  if (choices.some((choice) => choice.trim() === value.trim())) return { numbers: same(choices, value), head: 0 };
  const label = LABEL.exec(value);
  if (label) {
    const head = toNumber((label[1] ?? label[2] ?? label[3])!);
    const rest = same(choices, value.slice(label[0].length));
    const whole = same(choices, value, [bare, loose]);
    if (whole.length && !rest.includes(head)) return { numbers: whole, head: 0 };
    if (rest.length) return { numbers: rest.includes(head) ? [head] : rest, head };
  }
  return { numbers: same(choices, value), head: 0 };
}

/** "2, 3"이 번호 둘이 아니라 "2, 3"이라는 선지의 글이면 그 번호, 아니면 0. */
export function listedChoice(choices: readonly string[], value: string): number {
  const plain = value.trim();
  if (!choices.some((choice) => choice.trim() === plain) && CIRCLED.some((mark) => plain.includes(mark))) return 0;
  return same(choices, value, [bare, loose])[0] ?? 0;
}

const sorted = (numbers: readonly number[]): string => [...numbers].sort((a, b) => a - b).join();

/** 복수 정답의 글이 그 번호의 선지를 빠짐없이, 그것만 적었는지. 번호만 적었으면 번호끼리 견준다. */
export function namesAll(choices: readonly string[], numbers: readonly number[], value: string): boolean {
  const only = readNumbers(value);
  if (only.length) return sorted(only) === sorted(numbers);
  let rest = bare(value);
  const length = (number: number): number => [...bare(choices[number - 1]!)].length;
  for (const number of [...numbers].sort((a, b) => length(b) - length(a))) {
    const text = bare(choices[number - 1]!).replace(/[.。]+$/u, '');
    if (!rest.includes(text)) return false;
    rest = rest.replace(text, () => '\n');
  }
  const marks = (rest.match(EACH_NUMBER) ?? []).map(toNumber);
  const left = rest.replace(/[①②③④⑤⑥⑦⑧⑨⑩0-9\n,.。·/;:：()번와과및]/gu, '');
  return !left && (!marks.length || sorted(marks) === sorted(numbers));
}
