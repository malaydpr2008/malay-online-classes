import { Picture } from "@/components/cms/Picture";
import type { Playable } from "./provider";

/**
 * The server-rendered poster (004 research R8): the LCP element of lesson and masterclass pages,
 * with its aspect ratio reserved (no layout shift). YouTube posters are copied into our media when
 * the video is added (videos.tasks.fetch_youtube_poster): nothing is requested from YouTube before
 * a press (FR-021). Without a poster the dark stage shows only the play button.
 */
export function VideoPoster({ playable, priority = false }: { playable: Playable; priority?: boolean }) {
  const ratio = String(playable.aspect_ratio);
  if (playable.poster) {
    return (
      <div className="absolute inset-0" style={{ aspectRatio: ratio }}>
        <Picture
          image={{ ...playable.poster, alt: "" }}
          sizes="(min-width: 1024px) 760px, 100vw"
          priority={priority}
          className="size-full object-contain"
        />
      </div>
    );
  }
  return null;
}
