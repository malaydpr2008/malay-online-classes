import { notFound } from "next/navigation";
import { setRequestLocale } from "next-intl/server";
import { Player } from "@/components/video/Player";
import { videoLabels } from "@/components/video/server-labels";
import { VideoPoster } from "@/components/video/VideoPoster";
import { VideoStage } from "@/components/video/VideoStage";
import { hasLocale } from "next-intl";
import { type Locale, routing } from "@/i18n/routing";
import { getEmbed } from "@/lib/courses";

type Props = {
  params: Promise<{ token: string }>;
  searchParams: Promise<{ locale?: string; autoplay?: string }>;
};

/**
 * One library video in a frame (004 FR-026, research R7): opened by the Video embed block and course
 * trailers after a press on their poster (`autoplay=1`: the press already happened in the parent).
 */
export default async function EmbedVideo({ params, searchParams }: Props) {
  const [{ token }, query] = await Promise.all([params, searchParams]);
  const locale: Locale = hasLocale(routing.locales, query.locale) ? query.locale : routing.defaultLocale;
  setRequestLocale(locale);
  const playable = await getEmbed(token);
  if (!playable) notFound();
  const labels = await videoLabels();
  return (
    <div lang={locale} className="w-full">
      {query.autoplay === "1" ? (
        <Player playable={playable} labels={labels} />
      ) : (
        <VideoStage playable={playable} labels={labels} poster={<VideoPoster playable={playable} priority />} />
      )}
    </div>
  );
}
