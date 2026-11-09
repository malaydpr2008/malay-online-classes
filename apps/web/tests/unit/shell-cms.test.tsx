// Site chrome from the CMS (spec US5, FR-014/FR-015): navigation, footer, settings, announcement.
import { render, screen, within } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import type { SiteChrome } from "@/lib/cms";
import en from "../../messages/en.json";

vi.mock("@/i18n/navigation", () => ({
  usePathname: () => "/",
  Link: ({ href, children, locale: _locale, ...rest }: { href: string; children: ReactNode; [k: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { SiteShell } = await import("@/components/shell/SiteShell");

const card = (name: string) => ({ src: `/og/site/${name}/en-0.jpg`, width: 1200, height: 630, alt: name, sources: [] });

const CHROME: SiteChrome = {
  cards: { home: card("home"), courses: card("courses"), paths: card("paths"), answers: card("answers") },
  settings: {
    contact_email: "hello@example.org",
    phone: "+91 98765 43210",
    whatsapp: "919876543210",
    address: "Main Road, Patna",
    social: { facebook: "https://facebook.com/moc", youtube: "", instagram: "" },
    upi_vpa: "",
    upi: null,
  },
  navigation: [
    { label: "About", href: "/about", external: false },
    { label: "Blog", href: "https://blog.example.org", external: true },
  ],
  footer: {
    about: "CMS footer text",
    columns: [{ title: "Learn", links: [{ label: "Courses", href: "/courses", external: false }] }],
    copyright: "© {year} MOC",
  },
  announcement: {
    id: "abc:1",
    message: "Admissions open",
    link: null,
    level: "urgent",
    dismissible: true,
    ends_at: "2030-01-01T00:00:00Z",
  },
};

function renderShell(chrome: SiteChrome | null) {
  return render(
    <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Kolkata">
      <SiteShell chrome={chrome}>
        <p>Page</p>
      </SiteShell>
    </NextIntlClientProvider>,
  );
}

describe("CMS site chrome", () => {
  it("uses the CMS navigation (internal + external links) instead of the built-in one", () => {
    renderShell(CHROME);
    const nav = screen.getByRole("navigation", { name: en.nav.primaryLabel });
    expect(
      within(nav)
        .getAllByRole("link")
        .map((a) => a.textContent),
    ).toEqual(["About", "Blog"]);
    expect(within(nav).getByRole("link", { name: "Blog" })).toHaveAttribute("href", "https://blog.example.org");
  });

  it("falls back to the built-in navigation without CMS data", () => {
    renderShell(null);
    const nav = screen.getByRole("navigation", { name: en.nav.primaryLabel });
    expect(within(nav).getByRole("link", { name: en.nav.courses })).toHaveAttribute("href", "/courses");
  });

  it("renders the CMS footer, contact and social links", () => {
    renderShell(CHROME);
    const footer = screen.getByRole("contentinfo");
    expect(within(footer).getByText("CMS footer text")).toBeInTheDocument();
    expect(within(footer).getByRole("heading", { name: "Learn" })).toBeInTheDocument();
    expect(within(footer).getByRole("link", { name: "WhatsApp" })).toHaveAttribute(
      "href",
      "https://wa.me/919876543210",
    );
    expect(within(footer).getByRole("link", { name: "hello@example.org" })).toHaveAttribute(
      "href",
      "mailto:hello@example.org",
    );
    expect(within(footer).getByText(`© ${new Date().getFullYear()} MOC`)).toBeInTheDocument();
  });

  it("puts the site-wide announcement right after the skip link, before the header", () => {
    const { container } = renderShell(CHROME);
    const bar = screen.getByRole("region", { name: "Admissions open" });
    const header = container.querySelector("header")!;
    expect(bar.compareDocumentPosition(header) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(container.querySelector("a")!.textContent).toBe(en.common.skipToContent);
  });
});
