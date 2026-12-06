// Typed sample CMS data for unit tests (same shapes as the generated API client).
import type { CmsImage, CmsPage, PageBlock } from "@/lib/cms";

export const OPTIONS = {
  theme: "default",
  spacing: "md",
  width: "default",
  anchor_id: "",
  visible_on: "all",
} as const satisfies PageBlock["value"]["options"];

export const IMAGE: CmsImage = {
  src: "/media/images/class.width-800.png",
  width: 800,
  height: 450,
  alt: "Students in a classroom",
  sources: [
    { type: "image/avif", srcset: "/media/images/class.width-480.avif 480w, /media/images/class.width-800.avif 800w" },
    { type: "image/webp", srcset: "/media/images/class.width-480.webp 480w, /media/images/class.width-800.webp 800w" },
  ],
};

export const HERO: Extract<PageBlock, { type: "hero" }> = {
  type: "hero",
  id: "b-hero",
  value: {
    variant: "gradient-mesh",
    eyebrow: "Free for everyone",
    title: "Learn anything, free.",
    subtitle: "Courses in English and Hindi.",
    primary_cta: {
      link: { label: "Browse free courses", href: "/courses", external: false },
      style: "solid",
      size: "lg",
      icon: "arrow-right",
    },
    secondary_cta: {
      link: { label: "Visit our institute", href: "/institute", external: false },
      style: "outline",
      size: "lg",
      icon: null,
    },
    image: null,
    options: OPTIONS,
  },
};

export function page(body: PageBlock[], overrides: Partial<CmsPage> = {}): CmsPage {
  return {
    id: 1,
    page_id: 1,
    page_type: "standard",
    title: "About us",
    path: "/about",
    locale: "en",
    content_locale: "en",
    fallback: false,
    seo: { title: "About us", description: "", noindex: false, image: null },
    translations: [{ locale: "en", path: "/about" }],
    legal: null,
    last_published_at: null,
    body,
    institute: null,
    ...overrides,
  };
}
