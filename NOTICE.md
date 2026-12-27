# 라이선스와 제3자 고지

Teachwright의 코드와 문서는 MIT 라이선스(`LICENSE`)를 따릅니다. 아래 데이터와 구성 요소는 각자의 조건을 따릅니다.

## 교육과정 데이터

| 위치 | 내용 | 출처 | 조건 |
|---|---|---|---|
| `data/kr/2022/`, `shared/curriculum/2022/` | 2022 개정 교육과정 성취기준·해설·영역 | Teachwright Curriculum Atlas (교육부 고시 원문 기반) | CC BY 4.0 (출처 표시) |
| 같은 곳 | 성취기준 원문 | 교육부 고시 제2022-33호, 국가교육위원회 고시 제2024-3호 (국가교육과정정보센터) | 공공 저작물 |
| `shared/curriculum/core-ideas/`, `teaching-assessment/`, `data/kr/2022/core-ideas.json` | 핵심 아이디어, 교수·학습 및 평가 | 위 고시의 교과별 별책 | 공공 저작물 |
| `data/kr/2022/achievement-levels/` (npm 패키지 `@teachwright/curriculum`의 `data/kr/2022/achievement-levels/`에도 실림) | 고등학교 공통·선택과목 성취기준별·영역별 성취수준 | 한국교육과정평가원, 2022 개정 교육과정에 따른 고등학교 공통과목·선택과목 성취수준(2024~2025), 국가교육과정정보센터(NCIC) <https://ncic.re.kr/bbs/standard/list.do> | **출처 표시** |

- 성취수준 데이터에는 저장소의 MIT·CC BY 4.0이 적용되지 않습니다. 상업 배포물에 넣지 않고, 다시 쓸 때 위 출처를 붙입니다. 사람이 원문과 전수 대조하지 않았습니다(`reviewed: false`). 근거와 남은 의문은 `data/kr/2022/achievement-levels/README.md`, `docs/research/achievement-levels-license.md`에 있습니다.
- 로컬 MCP 서버(`teachwright-mcp`)의 `get_achievement_levels` 도구가 이 데이터를 쓰며, 답마다 출처와 이용 조건을 붙입니다. 원격 MCP 서버(`packages/mcp-remote`)에도 함께 실려 있습니다.

## 코드와 파일

| 위치 | 구성 요소 | 조건 | 고지 파일 |
|---|---|---|---|
| `shared/scripts/make_hwpx_skeleton.hwpx` | python-hwpx Skeleton | Apache-2.0 | `shared/scripts/make_hwpx_LICENSE.txt`, `make_hwpx_NOTICE.txt` |
| `skills/assessment-items/assets/exam-figures.pack` | 시험지 그림 155장(인물, 소품, 실험 기구, 배경과 장면) | MIT | 이 파일 "저작자 본인 제작" |
| `packages/slides/fonts/` | 한글 글꼴 16종 (Pretendard, SUIT, IBM Plex 등) | SIL Open Font License 1.1 | `packages/slides/THIRD-PARTY-NOTICES.md`, 각 폴더 `LICENSE.txt` |
| `packages/slides/engine/` | Teachpod 0.1.1 슬라이드 엔진 (같은 저작자) | MIT | `packages/slides/THIRD-PARTY-NOTICES.md` |
| `packages/slides/engine/themes.js`, `packages/slides/engine/families/*.js` | 슬라이드 디자인 파일(기본 테마 10종, 디자인 묶음 98종·색 갈래 980종) | MIT | 이 파일 "저작자 본인 제작" |
| `skills/worksheet/assets/packs/` (`d4.pack`, `scenes.pack`, `mascot.pack`), `extras/worksheet-packs/` (`art.pack`, `d4-thumbs.pack` 미리보기 그림) | 학습지 그림 묶음과 디자인 미리보기 그림 | MIT | 이 파일 "저작자 본인 제작" |
| `skills/worksheet/assets/templates/` (`parts.json`, `d4_frames.json`, `designs.json` 등) | 학습지 4세대 부품(Teachpod `parts.js`, `ws-d4.css`)과 디자인 값을 옮긴 자료 | MIT | 이 파일 "저작자 본인 제작" |
| `skills/`, `shared/`, `tools/` | teacher-kit 0.6.1 (같은 저작자, CC BY-NC 4.0에서 MIT로 다시 내놓음) | MIT | 이 파일 |

## 저작자 본인 제작

아래 파일은 Teachwright 저작자가 직접 그리고 만든 것입니다(다른 사람의 그림·글꼴·코드를 넣지 않았습니다). 저장소의 다른 코드와 똑같이 MIT 라이선스(`LICENSE`)로 배포합니다.

- 학습지 그림 묶음: `skills/worksheet/assets/packs/d4.pack`(4세대 디자인 부품 그림), `scenes.pack`(쪽 배경 그림), `mascot.pack`(마스코트), `extras/worksheet-packs/art.pack`(그림 전체 묶음), `extras/worksheet-packs/d4-thumbs.pack`(4세대 디자인 미리보기 그림 244장)
- 시험지 그림 묶음: `skills/assessment-items/assets/exam-figures.pack`. 그림 생성 AI(OpenAI Codex)로 새로 만들어 다듬었습니다. 인물은 모두 가상이며 실제 인물을 본뜨지 않았습니다.
- 슬라이드 디자인 파일: `packages/slides/engine/themes.js`(기본 테마), `packages/slides/engine/families/*.js`(디자인 묶음과 색 갈래)
- 학습지 4세대 부품: Teachpod의 `parts.js`, `ws-d4.css`. 이 저장소에는 그 값을 옮긴 `skills/worksheet/assets/templates/`의 JSON 자료와 위 그림 묶음으로 들어 있습니다.

Teachpod 원본에 함께 있던 학교 평가계획 예시 한글 파일(hwpx) 4개는 가져오지 않았습니다.

## 글꼴 저작권 (SIL Open Font License 1.1)

`packages/slides/fonts/`의 글꼴 16종은 각자 아래 저작권을 가지며 SIL Open Font License 1.1(<https://openfontlicense.org>)로 배포됩니다. MIT 라이선스는 이 글꼴에 적용되지 않습니다. 아래 저작권 줄은 각 폴더 `LICENSE.txt`의 첫머리를 그대로 옮긴 것이고, 라이선스 전문도 그 파일에 있습니다. 출처와 파일 형식(WOFF 감싸기)은 `packages/slides/THIRD-PARTY-NOTICES.md`에 있습니다.

| 폴더 | 글꼴 | 저작권 줄 (`LICENSE.txt` 그대로) |
|---|---|---|
| `pretendard` | Pretendard Variable | Copyright (c) 2021, Kil Hyung-jin (https://github.com/orioncactus/pretendard), with Reserved Font Name Pretendard. |
| `suit` | SUIT Variable | Copyright (c) 2022, SUNN (http://sun.fo/suit), with Reserved Font Name SUIT. |
| `wanted` | Wanted Sans Variable | Copyright 2024 The Wanted Sans Project Authors (https://github.com/wanteddev/wanted-sans) |
| `plex` | IBM Plex Sans KR | Copyright © 2017 IBM Corp. with Reserved Font Name "Plex" |
| `plexmono` | IBM Plex Mono | Copyright © 2017 IBM Corp. with Reserved Font Name "Plex" |
| `jua` | Jua | Copyright 2018 The Jua Project Authors |
| `dohyeon` | Do Hyeon | Copyright 2018 The Do Hyeon Project Authors |
| `blackhan` | Black Han Sans | Copyright 2015 The Black Han Sans Project Authors (https://github.com/zesstype/Black-Han-Sans) |
| `gowun` | Gowun Dodum | Copyright 2021 The Gowun Dodum Project Authors (https://github.com/yangheeryu/Gowun-Dodum) |
| `myeongjo` | Nanum Myeongjo | Copyright (c) 2010, NHN Corporation (http://www.nhncorp.com), with Reserved Font Name Nanum, Naver Nanum, NanumGothic, Naver NanumGothic, NanumMyeongjo, Naver NanumMyeongjo, NanumBrush, Naver NanumBrush, NanumPen, Naver NanumPen |
| `sunflower` | Sunflower | Copyright 2008 The Sunflower Project Authors |
| `hahmlet` | Hahmlet | Copyright 2020 The Hahmlet Project Authors (https://github.com/hyper-type/hahmlet) |
| `gugi` | Gugi | Copyright (c) 2017 by TAE System & Typefaces Co.. All rights reserved. |
| `orbit` | Orbit | Copyright 2022 The Orbit Project Authors (https://github.com/JAMO-TYPEFACE/Orbit) |
| `hanna` | BM HANNA | Copyright 2013 Woowa Brothers Corporation (help@woowahan.com), with Reserved Font Name 'Hanna' |
| `singleday` | Single Day | Copyright 2015 DXKorea Inc. All rights reserved. |

## 상표

"Claude"는 Anthropic의, "Codex"와 "ChatGPT"는 OpenAI의 상표입니다. Teachwright는 이들 회사와 관련이 없는 독립 오픈소스 프로젝트입니다.
