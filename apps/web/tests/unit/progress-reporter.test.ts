import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createReporter, readingDepth, REPORT_INTERVAL_MS, videoPercent } from "@/lib/progress/reporter";

describe("createReporter (FR-002, SC-005)", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("sends at most one report per interval during playback", async () => {
    const send = vi.fn().mockResolvedValue(null);
    const reporter = createReporter(send);
    reporter.start();
    for (let second = 0; second < 60; second++) {
      reporter.update({ position: second, percent: second });
      await vi.advanceTimersByTimeAsync(1000);
    }
    reporter.stop();
    expect(send.mock.calls.length).toBeLessThanOrEqual(60_000 / REPORT_INTERVAL_MS);
    expect(send.mock.calls.length).toBeGreaterThan(0);
  });

  it("doesn't repeat an unchanged value", async () => {
    const send = vi.fn().mockResolvedValue(null);
    const reporter = createReporter(send);
    reporter.update({ position: 5, percent: 5 });
    reporter.flush();
    await vi.advanceTimersByTimeAsync(0);
    reporter.flush();
    await vi.advanceTimersByTimeAsync(0);
    expect(send).toHaveBeenCalledTimes(1);
  });

  it("after a failure sends only the newest value", async () => {
    const send = vi.fn().mockRejectedValueOnce(new Error("offline")).mockResolvedValue(null);
    const reporter = createReporter(send);
    reporter.update({ position: 5, percent: 5 });
    reporter.flush();
    await vi.advanceTimersByTimeAsync(0);
    reporter.update({ position: 20, percent: 20 });
    reporter.flush();
    await vi.advanceTimersByTimeAsync(0);
    expect(send).toHaveBeenCalledTimes(2);
    expect(send.mock.calls[1]?.[0]).toEqual({ position: 20, percent: 20 });
  });

  it("the leaving report goes out even while another is running, with keepalive", async () => {
    let finish: (value: unknown) => void = () => {};
    const send = vi
      .fn()
      .mockImplementationOnce(() => new Promise((resolve) => (finish = resolve)))
      .mockResolvedValue(null);
    const reporter = createReporter(send);
    reporter.update({ position: 5, percent: 5 });
    reporter.flush();
    reporter.update({ position: 6, percent: 6 });
    reporter.flush();
    expect(send).toHaveBeenCalledTimes(1);
    reporter.flush(true);
    expect(send).toHaveBeenCalledTimes(2);
    expect(send.mock.calls[1]?.[1]).toBe(true);
    finish(null);
    await vi.advanceTimersByTimeAsync(0);
  });
});

describe("measurements", () => {
  it("reading depth", () => {
    expect(readingDepth(0, 2000, 1000)).toBe(50);
    expect(readingDepth(500, 1000, 1000)).toBe(50);
    expect(readingDepth(-1000, 2000, 1000)).toBe(100);
    expect(readingDepth(2000, 1000, 1000)).toBe(0);
    expect(readingDepth(0, 0, 1000)).toBeNull();
  });

  it("video percent rounds down and stays in range", () => {
    expect(videoPercent(899, 1000)).toBe(89);
    expect(videoPercent(900, 1000)).toBe(90);
    expect(videoPercent(2000, 1000)).toBe(100);
    expect(videoPercent(10, 0)).toBe(0);
  });
});
