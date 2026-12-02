import { useTranslations } from "next-intl";
import { cardClasses } from "@/components/ui/card";
import { SectionHeading } from "@/components/ui/section-heading";

/**
 * The "Continue learning" row (FR-022, research R9): hidden, with one prototype card. The shell script
 * fills it for a signed-in Learner (`data-enhance`), so the page stays cacheable and adds no client code.
 * The list's content belongs to the script: React doesn't look inside `dangerouslySetInnerHTML`.
 */
export function ContinueRow({ heading, id }: { heading?: string; id: string }) {
  const t = useTranslations("learning");
  const tCourse = useTranslations("course");
  return (
    <section
      hidden
      suppressHydrationWarning
      data-enhance="continue-learning"
      data-testid="continue-learning"
      data-next-label={t("nextLesson", { lesson: "{lesson}" })}
      data-progress-label={tCourse("percentComplete", { percent: "{percent}" })}
      aria-labelledby={id}
      className="continue-row"
    >
      <SectionHeading id={id} title={heading || t("continueLearning")} className="mb-6" />
      <ul hidden data-continue-prototype="">
        <li className="w-72 shrink-0 snap-start">
          <a
            data-slot="link"
            href="#main"
            className={cardClasses({
              variant: "interactive",
              className: "flex h-full flex-col overflow-hidden focus-visible:ring-2 focus-visible:ring-focus",
            })}
          >
            {/* eslint-disable-next-line @next/next/no-img-element -- filled by the shell script; decorative */}
            <img
              data-slot="cover"
              alt=""
              width={288}
              height={162}
              className="aspect-video w-full bg-surface-2 object-cover"
            />
            <span className="flex flex-1 flex-col gap-1 p-4">
              <span data-slot="title" className="font-semibold" />
              <span data-slot="next" className="text-sm text-muted" />
              <span data-slot="percent" className="mt-auto pt-1 text-xs text-muted" />
              <span className="block h-2 overflow-hidden rounded-full bg-surface-2">
                <span data-slot="bar" className="block h-full rounded-full bg-success" />
              </span>
            </span>
          </a>
        </li>
      </ul>
      <ul
        data-continue-list=""
        suppressHydrationWarning
        dangerouslySetInnerHTML={{ __html: "" }}
        className="flex snap-x gap-4 overflow-x-auto pb-2"
      />
    </section>
  );
}
