import type { Metadata } from "next";
import Link from "next/link";
import { getTranslations } from "next-intl/server";
import { devanagari, inter } from "@/app/fonts";
import { buttonClasses } from "@/components/ui/button";
import "@/styles/globals.css";

// Every unknown path (/random-xyz, /hi/random-xyz, ...) lands here.
// Deliberately static and bilingual: Next 16 only server-renders a 404 when it reads no request
// data (reading the locale makes it a client-only error shell), and a static page works without JS.
export const metadata: Metadata = {
  title: "Page not found · पेज नहीं मिला",
  robots: { index: false },
};

export default async function RootNotFound() {
  const [en, hi, enCommon, hiCommon] = await Promise.all([
    getTranslations({ locale: "en", namespace: "notFound" }),
    getTranslations({ locale: "hi", namespace: "notFound" }),
    getTranslations({ locale: "en", namespace: "common" }),
    getTranslations({ locale: "hi", namespace: "common" }),
  ]);

  return (
    <html lang="en" className={`${inter.variable} ${devanagari.variable}`}>
      <body className="bg-bg text-text antialiased">
        <main
          id="main"
          data-testid="not-found"
          className="mx-auto flex min-h-dvh max-w-2xl flex-col items-center justify-center px-4 py-16 text-center"
        >
          <Link href="/" className="inline-flex items-center gap-2.5 rounded-md">
            <span
              aria-hidden="true"
              className="grid size-9 place-items-center rounded-md bg-primary text-sm font-bold text-on-primary shadow-sm"
            >
              M
            </span>
            <span className="font-bold tracking-tight">
              {enCommon("siteName")}
              <span lang="hi" className="sr-only">
                {" "}
                {hiCommon("siteName")}
              </span>
            </span>
          </Link>
          <p className="mt-10 text-6xl font-extrabold text-accent">{en("code")}</p>
          <h1 className="mt-4 text-3xl font-bold md:text-4xl">{en("title")}</h1>
          <p className="mt-3 text-lg text-muted">{en("body")}</p>
          <div lang="hi" className="mt-6 w-full border-t border-border pt-6">
            <h2 className="text-2xl font-bold">{hi("title")}</h2>
            <p className="mt-3 text-lg text-muted">{hi("body")}</p>
          </div>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <Link href="/" className={buttonClasses({ variant: "primary", size: "lg" })}>
              {en("backHome")}
            </Link>
            <Link href="/hi" lang="hi" hrefLang="hi" className={buttonClasses({ variant: "outline", size: "lg" })}>
              {hi("backHome")}
            </Link>
          </div>
        </main>
      </body>
    </html>
  );
}
