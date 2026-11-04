"use client";

import { useLocale } from "next-intl";
import { useEffect } from "react";
import { loadCourse, useProgress } from "@/lib/progress/store";

/**
 * Loads the course's progress and marks completed lessons in the server-rendered curriculum
 * (`data-done` shows the tick, research R10). Renders nothing, so nothing moves.
 */
export function CourseProgressLayer({ courseKey, lessonKey }: { courseKey: string; lessonKey?: string }) {
  const locale = useLocale();
  const { lessons } = useProgress();

  useEffect(() => {
    void loadCourse(courseKey, locale);
  }, [courseKey, lessonKey, locale]);

  useEffect(() => {
    document.querySelectorAll<HTMLElement>("[data-lesson-key]").forEach((row) => {
      row.toggleAttribute("data-done", Boolean(lessons[row.dataset.lessonKey ?? ""]?.completed_at));
    });
  }, [lessons]);

  return null;
}
