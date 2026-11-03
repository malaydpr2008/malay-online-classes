import type { Metadata } from "next";
import { NotFoundContent } from "@/components/shell/NotFoundContent";

export const metadata: Metadata = { title: "Page not found · पेज नहीं मिला", robots: { index: false } };

// notFound() inside a [locale] route (unknown CMS path, course, lesson…): the bilingual 404 inside the
// site shell, so visitors keep the header, navigation and language. Static on purpose (see
// NotFoundContent): reading request data would make Next send a client-only error shell instead.
export default function LocaleNotFound() {
  return <NotFoundContent />;
}
