"use client";

import { useEffect, useMemo, useRef } from "react";
import { formatClock } from "@/lib/video/time";
import { requestSeek } from "./events";
import type { VideoLabels } from "./labels";
import { useCurrentIndex } from "./MarkerList";
import type { Playable } from "./provider";

/**
 * The transcript (US2-10, FR-015): timed lines are buttons that seek, and the line being spoken is
 * highlighted (scrolled into view inside the panel only, never the page); plain text is prose.
 */
export function TranscriptPanel({
  transcript,
  labels,
  lang,
}: {
  transcript: NonNullable<Playable["transcript"]>;
  labels: VideoLabels;
  /** BCP 47 language of the transcript text */
  lang: string;
}) {
  const starts = useMemo(() => transcript.cues.map((cue) => cue.start), [transcript.cues]);
  const current = useCurrentIndex(starts);
  const list = useRef<HTMLOListElement>(null);

  useEffect(() => {
    const container = list.current;
    const item = container?.querySelector<HTMLElement>('[aria-current="true"]');
    if (!container || !item) return;
    const top = item.offsetTop - container.offsetTop;
    if (top < container.scrollTop || top > container.scrollTop + container.clientHeight - item.offsetHeight) {
      container.scrollTo({ top: top - container.clientHeight / 3 });
    }
  }, [current]);

  const withHours = (starts[starts.length - 1] ?? 0) >= 3600;
  return (
    <div lang={lang} data-testid="transcript">
      {transcript.fallback && <p className="mb-3 text-sm text-muted">{labels.transcriptFallback}</p>}
      {transcript.kind === "plain" ? (
        <div className="reader-body max-h-[28rem] overflow-y-auto whitespace-pre-line">{transcript.text}</div>
      ) : (
        <ol ref={list} className="max-h-[28rem] space-y-0.5 overflow-y-auto pe-1">
          {transcript.cues.map((cue, index) => (
            <li key={`${cue.start}-${index}`}>
              <button
                type="button"
                onClick={() => requestSeek(cue.start)}
                aria-current={index === current ? "true" : undefined}
                className="flex w-full gap-3 rounded-md px-2 py-1.5 text-start hover:bg-surface-2 aria-[current]:bg-accent-soft"
              >
                <span className="shrink-0 pt-0.5 font-mono text-xs text-muted tabular-nums">
                  {formatClock(cue.start, withHours)}
                </span>{" "}
                <span className="text-text">{cue.text}</span>
              </button>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
