// A read that times out during `next build` is tried again before the page is prerendered as missing (slice 019).
import { afterEach, describe, expect, it, vi } from "vitest";
import { softAtBuild } from "@/lib/cms";

const timeout = () => new DOMException("The operation was aborted due to timeout", "TimeoutError");
const building = () => vi.stubEnv("NEXT_PHASE", "phase-production-build");

afterEach(() => vi.unstubAllEnvs());

describe("softAtBuild", () => {
  it("tries a timed-out read again at build time", async () => {
    building();
    const read = vi.fn().mockRejectedValueOnce(timeout()).mockResolvedValueOnce("page");
    await expect(softAtBuild(read, null)).resolves.toBe("page");
    expect(read).toHaveBeenCalledTimes(2);
  });

  it("gives the fallback after three timeouts", async () => {
    building();
    const read = vi.fn().mockRejectedValue(timeout());
    await expect(softAtBuild(read, "fallback")).resolves.toBe("fallback");
    expect(read).toHaveBeenCalledTimes(3);
  });

  it("gives the fallback at once when there is no API to reach", async () => {
    building();
    const read = vi.fn().mockRejectedValue(new TypeError("fetch failed"));
    await expect(softAtBuild(read, null)).resolves.toBeNull();
    expect(read).toHaveBeenCalledTimes(1);
  });

  it("throws at runtime without trying again, so ISR keeps the last good page", async () => {
    vi.stubEnv("NEXT_PHASE", "");
    const read = vi.fn().mockRejectedValue(timeout());
    await expect(softAtBuild(read, null)).rejects.toThrow("timeout");
    expect(read).toHaveBeenCalledTimes(1);
  });
});
