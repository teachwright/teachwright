/** 영문판에만 넣는 글: 한국 학교에서 쓰는 말 풀이와 한국어로 된 것 안내. 사이트와 README.en.md 가 함께 쓴다. */
import { INSTALL_PATH } from '../layout.mjs';
import { markKorean } from './translate.mjs';

export const KOREAN_ONLY = 'The files and texts the skills make, the call words and example prompts, and the detailed guides are in Korean. The tools answer with the original Korean curriculum text.';
export const MENU_NOTE = 'We tested the web apps with a Korean interface. When a Korean menu name comes first, as in “맞춤설정 (Customize)”, the English in parentheses is our translation and your screen may show a different name.';

/** [말, 풀이] */
export const TERMS = [
  ['2022 Revised National Curriculum (2022 개정 교육과정)', 'the national curriculum set by the Korean Ministry of Education for elementary, middle and high schools'],
  ['Achievement standards (성취기준)', 'statements in the national curriculum of what students should learn and be able to do. Each has a code, such as [9과12-01]'],
  ['Achievement levels (성취수준)', 'descriptions of how well a student has met a standard, for example from A to E'],
  ['Hangul files (한글, hwpx)', 'documents for Hangul, the Korean word processor by Hancom that Korean schools use for official documents. In this guide, “Hangul” means this program'],
  ['Subject record (세특)', 'the notes a subject teacher writes on each student\'s abilities and learning in class, part of the official school record'],
  ['Activity record (창체)', 'the notes on creative experiential activities, such as clubs and career activities, in the school record'],
  ['Behavior record (행특)', 'the homeroom teacher\'s overall comments on a student\'s behavior and growth in the school record'],
];

/** 첫 화면의 용어 풀이 절. */
export const termsSection = () => markKorean(`<section id="terms" class="wrap">
<p class="kicker">For readers outside Korea</p>
<h2>Korean school terms</h2>
<p class="sub">Teachwright is built for Korean school teachers and follows Korea's national curriculum. ${KOREAN_ONLY}</p>
<dl class="card terms">${TERMS.map(([term, meaning]) => `<div><dt>${term}</dt><dd>${meaning}.</dd></div>`).join('')}</dl>
</section>`);

/** 설치 안내 머리의 짧은 안내. */
export const installNote = () => markKorean(`<p class="en-note"><b>Built for Korean school teachers.</b> ${KOREAN_ONLY} ${MENU_NOTE} <a href="/#terms">Korean school terms explained</a></p>`);

export const notesMarkdown = () => [
  '## Korean school terms',
  '',
  `Teachwright is built for Korean school teachers and follows Korea's national curriculum. ${KOREAN_ONLY}`,
  '',
  ...TERMS.map(([term, meaning]) => `- **${term}**: ${meaning}.`),
  '',
  `${MENU_NOTE} The website is also available in English: [teachwright.dev/en](https://teachwright.dev/en) and the [install guide](https://teachwright.dev${INSTALL_PATH}).`,
].join('\n').replace('teachwright.dev/install', 'teachwright.dev/en/install');
