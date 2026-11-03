"use client";

import { useEffect, useMemo, useState } from "react";
import { formatClock } from "@/lib/video/time";
import { currentIndex, requestSeek, TIME_EVENT, type TimeDetail } from "./events";
import type { Playable } from "./provider";

/** A `time → index` highlight that follows the player (`moc:video-time`). */
export function useCurrentIndex(starts: number[]): number {
  const [index, setIndex] = useState(-1);
  useEffect(() => {
    function onTime(event: Event) {
      setIndex(currentIndex(starts, (event as CustomEvent<TimeDetail>).detail.time));
    }
    window.addEventListener(TIME_EVENT, onTime);
    return () => window.removeEventListener(TIME_EVENT, onTime);
  }, [starts]);
  return index;
}

/**
 * Chapter markers as buttons (US2, US4 chapters rail; FR-018): pressing one seeks (and starts the
 * player if needed); the chapter being watched is marked `aria-current`.
 */
export function MarkerList({
  markers,
  heading,
  variant = "list",
}: {
  markers: Playable["markers"];
  heading: string;
  variant?: "list" | "rail";
}) {
  const starts = useMemo(() => markers.map((marker) => marker.time), [markers]);
  const current = useCurrentIndex(starts);
  if (markers.length === 0) return null;
  const withHours = (starts[starts.length - 1] ?? 0) >= 3600;
  return (
    <nav aria-label={heading} data-testid="marker-list">
      <h2 className={variant === "rail" ? "mb-3 text-lg font-bold text-text" : "mb-2 text-sm font-semibold text-text"}>
        {heading}
      </h2>
      <ol
        className={
          variant === "rail" ? "flex snap-x gap-2 overflow-x-auto pb-2 lg:flex-col lg:overflow-visible" : "space-y-1"
        }
      >
        {markers.map((marker, index) => (
          <li key={marker.time} className={variant === "rail" ? "shrink-0 snap-start lg:shrink" : undefined}>
            <button
              type="button"
              onClick={() => requestSeek(marker.time)}
              aria-current={index === current ? "true" : undefined}
              className="flex min-h-11 w-full items-center gap-3 rounded-md px-2 py-1.5 text-start text-sm text-muted hover:bg-surface-2 hover:text-text aria-[current]:bg-accent-soft aria-[current]:font-semibold aria-[current]:text-text"
            >
              <span className="font-mono text-xs tabular-nums">{formatClock(marker.time, withHours)}</span>{" "}
              <span>{marker.label}</span>
            </button>
          </li>
        ))}
      </ol>
    </nav>
  );
}
