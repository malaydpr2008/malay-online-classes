import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import { buttonClasses } from "@/components/ui/button";
import { Radio } from "@/components/ui/choice";
import { SectionHeading } from "@/components/ui/section-heading";
import { Lightbox, type LightboxItem } from "./Gallery";
import { domId } from "./tabs-script";
import type { BlockProps, BlockValue } from "./types";
import { VideoEmbed } from "./VideoEmbed";

type Value = BlockProps<"institute_gallery">["value"];
type Collection = Value["collections"][number];
type Film = BlockValue<"video">;

const TITLE = { photos: "photos", work: "work", films: "films" } as const;

function withImage<T extends { image: LightboxItem["image"] | null }>(
  items: T[],
): (T & { image: LightboxItem["image"] })[] {
  return items.filter((item): item is T & { image: LightboxItem["image"] } => item.image !== null);
}

/** Student work's program filter: radios plus static CSS in globals.css (research R5), no script. */
function ProgramFilter({ name, programs, total }: { name: string; programs: Value["programs"]; total: number }) {
  const t = useTranslations("blocks.instituteGallery");
  return (
    <fieldset className="mb-6">
      <legend className="mb-3 text-sm font-semibold text-text">{t("filter")}</legend>
      <div className="flex flex-wrap gap-x-6 gap-y-2">
        <Radio name={name} value="all" defaultChecked label={`${t("all")} (${total})`} />
        {programs.map((program) => (
          <Radio key={program.key} name={name} value={program.key} label={`${program.label} (${program.count})`} />
        ))}
      </div>
    </fieldset>
  );
}

function Panel({
  collection,
  value,
  prefix,
  locale,
}: {
  collection: Collection;
  value: Value;
  prefix: string;
  locale: BlockProps<"institute_gallery">["locale"];
}) {
  if (collection.kind === "films") {
    return (
      <ul className="grid gap-8 md:grid-cols-2">
        {collection.items.map((film: Film, i) => (
          <li key={i}>
            <VideoEmbed value={film} id={`${prefix}-film-${i}`} index={1} locale={locale} />
          </li>
        ))}
      </ul>
    );
  }
  const items: LightboxItem[] =
    collection.kind === "work"
      ? withImage(collection.items).map((item) => ({ image: item.image, caption: item.caption, program: item.program }))
      : withImage(collection.items).map((item) => ({ image: item.image, caption: item.caption }));
  const filtered = collection.kind === "work" && value.programs.length >= 2;
  return (
    <div data-gallery-filter={filtered ? "" : undefined}>
      {filtered && <ProgramFilter name={`${prefix}-program`} programs={value.programs} total={items.length} />}
      <Lightbox items={items} prefix={`${prefix}-${collection.kind}`} />
    </div>
  );
}

/**
 * #36 Institute gallery (slice 017, contracts/blocks.md): institute photos, student work with a
 * program filter, and films that load only when played. The collections come from the live
 * `/institute/gallery` page; nothing renders while it has none. Server-only: tabs and films reuse the
 * shell script's `tabs` and `video` handlers, the filter is CSS. Without JavaScript the panels stack.
 */
export function InstituteGallery({ value, id, locale }: BlockProps<"institute_gallery">) {
  const t = useTranslations("blocks.instituteGallery");
  const collections = value.collections;
  if (collections.length === 0) return null;
  const prefix = `institute-gallery-${domId(id)}`;
  const action = value.gallery_href ? (
    <Link href={value.gallery_href} prefetch={false} className={buttonClasses({ variant: "outline" })}>
      {t("fullGallery")}
    </Link>
  ) : undefined;
  // on the gallery page itself (no "See full gallery") the page title already says "Gallery"
  const title = value.heading || (value.gallery_href ? t("heading") : "");
  const heading = title || action ? <SectionHeading title={title} action={action} className="mb-8" /> : null;

  if (collections.length === 1) {
    const only = collections[0]!;
    return (
      <div data-ui="institute-gallery">
        {heading}
        <h3 className="mb-6 text-xl font-semibold text-text">{t(TITLE[only.kind])}</h3>
        <Panel collection={only} value={value} prefix={prefix} locale={locale} />
      </div>
    );
  }
  return (
    <div data-ui="institute-gallery">
      {heading}
      <div id={prefix} data-enhance="tabs" data-tab-count={collections.length}>
        <div
          data-tablist=""
          hidden
          suppressHydrationWarning
          aria-label={t("tabs")}
          className="mb-6 flex flex-wrap gap-1 border-b border-border"
        >
          {collections.map((collection, i) => (
            <button
              key={collection.kind}
              type="button"
              data-tab={`${prefix}-${i}`}
              suppressHydrationWarning
              className="lesson-tab"
            >
              {t(TITLE[collection.kind])}
            </button>
          ))}
        </div>
        <div className="space-y-10">
          {collections.map((collection, i) => (
            <section
              key={collection.kind}
              id={`${prefix}-${i}`}
              data-tab-panel=""
              suppressHydrationWarning
              className="space-y-6"
            >
              <h3 data-tab-title="" suppressHydrationWarning className="text-xl font-semibold text-text">
                {t(TITLE[collection.kind])}
              </h3>
              <Panel collection={collection} value={value} prefix={prefix} locale={locale} />
            </section>
          ))}
        </div>
      </div>
    </div>
  );
}
