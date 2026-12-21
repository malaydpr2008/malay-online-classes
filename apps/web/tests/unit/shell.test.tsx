import { render, screen, within } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import en from "../../messages/en.json";
import hi from "../../messages/hi.json";

let mockPathname = "/";

vi.mock("@/i18n/navigation", () => ({
  usePathname: () => mockPathname,
  Link: ({
    href,
    locale,
    children,
    ...rest
  }: {
    href: string;
    locale?: string;
    children: ReactNode;
    [key: string]: unknown;
  }) => {
    const prefix = locale && locale !== "en" ? `/${locale}` : "";
    const path = prefix && href === "/" ? "" : href;
    return (
      <a href={`${prefix}${path}` || "/"} {...rest}>
        {children}
      </a>
    );
  },
}));

const { SiteShell } = await import("@/components/shell/SiteShell");

function renderShell(locale: "en" | "hi" = "en", pathname = "/") {
  mockPathname = pathname;
  return render(
    <NextIntlClientProvider locale={locale} messages={locale === "en" ? en : hi} timeZone="Asia/Kolkata">
      <SiteShell>
        <p>Page content</p>
      </SiteShell>
    </NextIntlClientProvider>,
  );
}

const FOCUSABLE = 'a[href], button:not([disabled]), input, select, textarea, [tabindex]:not([tabindex="-1"])';

describe("SiteShell", () => {
  beforeEach(() => {
    mockPathname = "/";
  });

  it("renders the skip link as the first focusable element, targeting #main", () => {
    renderShell();
    const first = document.querySelector<HTMLElement>(FOCUSABLE);
    expect(first).toHaveTextContent(en.common.skipToContent);
    expect(first).toHaveAttribute("href", "#main");
    expect(document.getElementById("main")).toContainElement(screen.getByText("Page content"));
  });

  it("marks the current section with aria-current=page", () => {
    renderShell("en", "/courses");
    const nav = screen.getByRole("navigation", { name: en.nav.primaryLabel });
    // Courses and Answers sit in the Learn panel (026b), closed until the group button opens it
    const learn = within(nav).getByRole("button", { name: en.nav.learn });
    expect(learn).toHaveAttribute("popovertarget", "nav-learn");
    expect(learn).toHaveAttribute("aria-expanded", "false");
    const panel = document.getElementById("nav-learn")!;
    expect(within(panel).getByRole("link", { name: en.nav.courses, hidden: true })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(within(panel).getByRole("link", { name: en.nav.answers, hidden: true })).not.toHaveAttribute("aria-current");
  });

  it("language toggle links to the same path in the other locale", () => {
    renderShell("en", "/courses");
    const toggle = screen.getAllByRole("link", { name: en.language.switchTo })[0]!;
    expect(toggle).toHaveAttribute("href", "/hi/courses");
    expect(toggle).toHaveAttribute("hreflang", "hi");
    expect(toggle).toHaveTextContent("हिन्दी");
  });

  it("language toggle on a Hindi page links back to English", () => {
    renderShell("hi", "/courses");
    const toggle = screen.getAllByRole("link", { name: hi.language.switchTo })[0]!;
    expect(toggle).toHaveAttribute("href", "/courses");
    expect(toggle).toHaveAttribute("hreflang", "en");
    expect(toggle).toHaveTextContent("English");
  });

  it("mobile tab bar has five labelled items", () => {
    renderShell();
    const tabBar = screen.getByRole("navigation", { name: en.nav.tabBarLabel });
    const items = [...within(tabBar).getAllByRole("link"), ...within(tabBar).getAllByRole("button")];
    expect(items).toHaveLength(5);
    expect(items.map((el) => el.textContent?.trim())).toEqual([
      en.nav.home,
      en.nav.courses,
      en.nav.answers,
      en.nav.myLearning,
      en.common.menu,
    ]);
  });

  it("renders all shell text in Hindi on Hindi pages", () => {
    renderShell("hi");
    expect(screen.getAllByText(hi.nav.courses).length).toBeGreaterThan(0);
    expect(screen.getByText(hi.common.skipToContent)).toBeInTheDocument();
    expect(screen.queryByText(en.nav.courses)).not.toBeInTheDocument();
  });
});
