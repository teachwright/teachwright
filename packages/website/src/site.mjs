/**
 * 공식 사이트 Worker 가 쓰는 함수 (src/worker.js 에서 부른다).
 * Worker 진입 파일은 처리기 말고 다른 값을 내보내면 런타임이 받지 않으므로 여기에 따로 둔다.
 */

export const SITE_HOST = 'teachwright.dev';
export const WWW_HOST = 'www.teachwright.dev';
/** 영구 이동을 브라우저·캐시가 들고 있을 시간 (초). 하루로 잡아 잘못되었을 때 오래 남지 않게 한다. */
export const REDIRECT_MAX_AGE_SECONDS = 86_400;

/**
 * Cloudflare Web Analytics (Cloudflare 가 응답에 자동으로 넣는 방문 통계) 에 필요한 것만 허용한다.
 * - 스크립트: static.cloudflareinsights.com (실제 주소는 beacon.min.js/v… 처럼 판 번호가 붙어 호스트 단위로 허용)
 * - 전송: 자동 설정은 같은 주소의 /cdn-cgi/rum 으로 보내므로 connect-src 'self'
 * 근거: https://developers.cloudflare.com/web-analytics/faq/ ,
 *       https://developers.cloudflare.com/fundamentals/reference/policies-compliances/content-security-policies/
 */
export const WEB_ANALYTICS_SCRIPT_ORIGIN = 'https://static.cloudflareinsights.com';

/** 사이트는 같은 출처의 그림·인라인 스타일·인라인 복사 스크립트와 위 방문 통계만 쓴다. 나머지 출처는 모두 막는다. */
export const SECURITY_HEADERS = {
  'Content-Security-Policy': `default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline' ${WEB_ANALYTICS_SCRIPT_ORIGIN}; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`,
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
};

/** www 로 온 요청이면 본 주소로 보내는 응답을, 아니면 null 을 준다. */
export function wwwRedirect(request) {
  const url = new URL(request.url);
  if (url.hostname.toLowerCase() !== WWW_HOST) return null;
  const status = request.method === 'GET' || request.method === 'HEAD' ? 301 : 308;
  return new Response(null, {
    status,
    headers: { Location: `https://${SITE_HOST}${url.pathname}${url.search}`, 'Cache-Control': `public, max-age=${REDIRECT_MAX_AGE_SECONDS}` },
  });
}

/** 정적 파일 응답에 보안 머리글을 붙인다 (HTML 일 때만 CSP, 모든 응답에 nosniff). */
export function withSecurityHeaders(response) {
  const headers = new Headers(response.headers);
  const isHtml = (headers.get('content-type') ?? '').includes('text/html');
  for (const [name, value] of Object.entries(SECURITY_HEADERS)) {
    if (isHtml || name === 'X-Content-Type-Options') headers.set(name, value);
  }
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}
