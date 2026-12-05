/** Strings for the share sheet. The island gets them as props (CLAUDE.md: labels as props). */
export type ShareKind = "course" | "lesson" | "path" | "question" | "article";

export type ShareLabels = {
  share: string;
  sheetTitle: string;
  whatsapp: string;
  facebook: string;
  copy: string;
  copied: string;
  copyFailed: string;
  linkLabel: string;
  /** contains `{time}` */
  startAt: string;
  close: string;
  /** the share message for this page's kind; contains `{title}` and `{url}` */
  text: string;
};

/** Fill `{name}` placeholders (messages are precompiled, so they come back as literal placeholders). */
export function fill(template: string, values: Record<string, string>): string {
  return template.replace(/\{(\w+)\}/g, (match, key: string) => values[key] ?? match);
}
