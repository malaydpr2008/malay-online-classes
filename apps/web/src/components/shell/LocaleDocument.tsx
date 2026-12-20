import { NextIntlClientProvider } from "next-intl";
import { getMessages } from "next-intl/server";
import type { ReactNode } from "react";
import { devanagari, inter } from "@/app/fonts";
import { Providers } from "@/app/providers";
import type { Locale } from "@/i18n/routing";
import { getSiteChrome } from "@/lib/cms";
import { ENHANCE_SCRIPT } from "./enhance-script";
import { SiteShell } from "./SiteShell";
import "@/styles/globals.css";

// Only the namespaces used by client components are sent to the browser (keeps the HTML small);
// server components read every namespace directly.
const CLIENT_NAMESPACES = [
  "common",
  "nav",
  "theme",
  "textSize",
  "language",
  // footer strings are only needed client-side by the dev status badge
  ...(process.env.NEXT_PUBLIC_SHOW_DEV_STATUS === "true" ? ["footer"] : []),
];

/** The full <html> document with providers and the site shell — shared by the locale layout and the 404 page. */
export async function LocaleDocument({ locale, children }: { locale: Locale; children: ReactNode }) {
  // CMS chrome (navigation, footer, announcement): cached with the `cms` tag like CMS pages
  const [all, chrome] = await Promise.all([getMessages({ locale }), getSiteChrome(locale)]);
  const messages = Object.fromEntries(CLIENT_NAMESPACES.map((ns) => [ns, all[ns]]));
  return (
    <html lang={locale} suppressHydrationWarning className={`${inter.variable} ${devanagari.variable}`}>
      <body className="bg-bg text-text antialiased">
        <NextIntlClientProvider locale={locale} messages={messages}>
          <Providers script={ENHANCE_SCRIPT}>
            <SiteShell chrome={chrome}>{children}</SiteShell>
          </Providers>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
