// Slice 018 block #37 Article list: cards with a "More articles" link; nothing without cards.
import { render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import type { PageBlock } from "@/lib/cms";
import type { ArticleCard } from "@/lib/blog";
import en from "../../messages/en.json";
import { OPTIONS } from "./cms-fixtures";

vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children, ...rest }: { href: string; children: ReactNode; [key: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { BlockStream } = await import("@/blocks/BlockStream");

const card = (i: number): ArticleCard => ({
  key: `00000000-0000-4000-8000-00000000030${i}`,
  slug: `article-${i}`,
  path: `/blog/article-${i}`,
  title: `Article ${i}`,
  dek: "A short guide",
  cover: null,
  category: { slug: "study-tips", name: "Study tips" },
  authors: [{ slug: "asha-verma", name: "Asha Verma", photo: null }],
  published_at: "2026-12-01T10:00:00Z",
  reading_minutes: 4,
  shown_language: "en",
  fallback: false,
  like_count: null,
});

function block(cards: ArticleCard[], layout: "grid" | "list" = "grid"): PageBlock {
  return {
    type: "article_list",
    id: "b-articles",
    value: {
      options: OPTIONS,
      heading: "From the blog",
      source: "latest",
      category: null,
      tag: null,
      articles: [],
      count: 3,
      layout,
      more_link: true,
      more_href: cards.length ? "/blog" : null,
      cards,
    },
  } as PageBlock;
}

function show(node: ReactNode) {
  return render(
    <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Kolkata">
      {node}
    </NextIntlClientProvider>,
  );
}

describe("Article list block", () => {
  it("shows the heading, one card per article and the more link", () => {
    show(<BlockStream blocks={[block([card(1), card(2), card(3)])]} locale="en" />);
    expect(screen.getByRole("heading", { name: "From the blog" })).toBeInTheDocument();
    expect(screen.getAllByTestId("article-card")).toHaveLength(3);
    expect(screen.getByRole("link", { name: "More articles" })).toHaveAttribute("href", "/blog");
  });

  it("renders the list layout", () => {
    show(<BlockStream blocks={[block([card(1)], "list")]} locale="en" />);
    expect(screen.getByRole("link", { name: "Article 1" })).toHaveAttribute("href", "/blog/article-1");
  });

  it("renders nothing without cards (a draft blog)", () => {
    const { container } = show(<BlockStream blocks={[block([])]} locale="en" />);
    expect(container.textContent).toBe("");
    expect(screen.queryByRole("heading")).toBeNull();
  });
});
