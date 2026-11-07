"use client";

import { useEffect, useRef, useState } from "react";
import { announceState, announceTime, SEEK_EVENT, type SeekDetail } from "./events";
import { fmt, type VideoLabels } from "./labels";
import type { Playable, PlaybackState, ProviderError } from "./provider";
import type { YouTubeControls } from "./providers/youtube";

/**
 * YouTube's own player, with nothing in front of it (ADR-0012): YouTube's rules don't allow covering or
 * reducing its player. Markers, the transcript and progress work beside it, through the page-level events.
 */
export function YouTubePlayer({
  playable,
  labels,
  start = 0,
  autoplay = true,
  className = "",
}: {
  playable: Playable;
  labels: VideoLabels;
  /** seconds to start at (`?t=`) */
  start?: number;
  autoplay?: boolean;
  className?: string;
}) {
  const host = useRef<HTMLDivElement>(null);
  const controls = useRef<YouTubeControls | null>(null);
  const lastTime = useRef(start);
  const lastSecond = useRef(-1);
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<PlaybackState>("loading");
  const [duration, setDuration] = useState(playable.duration_seconds ?? 0);
  const [error, setError] = useState<ProviderError | null>(null);

  useEffect(() => {
    let cancelled = false;
    const element = host.current;
    if (!element) return;
    (async () => {
      const { createYouTubeProvider } = await import("./providers/youtube");
      const instance = await createYouTubeProvider(
        element,
        playable,
        {
          time: (seconds) => {
            lastTime.current = seconds;
            const second = Math.floor(seconds);
            if (second !== lastSecond.current) {
              lastSecond.current = second;
              announceTime(seconds);
            }
          },
          duration: (seconds) => seconds > 0 && setDuration(seconds),
          state: (next) => setState(next),
          error: (kind) => setError(kind),
        },
        { start, autoplay },
      );
      if (cancelled) {
        instance.destroy();
        return;
      }
      controls.current = instance;
    })().catch(() => !cancelled && setError("media"));
    return () => {
      cancelled = true;
      controls.current?.destroy();
      controls.current = null;
    };
    // a new attempt (Retry) recreates the player; playable/start are fixed for a mounted player
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attempt]);

  // tell the lesson tracker about playing, pausing and ending (005 research R7)
  useEffect(() => {
    announceState(state, lastTime.current, duration);
    // only a state change is news; the time is reported above
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state]);

  // page markers and transcript lines ask us to seek
  useEffect(() => {
    function onSeek(event: Event) {
      const { time, play } = (event as CustomEvent<SeekDetail>).detail;
      controls.current?.seek(Math.max(0, Math.min(duration || time, time)));
      if (play) void controls.current?.play();
    }
    window.addEventListener(SEEK_EVENT, onSeek);
    return () => window.removeEventListener(SEEK_EVENT, onSeek);
  }, [duration]);

  return (
    <div
      role="region"
      aria-label={fmt(labels.player, { title: playable.title })}
      data-state={state}
      className={`video-player relative overflow-hidden bg-video text-on-video ${className}`}
      style={{ aspectRatio: String(playable.aspect_ratio) }}
    >
      <div ref={host} className={`absolute inset-0 [&_iframe]:size-full ${error ? "invisible" : ""}`} />
      {/* shown instead of a player that can't play, never over one that can */}
      {error && (
        <div role="alert" className="absolute inset-0 grid place-items-center p-6 text-center">
          <div className="max-w-sm space-y-4">
            <p>{error === "unavailable" ? labels.unavailable : labels.error}</p>
            {error !== "unavailable" && (
              <button
                type="button"
                className="rounded-md bg-on-video px-4 py-2 font-semibold text-video"
                onClick={() => {
                  setError(null);
                  setState("loading");
                  setAttempt((value) => value + 1);
                }}
              >
                {labels.retry}
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
