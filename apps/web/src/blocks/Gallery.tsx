import { useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import { GalleryLightbox } from "./islands/GalleryLightbox";
import type { BlockProps } from "./types";

const PLACEHOLDERS = { index: "{index}", total: "{total}" };

/** #13 Gallery — grid and masonry are server-only; the lightbox variant is a small client island. */
export function Gallery({ value }: BlockProps<"gallery">) {
  const t = useTranslations("blocks.gallery");
  const items = value.items.filter((item) => item.image !== null);
  return (
    <div>
      {value.heading && <h2 className="mb-8 text-3xl font-bold text-text md:text-4xl">{value.heading}</h2>}
      {value.variant === "lightbox" ? (
        <GalleryLightbox
          items={items.map((item) => ({ image: item.image!, caption: item.caption }))}
          labels={{
            // templates for the island: placeholders are passed through as literal tokens
            // (messages are precompiled, so t.raw() is not a string)
            open: t("open", PLACEHOLDERS),
            close: t("close"),
            previous: t("previous"),
            next: t("next"),
            counter: t("counter", PLACEHOLDERS),
          }}
        />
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
                  image={item.image!}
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
