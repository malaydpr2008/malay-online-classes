import { serialize, type Thing } from "@/lib/jsonld";

/** Structured data for search engines (slice 008). Not executed by the browser: safe as server HTML. */
export function JsonLd({ data }: { data: (Thing | null | undefined)[] }) {
  const items = data.filter((item): item is Thing => Boolean(item));
  if (!items.length) return null;
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: serialize(items) }} />;
}
