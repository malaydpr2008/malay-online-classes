import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import type { BlockProps, BlockValue } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";

type GalleryItem = BlockValue<"gallery">["items"][number];
/** `program` (block #36's student work, slice 017) marks the item for the CSS program filter. */
export type LightboxItem = GalleryItem & { image: NonNullable<GalleryItem["image"]>; program?: string | null };
type Item = LightboxItem;

const navButton = "grid size-11 place-items-center rounded-full bg-surface/90 text-text shadow-md hover:bg-surface";

/**
 * Lightbox variant with the native popover API: buttons open, step through and close the images,
 * Esc and clicking outside close, and no JavaScript ships (a client island would be bundled into the
 * entry chunk of every CMS page, including the home page). Images load only when opened.
 * Previous/Next would nest popovers (Esc closes only the top one): the shell script swaps them instead
 * (`[data-step]`, enhance-script.ts); without JavaScript the buttons still work, just stacked.
 */
export function Lightbox({ items, prefix }: { items: Item[]; prefix: string }) {
  const t = useTranslations("blocks.gallery");
  const total = items.length;
  const popoverId = (i: number) => `${prefix}-${((i % total) + total) % total}`;
  return (
    <>
      <ul className="grid grid-cols-2 gap-3 md:grid-cols-3">
        {items.map((item, i) => (
          <li key={i} data-program={item.program === undefined ? undefined : (item.program ?? "")}>
            <button
              type="button"
              popoverTarget={popoverId(i)}
              aria-label={`${t("open", { index: i + 1, total })}${item.image.alt ? `: ${item.image.alt}` : ""}`}
              className="block w-full overflow-hidden rounded-lg"
            >
              <Picture
                image={{ ...item.image, alt: "" }}
                sizes="(min-width: 768px) 33vw, 50vw"
                className="aspect-[4/3] w-full object-cover transition-transform duration-[var(--duration-base)] hover:scale-105"
              />
            </button>
          </li>
        ))}
      </ul>
      {items.map((item, i) => (
        <div
          key={i}
          id={popoverId(i)}
          popover="auto"
          role="dialog"
          aria-label={item.image.alt || item.caption || t("counter", { index: i + 1, total })}
          className="m-auto max-h-[92dvh] w-[min(64rem,94vw)] rounded-xl bg-surface p-0 text-text shadow-lg backdrop:bg-overlay/80"
        >
          <figure className="relative">
            <Picture image={item.image} sizes="94vw" className="max-h-[80dvh] w-full object-contain" />
            <figcaption className="flex items-center justify-between gap-4 px-4 py-3 text-sm text-muted">
              <span>{item.caption}</span>
              <span>{t("counter", { index: i + 1, total })}</span>
            </figcaption>
            {total > 1 && (
              <div className="absolute inset-x-2 top-1/2 flex -translate-y-1/2 justify-between">
                <button
                  type="button"
                  popoverTarget={popoverId(i - 1)}
                  popoverTargetAction="show"
                  data-step="previous"
                  aria-label={t("previous")}
                  className={navButton}
                >
                  <ChevronLeft aria-hidden="true" className="size-6" />
                </button>
                <button
                  type="button"
                  popoverTarget={popoverId(i + 1)}
                  popoverTargetAction="show"
                  data-step="next"
                  aria-label={t("next")}
                  className={navButton}
                >
                  <ChevronRight aria-hidden="true" className="size-6" />
                </button>
              </div>
            )}
            <button
              type="button"
              popoverTarget={popoverId(i)}
              popoverTargetAction="hide"
              aria-label={t("close")}
              className={`absolute end-2 top-2 ${navButton}`}
            >
              <X aria-hidden="true" className="size-5" />
            </button>
          </figure>
        </div>
      ))}
    </>
  );
}

/** #13 Gallery — grid, masonry, or a native (popover) lightbox. Server-rendered, no client code. */
export function Gallery({ value, id }: BlockProps<"gallery">) {
  const items = value.items.filter((item): item is Item => item.image !== null);
  return (
    <div>
      {value.heading && <SectionHeading title={value.heading} className="mb-8" />}
      {value.variant === "lightbox" ? (
        <Lightbox items={items} prefix={`lightbox-${id.replace(/[^\w-]/g, "-")}`} />
      ) : (
        <ul
          className={
            value.variant === "masonry" ? "columns-2 gap-3 md:columns-3" : "grid grid-cols-2 gap-3 md:grid-cols-3"
          }
        >
          {items.map((item, i) => (
            <li key={i} className={value.variant === "masonry" ? "mb-3 break-inside-avoid" : ""}>
              <figure>
                <Picture
                  image={item.image}
                  sizes="(min-width: 768px) 33vw, 50vw"
                  className={`w-full rounded-lg ${value.variant === "grid" ? "aspect-[4/3] object-cover" : ""}`}
                />
                {item.caption && <figcaption className="mt-2 text-sm text-muted">{item.caption}</figcaption>}
              </figure>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
