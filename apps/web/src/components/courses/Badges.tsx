import { FileText, Layers, PlayCircle } from "lucide-react";
import { useTranslations } from "next-intl";
import type { CourseCard } from "@/lib/courses";

const FORMAT_ICON = { series: Layers, masterclass: PlayCircle, text: FileText } as const;

export function FormatBadge({ format, className = "" }: { format: CourseCard["format"]; className?: string }) {
  const t = useTranslations("course.format");
  const Icon = FORMAT_ICON[format];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full bg-primary px-2.5 py-1 text-xs font-semibold text-on-primary ${className}`.trim()}
    >
      <Icon aria-hidden="true" className="size-3.5" />
      {t(format)}
    </span>
  );
}

export function MetaBadge({ children }: { children: React.ReactNode }) {
  return (
    <span className="inline-flex items-center rounded-full border border-border bg-surface px-2.5 py-1 text-xs font-medium text-text">
      {children}
    </span>
  );
}

export function LevelBadge({ level }: { level: CourseCard["level"] }) {
  const t = useTranslations("course.level");
  return <MetaBadge>{t(level)}</MetaBadge>;
}

export function LanguageBadge({ language }: { language: CourseCard["content_language"] }) {
  const t = useTranslations("course.language");
  return <MetaBadge>{t(language)}</MetaBadge>;
}
