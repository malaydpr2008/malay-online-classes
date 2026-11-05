import { beforeEach, describe, expect, it, vi } from "vitest";

const calls: { saved: boolean; finish: (ok: boolean) => void }[] = [];
vi.mock("@/lib/progress/api", () => ({
  setSaved: vi.fn(
    (_kind: string, _key: string, saved: boolean) =>
      new Promise<boolean>((finish) => {
        calls.push({ saved, finish });
      }),
  ),
}));

import { changeSaved } from "@/lib/progress/store";

const settle = () => new Promise((done) => setTimeout(done, 0));

beforeEach(() => {
  calls.length = 0;
});

describe("changeSaved (US5)", () => {
  it("sends quick presses one at a time, in order", async () => {
    const first = changeSaved("lesson", "k", true);
    const second = changeSaved("lesson", "k", false);
    const third = changeSaved("lesson", "k", true);
    await settle();
    expect(calls.map((call) => call.saved)).toEqual([true]);
    calls[0]?.finish(true);
    await first;
    await settle();
    expect(calls.map((call) => call.saved)).toEqual([true, false]);
    calls[1]?.finish(true);
    await second;
    await settle();
    expect(calls.map((call) => call.saved)).toEqual([true, false, true]);
    calls[2]?.finish(true);
    expect(await third).toBe(true);
  });

  it("a refusal doesn't stop the next press", async () => {
    const first = changeSaved("lesson", "k", true);
    await settle();
    calls[0]?.finish(false);
    expect(await first).toBe(false);
    const second = changeSaved("lesson", "k", true);
    await settle();
    calls[1]?.finish(true);
    expect(await second).toBe(true);
  });
});
