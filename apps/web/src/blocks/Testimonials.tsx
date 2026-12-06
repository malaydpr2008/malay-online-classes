import { useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import type { BlockProps, BlockValue } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";
import { cardClasses } from "@/components/ui/card";
import { CARD_VARIANT } from "./card-style";

type Item = BlockValue<"testimonials">["items"][number];

type CardStyle = BlockValue<"testimonials">["card_style"];

function Card({ item, style, large = false }: { item: Item; style: CardStyle; large?: boolean }) {
  return (
    <figure className={cardClasses({ variant: CARD_VARIANT[style], className: "flex h-full flex-col p-6" })}>
      <blockquote className={`flex-1 ${large ? "text-xl md:text-2xl" : "text-base"} text-text`}>
        <p>“{item.quote}”</p>
      </blockquote>
      <figcaption className="mt-5 flex items-center gap-3">
        {item.photo && <Picture image={item.photo} sizes="48px" className="size-12 rounded-full object-cover" />}
        <span>
          <span className="block font-semibold text-text">{item.name}</span>
          {item.role && <span className="block text-sm text-muted">{item.role}</span>}
        </span>
      </figcaption>
    </figure>
  );
}

/** #10 Testimonials — carousel (CSS scroll-snap, keyboard-scrollable region), masonry wall or single quote. */
export function Testimonials({ value }: BlockProps<"testimonials">) {
  const t = useTranslations("blocks.testimonials");
  if (value.items.length === 0) return null;
  return (
    <div>
      {value.heading && <SectionHeading title={value.heading} className="mb-8" />}
      {value.variant === "single" && (
        <div className="mx-auto max-w-3xl">
          <Card item={value.items[0]!} style={value.card_style} large />
        </div>
      )}
      {value.variant === "masonry" && (
        <ul className="columns-1 gap-4 sm:columns-2 lg:columns-3">
          {value.items.map((item, i) => (
            <li key={i} className="mb-4 break-inside-avoid">
              <Card item={item} style={value.card_style} />
            </li>
          ))}
        </ul>
      )}
      {value.variant === "carousel" && (
        <div
          role="region"
          aria-label={t("region")}
          // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- a scrollable region must be focusable (WCAG 2.1.1)
          tabIndex={0}
          className="-mx-4 snap-x snap-mandatory overflow-x-auto px-4 pb-4 sm:mx-0 sm:px-0"
        >
          <ul className="flex gap-4">
            {value.items.map((item, i) => (
              <li key={i} className="shrink-0 basis-[85%] snap-start sm:basis-[45%] lg:basis-[32%]">
                <Card item={item} style={value.card_style} />
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
