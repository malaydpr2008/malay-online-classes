"use client";

import { Play } from "lucide-react";
import dynamic from "next/dynamic";
import { type ReactNode, useEffect, useState } from "react";
import { formatClock, parseStartTime } from "@/lib/video/time";
import { SEEK_EVENT, type SeekDetail } from "./events";
import { fmt, type VideoLabels } from "./labels";
import type { Playable } from "./provider";

// the player (and hls.js) never blocks the page (FR-028): prefetched when idle, mounted on a press
const Player = dynamic(() => import("./Player").then((module) => module.Player), { ssr: false });

let prefetched = false;
/** Fetch the player (and the provider it needs) ahead of a press: off the critical path. */
function prefetch(provider: Playable["provider"]) {
  if (prefetched) return;
  prefetched = true;
  void import("./Player");
  void (provider === "youtube" ? import("./providers/youtube") : import("./providers/hls"));
}

/**
 * Poster facade → player (004 research R8). Route-local. A marker or transcript press before the
 * player exists also starts it at that time. `?t=` positions the video (play still needs a press).
 */
export function VideoStage({
  playable,
  labels,
  poster,
  className = "",
}: {
  playable: Playable;
  labels: VideoLabels;
  /** the server-rendered <VideoPoster> */
  poster: ReactNode;
  className?: string;
}) {
  const [started, setStarted] = useState(false);
  const [start, setStart] = useState(0);

  useEffect(() => {
    const linked = parseStartTime(new URLSearchParams(window.location.search).get("t"));
    // reading the URL after hydration: the page itself is static (ISR)
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (linked !== null) setStart(linked);
  }, []);

  useEffect(() => {
    const idle = window.requestIdleCallback ?? ((callback: () => void) => window.setTimeout(callback, 2000));
    idle(() => prefetch(playable.provider));
  }, [playable.provider]);

  useEffect(() => {
    if (started) return;
    function onSeek(event: Event) {
      setStart((event as CustomEvent<SeekDetail>).detail.time);
      setStarted(true);
    }
    window.addEventListener(SEEK_EVENT, onSeek);
    return () => window.removeEventListener(SEEK_EVENT, onSeek);
  }, [started]);

  if (started) {
    return <Player playable={playable} labels={labels} start={start} className={className} />;
  }
  const label =
    start > 0 ? fmt(labels.playFrom, { time: formatClock(start) }) : fmt(labels.playVideo, { title: playable.title });
  return (
    <div
      className={`group relative overflow-hidden bg-video ${className}`}
      style={{ aspectRatio: String(playable.aspect_ratio) }}
      data-testid="video-stage"
      onPointerEnter={() => prefetch(playable.provider)}
      onFocus={() => prefetch(playable.provider)}
    >
      {poster}
      <button
        type="button"
        onClick={() => setStarted(true)}
        aria-label={label}
        className="absolute inset-0 grid place-items-center focus-visible:outline-none"
      >
        <span className="grid size-18 place-items-center rounded-full bg-accent text-on-accent shadow-lg transition-transform duration-[var(--duration-base)] group-hover:scale-110 group-focus-visible:ring-4 group-focus-visible:ring-focus motion-reduce:transition-none">
          <Play aria-hidden="true" className="ms-1 size-8 fill-current" />
        </span>
      </button>
      {playable.duration_seconds ? (
        <span className="pointer-events-none absolute end-3 bottom-3 rounded bg-video/80 px-2 py-0.5 text-sm text-on-video tabular-nums">
          {start > 0 ? `${formatClock(start)} / ` : ""}
          {formatClock(playable.duration_seconds)}
        </span>
      ) : null}
    </div>
  );
}
