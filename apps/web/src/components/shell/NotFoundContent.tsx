import { getTranslations } from "next-intl/server";
import { buttonClasses } from "@/components/ui/button";
import { NotFoundArt } from "@/components/ui/illustrations";

/**
 * The bilingual 404 content. Deliberately static (reads no request data) so Next 16 server-renders
 * it: used by the root not-found page and, inside the site shell, by app/[locale]/not-found.tsx.
 * Plain <a> on purpose: full page loads, and next/link here added a chunk to every page.
 */
/* eslint-disable @next/next/no-html-link-for-pages */
export async function NotFoundContent({ standalone = false }: { standalone?: boolean }) {
  const [en, hi, enCommon, hiCommon] = await Promise.all([
    getTranslations({ locale: "en", namespace: "notFound" }),
    getTranslations({ locale: "hi", namespace: "notFound" }),
    getTranslations({ locale: "en", namespace: "common" }),
    getTranslations({ locale: "hi", namespace: "common" }),
  ]);
  // inside the site shell, which already has <main id="main">, this is a section
  const Wrapper = standalone ? "main" : "section";
  return (
    <Wrapper
      id={standalone ? "main" : undefined}
      data-testid="not-found"
      className={`mx-auto flex max-w-2xl flex-col items-center justify-center px-4 py-16 text-center ${standalone ? "min-h-dvh" : ""}`}
    >
      {standalone && (
        <a href="/" className="inline-flex items-center gap-2.5 rounded-md">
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
        </a>
      )}
      <NotFoundArt className="mt-10 h-32" />
      <p className="mt-4 text-sm font-semibold text-muted">{en("code")}</p>
      <h1 className="mt-2 text-3xl font-bold tracking-heading md:text-4xl">{en("title")}</h1>
      <p className="mt-3 text-lg text-muted">{en("body")}</p>
      <div lang="hi" className="mt-6 w-full border-t border-border pt-6">
        <h2 className="text-2xl font-bold">{hi("title")}</h2>
        <p className="mt-3 text-lg text-muted">{hi("body")}</p>
      </div>
      <div className="mt-8 flex flex-col gap-3 sm:flex-row">
        <a href="/" className={buttonClasses({ variant: "primary", size: "lg" })}>
          {en("backHome")}
        </a>
        <a href="/hi" lang="hi" hrefLang="hi" className={buttonClasses({ variant: "outline", size: "lg" })}>
          {hi("backHome")}
        </a>
        <a href="/courses" className={buttonClasses({ variant: "ghost", size: "lg" })}>
          {en("courses")}
        </a>
      </div>
    </Wrapper>
  );
}
