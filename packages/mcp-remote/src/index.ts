import { bundledCurriculum, bundledLandingHtml } from './data.js';
import { createRemoteHandler } from './handler.js';

/**
 * 엔진(검색 색인 포함)은 전역 범위에서 한 번만 만든다. Worker 가 시작할 때(시작 시간 상한 1초) 하므로
 * 요청마다 데이터를 다시 읽거나 색인을 만들지 않는다. 같은 isolate 의 다음 요청은 이 값을 그대로 쓴다.
 * 브라우저용 소개 페이지도 이때 한 번 만든다 (숫자는 묶은 데이터에서 센다).
 */
const curriculum = bundledCurriculum();
const handle = createRemoteHandler(curriculum, { landingHtml: bundledLandingHtml(curriculum) });

export default {
  fetch(request: Request): Promise<Response> {
    return handle(request);
  },
};
