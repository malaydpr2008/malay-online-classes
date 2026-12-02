"use client";

import { useEffect, useRef, useState } from "react";
import { STATE_EVENT, type StateDetail } from "@/components/video/events";
import { AUTOPLAY_NEXT_KEY } from "@/components/video/VideoStage";
import { useRouter } from "@/i18n/navigation";
import { fill, type ProgressLabels } from "./labels";
import { buttonClasses } from "@/components/ui/button";

const SECONDS = 5;

/** After a video ends: a cancellable 5 s countdown to the next lesson (FR-010, research R8). */
export function NextCountdown({ nextPath, labels }: { nextPath: string; labels: ProgressLabels }) {
  const router = useRouter();
  const [left, setLeft] = useState<number | null>(null);
  const cancel = useRef<HTMLButtonElement>(null);
  const showing = left !== null;

  // the video is over: keyboard users land on Cancel; Escape works from anywhere
  useEffect(() => {
    if (!showing) return;
    cancel.current?.focus();
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setLeft(null);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [showing]);

  useEffect(() => {
    function onState(event: Event) {
      const { state } = (event as CustomEvent<StateDetail>).detail;
      if (state === "ended") setLeft(SECONDS);
      else if (state === "playing") setLeft(null);
    }
    window.addEventListener(STATE_EVENT, onState);
    return () => window.removeEventListener(STATE_EVENT, onState);
  }, []);

  useEffect(() => {
    if (left === null) return;
    if (left === 0) {
      try {
        sessionStorage.setItem(AUTOPLAY_NEXT_KEY, "1");
      } catch {
        // storage unavailable: the next lesson opens on its poster
      }
      router.push(nextPath);
      return;
    }
    const timer = window.setTimeout(() => setLeft(left - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [left, nextPath, router]);

  return (
    <>
      {/* always present so it is announced, and once: a screen reader shouldn't count every second */}
      <span role="status" className="sr-only">
        {showing ? fill(labels.nextIn, { seconds: SECONDS }) : ""}
      </span>
      {showing && (
        <div
          data-testid="next-countdown"
          className="fixed inset-x-4 bottom-20 z-30 mx-auto flex max-w-sm items-center justify-between gap-4 rounded-lg border border-border bg-surface p-4 text-sm text-text shadow-lg lg:bottom-6"
        >
          <span aria-hidden="true">{fill(labels.nextIn, { seconds: left })}</span>
          <button
            ref={cancel}
            type="button"
            onClick={() => setLeft(null)}
            className={buttonClasses({ variant: "outline" })}
          >
            {labels.cancelNext}
          </button>
        </div>
      )}
    </>
  );
}
