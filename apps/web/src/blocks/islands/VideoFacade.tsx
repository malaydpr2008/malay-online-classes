"use client";

import { Play } from "lucide-react";
import { useRef, useState } from "react";

/**
 * #14 Video embed: a poster + play button; the YouTube player (youtube-nocookie) loads only after
 * the visitor chooses to play. Without JavaScript the poster links to the video on YouTube.
 */
export function VideoFacade({
  videoId,
  title,
  poster,
  playLabel,
}: {
  videoId: string;
  title: string;
  poster: { src: string; srcSet?: string; width: number; height: number };
  playLabel: string;
}) {
  const [playing, setPlaying] = useState(false);
  const frame = useRef<HTMLIFrameElement>(null);

  if (playing) {
    return (
      <iframe
        ref={frame}
        src={`https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1&rel=0`}
        title={title}
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
        allowFullScreen
        // eslint-disable-next-line jsx-a11y/no-autofocus -- focus follows the visitor's "play" action
        autoFocus
        className="aspect-video w-full rounded-xl"
      />
    );
  }

  return (
    <a
      href={`https://www.youtube.com/watch?v=${videoId}`}
      onClick={(event) => {
        event.preventDefault();
        setPlaying(true);
      }}
      aria-label={playLabel}
      className="group relative block overflow-hidden rounded-xl bg-surface-2"
    >
      {/* eslint-disable-next-line @next/next/no-img-element -- poster rendition or YouTube thumbnail */}
      <img
        src={poster.src}
        srcSet={poster.srcSet}
        sizes="(min-width: 768px) 768px, 100vw"
        width={poster.width}
        height={poster.height}
        alt=""
        loading="lazy"
        decoding="async"
        className="aspect-video w-full object-cover"
      />
      <span className="absolute inset-0 grid place-items-center">
        <span className="grid size-16 place-items-center rounded-full bg-accent text-on-accent shadow-lg transition-transform duration-[var(--duration-base)] group-hover:scale-110">
          <Play aria-hidden="true" className="ms-1 size-7 fill-current" />
        </span>
      </span>
    </a>
  );
}
