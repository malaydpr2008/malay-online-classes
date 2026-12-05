/**
 * `/blog/page/1` (and `/hi/blog/page/1`) is `/blog` itself (slice 018 US1). The proxy answers it, because a
 * `permanentRedirect()` from the ISR list page reached browsers with two identical `Location` headers, which
 * WebKit joins into one wrong address (`/blog,%20/blog`).
 */
const PAGE_ONE = /^(\/hi)?\/blog\/page\/0*1\/?$/;

export function blogPageOneTarget(pathname: string): string | null {
  const match = PAGE_ONE.exec(pathname);
  return match ? `${match[1] ?? ""}/blog` : null;
}
