/** 학교급. 나라 팩마다 쓰는 값이 다를 수 있어 문자열로 둔다 (한국: elementary, middle, high). */
export type SchoolLevel = string;

/** 고시 원문 그대로면 "official", 사람이든 기계든 풀이·추론한 것이면 "interpretation". */
export type Origin = 'official' | 'interpretation';

export interface ItemSource {
  /** 원문이 실린 책 (한국: "별책9") */
  book: string;
  /** 원문 문서 제목. 모르면 null */
  document: string | null;
  /** 원문 쪽 번호. 핵심 아이디어에만 있고, 모르면 null */
  page?: number | null;
  /** 옮겨 온 파일. 핵심 아이디어에만 있다 */
  file?: string;
}

export interface Standard {
  /** 고유 식별자. 보통 코드와 같고, 한 코드가 두 과목에 쓰이면 "코드|과목" */
  id: string;
  type: 'standard';
  code: string;
  statement: string;
  explanation: string | null;
  schoolLevel: SchoolLevel;
  gradeGroup: string;
  subjectGroup: string;
  subject: string;
  subjectId: string;
  category: string;
  area: string | null;
  curriculumVersion: string;
  coreIdeaIds: string[];
  source: ItemSource;
  origin: Origin;
  reviewed: boolean;
}

export interface SubjectArea {
  name: string | null;
  standardCount: number;
}

export interface Subject {
  id: string;
  type: 'subject';
  name: string;
  schoolLevel: SchoolLevel;
  subjectGroup: string;
  gradeGroups: string[];
  categories: string[];
  standardCount: number;
  areas: SubjectArea[];
  curriculumVersion: string;
  source: ItemSource;
  origin: Origin;
  reviewed: boolean;
}

export interface CoreIdea {
  id: string;
  type: 'coreIdea';
  statement: string;
  /** 원문 문서에 적힌 과목 제목 (예: "수학 (공통 교육과정)") */
  subjectTitle: string;
  /** 내용 영역. 과목 전체의 핵심 아이디어면 null */
  domain: string | null;
  subjectIds: string[];
  curriculumVersion: string;
  source: ItemSource;
  origin: Origin;
  reviewed: boolean;
}

export interface Notice {
  id: string;
  issuer: string;
  date: string | null;
  title: string | null;
}

export interface DataSource {
  id: string;
  role: string;
  name: string;
  version: string | null;
  url: string | null;
  license: string | null;
  licenseUrl: string | null;
  attribution: string;
}

export interface GradeGroup {
  id: string;
  label: string;
  schoolLevel: SchoolLevel;
  grades: number[];
}

export interface Framework {
  schemaVersion: number;
  id: string;
  type: 'framework';
  country: string;
  language: string;
  title: string;
  curriculumVersion: string;
  scope: string;
  notices: Notice[];
  sources: DataSource[];
  citation: string;
  notes: string[];
  schoolLevels: Array<{ id: SchoolLevel; label: string }>;
  gradeGroups: GradeGroup[];
  categories: string[];
  files: { subjects: string; standards: string; coreIdeas: string };
  counts: { standards: number; subjects: number; coreIdeas: number; [name: string]: unknown };
  duplicatedCodes: string[];
}

/** 모든 답에 붙이는 출처. */
export interface Citation {
  framework: string;
  notices: string[];
  dataSource: string;
  dataSourceUrl: string | null;
  license: string | null;
  text: string;
  notes: string[];
}

export interface SearchFilters {
  schoolLevel?: SchoolLevel;
  gradeGroup?: string;
  /** 과목 이름(일부만 써도 됨) 또는 과목 id */
  subject?: string;
  subjectGroup?: string;
  category?: string;
}

export interface SearchOptions extends SearchFilters {
  limit?: number;
  offset?: number;
}

export type MatchField = 'code' | 'statement' | 'area' | 'subject' | 'explanation';

export interface SearchHit {
  standard: Standard;
  score: number;
  matchedIn: MatchField[];
}

export interface SearchResult {
  query: string;
  /** "all": 모든 낱말이 들어 있는 것만. "any": 그런 것이 없어 낱말 하나라도 든 것으로 넓힘 */
  matchMode: 'all' | 'any';
  total: number;
  offset: number;
  hits: SearchHit[];
}

export interface SubjectDetail {
  subject: Subject;
  areas: Array<{ name: string | null; standards: Standard[] }>;
}

/** 성취수준 이름. 5수준(A~E), 3수준(A~C), 또는 이수(P) 한 수준. */
export type AchievementLevelName = 'A' | 'B' | 'C' | 'D' | 'E' | 'P';
export type AchievementLevelScale = 'ABCDE' | 'ABC' | 'P';

/** 성취수준 항목의 원 자료 (NCIC 게시물). */
export interface AchievementLevelSource {
  /** 파일 머리 sources[].id (예: "ncic-782") */
  id: string;
  document: string;
  url: string;
  publisher: string;
  year: number;
}

/** 성취기준 하나의 성취기준별 성취수준. id 는 "al:" + 성취기준 id. */
export interface StandardAchievementLevels {
  id: string;
  type: 'standardLevels';
  standardCode: string;
  subjectId: string;
  /** 원 자료 장 제목의 과목 이름 (예: 공통국어1) */
  sourceSubject: string | null;
  levelScale: AchievementLevelScale;
  levels: Array<{ level: AchievementLevelName; statement: string }>;
  curriculumVersion: string;
  source: AchievementLevelSource;
  origin: Origin;
  reviewed: boolean;
}

/** 영역 하나의 영역별 성취수준. standardCodes 는 코드의 영역 번호로 기계적으로 이은 것. */
export interface AreaAchievementLevels {
  id: string;
  type: 'areaLevels';
  subjectId: string;
  sourceSubject: string | null;
  /** 원 자료의 영역 이름 (성취기준의 area 와 다를 수 있다) */
  area: string | null;
  areaIndex: number;
  standardCodes: string[];
  levelScale: AchievementLevelScale;
  levels: Array<{ level: AchievementLevelName; category: string | null; statement: string }>;
  curriculumVersion: string;
  source: AchievementLevelSource;
  origin: Origin;
  reviewed: boolean;
}

/** 성취수준 묶음의 이용 조건. 교육과정 데이터(CC BY 4.0)와 다르다. */
export interface AchievementLevelsLicense {
  name: string;
  url: string;
  attribution: string;
}

export interface AchievementLevelsSourceDocument extends AchievementLevelSource {
  attachment: string;
  sha256: string;
  postedDate: string;
}

/** 선택 묶음인 성취수준 데이터 (data/<나라>/<판>/achievement-levels/levels.json). */
export interface AchievementLevelsData {
  license: AchievementLevelsLicense;
  sources: AchievementLevelsSourceDocument[];
  standardLevels: StandardAchievementLevels[];
  areaLevels: AreaAchievementLevels[];
}

/** 교수⋅학습 및 평가의 영역 하나: 그 영역 '성취기준 적용 시 고려 사항'. */
export interface AreaConsiderations {
  /** 원문의 영역 번호 "(n)". 번호 없이 적힌 영역이면 null */
  number: number | null;
  /** 원문의 영역 이름 (성취기준의 area 와 다를 수 있다) */
  area: string;
  /** 영역 제목에 적힌 첫 성취기준 코드 (대괄호 포함) */
  firstCode: string;
  lastCode: string;
  /** 고시 원문 줄들. 표는 "[표 n]" 줄과 칸을 " | " 로 나눈 줄로 들어 있다 */
  paragraphs: string[];
}

/** "(1) 교수⋅학습의 방향" 같은 소제목 하나. kind 는 소제목 글에서 읽은 것이다. */
export interface TeachingSection {
  kind: 'direction' | 'method' | 'other';
  /** 소제목 줄 (원문 그대로. 몇몇 과목은 같은 줄에 본문이 이어진다) */
  heading: string;
  paragraphs: string[];
}

/** "가. 교수⋅학습", "나. 평가" 묶음. */
export interface TeachingGroup {
  heading: string;
  /** 첫 소제목 앞에 온 줄 */
  paragraphs: string[];
  sections: TeachingSection[];
}

/** 원문 과목 하나의 '성취기준 적용 시 고려 사항'과 '교수⋅학습 및 평가' (고시 원문). */
export interface TeachingAssessment {
  /** "ta:<교과 파일>:<순번>" */
  id: string;
  type: 'teachingAssessment';
  /** 원문 문서의 과목 제목 (예: "한국사1, 한국사2", "과학 (초·중학교 공통 교육과정)") */
  subjectTitle: string;
  /** 이어진 과목 id. 과목 제목과 영역 코드로 기계적으로 이은 것 (해석) */
  subjectIds: string[];
  /** 과목을 이은 근거: name+codes, codes, name, none */
  subjectLink: string;
  considerations: AreaConsiderations[];
  teachingLearning: TeachingGroup;
  assessment: TeachingGroup;
  /** 평가 뒤에 딸려 온 원문의 다른 절 줄들 (md 를 바이트까지 같게 만들려고 둔다. 교수⋅학습 및 평가 내용이 아니다) */
  trailing: string[];
  curriculumVersion: string;
  source: ItemSource;
  origin: Origin;
  reviewed: boolean;
}

export interface CoreIdeaGroup {
  subjectTitle: string;
  domain: string | null;
  subjectIds: string[];
  source: ItemSource;
  coreIdeas: CoreIdea[];
}
