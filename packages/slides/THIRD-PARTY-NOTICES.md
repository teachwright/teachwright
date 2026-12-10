# 제3자 고지 (Third-party notices)

이 패키지의 코드는 MIT 라이선스(`LICENSE`)를 따른다. 아래 글꼴은 각자의 라이선스를 따른다.

## 엔진 코드의 출처

`engine/` 과 `src/` 의 일부는 같은 저작자의 Teachpod 0.1.1(로컬 웹 앱)에서 가져와 다듬었다.
엔진 안에는 다른 사람의 라이브러리 코드가 들어 있지 않다(외부 패키지 없음).

## 글꼴 (`fonts/`) — SIL Open Font License 1.1

글꼴마다 폴더 안 `LICENSE.txt` 에 저작권 문구와 라이선스 전문이 있다. 라이선스 원문: https://openfontlicense.org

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
