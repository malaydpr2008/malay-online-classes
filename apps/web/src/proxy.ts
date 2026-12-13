import createMiddleware from "next-intl/middleware";
import { type NextRequest, NextResponse } from "next/server";
import { negotiateLocale } from "./i18n/negotiate";
import { blogPageOneTarget } from "./lib/blog-redirect";
import { pagesReady } from "./lib/pages-ready";
import { masterclassTarget } from "./lib/masterclass-redirect";
import { oldInstituteTarget } from "./lib/setu-redirect";
import { LOCALE_COOKIE, LOCALE_COOKIE_MAX_AGE, type Locale, routing } from "./i18n/routing";

const handleI18nRouting = createMiddleware(routing);
const LOCALES = routing.locales as readonly string[];

/**
 * Only full page loads count as "viewing" a language. Next strips its router headers before the
 * proxy runs, so link prefetches can't be recognised directly — but browsers mark real page loads
 * with Sec-Fetch-Dest: document (prefetches and client navigations are `empty`). Client-side
 * switches are remembered by LocaleSwitchLink's onClick instead.
 */
function isDocumentLoad(request: NextRequest): boolean {
  const h = request.headers;
  return h.get("sec-fetch-dest") === "document" || h.get("sec-fetch-mode") === "navigate";
}

function localeOfPath(pathname: string): Locale {
  const first = pathname.split("/")[1] ?? "";
  return LOCALES.includes(first) ? (first as Locale) : routing.defaultLocale;
}

/**
 * Locale rules (contracts/web-routes.md):
 * - Only the bare "/" is redirected, using the NEXT_LOCALE cookie first, then Accept-Language.
 * - Every other URL renders exactly the locale it names, so shared links stay stable.
 * - The language a visitor last viewed is remembered (1 year). The cookie is only written when it
 *   changes, so default-language visitors without a cookie get cacheable responses (no Set-Cookie).
 */
export default async function proxy(request: NextRequest) {
  // the first seconds after a deploy only (lib/pages-ready.ts)
  const starting = pagesReady();
  if (starting) await starting;

  const { pathname } = request.nextUrl;
  const remembered = request.cookies.get(LOCALE_COOKIE)?.value;

  // masterclass course/lesson URLs → their own page (slice 004; see lib/masterclass-redirect.ts)
  if (pathname.includes("/courses/")) {
    const target = await masterclassTarget(pathname);
    if (target) return NextResponse.redirect(new URL(target, request.url), 308);
  }

  // the institute service's old addresses → /institute/… (slice 026c; see lib/setu-redirect.ts)
  const instituteTarget = await oldInstituteTarget(pathname);
  if (instituteTarget)
    return NextResponse.redirect(new URL(instituteTarget + request.nextUrl.search, request.url), 308);

  const blogTarget = blogPageOneTarget(pathname);
  if (blogTarget) return NextResponse.redirect(new URL(blogTarget, request.url), 308);

  if (pathname === "/") {
    const preferred = remembered ?? negotiateLocale(request.headers.get("accept-language"));
    if (preferred && preferred !== routing.defaultLocale && LOCALES.includes(preferred)) {
      return NextResponse.redirect(new URL(`/${preferred}`, request.url));
    }
  }

  const response = handleI18nRouting(request);
  if (!isDocumentLoad(request)) return response;
  const viewed = localeOfPath(pathname);
  const shouldRemember = remembered ? remembered !== viewed : viewed !== routing.defaultLocale;
  if (shouldRemember) {
    response.cookies.set(LOCALE_COOKIE, viewed, { path: "/", maxAge: LOCALE_COOKIE_MAX_AGE, sameSite: "lax" });
  }
  return response;
}

export const config = {
  // Skip API/admin/media routes, the internal CMS revalidation and health routes, the video embed page
  // (its language is a query parameter, slice 004), the blog feeds, Next internals and files.
  matcher: [
    "/((?!api|_allauth|accounts|admin|cms-admin|cms-revalidate|embed|feeds|healthz|static|media|uploads|_next|_vercel|.*\\..*).*)",
  ],
};
