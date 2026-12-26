/**
 * 2026-12-26 전에 쓰던 과목 이름·과목 id·교과(군) 이름·학년(군) 표기를 지금 이름으로 잇는 표.
 * 지금 이름은 고시의 제목을 그대로 쓴다(규칙: tools/national-standards/README.md). 이미 나간 스킬과 저장된 문서, 교사의 지난 대화에
 * 예전 이름과 id 가 남아 있어, 그 이름으로 물어도 같은 과목을 찾게 한다. 답에는 늘 지금 이름만 나간다.
 */
import type { SchoolLevel, Standard } from './types.js';
import { squash } from './text.js';

interface FormerSubject { level: SchoolLevel; group: string; name: string; now: readonly string[] }

const FORMER_SUBJECTS: readonly FormerSubject[] = [
  { level: 'elementary', group: '사회', name: '사회(4학년)', now: ['사회'] },
  { level: 'elementary', group: '사회', name: '사회(5~6학년)', now: ['사회'] },
  { level: 'elementary', group: '실과', name: '실과(초등 5~6학년)', now: ['실과'] },
  { level: 'middle', group: '기술·가정', name: '기술·가정(중학교 공통)', now: ['기술·가정'] },
  { level: 'middle', group: '정보', name: '정보(중학교 공통)', now: ['정보'] },
  { level: 'high', group: '과학', name: '유전', now: ['생물의 유전'] },
  { level: 'high', group: '국어', name: '공통국어1, 공통국어2', now: ['공통국어1', '공통국어2'] },
  { level: 'high', group: '수학', name: '공통수학1, 공통수학2', now: ['공통수학1', '공통수학2'] },
  { level: 'high', group: '수학', name: '기본수학1, 기본수학2', now: ['기본수학1', '기본수학2'] },
  { level: 'high', group: '영어', name: '공통영어1·2', now: ['공통영어1', '공통영어2'] },
  { level: 'high', group: '영어', name: '기본영어1·2', now: ['기본영어1', '기본영어2'] },
  { level: 'high', group: '기술·가정', name: '기술·가정(고등 일반선택)', now: ['기술·가정'] },
  { level: 'high', group: '정보', name: '정보(고등 일반선택)', now: ['정보'] },
  ...['로봇과 공학세계(진로선택)', '생활과학 탐구(진로선택)', '생애 설계와 자립(융합선택)', '아동발달과 부모(융합선택)', '지식 재산 일반(융합선택)', '창의 공학 설계(융합선택)']
    .map((name): FormerSubject => ({ level: 'high', group: '기술·가정', name, now: [name.replace(/\(.*\)$/, '')] })),
  ...['데이터 과학(진로선택)', '인공지능 기초(진로선택)', '소프트웨어와 생활(융합선택)']
    .map((name): FormerSubject => ({ level: 'high', group: '정보', name, now: [name.replace(/\(.*\)$/, '')] })),
];

interface FormerGroup { name: string; now: readonly string[]; level: SchoolLevel }

const FORMER_GROUPS: readonly FormerGroup[] = [
  ...['과학', '체육', '예술', '외국어', '국제'].map((track): FormerGroup => ({ name: `${track}계열전문`, now: [`${track} 계열`], level: 'high' })),
  { name: '통합교과', now: ['바른 생활', '슬기로운 생활', '즐거운 생활'], level: 'elementary' },
  { name: '교양', now: ['선택'], level: 'middle' }, // 중학교 환경·보건·진로와 직업. 고등학교 '교양'은 지금도 쓰는 이름이다
];

const FORMER_GRADE_NAMES: Readonly<Record<string, string>> = {
  '초1-2': '초등학교 1~2학년', '초3-4': '초등학교 3~4학년', '초5-6': '초등학교 5~6학년',
  '중1-3': '중학교 1~3학년', 고공통: '고등학교 공통 과목', 고선택: '고등학교 선택 과목',
};
/** 지금 쓰는 학년(군) 값과, 예전 스킬이 보내는 줄임 표기 (순서가 서로 맞다). */
export const GRADE_GROUPS: readonly string[] = Object.values(FORMER_GRADE_NAMES);
export const FORMER_GRADE_GROUPS: readonly string[] = Object.keys(FORMER_GRADE_NAMES);

/** 예전 줄임 표기면 지금 학년(군) 값으로, 아니면 받은 그대로. */
export function currentGradeGroup(value: string): string {
  return Object.hasOwn(FORMER_GRADE_NAMES, value) ? FORMER_GRADE_NAMES[value]! : value;
}

const idOf = (level: string, group: string, name: string): string => `${level}:${group}:${name}`;

/** 예전 과목 id 가 지금 가리키는 과목 id 들. 예전 id 가 아니면 빈 배열. */
export function idsForFormerId(id: string): string[] {
  const [level = '', group = '', ...rest] = id.trim().split(':');
  const name = rest.join(':');
  const subject = FORMER_SUBJECTS.find((item) => item.level === level && item.group === group && item.name === name);
  if (subject) return subject.now.map((now) => idOf(level, group, now));
  const renamed = FORMER_GROUPS.find((item) => item.level === level && item.name === group);
  if (!renamed) return [];
  return [idOf(level, renamed.now.length === 1 ? renamed.now[0]! : name, name)]; // 통합교과: 교과(군) 이름이 과목 이름과 같다
}

/** 예전 과목 이름이 지금 가리키는 과목 id 들. 예전 이름이 아니면 빈 배열. */
export function idsForFormerName(name: string): string[] {
  const wanted = squash(name);
  return FORMER_SUBJECTS.filter((item) => squash(item.name) === wanted).flatMap((item) => item.now.map((now) => idOf(item.level, item.group, now)));
}

/**
 * 교과(군) 조건이 받아들이는 이름들. 지금 이름은 squash 한 꼴, 예전 이름이 가리키는 것은 '학교급:이름' 꼴이다.
 * 학교급을 함께 두어, '교양'이 중학교 '선택'(환경·보건·진로와 직업)까지 받으면서 다른 학교급의 것은 섞지 않는다.
 */
export function subjectGroupKeys(name: string): Set<string> {
  const wanted = squash(name);
  const former = FORMER_GROUPS.filter((item) => squash(item.name) === wanted);
  return new Set([wanted, ...former.flatMap((item) => item.now.map((now) => `${item.level}:${squash(now)}`))]);
}

export function inSubjectGroup(keys: ReadonlySet<string>, schoolLevel: SchoolLevel, groupKey: string): boolean {
  return keys.has(groupKey) || keys.has(`${schoolLevel}:${groupKey}`);
}

/** 두 과목으로 나뉜 예전 이름("공통영어1·2", "공통수학1, 공통수학2")을 두 과목이 함께 갖는 말("공통영어")로 바꾼 검색어. */
const SPLIT_NAMES = FORMER_SUBJECTS.filter((item) => item.now.length > 1).map((item) => {
  const base = item.now[0]!.slice(0, -1);
  return { base, pattern: new RegExp(`${base}\\s*1\\s*[·,]\\s*(?:${base}\\s*)?2`, 'g') };
});
export function withoutSplitNames(query: string): string {
  return SPLIT_NAMES.reduce((text, { base, pattern }) => text.replace(pattern, base), query);
}

/** 지금 이름에 예전 이름을 보탠 글. 한쪽이 다른 쪽을 품으면 긴 쪽만 써서 같은 낱말이 두 번 세어지지 않게 한다. */
const withFormer = (now: string, former: readonly string[]): string[] => {
  const extra = former.filter((name) => !now.includes(name));
  return extra.some((name) => name.includes(now)) ? extra : [now, ...extra];
};

/** 검색 색인의 과목 칸 글: 지금 이름과 교과(군), 그리고 예전 이름. */
export function subjectSearchText(standard: Pick<Standard, 'subject' | 'subjectGroup' | 'schoolLevel'>): string {
  const { subject, subjectGroup, schoolLevel } = standard;
  const names = FORMER_SUBJECTS.filter((item) => item.level === schoolLevel && item.group === subjectGroup && item.now.length === 1 && item.now.includes(subject)).map((item) => squash(item.name)); // 나뉜 이름을 넣으면 1과 2가 서로의 검색에 섞인다
  const groups = FORMER_GROUPS.filter((item) => item.level === schoolLevel && item.now.includes(subjectGroup)).map((item) => squash(item.name));
  const group = names.length > 1 && subject === subjectGroup ? [] : withFormer(squash(subjectGroup), groups); // 초등 사회: 예전 이름 둘에 이미 들어 있다
  return [...withFormer(squash(subject), names), ...group].join('');
}
