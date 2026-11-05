/**
 * The page's progress for one course, shared by the route-local progress components (they sit in
 * different parts of a server-rendered page, so a small external store instead of a provider).
 * Learners' progress lives on the server; a Visitor's only on the device (FR-015).
 */
import { useSyncExternalStore } from "react";
import { fetchCourseProgress, type LessonState, sendReport, setComplete, setSaved } from "./api";
import { type LocalEntry, localCourse, localReport, localResume, localSetComplete } from "./local";

export type ResumeLink = { key: string; title: string; path: string };

export type ProgressSnapshot = {
  ready: boolean;
  signedIn: boolean;
  lessons: Record<string, LessonState>;
  resume: ResumeLink | null;
  /** keys of the saved course and lessons (Learners only) */
  saved: string[];
};

const EMPTY: ProgressSnapshot = { ready: false, signedIn: false, lessons: {}, resume: null, saved: [] };

let snapshot = EMPTY;
let courseKey: string | null = null;
const listeners = new Set<() => void>();

function publish(next: ProgressSnapshot) {
  snapshot = next;
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useProgress(): ProgressSnapshot {
  return useSyncExternalStore(
    subscribe,
    () => snapshot,
    () => EMPTY,
  );
}

/** Asked once per page load by the shell script, which merges a Visitor's progress first (research R6). */
function session(): Promise<unknown> {
  const pending = (window as unknown as { mocSession?: Promise<unknown> }).mocSession;
  return pending ?? Promise.resolve(null);
}

function apply(state: LessonState | null) {
  if (state) publish({ ...snapshot, lessons: { ...snapshot.lessons, [state.lesson_key]: state } });
}

function fromLocal(lesson: string, entry: LocalEntry): LessonState {
  return {
    lesson_key: lesson,
    position: entry.position,
    percent: entry.percent,
    completed_at: entry.completed_at,
    last_touched_at: entry.touched_at,
  };
}

/**
 * Loads the course's progress; every page of the course calls it on arrival. `lessons` (the reading
 * order) lets the course page work out a Visitor's next lesson.
 */
export async function loadCourse(key: string, locale: string, lessons: ResumeLink[] = []): Promise<void> {
  if (courseKey !== key) publish(EMPTY);
  courseKey = key;
  const signedIn = (await session()) !== null;
  if (!signedIn) {
    const entries = localCourse(key);
    const resume = localResume(
      lessons.map((lesson) => lesson.key),
      entries,
    );
    publish({
      ready: true,
      signedIn: false,
      lessons: Object.fromEntries(Object.entries(entries).map(([lesson, entry]) => [lesson, fromLocal(lesson, entry)])),
      resume: lessons.find((lesson) => lesson.key === resume) ?? null,
      saved: [],
    });
    return;
  }
  const course = await fetchCourseProgress(key, locale).catch(() => null);
  if (courseKey !== key) return;
  publish({
    ready: true,
    signedIn,
    lessons: Object.fromEntries((course?.lessons ?? []).map((state) => [state.lesson_key, state])),
    resume: course?.status === "not_started" ? null : (course?.resume ?? null),
    saved: [...(course?.saved ? [key] : []), ...(course?.saved_lessons ?? [])],
  });
}

export async function report(
  lessonKey: string,
  position: number,
  percent: number,
  keepalive: boolean,
  autoCompleteAt: number | null,
): Promise<void> {
  if (await session()) {
    apply(await sendReport(lessonKey, position, percent, keepalive));
  } else if (courseKey) {
    apply(fromLocal(lessonKey, localReport(lessonKey, courseKey, position, percent, autoCompleteAt)));
  }
}

export async function toggleComplete(lessonKey: string, complete: boolean): Promise<void> {
  if (await session()) {
    apply(await setComplete(lessonKey, complete));
  } else if (courseKey) {
    apply(fromLocal(lessonKey, localSetComplete(lessonKey, courseKey, complete)));
  }
}

let saving: Promise<unknown> = Promise.resolve();

/**
 * Shows the new state at once, and puts it back if the server refuses (US5 scenario 1). Saves go out one
 * at a time: quick presses must reach the server in order, or the button and the server disagree.
 */
export function changeSaved(kind: "course" | "lesson", key: string, saved: boolean): Promise<boolean> {
  const before = snapshot.saved;
  publish({ ...snapshot, saved: saved ? [...before, key] : before.filter((item) => item !== key) });
  const result = saving.then(async () => {
    const ok = await setSaved(kind, key, saved).catch(() => false);
    if (!ok) publish({ ...snapshot, saved: before });
    return ok;
  });
  saving = result;
  return result;
}
