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
  institute: null,
  sections: { courses: true, paths: false, answers: true, blog: true },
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
    const panel = within(nav).getByRole("button", { name: en.nav.learn }).nextElementSibling as HTMLElement;
    expect(within(panel).getByRole("link", { name: en.nav.courses, hidden: true })).toHaveAttribute("href", "/courses");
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

  it("shows the partner institute's contact beside the site's own (slice 016 US2)", () => {
    renderShell({
      ...CHROME,
      institute: {
        name: "Shreeji Tutorials",
        address: "BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan",
        phone: "+91 94687 39118",
        whatsapp_href: "https://wa.me/919468739118?text=Hello",
        tel_href: "tel:+919468739118",
        directions_href: null,
        hours: { opens: "10:00", closes: "20:00", days: [1, 2, 3, 4, 5, 6] },
      },
    });
    const group = within(screen.getByTestId("footer-institute"));
    expect(group.getByRole("heading", { name: en.footer.partnerInstitute })).toBeInTheDocument();
    expect(group.getByText("Shreeji Tutorials")).toBeInTheDocument();
    expect(group.getByText(/^BM70, Brahmsthali/)).toBeInTheDocument();
    expect(group.getByText("10 am – 8 pm · Mon–Sat")).toBeInTheDocument();
    expect(group.getByRole("link", { name: "WhatsApp · +91 94687 39118" })).toHaveAttribute(
      "href",
      "https://wa.me/919468739118?text=Hello",
    );
    expect(group.getByRole("link", { name: "Call · +91 94687 39118" })).toHaveAttribute("href", "tel:+919468739118");
    // the site's own contact is unchanged (FR-012)
    expect(within(screen.getByRole("contentinfo")).getByRole("link", { name: "WhatsApp" })).toHaveAttribute(
      "href",
      "https://wa.me/919876543210",
    );
  });

  it("shows only the lines that are set, and nothing without a record", () => {
    const { unmount } = renderShell({
      ...CHROME,
      institute: {
        name: "Shreeji Tutorials",
        address: "",
        phone: "",
        whatsapp_href: null,
        tel_href: null,
        directions_href: null,
        hours: null,
      },
    });
    const group = within(screen.getByTestId("footer-institute"));
    expect(group.getByText("Shreeji Tutorials")).toBeInTheDocument();
    expect(group.queryAllByRole("link")).toHaveLength(0);
    unmount();
    renderShell(CHROME);
    expect(screen.queryByTestId("footer-institute")).toBeNull();
  });

  it("puts the site-wide announcement right after the skip link, before the header", () => {
    const { container } = renderShell(CHROME);
    const bar = screen.getByRole("region", { name: "Admissions open" });
    const header = container.querySelector("header")!;
    expect(bar.compareDocumentPosition(header) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(container.querySelector("a")!.textContent).toBe(en.common.skipToContent);
  });
});
