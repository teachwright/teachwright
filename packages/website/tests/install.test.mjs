import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, it } from 'node:test';

import { ROOT, buildSite } from '../build.mjs';
import {
  GET_KINDS, GET_LEVELS, GUIDES, INSTALL_PAGE_URL, RELEASE_ASSETS, RELEASE_TAG, releaseFile,
} from '../src/install-guide.mjs';
import { TEACHER_KIT, TEACHER_KIT_COPY_COUNT } from '../src/teacher-kit-guide.mjs';
import { SUMMARY_END, htmlToMarkdown, installSummaryMarkdown, replaceSummary, supportMarkdown } from '../src/install-summary.mjs';
import { SUPPORT_LEVELS, SUPPORT_NOTES, SUPPORT_PLACES, SUPPORT_ROWS, supportText } from '../src/support-matrix.mjs';
import { SUMMARY_FILES, syncSummaries } from '../sync-guide.mjs';

const outDir = mkdtempSync(join(tmpdir(), 'teachwright-install-'));
buildSite(outDir);
const page = readFileSync(join(outDir, 'install.html'), 'utf8');
const home = readFileSync(join(outDir, 'index.html'), 'utf8');
const read = (path) => readFileSync(join(ROOT, path), 'utf8');
const sectionOf = (id) => {
  const start = page.indexOf(`<section id="${id}"`);
  return page.slice(start, page.indexOf('</section>', start));
};
const allItems = (guide) => [...guide.update, ...guide.remove, ...(guide.optional ? [guide.optional] : [])];

describe('설치 안내: 앱 고르기', () => {
  it('「어떤 앱을 쓰세요?」의 칸이 앱마다 하나이고, 누르면 그 앱의 설치 순서로 간다', () => {
    const choose = sectionOf('choose');
    assert.ok(choose.includes('어떤 앱을 쓰세요?'));
    assert.equal([...choose.matchAll(/class="pick /g)].length, GUIDES.length);
    for (const guide of GUIDES) {
      assert.ok(choose.includes(`href="#${guide.id}"`), guide.id);
      assert.equal(page.split(`<section id="${guide.id}"`).length - 1, 1, `${guide.id} 절은 하나`);
    }
  });

  it('다섯 회사 앱(Claude·ChatGPT·Codex·Gemini·agy)이 모두 있다', () => {
    const names = GUIDES.map((guide) => guide.name);
    for (const name of ['Claude', 'ChatGPT', 'Codex', 'Gemini', 'Antigravity']) assert.ok(names.includes(name), name);
    assert.ok(page.includes('agy'));
  });

  it('받는 것(데이터 도구·스킬·한글 파일)이 칸·절·비교표에 글자로 나온다', () => {
    for (const guide of GUIDES) {
      for (const kind of GET_KINDS) assert.ok(GET_LEVELS[guide.gets[kind.key]], `${guide.id} ${kind.key}`);
      assert.ok(sectionOf(guide.id).includes('받는 것'));
    }
    const compare = sectionOf('compare');
    assert.equal([...compare.matchAll(/<tr><th scope="row">/g)].length, GUIDES.length);
    for (const level of Object.values(GET_LEVELS)) assert.ok(compare.includes(`${level.mark} ${level.label}`), level.label);
  });

  it('ChatGPT 칸: 이미 연결한 사람은 「도구 새로 고침」을 눌러야 한다는 것과 하루 한도, 자체 hwpx 가 안 열린 기록을 알린다', () => {
    const chatgpt = sectionOf('chatgpt');
    assert.ok(chatgpt.includes('도구 새로 고침'));
    assert.ok(chatgpt.includes('make_worksheet_hwpx 도구가 보이지 않습니다'));
    // 2026-12-13 더한 채점 기준표·수업지도안·시험지 도구. 원안지 양식은 플러그인에서만
    assert.ok(chatgpt.includes('make_rubric_hwpx') && chatgpt.includes('make_lesson_plan_hwpx') && chatgpt.includes('make_exam_hwpx'));
    assert.ok(chatgpt.includes('원안지 양식') && chatgpt.includes('플러그인에서만'));
    assert.ok(chatgpt.includes('한도가 찼습니다'));
    assert.ok(chatgpt.includes('한글 2024에서 열리지 않았습니다'));
    assert.ok(chatgpt.includes('2026-12-13'));
  });

  it('한글 파일 칸에 데이터 도구 주소로 받는 링크는 하루 한도가 있고, 플러그인은 자기 PC에서 만든다고 짧게 적는다', () => {
    const hwpx = GET_KINDS.find((kind) => kind.key === 'hwpx');
    assert.match(hwpx.line, /하루 한도/);
    assert.match(hwpx.line, /자기 PC에서 만들어 한도가 없/);
    assert.ok(hwpx.line.length <= 140, '짧게');
    assert.ok(page.includes(hwpx.line));
  });

  it('받는 것이 시험 기록과 맞다: ChatGPT 는 데이터 도구와 한글 파일 링크(2026-12-13), 스킬(2026-12-26, Work), Gemini 는 한글 파일 없음, CLI 셋은 모두 됨', () => {
    const byId = Object.fromEntries(GUIDES.map((guide) => [guide.id, guide.gets]));
    assert.deepEqual(byId.chatgpt, { data: 'yes', skills: 'yes', hwpx: 'yes' });
    assert.ok(sectionOf('chatgpt').includes('Work') && sectionOf('chatgpt').includes('Instant'), '스킬은 Work 에서만 된 것을 밝힌다');
    assert.deepEqual(byId['claude-web'], { data: 'yes', skills: 'yes', hwpx: 'yes' });
    assert.ok(sectionOf('codex').includes('1.0.0부터 저절로 연결') && sectionOf('codex').includes('codex plugin marketplace upgrade'), '0.1.1 사용자는 업데이트한다');
    assert.equal(byId.gemini.hwpx, 'no');
    assert.equal(byId.gemini.skills, 'lite');
    for (const id of ['claude-code', 'codex', 'antigravity']) assert.deepEqual(byId[id], { data: 'yes', skills: 'yes', hwpx: 'yes' }, id);
  });
});

describe('설치 안내: 앱마다 같은 틀', () => {
  it('앱마다 필요한 것 · 설치 순서 · 설치 확인 · 자주 막히는 곳 · 업데이트 · 지우기가 있다', () => {
    for (const guide of GUIDES) {
      const section = sectionOf(guide.id);
      for (const part of ['필요한 것', '설치 순서', '설치 확인', '자주 막히는 곳', '업데이트', '지우기']) {
        assert.ok(section.includes(part), `${guide.id} ${part}`);
      }
      assert.ok(guide.needs.length > 0 && guide.steps.length >= 2 && guide.troubles.length > 0, guide.id);
      assert.ok(guide.update.length > 0 && guide.remove.length > 0, guide.id);
      assert.equal([...section.matchAll(/<span class="no"/g)].length, guide.steps.length, `${guide.id} 번호 붙은 단계`);
      assert.ok(section.includes('이렇게 물어보면') && section.includes('이런 답이 나옵니다'), `${guide.id} 확인 질문과 답`);
    }
  });

  it('붙여넣을 주소·명령·확인 질문마다 복사 단추가 있고, 단추가 가리키는 글이 같다', () => {
    const boxes = [...page.matchAll(/<code id="([^"]+)">([^<]*)<\/code><button type="button" data-copy="([^"]*)" data-target="([^"]+)"/g)];
    const expected = GUIDES.reduce((total, guide) => total + 1
      + guide.steps.filter((step) => step.copy).length
      + guide.troubles.filter((item) => item.copy).length
      + (guide.optional?.copy ? 1 : 0), 0) + TEACHER_KIT_COPY_COUNT;
    assert.equal(boxes.length, expected);
    const ids = boxes.map((box) => box[1]);
    assert.equal(new Set(ids).size, ids.length, '복사 상자 id 는 하나씩');
    for (const [, id, shown, value, target] of boxes) {
      assert.equal(id, target);
      assert.equal(shown, value, id);
    }
    assert.ok(page.includes('https://mcp.teachwright.dev/mcp'));
    assert.ok(page.includes('claude plugin install teachwright@teachwright'));
    assert.ok(page.includes('codex plugin add teachwright@teachwright'));
    assert.ok(page.includes('agy plugin install ./teachwright'));
  });

  it('내려받기는 모두 RELEASE_TAG 릴리스 파일이다', () => {
    const links = [...page.matchAll(/href="(https:\/\/github\.com\/teachwright\/teachwright\/releases\/download\/[^"]+)"/g)].map((match) => match[1]);
    assert.ok(links.length >= 12);
    for (const link of links) {
      const file = link.split('/').pop();
      assert.equal(link, releaseFile(file));
      assert.ok(link.includes(`/download/${RELEASE_TAG}/`), link);
      assert.ok(RELEASE_ASSETS.includes(file), file);
    }
    assert.doesNotMatch(page, /releases\/latest/);
  });
});

describe('설치 안내: teacher-kit에서 옮겨 오기', () => {
  const section = sectionOf('teacher-kit');

  it('앱 고르기 아래에서 옮겨 오기 절로 가고, 웹의 교체는 시험 전·Claude Code 는 시험함으로 나온다', () => {
    assert.ok(sectionOf('choose').includes('href="#teacher-kit"'));
    assert.equal((section.match(/시험 전<\/span>/g) ?? []).length, 1);
    assert.ok(section.includes(`시험함 · ${TEACHER_KIT.code.tested}`));
  });

  it('옛 것을 먼저 지우고 새 것을 설치하는 순서이고, 문서(install.md)와 명령이 같다', () => {
    const commands = TEACHER_KIT.code.steps.map((step) => step.copy.value);
    assert.deepEqual(commands, [
      'claude plugin uninstall teacher-kit@claude-teacher', 'claude plugin marketplace remove claude-teacher',
      'claude plugin marketplace add teachwright/teachwright', 'claude plugin install teachwright@teachwright',
    ]);
    const doc = read('docs/guide/install.md').replace(/\r\n/g, '\n');
    assert.ok(doc.includes(commands.join('\n')));
  });

  it('그대로 쓰는 것과 라이선스가 바뀐 점을 알린다', () => {
    for (const text of ['[교사 프로필]', '부르는 말', 'CC BY-NC 4.0', 'MIT']) assert.ok(section.includes(text), text);
  });
});

describe('설치 안내: 근거', () => {
  const records = ['docs/guide/install.md', 'docs/research/agent-compat.md'].map(read).join('\n');

  it('시험 날짜는 모두 저장소 시험 기록에 있다', () => {
    for (const guide of GUIDES.filter((one) => !one.official)) {
      assert.match(guide.tested, /^\d{4}-\d{2}-\d{2}$/);
      assert.ok(records.includes(guide.tested), `${guide.id} ${guide.tested}`);
      for (const item of allItems(guide)) if (item.tested) assert.ok(records.includes(item.tested), `${guide.id} ${item.tested}`);
      assert.ok(sectionOf(guide.id).includes(`시험함 · ${guide.tested}`));
    }
  });

  it('공식 도움말만으로 쓴 앱은 시험 날짜 없이 「시험 전 · 공식 도움말만」을 달고, 모든 칸이 시험 전이다', () => {
    const officialOnly = GUIDES.filter((guide) => guide.official);
    assert.deepEqual(officialOnly.map((guide) => guide.id), ['chatgpt-desktop']);
    for (const guide of officialOnly) {
      assert.equal(guide.tested, undefined);
      assert.ok(Object.values(guide.gets).every((level) => level === 'untested'), guide.id);
      assert.ok(guide.sources.every((source) => /^https:\/\/(help\.openai|learn\.chatgpt)\.com\//.test(source.url)), guide.id);
      assert.ok(sectionOf(guide.id).includes('시험 전 · 공식 도움말만'));
      assert.doesNotMatch(sectionOf(guide.id), /시험함 ·/);
      assert.ok(read('README.md').includes(`(https://teachwright.dev/install#${guide.id})`));
      assert.match(read('README.md'), /시험 전 \(공식 도움말만\)/);
    }
  });

  it('시험하지 않은 것은 「시험 전」으로 밝힌다', () => {
    let untested = 0;
    for (const guide of GUIDES) {
      const section = sectionOf(guide.id);
      const count = allItems(guide).filter((item) => item.untested).length;
      untested += count;
      if (count) assert.ok((section.match(/class="tag-untested">시험 전/g) ?? []).length >= count, guide.id);
      for (const item of allItems(guide)) assert.ok(!(item.tested && item.untested), `${guide.id} 둘 다 표시`);
    }
    assert.ok(untested >= 5);
    for (const [key, guide] of GUIDES.flatMap((one) => GET_KINDS.map((kind) => [one.gets[kind.key], one]))) {
      if (key === 'untested') assert.ok(sectionOf(guide.id).includes('? 시험 전'));
    }
  });

  it('공식 도움말은 회사 도움말 주소만, 시험 기록은 저장소 문서로 잇는다', () => {
    const official = /^https:\/\/(support\.claude\.com|help\.openai\.com|learn\.chatgpt\.com|support\.google\.com)\//;
    const repoDoc = /^https:\/\/github\.com\/teachwright\/teachwright\/blob\/main\/docs\//;
    for (const guide of GUIDES) {
      assert.ok(guide.sources.length > 0, guide.id);
      for (const source of guide.sources) assert.ok(official.test(source.url) || repoDoc.test(source.url), source.url);
    }
  });

  it('회사 로고·아이콘 그림을 쓰지 않는다 (Teachwright 로고만)', () => {
    const images = [...page.matchAll(/<img\b[^>]*src="([^"]+)"/g)].map((match) => match[1]);
    assert.deepEqual([...new Set(images)], ['/img/logo.svg'], '메뉴의 Teachwright 로고만');
    const main = page.slice(page.indexOf('<main'), page.indexOf('</main>'));
    assert.doesNotMatch(main, /<(img|picture|object|embed|canvas|svg)\b/i);
    assert.doesNotMatch(page, /url\(/i);
  });
});

describe('앱마다 되는 것 표: README·첫 화면·설치 페이지가 같은 자료', () => {
  const cells = SUPPORT_ROWS.flatMap((row) => SUPPORT_PLACES.map((place) => row.cells[place.id]));
  const expected = cells.map((item) => GET_KINDS.map((kind) => `${kind.short} ${supportText(item.gets[kind.key])}`));
  const tableOf = (html) => html.slice(html.indexOf('<table class="support">'), html.indexOf('</table>', html.indexOf('<table class="support">')));

  it('세 곳의 칸마다 표시가 같다', () => {
    for (const html of [home, page]) {
      const shown = [...tableOf(html).matchAll(/<td>(.*?)<\/td>/g)].map(([, body]) => [...body.matchAll(/<span>(.*?)<\/span><b>(.*?)<\/b>/g)].map((m) => `${m[1]} ${m[2]}`));
      assert.deepEqual(shown, expected);
    }
    const readme = read('README.md');
    const rows = SUPPORT_ROWS.map((row) => readme.split('\n').find((line) => line.startsWith(`| **${row.company}** |`)));
    const shown = rows.flatMap((line) => line.split(' | ').slice(1).map((text) => text.replace(/ \|$/, '').split('<br>').slice(-GET_KINDS.length)));
    assert.deepEqual(shown, expected);
    assert.ok(readme.includes(supportMarkdown().join('\n')));
  });

  it('README 설치 절과 설치 페이지의 맨 위에 있고, 조건과 표시 뜻이 함께 나온다', () => {
    const readme = read('README.md');
    assert.ok(readme.indexOf('## 설치') < readme.indexOf('내 앱에서 무엇이 되나요?') && readme.indexOf('내 앱에서 무엇이 되나요?') < readme.indexOf('어떤 앱을 쓰세요?'));
    assert.ok(page.indexOf('id="support"') < page.indexOf('id="choose"') && home.includes('id="support"'));
    for (const html of [home, page]) {
      for (const note of SUPPORT_NOTES) assert.ok(html.includes(note.html), note.id);
      for (const level of Object.values(SUPPORT_LEVELS)) assert.ok(html.includes(level.meaning), level.label);
    }
  });

  it('「됨·일부」는 직접 시험한 앱의 표시와 같고, 나머지 칸은 시험한 것처럼 쓰지 않는다', () => {
    for (const item of cells) {
      const guide = GUIDES.find((one) => one.id === item.guide);
      if (guide) {
        assert.ok(guide.tested, item.guide);
        assert.deepEqual(item.gets, guide.gets, item.guide);
        continue;
      }
      const levels = Object.values(item.gets);
      assert.ok(levels.every((level) => ['official', 'untested', 'no'].includes(level)));
      if (levels.some((level) => level !== 'untested')) assert.ok(SUPPORT_NOTES.find((note) => note.id === item.note).sources.length, item.note);
    }
  });

  it('회사 로고나 그림을 쓰지 않는다', () => {
    for (const html of [home, page]) assert.doesNotMatch(tableOf(html), /<(img|svg|picture)/);
  });
});

describe('설치 안내: README·문서와 같은 자료', () => {
  it('README.md 와 docs/guide/install.md 의 요약이 자료에서 만든 것과 같다', () => {
    assert.deepEqual(syncSummaries({ write: false }), []);
    const summary = installSummaryMarkdown();
    for (const path of SUMMARY_FILES) assert.ok(read(path).includes(summary), path);
  });

  it('요약은 앱마다 사이트 설치 절로 잇고, 받는 것·업데이트·지우기를 담는다', () => {
    const summary = installSummaryMarkdown();
    for (const guide of GUIDES) {
      assert.ok(summary.includes(`](${INSTALL_PAGE_URL}#${guide.id})`), guide.id);
      for (const item of [...guide.update, ...guide.remove]) assert.ok(summary.includes(htmlToMarkdown(item.html)), guide.id);
    }
    assert.ok(summary.includes('어떤 앱을 쓰세요?'));
    assert.doesNotMatch(summary, /<(?!br>|details>|\/details>|summary>|\/summary>|b>|\/b>|sup>|\/sup>|!--)/);
  });

  it('표시가 한 쌍이 아니면 고치지 않고 오류를 낸다', () => {
    assert.throws(() => replaceSummary('표시 없음'));
    assert.throws(() => replaceSummary(`${SUMMARY_END}\n<!-- install-guide:start -->`));
    const once = replaceSummary('앞\n<!-- install-guide:start -->\n옛 글\n<!-- install-guide:end -->\n뒤');
    assert.ok(once.startsWith('앞\n') && once.endsWith('\n뒤') && !once.includes('옛 글'));
    assert.equal(replaceSummary(once), once);
  });

  it('첫 화면의 설치 단추와 메뉴가 설치 안내 페이지로 간다', () => {
    assert.ok(home.includes('href="/install"'));
    assert.ok(home.includes('내 AI 앱에 설치하기') || home.includes('내 앱에 설치하기'));
    assert.ok(page.includes('<a href="/install" aria-current="page">설치</a>'));
    assert.ok(page.includes('<link rel="canonical" href="https://teachwright.dev/install">'));
  });

  it('라이트·다크와 휴대폰 폭을 다룬다', () => {
    assert.ok(page.includes('prefers-color-scheme:dark'));
    assert.ok(page.includes('@media (max-width:640px)'));
    assert.ok(page.includes('name="viewport"'));
  });
});
