"use client";

import { useLocale } from "next-intl";
import { useEffect } from "react";
import { loadCourse, type ResumeLink, useProgress } from "@/lib/progress/store";

/**
 * Loads the course's progress and marks completed lessons in the server-rendered curriculum
 * (`data-done` shows the tick, research R10). Renders nothing, so nothing moves.
 */
export function CourseProgressLayer({
  courseKey,
  lessonKey,
  readingOrder,
}: {
  courseKey: string;
  lessonKey?: string;
  /** the course page: lets it work out a Visitor's next lesson on the device */
  readingOrder?: ResumeLink[];
}) {
  const locale = useLocale();
  const { lessons } = useProgress();

  useEffect(() => {
    void loadCourse(courseKey, locale, readingOrder);
  }, [courseKey, lessonKey, locale, readingOrder]);

  useEffect(() => {
    document.querySelectorAll<HTMLElement>("[data-lesson-key]").forEach((row) => {
      row.toggleAttribute("data-done", Boolean(lessons[row.dataset.lessonKey ?? ""]?.completed_at));
    });
  }, [lessons]);

  return null;
}
