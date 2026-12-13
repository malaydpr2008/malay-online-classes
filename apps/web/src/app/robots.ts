import type { MetadataRoute } from "next";
import { INDEXABLE, SITE_URL } from "@/lib/seo";

/** Private areas: account, auth, previews, staff, admin and the API (each also under /hi). */
const PRIVATE = [
  "/me",
  "/institute/work",
  "/institute/apply",
  "/institute/invite",
  "/institute/join",
  "/institute/my",
  "/auth",
  "/cms-preview",
  "/staff",
  "/portal",
  "/admin",
  "/cms-admin",
  "/api",
  "/_allauth",
  "/dev",
];
/** Disallowed with any query too: site search results (slice 010, FR-012). */
const NO_RESULTS_PAGES = ["/search"];

/**
 * robots.txt (slice 008, research R9). Indexing is off unless SEO_INDEXABLE=true at build time
 * (production, CI, the validation tunnel). /embed/ stays crawlable: search engines fetch a video's
 * embedUrl; embed pages answer noindex themselves.
 */
export default function robots(): MetadataRoute.Robots {
  if (!INDEXABLE) return { rules: { userAgent: "*", disallow: "/" } };
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: [
        ...PRIVATE.flatMap((path) => [`${path}/`, `/hi${path}/`]),
        ...NO_RESULTS_PAGES.flatMap((path) => [path, `/hi${path}`]),
      ],
    },
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
