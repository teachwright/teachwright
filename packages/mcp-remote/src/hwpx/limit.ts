/**
 * 한글 파일 도구의 요청 수 제한. 무료 한도(R2 쓰기 월 100만 건, Workers 요청 하루 10만 건)를 넘지 않게 한다.
 *
 * Cloudflare 의 Rate Limiting 바인딩은 요금제·비용이 문서에 없어(2026-12-13 확인) 쓰지 않고,
 * Worker 인스턴스(isolate) 메모리에서 고정 창(fixed window)으로 센다. 설정·비용이 없는 대신
 * 인스턴스마다 따로 세므로 전 세계 합계를 엄밀히 막지는 못한다 (reports/chatgpt-hwpx.md 에 적음).
 */

export interface WindowRule {
  /** 창 하나에 허용하는 횟수 */
  limit: number;
  /** 창 길이 (밀리초) */
  windowMs: number;
}

/** 열쇠(예: 접속 주소)마다 정해진 창 안의 횟수를 센다. 메모리가 끝없이 늘지 않게 열쇠 수를 묶는다. */
export class FixedWindowLimiter {
  private readonly counts = new Map<string, { start: number; count: number }>();

  constructor(private readonly rule: WindowRule, private readonly maxKeys = 10_000) {}

  /** 허용하면 0, 막으면 다시 시도할 수 있을 때까지 남은 초(1 이상)를 돌려준다. 막힌 시도는 세지 않는다. */
  take(key: string, now: number): number {
    const entry = this.counts.get(key);
    if (!entry || now - entry.start >= this.rule.windowMs) {
      this.makeRoom(now);
      this.counts.set(key, { start: now, count: 1 });
      return 0;
    }
    if (entry.count >= this.rule.limit) return Math.max(1, Math.ceil((entry.start + this.rule.windowMs - now) / 1000));
    entry.count += 1;
    return 0;
  }

  private makeRoom(now: number): void {
    if (this.counts.size < this.maxKeys) return;
    for (const [key, entry] of this.counts) {
      if (now - entry.start >= this.rule.windowMs) this.counts.delete(key);
    }
    // 창이 살아 있는 열쇠만으로 가득 찼으면(주소를 바꿔 가며 몰아치는 경우) 비운다. 전체 상한(ALL)이 따로 막는다.
    if (this.counts.size >= this.maxKeys) this.counts.clear();
  }
}

/**
 * 제한 값. ChatGPT 같은 앱은 여러 사용자의 도구 호출을 같은 서버 주소에서 보낼 수 있어, 만들기의 주소별 상한은 넉넉히 둔다.
 * 인스턴스 하나가 한 달 내내 상한까지 만들어도 200 × 24 × 30 = 14만 4천 건으로 R2 무료 쓰기(월 100만 건) 안이다.
 */
export const HWPX_RATE_RULES = {
  createPerClient: { limit: 10, windowMs: 60_000 },
  createAll: { limit: 200, windowMs: 3_600_000 },
  downloadPerClient: { limit: 30, windowMs: 60_000 },
  downloadAll: { limit: 600, windowMs: 60_000 },
} as const satisfies Record<string, WindowRule>;

export type HwpxRateRules = { [K in keyof typeof HWPX_RATE_RULES]: WindowRule };

const ALL = '*';

/** 만들기·받기 제한을 한데 묶은 것. 처리기가 인스턴스마다 하나 만든다. */
export class HwpxRateLimits {
  private readonly createPerClient: FixedWindowLimiter;
  private readonly createAll: FixedWindowLimiter;
  private readonly downloadPerClient: FixedWindowLimiter;
  private readonly downloadAll: FixedWindowLimiter;

  constructor(rules: HwpxRateRules = HWPX_RATE_RULES) {
    this.createPerClient = new FixedWindowLimiter(rules.createPerClient);
    this.createAll = new FixedWindowLimiter(rules.createAll);
    this.downloadPerClient = new FixedWindowLimiter(rules.downloadPerClient);
    this.downloadAll = new FixedWindowLimiter(rules.downloadAll);
  }

  /** 파일 하나 만들기. 0 이면 허용, 아니면 기다릴 초. */
  create(client: string, now: number): number {
    return this.createPerClient.take(client, now) || this.createAll.take(ALL, now);
  }

  /** 파일 하나 받기. 0 이면 허용, 아니면 기다릴 초. */
  download(client: string, now: number): number {
    return this.downloadPerClient.take(client, now) || this.downloadAll.take(ALL, now);
  }
}

/** Cloudflare 가 붙이는 접속 주소. 없으면(로컬 시험) 한 열쇠로 묶는다. */
export function clientKey(request: Request): string {
  return request.headers.get('cf-connecting-ip') ?? 'local';
}
