import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { masterclassSlugs, masterclassTarget, resetMasterclassCache } from "@/lib/masterclass-redirect";

function page(slugs: string[], next: number | null = null) {
  return new Response(JSON.stringify({ results: slugs.map((slug) => ({ slug })), next_page: next }));
}

describe("masterclass redirect in the proxy (slice 004)", () => {
  beforeEach(() => {
    resetMasterclassCache();
    vi.stubEnv("API_INTERNAL_URL", "http://api:8000");
  });
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
  });

  it("redirects masterclass course and lesson URLs, keeping the language", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => page(["thinking-with-shapes"])),
    );
    expect(await masterclassTarget("/courses/thinking-with-shapes")).toBe("/masterclass/thinking-with-shapes");
    expect(await masterclassTarget("/hi/courses/thinking-with-shapes/full-session")).toBe(
      "/hi/masterclass/thinking-with-shapes",
    );
    expect(await masterclassTarget("/courses/algebra-basics")).toBeNull();
    expect(await masterclassTarget("/courses")).toBeNull();
  });

  it("follows pages and caches the list for a minute", async () => {
    const fetchMock = vi.fn(async (url: string) => (url.endsWith("page=1") ? page(["a"], 2) : page(["b"])));
    vi.stubGlobal("fetch", fetchMock);
    expect([...(await masterclassSlugs())].sort()).toEqual(["a", "b"]);
    await masterclassSlugs();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("never blocks pages when the API is down", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("", { status: 503 })),
    );
    expect(await masterclassTarget("/courses/thinking-with-shapes")).toBeNull();
  });
});
