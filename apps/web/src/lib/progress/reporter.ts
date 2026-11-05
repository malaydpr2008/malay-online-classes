/**
 * Sends progress at most once per interval (FR-002, SC-005). Only the newest value matters: a failed
 * send keeps it for the next tick, and one request runs at a time, except the last one on leaving.
 */
export type Report = { position: number; percent: number };
export type Send = (report: Report, keepalive: boolean) => Promise<unknown>;

export const REPORT_INTERVAL_MS = 15_000;

export function createReporter(send: Send) {
  let latest: Report | null = null;
  let sent: Report | null = null;
  let busy = false;
  let timer: ReturnType<typeof setInterval> | null = null;

  const unsent = () =>
    latest !== null && (sent === null || latest.position !== sent.position || latest.percent !== sent.percent);

  function flush(keepalive = false): void {
    if (!unsent() || (busy && !keepalive)) return;
    const report = latest as Report;
    busy = true;
    send(report, keepalive)
      .then(() => {
        sent = report;
      })
      .catch(() => {
        // kept: the next tick, or coming back online, sends the newest value
      })
      .finally(() => {
        busy = false;
      });
  }

  return {
    update(report: Report): void {
      latest = report;
    },
    flush,
    start(): void {
      timer ??= setInterval(() => flush(), REPORT_INTERVAL_MS);
    },
    stop(): void {
      if (timer !== null) clearInterval(timer);
      timer = null;
    },
  };
}

/** How far through the element the reader has reached, 0–100; null when it isn't displayed. */
export function readingDepth(top: number, height: number, viewport: number): number | null {
  if (height <= 0) return null;
  return Math.max(0, Math.min(100, Math.floor(((viewport - top) / height) * 100)));
}

/** Video percent for display and reports (the server recomputes it from the stored duration). */
export function videoPercent(time: number, duration: number): number {
  return duration > 0 ? Math.max(0, Math.min(100, Math.floor((time / duration) * 100))) : 0;
}
