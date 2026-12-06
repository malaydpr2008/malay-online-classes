// The shell script's personal work (005 research R2, R6, R9, R10).
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ENHANCE_SCRIPT } from "../../src/components/shell/enhance-script";

const run = () => new Function(ENHANCE_SCRIPT)();
const settle = () => new Promise((done) => setTimeout(done, 30));
const USER = { full_name: "A", email: "a@example.com" };

type Handler = (url: string, init?: RequestInit) => unknown;

function mockFetch(user: unknown, routes: Handler = () => []) {
  const calls: { url: string; init?: RequestInit }[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      calls.push({ url, init });
      const body = url.includes("/me/session/") ? { user } : routes(url, init);
      if (body instanceof Response) return body;
      return new Response(JSON.stringify(body), { status: 200 });
    }),
  );
  return calls;
}

const ROW = `<div class="continue-frame"><section hidden data-enhance="continue-learning"
  data-next-label="Next: {lesson}" data-progress-label="{percent}% complete">
  <ul hidden data-continue-prototype><li><a data-slot="link"><img data-slot="cover"><span data-slot="title"></span>
  <span data-slot="next"></span><span data-slot="percent"></span><span data-slot="bar"></span></a></li></ul>
  <ul data-continue-list></ul></section></div>`;

beforeEach(() => {
  localStorage.clear();
  document.head.innerHTML = "";
  document.body.innerHTML = "";
  document.documentElement.lang = "en";
  document.cookie = "csrftoken=abc";
  // earlier runs of the script in this file must not react to this test's page
  vi.stubGlobal(
    "MutationObserver",
    class {
      observe() {}
      disconnect() {}
    },
  );
});
afterEach(async () => {
  // let this run's last frame pass, so it can't touch the next test's page
  await settle();
  await new Promise((done) => requestAnimationFrame(done));
  vi.unstubAllGlobals();
});

describe("session", () => {
  it("asks once per page load and exposes it", async () => {
    const calls = mockFetch(USER);
    run();
    const user = await (window as unknown as { mocSession: Promise<unknown> }).mocSession;
    expect(user).toEqual(USER);
    expect(calls.filter((call) => call.url.includes("/me/session/"))).toHaveLength(1);
  });

  it("waits for the page to load, so it can't queue the LCP image (005 CI)", async () => {
    const state = vi.spyOn(document, "readyState", "get").mockReturnValue("loading");
    const calls = mockFetch(null);
    run();
    await settle();
    expect(calls).toEqual([]);
    state.mockReturnValue("complete");
    window.dispatchEvent(new Event("load"));
    await settle();
    expect(calls.map((call) => call.url)).toEqual(["/api/v1/me/session/"]);
    state.mockRestore();
  });

  it("a Visitor costs nothing further, even with local progress and cards on the page", async () => {
    localStorage.setItem("moc-progress", JSON.stringify({ v: 1, lessons: { a: { percent: 1 } } }));
    document.body.innerHTML = `${ROW}<article data-course-key="k"><div></div></article>`;
    const calls = mockFetch(null);
    run();
    await settle();
    expect(calls.map((call) => call.url)).toEqual(["/api/v1/me/session/"]);
    expect(localStorage.getItem("moc-progress")).not.toBeNull();
    expect(document.querySelector("[data-enhance='continue-learning']")?.hasAttribute("hidden")).toBe(true);
  });
});

describe("merge after sign-in (FR-016)", () => {
  const stored = {
    v: 1,
    lessons: { abc: { course: "c", position: 5, percent: 9, completed_at: null, touched_at: "t" } },
  };

  it("posts the entries with the CSRF token and clears the device", async () => {
    localStorage.setItem("moc-progress", JSON.stringify(stored));
    const calls = mockFetch(USER, () => ({ merged: 1, skipped: 0 }));
    run();
    await (window as unknown as { mocSession: Promise<unknown> }).mocSession;
    const merge = calls.find((call) => call.url.endsWith("/progress/merge/"));
    expect(merge?.init?.method).toBe("POST");
    expect((merge?.init?.headers as Record<string, string>)["X-CSRFToken"]).toBe("abc");
    expect(JSON.parse(String(merge?.init?.body)).entries[0]).toMatchObject({ lesson_key: "abc", percent: 9 });
    expect(localStorage.getItem("moc-progress")).toBeNull();
  });

  it("keeps the data when the merge fails, for the next page", async () => {
    localStorage.setItem("moc-progress", JSON.stringify(stored));
    mockFetch(USER, () => new Response("", { status: 500 }));
    run();
    await (window as unknown as { mocSession: Promise<unknown> }).mocSession;
    expect(localStorage.getItem("moc-progress")).not.toBeNull();
  });

  it("drops data the server can never accept", async () => {
    localStorage.setItem("moc-progress", JSON.stringify(stored));
    mockFetch(USER, () => new Response("", { status: 400 }));
    run();
    await (window as unknown as { mocSession: Promise<unknown> }).mocSession;
    expect(localStorage.getItem("moc-progress")).toBeNull();
  });

  it("drops corrupt data without asking the server", async () => {
    localStorage.setItem("moc-progress", "{broken");
    const calls = mockFetch(USER);
    run();
    await (window as unknown as { mocSession: Promise<unknown> }).mocSession;
    expect(localStorage.getItem("moc-progress")).toBeNull();
    expect(calls.some((call) => call.url.includes("merge"))).toBe(false);
  });
});

describe("Continue learning (FR-022)", () => {
  const rows = [
    {
      course: { title: "Algebra", path: "/courses/algebra", cover: { src: "/a.jpg" } },
      progress: { percent: 40, resume: { title: "Brackets", path: "/courses/algebra/brackets" } },
    },
  ];

  it("fills and shows the row for a Learner, and remembers there is one", async () => {
    document.body.innerHTML = ROW;
    mockFetch(USER, (url) => (url.includes("/learning/continue/") ? rows : []));
    run();
    await settle();
    const box = document.querySelector<HTMLElement>("[data-enhance='continue-learning']");
    expect(box?.hidden).toBe(false);
    const item = box?.querySelector("[data-continue-list] li");
    expect(item?.querySelector("[data-slot=title]")?.textContent).toBe("Algebra");
    expect(item?.querySelector("[data-slot=next]")?.textContent).toBe("Next: Brackets");
    expect(item?.querySelector("[data-slot=percent]")?.textContent).toBe("40% complete");
    expect(item?.querySelector("a")?.getAttribute("href")).toBe("/courses/algebra/brackets");
    expect(localStorage.getItem("moc-continue")).toBe("1");
  });

  it("uses the page's language in links and the request", async () => {
    document.documentElement.lang = "hi";
    document.body.innerHTML = ROW;
    const calls = mockFetch(USER, (url) => (url.includes("/learning/continue/") ? rows : []));
    run();
    await settle();
    expect(calls.some((call) => call.url.includes("locale=hi"))).toBe(true);
    expect(document.querySelector("[data-continue-list] a")?.getAttribute("href")).toBe("/hi/courses/algebra/brackets");
  });

  it("stays hidden with nothing to resume, and forgets the reserved space", async () => {
    localStorage.setItem("moc-continue", "1");
    document.body.innerHTML = ROW;
    mockFetch(USER);
    run();
    expect(document.head.querySelector("style")?.textContent).toContain("continue-learning");
    await settle();
    expect(document.querySelector<HTMLElement>("[data-enhance='continue-learning']")?.hidden).toBe(true);
    expect(localStorage.getItem("moc-continue")).toBeNull();
    expect(document.head.querySelector("style")).toBeNull();
  });

  it("uses text, never markup, from the API", async () => {
    document.body.innerHTML = ROW;
    const hostile = [{ ...rows[0], course: { ...rows[0]?.course, title: "<img src=x onerror=alert(1)>" } }];
    mockFetch(USER, (url) => (url.includes("/learning/continue/") ? hostile : []));
    run();
    await settle();
    expect(document.querySelector("[data-continue-list] [data-slot=title] img")).toBeNull();
  });
});

describe("rings (FR-023)", () => {
  it("adds one labelled ring to a card with progress, none to others", async () => {
    document.body.innerHTML = `
      <article data-course-key="a" data-progress-label="{percent}% complete"><div class="cover"></div></article>
      <article data-course-key="b" data-progress-label="{percent}% complete"><div class="cover"></div></article>`;
    mockFetch(USER, (url) => (url.includes("keys=") ? [{ course_key: "a", percent: 25 }] : []));
    run();
    await settle();
    await new Promise((done) => requestAnimationFrame(done));
    await settle();
    const rings = document.querySelectorAll(".progress-ring");
    expect(rings).toHaveLength(1);
    expect(rings[0]?.getAttribute("aria-label")).toBe("25% complete");
    expect(rings[0]?.getAttribute("role")).toBe("img");
    expect(document.querySelector("[data-course-key=a] .cover .progress-ring")).not.toBeNull();
  });
});

describe("API paths used by the shell script (constitution I, exception a)", () => {
  it("all exist in the OpenAPI schema", () => {
    const schema = readFileSync(resolve(__dirname, "../../../../packages/api-client/schema.yml"), "utf8");
    // `${id}` in the script is a `{name}` parameter in the schema (018b: /me/pages/{page_id}/edit-link/)
    const paths = [...ENHANCE_SCRIPT.matchAll(/\/api\/v1\/[\w/${}-]+\//g)].map((match) => match[0]);
    expect(paths.length).toBeGreaterThanOrEqual(5);
    for (const path of paths) {
      const pattern = path.replace(/[.*+?^()|[\]\\]/g, "\\$&").replace(/\$\{\w+\}/g, "\\{\\w+\\}");
      expect(schema).toMatch(new RegExp(`^  ${pattern}:`, "m"));
    }
  });
});
