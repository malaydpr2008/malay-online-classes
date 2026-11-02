/**
 * CMS rich text. The API sanitises it (nh3 allow-list: headings, lists, links, quotes, rules) and
 * already prefixes internal links with the language, so it can be inserted as HTML (FR-007).
 */
export function RichText({ html, className = "" }: { html: string; className?: string }) {
  return <div className={`cms-prose ${className}`.trim()} dangerouslySetInnerHTML={{ __html: html }} />;
}

/** Plain text of sanitised HTML (FAQ structured data). */
export function htmlToText(html: string): string {
  const entities: Record<string, string> = { amp: "&", lt: "<", gt: ">", quot: '"', "#39": "'", nbsp: " " };
  return html
    .replace(/<\/?(?:p|br|li|ul|ol|h[1-6]|blockquote|hr)[^>]*>/g, " ")
    .replace(/<[^>]+>/g, "")
    .replace(/&(amp|lt|gt|quot|#39|nbsp);/g, (_m, name: string) => entities[name] ?? "")
    .replace(/\s+/g, " ")
    .trim();
}
