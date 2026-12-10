# @teachwright/curriculum

Teachwright 교육과정 엔진이다. 2022 개정 교육과정의 성취기준·과목·핵심 아이디어(와 선택적으로 고등학교 성취수준)를 읽어 검색, 조회, 정렬 점검을 한다. 교육과정 MCP 서버(`teachwright-mcp`)와 원격 서버가 이 엔진을 쓴다.

```js
import { loadCurriculum } from "@teachwright/curriculum";

const curriculum = loadCurriculum();
curriculum.getStandard("[10한사1-01-03]");
```

- 파일 시스템 없이 쓰려면(예: Cloudflare Workers) `@teachwright/curriculum/core`의 `curriculumFromData`로 데이터 객체에서 만든다.
- 도구 설명은 저장소의 [packages/mcp/README.md](https://github.com/teachwright/teachwright/tree/main/packages/mcp)에 있다.

## 라이선스와 데이터 이용 조건

이 패키지에는 이용 조건이 서로 다른 네 가지가 들어 있다.

| 들어 있는 것 | 위치 | 조건 |
|---|---|---|
| 엔진 코드 | `dist/` | MIT (`LICENSE`) |
| 성취기준·과목·핵심 아이디어 데이터 | `data/kr/2022/*.json` | CC BY 4.0. 출처: greatsong/k-curriculum-2022, 원문은 교육부 고시 제2022-33호 등 |
| 교수⋅학습 및 평가 데이터 (선택 묶음) | `data/kr/2022/teaching-assessment.json` | 교육부 고시 제2022-33호 별책 5~22의 원문(과목별 '성취기준 적용 시 고려 사항', 교수⋅학습·평가의 방향과 방법)을 옮긴 것이다. greatsong 데이터가 아니며 CC BY 4.0 표기 대상이 아니다. 쓸 때는 고시 번호와 별책을 밝힌다. 고시 원문의 이용 조건은 따로 확인하지 않았다 **[확인 필요]** |
| 고등학교 성취수준 데이터 | `data/kr/2022/achievement-levels/` | 한국교육과정평가원 자료. **조사상 공공누리 제2유형(출처표시, 상업적 이용 금지)으로 보며 확인 중이다.** 조건과 근거는 그 폴더의 `README.md` |

성취수준을 쓰는 답에는 출처와 이용 조건을 함께 밝힌다. 모든 데이터는 아직 사람이 원문과 하나하나 검토하지 않았다(`reviewed: false`). 학교 제출 문서에 옮길 때는 고시 원문과 대조한다.
