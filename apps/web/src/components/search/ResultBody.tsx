import { BookOpen, FileText, MessageCircleQuestion, Route } from "lucide-react";
import { useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import type { SearchResult } from "@/lib/search/api";

const ICONS = { course: BookOpen, lesson: FileText, question: MessageCircleQuestion, path: Route } as const;

/**
 * One result's thumbnail, title and context line (slice 010, FR-006). Plain markup without hooks other
 * than translations, so the server results page and the dialog's options share it.
 */
export function ResultBody({ result }: { result: SearchResult }) {
  const t = useTranslations("search");
  const Icon = ICONS[result.kind];
  const context =
    result.kind === "lesson" && result.context ? t("lessonIn", { course: result.context }) : result.context;
  return (
    <span className="flex min-w-0 items-center gap-3" lang={result.fallback ? "en" : undefined}>
      <span
        aria-hidden="true"
        className="flex aspect-video w-16 shrink-0 items-center justify-center overflow-hidden rounded bg-surface-2 text-muted"
      >
        {result.thumbnail ? (
          <Picture image={{ ...result.thumbnail, alt: "" }} sizes="64px" className="size-full object-cover" />
        ) : (
          <Icon className="size-5" />
        )}
      </span>
      <span className="min-w-0">
        <span className="block truncate font-medium text-text">{result.title}</span>
        {context && <span className="block truncate text-sm text-muted">{context}</span>}
      </span>
      {result.fallback && (
        <span className="ms-auto shrink-0 rounded bg-surface-2 px-1.5 py-0.5 text-xs text-muted">
          {t("englishOnly")}
        </span>
      )}
    </span>
  );
}
