import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { refreshOnStart } from "@/lib/refresh-on-start";

const wait = () => Promise.resolve();
const ok = () => new Response("{}", { status: 200 });

describe("refreshOnStart", () => {
  beforeEach(() => {
    vi.stubEnv("CMS_REVALIDATE_SECRET", "s3cret");
    vi.stubEnv("API_INTERNAL_URL", "http://api:8000");
    vi.stubEnv("PORT", "3000");
  });
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.restoreAllMocks();
  });

  it("refreshes the pages once the API answers", async () => {
    const fetcher = vi
      .fn<typeof fetch>()
      .mockRejectedValueOnce(new TypeError("refused")) // the API is still starting
      .mockResolvedValueOnce(new Response("", { status: 503 }))
      .mockImplementation(() => Promise.resolve(ok()));
    expect(await refreshOnStart({ fetcher, wait })).toBe(true);
    const urls = fetcher.mock.calls.map(([url]) => url);
    expect(urls).toEqual([
      "http://api:8000/api/v1/health/live/",
      "http://api:8000/api/v1/health/live/",
      "http://api:8000/api/v1/health/live/",
      "http://127.0.0.1:3000/cms-revalidate",
    ]);
    expect(fetcher.mock.calls[3]?.[1]).toMatchObject({
      method: "POST",
      headers: { "X-Revalidate-Secret": "s3cret" },
    });
  });

  it("does nothing without the secret", async () => {
    vi.stubEnv("CMS_REVALIDATE_SECRET", "");
    const fetcher = vi.fn<typeof fetch>();
    expect(await refreshOnStart({ fetcher, wait })).toBe(false);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("gives up, and says so, when the API never answers", async () => {
    const wait = vi.fn((_ms: number) => Promise.resolve());
    const error = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const fetcher = vi.fn<typeof fetch>().mockRejectedValue(new TypeError("refused"));
    expect(await refreshOnStart({ fetcher, wait })).toBe(false);
    expect(fetcher).toHaveBeenCalledTimes(100);
    const waits = wait.mock.calls.map(([ms]) => ms);
    expect(waits.slice(0, 2)).toEqual([250, 250]);
    expect(waits.at(-1)).toBe(5000);
    expect(error).toHaveBeenCalledOnce();
  });
});
