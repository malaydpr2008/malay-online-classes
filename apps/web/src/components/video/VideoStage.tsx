"use client";

import { Play } from "lucide-react";
import dynamic from "next/dynamic";
import { type ReactNode, useEffect, useState } from "react";
import { formatClock, parseStartTime } from "@/lib/video/time";
import { RESUME_EVENT, type ResumeDetail, SEEK_EVENT, type SeekDetail, takePendingResume } from "./events";
import { fmt, type VideoLabels } from "./labels";
import type { Playable } from "./provider";

// the player (and hls.js) never blocks the page (FR-028): prefetched when idle, mounted on a press
const Player = dynamic(() => import("./Player").then((module) => module.Player), { ssr: false });
const YouTubePlayer = dynamic(() => import("./YouTubePlayer").then((module) => module.YouTubePlayer), { ssr: false });

/** Set by the next-lesson countdown (components/progress/NextCountdown). */
export const AUTOPLAY_NEXT_KEY = "moc-autoplay-next";

let prefetched = false;
/** Fetch the player (and the provider it needs) ahead of a press: off the critical path. */
function prefetch(provider: Playable["provider"]) {
  if (prefetched) return;
  prefetched = true;
  if (provider === "youtube") {
    void import("./YouTubePlayer");
    void import("./providers/youtube");
  } else {
    void import("./Player");
    void import("./providers/hls");
  }
}

/**
 * Poster facade → player (004 research R8). Route-local. A marker or transcript press before the
 * player exists also starts it at that time. `?t=` positions the video (play still needs a press) and wins
 * over a saved position (005 FR-011). After a next-lesson countdown the player starts by itself.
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
    if (linked !== null) {
      // reading the URL after hydration: the page itself is static (ISR)
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setStart(linked);
      return;
    }
    const saved = takePendingResume();
    if (saved !== null) setStart(saved);
    function onResume(event: Event) {
      setStart((event as CustomEvent<ResumeDetail>).detail.time);
    }
    window.addEventListener(RESUME_EVENT, onResume);
    return () => window.removeEventListener(RESUME_EVENT, onResume);
  }, []);

  useEffect(() => {
    try {
      if (sessionStorage.getItem(AUTOPLAY_NEXT_KEY)) {
        sessionStorage.removeItem(AUTOPLAY_NEXT_KEY);
        // eslint-disable-next-line react-hooks/set-state-in-effect -- only known in the browser
        setStarted(true);
      }
    } catch {
      // storage unavailable: the poster stays
    }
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
    const Chosen = playable.provider === "youtube" ? YouTubePlayer : Player;
    return <Chosen playable={playable} labels={labels} start={start} className={className} />;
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
