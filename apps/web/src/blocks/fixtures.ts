// Sample data for the /dev/blocks gallery (FR-025): every block in every variant, in the visitor's language.
// Dev-only sample content (names and quotes are illustrative, never shown on the public site).
import type { Schemas } from "@moc/api-client";
import type { Locale } from "@/i18n/routing";
import type { CmsImage, PageBlock } from "@/lib/cms";
import type { BlockType, BlockValue } from "./types";

export const THEMES = ["default", "muted", "brand", "accent", "dark", "gradient"] as const;

const OPTIONS: Schemas["CommonOptions"] = {
  theme: "default",
  spacing: "md",
  width: "default",
  anchor_id: "",
  visible_on: "all",
};

function image(n: 1 | 2 | 3, alt: string): CmsImage {
  return { src: `/dev/sample-${n}.svg`, width: 1200, height: 800, alt, sources: [] };
}

const link = (label: string, href: string): Schemas["Link"] => ({ label, href, external: false });

const TEXT = {
  en: {
    eyebrow: "Free for everyone",
    title: "Learn anything, in your language",
    subtitle: "Clear, well-structured courses in English and Hindi.",
    primary: "Browse courses",
    secondary: "Visit the institute",
    paragraph: "Every course is free to watch and read. Chapters build on each other, with notes you can print.",
    feature: ["Always free", "English and Hindi", "Well structured"],
    stat: ["free courses", "languages", "teachers", "students"],
    quote: "The chapters are clear and the Hindi notes helped me revise before my exams.",
    person: "Sample learner",
    role: "Class 10 student",
    timeline: ["Online courses launched", "Video answers", "Mobile app"],
    caption: "Our classroom",
    callout: "Revise this chapter before the test.",
    faq: [
      ["Are the courses free?", "Yes, every online course is free."],
      ["Do I need an account?", "No, an account only saves your progress."],
    ],
    announcement: "Admissions for the new batch are open.",
    more: "Learn more",
  },
  hi: {
    eyebrow: "सबके लिए मुफ़्त",
    title: "अपनी भाषा में कुछ भी सीखिए",
    subtitle: "हिन्दी और अंग्रेज़ी में साफ़, सुव्यवस्थित कोर्स।",
    primary: "कोर्स देखें",
    secondary: "संस्थान में आइए",
    paragraph: "हर कोर्स देखने और पढ़ने के लिए मुफ़्त है। अध्याय एक-दूसरे पर आधारित हैं और नोट्स प्रिंट किए जा सकते हैं।",
    feature: ["हमेशा मुफ़्त", "हिन्दी और English", "सुव्यवस्थित पढ़ाई"],
    stat: ["मुफ़्त कोर्स", "भाषाएँ", "शिक्षक", "विद्यार्थी"],
    quote: "अध्याय साफ़ समझ आते हैं और हिन्दी नोट्स से परीक्षा से पहले दोहराने में मदद मिली।",
    person: "नमूना विद्यार्थी",
    role: "कक्षा 10 का विद्यार्थी",
    timeline: ["ऑनलाइन कोर्स शुरू", "वीडियो जवाब", "मोबाइल ऐप"],
    caption: "हमारी कक्षा",
    callout: "टेस्ट से पहले यह अध्याय दोहरा लें।",
    faq: [
      ["क्या कोर्स मुफ़्त हैं?", "हाँ, हर ऑनलाइन कोर्स मुफ़्त है।"],
      ["क्या खाता ज़रूरी है?", "नहीं, खाता सिर्फ़ आपकी प्रगति सहेजता है।"],
    ],
    announcement: "नए बैच के लिए दाख़िले शुरू हैं।",
    more: "और जानें",
  },
} as const;

export type GallerySample = { label: string; block: PageBlock };

function block<T extends BlockType>(type: T, value: Omit<BlockValue<T>, "options">): PageBlock {
  return { type, id: `${type}`, value: { ...value, options: OPTIONS } } as unknown as PageBlock;
}

const BAND_TEXT = {
  en: {
    eyebrow: "Our partner institute",
    title: "Sample institute",
    subtitle: "English, art, animation and game development, taught in person.",
    stats: ["years of teaching", "students taught", "results so far"],
    batches: "New batches from April",
    see: "See the institute",
    whatsapp: "WhatsApp us",
  },
  hi: {
    eyebrow: "हमारा सहयोगी संस्थान",
    title: "नमूना संस्थान",
    subtitle: "अंग्रेज़ी, कला, एनिमेशन और गेम डेवलपमेंट: आमने-सामने कक्षाएँ।",
    stats: ["वर्षों का अध्यापन", "विद्यार्थियों को पढ़ाया", "अब तक का परिणाम"],
    batches: "नए बैच अप्रैल से",
    see: "संस्थान देखें",
    whatsapp: "WhatsApp पर संदेश भेजें",
  },
} as const;

/**
 * The partner-institute band of the home page (016 research R4): four consecutive accent sections
 * that read as one. Teachers have no photos, like the seeded ones; the WhatsApp link is a sample.
 */
export function bandSample(locale: Locale): PageBlock[] {
  const t = BAND_TEXT[locale];
  const person = TEXT[locale];
  const banded = (spacing: Schemas["CommonOptions"]["spacing"]) => ({ ...OPTIONS, theme: "accent" as const, spacing });
  const blocks = [
    {
      type: "heading",
      value: {
        eyebrow: t.eyebrow,
        title: t.title,
        subtitle: t.subtitle,
        align: "start",
        level: "h2",
        options: banded("sm"),
      },
    },
    {
      type: "stats",
      value: {
        heading: "",
        items: [25, 1000, 100].map((value, i) => ({
          value,
          prefix: "",
          suffix: ["", "+", "%"][i]!,
          label: t.stats[i]!,
        })),
        options: banded("none"),
      },
    },
    {
      type: "instructor_spotlight",
      value: {
        variant: "grid",
        heading: "",
        source: "chosen",
        instructors: [0, 1].map((i) => ({
          name: `${person.person} ${i + 1}`,
          title: person.role,
          bio: "",
          photo: null,
        })),
        options: banded("none"),
      },
    },
    {
      type: "cta_banner",
      value: {
        variant: "simple",
        title: t.batches,
        body: "",
        buttons: [
          { link: link(t.see, "/institute"), style: "solid", size: "lg", icon: "arrow-right" },
          {
            link: { label: t.whatsapp, href: "https://wa.me/910000000000?text=Hello", external: true },
            style: "outline",
            size: "lg",
            icon: null,
          },
        ],
        image: null,
        options: banded("sm"),
      },
    },
  ];
  return blocks.map((item) => ({ ...item, id: `band-${item.type}` }) as unknown as PageBlock);
}

/** The samples of every block but the button row (slice 018a adds card-style variants and button rows below). */
function baseSamples(locale: Locale): Omit<Record<BlockType, GallerySample[]>, "button_row"> {
  const t = TEXT[locale];
  // "primary"/"secondary": the looks buttons had before slice 018a (frozen by tests/unit/legacy-markup.test.tsx)
  const cta = (
    label: string,
    href: string,
    look: "primary" | "secondary" = "primary",
    size: Schemas["Cta"]["size"] = "lg",
  ): Schemas["Cta"] => ({
    link: link(label, href),
    ...(look === "primary"
      ? { style: "solid" as const, icon: "arrow-right" as const }
      : { style: "outline" as const, icon: null }),
    size,
  });
  const rich = `<h2>${t.title}</h2><p>${t.paragraph} <a href="/courses">${t.more}</a></p><ul><li>${t.feature[0]}</li><li>${t.feature[1]}</li></ul><blockquote>${t.quote}</blockquote>`;
  const testimonials = [0, 1, 2].map((i) => ({
    quote: t.quote,
    name: `${t.person} ${i + 1}`,
    role: t.role,
    photo: i === 0 ? image(3, `${t.person} 1`) : null,
  }));

  const samples: Omit<Record<BlockType, GallerySample[]>, "button_row"> = {
    hero: (["centered", "split-image", "gradient-mesh"] as const).map((variant) => ({
      label: variant,
      block: block("hero", {
        variant,
        eyebrow: t.eyebrow,
        title: t.title,
        subtitle: t.subtitle,
        primary_cta: cta(t.primary, "/courses"),
        secondary_cta: cta(t.secondary, "/institute", "secondary"),
        image: variant === "split-image" ? image(1, t.caption) : null,
      }),
    })),
    rich_text: [{ label: "prose", block: block("rich_text", { body: rich }) }],
    heading: (["start", "center"] as const).map((align) => ({
      label: align,
      block: block("heading", { eyebrow: t.eyebrow, title: t.title, subtitle: t.subtitle, align, level: "h2" }),
    })),
    feature_grid: (["icon", "image", "numbered", "group"] as const).map((style) => ({
      label: style,
      block: block("feature_grid", {
        card_style: "elevated",
        heading: t.title,
        // "group": a grid under a section heading (slice 017's program groups)
        heading_level: style === "group" ? "h3" : "h2",
        columns: "3",
        style: style === "group" ? "icon" : style,
        items: t.feature.map((title, i) => ({
          icon: (["heart-handshake", "languages", "layout-list"] as const)[i]!,
          image: image(((i % 3) + 1) as 1 | 2 | 3, title),
          title,
          body: t.paragraph,
          link: i === 0 ? link(t.more, "/courses") : null,
        })),
      }),
    })),
    stats: [
      {
        label: "4 stats",
        block: block("stats", {
          heading: "",
          items: [100, 2, 12, 5000].map((value, i) => ({
            value,
            prefix: "",
            suffix: i === 0 ? "%" : i === 3 ? "+" : "",
            label: t.stat[i]!,
          })),
        }),
      },
    ],
    testimonials: (["carousel", "masonry", "single"] as const).map((variant) => ({
      label: variant,
      block: block("testimonials", {
        card_style: "elevated",
        variant,
        heading: t.title,
        source: "manual",
        count: 3,
        items: testimonials,
      }),
    })),
    timeline: (["vertical", "horizontal"] as const).map((variant) => ({
      label: variant,
      block: block("timeline", {
        variant,
        heading: t.title,
        items: t.timeline.map((title, i) => ({
          title,
          date_label: String(2025 + i),
          body: t.subtitle,
          status: (["done", "in_progress", "planned"] as const)[i]!,
        })),
      }),
    })),
    image_text: (["left", "right"] as const).map((position) => ({
      label: `image ${position}`,
      block: block("image_text", {
        image: image(2, t.caption),
        image_position: position,
        eyebrow: t.eyebrow,
        title: t.title,
        body: `<p>${t.paragraph}</p>`,
        cta: cta(t.more, "/about", "primary", "md"),
      }),
    })),
    gallery: (["grid", "masonry", "lightbox"] as const).map((variant) => ({
      label: variant,
      block: block("gallery", {
        variant,
        heading: t.caption,
        items: ([1, 2, 3] as const).map((n) => ({
          image: image(n, `${t.caption} ${n}`),
          caption: `${t.caption} ${n}`,
        })),
      }),
    })),
    video: [
      {
        label: "youtube",
        block: block("video", {
          provider: "youtube",
          url: "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
          video_id: "dQw4w9WgXcQ",
          title: t.title,
          caption: t.subtitle,
          poster: image(1, ""),
          video: null,
          embed_url: null,
          duration_seconds: null,
          aspect_ratio: 16 / 9,
        }),
      },
      {
        label: "library",
        block: block("video", {
          provider: "library",
          url: "",
          video_id: "",
          title: t.title,
          caption: t.subtitle,
          poster: image(2, ""),
          video: "demo-token",
          embed_url: "/embed/video/demo-token",
          duration_seconds: 754,
          aspect_ratio: 16 / 9,
        }),
      },
    ],
    quote: (["quote", "pull"] as const).map((style) => ({
      label: style,
      block: block("quote", { style, text: t.quote, author: t.person, role: t.role, avatar: image(3, t.person) }),
    })),
    callout: (["note", "tip", "warning", "important", "exam-tip"] as const).map((kind) => ({
      label: kind,
      block: block("callout", { kind, title: t.title, body: `<p>${t.callout}</p>` }),
    })),
    faq: [
      {
        label: "faq",
        block: block("faq", {
          heading: t.title,
          items: t.faq.map(([question, answer]) => ({ question, answer: `<p>${answer}</p>` })),
          faq_schema: false,
        }),
      },
    ],
    cta_banner: [
      ...(["simple", "with-image", "gradient"] as const).map((variant) => ({
        label: variant,
        block: block("cta_banner", {
          variant,
          title: t.title,
          body: t.subtitle,
          buttons: [cta(t.primary, "/courses"), cta(t.secondary, "/institute", "secondary")],
          image: variant === "with-image" ? image(2, t.caption) : null,
        }),
      })),
      // a saved block (#39) reaches the web as the block it holds (slice 018a, research R1)
      {
        label: "saved block",
        block: block("cta_banner", {
          variant: "gradient",
          title: t.title,
          body: t.subtitle,
          buttons: [cta(t.primary, "/courses")],
          image: null,
        }),
      },
    ],
    announcement: (["info", "success", "urgent"] as const).map((level) => ({
      label: level,
      block: block("announcement", {
        message: t.announcement,
        link: link(t.more, "/institute"),
        level,
        dismissible: true,
      }),
    })),
    continue_learning: [
      { label: "Hidden until a Learner has progress", block: block("continue_learning", { heading: "" }) },
    ],
    divider: (["line", "dots", "wave", "space"] as const).map((style) => ({
      label: style,
      block: block("divider", { style }),
    })),
    columns: (["1-1", "1-1-1"] as const).map((ratio) => ({
      label: ratio,
      block: block("columns", {
        ratio,
        columns: Array.from({ length: ratio === "1-1" ? 2 : 3 }, (_, i) => ({
          blocks: [
            i === 1
              ? {
                  type: "callout",
                  id: `c${i}`,
                  value: { kind: "tip", title: "", body: `<p>${t.callout}</p>`, options: OPTIONS },
                }
              : { type: "rich_text", id: `c${i}`, value: { body: `<p>${t.paragraph}</p>`, options: OPTIONS } },
          ],
        })) as BlockValue<"columns">["columns"],
      }),
    })),
    // slice 018a: every layout (themes are applied by the gallery), alignments, heading, background photo
    section: [
      ...(["1", "1-1", "2-1", "1-2", "1-1-1", "1-1-1-1"] as const).map((layout) => ({
        label: layout,
        block: sectionSample(t, layout, "start", false, layout === "2-1"),
      })),
      { label: "2-1, centred", block: sectionSample(t, "2-1", "center", false, false) },
      { label: "1-2, bottom", block: sectionSample(t, "1-2", "end", false, false) },
      { label: "background photo", block: sectionSample(t, "1-1", "center", true, true) },
    ],
    // slice 003
    figure: [{ label: "with caption", block: block("figure", { image: image(2, t.caption), caption: t.caption }) }],
    code: [
      {
        label: "python, highlighted line",
        block: block("code", {
          language: "python",
          filename: "hello.py",
          code: 'name = "Asha"\nprint(f"Hello, {name}")',
          highlight_lines: "2",
          highlight: [2],
          lines: [
            [
              { c: "v", t: "name" },
              { c: "", t: " " },
              { c: "o", t: "=" },
              { c: "", t: " " },
              { c: "s", t: '"Asha"' },
            ],
            [
              { c: "t", t: "print" },
              { c: "p", t: "(" },
              { c: "s", t: 'f"Hello, {name}"' },
              { c: "p", t: ")" },
              { c: "", t: "  " },
              { c: "c", t: "# greet" },
            ],
          ],
        }),
      },
    ],
    math: [
      {
        label: "display",
        block: block("math", { latex: String.raw`x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}`, caption: t.caption }),
      },
      { label: "invalid", block: block("math", { latex: String.raw`\frac{1}{`, caption: "" }) },
    ],
    table: [true, false].map((striped) => ({
      label: striped ? "striped, header row" : "plain, header column",
      block: block("table", {
        caption: t.caption,
        header_row: striped,
        first_col_header: !striped,
        striped,
        rows: TABLE,
      }),
    })),
    tabs: [
      {
        label: "2 tabs",
        block: block("tabs", {
          tabs: [t.feature[0]!, t.feature[1]!].map((title, i) => ({
            title,
            blocks: [{ type: "rich_text", id: `tab${i}`, value: { body: `<p>${t.paragraph}</p>`, options: OPTIONS } }],
          })) as BlockValue<"tabs">["tabs"],
        }),
      },
    ],
    downloads: [
      {
        label: "list",
        block: block("downloads", {
          heading: t.title,
          items: [
            { title: t.feature[0]!, url: "/dev/sample-1.svg", extension: "pdf", size_bytes: 245_760 },
            { title: t.feature[1]!, url: "/dev/sample-2.svg", extension: "docx", size_bytes: 2_516_582 },
          ],
        }),
      },
    ],
    course_carousel: (["s", "m", "l"] as const).map((card_size) => ({
      label: `cards ${card_size}`,
      block: block("course_carousel", {
        heading: t.title,
        source: "featured",
        subject: null,
        tag: null,
        courses: [],
        limit: 8,
        card_size,
        see_all: true,
        see_all_href: "/courses",
        cards: [0, 1, 2, 3].map((i) => sampleCourse(t, i)),
      }),
    })),
    article_list: (["grid", "list"] as const).map((layout) => ({
      label: layout,
      block: block("article_list", {
        heading: t.title,
        source: "latest",
        category: null,
        tag: null,
        articles: [],
        count: 3,
        layout,
        more_link: true,
        more_href: "/blog",
        cards: [0, 1, 2].map((i) => sampleArticle(t, i)),
      }),
    })),
    qa_highlights: [3, 4].map((count) => ({
      label: `${count} answers`,
      block: block("qa_highlights", {
        heading: t.title,
        source: "latest",
        questions: [],
        limit: count,
        see_all: true,
        see_all_href: "/answers",
        cards: Array.from({ length: count }, (_, i) => sampleQuestion(t, i)),
      }),
    })),
    upi_donation: [
      { label: "full", block: block("upi_donation", upiCard(t, "full", false)) },
      { label: "full, amounts prefilled", block: block("upi_donation", upiCard(t, "full", true)) },
      { label: "compact", block: block("upi_donation", upiCard(t, "compact", false)) },
      {
        label: "compact, no UPI ID",
        block: block("upi_donation", { ...upiCard(t, "compact", false), upi: null }),
      },
    ],
    goal_progress: [
      {
        label: "one goal",
        block: block("goal_progress", {
          card_style: "elevated",
          heading: t.title,
          goals: [sampleGoal(t, 0, 50000, 12500)],
        }),
      },
      {
        label: "two goals, one reached",
        block: block("goal_progress", {
          card_style: "elevated",
          heading: t.title,
          goals: [sampleGoal(t, 0, 50000, 12500), sampleGoal(t, 1, 20000, 24000)],
        }),
      },
    ],
    instructor_spotlight: [
      {
        label: "single",
        block: block("instructor_spotlight", {
          card_style: "elevated",
          variant: "single",
          heading: t.title,
          source: "all",
          instructors: [samplePerson(t, 0)],
        }),
      },
      {
        label: "grid",
        block: block("instructor_spotlight", {
          card_style: "elevated",
          variant: "grid",
          heading: t.title,
          source: "all",
          instructors: [0, 1, 2].map((i) => samplePerson(t, i)),
        }),
      },
    ],
    logo_strip: [
      {
        label: "logos, one linked",
        block: block("logo_strip", {
          heading: t.title,
          logos: [1, 2, 3].map((n) => ({
            image: image(n as 1 | 2 | 3, `${t.feature[n - 1]}`),
            alt: `${t.feature[n - 1]}`,
            url: n === 1 ? "https://example.com" : "",
          })),
        }),
      },
    ],
    supporters_wall: [
      {
        label: "three supporters",
        block: block("supporters_wall", {
          card_style: "elevated",
          heading: t.title,
          limit: 24,
          entries: [0, 1, 2].map((i) => ({
            name: `${t.person} ${i + 1}`,
            message: i === 1 ? "" : t.quote,
            month: `2026-${String(9 + i).padStart(2, "0")}`,
          })),
        }),
      },
    ],
    contact_map: [
      {
        label: "all contact routes",
        block: block("contact_map", {
          heading: "",
          show_hours: true,
          show_directions: true,
          institute: sampleInstitute(locale),
        }),
      },
      {
        label: "WhatsApp only, no hours",
        block: block("contact_map", {
          heading: t.title,
          show_hours: false,
          show_directions: false,
          institute: { ...sampleInstitute(locale), tel_href: null, directions_href: null },
        }),
      },
    ],
    institute_gallery: [
      {
        label: "three collections, filter",
        block: block("institute_gallery", {
          heading: "",
          count: 6,
          collections: [
            {
              kind: "photos",
              items: [1, 2, 3].map((n) => ({
                image: image(n as 1 | 2 | 3, t.feature[n - 1]!),
                caption: t.feature[n - 1]!,
              })),
            },
            {
              kind: "work",
              items: [1, 2, 3, 1].map((n, i) => ({
                image: image(n as 1 | 2 | 3, `${t.person} ${i + 1}`),
                caption: `${t.person} ${i + 1}`,
                program: i % 2 ? "animation" : "art",
                program_label: i % 2 ? "Basic animation" : "Sketching, painting and colour theory",
              })),
            },
            { kind: "films", items: [sampleFilm(t, 2)] },
          ],
          programs: [
            { key: "art", label: "Sketching, painting and colour theory", count: 2 },
            { key: "animation", label: "Basic animation", count: 2 },
          ],
          gallery_href: "/institute/gallery",
        }),
      },
      {
        label: "one collection",
        block: block("institute_gallery", {
          heading: t.title,
          count: 6,
          collections: [
            {
              kind: "photos",
              items: [1, 2].map((n) => ({ image: image(n as 1 | 2, t.feature[n - 1]!), caption: "" })),
            },
          ],
          programs: [],
          gallery_href: null,
        }),
      },
    ],
    path_showcase: (["cards", "stepper"] as const).map((variant) => ({
      label: variant,
      block: block("path_showcase", {
        heading: t.title,
        variant,
        paths: [{ ...samplePath(t), courses: [sampleCourse(t, 0), sampleCourse(t, 1)] }],
      }),
    })),
  };
  return samples;
}

const TABLE = [
  ["Course", "Lessons", "Length"],
  ["Algebra", "6", "1 h"],
  ["Python", "4", "45 min"],
];

type Text = (typeof TEXT)[keyof typeof TEXT];

function sampleGoal(t: Text, i: number, target: number, current: number) {
  return {
    title: t.feature[i % 3]!,
    description: t.subtitle,
    target_paise: target * 100,
    current_paise: current * 100,
    percent: Math.floor((current * 100) / target),
    reached: current >= target,
  };
}

function samplePerson(t: Text, i: number) {
  return { name: `${t.person} ${i + 1}`, title: t.role, bio: t.paragraph, photo: i === 2 ? null : image(1, "") };
}

// Dev-only sample contact (the partner institute's real data comes from the API).
function sampleInstitute(locale: Locale): Schemas["PartnerInstitute"] {
  return {
    name: locale === "hi" ? "श्रीजी ट्यूटोरियल्स" : "Shreeji Tutorials",
    address: locale === "hi" ? "बीएम70, न्यू कॉलोनी, डूंगरपुर, राजस्थान" : "BM70, New Colony, Dungarpur, Rajasthan",
    phone: "+91 90000 00000",
    whatsapp_href: "https://wa.me/910000000000?text=Hello",
    tel_href: "tel:+919000000000",
    directions_href: "https://www.google.com/maps/search/?api=1&query=Dungarpur",
    hours: { opens: "10:00", closes: "20:00", days: [1, 2, 3, 4, 5, 6] },
  };
}

function sampleFilm(t: Text, n: 1 | 2 | 3): BlockValue<"video"> {
  return {
    provider: "library",
    url: "",
    video_id: "",
    title: t.title,
    caption: t.subtitle,
    poster: image(n, ""),
    video: "demo-token",
    embed_url: "/embed/video/demo-token",
    duration_seconds: 754,
    aspect_ratio: 16 / 9,
    options: OPTIONS,
  };
}

// Dev-only sample UPI ID: the gallery never shows a real one.
const SAMPLE_UPI_QUERY = "pa=sample@upi&pn=Malay%20Online%20Classes&cu=INR&tn=Donation%20to%20Malay%20Online%20Classes";

function upiCard(t: Text, variant: "full" | "compact", prefill: boolean): Omit<BlockValue<"upi_donation">, "options"> {
  const link = `upi://pay?${SAMPLE_UPI_QUERY}`;
  return {
    variant,
    heading: t.title,
    appeal: t.paragraph,
    upi: {
      vpa: "sample@upi",
      payee_name: "Malay Online Classes",
      link,
      qr_text: link,
      prefill_amounts: prefill,
      apps: [
        { id: "gpay", link: `gpay://upi/pay?${SAMPLE_UPI_QUERY}` },
        { id: "phonepe", link: `phonepe://pay?${SAMPLE_UPI_QUERY}` },
        { id: "paytm", link: `paytmmp://pay?${SAMPLE_UPI_QUERY}` },
        { id: "other", link },
      ],
    },
    amounts: [100, 500, 1000].map((rupees) => ({ rupees, link: prefill ? `${link}&am=${rupees}.00` : null })),
    donate_href: "/donate",
    tell_us_href: "/donate/tell-us",
  };
}

function sampleCourse(t: Text, i: number): Schemas["CourseCard"] {
  return {
    key: `00000000-0000-4000-8000-0000000000${String(i).padStart(2, "0")}`,
    slug: `sample-${i}`,
    title: `${t.feature[i % 3]} ${i + 1}`,
    subtitle: t.subtitle,
    short_description: t.subtitle,
    format: (["text", "series", "masterclass"] as const)[i % 3]!,
    level: "beginner",
    content_language: "bilingual",
    cover: { ...image(((i % 3) + 1) as 1 | 2 | 3, ""), width: 1600, height: 900 },
    subject: { slug: "mathematics", name: t.eyebrow, colour: "navy", icon: "calculator" },
    instructors: [t.person],
    lesson_count: 6 + i,
    total_minutes: 45 + i * 30,
    featured: i === 0,
    path: "/courses",
    fallback: false,
    content_locale: "en",
    like_count: null,
  };
}

function sampleArticle(t: Text, i: number): Schemas["ArticleCard"] {
  return {
    key: `00000000-0000-4000-8000-0000000002${String(i).padStart(2, "0")}`,
    slug: `sample-article-${i}`,
    path: "/blog",
    title: `${t.feature[i % 3]} ${i + 1}`,
    dek: t.subtitle,
    cover: { ...image(((i % 3) + 1) as 1 | 2 | 3, ""), width: 1600, height: 900 },
    category: { slug: "study-tips", name: t.eyebrow },
    authors: [{ slug: "sample-author", name: t.person, photo: null }],
    published_at: "2026-11-01T10:00:00Z",
    reading_minutes: 4 + i,
    shown_language: i === 2 ? "hi" : "en",
    fallback: i === 2,
    like_count: null,
  };
}

function sampleQuestion(t: Text, i: number): Schemas["QuestionCard"] {
  return {
    key: `00000000-0000-4000-8000-0000000001${String(i).padStart(2, "0")}`,
    slug: `sample-question-${i}`,
    title: `${t.feature[i % 3]}?`,
    subject: { slug: "mathematics", name: t.eyebrow, colour: "navy", icon: "calculator" },
    tags: [],
    thumbnail: i % 2 ? null : { ...image(((i % 3) + 1) as 1 | 2 | 3, ""), width: 1600, height: 900 },
    duration_seconds: 185 + i * 40,
    published_at: "2026-11-01T10:00:00Z",
    like_count: i === 0 ? 31 : null,
    path: "/answers",
    fallback: false,
    content_locale: "en",
  };
}

function samplePath(t: Text): Schemas["PathCard"] {
  return {
    key: "00000000-0000-4000-8000-000000000099",
    slug: "sample-path",
    title: t.title,
    description: t.subtitle,
    cover: null,
    level: "all",
    course_count: 2,
    estimated_hours: 1.5,
    total_minutes: 90,
    path: "/paths",
    fallback: false,
    content_locale: "en",
  };
}

/** A Section with text, a callout and an image + text split in its columns (slice 018a). */
function sectionSample(
  t: Text,
  layout: BlockValue<"section">["layout"],
  align: BlockValue<"section">["align"],
  photo: boolean,
  heading: boolean,
): PageBlock {
  const count = layout.split("-").length;
  const nested = (i: number) =>
    i % 3 === 1
      ? {
          type: "callout",
          id: `s${i}`,
          value: { kind: "tip", title: "", body: `<p>${t.callout}</p>`, options: OPTIONS },
        }
      : i % 3 === 2
        ? {
            type: "figure",
            id: `s${i}`,
            value: { image: image(2, t.caption), caption: t.caption, options: OPTIONS },
          }
        : {
            type: "rich_text",
            id: `s${i}`,
            value: { body: `<h3>${t.feature[i % 3]}</h3><p>${t.paragraph}</p>`, options: OPTIONS },
          };
  return block("section", {
    heading: heading ? { eyebrow: t.eyebrow, title: t.title, subtitle: t.subtitle, align: "start" } : null,
    layout,
    align,
    background: photo ? image(1, "") : null,
    columns: Array.from({ length: count }, (_, i) => ({ blocks: [nested(i)] })) as BlockValue<"section">["columns"],
  });
}

/** Every block type with each of its variants (themes are applied by the gallery page). */
export function gallerySamples(locale: Locale): Record<BlockType, GallerySample[]> {
  const t = TEXT[locale];
  const samples = baseSamples(locale);
  const grid = samples.instructor_spotlight.find((s) => s.label === "grid")!;
  return {
    ...samples,
    // slice 018a: card styles (the samples above are "elevated", the standard look)
    feature_grid: [...samples.feature_grid, ...withCardStyles(samples.feature_grid[0]!)],
    testimonials: [...samples.testimonials, ...withCardStyles(samples.testimonials[1]!)],
    instructor_spotlight: [...samples.instructor_spotlight, ...withCardStyles(grid)],
    goal_progress: [...samples.goal_progress, ...withCardStyles(samples.goal_progress[1]!)],
    supporters_wall: [...samples.supporters_wall, ...withCardStyles(samples.supporters_wall[0]!)],
    button_row: (["solid", "outline", "ghost", "link"] as const).map((style) => ({
      label: style,
      block: block("button_row", {
        align: style === "ghost" ? "center" : "start",
        buttons: [
          { link: link(t.more, "/courses"), style, size: "sm", icon: "download" },
          { link: link(t.more, "/courses"), style, size: "md", icon: null },
          { link: link(t.more, "/courses"), style, size: "lg", icon: "arrow-right" },
        ],
      }),
    })),
  };
}

function withCardStyles(sample: GallerySample): GallerySample[] {
  return (["outlined", "plain"] as const).map((card_style) => ({
    label: `${sample.label}, ${card_style} cards`,
    block: { ...sample.block, value: { ...sample.block.value, card_style } } as PageBlock,
  }));
}
