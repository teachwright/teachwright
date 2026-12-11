/**
 * check_document: 교사가 쓴 문서(평가계획서, 지도안, 세특 초안 등)의 성취기준 코드와 문장을 2022 개정 교육과정에 견주어 점검하는 도구.
 * 점검은 엔진(@teachwright/curriculum 의 checkDocument)이 하고, 여기서는 입력을 넘기고 결과를 그대로 돌려준다.
 */
import { MAX_DOCUMENT_TEXT_CHARS, checkDocument } from '@teachwright/curriculum/core';

import { flag, renderResult, schema, schoolLevelId, text, type ToolDefinition } from './tools.js';

/** 답(실제로 내보내는 글자 수: 출처 포함, 들여쓴 JSON) 상한. 넘으면 요약과 앞쪽 발견만 남기고 나눠 부르라는 안내를 준다 (다른 도구와 같은 방식). */
export const MAX_DOCUMENT_RESPONSE_CHARS = 40_000;

/** 발견 하나에 싣는 줄 번호 수 상한. 같은 코드가 수천 줄에 나오는 문서에서 발견 하나가 답 전체를 채우지 않게 한다. */
export const MAX_FINDING_LINES = 30;

/** 줄 번호가 너무 많은 발견은 앞쪽만 남기고 얼마나 뺐는지 알린다 (lines 는 앞쪽 번호, linesOmitted 는 뺀 개수). */
function limitFindingLines<T extends { lines?: number[] }>(finding: T): T | (T & { linesOmitted: number }) {
  const lines = finding.lines;
  if (lines === undefined || lines.length <= MAX_FINDING_LINES) return finding;
  return { ...finding, lines: lines.slice(0, MAX_FINDING_LINES), linesOmitted: lines.length - MAX_FINDING_LINES };
}

/**
 * check_document 도구. maxChars 는 받을 글의 상한 (글자). 로컬 서버는 엔진 상한(6만 자)을 쓰고,
 * 원격 서버는 요청당 CPU 상한 때문에 더 낮춰 이 도구 설명과 입력 검사에도 같은 값을 쓴다.
 */
export function documentTool(maxChars: number = MAX_DOCUMENT_TEXT_CHARS): ToolDefinition {
  const limit = maxChars.toLocaleString('ko-KR');
  return {
    name: 'check_document',
    title: '문서 점검',
    description: [
      '교사가 쓴 문서(평가계획서, 지도안, 학습지·시험 문항, 루브릭, 세특 초안 등)에 적힌 성취기준 코드와 문장을 2022 개정 교육과정에 견주어 규칙으로 점검한다 (LLM 없이, 같은 입력에는 같은 결과).',
      '찾는 것(모두 줄 번호와 함께): 2022 개정에 없는 코드(비슷한 코드 후보, 2015 개정 코드일 가능성), 코드 옆 문장이 성취기준 원문과 비슷하지만 다른 곳(빠진 말·더한 말·바뀐 말), ' +
        '같은 코드인데 문장이 전혀 다른 곳, subject·school_level 을 준 경우 다른 과목·학교급 코드, 같은 코드가 여러 번 나오는 곳(중복 배정 확인용), coverage 를 켜면 과목에서 문서에 빠진 성취기준.',
      '결과는 규칙으로 찾은 참고 자료다. 표시된 곳이 반드시 틀린 것은 아니며 고칠지는 교사가 정한다. 문서를 고쳐 쓰지는 않고 어디가 다른지만 보인다. 답의 notice 를 교사에게 함께 전한다. 문서를 다 쓴 뒤에 한 번 부른다.',
      `글은 ${limit}자까지. 학생 이름 등 개인정보는 넣지 않는다. 세특 초안처럼 학생이 드러나는 글은 이름을 가명(학생A)으로 바꿔 보낸다. 서버는 받은 글을 저장하지 않는다.`,
      'Check (deterministically, as advisory findings) the standard codes and statements in a teacher-written document against Korean 2022 curriculum standards.',
    ].join('\n'),
    inputSchema: schema({
      text: text(`점검할 문서 (최대 ${limit}자). 학생 이름은 가명으로 바꿔서 넣는다`, { maxLength: maxChars }),
      subject: text('문서가 다루는 과목 이름 (예: 과학, 한국사1). 주면 다른 과목 코드를 알리고, 두 과목이 같은 코드를 쓸 때 이 과목 문장과 견준다'),
      school_level: text('문서의 학교급: 초등학교, 중학교, 고등학교 (elementary, middle, high 도 됨). 주면 다른 학교급 코드를 알린다'),
      coverage: flag('true 면 subject 의 성취기준 가운데 문서에 없는 것을 영역별로 준다 (subject 가 한 과목으로 정해져야 함. 초·중·고에 같은 이름이 있으면 school_level 도)', false),
    }, ['text']),
    run(curriculum, args) {
      const schoolLevel = schoolLevelId(curriculum, args.school_level);
      const checked = checkDocument(curriculum, {
        text: String(args.text),
        ...(args.subject === undefined ? {} : { subject: String(args.subject) }),
        ...(schoolLevel === undefined ? {} : { schoolLevel }),
        coverage: args.coverage === true,
      });
      const result = { ...checked, findings: checked.findings.map(limitFindingLines) };
      const payload = { ...result };
      const size = renderResult(curriculum, payload).length;
      if (size <= MAX_DOCUMENT_RESPONSE_CHARS) return payload;
      // 발견이 많아 상한을 넘으면 요약과 앞쪽 발견 일부만 남긴다. 다시 그려 보며 줄이지 않고, 발견마다 크기를 어림해 한 번에 자른다.
      const trimmed = (kept: number): Record<string, unknown> => ({
        tooLarge: true,
        responseChars: size,
        limit: MAX_DOCUMENT_RESPONSE_CHARS,
        notice: `답이 너무 큽니다 (약 ${size.toLocaleString('ko-KR')}자, 상한 ${MAX_DOCUMENT_RESPONSE_CHARS.toLocaleString('ko-KR')}자). 요약과 앞쪽 발견 ${kept}개만 싣습니다. 문서를 나눠 다시 불러 주세요 (예: 단원이나 쪽 단위로).`,
        summary: result.summary,
        findings: result.findings.slice(0, kept),
        omittedFindings: result.findings.length - kept,
      });
      // 발견 없는 틀의 크기 (안내의 개수 자리는 가장 긴 수로 잡아 넉넉히 센다).
      let used = renderResult(curriculum, trimmed(0)).length + String(result.findings.length).length + EMPTY_ARRAY_OVERHEAD;
      let kept = 0;
      for (const finding of result.findings) {
        used += renderedFindingChars(finding);
        if (used > MAX_DOCUMENT_RESPONSE_CHARS) break;
        kept += 1;
      }
      return trimmed(kept);
    },
  };
}

export const DOCUMENT_TOOL: ToolDefinition = documentTool();

/** 빈 배열 "[]" 이 발견을 담으면 늘어나는 글자 ("[\n" 와 "\n  ]"). */
const EMPTY_ARRAY_OVERHEAD = 4;
/** 들여쓴 답 안에서 발견 하나가 차지하는 글자 수: 자기 JSON + 줄마다 들여쓰기 4칸 + 쉼표·줄바꿈. 실제보다 작게 세지 않는다. */
function renderedFindingChars(finding: unknown): number {
  const own = JSON.stringify(finding, null, 2);
  let lines = 1;
  for (let at = own.indexOf('\n'); at !== -1; at = own.indexOf('\n', at + 1)) lines += 1;
  return own.length + 4 * lines + 2;
}
