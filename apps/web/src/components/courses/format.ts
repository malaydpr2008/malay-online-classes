type Translate = (key: "minutes" | "hours" | "hoursMinutes", values: Record<string, number>) => string;

/** "45 min", "2 h", "1 h 20 min" in the page's language (`duration` namespace). */
export function formatDuration(t: Translate, totalMinutes: number): string {
  const minutes = Math.max(0, Math.round(totalMinutes));
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (h === 0) return t("minutes", { m: Math.max(m, 1) });
  return m === 0 ? t("hours", { h }) : t("hoursMinutes", { h, m });
}

/** "320 KB", "2.4 MB". */
export function formatFileSize(bytes: number, locale: string): string {
  const units = ["B", "KB", "MB", "GB"];
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  const digits = unit >= 2 && value < 10 ? 1 : 0;
  return `${new Intl.NumberFormat(locale, { maximumFractionDigits: digits }).format(value)} ${units[unit]}`;
}
