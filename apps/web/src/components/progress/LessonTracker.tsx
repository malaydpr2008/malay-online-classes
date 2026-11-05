"use client";

import { useEffect } from "react";
import { STATE_EVENT, type StateDetail, TIME_EVENT, type TimeDetail } from "@/components/video/events";
import { createReporter, readingDepth, videoPercent } from "@/lib/progress/reporter";
import { report } from "@/lib/progress/store";

const SHORT_VIDEO = 30; // seconds: saved on pause and leave only
const ONE_SCREEN_MS = 5_000;

/**
 * Reports a lesson's progress (FR-002, FR-003, research R7). Only lesson and masterclass pages mount
 * it. Trailers and blocks play in iframes, whose events never reach this window.
 */
export function LessonTracker({
  lessonKey,
  kind,
  duration,
  autoCompleteAt,
}: {
  lessonKey: string;
  kind: string;
  duration: number | null;
  /** from the API: the server owns the rule (research R5) */
  autoCompleteAt: number | null;
}) {
  useEffect(() => {
    const reporter = createReporter((value, keepalive) =>
      report(lessonKey, value.position, value.percent, keepalive, autoCompleteAt),
    );
    const cleanups: (() => void)[] = [];
    const listen = (target: EventTarget, name: string, handler: EventListener, options?: AddEventListenerOptions) => {
      target.addEventListener(name, handler, options);
      cleanups.push(() => target.removeEventListener(name, handler));
    };

    if (kind === "video") {
      let length = duration ?? 0;
      const update = (time: number) =>
        reporter.update({ position: Math.floor(time), percent: videoPercent(time, length) });
      listen(window, TIME_EVENT, (event) => update((event as CustomEvent<TimeDetail>).detail.time));
      listen(window, STATE_EVENT, (event) => {
        const detail = (event as CustomEvent<StateDetail>).detail;
        if (detail.duration > 0) length = detail.duration;
        if (detail.state === "playing") {
          update(detail.time);
          if (length >= SHORT_VIDEO) {
            reporter.start();
            reporter.flush(); // the first play is what makes this the lesson last touched
          }
        } else if (detail.state === "paused" || detail.state === "ended") {
          update(detail.state === "ended" ? length : detail.time);
          reporter.stop();
          reporter.flush();
        }
      });
    } else if (kind === "article") {
      const body = document.getElementById("lesson-notes");
      const measure = () => {
        const box = body?.getBoundingClientRect();
        const depth = box ? readingDepth(box.top, box.height, window.innerHeight) : null;
        if (depth === null) return;
        reporter.update({ position: depth, percent: depth });
        if (autoCompleteAt !== null && depth >= autoCompleteAt) reporter.flush();
      };
      if (body && body.offsetHeight > 0 && body.offsetHeight <= window.innerHeight) {
        // it can't be scrolled: on screen for 5 s counts as read
        const timer = window.setTimeout(() => {
          reporter.update({ position: 100, percent: 100 });
          reporter.flush();
        }, ONE_SCREEN_MS);
        cleanups.push(() => window.clearTimeout(timer));
      } else {
        measure();
        listen(window, "scroll", measure, { passive: true });
        reporter.start();
      }
    } else {
      // a resource lesson has nothing to measure: opening it is the touch
      reporter.update({ position: 0, percent: 0 });
      reporter.flush();
    }

    const leave = () => reporter.flush(true);
    const hidden = () => {
      if (document.visibilityState === "hidden") leave();
    };
    listen(document, "visibilitychange", hidden);
    listen(window, "pagehide", leave);
    listen(window, "online", () => reporter.flush());

    return () => {
      reporter.stop();
      cleanups.forEach((cleanup) => cleanup());
      reporter.flush(true); // client-side navigation to another lesson
    };
  }, [lessonKey, kind, duration, autoCompleteAt]);

  return null;
}
