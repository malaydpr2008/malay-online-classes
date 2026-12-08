// Slice 008: page head metadata and hreflang rules (FR-001, FR-006, FR-020, research R10).
import { describe, expect, it, vi } from "vitest";
import en from "../../messages/en.json";
import hi from "../../messages/hi.json";

vi.mock("next-intl/server", () => ({
  getTranslations: async ({ locale, namespace }: { locale: "en" | "hi"; namespace: string }) => {
    const messages = (locale === "hi" ? hi : en) as unknown as Record<string, Record<string, string>>;
    return (key: string) => messages[namespace]?.[key];
  },
}));

const { localeAlternates, pageMetadata } = await import("@/lib/seo");

const image = { src: "/og/course/k/en-abc.jpg", width: 1200, height: 630, alt: "Algebra" };

describe("localeAlternates", () => {
  it("lists both languages when both exist", () => {
    expect(localeAlternates("/courses/a", "hi", [{ locale: "en" }, { locale: "hi" }])).toEqual({
      canonical: "/hi/courses/a",
      languages: { en: "/courses/a", hi: "/hi/courses/a", "x-default": "/courses/a" },
    });
  });

  it("has no alternates for an English-only page", () => {
    expect(localeAlternates("/courses/a", "en", [{ locale: "en" }])).toEqual({ canonical: "/courses/a" });
  });

  it("points a Hindi fallback page at the English URL", () => {
    expect(localeAlternates("/courses/a", "hi", [{ locale: "en" }], true)).toEqual({ canonical: "/courses/a" });
  });

  // slice 018d: one-language content is served both ways; canonical = the version that exists
  it("points an English reader of a Hindi-only page at the Hindi URL", () => {
    expect(localeAlternates("/courses/hindi-sample-course", "en", [{ locale: "hi" }], true, "hi")).toEqual({
      canonical: "/hi/courses/hindi-sample-course",
    });
  });

  it("keeps a Hindi-only page canonical to itself for Hindi readers, without alternates", () => {
    expect(localeAlternates("/hindi-sample", "hi", [{ locale: "hi" }])).toEqual({ canonical: "/hi/hindi-sample" });
  });

  it("points a Hindi reader of an English-only page at the English URL", () => {
    expect(localeAlternates("/english-sample", "hi", [{ locale: "en" }], true, "en")).toEqual({
      canonical: "/english-sample",
    });
  });

  it("treats listing routes as bilingual and keeps the home path clean", () => {
    expect(localeAlternates("/", "en")).toEqual({
      canonical: "/",
      languages: { en: "/", hi: "/hi", "x-default": "/" },
    });
  });
});

describe("pageMetadata", () => {
  it("sets every Open Graph and Twitter field", async () => {
    const meta = await pageMetadata({
      locale: "en",
      path: "/courses/a",
      title: "Algebra",
      description: "Learn algebra",
      image,
      translations: ["en", "hi"],
    });
    expect(meta.description).toBe("Learn algebra");
    expect(meta.openGraph).toMatchObject({
      title: "Algebra",
      description: "Learn algebra",
      url: "/courses/a",
      siteName: en.common.siteName,
      type: "website",
      locale: "en_IN",
      alternateLocale: ["hi_IN"],
      images: [{ url: image.src, width: 1200, height: 630, alt: "Algebra" }],
    });
    expect(meta.twitter).toMatchObject({ card: "summary_large_image", images: [image.src] });
    expect(meta.robots).toBeUndefined();
  });

  it("falls back to the site description and marks fallbacks noindex", async () => {
    const meta = await pageMetadata({
      locale: "hi",
      path: "/courses/a",
      title: "A",
      fallback: true,
      type: "video.other",
    });
    expect(meta.description).toBe(hi.seo.siteDescription);
    expect(meta.robots).toEqual({ index: false, follow: true });
    expect(meta.alternates).toEqual({ canonical: "/courses/a" });
    expect(meta.openGraph).toMatchObject({ url: "/courses/a", type: "video.other", locale: "hi_IN" });
  });

  it("keeps the home title absolute", async () => {
    const meta = await pageMetadata({ locale: "en", path: "/", title: "Learn free", absoluteTitle: true });
    expect(meta.title).toEqual({ absolute: "Learn free" });
  });
});
