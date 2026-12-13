/**
 * 한글 파일 도구의 요청 수 제한. 보관소는 Workers KV(무료: 쓰기 하루 1,000건, 00:00 UTC 에 초기화)다.
 * 무료 요금제에서 KV 한도를 넘으면 그 작업은 "fail with an error" 로 거절될 뿐 요금이 나가지 않는다
 * (https://developers.cloudflare.com/kv/platform/limits/ , 2026-12-13 확인).
 *
 * Cloudflare 의 Rate Limiting 바인딩은 요금제·비용이 문서에 없어 쓰지 않고, Worker 인스턴스(isolate)
 * 메모리에서 센다. 설정·비용이 없는 대신 인스턴스마다 따로 세므로, 여러 인스턴스가 함께 돌아 계정 전체가
 * 하루 1,000건을 넘으면 KV 쓰기가 실패한다. 그때도 tool.ts 가 "오늘 한도가 찼다"고 답한다.
 */

export interface WindowRule {
  /** 창 하나에 허용하는 횟수 */
  limit: number;
  /** 창 길이 (밀리초) */
  windowMs: number;
  /** true 면 창을 시각의 배수(예: 하루 창은 00:00 UTC)에 맞춘다. 아니면 첫 요청부터 잰다. */
  aligned?: boolean;
}

/** 열쇠(예: 접속 주소)마다 정해진 창 안의 횟수를 센다. 메모리가 끝없이 늘지 않게 열쇠 수를 묶는다. */
export class FixedWindowLimiter {
  private readonly counts = new Map<string, { start: number; count: number }>();

  constructor(private readonly rule: WindowRule, private readonly maxKeys = 10_000) {}

  /** 허용하면 0, 막으면 다시 시도할 수 있을 때까지 남은 초(1 이상)를 돌려준다. 막힌 시도는 세지 않는다. */
  take(key: string, now: number): number {
    const { limit, windowMs, aligned } = this.rule;
    const start = aligned ? now - (now % windowMs) : now;
    const entry = this.counts.get(key);
    if (!entry || now - entry.start >= windowMs) {
      this.makeRoom(now);
      this.counts.set(key, { start, count: 1 });
      return 0;
    }
    if (entry.count >= limit) return Math.max(1, Math.ceil((entry.start + windowMs - now) / 1000));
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

const DAY_MS = 86_400_000;

/**
 * 제한 값. ChatGPT 같은 앱은 여러 사용자의 도구 호출을 같은 서버 주소에서 보낼 수 있어, 만들기의 주소별 상한은 넉넉히 둔다.
 * 하루 만들기는 인스턴스마다 300건: KV 무료 쓰기(계정 전체 하루 1,000건) 안에 인스턴스 셋까지 들어간다.
 */
export const HWPX_RATE_RULES = {
  createPerClient: { limit: 10, windowMs: 60_000 },
  createDaily: { limit: 300, windowMs: DAY_MS, aligned: true },
  downloadPerClient: { limit: 30, windowMs: 60_000 },
  downloadAll: { limit: 600, windowMs: 60_000 },
} as const satisfies Record<string, WindowRule>;

export type HwpxRateRules = { [K in keyof typeof HWPX_RATE_RULES]: WindowRule };

/** 막힘 결과. daily 면 오늘(UTC) 몫이 다 찬 것, 아니면 잠깐 몰린 것. */
export interface RateBlock {
  retryAfter: number;
  daily: boolean;
}

const ALL = '*';

/** 만들기·받기 제한을 한데 묶은 것. 처리기가 인스턴스마다 하나 만든다. */
export class HwpxRateLimits {
  private readonly createPerClient: FixedWindowLimiter;
  private readonly createDaily: FixedWindowLimiter;
  private readonly downloadPerClient: FixedWindowLimiter;
  private readonly downloadAll: FixedWindowLimiter;

  constructor(rules: HwpxRateRules = HWPX_RATE_RULES) {
    this.createPerClient = new FixedWindowLimiter(rules.createPerClient);
    this.createDaily = new FixedWindowLimiter(rules.createDaily);
    this.downloadPerClient = new FixedWindowLimiter(rules.downloadPerClient);
    this.downloadAll = new FixedWindowLimiter(rules.downloadAll);
  }

  /** 파일 하나 만들기. 허용하면 null. */
  create(client: string, now: number): RateBlock | null {
    const minute = this.createPerClient.take(client, now);
    if (minute > 0) return { retryAfter: minute, daily: false };
    const day = this.createDaily.take(ALL, now);
    return day > 0 ? { retryAfter: day, daily: true } : null;
  }

  /** 파일 하나 받기. 허용하면 0, 아니면 기다릴 초. */
  download(client: string, now: number): number {
    return this.downloadPerClient.take(client, now) || this.downloadAll.take(ALL, now);
  }
}

/** Cloudflare 가 붙이는 접속 주소. 없으면(로컬 시험) 한 열쇠로 묶는다. */
export function clientKey(request: Request): string {
  return request.headers.get('cf-connecting-ip') ?? 'local';
}
