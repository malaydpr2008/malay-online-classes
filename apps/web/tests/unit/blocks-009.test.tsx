// Slice 009 US2: goal progress (#25), instructor spotlight (#9), logo strip (#30).
import { render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import type { PageBlock } from "@/lib/cms";
import en from "../../messages/en.json";
import hi from "../../messages/hi.json";

vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children, ...rest }: { href: string; children: ReactNode; [key: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { BlockStream } = await import("@/blocks/BlockStream");
const { gallerySamples } = await import("@/blocks/fixtures");

function pick(type: "goal_progress" | "instructor_spotlight" | "logo_strip", label: string, locale: "en" | "hi") {
  return gallerySamples(locale)[type].find((s) => s.label === label)!.block;
}

function renderBlock(block: PageBlock, locale: "en" | "hi" = "en") {
  return render(
    <NextIntlClientProvider locale={locale} messages={locale === "en" ? en : hi} timeZone="Asia/Kolkata">
      <BlockStream blocks={[block]} locale={locale} />
    </NextIntlClientProvider>,
  );
}

describe("goal progress", () => {
  it("writes the amounts in Indian format and labels the bar", () => {
    renderBlock(pick("goal_progress", "one goal", "en"));
    const bar = screen.getByRole("progressbar");
    expect(bar).toHaveAttribute("aria-valuenow", "25");
    expect(bar).toHaveAttribute("aria-valuetext", "₹12,500 of ₹50,000 (25%)");
    expect(screen.getByText("₹12,500 of ₹50,000")).toBeInTheDocument();
    expect(screen.queryByText("Goal reached — thank you!")).toBeNull();
  });

  it("caps the bar at 100% and says the goal is reached", () => {
    renderBlock(pick("goal_progress", "two goals, one reached", "en"));
    const reached = screen.getAllByRole("progressbar")[1]!;
    expect(reached).toHaveAttribute("aria-valuenow", "100");
    expect(reached).toHaveAttribute("aria-valuetext", "₹24,000 of ₹20,000 (120%)");
    expect(screen.getByText("Goal reached — thank you!")).toBeInTheDocument();
  });

  it("speaks Hindi on Hindi pages", () => {
    renderBlock(pick("goal_progress", "one goal", "hi"), "hi");
    expect(screen.getByText("₹50,000 में से ₹12,500")).toBeInTheDocument();
  });
});

describe("instructor spotlight", () => {
  it("single shows one large card; grid shows every teacher", () => {
    const { unmount } = renderBlock(pick("instructor_spotlight", "single", "en"));
    expect(screen.getAllByRole("heading", { level: 3 })).toHaveLength(1);
    unmount();
    renderBlock(pick("instructor_spotlight", "grid", "en"));
    expect(screen.getAllByRole("listitem")).toHaveLength(3);
    expect(screen.getByText("Sample learner 3")).toBeInTheDocument();
  });

  it("renders nothing without instructors", () => {
    const block = pick("instructor_spotlight", "grid", "en");
    const empty = { ...block, value: { ...block.value, instructors: [] } } as PageBlock;
    const { container } = renderBlock(empty);
    expect(container.querySelector("h3")).toBeNull();
  });
});

describe("supporters wall", () => {
  it("shows names, messages and a localized month, never an amount", () => {
    const block = gallerySamples("en").supporters_wall[0]!.block;
    const { container } = renderBlock(block);
    expect(screen.getAllByRole("listitem")).toHaveLength(3);
    expect(screen.getByText("Sample learner 1")).toBeInTheDocument();
    expect(screen.getByText("September 2026")).toBeInTheDocument();
    expect(container.textContent).not.toContain("₹");
  });

  it("uses Hindi month names on Hindi pages and renders nothing when empty", () => {
    const { unmount } = renderBlock(gallerySamples("hi").supporters_wall[0]!.block, "hi");
    expect(screen.getByText(/सितंबर 2026/)).toBeInTheDocument();
    unmount();
    const block = gallerySamples("en").supporters_wall[0]!.block;
    const empty = { ...block, value: { ...block.value, entries: [] } } as PageBlock;
    const { container } = renderBlock(empty);
    expect(container.querySelector("[data-testid=supporters-wall]")).toBeNull();
  });
});

describe("logo strip", () => {
  it("keeps alt text and marks new-tab links", () => {
    renderBlock(pick("logo_strip", "logos, one linked", "en"));
    const images = screen.getAllByRole("img");
    expect(images).toHaveLength(3);
    for (const img of images) expect(img.getAttribute("alt")).not.toBe("");
    const link = screen.getByRole("link");
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
    expect(link).toHaveTextContent("(opens in a new tab)");
    expect(images[0]).toHaveClass("logo-mono");
  });
});
