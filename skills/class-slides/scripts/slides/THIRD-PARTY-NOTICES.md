# 제3자 고지 (Third-party notices)

이 패키지의 코드는 MIT 라이선스(`LICENSE`)를 따른다. 아래 글꼴은 각자의 라이선스를 따른다.

## 엔진 코드의 출처

`engine/` 과 `src/` 의 일부는 같은 저작자의 Teachpod 0.1.1(로컬 웹 앱)에서 가져와 다듬었다.
엔진 안에는 다른 사람의 라이브러리 코드가 들어 있지 않다(외부 패키지 없음).

## 지도 바탕 자료 (`engine/map-data/`) — 퍼블릭 도메인

지도 장면(map)의 땅 모양·경계·강·지명 좌표는 Natural Earth(https://www.naturalearthdata.com) 자료로 만들었다.
Natural Earth 는 퍼블릭 도메인이다("Natural Earth is in the public domain", 이용 약관: https://www.naturalearthdata.com/about/terms-of-use/). 저작권 표시 의무는 없지만 출처를 밝혀 둔다.
Teachpod 의 지도 자료 만들기 스크립트가 아래 원본을 줄이고 부호화한 결과를 그대로 옮겼다(파일 머리에 같은 출처가 적혀 있다).

| 파일 | 원본 (각 파일 머리의 출처 줄) |
|---|---|
| `map-data/world.js` | Natural Earth 1:50m Admin 0 – Countries (퍼블릭 도메인). 경계는 오늘날의 사실상 경계. 남극과 아주 작은 섬은 뺐다 |
| `map-data/korea.js` | Natural Earth 1:10m Admin 1 – States, Provinces / Admin 0 – Countries(독도) / Rivers + lake centerlines (퍼블릭 도메인). 시도 이름은 Teachpod 저작자가 직접 적었다 |
| `map-data/places.js` | Natural Earth 1:10m Populated Places (퍼블릭 도메인). 표에 없는 우리나라 시·군 등 일부 지명(줄 끝 값이 `"hand"`)은 Teachpod 저작자가 직접 적은 좌표다 |

지도 이름 표(`engine/maps-names.js`: 보기·별칭·묶음·바다 이름 자리)와 지도 엔진(`maps.js`, `maps-draw.js`)은 Teachpod 저작자가 쓴 코드로 이 패키지의 MIT 라이선스를 따른다.

## 글꼴 (`fonts/`) — SIL Open Font License 1.1

글꼴마다 폴더 안 `LICENSE.txt` 에 저작권 문구와 라이선스 전문이 있고, 모두 모은 것이 `fonts/LICENSES.txt` 다(스킬 묶음에는 모은 파일만 들어간다). 라이선스 원문: https://openfontlicense.org

| 폴더 | 글꼴 | 저작권 | 출처 |
|---|---|---|---|
| pretendard | Pretendard Variable | Copyright (c) 2021, Kil Hyung-jin, Reserved Font Name Pretendard | https://github.com/orioncactus/pretendard (v1.3.9) |
| suit | SUIT Variable | Copyright (c) 2022, SUNN, Reserved Font Name SUIT | https://github.com/sun-typeface/SUIT |
| wanted | Wanted Sans Variable | Copyright 2024 The Wanted Sans Project Authors | https://github.com/wanteddev/wanted-sans |
| plex | IBM Plex Sans KR | Copyright © 2017 IBM Corp., Reserved Font Name "Plex" | google/fonts ofl/ibmplexsanskr |
| plexmono | IBM Plex Mono | Copyright © 2017 IBM Corp., Reserved Font Name "Plex" | google/fonts ofl/ibmplexmono |
| jua | Jua | Copyright 2018 The Jua Project Authors | google/fonts ofl/jua |
| dohyeon | Do Hyeon | Copyright 2018 The Do Hyeon Project Authors | google/fonts ofl/dohyeon |
| blackhan | Black Han Sans | Copyright 2015 The Black Han Sans Project Authors | google/fonts ofl/blackhansans |
| gowun | Gowun Dodum | Copyright 2021 The Gowun Dodum Project Authors | google/fonts ofl/gowundodum |
| myeongjo | Nanum Myeongjo (Regular, Bold) | Copyright (c) 2010, NHN Corporation, Reserved Font Name Nanum | google/fonts ofl/nanummyeongjo |
| sunflower | Sunflower | Copyright 2008 The Sunflower Project Authors | google/fonts ofl/sunflower |
| hahmlet | Hahmlet | Copyright 2020 The Hahmlet Project Authors | google/fonts ofl/hahmlet |
| gugi | Gugi | Copyright (c) 2017 by TAE System & Typefaces Co. | google/fonts ofl/gugi |
| orbit | Orbit | Copyright 2022 The Orbit Project Authors | google/fonts ofl/orbit |
| hanna | BM HANNA | Copyright 2013 Woowa Brothers Corporation, Reserved Font Name 'Hanna' | google/fonts ofl/hanna |
| singleday | Single Day | Copyright 2015 DXKorea Inc. | google/fonts ofl/singleday |

정확한 문구는 각 `LICENSE.txt` 가 기준이다.

형식: woff2 글꼴(pretendard, suit, wanted)은 받은 그대로다. 나머지는 ttf를 WOFF 1.0으로 감쌌다(`scripts/build-fonts.mjs`,
표마다 zlib 압축만 하고 글리프·이름 표는 바꾸지 않았으며 WOFF 메타데이터를 넣지 않았다). SIL OFL FAQ 2.4에 따라 이것은
수정본(Modified Version)이 아니므로 예약 글꼴 이름을 그대로 쓴다. 글꼴을 자르지(서브셋) 않는다.
`render` 가 만든 HTML에는 이 글꼴 파일이 그대로 base64로 들어간다(OFL은 문서에 넣어 배포하는 것을 허용한다).

## 넣지 않은 것

- PPHTML-BD(`server/pphtml`, MIT, Copyright (c) 2026 Krocean and PPHTML-BD contributors): Teachpod의 .pptm 내보내기에 쓰였다.
  이 패키지는 PPTX/PPTM 내보내기를 넣지 않았으므로 PPHTML-BD 코드와 그 안의 글꼴·도구(babel, PostCSS, harfbuzzjs, pako, core-js 등)를 포함하지 않는다.
  나중에 넣으면 그 `LICENSE` 와 `THIRD-PARTY-NOTICES.md` 를 함께 옮겨야 한다.
- 지도 자료(`engine/map-data`)와 지도 엔진: 포함하지 않는다.
