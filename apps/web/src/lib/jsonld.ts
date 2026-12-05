/**
 * Structured data builders (slice 008, research R11, FR-022–FR-026). Pure functions: pages pass the
 * API data, the builders return schema.org objects with absolute, canonical URLs in the page language.
 */
import type { Schemas } from "@moc/api-client";
import type { Locale } from "@/i18n/routing";
import { absoluteUrl, localePath, SITE_URL } from "@/lib/seo";

export type Thing = Record<string, unknown>;
type Playable = Schemas["Playable"];

const CONTEXT = "https://schema.org";
export const ORGANIZATION_NAME = "Malay Online Classes";

const pageUrl = (path: string, locale: Locale) => absoluteUrl(localePath(path, locale));

/** One `<script type="application/ld+json">` body; `<` is escaped so text can't close the tag. */
export function serialize(data: Thing | Thing[]): string {
  return JSON.stringify(data).replace(/</g, "\\u003c");
}

/** ISO 8601 duration: 754 s → "PT12M34S". */
export function isoDuration(seconds: number): string {
  const total = Math.max(0, Math.round(seconds));
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  return `PT${h ? `${h}H` : ""}${m ? `${m}M` : ""}${s || (!h && !m) ? `${s}S` : ""}`;
}

export type SiteSettings = {
  contact_email: string;
  phone: string;
  whatsapp: string;
  social: { facebook: string; youtube: string; instagram: string };
};

export function organization(settings: SiteSettings | null | undefined): Thing {
  const sameAs = settings ? Object.values(settings.social).filter(Boolean) : [];
  const contact =
    settings && (settings.contact_email || settings.phone)
      ? {
          contactPoint: {
            "@type": "ContactPoint",
            contactType: "customer support",
            availableLanguage: ["English", "Hindi"],
            ...(settings.contact_email ? { email: settings.contact_email } : {}),
            ...(settings.phone ? { telephone: settings.phone } : {}),
          },
        }
      : {};
  return {
    "@context": CONTEXT,
    "@type": "EducationalOrganization",
    "@id": `${SITE_URL}/#organization`,
    name: ORGANIZATION_NAME,
    url: `${SITE_URL}/`,
    logo: absoluteUrl("/logo.png"),
    ...(sameAs.length ? { sameAs } : {}),
    ...contact,
  };
}

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

/**
 * The partner institute's `/institute` page (slice 017 research R12): a local educational organisation
 * with its address, opening hours, phone and teachers, run by the site's organisation.
 */
export function educationalOrganization(
  institute: Schemas["PartnerInstitute"],
  teachers: { name: string; title: string }[],
  path: string,
  locale: Locale,
): Thing {
  const hours = institute.hours;
  return {
    "@context": CONTEXT,
    "@type": ["EducationalOrganization", "LocalBusiness"],
    "@id": `${SITE_URL}${path}#institute`,
    name: institute.name,
    url: pageUrl(path, locale),
    ...(institute.address
      ? { address: { "@type": "PostalAddress", streetAddress: institute.address, addressCountry: "IN" } }
      : {}),
    ...(institute.tel_href ? { telephone: institute.tel_href.replace(/^tel:/, "") } : {}),
    ...(hours
      ? {
          openingHoursSpecification: {
            "@type": "OpeningHoursSpecification",
            opens: hours.opens,
            closes: hours.closes,
            ...(hours.days.length ? { dayOfWeek: hours.days.map((day) => DAYS[day - 1]) } : {}),
          },
        }
      : {}),
    ...(teachers.length
      ? {
          employee: teachers.map((t) => ({
            "@type": "Person",
            name: t.name,
            ...(t.title ? { jobTitle: t.title } : {}),
          })),
        }
      : {}),
    parentOrganization: { "@id": `${SITE_URL}/#organization` },
  };
}

export function website(locale: Locale): Thing {
  return {
    "@context": CONTEXT,
    "@type": "WebSite",
    "@id": `${SITE_URL}/#website`,
    name: ORGANIZATION_NAME,
    url: pageUrl("/", locale),
    inLanguage: locale,
    publisher: { "@id": `${SITE_URL}/#organization` },
  };
}

export function breadcrumbs(items: { name: string; path: string }[], locale: Locale): Thing {
  return {
    "@context": CONTEXT,
    "@type": "BreadcrumbList",
    itemListElement: items.map((item, index) => ({
      "@type": "ListItem",
      position: index + 1,
      name: item.name,
      item: pageUrl(item.path, locale),
    })),
  };
}

export function course(
  data: {
    title: string;
    short_description: string;
    path: string;
    content_language: string;
    total_minutes: number;
  },
  locale: Locale,
): Thing {
  return {
    "@context": CONTEXT,
    "@type": "Course",
    name: data.title,
    description: data.short_description,
    url: pageUrl(data.path, locale),
    inLanguage: data.content_language === "bilingual" ? ["en", "hi"] : data.content_language,
    isAccessibleForFree: true,
    provider: { "@type": "Organization", name: ORGANIZATION_NAME, sameAs: SITE_URL },
    offers: { "@type": "Offer", price: 0, priceCurrency: "INR", category: "Free" },
    hasCourseInstance: {
      "@type": "CourseInstance",
      courseMode: "online",
      courseWorkload: `PT${Math.max(1, data.total_minutes)}M`,
    },
  };
}

export function faq(items: { question: string; answer: string }[]): Thing | null {
  if (!items.length) return null;
  return {
    "@context": CONTEXT,
    "@type": "FAQPage",
    mainEntity: items.map((item) => ({
      "@type": "Question",
      name: item.question,
      acceptedAnswer: { "@type": "Answer", text: item.answer },
    })),
  };
}

/**
 * A page may declare FAQPage once (FR-025): when it already has one (a course's own FAQs), FAQ blocks
 * in its body render without their own FAQPage output.
 */
export function withoutFaqSchema<T extends { type: string; value: unknown }>(blocks: T[]): T[] {
  return blocks.map((block) =>
    block.type === "faq" ? ({ ...block, value: { ...(block.value as object), faq_schema: false } } as T) : block,
  );
}

/**
 * The same rule inside one body (FR-025): only the first FAQ block that asks for FAQPage output keeps it, so a
 * page with two FAQ blocks never publishes two FAQPage items (Google reports that as an error). FAQ blocks are
 * top-level only (Tabs and Columns can't hold them), so one pass over the stream is enough.
 */
export function firstFaqSchemaOnly<T extends { type: string; value: unknown }>(blocks: T[]): T[] {
  let kept = false;
  return blocks.map((block) => {
    if (block.type !== "faq" || !(block.value as { faq_schema?: boolean }).faq_schema) return block;
    if (!kept) {
      kept = true;
      return block;
    }
    return { ...block, value: { ...(block.value as object), faq_schema: false } } as T;
  });
}

/**
 * VideoObject for a lesson, masterclass or Question. Null when Google's required fields
 * (thumbnail, upload date) are missing, rather than publishing invalid data.
 */
export function video(
  playable: Playable | null | undefined,
  meta: { name: string; description: string; uploadDate: string | null | undefined; path: string },
  locale: Locale,
): Thing | null {
  if (!playable || !meta.uploadDate) return null;
  const youtube = playable.provider === "youtube" && playable.youtube_id;
  const thumbnail = playable.poster?.src
    ? absoluteUrl(playable.poster.src)
    : youtube
      ? `https://i.ytimg.com/vi/${playable.youtube_id}/hqdefault.jpg`
      : null;
  if (!thumbnail) return null;
  const url = pageUrl(meta.path, locale);
  const duration = playable.duration_seconds ?? 0;
  const markers = playable.markers;
  return {
    "@context": CONTEXT,
    "@type": "VideoObject",
    name: meta.name,
    description: meta.description || meta.name,
    thumbnailUrl: [thumbnail],
    uploadDate: meta.uploadDate,
    ...(duration ? { duration: isoDuration(duration) } : {}),
    embedUrl: youtube
      ? `https://www.youtube.com/embed/${playable.youtube_id}`
      : absoluteUrl(playable.embed_url || meta.path),
    url,
    inLanguage: locale,
    isAccessibleForFree: true,
    ...(markers.length
      ? {
          hasPart: markers.map((marker, index) => ({
            "@type": "Clip",
            name: marker.label,
            startOffset: Math.floor(marker.time),
            endOffset: Math.floor(markers[index + 1]?.time ?? (duration || marker.time + 1)),
            url: `${url}?t=${Math.floor(marker.time)}`,
          })),
        }
      : {}),
  };
}

type PostRef = { title: string; path: string; published_at: string; shown_language: string };

/** A blog list (slice 018): the Blog with the posts listed on this page. */
export function blog(data: { name: string; path: string; posts: PostRef[] }, locale: Locale): Thing {
  return {
    "@context": CONTEXT,
    "@type": "Blog",
    name: data.name,
    url: pageUrl(data.path, locale),
    inLanguage: locale,
    publisher: { "@id": `${SITE_URL}/#organization` },
    blogPost: data.posts.map((post) => ({
      "@type": "BlogPosting",
      headline: post.title,
      url: pageUrl(post.path, locale),
      datePublished: post.published_at,
      inLanguage: post.shown_language,
    })),
  };
}

/** One article (slice 018); `path` is the shown version's locale-free path, `language` its language. */
export function blogPosting(
  data: PostRef & {
    dek: string;
    updated_at: string | null;
    image: { src: string } | null;
    authors: { name: string; slug: string }[];
  },
  language: Locale,
): Thing {
  return {
    "@context": CONTEXT,
    "@type": "BlogPosting",
    headline: data.title,
    description: data.dek,
    url: pageUrl(data.path, language),
    mainEntityOfPage: pageUrl(data.path, language),
    datePublished: data.published_at,
    dateModified: data.updated_at ?? data.published_at,
    inLanguage: language,
    ...(data.image ? { image: [absoluteUrl(data.image.src)] } : {}),
    author: data.authors.map((author) => ({
      "@type": "Person",
      name: author.name,
      url: pageUrl(`/blog/author/${author.slug}`, language),
    })),
    publisher: { "@id": `${SITE_URL}/#organization` },
    isAccessibleForFree: true,
  };
}
