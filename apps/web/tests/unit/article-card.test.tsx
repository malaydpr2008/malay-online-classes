// Slice 018: the one article card (contracts/web.md) and the article list's empty state.
import { render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import type { ArticleCard as Card } from "@/lib/blog";
import en from "../../messages/en.json";

vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children, ...rest }: { href: string; children: ReactNode; [key: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { ArticleCard } = await import("@/components/blog/ArticleCard");
const { ArticleList } = await import("@/components/blog/ArticleList");

const card: Card = {
  key: "7c1f0e9a-1111-4b44-8888-123456789abc",
  slug: "how-to-study-maths",
  path: "/blog/how-to-study-maths",
  title: "How to study maths every day",
  dek: "A short guide",
  cover: { src: "/media/c.jpg", sources: [], width: 1600, height: 900, alt: "A desk" },
  category: { slug: "maths", name: "Maths" },
  authors: [
    { slug: "asha-verma", name: "Asha Verma", photo: null },
    { slug: "ravi-kumar", name: "Ravi Kumar", photo: null },
  ],
  published_at: "2026-12-04T20:00:00Z", // 5 December in India
  reading_minutes: 4,
  shown_language: "en",
  fallback: false,
  like_count: null,
};

function show(node: ReactNode) {
  return render(
    <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Kolkata">
      {node}
    </NextIntlClientProvider>,
  );
}

describe("ArticleCard", () => {
  it("shows the facts and links the title", () => {
    show(<ArticleCard article={card} />);
    expect(screen.getByRole("link", { name: card.title })).toHaveAttribute("href", card.path);
    expect(screen.getByText("Maths")).toBeInTheDocument();
    expect(screen.getByText("Asha Verma, Ravi Kumar")).toBeInTheDocument();
    expect(screen.getByText("4 min read")).toBeInTheDocument();
    expect(screen.getByText("Dec 5, 2026")).toHaveAttribute("dateTime", card.published_at);
    expect(screen.queryByTestId("card-like-count")).toBeNull();
  });

  it("marks an article shown in its other language", () => {
    show(<ArticleCard article={{ ...card, title: "पढ़ने की आदत", shown_language: "hi", fallback: true }} />);
    expect(screen.getByText("हिंदी")).toHaveAttribute("lang", "hi");
    expect(screen.getByRole("heading", { name: "पढ़ने की आदत" })).toHaveAttribute("lang", "hi");
  });

  it("shows a like count only when the API sends one", () => {
    show(<ArticleCard article={{ ...card, like_count: 31 }} />);
    expect(screen.getByTestId("card-like-count")).toHaveTextContent("31");
  });

  it("is marked as the one article card", () => {
    const { container } = show(<ArticleCard article={card} />);
    expect(container.querySelector('[data-ui="article-card"]')).not.toBeNull();
    expect(container.querySelector("img")).toHaveAttribute("alt", "");
  });
});

describe("ArticleList", () => {
  it("lists cards", () => {
    show(<ArticleList articles={[card, { ...card, key: "other", slug: "other" }]} />);
    expect(screen.getAllByTestId("article-card")).toHaveLength(2);
  });

  it("leads back to the blog when empty", () => {
    show(<ArticleList articles={[]} />);
    expect(screen.getByRole("heading", { name: "No articles here yet" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Back to the blog" })).toHaveAttribute("href", "/blog");
  });
});
