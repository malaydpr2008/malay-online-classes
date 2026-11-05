"use client";

import { ChevronRight } from "lucide-react";
import { useLocale } from "next-intl";
import { type ReactNode, useEffect, useState } from "react";
import { Link } from "@/i18n/navigation";
import { fetchLearningPath } from "@/lib/progress/api";

const CLASSES =
  "mt-6 inline-flex min-h-11 items-center gap-2 rounded-md bg-accent px-5 py-3 font-semibold text-on-accent shadow-sm hover:opacity-90";

/**
 * The path's main button: Start, or Continue path once a Learner has progress (FR-024). The course
 * cards below get their rings from the shell script. Visitors see the page as it is.
 */
export function PathCta({
  pathKey,
  href,
  continueLabel,
  children,
}: {
  pathKey: string;
  href: string;
  continueLabel: string;
  children: ReactNode;
}) {
  const locale = useLocale();
  const [next, setNext] = useState<string | null>(null);

  useEffect(() => {
    let current = true;
    void (window as unknown as { mocSession?: Promise<unknown> }).mocSession?.then(async (user) => {
      if (!user) return;
      const path = await fetchLearningPath(pathKey, locale).catch(() => null);
      const started = path?.courses.some((step) => step.progress.status !== "not_started");
      if (current && started && path?.next_course) setNext(path.next_course.path);
    });
    return () => {
      current = false;
    };
  }, [pathKey, locale]);

  if (!next) {
    return (
      <Link href={href} className={CLASSES}>
        {children}
      </Link>
    );
  }
  return (
    <Link href={next} className={CLASSES}>
      {continueLabel}
      <ChevronRight aria-hidden="true" className="size-4 rtl:rotate-180" />
    </Link>
  );
}
