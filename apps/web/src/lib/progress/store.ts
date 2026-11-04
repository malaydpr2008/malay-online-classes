/**
 * The page's progress for one course, shared by the route-local progress components (they sit in
 * different parts of a server-rendered page, so a small external store instead of a provider).
 */
import { useSyncExternalStore } from "react";
import { fetchCourseProgress, type LessonState, sendReport, setComplete } from "./api";

export type ResumeLink = { key: string; title: string; path: string };

export type ProgressSnapshot = {
  ready: boolean;
  signedIn: boolean;
  lessons: Record<string, LessonState>;
  resume: ResumeLink | null;
};

const EMPTY: ProgressSnapshot = { ready: false, signedIn: false, lessons: {}, resume: null };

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

function session(): Promise<unknown> {
  const pending = (window as unknown as { mocSession?: Promise<unknown> }).mocSession;
  return pending ?? Promise.resolve(null);
}

function apply(state: LessonState | null) {
  if (state) publish({ ...snapshot, lessons: { ...snapshot.lessons, [state.lesson_key]: state } });
}

/** Loads the course's progress; every page of the course calls it on arrival. */
export async function loadCourse(key: string, locale: string): Promise<void> {
  if (courseKey !== key) publish(EMPTY);
  courseKey = key;
  const signedIn = (await session()) !== null;
  if (!signedIn) {
    publish({ ...EMPTY, ready: true });
    return;
  }
  const course = await fetchCourseProgress(key, locale).catch(() => null);
  if (courseKey !== key) return;
  publish({
    ready: true,
    signedIn,
    lessons: Object.fromEntries((course?.lessons ?? []).map((state) => [state.lesson_key, state])),
    resume: course?.status === "not_started" ? null : (course?.resume ?? null),
  });
}

export async function report(lessonKey: string, position: number, percent: number, keepalive: boolean): Promise<void> {
  if (!(await session())) return;
  apply(await sendReport(lessonKey, position, percent, keepalive));
}

export async function toggleComplete(lessonKey: string, complete: boolean): Promise<void> {
  if (!(await session())) return;
  apply(await setComplete(lessonKey, complete));
}
