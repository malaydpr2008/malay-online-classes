import { useTranslations } from "next-intl";
import { VideoFacade } from "./islands/VideoFacade";
import type { BlockProps } from "./types";

/** #14 Video embed — click-to-load YouTube (no third-party script until the visitor plays it). */
export function VideoEmbed({ value }: BlockProps<"video">) {
  const t = useTranslations("blocks.video");
  if (!value.video_id) return null;
  const poster = value.poster
    ? {
        src: value.poster.src,
        srcSet: value.poster.sources.find((s) => s.type === "image/webp")?.srcset,
        width: value.poster.width,
        height: value.poster.height,
      }
    : { src: `https://i.ytimg.com/vi/${value.video_id}/hqdefault.jpg`, width: 480, height: 360 };
  return (
    <figure className="mx-auto max-w-3xl">
      <VideoFacade
        videoId={value.video_id}
        title={value.title}
        poster={poster}
        playLabel={t("play", { title: value.title })}
      />
      <figcaption className="mt-3 flex flex-wrap items-baseline justify-between gap-2 text-sm text-muted">
        <span>{value.caption || value.title}</span>
        <a
          href={`https://www.youtube.com/watch?v=${value.video_id}`}
          rel="noopener noreferrer"
          className="inline-flex min-h-11 items-center underline decoration-accent underline-offset-4 hover:text-text"
        >
          {t("watchOnYouTube")}
        </a>
      </figcaption>
    </figure>
  );
}
