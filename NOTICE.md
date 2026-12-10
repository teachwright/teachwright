# 라이선스와 제3자 고지

Teachwright의 코드와 문서는 MIT 라이선스(`LICENSE`)를 따릅니다. 아래 데이터와 구성 요소는 각자의 조건을 따릅니다.

## 교육과정 데이터

| 위치 | 내용 | 출처 | 조건 |
|---|---|---|---|
| `data/kr/2022/`, `shared/curriculum/2022/` | 2022 개정 교육과정 성취기준·해설·영역 | [greatsong/k-curriculum-2022](https://github.com/greatsong/k-curriculum-2022) v3.0.1 | CC BY 4.0 (출처 표시) |
| 같은 곳 | 성취기준 원문 | 교육부 고시 제2022-33호, 국가교육위원회 고시 제2024-3호 (국가교육과정정보센터) | 공공 저작물 |
| `shared/curriculum/core-ideas/`, `teaching-assessment/`, `data/kr/2022/core-ideas.json` | 핵심 아이디어, 교수·학습 및 평가 | 위 고시의 교과별 별책 | 공공 저작물 |
| `data/kr/2022/achievement-levels/` (npm 패키지 `@teachwright/curriculum`의 `data/kr/2022/achievement-levels/`에도 실림) | 고등학교 공통·선택과목 성취기준별·영역별 성취수준 | 한국교육과정평가원, 2022 개정 교육과정에 따른 고등학교 공통과목·선택과목 성취수준(2024~2025), 국가교육과정정보센터(NCIC) <https://ncic.re.kr/bbs/standard/list.do> | **비상업적 이용만, 출처 표시** (조사상 공공누리 제2유형 추정, 평가원 확인 전) |

- 성취수준 데이터에는 저장소의 MIT·CC BY 4.0이 적용되지 않습니다. 상업 배포물에 넣지 않고, 다시 쓸 때 위 출처를 붙입니다. 사람이 원문과 전수 대조하지 않았습니다(`reviewed: false`). 근거와 남은 의문은 `data/kr/2022/achievement-levels/README.md`, `docs/research/achievement-levels-license.md`에 있습니다.
- 로컬 MCP 서버(`teachwright-mcp`)의 `get_achievement_levels` 도구가 이 데이터를 쓰며, 답마다 출처와 이용 조건을 붙입니다. 원격 MCP 서버(`packages/mcp-remote`)에는 이용 조건 확인 전이라 싣지 않았습니다.

## 코드와 파일

| 위치 | 구성 요소 | 조건 | 고지 파일 |
|---|---|---|---|
| `shared/scripts/make_hwpx_skeleton.hwpx` | python-hwpx Skeleton | Apache-2.0 | `shared/scripts/make_hwpx_LICENSE.txt`, `make_hwpx_NOTICE.txt` |
| `packages/slides/fonts/` | 한글 글꼴 16종 (Pretendard, SUIT, IBM Plex 등) | SIL Open Font License 1.1 | `packages/slides/THIRD-PARTY-NOTICES.md`, 각 폴더 `LICENSE.txt` |
| `packages/slides/engine/` | Teachpod 0.1.1 슬라이드 엔진 (같은 저작자) | MIT | `packages/slides/THIRD-PARTY-NOTICES.md` |
| `skills/`, `shared/`, `tools/` | teacher-kit 0.6.1 (같은 저작자, CC BY-NC 4.0에서 MIT로 다시 내놓음) | MIT | 이 파일 |

## 상표

"Claude"는 Anthropic의, "Codex"와 "ChatGPT"는 OpenAI의 상표입니다. Teachwright는 이들 회사와 관련이 없는 독립 오픈소스 프로젝트입니다.
