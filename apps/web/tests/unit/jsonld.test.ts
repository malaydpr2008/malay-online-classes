// Slice 008 US3: structured data builders (FR-022–FR-026, research R11).
import { describe, expect, it, vi } from "vitest";

vi.stubEnv("NEXT_PUBLIC_SITE_URL", "https://example.org");
const ld = await import("@/lib/jsonld");

const playable = {
  provider: "self" as const,
  title: "Shapes",
  duration_seconds: 754,
  aspect_ratio: 1.7778,
  has_audio: true,
  poster: { src: "/media/images/poster.jpg", width: 1280, height: 720, alt: "", sources: [] },
  hls_url: "/media/videos/t/master.m3u8",
  thumbnails_url: null,
  youtube_id: null,
  embed_url: "/embed/video/abc",
  captions: [],
  markers: [
    { time: 0, label: "Intro" },
    { time: 300, label: "Triangles" },
  ],
  transcript: null,
};

describe("JSON-LD", () => {
  it("escapes < so text can't close the script tag", () => {
    expect(ld.serialize({ name: "</script><b>" })).toBe('{"name":"\\u003c/script>\\u003cb>"}');
  });

  it("writes ISO 8601 durations", () => {
    expect([ld.isoDuration(754), ld.isoDuration(3723), ld.isoDuration(0), ld.isoDuration(3600)]).toEqual([
      "PT12M34S",
      "PT1H2M3S",
      "PT0S",
      "PT1H",
    ]);
  });

  it("describes the organisation from the site settings", () => {
    const org = ld.organization({
      contact_email: "hi@example.org",
      phone: "",
      whatsapp: "",
      social: { facebook: "https://facebook.com/moc", youtube: "", instagram: "" },
    });
    expect(org).toMatchObject({
      "@type": "EducationalOrganization",
      name: "Malay Online Classes",
      url: "https://example.org/",
      logo: "https://example.org/logo.png",
      sameAs: ["https://facebook.com/moc"],
      contactPoint: { "@type": "ContactPoint", email: "hi@example.org" },
    });
    expect(ld.organization(null)).not.toHaveProperty("sameAs");
  });

  it("builds breadcrumbs with absolute URLs in the page language", () => {
    const crumbs = ld.breadcrumbs(
      [
        { name: "पाठ्यक्रम", path: "/courses" },
        { name: "बीजगणित", path: "/courses/a" },
      ],
      "hi",
    );
    expect(crumbs).toEqual({
      "@context": "https://schema.org",
      "@type": "BreadcrumbList",
      itemListElement: [
        { "@type": "ListItem", position: 1, name: "पाठ्यक्रम", item: "https://example.org/hi/courses" },
        { "@type": "ListItem", position: 2, name: "बीजगणित", item: "https://example.org/hi/courses/a" },
      ],
    });
  });

  it("builds a free online Course", () => {
    const course = ld.course(
      { title: "A", short_description: "d", path: "/courses/a", content_language: "bilingual", total_minutes: 90 },
      "en",
    );
    expect(course).toMatchObject({
      "@type": "Course",
      url: "https://example.org/courses/a",
      inLanguage: ["en", "hi"],
      provider: { "@type": "Organization", name: "Malay Online Classes" },
      offers: { price: 0, priceCurrency: "INR", category: "Free" },
      hasCourseInstance: { courseMode: "online", courseWorkload: "PT90M" },
    });
  });

  it("builds a VideoObject with thumbnail, date, duration, embed URL and key moments", () => {
    const video = ld.video(
      playable,
      { name: "Shapes", description: "", uploadDate: "2026-11-01T10:00:00Z", path: "/courses/s/shapes" },
      "en",
    );
    expect(video).toMatchObject({
      "@type": "VideoObject",
      name: "Shapes",
      description: "Shapes",
      thumbnailUrl: ["https://example.org/media/images/poster.jpg"],
      uploadDate: "2026-11-01T10:00:00Z",
      duration: "PT12M34S",
      embedUrl: "https://example.org/embed/video/abc",
      hasPart: [
        {
          "@type": "Clip",
          name: "Intro",
          startOffset: 0,
          endOffset: 300,
          url: "https://example.org/courses/s/shapes?t=0",
        },
        { "@type": "Clip", name: "Triangles", startOffset: 300, endOffset: 754 },
      ],
    });
  });

  it("uses YouTube's embed and thumbnail for YouTube videos", () => {
    const yt = { ...playable, provider: "youtube" as const, youtube_id: "XYZ", poster: null, markers: [] };
    const video = ld.video(yt, { name: "Y", description: "d", uploadDate: "2026-11-01", path: "/x" }, "en");
    expect(video).toMatchObject({
      embedUrl: "https://www.youtube.com/embed/XYZ",
      thumbnailUrl: ["https://i.ytimg.com/vi/XYZ/hqdefault.jpg"],
    });
    expect(video).not.toHaveProperty("hasPart");
  });

  it("publishes no VideoObject without its required fields", () => {
    const meta = { name: "V", description: "", path: "/x" };
    expect(ld.video(null, { ...meta, uploadDate: "2026-11-01" }, "en")).toBeNull();
    expect(ld.video(playable, { ...meta, uploadDate: null }, "en")).toBeNull();
    expect(ld.video({ ...playable, poster: null }, { ...meta, uploadDate: "2026-11-01" }, "en")).toBeNull();
  });

  it("builds an FAQPage only when there are questions", () => {
    expect(ld.faq([])).toBeNull();
    expect(ld.faq([{ question: "Q?", answer: "A." }])).toMatchObject({
      "@type": "FAQPage",
      mainEntity: [{ "@type": "Question", name: "Q?", acceptedAnswer: { "@type": "Answer", text: "A." } }],
    });
  });

  it("turns off FAQ blocks' own FAQPage when the page already has one", () => {
    const blocks = [
      { type: "faq", value: { faq_schema: true, items: [] } },
      { type: "rich_text", value: "<p>x</p>" },
    ];
    expect(ld.withoutFaqSchema(blocks)).toEqual([
      { type: "faq", value: { faq_schema: false, items: [] } },
      { type: "rich_text", value: "<p>x</p>" },
    ]);
    expect(blocks[0]!.value).toEqual({ faq_schema: true, items: [] }); // not mutated
  });

  it("keeps FAQPage output on the first FAQ block of a body only", () => {
    const blocks = [
      { type: "faq", value: { faq_schema: false, items: [] } },
      { type: "faq", value: { faq_schema: true, items: [] } },
      { type: "rich_text", value: "<p>x</p>" },
      { type: "faq", value: { faq_schema: true, items: [] } },
    ];
    expect(ld.firstFaqSchemaOnly(blocks).map((b) => (b.value as { faq_schema?: boolean }).faq_schema)).toEqual([
      false,
      true,
      undefined,
      false,
    ]);
    expect(blocks[3]!.value).toEqual({ faq_schema: true, items: [] }); // not mutated
  });
});

describe("educationalOrganization (slice 017 research R12)", () => {
  const institute = {
    name: "Shreeji Tutorials",
    address: "BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan",
    phone: "+91 94687 39118",
    whatsapp_href: "https://wa.me/919468739118?text=Hello",
    tel_href: "tel:+919468739118",
    directions_href: null,
    hours: { opens: "10:00", closes: "20:00", days: [] as number[] },
  };

  it("describes the institute as a local educational organisation run by the site's organisation", async () => {
    const { educationalOrganization } = await import("@/lib/jsonld");
    const data = educationalOrganization(
      institute,
      [
        { name: "Padmja Dixit", title: "English · Class 9 to 12 and college" },
        { name: "Malay Dixit", title: "" },
      ],
      "/institute",
      "hi",
    );
    expect(data["@type"]).toEqual(["EducationalOrganization", "LocalBusiness"]);
    expect(data.url).toBe("https://example.org/hi/institute");
    expect(data.address).toEqual({
      "@type": "PostalAddress",
      streetAddress: "BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan",
      addressCountry: "IN",
    });
    expect(data.telephone).toBe("+919468739118");
    expect(data.openingHoursSpecification).toEqual({
      "@type": "OpeningHoursSpecification",
      opens: "10:00",
      closes: "20:00",
    });
    expect(data.employee).toEqual([
      { "@type": "Person", name: "Padmja Dixit", jobTitle: "English · Class 9 to 12 and college" },
      { "@type": "Person", name: "Malay Dixit" },
    ]);
    expect(data.parentOrganization).toEqual({ "@id": "https://example.org/#organization" });
  });

  it("adds days when set and leaves out what the record lacks", async () => {
    const { educationalOrganization } = await import("@/lib/jsonld");
    const data = educationalOrganization(
      { ...institute, address: "", tel_href: null, hours: { opens: "10:00", closes: "20:00", days: [1, 6] } },
      [],
      "/institute",
      "en",
    );
    expect(data).not.toHaveProperty("address");
    expect(data).not.toHaveProperty("telephone");
    expect(data).not.toHaveProperty("employee");
    expect((data.openingHoursSpecification as { dayOfWeek: string[] }).dayOfWeek).toEqual(["Monday", "Saturday"]);
  });
});
