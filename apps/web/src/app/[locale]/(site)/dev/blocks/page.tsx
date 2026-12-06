import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { ComponentType } from "react";
import { BlockFrame } from "@/blocks/BlockFrame";
import { BlockStream } from "@/blocks/BlockStream";
import { bandSample, gallerySamples, THEMES } from "@/blocks/fixtures";
import { BLOCKS, FRAME_CLASS } from "@/blocks/registry";
import type { BlockProps, BlockType } from "@/blocks/types";
import type { Locale } from "@/i18n/routing";
import { buttonClasses } from "@/components/ui/button";

// the example that pictures a block in the admin's picker: the first one, unless another shows it better
const SHOT_EXAMPLE: Partial<Record<BlockType, string>> = { section: "1-1-1" };
const isShot = (type: BlockType, label: string, sample: number) =>
  SHOT_EXAMPLE[type] ? SHOT_EXAMPLE[type] === label : sample === 0;

type Props = { params: Promise<{ locale: Locale }> };

export const metadata: Metadata = { robots: { index: false, follow: false } };

/**
 * Block gallery (FR-025): every block × variant × theme with sample text in the current language.
 * Exists only in builds with NEXT_PUBLIC_DEV_ROUTES=true (dev and the CI stack), never in production.
 */
export default async function BlockGalleryPage({ params }: Props) {
  if (process.env.NEXT_PUBLIC_DEV_ROUTES !== "true") notFound();
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("devBlocks");
  const samples = gallerySamples(locale);
  const types = Object.keys(samples) as BlockType[];

  return (
    <div className="pb-16">
      <header className="mx-auto max-w-6xl px-4 pt-12 sm:px-6">
        <h1 className="text-3xl font-bold text-text md:text-4xl">{t("title")}</h1>
        <p className="mt-2 text-muted">{t("intro", { count: types.length })}</p>
        <nav aria-label={t("index")} className="mt-6">
          <ul className="flex flex-wrap gap-2 text-sm">
            {types.map((type) => (
              <li key={type}>
                <a
                  href={`#gallery-${type}`}
                  className={buttonClasses({ variant: "outline", size: "sm", className: "min-h-11" })}
                >
                  {type}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      {/* a composition of consecutive sections (016: the home page's partner-institute band) */}
      <section id="dev-band" aria-label="band" className="mt-12 scroll-mt-20" data-gallery-band>
        <p className="mx-auto max-w-6xl px-4 font-mono text-sm font-semibold text-muted sm:px-6">band</p>
        <div className="mt-4">
          <BlockStream blocks={bandSample(locale)} locale={locale} />
        </div>
      </section>
      {types.map((type) => {
        const Component = BLOCKS[type] as ComponentType<BlockProps<BlockType>>;
        const frameClass = FRAME_CLASS[type] as ((value: unknown) => string) | undefined;
        return (
          <section key={type} id={`gallery-${type}`} aria-label={type} className="mt-12 scroll-mt-20">
            <p className="mx-auto max-w-6xl px-4 font-mono text-sm font-semibold text-muted sm:px-6">{type}</p>
            {samples[type].map(({ label, block }, sample) =>
              THEMES.map((theme) => {
                const options = { ...block.value.options, theme };
                const id = `${type}-${label}-${theme}`;
                return (
                  <div key={id} data-gallery-sample={`${type}:${label}:${theme}`} className="mt-4">
                    <p className="mx-auto max-w-6xl px-4 font-mono text-xs text-muted sm:px-6">
                      {label} · {theme}
                    </p>
                    {/* 018b: the first example in the default theme is the block's picture in the admin's
                        block picker (`just block-shots`) */}
                    <div data-shot={isShot(type, label, sample) && theme === "default" ? type : undefined}>
                      <BlockFrame type={type} options={options} className={frameClass?.(block.value) ?? ""}>
                        {/* index 1: gallery heroes are h2 (the page has one h1) */}
                        <Component value={{ ...block.value, options }} id={id} index={1} locale={locale} />
                      </BlockFrame>
                    </div>
                  </div>
                );
              }),
            )}
          </section>
        );
      })}
    </div>
  );
}
