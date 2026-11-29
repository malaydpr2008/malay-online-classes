// Slice 008: what WhatsApp, Facebook and search engines read (US1, US3, US5; contracts/sharing-api.md).
// Plain HTTP requests with crawler user agents, so it runs once (desktop-chromium project).
import { expect, test, type APIRequestContext } from "./helpers/test";

const BOTS = ["facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)", "WhatsApp/2.23.20.0"];

// One page of each public type (seeded by seed_cms, seed_courses, seed_videos, seed_qa).
export const PAGES = [
  { name: "home", path: "/" },
  { name: "CMS page", path: "/legal/privacy" },
  { name: "catalog", path: "/courses" },
  { name: "course", path: "/courses/algebra-basics" },
  { name: "masterclass", path: "/masterclass/thinking-with-shapes", video: true },
  { name: "video lesson", path: "/courses/shapes-on-video/shapes-video", video: true },
  { name: "article lesson", path: "/courses/algebra-basics/what-is-a-variable" },
  { name: "learning path", path: "/paths/first-steps" },
  { name: "subject", path: "/subjects/mathematics" },
  { name: "answers list", path: "/answers" },
  { name: "Question", path: "/answers/demo-q01", video: true },
];

export const localized = (path: string, locale: "en" | "hi") =>
  locale === "hi" ? `/hi${path === "/" ? "" : path}` : path;

/** The <head> of a page as a crawler gets it, plus a reader for its meta tags. */
export async function head(request: APIRequestContext, path: string, userAgent = BOTS[0]!) {
  const response = await request.get(path, { headers: { "user-agent": userAgent } });
  expect(response.status(), path).toBe(200);
  const html = await response.text();
  const end = html.indexOf("</head>");
  expect(end, `${path} has a <head>`).toBeGreaterThan(0);
  const headHtml = html.slice(0, end);
  const attr = (tag: string, name: string) => tag.match(new RegExp(`${name}="([^"]*)"`))?.[1]?.replaceAll("&amp;", "&");
  const tags = [...headHtml.matchAll(/<(meta|link)\b[^>]*>/g)].map((m) => m[0]);
  const meta = (key: string) => {
    const tag = tags.find((t) => attr(t, "property") === key || attr(t, "name") === key);
    return tag ? attr(tag, "content") : undefined;
  };
  const links = (rel: string) => tags.filter((t) => t.startsWith("<link") && attr(t, "rel") === rel);
  const canonical = links("canonical").map((t) => attr(t, "href"))[0];
  const alternates = Object.fromEntries(links("alternate").map((t) => [attr(t, "hrefLang"), attr(t, "href")]));
  return { response, html, headHtml, meta, canonical, alternates };
}

test.beforeEach(({}, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-chromium", "HTTP-only checks run once");
});

for (const { name, path, video } of PAGES) {
  for (const locale of ["en", "hi"] as const) {
    test(`${name} (${locale}) has a complete preview for crawlers`, async ({ request, baseURL }) => {
      const url = localized(path, locale);
      for (const bot of BOTS) {
        const { meta, canonical } = await head(request, url, bot);
        expect(meta("og:title"), `${url} og:title`).toBeTruthy();
        expect(meta("og:description"), `${url} og:description`).toBeTruthy();
        expect(meta("description")).toBe(meta("og:description"));
        expect(meta("og:site_name")).toBeTruthy();
        expect(meta("og:locale")).toBe(locale === "hi" ? "hi_IN" : "en_IN");
        expect(meta("og:type")).toBe(video ? "video.other" : "website");
        expect(canonical, `${url} canonical`).toMatch(/^https?:\/\//);
        expect(meta("og:url")).toBe(canonical);
        expect(meta("twitter:card")).toBe("summary_large_image");
        const image = meta("og:image");
        expect(image, `${url} og:image is absolute`).toMatch(/^https?:\/\//);
        expect(meta("og:image:alt")).toBeTruthy();
        expect([meta("og:image:width"), meta("og:image:height")]).toEqual(["1200", "630"]);
        // the image itself: fetched through the same origin as the test (the site URL may differ in CI)
        const imageUrl = new URL(new URL(image!).pathname + new URL(image!).search, baseURL);
        const picture = await request.get(imageUrl.toString());
        expect(picture.status(), `${url} → ${imageUrl}`).toBe(200);
        expect(picture.headers()["content-type"]).toMatch(/^image\/(jpeg|png|webp)/);
      }
    });
  }
}

test("Hindi pages describe themselves in Hindi", async ({ request }) => {
  const { meta } = await head(request, "/hi/courses/algebra-basics");
  expect(meta("og:title")).toContain("बीजगणित");
});

// ── US3: search engines ────────────────────────────────────────────────────────────────────

const EXPECTED_TYPES: Record<string, string[]> = {
  home: ["EducationalOrganization", "WebSite"],
  "CMS page": ["BreadcrumbList"],
  course: ["Course", "BreadcrumbList"],
  masterclass: ["VideoObject", "BreadcrumbList"],
  "video lesson": ["VideoObject", "BreadcrumbList"],
  "article lesson": ["BreadcrumbList"],
  "learning path": ["BreadcrumbList"],
  subject: ["BreadcrumbList"],
  Question: ["VideoObject", "BreadcrumbList"],
};

function jsonLd(html: string): Record<string, unknown>[] {
  return [...html.matchAll(/<script type="application\/ld\+json">(.*?)<\/script>/gs)].flatMap((m) => {
    const data = JSON.parse(m[1]!) as Record<string, unknown> | Record<string, unknown>[];
    return Array.isArray(data) ? data : [data];
  });
}

for (const { name, path } of PAGES.filter((p) => p.name in EXPECTED_TYPES)) {
  for (const locale of ["en", "hi"] as const) {
    test(`${name} (${locale}) has valid structured data`, async ({ request }) => {
      const { html, canonical } = await head(request, localized(path, locale));
      const items = jsonLd(html);
      const types = items.map((item) => item["@type"]);
      for (const type of EXPECTED_TYPES[name]!) expect(types, `${name} ${locale}`).toContain(type);
      expect(types.filter((type) => type === "FAQPage").length).toBeLessThanOrEqual(1);
      for (const item of items) expect(item["@context"]).toBe("https://schema.org");
      const crumbs = items.find((item) => item["@type"] === "BreadcrumbList");
      if (crumbs) {
        const list = crumbs.itemListElement as { item: string }[];
        expect(list.at(-1)!.item).toBe(canonical);
      }
      const video = items.find((item) => item["@type"] === "VideoObject");
      if (video) {
        expect(video.thumbnailUrl).toBeTruthy();
        expect(video.uploadDate).toBeTruthy();
        expect(String(video.embedUrl)).toMatch(/^https?:\/\//);
        expect(video.inLanguage).toBe(locale);
      }
    });
  }
}

test("robots.txt names the sitemap and hides private areas", async ({ request }) => {
  const body = await (await request.get("/robots.txt")).text();
  // CI and production builds are indexable; only a dev server may skip (E2E_BASE_URL on :8080)
  test.skip(!body.includes("Sitemap:") && !process.env.CI, "indexing is off for this build (dev)");
  expect(body).toMatch(/Allow: \//);
  for (const path of ["/me/", "/hi/me/", "/auth/", "/api/", "/cms-admin/"]) expect(body).toContain(`Disallow: ${path}`);
  expect(body).not.toContain("Disallow: /embed");
  expect(body).toMatch(/Sitemap: https?:\/\/\S+\/sitemap\.xml/);
});

test("every sitemap URL is a public, indexable page that is canonical to itself", async ({ request, baseURL }) => {
  test.setTimeout(180_000);
  const local = (url: string) => new URL(new URL(url).pathname, baseURL).toString();
  const listed = async () => {
    const index = await (await request.get("/sitemap.xml")).text();
    const files = [...index.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]!);
    const urls = new Set<string>();
    for (const file of files) {
      const xml = await (await request.get(local(file))).text();
      for (const m of xml.matchAll(/<url><loc>([^<]+)<\/loc>/g)) urls.add(m[1]!.replaceAll("&amp;", "&"));
    }
    return { files, urls };
  };
  const { files, urls } = await listed();
  expect(files.map((f) => new URL(f).pathname)).toEqual(
    expect.arrayContaining(["/sitemaps/pages.xml", "/sitemaps/courses.xml", "/sitemaps/lessons.xml"]),
  );
  expect(urls.size).toBeGreaterThan(10);
  const isBad = async (url: string) => {
    const path = new URL(url).pathname;
    const response = await request.get(local(url), { headers: { "user-agent": BOTS[0]! } });
    test.skip(
      response.headers()["x-robots-tag"] !== undefined && !process.env.CI,
      "indexing is off for this build (dev)",
    );
    const html = await response.text();
    const canonical = html.match(/<link rel="canonical" href="([^"]+)"/)?.[1];
    const noindex = /<meta name="robots" content="[^"]*noindex/.test(html);
    return response.status() !== 200 || !canonical || new URL(canonical).pathname !== path || noindex;
  };
  const problems: string[] = [];
  for (const url of urls) if (await isBad(url)) problems.push(url);
  // other tests rename and unpublish content in parallel, and may change it back (courses-redirects
  // renames a lesson, then restores it): a URL that changed meanwhile must have left the sitemap, or
  // work again when checked once more. Anything still listed and still broken is a real error.
  if (problems.length) {
    const { urls: now } = await listed();
    const still: string[] = [];
    for (const url of problems) if (now.has(url) && (await isBad(url))) still.push(url);
    expect(still).toEqual([]);
  }
});

// ── US5: visits from shared links ──────────────────────────────────────────────────────────

test("UTM parameters serve the same page with a clean canonical", async ({ request }) => {
  const tagged = "/courses/algebra-basics?utm_source=whatsapp&utm_medium=share&utm_campaign=courses/algebra-basics";
  const plain = await head(request, "/courses/algebra-basics");
  const shared = await head(request, tagged);
  expect(shared.canonical).toBe(plain.canonical);
  expect(new URL(shared.canonical!).search).toBe("");
  expect(shared.meta("og:url")).toBe(plain.meta("og:url"));
  expect(shared.meta("robots") ?? "").not.toContain("noindex");
});

test("a filtered catalog link with UTM keeps its filters and stays out of the index", async ({ request }) => {
  const { meta, canonical, html } = await head(
    request,
    "/courses?subject=mathematics&utm_source=copy&utm_medium=share&utm_campaign=courses",
  );
  expect(meta("robots")).toContain("noindex");
  expect(new URL(canonical!).pathname).toBe("/courses");
  expect(html).toContain("Algebra basics");
  expect(html).not.toContain("Python for beginners");
});

test("a card is drawn once, then served as a static file", async ({ request }) => {
  const { meta } = await head(request, "/courses/python-for-beginners");
  const path = new URL(meta("og:image")!).pathname;
  expect((await request.get(path)).status()).toBe(200); // drawn by the API on first use (or already)
  const again = await request.get(path);
  expect(again.status()).toBe(200);
  // served from the media folder by the router (the production router removes the Server header, slice 014)
  expect(again.headers()["etag"]).toBeTruthy();
  expect(again.headers()["cache-control"]).toBe("public, max-age=31536000, immutable");
});
