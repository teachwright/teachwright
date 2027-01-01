/**
 * 영문판 만들기. 한국어판(page.mjs · install-view.mjs · README.md)이 원본이고, 여기서는 글만 영어로 바꾼다.
 * 한국어를 고치면 이 폴더의 짝도 함께 고쳐야 만들기와 시험이 통과한다.
 */
import { AUDIENCE, SKILLS } from '../content.mjs';
import { RELEASE_PAGE_URL, RELEASE_TAG } from '../install-guide.mjs';
import { renderInstallPage } from '../install-view.mjs';
import { renderNotFound, renderPage } from '../page.mjs';
import { HOME } from './home.mjs';
import { INSTALL } from './install.mjs';
import { notesMarkdown } from './notes.mjs';
import { README_TEXT } from './readme-text.mjs';
import { toEnglishReadme } from './readme.mjs';
import { dictionary, toEnglishPage } from './translate.mjs';

const num = (value) => value.toLocaleString('en-US');
const LEVELS = [['elementary', '초등학교', 'Elementary school'], ['middle', '중학교', 'Middle school'], ['high', '고등학교', 'High school']];

/** 저장소에서 센 숫자가 든 글. 숫자는 두 언어가 같은 값을 쓴다. */
const counted = ({ stats, templates, tools, version }) => [
  [`${AUDIENCE}. 교육과정 MCP와 교사용 스킬 ${SKILLS.length}개를 여러 AI 에이전트에서 똑같이 쓰게 하는 오픈소스 도구 모음. 2022 개정 성취기준 ${num(stats.standards)}개.`,
    `Built for Korean school teachers. An open-source toolkit that makes a curriculum MCP server and ${SKILLS.length} teacher skills work the same way in many AI agents. ${num(stats.standards)} achievement standards from Korea's 2022 Revised National Curriculum.`],
  [`교사용 스킬 ${SKILLS.length}개`, `${SKILLS.length} teacher skills`],
  [`스킬 ${SKILLS.length}개`, `${SKILLS.length} skills`],
  [`도구 ${tools.length}개`, `${tools.length} tools`],
  [`성취기준 ${num(stats.standards)}개 · 과목 ${num(stats.subjects)}개`, `${num(stats.standards)} achievement standards · ${num(stats.subjects)} subjects`],
  ...LEVELS.flatMap(([key, korean, english]) => [
    [`${korean} ${num(stats.levels[key].standards)}`, `${english} ${num(stats.levels[key].standards)}`],
    [`성취기준 · ${num(stats.levels[key].subjects)}과목`, `Achievement standards · ${num(stats.levels[key].subjects)} subjects`],
  ]),
  [`성취기준 ${num(stats.withLevels)}개 · 수준별 문장 ${num(stats.levelStatements)}개`, `${num(stats.withLevels)} achievement standards · ${num(stats.levelStatements)} level statements`],
  [`${num(stats.teachingAssessmentSubjects)}과목`, `${num(stats.teachingAssessmentSubjects)} subjects`],
  [`${num(stats.graphSubjectGroups)}개 교과 · 규칙으로 만든 참고용`, `${num(stats.graphSubjectGroups)} subject groups · rule-based, for reference`],
  [`슬라이드 디자인 ${num(templates.slideDesigns)}종, 학습지 틀 ${num(templates.worksheetFrames)}종, 컬러 디자인 ${num(templates.colorDesigns)}종, 4세대 디자인 ${num(templates.gen4Designs)}종을 이름으로 고릅니다. 요청에 "디자인은 &quot;칠판&quot;으로"처럼 넣으면 됩니다.`,
    `Choose by name from ${num(templates.slideDesigns)} slide designs, ${num(templates.worksheetFrames)} worksheet frames, ${num(templates.colorDesigns)} color designs and ${num(templates.gen4Designs)} fourth-generation designs. Put the name in your request, as in “디자인은 &quot;칠판&quot;으로” (use the “Chalkboard” design).`],
  [`<b>Teachwright</b> ${version} · 코드 MIT · 교육과정 데이터 Teachwright Curriculum Atlas (교육부 고시 원문 기반), CC BY 4.0`,
    `<b>Teachwright</b> ${version} · Code MIT · Curriculum data Teachwright Curriculum Atlas (based on the original Ministry of Education notices), CC BY 4.0`],
];

/** 버전이 든 글. */
const RELEASED = [
  [`오픈소스 · MIT · ${RELEASE_TAG}`, `Open source · MIT · ${RELEASE_TAG}`],
  [`릴리스 ${RELEASE_TAG}`, `Release ${RELEASE_TAG}`],
  [`${RELEASE_TAG} 기준 설치 안내`, `Install guide for ${RELEASE_TAG}`],
  [`Claude·ChatGPT·Gemini·Claude Code·Codex·Antigravity에서 Teachwright를 설치하는 순서. 앱마다 필요한 것, 설치 확인, 자주 막히는 곳. ${RELEASE_TAG} 기준.`,
    `How to install Teachwright, a toolkit built for Korean school teachers, in Claude, ChatGPT, Gemini, Claude Code, Codex and Antigravity: what you need, how to check it, and common problems for each app. For ${RELEASE_TAG}.`],
  [`를 붙였습니다. 내려받는 파일은 <a href="${RELEASE_PAGE_URL}">${RELEASE_TAG} 릴리스</a>에 있습니다.`,
    `. Downloads are on the <a href="${RELEASE_PAGE_URL}">${RELEASE_TAG} release</a> page.`],
  [`<b>플러그인 → 스킬 → 추가 → 컴퓨터에서 업로드</b>에서 스킬 zip(예: <code>lesson-plan.zip</code>)을 풀지 않고 하나씩 올립니다. 새 대화에서 입력칸 오른쪽의 모델 선택을 <b>높음</b>으로 올리고(입력칸에 「ChatGPT로 Work 시작」이 보임), <code>@lesson</code>처럼 쳐서 스킬을 고른 뒤 부탁합니다. 학교 한글 양식(hwpx)을 함께 올리면 그 양식에 채웁니다. 2026-12-26 Plus 요금제 웹에서 v0.1.1 학습지와 수업지도안 두 스킬로 시험했습니다. 직접 만든 예시 양식의 표와 글자 모양이 그대로였고, 파일이 모두 한글 2024에서 열렸습니다. 학습지 zip은 시험 도구의 크기 제한 때문에 장면 그림 묶음을 뺀 판으로 시험했습니다. 2027-01-01에는 Pro 요금제 웹에서 v1.2.0 행특, 세특, 창체 스킬로 초안을 고쳤고, 생각 단계가 「Medium」이어도 됐습니다. 나머지 5개 스킬은 시험 전입니다. zip은 ${RELEASE_TAG} 릴리스에서 받습니다.`,
    `At <b>Plugins (플러그인) → Skills (스킬) → Add (추가) → Upload from your computer (컴퓨터에서 업로드)</b>, upload the skill zips (for example <code>lesson-plan.zip</code>) one at a time without unzipping them. In a new chat, raise the model setting to the right of the message box to <b>높음 (High)</b> (the message box shows “ChatGPT로 Work 시작”, start Work with ChatGPT), type something like <code>@lesson</code> to pick a skill, and make your request. If you also upload your school's Hangul form (hwpx), it fills in that form. We tested two skills, worksheet and lesson plan, from v0.1.1 on 2026-12-26 on the web with a Plus plan. The tables and text styles of the sample form we made stayed as they were, and all the files opened in Hangul 2024. Because of a size limit in our test tool, we tested the worksheet zip without its scene picture pack. On 2027-01-01, on the web with a Pro plan, we revised a draft with the v1.2.0 behavior, subject and activity record skills, and it worked with the “Medium” thinking level. The other 5 skills have not been tested. Get the zips from the ${RELEASE_TAG} release.`],
];

/** 사이트와 README 가 함께 쓰는 사전. inputs 는 build.mjs 의 siteInputs(). */
export const siteDictionary = (inputs) => dictionary(HOME, INSTALL, RELEASED, counted(inputs));

/** 영문판 페이지 셋. used 를 주면 쓴 짝을 모은다. */
export function renderEnglishPages(inputs, used) {
  const map = siteDictionary(inputs);
  return {
    home: toEnglishPage(renderPage({ ...inputs, lang: 'en' }), map, used),
    install: toEnglishPage(renderInstallPage({ ...inputs, lang: 'en' }), map, used),
    notFound: toEnglishPage(renderNotFound('en'), map, used),
  };
}

/** README.md 글을 README.en.md 글로. */
export const englishReadme = (readme, inputs, used) => toEnglishReadme(readme, {
  shared: siteDictionary(inputs), own: README_TEXT, notes: notesMarkdown(), used,
});
