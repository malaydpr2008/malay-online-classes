// Slice 007: block 8 Q&A highlights, the /answers URL helpers, and route-local client code.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import type { PageBlock } from "@/lib/cms";
import { answersHref, questionParams } from "@/lib/qa";
import en from "../../messages/en.json";

vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children, ...rest }: { href: string; children: ReactNode; [key: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { BlockStream } = await import("@/blocks/BlockStream");
const { gallerySamples } = await import("@/blocks/fixtures");
const samples = gallerySamples("en");

function renderBlocks(blocks: PageBlock[]) {
  return render(
    <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Kolkata">
      <BlockStream blocks={blocks} locale="en" />
    </NextIntlClientProvider>,
  );
}

describe("block 8 Q&A highlights", () => {
  const block = samples.qa_highlights.find((s) => s.label === "4 answers")!.block;

  it("lists answer cards with their length and links to all answers", () => {
    renderBlocks([block]);
    expect(screen.getAllByTestId("question-card")).toHaveLength(4);
    expect(screen.getByRole("link", { name: "All answers" })).toHaveAttribute("href", "/answers");
    expect(screen.getByText("Video length 3:05")).toBeInTheDocument();
    expect(screen.getByTestId("card-like-count")).toHaveTextContent("31");
  });

  it("renders nothing without answers", () => {
    const empty = { ...block, value: { ...block.value, cards: [] } } as PageBlock;
    const { container } = renderBlocks([empty]);
    expect(container.querySelector("ul")).toBeNull();
    expect(container.textContent).not.toContain("All answers");
  });
});

describe("answers URLs", () => {
  it("keeps known keys only, first value each", () => {
    expect(questionParams({ subject: ["maths", "science"], q: "frac", junk: "x", tag: "" })).toEqual({
      subject: "maths",
      q: "frac",
    });
  });

  it("changes, removes and resets values", () => {
    const current = { subject: "maths", sort: "liked", page: "3" };
    expect(answersHref(current, { tag: "ncert", page: undefined })).toBe("/answers?subject=maths&tag=ncert&sort=liked");
    expect(answersHref(current, { subject: undefined, sort: undefined, page: undefined })).toBe("/answers");
  });
});

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : /\.tsx?$/.test(name) ? [path] : [];
  });
}

describe("Q&A client code stays on its own routes (research R14)", () => {
  it("only /answers/ask and /me/questions import the form and the list", () => {
    const importers = files("src")
      .filter((path) => /from "@\/components\/qa\/client\//.test(readFileSync(path, "utf8")))
      .map((path) => path.replaceAll("\\", "/"))
      .sort();
    expect(importers).toEqual([
      "src/app/[locale]/(site)/answers/ask/page.tsx",
      "src/app/[locale]/(site)/me/questions/page.tsx",
    ]);
  });
});
