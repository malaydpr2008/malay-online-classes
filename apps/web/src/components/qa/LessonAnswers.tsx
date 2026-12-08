import { CircleHelp } from "lucide-react";
import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import type { Schemas } from "@moc/api-client";
import { cardClasses } from "@/components/ui/card";

type Item = Schemas["LessonQuestion"];

/**
 * "Answers about this topic" under a lesson (slice 010 US5, FR-021): up to three answered Questions the
 * API judged close to the lesson. Server markup in the cached page; nothing renders when the list is empty.
 */
export function LessonAnswers({ items }: { items: Item[] }) {
  const t = useTranslations("qa");
  if (items.length === 0) return null;
  return (
    <section aria-labelledby="lesson-answers-title" className={cardClasses({ className: "mt-10 p-5" })}>
      <h2 id="lesson-answers-title" className="text-lg font-semibold text-text">
        {t("lessonAnswers")}
      </h2>
      <ul className="mt-3 space-y-2">
        {items.map((item) => (
          <li key={item.key} lang={item.fallback ? item.content_locale : undefined}>
            <Link
              href={item.path}
              prefetch={false}
              className="inline-flex items-start gap-2 text-text underline-offset-4 hover:underline"
            >
              <CircleHelp aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-muted" />
              <span>
                {item.title}
                {item.context && <span className="ms-2 text-sm text-muted">{item.context}</span>}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
