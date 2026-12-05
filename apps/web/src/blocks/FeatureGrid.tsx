import { useTranslations } from "next-intl";
import { CmsLink } from "@/components/cms/CmsLink";
import { Picture } from "@/components/cms/Picture";
import { FEATURE_ICONS } from "./icons";
import type { BlockProps } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";
import { cardClasses } from "@/components/ui/card";
import { CARD_VARIANT } from "./card-style";

const COLUMNS = { "2": "md:grid-cols-2", "3": "md:grid-cols-3", "4": "sm:grid-cols-2 lg:grid-cols-4" } as const;

/** #4 Feature grid — icon, image or numbered cards. */
export function FeatureGrid({ value }: BlockProps<"feature_grid">) {
  const t = useTranslations("blocks");
  // cards sit one level below the grid's heading; a group heading (h3, slice 017) is one size smaller
  const level = value.heading_level === "h3" ? 3 : 2;
  const ItemHeading = !value.heading ? "h2" : level === 3 ? "h4" : "h3";
  return (
    <div>
      {value.heading && (
        <SectionHeading title={value.heading} level={level} className={level === 3 ? "mb-6" : "mb-8"} />
      )}
      <ul className={`grid gap-4 ${COLUMNS[value.columns]}`}>
        {value.items.map((item, i) => {
          const Icon = item.icon ? FEATURE_ICONS[item.icon] : undefined;
          return (
            <li
              key={i}
              className={cardClasses({ variant: CARD_VARIANT[value.card_style], className: "flex flex-col p-6" })}
            >
              {value.style === "image" && item.image && (
                <Picture
                  image={item.image}
                  sizes="(min-width: 1024px) 25vw, (min-width: 768px) 33vw, 100vw"
                  className="mb-4 w-full rounded-md"
                />
              )}
              {value.style === "icon" && Icon && (
                <span className="grid size-11 place-items-center rounded-md bg-accent-soft text-text">
                  <Icon aria-hidden="true" className="size-5" />
                </span>
              )}
              {value.style === "numbered" && (
                <span
                  aria-hidden="true"
                  className="grid size-11 place-items-center rounded-full bg-primary text-lg font-bold text-on-primary"
                >
                  {i + 1}
                </span>
              )}
              <ItemHeading className={`${value.style === "image" ? "" : "mt-4"} text-lg font-semibold text-text`}>
                {value.style === "numbered" && <span className="sr-only">{i + 1}. </span>}
                {item.title}
              </ItemHeading>
              {item.body && <p className="mt-2 text-sm text-muted">{item.body}</p>}
              {item.link && (
                <CmsLink
                  link={item.link}
                  className="mt-4 inline-flex min-h-11 items-center text-sm font-semibold text-text underline decoration-accent decoration-2 underline-offset-4"
                >
                  {item.link.label || t("learnMore")}
                </CmsLink>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
