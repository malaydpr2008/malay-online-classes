/** Dates on the blog are shown in Indian time (constitution: Asia/Kolkata for display). */
export function formatDate(iso: string, locale: string, style: "medium" | "long" = "medium"): string {
  return new Intl.DateTimeFormat(locale, { dateStyle: style, timeZone: "Asia/Kolkata" }).format(new Date(iso));
}
