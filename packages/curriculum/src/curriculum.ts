import { CurriculumInputError } from './errors.js';
import type { CurriculumPack } from './pack.js';
import { countOccurrences, normalizeCode, normalizeText, splitTerms, squash } from './text.js';
import type {
  Citation, CoreIdea, CoreIdeaGroup, Framework, MatchField, SearchFilters, SearchHit, SearchOptions,
  SearchResult, Standard, Subject, SubjectDetail,
} from './types.js';

export const DEFAULT_SEARCH_LIMIT = 10;
export const MAX_SEARCH_LIMIT = 50;

/** 낱말 하나가 어느 칸에서 발견됐는지에 따른 점수. 성취기준 문장을 가장 무겁게 본다. */
const FIELD_WEIGHTS: Record<MatchField, number> = { code: 30, statement: 10, area: 6, subject: 4, explanation: 2 };
const EXACT_CODE_BONUS = 100;
const WHOLE_QUERY_BONUS = 15;
const MAX_REPEAT_BONUS = 3;

interface IndexedStandard {
  standard: Standard;
  position: number;
  text: Record<MatchField, string>;
}

interface IndexedSubject {
  subject: Subject;
  /** 비교용 이름들: 전체 이름, 괄호를 뗀 이름, "A, B" 와 "A1·2" 를 나눈 이름 */
  names: string[];
}

function subjectNameVariants(name: string): string[] {
  const parts = name.split(', ').flatMap((part) => {
    const numbered = part.match(/^(.*?)(\d)·(\d)$/);
    return numbered ? [`${numbered[1]}${numbered[2]}`, `${numbered[1]}${numbered[3]}`] : [part];
  });
  return [...new Set([name, ...parts, ...parts.map((part) => part.replace(/\(.*\)$/, ''))].map(squash))];
}

/** 한 나라 팩 한 판을 조회·검색하는 엔진. 데이터는 바꾸지 않는다. */
export class Curriculum {
  readonly country: string;
  readonly version: string;
  readonly framework: Framework;

  private readonly standards: IndexedStandard[];
  private readonly subjects: IndexedSubject[];
  private readonly coreIdeas: CoreIdea[];
  private readonly byCode = new Map<string, Standard[]>();
  private readonly byId = new Map<string, Standard>();
  private readonly subjectById = new Map<string, Subject>();
  private readonly coreIdeaById = new Map<string, CoreIdea>();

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
        subject: squash(`${standard.subject} ${standard.subjectGroup}`),
        explanation: squash(standard.explanation ?? ''),
      },
    }));
    this.subjects = pack.subjects.map((subject) => ({ subject, names: subjectNameVariants(subject.name) }));
    for (const { standard, text } of this.standards) {
      this.byId.set(standard.id, standard);
      const list = this.byCode.get(text.code);
      if (list) list.push(standard);
      else this.byCode.set(text.code, [standard]);
    }
    for (const subject of pack.subjects) this.subjectById.set(subject.id, subject);
    for (const idea of pack.coreIdeas) this.coreIdeaById.set(idea.id, idea);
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
    const matches = this.byCode.get(normalizeCode(codePart)) ?? [];
    if (subjectPart === undefined) return [...matches];
    const wanted = squash(subjectPart);
    return matches.filter((standard) => squash(standard.subject) === wanted);
  }

  getStandardById(id: string): Standard | undefined {
    return this.byId.get(id);
  }

  getCoreIdeaById(id: string): CoreIdea | undefined {
    return this.coreIdeaById.get(id);
  }

  /** 코드가 비슷한 성취기준 (같은 앞부분). 없는 코드를 물었을 때 제안용. */
  suggestCodes(code: string, limit = 5): string[] {
    const wanted = normalizeCode(code);
    const stem = wanted.replace(/-?\d*$/, '');
    if (stem.length < 2) return [];
    const found = this.standards.filter(({ text }) => text.code.startsWith(stem)).map(({ standard }) => standard.code);
    return [...new Set(found)].slice(0, limit);
  }

  private passes(standard: Standard, filters: SearchFilters, subjectIds: Set<string> | null): boolean {
    if (filters.schoolLevel && standard.schoolLevel !== filters.schoolLevel) return false;
    if (filters.gradeGroup && standard.gradeGroup !== filters.gradeGroup) return false;
    if (filters.category && standard.category !== filters.category) return false;
    if (filters.subjectGroup && squash(standard.subjectGroup) !== squash(filters.subjectGroup)) return false;
    if (subjectIds && !subjectIds.has(standard.subjectId)) return false;
    return true;
  }

  /**
   * 낱말 검색. 낱말이 든 칸(코드, 문장, 영역, 과목, 해설)에 따라 점수를 주고,
   * 모든 낱말이 든 성취기준이 없으면 낱말 하나라도 든 것으로 넓힌다.
   */
  search(query: string, options: SearchOptions = {}): SearchResult {
    const terms = splitTerms(query);
    if (terms.length === 0) throw new CurriculumInputError('검색어가 비어 있습니다. 찾을 낱말을 넣어 주세요.');
    const limit = Math.min(Math.max(Math.trunc(options.limit ?? DEFAULT_SEARCH_LIMIT), 1), MAX_SEARCH_LIMIT);
    const offset = Math.max(Math.trunc(options.offset ?? 0), 0);
    const subjectIds = options.subject ? new Set(this.findSubjects(options.subject, options).map((subject) => subject.id)) : null;
    const wholeQuery = squash(query);
    const codeQuery = normalizeCode(query);

    const scored: Array<SearchHit & { position: number; matchedTerms: number }> = [];
    for (const { standard, position, text } of this.standards) {
      if (!this.passes(standard, options, subjectIds)) continue;
      let score = 0;
      let matchedTerms = 0;
      const matchedIn = new Set<MatchField>();
      for (const term of terms) {
        let termScore = 0;
        for (const field of Object.keys(FIELD_WEIGHTS) as MatchField[]) {
          const needle = field === 'code' ? normalizeCode(term) : term;
          const count = countOccurrences(text[field], needle);
          if (count === 0) continue;
          termScore += FIELD_WEIGHTS[field] + Math.min(count - 1, MAX_REPEAT_BONUS);
          matchedIn.add(field);
        }
        if (termScore > 0) matchedTerms += 1;
        score += termScore;
      }
      if (matchedTerms === 0) continue;
      if (text.code === codeQuery) score += EXACT_CODE_BONUS;
      if (terms.length > 1 && text.statement.includes(wholeQuery)) score += WHOLE_QUERY_BONUS;
      scored.push({ standard, score, matchedIn: [...matchedIn], position, matchedTerms });
    }

    const all = scored.filter((hit) => hit.matchedTerms === terms.length);
    const pool = all.length > 0 ? all : scored;
    pool.sort((a, b) => b.matchedTerms - a.matchedTerms || b.score - a.score || a.position - b.position);
    return {
      query,
      matchMode: all.length > 0 ? 'all' : 'any',
      total: pool.length,
      offset,
      hits: pool.slice(offset, offset + limit).map(({ standard, score, matchedIn }) => ({ standard, score, matchedIn })),
    };
  }

  /** 과목 목록. 학교급, 교과(군), 과목 구분, 학년군으로 좁힐 수 있다. */
  listSubjects(filters: Omit<SearchFilters, 'subject'> = {}): Subject[] {
    return this.subjects.map(({ subject }) => subject).filter((subject) => {
      if (filters.schoolLevel && subject.schoolLevel !== filters.schoolLevel) return false;
      if (filters.gradeGroup && !subject.gradeGroups.includes(filters.gradeGroup)) return false;
      if (filters.category && !subject.categories.includes(filters.category)) return false;
      if (filters.subjectGroup && squash(subject.subjectGroup) !== squash(filters.subjectGroup)) return false;
      return true;
    });
  }

  /** 교과(군) 이름들과 과목 수. */
  listSubjectGroups(filters: Pick<SearchFilters, 'schoolLevel'> = {}): Array<{ name: string; subjectCount: number }> {
    const counts = new Map<string, number>();
    for (const subject of this.listSubjects(filters)) counts.set(subject.subjectGroup, (counts.get(subject.subjectGroup) ?? 0) + 1);
    return [...counts].map(([name, subjectCount]) => ({ name, subjectCount }));
  }

  /**
   * 이름이나 id로 과목을 찾는다. id가 같으면 그것 하나, 이름이 정확히 같은 과목이 있으면 그것들,
   * 없으면 이름에 그 말이 들어간 과목들을 돌려준다. (초등 "과학"과 중학교 "과학"처럼 여럿일 수 있다.)
   */
  findSubjects(nameOrId: string, filters: Pick<SearchFilters, 'schoolLevel'> = {}): Subject[] {
    const byId = this.subjectById.get(nameOrId.trim());
    if (byId) return [byId];
    const wanted = squash(nameOrId);
    if (wanted === '') return [];
    const inLevel = this.subjects.filter(({ subject }) => !filters.schoolLevel || subject.schoolLevel === filters.schoolLevel);
    const exact = inLevel.filter(({ names }) => names.includes(wanted));
    const found = exact.length > 0 ? exact : inLevel.filter(({ names }) => names.some((name) => name.includes(wanted)));
    return found.map(({ subject }) => subject);
  }

  /** 과목 하나의 성취기준을 영역별로 묶어 돌려준다. */
  getSubject(subjectId: string): SubjectDetail | undefined {
    const subject = this.subjectById.get(subjectId);
    if (!subject) return undefined;
    const areas = new Map<string | null, Standard[]>(subject.areas.map((area) => [area.name, []]));
    for (const { standard } of this.standards) {
      if (standard.subjectId !== subjectId) continue;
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
