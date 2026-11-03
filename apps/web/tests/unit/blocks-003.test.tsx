// Slice 003 blocks (contracts/blocks.md): code, math, table, tabs, downloads, figure, carousel, paths.
import { fireEvent, render, screen, within } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import type { PageBlock } from "@/lib/cms";
import { renderInlineMath, renderMath } from "@/lib/math";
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
const sample = (type: keyof typeof samples, label: string) => samples[type].find((s) => s.label === label)!.block;

function renderBlocks(blocks: PageBlock[]) {
  return render(
    <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Kolkata">
      <BlockStream blocks={blocks} locale="en" />
    </NextIntlClientProvider>,
  );
}

/** Inline <script>s don't run under React Testing Library; run them like the browser would. */
function runScripts(container: HTMLElement) {
  container.querySelectorAll("script:not([type])").forEach((script) => new Function(script.textContent ?? "")());
}

describe("code", () => {
  it("renders tokens, a labelled scroll region and the highlighted line", () => {
    const { container } = renderBlocks([sample("code", "python, highlighted line")]);
    const pre = screen.getByLabelText("hello.py code");
    expect(pre.tagName).toBe("PRE");
    expect(pre).toHaveAttribute("tabindex", "0");
    expect(container.querySelectorAll(".code-line")).toHaveLength(2);
    expect(container.querySelector(".code-line[data-highlight]")?.textContent).toContain("print");
    expect(container.querySelector(".tok-s")?.textContent).toBe('"Asha"');
  });

  it("the copy button stays hidden without JavaScript and copies with it", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });
    const { container } = renderBlocks([sample("code", "python, highlighted line")]);
    const button = container.querySelector<HTMLButtonElement>("[data-copy]")!;
    expect(button.hidden).toBe(true);
    runScripts(container);
    expect(button.hidden).toBe(false);
    fireEvent.click(button);
    expect(writeText).toHaveBeenCalledWith(expect.stringContaining('name = "Asha"'));
  });
});

describe("math", () => {
  it("typesets MathML on the server; invalid LaTeX shows its source", () => {
    expect(renderMath("x^2", true)).toContain("<math");
    expect(renderMath("\frac{1}{", true)).toBeNull();
    const { container } = renderBlocks([sample("math", "display"), sample("math", "invalid")]);
    expect(container.querySelector("math")).not.toBeNull();
    expect(screen.getByText("formula could not be displayed", { exact: false })).toBeInTheDocument();
  });

  it(String.raw`renders inline \( … \) formulas in rich text`, () => {
    const html = renderInlineMath(String.raw`<p>Area is \(\pi r^2\) and 2 &lt; 3.</p>`);
    expect(html).toContain("<math");
    expect(html).toContain("2 &lt; 3");
    expect(renderInlineMath("<p>no maths</p>")).toBe("<p>no maths</p>");
  });
});

describe("table", () => {
  it("uses column and row headers inside a labelled scroll region", () => {
    renderBlocks([sample("table", "striped, header row"), sample("table", "plain, header column")]);
    const [first, second] = screen.getAllByRole("region");
    expect(within(first!).getAllByRole("columnheader")).toHaveLength(3);
    expect(within(second!).getAllByRole("rowheader").length).toBeGreaterThan(0);
  });
});

describe("tabs", () => {
  it("shows every panel without JavaScript and ARIA tabs with it", () => {
    const { container } = renderBlocks([sample("tabs", "2 tabs")]);
    expect(container.querySelectorAll("[data-tab-panel]:not([data-inactive])")).toHaveLength(2);
    runScripts(container);
    const tabs = screen.getAllByRole("tab");
    expect(tabs).toHaveLength(2);
    expect(tabs[0]).toHaveAttribute("aria-selected", "true");
    fireEvent.keyDown(tabs[0]!, { key: "ArrowRight" });
    expect(tabs[1]).toHaveAttribute("aria-selected", "true");
    expect(container.querySelectorAll("[data-tab-panel][data-inactive]")).toHaveLength(1);
  });
});

describe("listings", () => {
  it("downloads show type and size", () => {
    renderBlocks([sample("downloads", "list")]);
    expect(screen.getByText("PDF · 240 KB")).toBeInTheDocument();
    expect(screen.getByText("DOCX · 2.4 MB")).toBeInTheDocument();
  });

  it("course carousel lists cards and links to the catalog; empty renders nothing", () => {
    const block = sample("course_carousel", "cards m");
    renderBlocks([block]);
    expect(screen.getAllByRole("article")).toHaveLength(4);
    expect(screen.getByRole("link", { name: "See all" })).toHaveAttribute("href", "/courses");
    const empty = { ...block, value: { ...block.value, cards: [] } } as PageBlock;
    const { container } = renderBlocks([empty]);
    expect(container.querySelector("ul")).toBeNull();
  });

  it("path showcase stepper numbers the courses", () => {
    renderBlocks([sample("path_showcase", "stepper")]);
    expect(screen.getByText("Step 1")).toBeInTheDocument();
    expect(screen.getByText("Step 2")).toBeInTheDocument();
  });
});
