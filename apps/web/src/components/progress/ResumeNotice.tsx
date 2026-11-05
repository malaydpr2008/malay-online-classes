"use client";

import { useEffect, useRef, useState } from "react";
import { requestResume, requestSeek, STATE_EVENT } from "@/components/video/events";
import { useProgress } from "@/lib/progress/store";
import { formatClock } from "@/lib/video/time";
import { fill, type ProgressLabels } from "./labels";

const MIN_RESUME = 5; // seconds, or percent of an article: too little to be worth a notice

/** Where to pick up from: nothing when complete, near the end or near the start (FR-011). */
export function resumePoint(position: number, completed: boolean, duration: number | null): number | null {
  if (completed || position < MIN_RESUME) return null;
  const end = duration ?? 100;
  return position >= end * 0.95 ? null : position;
}

/**
 * "Resuming from mm:ss · Start over" for a video, or "Continue reading" for an article, in a slot of
 * fixed height. Decided once per page, on arrival: later progress in this visit must not change it.
 */
export function ResumeNotice({
  lessonKey,
  duration,
  labels,
}: {
  lessonKey: string;
  duration: number | null;
  labels: ProgressLabels;
}) {
  const { ready, lessons } = useProgress();
  const [point, setPoint] = useState<number | null>(null);
  const decided = useRef(false);
  const playerLive = useRef(false);

  useEffect(() => {
    if (!ready || decided.current) return;
    decided.current = true;
    if (new URLSearchParams(window.location.search).has("t")) return; // the link's time wins
    const state = lessons[lessonKey];
    const found = state ? resumePoint(state.position, Boolean(state.completed_at), duration) : null;
    if (found === null) return;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- progress is only known in the browser
    setPoint(found);
    if (duration !== null) requestResume(found);
  }, [ready, lessons, lessonKey, duration]);

  useEffect(() => {
    const live = () => {
      playerLive.current = true;
    };
    window.addEventListener(STATE_EVENT, live);
    return () => window.removeEventListener(STATE_EVENT, live);
  }, []);

  function startOver() {
    if (playerLive.current) requestSeek(0);
    else requestResume(0);
    setPoint(null);
  }

  function continueReading(depth: number) {
    const body = document.getElementById("lesson-notes");
    if (body) {
      const top = body.getBoundingClientRect().top + window.scrollY;
      window.scrollTo({ top: top + (body.offsetHeight * depth) / 100 - window.innerHeight / 2 });
    }
    setPoint(null);
  }

  return (
    <div data-testid="resume-notice" aria-live="polite" className="mt-3 flex min-h-8 items-center gap-3 text-sm">
      {point !== null && duration !== null && (
        <>
          <span>{fill(labels.resumingFrom, { time: formatClock(point) })}</span>
          <button type="button" onClick={startOver} className="min-h-8 font-semibold underline underline-offset-4">
            {labels.startOver}
          </button>
        </>
      )}
      {point !== null && duration === null && (
        <button
          type="button"
          onClick={() => continueReading(point)}
          className="min-h-8 font-semibold underline underline-offset-4"
        >
          {labels.continueReading}
        </button>
      )}
    </div>
  );
}
