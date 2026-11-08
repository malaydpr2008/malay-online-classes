// Slice 008: what WhatsApp, Facebook and search engines read (US1, US3, US5; contracts/sharing-api.md).
// Plain HTTP requests with crawler user agents, so it runs once (desktop-chromium project).
import { expect, test, type APIRequestContext } from "@playwright/test";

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
