// Slice 018d US3 (FR-014, FR-015): /cms-preview draws every page type with its own view, in preview mode;
// an old token shows "expired", any other failure "unavailable".
import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

const getPreview = vi.fn();

vi.mock("@/lib/cms", () => ({ getPreview: (...args: unknown[]) => getPreview(...args) }));
vi.mock("next-intl/server", () => ({
  setRequestLocale: () => undefined,
  getTranslations: async () => (key: string) => key,
}));

// each view stands in as a marker that records its props (the real views are server components)
function marker(name: string) {
  function View(props: Record<string, unknown>) {
    return (
      <div data-view={name} data-preview={String(props.preview ?? "")} data-islands={String(Boolean(props.islands))} />
    );
  }
  return View;
}
vi.mock("@/components/cms/CmsPageView", () => ({ CmsPageView: marker("page") }));
vi.mock("@/components/courses/views/CatalogView", () => ({ CatalogView: marker("catalog") }));
vi.mock("@/components/courses/views/CourseView", () => ({ CourseView: marker("course") }));
vi.mock("@/components/courses/views/LessonView", () => ({ LessonView: marker("lesson") }));
vi.mock("@/components/courses/views/MasterclassView", () => ({ MasterclassView: marker("masterclass") }));
vi.mock("@/components/qa/views/AnswersView", () => ({ AnswersView: marker("answers") }));
vi.mock("@/components/qa/views/QuestionView", () => ({ QuestionView: marker("question") }));
vi.mock("@/components/blog/views/ArticleView", () => ({ ArticleView: marker("article") }));

const { default: PreviewPage } = await import("@/app/[locale]/(site)/cms-preview/page");

async function render(search: Record<string, string> = { content_type: "x.y", token: "t" }) {
  const element = await PreviewPage({
    params: Promise.resolve({ locale: "en" }),
    searchParams: Promise.resolve(search),
  });
  return renderToStaticMarkup(element);
}

const KINDS: [string, string, string][] = [
  ["page", "page", "page"],
  ["courses_index", "catalog", "catalog"],
  ["course", "course", "course"],
  ["masterclass", "masterclass", "masterclass"],
  ["lesson", "lesson", "lesson"],
  ["answers_index", "answers", "answers"],
  ["question", "question", "question"],
  ["article", "article", "article"],
];

describe("/cms-preview", () => {
  beforeEach(() => getPreview.mockReset());

  it.each(KINDS)("kind %s renders its view, with the banner and no islands", async (kind, key, view) => {
    getPreview.mockResolvedValue({ ok: true, payload: { kind, [key]: {} } });
    const html = await render();
    expect(html).toContain(`data-view="${view}"`);
    expect(html).toContain('data-testid="preview-banner"');
    expect(html).toContain('data-islands="false"');
  });

  it("video pages and CMS pages are drawn in preview mode", async () => {
    const kinds: [string, string][] = [
      ["lesson", "lesson"],
      ["question", "question"],
      ["masterclass", "masterclass"],
      ["page", "page"],
    ];
    for (const [kind, key] of kinds) {
      getPreview.mockResolvedValue({ ok: true, payload: { kind, [key]: {} } });
      expect(await render()).toContain('data-preview="true"');
    }
  });

  it("an expired token shows the expired message", async () => {
    getPreview.mockResolvedValue({ ok: false, reason: "expired" });
    const html = await render();
    expect(html).toContain('data-testid="preview-expired"');
    expect(html).toContain("expiredTitle");
    expect(html).not.toContain("preview-banner");
  });

  it("a missing token is treated as expired", async () => {
    expect(await render({})).toContain('data-testid="preview-expired"');
    expect(getPreview).not.toHaveBeenCalled();
  });

  it("any other failure shows the unavailable message", async () => {
    getPreview.mockResolvedValue({ ok: false, reason: "unavailable" });
    const html = await render();
    expect(html).toContain('data-testid="preview-unavailable"');
    expect(html).toContain("unavailableTitle");
    expect(html).not.toContain("preview-expired");
  });
});
