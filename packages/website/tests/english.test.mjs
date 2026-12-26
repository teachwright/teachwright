import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, it } from 'node:test';

import { ROOT, buildSite, siteInputs } from '../build.mjs';
import { AUDIENCE } from '../src/content.mjs';
import { HOME } from '../src/en/home.mjs';
import { englishReadme, renderEnglishPages, siteDictionary } from '../src/en/index.mjs';
import { INSTALL } from '../src/en/install.mjs';
import { README_TEXT } from '../src/en/readme-text.mjs';
import { HANGUL, dictionary, toEnglishPage } from '../src/en/translate.mjs';
import { ENGLISH_README, syncSummaries } from '../sync-guide.mjs';

const outDir = mkdtempSync(join(tmpdir(), 'teachwright-en-'));
buildSite(outDir);
const inputs = siteInputs();
const page = (name) => readFileSync(join(outDir, name), 'utf8');
const read = (path) => readFileSync(join(ROOT, path), 'utf8').replace(/\r\n/g, '\n');
const PAGES = [
  { name: '첫 화면', ko: page('index.html'), en: page('en.html'), path: '/', enPath: '/en' },
  { name: '설치 안내', ko: page('install.html'), en: page('en/install.html'), path: '/install', enPath: '/en/install' },
];
const all = (text, pattern) => [...text.matchAll(pattern)].map((match) => match[1]);
const EN_ONLY = /<section id="terms"[\s\S]*?<\/section>|<p class="en-note">[\s\S]*?<\/p>/g;

describe('영문판: 소개와 언어 링크', () => {
  it('두 언어의 첫 화면과 README 가 누구를 위한 도구인지 먼저 밝힌다', () => {
    assert.equal(AUDIENCE, '한국의 학교 선생님들을 위해 만들었습니다');
    assert.ok(PAGES[0].ko.includes(`<p class="audience">${AUDIENCE}</p>`));
    assert.ok(PAGES[0].en.includes('<p class="audience">Built for Korean school teachers</p>'));
    assert.ok(PAGES[1].en.includes('<b>Built for Korean school teachers.</b>'));
    const [korean, english] = [read('README.md'), read(ENGLISH_README)];
    assert.ok(korean.indexOf(AUDIENCE) > 0 && korean.indexOf(AUDIENCE) < korean.indexOf('오픈소스 도구 모음'));
    assert.ok(english.indexOf('Built for Korean school teachers') < english.indexOf('An open-source toolkit'));
  });

  it('lang · canonical · hreflang 이 맞고, 메뉴 줄에 다른 언어로 가는 링크가 있다', () => {
    for (const { name, ko, en, path, enPath } of PAGES) {
      const origin = 'https://teachwright.dev';
      assert.match(ko, /<html lang="ko">/, name);
      assert.match(en, /<html lang="en">/, name);
      assert.ok(ko.includes(`rel="canonical" href="${origin}${path}"`) && en.includes(`rel="canonical" href="${origin}${enPath}"`), name);
      for (const html of [ko, en]) {
        for (const [lang, to] of [['ko', path], ['en', enPath], ['x-default', path]]) {
          assert.ok(html.includes(`<link rel="alternate" hreflang="${lang}" href="${origin}${to}">`), `${name} ${lang}`);
        }
      }
      const nav = (html) => html.slice(html.indexOf('<nav'), html.indexOf('</nav>'));
      assert.ok(nav(ko).includes(`<a class="nav-lang" href="${enPath}" hreflang="en" lang="en">English</a>`), name);
      assert.ok(nav(en).includes(`<a class="nav-lang" href="${path}" hreflang="ko" lang="ko">한국어</a>`), name);
    }
    assert.ok(page('404.html').includes('href="/en"') && page('en/404.html').includes('hreflang="ko"'));
    assert.ok(read('README.md').includes('<a href="README.en.md">English</a>') && read(ENGLISH_README).includes('<a href="README.md">한국어</a>'));
  });

  it('영문판 안의 링크는 영문판으로 가고, 가리키는 자리가 있다', () => {
    const ids = { '/en': new Set(all(PAGES[0].en, / id="([^"]+)"/g)), '/en/install': new Set(all(PAGES[1].en, / id="([^"]+)"/g)) };
    for (const { en, enPath } of PAGES) {
      for (const href of all(en.replace(/<a class="nav-lang"[^>]*>/g, ''), /<a [^>]*href="([^"]+)"/g).filter((one) => /^[/#]/.test(one))) {
        const [path, hash] = href.split('#');
        assert.ok(ids[path || enPath], href);
        if (hash) assert.ok(ids[path || enPath].has(hash), href);
      }
      assert.doesNotMatch(en, /(?:src|srcset)="img\//, '그림은 맨 위 주소로');
    }
  });
});

describe('영문판: 한국어판과 같은 원본', () => {
  it('명령·주소·복사할 값·내려받기·앱 표·버전이 두 언어에서 같다', () => {
    const plainCode = (html) => all(html.replace(EN_ONLY, ''), /<code[^>]*>([^<]*)<\/code>/g).filter((code) => !HANGUL.test(code)).sort();
    const links = (html) => all(html.replace(EN_ONLY, ''), /<a [^>]*href="(https:[^"]+)"/g).sort();
    const marks = (html) => all(html, /<td class="sup-[a-z]+"><span[^>]*>([^<]+)<\/span>/g);
    for (const { name, ko, en } of PAGES) {
      assert.ok(plainCode(ko).length > 15);
      assert.deepEqual(plainCode(en), plainCode(ko), `${name} 명령`);
      assert.deepEqual(all(en, /data-copy="([^"]*)"/g), all(ko, /data-copy="([^"]*)"/g), `${name} 복사할 값`);
      assert.deepEqual(links(en), links(ko), `${name} 주소`);
      assert.deepEqual(marks(en), marks(ko), `${name} 앱 표`);
    }
  });

  it('짝마다 날짜·버전·코드·주소·명령과 세는 숫자가 같다', () => {
    const facts = [/\d{4}-\d{2}-\d{2}/g, /v?\d+\.\d+(?:\.\d+)?/g, /\[\d+과[\d-]+\]/g, /https?:\/\/(?!img\.shields)[^\s"<)]+/g];
    const pairs = [...siteDictionary(inputs), ...README_TEXT];
    for (const [korean, english] of pairs) {
      for (const pattern of facts) assert.deepEqual((english.match(pattern) ?? []).sort(), (korean.match(pattern) ?? []).sort(), korean);
      const code = (text) => [...all(text, /<code>([^<]*)<\/code>/g), ...all(text, /`([^`]+)`/g)].filter((one) => !HANGUL.test(one) && !one.startsWith('/absolute')).sort();
      assert.deepEqual(code(english), code(korean), korean);
      const numbers = english.match(/\d[\d,]*/g) ?? [];
      for (const count of all(korean, /(\d[\d,]*)(?:개|종|과목|시간|묶음|바이트)/g)) assert.ok(numbers.includes(count), `${count}: ${korean}`);
    }
  });

  it('한국어를 고치고 영어를 안 고치면 만들기가 실패한다', () => {
    const map = dictionary([['설치', 'Install']]);
    assert.equal(toEnglishPage('<p>설치</p>', map), '<p>Install</p>');
    assert.throws(() => toEnglishPage('<p>설치하기</p>', map), /영어 짝이 없는 한국어 1개[\s\S]*설치하기/);
    const readme = read('README.md');
    assert.throws(() => englishReadme(readme.replace('## 지키는 원칙', '## 지키는 약속'), inputs), /지키는 약속/);
    assert.throws(() => dictionary([['가', 'A']], [['가', 'B']]), /두 가지/);
  });

  it('쓰지 않는 옛 짝이 남아 있지 않다', () => {
    const used = new Set();
    renderEnglishPages(inputs, used);
    for (const [korean] of [...HOME, ...INSTALL]) assert.ok(used.has(korean), korean);
    const usedInReadme = new Set();
    englishReadme(read('README.md'), inputs, usedInReadme);
    for (const [korean] of README_TEXT) assert.ok(usedInReadme.has(korean), korean);
  });

  it('README.en.md 는 README.md 에서 만든 것과 같고 명령 묶음이 같다', () => {
    assert.deepEqual(syncSummaries(), [], 'npm run guide:sync -w packages/website 로 다시 만드세요');
    const commands = (text) => all(text, /```\w*\n([\s\S]*?)```/g).join('\n').split('\n')
      .map((line) => line.replace(/\s+# .*$/, '').replace('/절대/경로', '/absolute/path')).filter((line) => line && !line.startsWith('#'));
    assert.deepEqual(commands(read(ENGLISH_README)), commands(read('README.md')));
  });
});

describe('영문판: 읽는 사람', () => {
  it('화면의 한국어는 모두 lang="ko" 로 표시한 것뿐이다', () => {
    for (const html of [PAGES[0].en, PAGES[1].en, page('en/404.html')]) {
      const rest = html.replace(/<(\w+)[^>]* lang="ko"[^>]*>[\s\S]*?<\/\1>/g, '').replace(/ data-copy="[^"]*"/g, '');
      assert.doesNotMatch(rest, HANGUL);
    }
  });

  it('한국 학교 용어를 풀이하고, 결과물과 자세한 문서가 한국어라고 밝힌다', () => {
    for (const text of [PAGES[0].en.replace(/<\/?span[^>]*>/g, ''), read(ENGLISH_README)]) {
      for (const term of ['2022 개정 교육과정', '성취기준', '한글, hwpx', '세특', '창체', '행특']) assert.ok(text.includes(`(${term})`), term);
      assert.match(text, /detailed guides are in Korean/);
    }
  });

  it('README.en.md 의 저장소 안 링크와 목차가 있는 곳을 가리킨다', () => {
    const text = read(ENGLISH_README);
    const headings = new Set(all(text, /^#{2,3} (.+)$/gm).map((title) => title.toLowerCase().replace(/[^\w\s-]/g, '').replace(/\s/g, '-')));
    for (const href of [...all(text, /\]\(([^)]+)\)/g), ...all(text, /(?:href|src|srcset)="([^"]+)"/g)].filter((one) => !/^https?:/.test(one))) {
      if (href.startsWith('#')) assert.ok(headings.has(href.slice(1)), href);
      else assert.ok(existsSync(join(ROOT, href)), href);
    }
  });
});
