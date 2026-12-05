// Slice 018: numbered blog pages (contracts/web.md): first, last, current ±2, gaps; page 1 is the base path.
import { render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { listPath, pageNumber } from "@/lib/blog";
import en from "../../messages/en.json";

vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children, ...rest }: { href: string; children: ReactNode; [key: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { Pager, pageItems } = await import("@/components/blog/Pager");

function show(page: number, pages: number) {
  return render(
    <NextIntlClientProvider locale="en" messages={en}>
      <Pager base="/blog" page={page} pages={pages} />
    </NextIntlClientProvider>,
  );
}

describe("pageItems", () => {
  it("keeps first, last and the current page ±2", () => {
    expect(pageItems(1, 1)).toEqual([1]);
    expect(pageItems(1, 5)).toEqual([1, 2, 3, 4, 5]);
    expect(pageItems(10, 400)).toEqual([1, null, 8, 9, 10, 11, 12, null, 400]);
    expect(pageItems(400, 400)).toEqual([1, null, 398, 399, 400]);
    expect(pageItems(4, 400)).toEqual([1, 2, 3, 4, 5, 6, null, 400]);
  });
});

describe("Pager", () => {
  it("renders nothing for one page", () => {
    const { container } = show(1, 1);
    expect(container).toBeEmptyDOMElement();
  });

  it("links pages, marks the current one and sends page 1 to the base path", () => {
    show(3, 10);
    expect(screen.getByRole("navigation", { name: "Pages" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Page 3" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "Page 1" })).toHaveAttribute("href", "/blog");
    expect(screen.getByRole("link", { name: "Page 10" })).toHaveAttribute("href", "/blog/page/10");
    expect(screen.getByRole("link", { name: /Previous/ })).toHaveAttribute("href", "/blog/page/2");
    expect(screen.getByRole("link", { name: /Next/ })).toHaveAttribute("href", "/blog/page/4");
  });

  it("has no previous link on the first page and no next link on the last", () => {
    show(1, 3);
    expect(screen.queryByRole("link", { name: /Previous/ })).toBeNull();
    show(3, 3);
    expect(screen.getAllByRole("link", { name: /Next/ })).toHaveLength(1);
  });
});

describe("blog paths", () => {
  it("builds list paths and accepts only page numbers", () => {
    expect(listPath("/blog", 1)).toBe("/blog");
    expect(listPath("/blog/category/maths", 2)).toBe("/blog/category/maths/page/2");
    expect(pageNumber("2")).toBe(2);
    for (const bad of ["0", "01", "-1", "2.5", "abc", "1e3", "9999999"]) expect(pageNumber(bad)).toBeNull();
  });
});
