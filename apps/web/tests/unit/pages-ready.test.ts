import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { holdPagesUntil, pagesReady } from "@/lib/pages-ready";

describe("pagesReady", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("holds nothing when nobody asked for it", () => {
    expect(pagesReady()).toBeUndefined();
  });

  it("holds pages until the refresh is done, then lets every request through at once", async () => {
    let finish = () => {};
    holdPagesUntil(new Promise<void>((resolve) => (finish = resolve)));
    const waiting = pagesReady();
    expect(waiting).toBeInstanceOf(Promise);
    finish();
    await waiting;
    expect(pagesReady()).toBeUndefined();
  });

  it("doesn't hold them after a failure", async () => {
    holdPagesUntil(Promise.reject(new Error("no")));
    await pagesReady();
    expect(pagesReady()).toBeUndefined();
  });

  it("gives up after the longest wait", async () => {
    holdPagesUntil(new Promise(() => {}), 1000);
    const waiting = pagesReady();
    await vi.advanceTimersByTimeAsync(1000);
    await waiting;
    expect(pagesReady()).toBeUndefined();
  });
});
