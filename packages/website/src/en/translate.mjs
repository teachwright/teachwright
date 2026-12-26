/**
 * 한국어 화면·문서를 영문판으로 바꾸는 틀. 한국어판이 하나뿐인 원본이다.
 * - 앱 표, 명령, 주소, 버전, 단추는 한국어판을 그린 결과를 그대로 쓰고 글만 사전(en/*.mjs)에서 찾아 바꾼다.
 * - 사전의 열쇠는 한국어 글 그대로다. 한국어를 고치면 열쇠가 맞지 않아 만들기가 실패한다 → 영어도 함께 고친다.
 * - 영어 글에 일부러 남긴 한국어(부르는 말, 메뉴 이름, 성취기준 코드)에는 markKorean() 이 lang="ko" 를 붙인다.
 */
export const HANGUL = /[ㄱ-ㅎㅏ-ㅣ가-힣]/;

const KOREAN_RUN = /\[?\d*[가-힣](?:[가-힣\d ·:○~[\]-]*[가-힣\d○\]:])?/g;
/** 영어 글에 남은 한국어를 lang="ko" 로 감싼다 (화면 낭독기와 번역기가 한국어로 읽게). */
export const markKorean = (html) => html.replace(KOREAN_RUN, (run) => `<span lang="ko">${run}</span>`);

/** 사전 묶음을 하나로 합친다. 같은 한국어에 다른 영어가 있으면 오류. */
export function dictionary(...groups) {
  const map = new Map();
  for (const [source, english] of groups.flat()) {
    if (map.has(source) && map.get(source) !== english) throw new Error(`영어가 두 가지입니다: ${source}`);
    map.set(source, english);
  }
  return map;
}

/** 사전에서 찾는 함수. 없으면 모아 두었다가 finish() 에서 한꺼번에 알린다. */
export function translator(map) {
  const missing = new Set();
  const used = new Set();
  const find = (text) => {
    if (!HANGUL.test(text)) return text;
    if (map.has(text)) { used.add(text); return map.get(text); }
    missing.add(text);
    return text;
  };
  const finish = () => {
    if (missing.size) throw new Error(`영어 짝이 없는 한국어 ${missing.size}개 (packages/website/src/en 에 더하세요):\n${[...missing].join('\n')}`);
  };
  return { find, finish, used, missing };
}

// 글 가운데 있어도 문장을 끊지 않는 꼬리표. class 나 id 가 붙은 것은 따로 된 칸으로 본다.
const INLINE = /^<(?:\/?(?:b|code|a)|a href="[^"]*")>$/;

/** 글 하나: 앞뒤 빈칸을 남기고, 통째로 감싼 꼬리표를 벗기고, 맞붙은 칸은 나누어 찾는다. */
export function translateText(text, find) {
  if (!HANGUL.test(text)) return text;
  const [, before, body, after] = /^(\s*)([\s\S]*?)(\s*)$/.exec(text);
  const wrapped = /^(<(b|code|a)\b[^>]*>)([\s\S]*)(<\/\2>)$/.exec(body);
  const opened = /^(<(b|a)\b[^>]*>)([\s\S]*)$/.exec(body);
  if (opened && !opened[3].includes(`</${opened[2]}>`)) return before + opened[1] + translateText(opened[3] + after, find);
  if (wrapped && !wrapped[3].includes(`</${wrapped[2]}>`)) return before + wrapped[1] + translateText(wrapped[3], find) + wrapped[4] + after;
  const parts = body.split(/(?<=<\/(?:b|code|a)>)(?=<(?:b|code|a)\b)/);
  if (parts.length > 1) return before + parts.map((part) => translateText(part, find)).join('') + after;
  return before + markKorean(find(body)) + after;
}

/** 이 글 밖에서 열린 꼬리표(<b class="…"> 등)를 닫는 것인가. */
function closesOutside(token, text) {
  if (!token.startsWith('</')) return false;
  const name = token.slice(2, -1);
  return (text.match(new RegExp(`<${name}\\b`, 'g')) ?? []).length <= text.split(token).length - 1;
}

/** 속성에 넣을 글: 꼬리표와 괄호 안 한국어 이름을 뺀다 (속성에는 lang 을 붙일 수 없다). */
const plain = (html) => html.replace(/<[^>]+>/g, '').replace(/ \([^)]*[가-힣][^)]*\)/g, '');

/** 속성의 글. 복사할 값(data-copy)은 한국어로 부르는 말이라 그대로 둔다. */
const translateTag = (tag, find) => tag.replace(/ (alt|title|aria-label|content)="([^"]*)"/g, (all, name, value) => (
  HANGUL.test(value) ? ` ${name}="${plain(find(value))}"` : all));

/** HTML 전체를 옮긴다. lang="ko" 로 감싼 곳은 건드리지 않는다. */
export function translateHtml(html, find) {
  const tokens = html.split(/(<!--[\s\S]*?-->|<style>[\s\S]*?<\/style>|<script>[\s\S]*?<\/script>|<[^>]+>)/);
  let out = '';
  let text = '';
  let skip = null;
  const flush = () => { out += translateText(text, find); text = ''; };
  for (const [index, token] of tokens.entries()) {
    const isTag = index % 2 === 1;
    if (skip) {
      out += token;
      if (token === `</${skip}>`) skip = null;
    } else if (!isTag || (INLINE.test(token) && !closesOutside(token, text))) {
      text += token;
    } else {
      flush();
      if (token.startsWith('<script')) out += token.replace(/'([^'\n]*)'/g, (all, value) => `'${find(value)}'`);
      else out += translateTag(token, find);
      skip = /^<(\w+)\b(?!.*<)[^>]* lang="ko"/.exec(token)?.[1] ?? null;
      if (skip === 'html') skip = null;
    }
  }
  flush();
  return out;
}

/** 확인 질문: 복사할 한국어는 그대로 두고 뜻을 단추 뒤에 붙인다. */
const glossAsks = (html, find) => html.replace(/<code id="([\w-]+-ask)">([^<]*)<\/code>(<button[^>]*>[^<]*<\/button>)/g,
  (all, id, question, button) => `<code id="${id}" lang="ko">${question}</code>${button}<span class="gloss">${find(question)}</span>`);

/** 사이트 안 링크와 그림 주소를 영문판(/en 아래)에 맞춘다. 한국어판으로 가는 링크는 그대로 둔다. */
const localizeLinks = (html) => html
  .replace(/<a (?!class="nav-lang")[^>]*>/g, (tag) => tag.replace(/href="\/(install)?(?=["#])/, (all, page) => `href="/en${page ? '/install' : ''}`))
  .replace(/(src|srcset)="img\//g, '$1="/img/');

/** 한국어 자료로 그린 페이지(머리글은 이미 영문판 주소)를 영문판으로 바꾼다. 영어 짝이 하나라도 없으면 오류. used 에는 쓴 짝을 모은다. */
export function toEnglishPage(html, map, used = new Set()) {
  const { find, finish, used: found } = translator(map);
  const page = localizeLinks(translateHtml(glossAsks(html, find), find));
  finish();
  for (const source of found) used.add(source);
  return page;
}
