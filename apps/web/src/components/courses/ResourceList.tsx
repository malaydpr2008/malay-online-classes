import { Download } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import type { DocumentRef } from "@/lib/courses";
import { formatFileSize } from "./format";

/** Document cards with type and size (block 22 and course/lesson downloads). */
export function ResourceList({ items }: { items: DocumentRef[] }) {
  const t = useTranslations("course");
  const locale = useLocale();
  if (!items.length) return null;
  return (
    <ul className="grid gap-3 sm:grid-cols-2">
      {items.map((item) => (
        <li key={item.url}>
          <a
            href={item.url}
            download
            className="flex min-h-11 items-center gap-3 rounded-lg border border-border bg-surface p-4 text-text hover:bg-surface-2"
          >
            <Download aria-hidden="true" className="size-5 shrink-0 text-accent" />
            <span className="flex-1">
              <span className="block font-medium">{item.title}</span>
              <span className="block text-sm text-muted">
                <span className="sr-only">{t("download")}: </span>
                {t("fileInfo", {
                  extension: item.extension.toUpperCase(),
                  size: formatFileSize(item.size_bytes, locale),
                })}
              </span>
            </span>
          </a>
        </li>
      ))}
    </ul>
  );
}
