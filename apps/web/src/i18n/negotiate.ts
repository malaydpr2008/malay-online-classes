import { type Locale, routing } from "./routing";

/** Pick the best supported locale from an Accept-Language header (q-weighted), or undefined. */
export function negotiateLocale(header: string | null | undefined): Locale | undefined {
  if (!header) return undefined;
  const ranked = header
    .split(",")
    .map((part, index) => {
      const [tag = "", ...params] = part.trim().split(";");
      const q = params.map((p) => p.trim()).find((p) => p.startsWith("q="));
      return { lang: tag.toLowerCase().split("-")[0] ?? "", q: q ? Number(q.slice(2)) : 1, index };
    })
    .filter((entry) => entry.lang && entry.q > 0)
    .sort((a, b) => b.q - a.q || a.index - b.index);
  return ranked
    .map((entry) => entry.lang)
    .find((lang): lang is Locale => (routing.locales as readonly string[]).includes(lang));
}
