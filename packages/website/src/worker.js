/**
 * teachwright.dev 공식 사이트 앞에 서는 작은 Worker.
 * - www.teachwright.dev 로 온 요청은 teachwright.dev 로 301 (경로·쿼리 그대로, GET·HEAD 가 아니면 308).
 * - 나머지는 정적 파일(dist/, ASSETS 바인딩)을 그대로 주고, HTML 에는 보안 머리글을 붙인다.
 * mcp.teachwright.dev 는 이 Worker 와 상관없다 (packages/mcp-remote).
 */
import { withSecurityHeaders, wwwRedirect } from './site.mjs';

export default {
  async fetch(request, env) {
    const moved = wwwRedirect(request);
    if (moved) return moved;
    return withSecurityHeaders(await env.ASSETS.fetch(request));
  },
};
