"use client";

import { CourseProgressLayer } from "./CourseProgressLayer";
import type { ProgressLabels } from "./labels";
import { LessonTracker } from "./LessonTracker";
import { NextCountdown } from "./NextCountdown";
import { SignInNote } from "./SignInNote";

/** The parts of a lesson page that have no place of their own in the layout. */
export function LessonIsland({
  courseKey,
  lessonKey,
  kind,
  duration,
  autoCompleteAt,
  nextPath,
  labels,
}: {
  courseKey: string;
  lessonKey: string;
  kind: string;
  duration: number | null;
  autoCompleteAt: number | null;
  nextPath: string | null;
  labels: ProgressLabels;
}) {
  return (
    <>
      <CourseProgressLayer courseKey={courseKey} lessonKey={lessonKey} />
      <LessonTracker lessonKey={lessonKey} kind={kind} duration={duration} autoCompleteAt={autoCompleteAt} />
      {nextPath && kind === "video" && <NextCountdown nextPath={nextPath} labels={labels} />}
      <SignInNote labels={labels} />
    </>
  );
}
