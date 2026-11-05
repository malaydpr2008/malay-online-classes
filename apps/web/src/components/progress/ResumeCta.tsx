"use client";

import { ChevronRight } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "@/i18n/navigation";
import { useProgress } from "@/lib/progress/store";
import { fill, type ProgressLabels } from "./labels";

const CLASSES =
  "mt-6 inline-flex min-h-11 items-center gap-2 rounded-md bg-accent px-5 py-3 font-semibold text-on-accent shadow-sm hover:opacity-90";

/** The course's main button: Start learning, or Resume lesson X once there is progress (FR-013). */
export function ResumeCta({ href, labels, children }: { href: string; labels: ProgressLabels; children: ReactNode }) {
  const { resume } = useProgress();
  if (!resume) {
    return (
      <Link href={href} className={CLASSES}>
        {children}
      </Link>
    );
  }
  return (
    <Link href={resume.path} className={CLASSES}>
      {fill(labels.resumeLesson, { lesson: resume.title })}
      <ChevronRight aria-hidden="true" className="size-4 rtl:rotate-180" />
    </Link>
  );
}
