"use client";

import { useProgress } from "@/lib/progress/store";
import { fill, type ProgressLabels } from "./labels";

/** "3 of 10 lessons complete", in a slot of fixed height. The page's lessons are the public ones. */
export function CourseProgressLine({
  lessonKeys,
  labels,
  className = "",
}: {
  lessonKeys: string[];
  labels: ProgressLabels;
  className?: string;
}) {
  const { lessons } = useProgress();
  const completed = lessonKeys.filter((key) => lessons[key]?.completed_at).length;
  return (
    <p data-testid="course-progress" className={`min-h-5 text-sm text-muted ${className}`}>
      {completed > 0 ? fill(labels.progress, { completed, total: lessonKeys.length }) : ""}
    </p>
  );
}
