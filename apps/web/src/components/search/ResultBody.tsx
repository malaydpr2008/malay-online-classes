import { CircleHelp, FileText, Library, Newspaper, Route } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import type { SearchResult } from "@/lib/search/api";

// Never an icon the shell's client components use (BookOpen, MessageCircleQuestion, X…): a shared icon
// becomes its own module in the shell chunk and costs every page bytes (slice 010, measured +65 B).
const ICONS = { course: Library, lesson: FileText, question: CircleHelp, path: Route, article: Newspaper } as const;

/**
 * One result's thumbnail, title and context line (slice 010, FR-006). Plain markup without hooks other
 * than translations, so the server results page and the dialog's options share it.
 */
export function ResultBody({ result }: { result: SearchResult }) {
  const t = useTranslations("search");
  // a fallback row is in the other language (an English course for a Hindi reader, a one-language article)
  const other = useLocale() === "hi" ? "en" : "hi";
  const Icon = ICONS[result.kind];
  const context =
    result.kind === "lesson" && result.context ? t("lessonIn", { course: result.context }) : result.context;
  return (
    <span className="flex min-w-0 items-center gap-3" lang={result.fallback ? other : undefined}>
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
        <span className="line-clamp-2 font-medium text-text">{result.title}</span>
        {context && <span className="block truncate text-sm text-muted">{context}</span>}
      </span>
      {result.fallback && (
        <span className="ms-auto shrink-0 rounded bg-surface-2 px-1.5 py-0.5 text-xs text-muted">
          {t(other === "en" ? "englishOnly" : "hindiOnly")}
        </span>
      )}
    </span>
  );
}
