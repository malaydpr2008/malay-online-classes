// Block runtime + the blocks of the home page (spec US1, contracts/blocks.md).
import { render, screen, within } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import type { PageBlock } from "@/lib/cms";
import en from "../../messages/en.json";
import hi from "../../messages/hi.json";
import { HERO, IMAGE, OPTIONS, page } from "./cms-fixtures";

vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children, ...rest }: { href: string; children: ReactNode; [key: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { BlockStream } = await import("@/blocks/BlockStream");
const { BLOCKS } = await import("@/blocks/registry");
const { CmsPageView } = await import("@/components/cms/CmsPageView");

function renderWith(node: ReactNode, locale: "en" | "hi" = "en") {
  return render(
    <NextIntlClientProvider locale={locale} messages={locale === "en" ? en : hi} timeZone="Asia/Kolkata">
      {node}
    </NextIntlClientProvider>,
  );
}

const STATS: PageBlock = {
  type: "stats",
  id: "b-stats",
  value: {
    heading: "",
    items: [
      { value: 100, prefix: "", suffix: "%", label: "free" },
      { value: 2, prefix: "", suffix: "", label: "languages" },
    ],
    options: { ...OPTIONS, theme: "muted" },
  },
};
const GRID: PageBlock = {
  type: "feature_grid",
  id: "b-grid",
  value: {
    card_style: "elevated",
    heading: "Why us",
    heading_level: "h2",
    columns: "3",
    style: "icon",
    items: [
      { icon: "languages", image: null, title: "Bilingual", body: "English and Hindi", link: null },
      {
        icon: "star",
        image: IMAGE,
        title: "Structured",
        body: "",
        link: { label: "See courses", href: "/courses", external: false },
      },
    ],
    options: OPTIONS,
  },
};
const FAQ: PageBlock = {
  type: "faq",
  id: "b-faq",
  value: {
    heading: "FAQ",
    items: [{ question: "Is it free?", answer: "<p>Yes &amp; <b>always</b>.</p>" }],
    faq_schema: true,
    options: { ...OPTIONS, width: "narrow" },
  },
};
const CTA: PageBlock = {
  type: "cta_banner",
  id: "b-cta",
  value: {
    variant: "gradient",
    title: "Prefer a classroom?",
    body: "Visit us.",
    buttons: [
      {
        link: { label: "Institute", href: "/institute", external: false },
        style: "solid",
        size: "lg",
        icon: "arrow-right",
      },
    ],
    image: null,
    options: OPTIONS,
  },
};

describe("block runtime", () => {
  it("has a component for every block type the API documents", () => {
    // docs/06-cms-blocks.md: v1 (1–5, 10–16, 20, 23, 29, 32, 33) + slice 003 (6, 7, 17–19, 21, 22, image)
    // + slice 007 (8) + slice 009 (24, 25, 9, 30, 35) + slice 017 (28, 36) + slice 018 (37) + slice 018a (38, 40)
    expect(Object.keys(BLOCKS)).toHaveLength(37);
  });

  it("renders blocks in order inside frames with their options", () => {
    const { container } = renderWith(<BlockStream blocks={[HERO, STATS, GRID, CTA, FAQ]} locale="en" />);
    const sections = [...container.querySelectorAll("section[data-block]")];
    expect(sections.map((s) => s.getAttribute("data-block"))).toEqual([
      "hero",
      "stats",
      "feature_grid",
      "cta_banner",
      "faq",
    ]);
    expect(sections[0]).toHaveClass("hero-mesh");
    expect(sections[1]).toHaveClass("bg-surface-2");
    expect(sections[4]!.firstElementChild).toHaveClass("max-w-3xl");
  });

  it("skips unknown block types instead of failing", () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    const unknown = { type: "from_the_future", id: "x", value: { options: OPTIONS } } as unknown as PageBlock;
    renderWith(<BlockStream blocks={[unknown, HERO]} locale="en" />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(HERO.value.title);
    expect(warn).toHaveBeenCalledWith(expect.stringContaining("from_the_future"));
    warn.mockRestore();
  });

  it("applies anchor ids and device visibility", () => {
    const block = {
      ...HERO,
      value: { ...HERO.value, options: { ...OPTIONS, anchor_id: "top", visible_on: "mobile" } },
    };
    const { container } = renderWith(<BlockStream blocks={[block as PageBlock]} locale="en" />);
    const section = container.querySelector("section")!;
    expect(section).toHaveAttribute("id", "top");
    expect(section).toHaveClass("md:hidden");
  });

  it.each([
    ["brand", "block-brand"],
    ["dark", "block-dark"],
    ["gradient", "block-gradient"],
    ["accent", "bg-accent-soft"],
  ] as const)("theme %s scopes its palette", (theme, cls) => {
    const block = { ...HERO, value: { ...HERO.value, options: { ...OPTIONS, theme } } } as PageBlock;
    const { container } = renderWith(<BlockStream blocks={[block]} locale="en" />);
    expect(container.querySelector("section")).toHaveClass(cls);
  });
});

describe("home blocks", () => {
  it("hero: the first one is the page h1 with its buttons; later ones are h2", () => {
    renderWith(<BlockStream blocks={[HERO, { ...HERO, id: "second" }]} locale="en" />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Learn anything, free.");
    expect(screen.getAllByRole("heading", { level: 2 })).toHaveLength(1);
    expect(screen.getAllByRole("link", { name: /Browse free courses/ })[0]).toHaveAttribute("href", "/courses");
  });

  it("hero split-image shows a picture with modern sources and dimensions", () => {
    const split = { ...HERO, value: { ...HERO.value, variant: "split-image", image: IMAGE } } as PageBlock;
    const { container } = renderWith(<BlockStream blocks={[split]} locale="en" />);
    const img = screen.getByRole("img", { name: IMAGE.alt });
    expect(img).toHaveAttribute("width", "800");
    expect(img).toHaveAttribute("fetchpriority", "high");
    expect([...container.querySelectorAll("source")].map((s) => s.getAttribute("type"))).toEqual([
      "image/avif",
      "image/webp",
    ]);
  });

  it("stats: animated digits are hidden from assistive tech, the value is read as text", () => {
    renderWith(<BlockStream blocks={[STATS]} locale="en" />);
    const terms = screen.getAllByRole("term");
    expect(terms.map((t) => t.textContent)).toEqual(["free", "languages"]);
    expect(screen.getByText("100%")).toHaveClass("sr-only");
  });

  it("feature grid: icons, image cards and item links", () => {
    renderWith(<BlockStream blocks={[GRID]} locale="en" />);
    expect(screen.getByRole("heading", { level: 2, name: "Why us" })).toBeInTheDocument();
    expect(screen.getAllByRole("heading", { level: 3 }).map((h) => h.textContent)).toEqual(["Bilingual", "Structured"]);
    expect(screen.getByRole("link", { name: "See courses" })).toHaveAttribute("href", "/courses");
  });

  it("FAQ: native disclosure widgets and FAQPage structured data with plain-text answers", () => {
    const { container } = renderWith(<BlockStream blocks={[FAQ]} locale="en" />);
    expect(container.querySelector("details summary")).toHaveTextContent("Is it free?");
    const data = JSON.parse(container.querySelector('script[type="application/ld+json"]')!.textContent!);
    expect(data["@type"]).toBe("FAQPage");
    expect(data.mainEntity[0].acceptedAnswer.text).toBe("Yes & always.");
  });

  it("CTA banner: gradient card with its button", () => {
    renderWith(<BlockStream blocks={[CTA]} locale="en" />);
    expect(screen.getByRole("heading", { level: 2, name: "Prefer a classroom?" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Institute/ })).toHaveAttribute("href", "/institute");
  });
});

describe("CMS page view", () => {
  it("adds the title as h1 when the page doesn't open with a hero", () => {
    renderWith(<CmsPageView page={page([GRID])} locale="en" />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("About us");
  });

  it("legal pages show the version and date", () => {
    const legal = page([], { page_type: "legal", legal: { version: "0.2", last_updated: "2026-11-02" } });
    renderWith(<CmsPageView page={legal} locale="en" />);
    expect(screen.getByText(/^Version 0\.2 · Last updated .*2026$/)).toBeInTheDocument();
  });

  it("a missing Hindi translation shows the Hindi notice and marks the content as English", () => {
    const fallback = page([HERO], { locale: "hi", content_locale: "en", fallback: true });
    const { container } = renderWith(<CmsPageView page={fallback} locale="hi" />, "hi");
    expect(screen.getByRole("note")).toHaveTextContent(hi.cms.fallbackNotice);
    const content = container.querySelector('[data-page-type="standard"]')!;
    expect(content).toHaveAttribute("lang", "en");
    expect(within(content as HTMLElement).getByRole("heading", { level: 1 })).toBeInTheDocument();
  });
});
