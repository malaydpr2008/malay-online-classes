import { useTranslations } from "next-intl";
import { QuestionCard } from "@/components/qa/QuestionCard";
import { Link } from "@/i18n/navigation";
import type { BlockProps } from "./types";

/**
 * #8 Q&A highlights (007 research R12): 3–6 video answers as cards, newest or chosen. Cards come
 * resolved from the API (public Questions only, in the page's language); none renders nothing.
 * A server component with no client code (home JS budget).
 */
export function QaHighlights({ value }: BlockProps<"qa_highlights">) {
  const t = useTranslations("blocks.qa");
  if (!value.cards.length) return null;
  return (
    <div>
      {(value.heading || value.see_all_href) && (
        <div className="mb-4 flex items-baseline justify-between gap-4">
          {value.heading && <h2 className="text-2xl font-bold text-text md:text-3xl">{value.heading}</h2>}
          {value.see_all_href && (
            <Link href={value.see_all_href} className="shrink-0 text-sm font-semibold underline underline-offset-4">
              {t("seeAll")}
            </Link>
          )}
        </div>
      )}
      <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {value.cards.map((question) => (
          <li key={question.slug}>
            <QuestionCard question={question} />
          </li>
        ))}
      </ul>
    </div>
  );
}
