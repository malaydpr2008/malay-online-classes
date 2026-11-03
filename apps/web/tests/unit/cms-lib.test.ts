// lib/cms.ts (research R7/R8) and the internal revalidation route (contracts/revalidation.md).
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const revalidateTag = vi.fn();
const revalidatePath = vi.fn();
vi.mock("next/cache", () => ({ revalidateTag, revalidatePath }));

const { getPage, getPagePaths, getSiteChrome, pathFromSegments } = await import("@/lib/cms");
const { POST } = await import("@/app/cms-revalidate/route");

const fetchMock = vi.fn();

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
  fetchMock.mockReset();
  revalidateTag.mockReset();
  revalidatePath.mockReset();
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

describe("CMS reads", () => {
  it("tag every read with `cms` and a 5-minute safety net", async () => {
    fetchMock.mockResolvedValue(json({ title: "Home" }));
    await getPage("/", "hi");
    const [request, init] = fetchMock.mock.calls[0]!;
    expect((request as Request).url).toContain("/api/v1/cms/pages/resolve/?path=%2F&locale=hi");
    expect(init.next).toEqual({ tags: ["cms"], revalidate: 300 });
    expect(init.signal).toBeInstanceOf(AbortSignal);
  });

  it("a 404 is 'no page', not an error", async () => {
    fetchMock.mockResolvedValue(json({ detail: "No page" }, 404));
    await expect(getPage("/nope", "en")).resolves.toBeNull();
  });

  it("at runtime an unreachable API throws (ISR keeps the last good page)", async () => {
    fetchMock.mockRejectedValue(new TypeError("fetch failed"));
    await expect(getPage("/", "en")).rejects.toThrow();
    await expect(getSiteChrome("en")).rejects.toThrow();
  });

  it("during `next build` without an API, reads fail soft", async () => {
    vi.stubEnv("NEXT_PHASE", "phase-production-build");
    fetchMock.mockRejectedValue(new TypeError("fetch failed"));
    await expect(getPage("/", "en")).resolves.toBeNull();
    await expect(getPagePaths()).resolves.toEqual([]);
    await expect(getSiteChrome("en")).resolves.toBeNull();
  });

  it("maps route segments to canonical paths", () => {
    expect(pathFromSegments(undefined)).toBe("/");
    expect(pathFromSegments([])).toBe("/");
    expect(pathFromSegments(["legal", "privacy"])).toBe("/legal/privacy");
  });
});

describe("POST /cms-revalidate", () => {
  const call = (secret?: string) =>
    POST(
      new Request("http://web:3000/cms-revalidate", {
        method: "POST",
        headers: secret ? { "X-Revalidate-Secret": secret } : {},
      }),
    );

  it("expires the cms tag immediately with the right secret", async () => {
    vi.stubEnv("CMS_REVALIDATE_SECRET", "s".repeat(40));
    const response = await call("s".repeat(40));
    expect(response.status).toBe(200);
    expect(revalidateTag).toHaveBeenCalledWith("cms", { expire: 0 });
    expect(revalidatePath).toHaveBeenCalledWith("/", "layout");
  });

  it.each([undefined, "wrong", "s".repeat(39)])("refuses secret %s", async (secret) => {
    vi.stubEnv("CMS_REVALIDATE_SECRET", "s".repeat(40));
    expect((await call(secret)).status).toBe(401);
    expect(revalidateTag).not.toHaveBeenCalled();
  });

  it("refuses everything when the web has no secret configured", async () => {
    vi.stubEnv("CMS_REVALIDATE_SECRET", "");
    expect((await call("")).status).toBe(401);
  });
});
