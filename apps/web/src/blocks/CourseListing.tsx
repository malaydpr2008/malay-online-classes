import { useTranslations } from "next-intl";
import { CourseCard } from "@/components/courses/CourseCard";
import { PathCard } from "@/components/courses/PathCard";
import { Link } from "@/i18n/navigation";
import type { BlockProps } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";
import { buttonClasses } from "@/components/ui/button";

const CARD_WIDTH = { s: "w-60", m: "w-72", l: "w-96 max-w-[85vw]" } as const;

/**
 * #6 Course carousel — a scroll-snap row (no JS, research R14). Cards come resolved from the API
 * (public courses only, in the page's language); an empty source renders nothing (US5-6).
 */
export function CourseCarousel({ value }: BlockProps<"course_carousel">) {
  const t = useTranslations("blocks.carousel");
  if (!value.cards.length) return null;
  return (
    <div>
      {(value.heading || value.see_all_href) && (
        <SectionHeading
          className="mb-6"
          title={value.heading}
          action={
            value.see_all_href && (
              <Link href={value.see_all_href} className={buttonClasses({ variant: "link" })}>
                {t("seeAll")}
              </Link>
            )
          }
        />
      )}
      <ul
        aria-label={value.heading || t("label")}
        className="-mx-4 flex snap-x snap-mandatory gap-4 overflow-x-auto scroll-smooth px-4 pb-3 motion-reduce:scroll-auto"
      >
        {value.cards.map((course) => (
          <li key={course.slug} className={`${CARD_WIDTH[value.card_size]} shrink-0 snap-start`}>
            <CourseCard course={course} size={value.card_size} />
          </li>
        ))}
      </ul>
    </div>
  );
}

/** #7 Learning-path showcase — cards, or a stepper of each path's courses. */
export function PathShowcase({ value }: BlockProps<"path_showcase">) {
  const t = useTranslations("blocks.paths");
  if (!value.paths.length) return null;
  return (
    <div>
      {value.heading && <SectionHeading title={value.heading} className="mb-8" />}
      {value.variant === "cards" ? (
        <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {value.paths.map((path) => (
            <li key={path.slug}>
              <PathCard path={path} />
            </li>
          ))}
        </ul>
      ) : (
        <div className="space-y-10">
          {value.paths.map((path) => (
            <section key={path.slug} aria-label={path.title}>
              <h3 className="text-xl font-semibold text-text">
                <Link href={path.path} className="underline-offset-4 hover:underline">
                  {path.title}
                </Link>
              </h3>
              <ol className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {path.courses.map((course, index) => (
                  <li key={course.slug}>
                    <p className="mb-2 text-sm font-semibold text-muted">{t("step", { number: index + 1 })}</p>
                    <CourseCard course={course} />
                  </li>
                ))}
              </ol>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
