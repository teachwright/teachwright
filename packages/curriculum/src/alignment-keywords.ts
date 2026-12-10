/**
 * 정렬 점검(checkAlignment)에 쓰는 핵심 낱말 뽑기.
 * 형태소 분석기 없이 규칙만 쓴다: 어절로 나누고, 조사·어미를 떼고, 흔한 낱말을 뺀 2글자 이상 낱말을 남긴다.
 * 그래서 완벽하지 않다 (예: "자연재해" 같은 낱말의 끝 글자를 조사로 잘못 뗄 수 있다).
 * 뗀 낱말은 원래 낱말의 앞부분이므로, 글에서 찾을 때(부분 문자열 비교)는 그대로 맞는다.
 *
 * 검색 색인(search-index.ts)은 글자 위치 색인이라 낱말 나누기가 없다. 비교용 정규화(normalizeText)만 함께 쓴다.
 */
import { normalizeText } from './text.js';

const MIN_KEYWORD_LENGTH = 2;

/** 용언 어미. 떼고 남은 앞부분이 명사형 낱말이다 ("정비하고" → "정비"). 긴 것부터 맞춘다. */
const VERB_ENDINGS = [
  '함으로써', '하였으며', '하였음을', '하였으나', '하였음', '하였다', '하였고', '하고자', '하려고', '하므로', '했음', '하도록', '하려는', '하면서', '하거나', '하는지', '되도록', '되었다', '되면서', '시키는', '시키고', '시킨다', '스러운',
  '한다', '하다', '하고', '하며', '하여', '하는', '하기', '하게', '하지', '하면', '했다', '해야', '해서', '하되', '하던', '함을', '함에',
  '된다', '되는', '되어', '되고', '되며', '되지', '시켜', '로운',
  '할', '한', '함', '해', '된', '될', '됨',
] as const;

/** 조사. 긴 것부터 맞춘다. */
const PARTICLES = [
  '으로부터', '에서부터', '으로서', '으로써', '에서의', '에서는', '에서도', '에게서', '으로의', '으로는', '에서', '에게', '으로', '로서', '로써', '로의', '로는',
  '부터', '까지', '처럼', '보다', '마다', '이나', '이며', '이고', '이란', '이라는', '에는', '에도', '에의', '와의', '과의', '와는', '과는', '들이', '들을', '들의', '들은', '들과',
  '을', '를', '이', '가', '은', '는', '의', '에', '와', '과', '로', '도', '만', '들', '적',
] as const;

/**
 * 끝 글자가 조사·어미와 같지만 낱말의 일부인 흔한 낱말. 받침 규칙(아래 PARTICLE_NEEDS)으로 가를 수 없는 것만 적는다.
 * (다 적을 수는 없다. 빠진 낱말은 앞부분만 남지만 글에서 찾는 데는 지장이 없다.)
 */
const PROTECTED_WORDS = new Set([
  '의의', '회의', '합의', '정의', '논의', '협의', '창의', '강의', '동의', '편의', '결의', '거의', '성과', '학과', '통과', '경과', '초과', '놀이', '풀이', '먹이', '높이', '길이', '넓이', '깊이',
  '제도', '태도', '정도', '지도', '속도', '온도', '밀도', '농도', '각도', '구도', '용도', '의도', '시도', '한도', '강도', '빈도', '습도', '위도', '경도', '고도', '반도', '궤도', '도로', '피로',
  '권한', '제한', '북한', '남한', '무한', '유한', '극한', '역할', '분할', '포함', '불만', '비만', '공적', '업적', '목적', '면적', '실적', '성적', '흔적', '유적', '누적', '서적', '국적', '아들',
]);
/** 앞에 다른 말이 붙어도(민주주의, 자연재해) 떼지 않는 끝말. */
const PROTECTED_ENDINGS = ['주의', '결과', '효과', '재해', '피해', '이해', '오해', '견해', '침해', '손해', '독해', '분해', '난이도'] as const;

/** 핵심 낱말로 보지 않는 흔한 말 (조사·어미를 뗀 꼴). 성취기준·해설 문장에 두루 나오는 말과 기능어다. */
const STOPWORDS = new Set([
  '있다', '없다', '있는', '없는', '있음', '있도록', '있게', '같은', '같이', '다른', '어떤', '어떻게', '무엇', '이러', '그러', '이를', '이에', '이와', '그리고', '또한', '아울러', '한편', '특히', '이때',
  '통해', '통하여', '통한', '대한', '대해', '대하여', '위해', '위하여', '위한', '관한', '관해', '관하여', '따라', '따른', '따르', '의한', '의해', '비롯', '바탕', '토대', '중심', '기초', '근거',
  '다양', '여러', '여러가지', '가지', '각각', '서로', '모두', '함께', '스스로', '직접', '실제', '주요', '기본', '일반', '전반', '관련', '사례', '경우', '측면', '과정', '방법', '내용', '의미', '필요', '중요', '특징',
  '성취기준', '학습', '학생', '수업', '교사', '설정', '강조', '유의', '초점', '중점', '주안점', '고려', '지도', '다룬다', '다루', '다룰', '다루도록', '살펴', '살펴본다', '살펴보', '알아본다', '알아보',
  '한다', '하다', '하고', '하며', '하여', '하는', '하기', '된다', '되는', '이다', '아니라', '등의', '등을', '등이', '등에',
  '맞게', '맞는', '알고', '듣고', '읽고', '갖고', '쉬운', '간단', '속에서', '나타나', '나타난', '나타내', '찾아', '가지고', '관련지어', '또는', '담긴', '보는', '않는', '않고', '미치', '미친',
  '구할', '구하고', '구하여', '쓴다', '그릴', '내어', '살펴보고', '살펴보며', '알아보고', '찾아보고', '나타내고', '나타낼', '있고', '있으며', '있는지', '있어', '만들어', '만들고', '찾고', '들어', '듣거나',
  '바르게', '새로운', '새롭게', '주어진', '쉽고', '세우고', '쓰고', '읽으며', '들으며', '익히도록', '드러나지', '숨겨진', '들음', '기르기', '동안', '위해서', '통해서', '더불어', '알맞게', '올바르게',
  '자연스럽게', '자유롭게', '이루어지', '만들어지', '달라지', '갖추어', '담아', '무엇인지', '연결지어', '연관지어', '맞추어', '구나', '쓰기', '듣기', '읽기', '말하기',
  '능력', '태도', '기른다', '기르', '기를', '가진다', '갖는다', '지닌다', '갖추', '갖춘다', '함양', '이상', '이하', '우리', '자신', '때문', '가능', '적절', '올바른', '바람직', '이전', '이후',
]);

/** 받침이 있어야 붙는 조사와 받침이 없어야 붙는 조사. 앞 글자의 받침과 맞지 않으면 조사가 아니라 낱말의 끝 글자다 (국가, 효과, 차이, 마을). */
const PARTICLE_NEEDS: Readonly<Record<string, 'final' | 'open' | 'openOrRieul'>> = {
  을: 'final', 은: 'final', 이: 'final', 과: 'final', 으로: 'final', 이나: 'final', 이며: 'final', 이고: 'final', 이란: 'final', 이라는: 'final',
  를: 'open', 는: 'open', 가: 'open', 와: 'open', 로: 'openOrRieul',
};
/** 조사를 뗀 뒤에도 남을 수 있는 접미사 ("비판적으로" → "비판적" → "비판"). */
const SECOND_SUFFIXES = ['적', '들'] as const;
/** 한 글자 낱말 뒤에 붙었다고 볼 만큼 확실한 조사 (받침 규칙이 없는 것 가운데). 나머지(도, 만, 들, 적)는 두 글자 낱말에서 떼지 않는다. */
const SURE_PARTICLES = new Set(['의', '에']);

const HANGUL_START = 0xac00;
const HANGUL_END = 0xd7a3;
const FINALS_PER_SYLLABLE = 28;
const RIEUL_FINAL = 8;

/** 조사 앞 글자의 받침이 그 조사와 맞는지. 한글이 아니면(숫자, 영문) 맞는다고 본다. */
function fitsParticle(before: string, particle: string): boolean {
  const need = PARTICLE_NEEDS[particle];
  const code = before.charCodeAt(before.length - 1);
  if (need === undefined || code < HANGUL_START || code > HANGUL_END) return true;
  const final = (code - HANGUL_START) % FINALS_PER_SYLLABLE;
  if (need === 'final') return final !== 0;
  return final === 0 || (need === 'openOrRieul' && final === RIEUL_FINAL);
}

/** 끝 글자로 묶은 목록 (순서 유지). 어절마다 모든 어미·조사를 견주지 않고 끝 글자가 같은 것만 견주려고 만든다. */
function byLastChar(items: readonly string[]): ReadonlyMap<string, readonly string[]> {
  const groups = new Map<string, string[]>();
  for (const item of items) {
    const last = item[item.length - 1]!;
    const group = groups.get(last);
    if (group) group.push(item);
    else groups.set(last, [item]);
  }
  return groups;
}
const NONE: readonly string[] = [];
const VERB_ENDINGS_BY_LAST = byLastChar(VERB_ENDINGS);
const PARTICLES_BY_LAST = byLastChar(PARTICLES);
const PROTECTED_ENDINGS_BY_LAST = byLastChar(PROTECTED_ENDINGS);
const lastOf = (word: string): string => word[word.length - 1] ?? '';

const isProtected = (word: string): boolean => (
  PROTECTED_WORDS.has(word) || (PROTECTED_ENDINGS_BY_LAST.get(lastOf(word)) ?? NONE).some((ending) => word.endsWith(ending))
);

/** 용언 어미를 뗀다. 맞는 어미가 없거나 남는 것이 너무 짧으면 null. */
function stripVerbEnding(word: string): string | null {
  if (isProtected(word)) return null;
  const ending = (VERB_ENDINGS_BY_LAST.get(lastOf(word)) ?? NONE).find((item) => word.length - item.length >= MIN_KEYWORD_LENGTH && word.endsWith(item));
  return ending === undefined ? null : word.slice(0, -ending.length);
}

/** 조사를 뗀다. 한 글자만 남으면 핵심 낱말이 아니므로 빈 글자를 준다 ("수의", "삶과", "말이나"). */
function stripParticle(word: string): string {
  if (isProtected(word)) return word;
  for (const particle of PARTICLES_BY_LAST.get(lastOf(word)) ?? NONE) {
    if (!word.endsWith(particle) || word.length <= particle.length) continue;
    const rest = word.slice(0, -particle.length);
    if (!fitsParticle(rest, particle)) continue;
    if (rest.length >= MIN_KEYWORD_LENGTH) {
      const second = isProtected(rest) ? undefined : SECOND_SUFFIXES.find((suffix) => rest.length - suffix.length >= MIN_KEYWORD_LENGTH && rest.endsWith(suffix));
      return second === undefined ? rest : rest.slice(0, -second.length);
    }
    return particle.length >= 2 || particle in PARTICLE_NEEDS || SURE_PARTICLES.has(particle) ? '' : word;
  }
  return word;
}

/** 어절 하나에서 낱말의 앞부분(명사형)을 얻는다. 용언으로 보이면 verb 가 true 다. 핵심 낱말이 못 되면 stem 이 빈 글자다. */
export function stemWord(word: string): { stem: string; verb: boolean } {
  const verbStem = stripVerbEnding(word);
  if (verbStem !== null) return { stem: stripParticle(verbStem), verb: true };
  // "~다"로 끝나는 세 글자 이상 어절은 서술어로 본다 (기른다, 살펴본다).
  if (word.length >= 3 && word.endsWith('다')) return { stem: word, verb: true };
  return { stem: stripParticle(word), verb: false };
}

/**
 * 글에서 핵심 낱말을 뽑는다 (나온 순서, 중복 없음).
 * verbStems 에 든 낱말(예: 인지 수준 동사의 어간 "파악", "분석")은 서술어로 쓰였을 때만 뺀다.
 */
export function extractKeywords(text: string, verbStems: ReadonlySet<string> = new Set()): string[] {
  const words = normalizeText(text).split(/[^0-9a-z가-힣]+/).filter((word) => word !== '');
  const found = new Set<string>();
  for (const word of words) {
    const { stem, verb } = stemWord(word);
    if (stem.length < MIN_KEYWORD_LENGTH || /^\d+$/.test(stem)) continue;
    if (STOPWORDS.has(stem) || STOPWORDS.has(word)) continue;
    if (verb && (verbStems.has(stem) || stem.endsWith('다'))) continue;
    found.add(stem);
  }
  return [...found];
}
