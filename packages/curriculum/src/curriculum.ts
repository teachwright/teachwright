import { AchievementLevelIndex, type AchievementLevelCounts, type AchievementLevelLookup } from './achievement-levels.js';
import { DeferredAchievementLevelIndex, oncePerSubject } from './deferred.js';
import { CurriculumInputError } from './errors.js';
import { currentGradeGroup, idsForFormerId, idsForFormerName, inSubjectGroup, subjectGroupKeys, subjectSearchText, withoutSplitNames } from './former-names.js';
import type { CurriculumPack } from './pack-data.js';
import { limitLookups, planQuery, type QueryPlan } from './query-expansion.js';
import { TextIndex, type CountBuffers } from './search-index.js';
import { abbreviationOfCode, normalizeCode, normalizeText, romanHyphenFreeCode, splitTerms, squash, withoutRomanHyphen } from './text.js';
import type {
  AchievementLevelsData, AreaAchievementLevels, Citation, CoreIdea, CoreIdeaGroup, Framework, MatchField, SearchFilters, SearchHit, SearchOptions,
  SearchResult, Standard, StandardAchievementLevels, Subject, SubjectDetail, TeachingAssessment,
} from './types.js';

export const DEFAULT_SEARCH_LIMIT = 10;
export const MAX_SEARCH_LIMIT = 50;
/**
 * 한 번에 찾을 낱말(중복 뺀 것) 수 상한. 검색 시간이 낱말 수에 비례하므로,
 * 요청당 CPU 시간이 짧은 곳(Cloudflare Workers 무료 요금제 10 ms)에서도 돌게 막는다.
 */
export const MAX_SEARCH_TERMS = 10;

/** 검색 옵션에 질의 확장 스위치를 더한 것. expand 를 켜면 조사·동의어·학년 표시·띄어쓰기를 풀어서 찾는다. */
export interface ExpandableSearchOptions extends SearchOptions {
  expand?: boolean;
}

/** 낱말 하나가 어느 칸에서 발견됐는지에 따른 점수. 성취기준 문장을 가장 무겁게 본다. */
const FIELD_WEIGHTS: Record<MatchField, number> = { code: 30, statement: 10, area: 6, subject: 4, explanation: 2 };
/** 점수를 매기고 matchedIn 을 채우는 칸 순서. 결과의 matchedIn 순서가 이 순서(낱말 순서 다음)를 따른다. */
const FIELDS = Object.keys(FIELD_WEIGHTS) as MatchField[];
const EXACT_CODE_BONUS = 100;
/** 질의에 학년(초5, 중2 …)·학교급(초등, 고등학교 …)이 있을 때 맞는 성취기준에 더하는 점수 (확장 검색만). */
const GRADE_GROUP_BONUS = 12;
const SCHOOL_LEVEL_BONUS = 12;
/** 대신할 말(조사를 뗀 줄기, 동의어)로 찾았을 때 점수 비율 (분자/분모). 원래 낱말이 든 성취기준이 앞서게 한다. */
const DERIVED_SCORE_NUMERATOR = 7;
const DERIVED_SCORE_DENOMINATOR = 10;
const WHOLE_QUERY_BONUS = 15;
const MAX_REPEAT_BONUS = 3;
/** 계수 정렬 칸 수 상한. 넘으면(낱말·점수가 아주 많을 때) 비교 함수 정렬로 돌아간다. */
const MAX_SORT_BUCKETS = 1 << 20;

interface IndexedStandard {
  standard: Standard;
  position: number;
  text: Record<MatchField, string>;
  /** squash 한 교과(군) 이름 (subjectGroup 조건 비교용) */
  subjectGroupKey: string;
  /** 로마 숫자 뒤 하이픈을 뺀 코드 (비슷한 코드 제안용) */
  romanHyphenFreeCode: string;
}

/** 검색 한 번의 낱말 점수. 배열 위치 = 성취기준 순서(position). */
interface TermScores {
  score: Int32Array;
  matchedTerms: Int32Array;
  /** matchedIn 을 찾은 순서대로 담은 수 (8진수 자리마다 FIELDS 번호 + 1) */
  fieldOrder: Int32Array;
  /** 낱말이 하나라도 든 성취기준 위치들 */
  found: Int32Array;
  foundCount: number;
}

function decodeFields(order: number): MatchField[] {
  const fields: MatchField[] = [];
  for (let rest = order; rest > 0; rest = Math.floor(rest / 8)) fields.unshift(FIELDS[(rest % 8) - 1]!);
  return fields;
}

interface IndexedSubject {
  subject: Subject;
  /** 비교용 이름들: 전체 이름, 괄호를 뗀 이름, "A, B" 와 "A1·2" 를 나눈 이름 */
  names: string[];
}

/**
 * 다른 고시 원문에서 들여온 성취기준의 별책 표기 (예: "별책23(2015-74호)", "별책24(2024-1호)").
 * 이 성취기준(한국 외국어·국제 계열 선택 과목)은 로마 숫자 뒤 하이픈을 빼거나 넣어 적어도 찾는다.
 * 고시 원문은 제2외국어를 [12독회Ⅰ-01-01], 영어를 [12심영Ⅰ01-01] 로 적고, 성취수준 자료(NCIC 1847~1856)는 모두 하이픈 없이 적는다.
 * 2022 개정 별책 과목(영어Ⅰ [12영Ⅰ-01-01], 미적분Ⅰ 등)은 넣지 않는다: [12영Ⅰ01-01] 은 2015 개정 영어Ⅰ 의 다른 성취기준 코드다.
 */
const BORROWED_BOOK = /\(\d{4}-\d+호\)$/;
/** 2022 개정이 2015 개정 고시(제2015-74호)의 문장을 그대로 쓰는 과목(외국어 계열 등). 2022가 새로 정한 성취기준보다 뒤에 보여 준다. */
const FROM_2015_BOOK = /\(2015-\d+호\)$/;

export type CurriculumEdition = '2022' | '2015';
/** 성취기준이나 과목의 문장이 어느 개정 고시에서 온 것인지. */
export const editionOf = (item: { source?: { book?: string | null | undefined } | undefined }): CurriculumEdition => (
  FROM_2015_BOOK.test(item.source?.book ?? '') ? '2015' : '2022'
);

function subjectNameVariants(name: string): string[] {
  const parts = name.split(', ').flatMap((part) => {
    const numbered = part.match(/^(.*?)(\d)·(\d)$/);
    return numbered ? [`${numbered[1]}${numbered[2]}`, `${numbered[1]}${numbered[3]}`] : [part];
  });
  return [...new Set([name, ...parts, ...parts.map((part) => part.replace(/\(.*\)$/, ''))].map(squash))];
}

function levelLookup(pack: CurriculumPack): AchievementLevelLookup | null {
  if (pack.achievementLevels) return new AchievementLevelIndex(pack.achievementLevels);
  return pack.deferred?.achievementLevels ? new DeferredAchievementLevelIndex(pack.deferred.achievementLevels) : null;
}

function teachingLookup(pack: CurriculumPack): ((subjectId: string) => readonly TeachingAssessment[]) | null {
  if (!pack.teachingAssessment) {
    const deferred = pack.deferred?.teachingAssessment;
    return deferred ? oncePerSubject((subjectId) => deferred.load(subjectId)) : null;
  }
  const bySubject = new Map<string, TeachingAssessment[]>();
  for (const item of pack.teachingAssessment) {
    for (const subjectId of item.subjectIds) {
      const list = bySubject.get(subjectId);
      if (list) list.push(item);
      else bySubject.set(subjectId, [item]);
    }
  }
  return (subjectId) => bySubject.get(subjectId) ?? [];
}

/** 한 나라 팩 한 판을 조회·검색하는 엔진. 데이터는 바꾸지 않는다. */
export class Curriculum {
  readonly country: string;
  readonly version: string;
  readonly framework: Framework;

  private readonly standards: IndexedStandard[];
  /**
   * 다섯 칸(FIELDS 순서)의 글을 칸마다 성취기준 수만큼 이어 담은 글자 위치 색인.
   * 칸 f 의 성취기준 p 는 문서 번호 f × 성취기준 수 + p 다. 검색이 매번 모든 성취기준을 훑지 않게 한다.
   */
  private readonly textIndex: TextIndex;
  /** 과목 id 별 성취기준 (데이터 순서). */
  private readonly standardsBySubject = new Map<string, Standard[]>();
  private readonly subjects: IndexedSubject[];
  private readonly coreIdeas: CoreIdea[];
  private readonly byCode = new Map<string, Standard[]>();
  /** 성취기준 코드가 쓰는 과목 약칭 ([9과01-01] 의 "과"). 없는 코드가 다른 개정판 코드처럼 보이는지 가릴 때 쓴다. */
  private readonly codeAbbreviations = new Set<string>();
  /** 로마 숫자 뒤 하이픈을 뺀 코드로 찾는 색인 (BORROWED_BOOK 성취기준만). byCode 에 없을 때만 쓴다. */
  private readonly byRomanHyphenFreeCode = new Map<string, Standard[]>();
  private readonly byId = new Map<string, Standard>();
  private readonly subjectById = new Map<string, Subject>();
  private readonly coreIdeaById = new Map<string, CoreIdea>();
  /** 선택 묶음인 성취수준 색인. 싣지 않았으면 null */
  private readonly levels: AchievementLevelLookup | null;
  /** 선택 묶음인 교수⋅학습 및 평가를 과목 id 로 찾는 함수. 싣지 않았으면 null */
  private readonly teachingFor: ((subjectId: string) => readonly TeachingAssessment[]) | null;

  constructor(pack: CurriculumPack) {
    this.country = pack.country;
    this.version = pack.version;
    this.framework = pack.framework;
    this.coreIdeas = pack.coreIdeas;
    this.standards = pack.standards.map((standard, position) => ({
      standard,
      position,
      text: {
        code: normalizeCode(standard.code),
        statement: squash(standard.statement),
        area: squash(standard.area ?? ''),
        subject: subjectSearchText(standard),
        explanation: squash(standard.explanation ?? ''),
      },
      subjectGroupKey: squash(standard.subjectGroup),
      romanHyphenFreeCode: romanHyphenFreeCode(standard.code),
    }));
    this.subjects = pack.subjects.map((subject) => ({ subject, names: subjectNameVariants(subject.name) }));
    for (const { standard, text } of this.standards) {
      this.byId.set(standard.id, standard);
      this.codeAbbreviations.add(abbreviationOfCode(text.code));
      const list = this.byCode.get(text.code);
      if (list) list.push(standard);
      else this.byCode.set(text.code, [standard]);
      if (/[ivx]/.test(text.code) && BORROWED_BOOK.test(standard.source?.book ?? '')) {
        const loose = romanHyphenFreeCode(standard.code);
        const same = this.byRomanHyphenFreeCode.get(loose);
        if (same) same.push(standard);
        else this.byRomanHyphenFreeCode.set(loose, [standard]);
      }
    }
    for (const subject of pack.subjects) this.subjectById.set(subject.id, subject);
    for (const { standard } of this.standards) {
      const list = this.standardsBySubject.get(standard.subjectId);
      if (list) list.push(standard);
      else this.standardsBySubject.set(standard.subjectId, [standard]);
    }
    this.textIndex = new TextIndex(FIELDS.flatMap((field) => this.standards.map(({ text }) => text[field])));
    for (const idea of pack.coreIdeas) this.coreIdeaById.set(idea.id, idea);
    this.levels = levelLookup(pack);
    this.teachingFor = teachingLookup(pack);
  }

  /** 교수⋅학습 및 평가 선택 묶음이 실려 있는지. 없으면 teachingAssessmentFor 는 늘 빈 배열을 준다. */
  hasTeachingAssessment(): boolean {
    return this.teachingFor !== null;
  }

  /**
   * 과목에 이어진 교수⋅학습 및 평가 (고시 원문). 보통 하나이고, 없으면 빈 배열.
   * 초·중학교 공통 교육과정처럼 원문 과목 하나가 여러 과목에 걸치면 다른 학교급의 영역도 함께 들어 있다.
   */
  teachingAssessmentFor(subjectId: string): TeachingAssessment[] {
    return [...(this.teachingFor?.(subjectId) ?? [])];
  }

  /** 성취수준 선택 묶음이 실려 있는지. 없으면 아래 성취수준 메서드는 모두 빈 값을 준다. */
  hasAchievementLevels(): boolean {
    return this.levels !== null;
  }

  /** 성취수준 묶음의 이용 조건과 원 자료 목록. 싣지 않았으면 null. */
  achievementLevelsInfo(): Pick<AchievementLevelsData, 'license' | 'sources'> | null {
    return this.levels ? { ...this.levels.info } : null;
  }

  /** 성취기준 하나의 성취기준별 성취수준. 없으면 undefined. */
  standardLevelsFor(standard: Standard): StandardAchievementLevels | undefined {
    return this.levels?.forStandard(standard);
  }

  /** 성취기준이 든 영역의 영역별 성취수준. */
  areaLevelsFor(standard: Standard): AreaAchievementLevels[] {
    return this.levels?.areasForStandard(standard) ?? [];
  }

  /** 과목 하나의 성취수준 개수. 진술문은 읽지 않는다. */
  achievementLevelCounts(subjectId: string): AchievementLevelCounts {
    return this.levels?.countsForSubject(subjectId) ?? { standardLevels: 0, areaLevels: 0 };
  }

  /** 과목 하나의 성취수준 (성취기준별, 영역별). */
  subjectAchievementLevels(subjectId: string): { standardLevels: StandardAchievementLevels[]; areaLevels: AreaAchievementLevels[] } {
    return {
      standardLevels: this.levels?.standardsForSubject(subjectId) ?? [],
      areaLevels: this.levels?.areasForSubject(subjectId) ?? [],
    };
  }

  /** 모든 답에 붙일 출처. */
  citation(): Citation {
    const main = this.framework.sources[0];
    return {
      framework: this.framework.title,
      notices: this.framework.notices.map((notice) => notice.id),
      dataSource: main?.attribution ?? '',
      dataSourceUrl: main?.url ?? null,
      license: main?.license ?? null,
      text: this.framework.citation,
      notes: this.framework.notes,
    };
  }

  /**
   * 코드(또는 id)로 성취기준을 찾는다. 대괄호는 없어도 된다.
   * 한 코드가 두 과목에 쓰인 경우가 있어 배열로 돌려준다. 없으면 빈 배열.
   */
  getStandard(codeOrId: string): Standard[] {
    const exact = this.byId.get(codeOrId.trim());
    if (exact) return [exact];
    const [codePart = '', subjectPart] = codeOrId.split('|');
    const normalized = normalizeCode(codePart);
    const matches = this.byCode.get(normalized) ?? this.byRomanHyphenFreeCode.get(withoutRomanHyphen(normalized)) ?? [];
    if (subjectPart === undefined) return [...matches];
    return matches.filter((standard) => this.isSubjectOf(standard, subjectPart));
  }

  /** 성취기준의 과목을 가리키는 이름이나 id 인가. 예전 이름과 예전 id 도 받는다. */
  isSubjectOf(standard: Standard, nameOrId: string): boolean {
    if (squash(standard.subject) === squash(nameOrId) || standard.subjectId === nameOrId.trim()) return true;
    return idsForFormerName(nameOrId).includes(standard.subjectId) || idsForFormerId(nameOrId).includes(standard.subjectId);
  }

  /** 이 데이터의 성취기준 코드가 쓰는 과목 약칭인가 (학년 숫자 뒤 한글, 예: "과", "공수"). */
  usesCodeAbbreviation(abbreviation: string): boolean {
    return this.codeAbbreviations.has(abbreviation);
  }

  getStandardById(id: string): Standard | undefined {
    return this.byId.get(id);
  }

  getCoreIdeaById(id: string): CoreIdea | undefined {
    return this.coreIdeaById.get(id);
  }

  /**
   * 코드가 비슷한 성취기준 (같은 앞부분). 없는 코드를 물었을 때 제안용.
   * 앞부분이 맞는 것이 없으면 로마 숫자 뒤 하이픈을 빼고 다시 견준다 ([12미적Ⅰ01-01] → [12미적Ⅰ-01-01] 제안).
   */
  suggestCodes(code: string, limit = 5): string[] {
    const stem = normalizeCode(code).replace(/-?\d*$/, '');
    if (stem.length < 2) return [];
    let found = this.standards.filter(({ text }) => text.code.startsWith(stem));
    if (found.length === 0) {
      const loose = romanHyphenFreeCode(code);
      const looseStem = loose.replace(/-?\d*$/, '');
      const near = this.standards.filter((item) => item.romanHyphenFreeCode.startsWith(looseStem));
      found = [...near.filter((item) => item.romanHyphenFreeCode === loose), ...near.filter((item) => item.romanHyphenFreeCode !== loose)];
    }
    return [...new Set(found.map(({ standard }) => standard.code))].slice(0, limit);
  }

  private passes(indexed: IndexedStandard, filters: SearchFilters, groupKeys: Set<string> | null, subjectIds: Set<string> | null): boolean {
    const { standard } = indexed;
    if (filters.schoolLevel && standard.schoolLevel !== filters.schoolLevel) return false;
    if (filters.gradeGroup && standard.gradeGroup !== currentGradeGroup(filters.gradeGroup)) return false;
    if (filters.category && standard.category !== filters.category) return false;
    if (groupKeys !== null && !inSubjectGroup(groupKeys, standard.schoolLevel, indexed.subjectGroupKey)) return false;
    if (subjectIds && !subjectIds.has(standard.subjectId)) return false;
    return true;
  }

  /** 칸(field) 하나에서 needle 이 든 성취기준 위치와 횟수를 buffers 에 담고 개수를 돌려준다. */
  private countInField(fieldIndex: number, needle: string, buffers: CountBuffers): number {
    const size = this.standards.length;
    const found = this.textIndex.count(needle, fieldIndex * size, (fieldIndex + 1) * size, buffers);
    for (let index = 0; index < found; index += 1) buffers.docs[index]! -= fieldIndex * size;
    return found;
  }

  /**
   * 낱말마다 색인으로 나온 횟수를 세어 점수를 매긴다.
   * 점수 규칙은 예전 선형 탐색과 같다: 칸마다 (가중치 + 반복 보너스), matchedIn 은 처음 발견한 순서.
   * alternatives[i] 가 있으면 낱말 i 대신 그 말들로 찾은 것도 낱말 i 를 맞춘 것으로 본다 (점수는 가장 높은 쪽, 대신할 말은 깎는다).
   */
  private scoreTerms(terms: readonly string[], buffers: CountBuffers, alternatives?: ReadonlyArray<readonly string[]>): TermScores {
    const size = this.standards.length;
    const score = new Int32Array(size);
    const matchedTerms = new Int32Array(size);
    const termScore = new Int32Array(size);
    const derivedScore = new Int32Array(size);
    const fieldMask = new Uint8Array(size);
    const fieldOrder = new Int32Array(size);
    const touched = new Int32Array(size);
    const derivedTouched = new Int32Array(size);
    const found = new Int32Array(size);
    let foundCount = 0;
    for (let termIndex = 0; termIndex < terms.length; termIndex += 1) {
      const touchedCount = this.addLookup(terms[termIndex]!, buffers, { termScore, fieldMask, fieldOrder, touched });
      let total = touchedCount;
      for (const alternative of alternatives?.[termIndex] ?? []) {
        const derivedCount = this.addLookup(alternative, buffers, { termScore: derivedScore, fieldMask, fieldOrder, touched: derivedTouched });
        for (let index = 0; index < derivedCount; index += 1) {
          const position = derivedTouched[index]!;
          const value = Math.ceil((derivedScore[position]! * DERIVED_SCORE_NUMERATOR) / DERIVED_SCORE_DENOMINATOR);
          derivedScore[position] = 0;
          if (termScore[position] === 0) touched[total++] = position;
          if (value > termScore[position]!) termScore[position] = value;
        }
      }
      for (let index = 0; index < total; index += 1) {
        const position = touched[index]!;
        if (matchedTerms[position] === 0) found[foundCount++] = position;
        matchedTerms[position]! += 1;
        score[position]! += termScore[position]!;
        termScore[position] = 0;
      }
    }
    return { score, matchedTerms, fieldOrder, found, foundCount };
  }

  /** 말 하나를 다섯 칸에서 찾아 칸 점수를 target.termScore 에 더한다. 처음 점수가 생긴 위치를 target.touched 에 담고 그 수를 돌려준다. */
  private addLookup(
    lookup: string, buffers: CountBuffers,
    target: { termScore: Int32Array; fieldMask: Uint8Array; fieldOrder: Int32Array; touched: Int32Array },
  ): number {
    const size = this.standards.length;
    const { termScore, fieldMask, fieldOrder, touched } = target;
    let touchedCount = 0;
    for (let fieldIndex = 0; fieldIndex < FIELDS.length; fieldIndex += 1) {
      const field = FIELDS[fieldIndex]!;
      const weight = FIELD_WEIGHTS[field];
      const bit = 1 << fieldIndex;
      const firstDoc = fieldIndex * size;
      const count = this.textIndex.count(field === 'code' ? normalizeCode(lookup) : lookup, firstDoc, firstDoc + size, buffers);
      for (let index = 0; index < count; index += 1) {
        const position = buffers.docs[index]! - firstDoc;
        if (termScore[position] === 0) touched[touchedCount++] = position;
        termScore[position]! += weight + Math.min(buffers.counts[index]! - 1, MAX_REPEAT_BONUS);
        if ((fieldMask[position]! & bit) === 0) {
          fieldMask[position]! |= bit;
          fieldOrder[position] = fieldOrder[position]! * 8 + fieldIndex + 1;
        }
      }
    }
    return touchedCount;
  }

  /**
   * (맞춘 낱말 수 내림차순, 점수 내림차순, 데이터 순서 오름차순) 으로 정렬한다. 비교 정렬과 순서가 같다.
   * 위치를 오름차순으로 모은 뒤, 두 값이 작은 정수라 안정 계수 정렬 한 번으로 끝낸다 (비교 정렬보다 훨씬 빠르다).
   */
  private static order(pool: readonly number[], size: number, matchedTerms: Int32Array, finalScore: Float64Array): Int32Array {
    const inPool = new Uint8Array(size);
    let maxTerms = 0;
    let maxScore = 0;
    for (const position of pool) {
      inPool[position] = 1;
      maxTerms = Math.max(maxTerms, matchedTerms[position]!);
      maxScore = Math.max(maxScore, finalScore[position]!);
    }
    const ascending = new Int32Array(pool.length);
    for (let position = 0, filled = 0; position < size; position += 1) if (inPool[position] === 1) ascending[filled++] = position;
    const scoreRange = maxScore + 1;
    const bucketCount = (maxTerms + 1) * scoreRange;
    if (!Number.isInteger(maxScore) || bucketCount > MAX_SORT_BUCKETS) {
      return ascending.sort((a, b) => matchedTerms[b]! - matchedTerms[a]! || finalScore[b]! - finalScore[a]! || a - b);
    }
    const bucketOf = (position: number): number => (maxTerms - matchedTerms[position]!) * scoreRange + (maxScore - finalScore[position]!);
    const next = new Int32Array(bucketCount + 1);
    for (const position of ascending) next[bucketOf(position) + 1]! += 1;
    for (let bucket = 0; bucket < bucketCount; bucket += 1) next[bucket + 1]! += next[bucket]!;
    const sorted = new Int32Array(ascending.length);
    for (const position of ascending) sorted[next[bucketOf(position)]!++] = position;
    return sorted;
  }

  /**
   * 낱말 검색. 낱말이 든 칸(코드, 문장, 영역, 과목, 해설)에 따라 점수를 주고,
   * 모든 낱말이 든 성취기준이 없으면 낱말 하나라도 든 것으로 넓힌다.
   * 글자 위치 색인을 써서, 결과(순서·점수·matchedIn)는 모든 성취기준을 하나씩 훑던 예전 방식과 같다.
   */
  search(asked: string, options: ExpandableSearchOptions = {}): SearchResult {
    const query = withoutSplitNames(asked);
    const plain = splitTerms(query);
    if (plain.length === 0) throw new CurriculumInputError('검색어가 비어 있습니다. 찾을 낱말을 넣어 주세요.');
    if (plain.length > MAX_SEARCH_TERMS) {
      throw new CurriculumInputError(`낱말이 너무 많습니다 (${plain.length}개, 최대 ${MAX_SEARCH_TERMS}개). 핵심 낱말만 남겨 다시 찾아 주세요.`);
    }
    const plan = options.expand ? limitLookups(planQuery(query)) : null;
    const terms = plan ? plan.terms.map((term) => term.text) : plain;
    const limit = Math.min(Math.max(Math.trunc(options.limit ?? DEFAULT_SEARCH_LIMIT), 1), MAX_SEARCH_LIMIT);
    const offset = Math.max(Math.trunc(options.offset ?? 0), 0);
    const subjectIds = options.subject ? new Set(this.findSubjects(options.subject, options).map((subject) => subject.id)) : null;
    // "과학", "사회"처럼 넓은 이름이 교과(군) 이름이기도 하면 그 교과의 과목을 모두 본다 (통합과학, 물리학 등).
    if (options.expand && options.subject && subjectIds) {
      for (const subject of this.listSubjects({ subjectGroup: options.subject })) subjectIds.add(subject.id);
    }
    const groupKeys = options.subjectGroup ? subjectGroupKeys(options.subjectGroup) : null;
    const wholeQuery = squash(query);
    const codeQuery = normalizeCode(query);
    const size = this.standards.length;
    const buffers: CountBuffers = { docs: new Int32Array(size), counts: new Int32Array(size) };

    const scores = this.scoreTerms(terms, buffers, plan?.terms.map((term) => term.alternatives));
    if (plan?.joined) this.mergeJoinedReading(plan.joined, terms.length, scores, buffers);
    const { score, matchedTerms, fieldOrder, found, foundCount } = scores;
    const wholeQueryIn = new Uint8Array(size);
    if (terms.length > 1) {
      const count = this.countInField(FIELDS.indexOf('statement'), wholeQuery, buffers);
      for (let index = 0; index < count; index += 1) wholeQueryIn[buffers.docs[index]!] = 1;
    }

    const finalScore = new Float64Array(size);
    const passing: number[] = [];
    const complete: number[] = [];
    for (let index = 0; index < foundCount; index += 1) {
      const position = found[index]!;
      const indexed = this.standards[position]!;
      if (!this.passes(indexed, options, groupKeys, subjectIds)) continue;
      let total = score[position]!;
      if (indexed.text.code === codeQuery) total += EXACT_CODE_BONUS;
      if (wholeQueryIn[position] === 1) total += WHOLE_QUERY_BONUS;
      if (plan) total += Curriculum.gradeBonus(indexed.standard, plan);
      finalScore[position] = total;
      passing.push(position);
      if (matchedTerms[position] === terms.length) complete.push(position);
    }

    // 확장 검색은 모든 낱말이 든 것을 앞에 두고, 모자란 만큼 일부만 든 것을 뒤에 이어 준다 (순서 규칙이 맞춘 낱말 수 먼저라 같은 정렬로 된다).
    const ordered = Curriculum.order(complete.length > 0 && !plan ? complete : passing, size, matchedTerms, finalScore);
    const pool = plan ? this.newerFirst(ordered, matchedTerms) : ordered;
    return {
      query: asked,
      matchMode: complete.length > 0 ? 'all' : 'any',
      total: pool.length,
      offset,
      hits: [...pool.subarray(Math.min(offset, pool.length), Math.min(offset + limit, pool.length))].map((position): SearchHit => ({
        standard: this.standards[position]!.standard,
        score: finalScore[position]!,
        matchedIn: decodeFields(fieldOrder[position]!),
      })),
    };
  }

  /** 맞춘 낱말 수가 같으면 2022 문장을 2015 고시에서 온 문장보다 앞에 둔다. 그 안의 차례는 그대로다. */
  private newerFirst(ordered: Int32Array, matchedTerms: ArrayLike<number>): Int32Array {
    const older = (position: number): number => (editionOf(this.standards[position]!.standard) === '2015' ? 1 : 0);
    if (!ordered.some((position) => older(position) === 1)) return ordered;
    const ranked = [...ordered].map((position) => ({ position, terms: matchedTerms[position]!, older: older(position) }));
    return Int32Array.from(ranked.sort((a, b) => b.terms - a.terms || a.older - b.older).map((item) => item.position));
  }

  /** 질의에서 읽어 낸 학년(군)·학교급에 맞는 성취기준에 더하는 점수. */
  private static gradeBonus(standard: Standard, plan: QueryPlan): number {
    return (plan.gradeGroups.has(standard.gradeGroup) ? GRADE_GROUP_BONUS : 0) + (plan.schoolLevels.has(standard.schoolLevel) ? SCHOOL_LEVEL_BONUS : 0);
  }

  /**
   * 띄어쓰기를 모두 없앤 한 낱말로도 읽는다 ("인공 지능" → "인공지능"). 그 낱말이 든 성취기준은 모든 낱말을 맞춘 것으로 본다.
   * scores 를 제자리에서 고친다.
   */
  private mergeJoinedReading(joined: string, termCount: number, scores: TermScores, buffers: CountBuffers): void {
    const reading = this.scoreTerms([joined], buffers);
    for (let index = 0; index < reading.foundCount; index += 1) {
      const position = reading.found[index]!;
      if (scores.matchedTerms[position] === 0) scores.found[scores.foundCount++] = position;
      scores.matchedTerms[position] = Math.max(scores.matchedTerms[position]!, termCount);
      scores.score[position] = Math.max(scores.score[position]!, reading.score[position]!);
      if (scores.fieldOrder[position] === 0) scores.fieldOrder[position] = reading.fieldOrder[position]!;
    }
  }

  /** 과목 목록. 학교급, 교과(군), 과목 구분, 학년군으로 좁힐 수 있다. */
  listSubjects(filters: Omit<SearchFilters, 'subject'> = {}): Subject[] {
    const groupKeys = filters.subjectGroup ? subjectGroupKeys(filters.subjectGroup) : null;
    return this.subjects.map(({ subject }) => subject).filter((subject) => {
      if (filters.schoolLevel && subject.schoolLevel !== filters.schoolLevel) return false;
      if (filters.gradeGroup && !subject.gradeGroups.includes(currentGradeGroup(filters.gradeGroup))) return false;
      if (filters.category && !subject.categories.includes(filters.category)) return false;
      if (groupKeys && !inSubjectGroup(groupKeys, subject.schoolLevel, squash(subject.subjectGroup))) return false;
      return true;
    });
  }

  /** 교과(군) 이름들과 과목 수. */
  listSubjectGroups(filters: Pick<SearchFilters, 'schoolLevel'> = {}): Array<{ name: string; subjectCount: number }> {
    const counts = new Map<string, number>();
    for (const subject of this.listSubjects(filters)) counts.set(subject.subjectGroup, (counts.get(subject.subjectGroup) ?? 0) + 1);
    return [...counts].map(([name, subjectCount]) => ({ name, subjectCount }));
  }

  private subjectsById(ids: readonly string[]): Subject[] {
    return ids.flatMap((id) => this.subjectById.get(id) ?? []);
  }

  /**
   * 이름이나 id로 과목을 찾는다. id가 같으면 그것 하나, 이름이 정확히 같은 과목이 있으면 그것들,
   * 예전 이름이나 예전 id(former-names.ts)면 지금 과목을, 그것도 없으면 이름에 그 말이 들어간 과목들을 돌려준다. (초등 "과학"과 중학교 "과학"처럼 여럿일 수 있다.)
   */
  findSubjects(nameOrId: string, filters: Pick<SearchFilters, 'schoolLevel'> = {}): Subject[] {
    const byId = this.subjectById.get(nameOrId.trim());
    if (byId) return [byId];
    const renamed = this.subjectsById(idsForFormerId(nameOrId));
    if (renamed.length > 0) return renamed;
    const wanted = squash(nameOrId);
    if (wanted === '') return [];
    const inLevel = this.subjects.filter(({ subject }) => !filters.schoolLevel || subject.schoolLevel === filters.schoolLevel);
    const exact = inLevel.filter(({ names }) => names.includes(wanted));
    if (exact.length === 0) {
      const former = this.subjectsById(idsForFormerName(nameOrId)).filter((subject) => !filters.schoolLevel || subject.schoolLevel === filters.schoolLevel);
      if (former.length > 0) return former;
    }
    const found = exact.length > 0 ? exact : inLevel.filter(({ names }) => names.some((name) => name.includes(wanted)));
    return found.map(({ subject }) => subject);
  }

  /** 과목 하나의 성취기준을 영역별로 묶어 돌려준다. */
  getSubject(subjectId: string): SubjectDetail | undefined {
    const renamed = this.subjectById.has(subjectId) ? [] : this.subjectsById(idsForFormerId(subjectId));
    const subject = renamed.length === 1 ? renamed[0] : this.subjectById.get(subjectId); // 둘로 나뉜 예전 id 는 고르지 않는다
    if (!subject) return undefined;
    const areas = new Map<string | null, Standard[]>(subject.areas.map((area) => [area.name, []]));
    for (const standard of this.standardsBySubject.get(subject.id) ?? []) {
      const list = areas.get(standard.area);
      if (list) list.push(standard);
      else areas.set(standard.area, [standard]);
    }
    return { subject, areas: [...areas].map(([name, standards]) => ({ name, standards })) };
  }

  /** 과목의 핵심 아이디어를 (원문 과목 제목, 영역)별로 묶어 돌려준다. domain 을 주면 그 영역만. */
  getCoreIdeas(subjectId: string, domain?: string): CoreIdeaGroup[] {
    const wantedDomain = domain === undefined ? null : squash(domain);
    const groups = new Map<string, CoreIdeaGroup>();
    for (const idea of this.coreIdeas) {
      if (!idea.subjectIds.includes(subjectId)) continue;
      if (wantedDomain !== null && squash(idea.domain ?? '') !== wantedDomain) continue;
      const key = `${idea.subjectTitle}\u0000${idea.domain ?? ''}`;
      const group = groups.get(key);
      if (group) group.coreIdeas.push(idea);
      else {
        groups.set(key, { subjectTitle: idea.subjectTitle, domain: idea.domain, subjectIds: idea.subjectIds, source: idea.source, coreIdeas: [idea] });
      }
    }
    return [...groups.values()];
  }

  /** 핵심 아이디어 문장에서 낱말을 찾는다 (모든 낱말이 들어 있는 것). */
  searchCoreIdeas(query: string, limit = DEFAULT_SEARCH_LIMIT): CoreIdea[] {
    const terms = splitTerms(query);
    if (terms.length === 0) throw new CurriculumInputError('검색어가 비어 있습니다. 찾을 낱말을 넣어 주세요.');
    const capped = Math.min(Math.max(Math.trunc(limit), 1), MAX_SEARCH_LIMIT);
    const found: CoreIdea[] = [];
    for (const idea of this.coreIdeas) {
      const text = squash(`${idea.statement} ${idea.domain ?? ''} ${idea.subjectTitle}`);
      if (terms.every((term) => text.includes(term))) found.push(idea);
      if (found.length >= capped) break;
    }
    return found;
  }

  /** 성취기준에 이어진 핵심 아이디어. 영역 이름으로 이은 것이 없으면 과목 전체의 핵심 아이디어(영역 없음)를 준다. */
  coreIdeasForStandard(standard: Standard): { link: 'area' | 'subject' | 'none'; coreIdeas: CoreIdea[] } {
    const linked = standard.coreIdeaIds.map((id) => this.coreIdeaById.get(id)).filter((idea): idea is CoreIdea => idea !== undefined);
    if (linked.length > 0) return { link: 'area', coreIdeas: linked };
    const subjectWide = this.coreIdeas.filter((idea) => idea.domain === null && idea.subjectIds.includes(standard.subjectId));
    return subjectWide.length > 0 ? { link: 'subject', coreIdeas: subjectWide } : { link: 'none', coreIdeas: [] };
  }

  /** 학교급 이름을 id로 바꾼다 ("중학교", "중", "middle" → "middle"). 모르는 값이면 undefined. */
  resolveSchoolLevel(value: string): string | undefined {
    const wanted = normalizeText(value).trim();
    const level = this.framework.schoolLevels.find(
      (item) => item.id === wanted || item.label === wanted || item.label.startsWith(wanted) && wanted.length >= 1 && wanted.length <= 2,
    );
    return level?.id;
  }
}
