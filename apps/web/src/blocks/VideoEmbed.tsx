import { Play } from "lucide-react";
import { useTranslations } from "next-intl";
import type { BlockProps } from "./types";

/**
 * Turns the poster link into the YouTube player when it is clicked. An inline script, not a client
 * component: Next bundles every client component of the CMS route into the route's entry chunk, so
 * an island here would ship to the home page too (its JS budget is full).
 */
function playerScript(elementId: string, videoId: string, title: string): string {
  const id = JSON.stringify(elementId);
  const src = JSON.stringify(`https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1&rel=0`);
  return `(function(){var a=document.getElementById(${id});if(!a)return;a.addEventListener("click",function(e){e.preventDefault();var f=document.createElement("iframe");f.src=${src};f.title=${JSON.stringify(title)};f.allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";f.allowFullscreen=true;f.className="aspect-video w-full rounded-xl";a.replaceWith(f);f.focus()})})()`;
}

/** #14 Video embed — click-to-load YouTube: no third-party script or iframe until the visitor plays it. */
export function VideoEmbed({ value, id }: BlockProps<"video">) {
  const t = useTranslations("blocks.video");
  if (!value.video_id) return null;
  const watchUrl = `https://www.youtube.com/watch?v=${value.video_id}`;
  const elementId = `video-${id.replace(/[^\w-]/g, "-")}`;
  const poster = value.poster;
  return (
    <figure className="mx-auto max-w-3xl">
      {/* without JavaScript this is simply a link to the video on YouTube */}
      <a
        id={elementId}
        href={watchUrl}
        aria-label={t("play", { title: value.title })}
        className="group relative block overflow-hidden rounded-xl bg-surface-2"
      >
        {/* eslint-disable-next-line @next/next/no-img-element -- poster rendition or YouTube thumbnail */}
        <img
          src={poster ? poster.src : `https://i.ytimg.com/vi/${value.video_id}/hqdefault.jpg`}
          srcSet={poster?.sources.find((s) => s.type === "image/webp")?.srcset}
          sizes="(min-width: 768px) 768px, 100vw"
          width={poster ? poster.width : 480}
          height={poster ? poster.height : 360}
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
      <script dangerouslySetInnerHTML={{ __html: playerScript(elementId, value.video_id, value.title) }} />
      <figcaption className="mt-3 flex flex-wrap items-baseline justify-between gap-2 text-sm text-muted">
        <span>{value.caption || value.title}</span>
        <a
          href={watchUrl}
          rel="noopener noreferrer"
          className="inline-flex min-h-11 items-center underline decoration-accent underline-offset-4 hover:text-text"
        >
          {t("watchOnYouTube")}
        </a>
      </figcaption>
    </figure>
  );
}
