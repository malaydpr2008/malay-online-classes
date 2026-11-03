import { useTranslations } from "next-intl";
import { BlockStream } from "./BlockStream";
import { domId } from "./tabs-script";
import type { BlockProps } from "./types";

/**
 * #21 Tabs — every panel is server-rendered; the shell script upgrades them to WAI-ARIA tabs
 * (`data-enhance="tabs"`, enhance-script.ts). Without JavaScript the panels show one after another.
 */
export function Tabs({ value, id, locale }: BlockProps<"tabs">) {
  const t = useTranslations("blocks.tabs");
  const containerId = `tabs-${domId(id)}`;
  return (
    <div id={containerId} data-enhance="tabs" data-tab-count={value.tabs.length}>
      <div
        data-tablist=""
        hidden
        suppressHydrationWarning
        aria-label={t("label")}
        className="mb-6 flex flex-wrap gap-1 border-b border-border"
      >
        {value.tabs.map((tab, i) => (
          <button
            key={i}
            type="button"
            data-tab={`${containerId}-${i}`}
            suppressHydrationWarning
            className="lesson-tab"
          >
            {tab.title}
          </button>
        ))}
      </div>
      <div className="space-y-8">
        {value.tabs.map((tab, i) => (
          <section key={i} id={`${containerId}-${i}`} data-tab-panel="" suppressHydrationWarning className="space-y-6">
            <h3 data-tab-title="" suppressHydrationWarning className="text-xl font-semibold text-text">
              {tab.title}
            </h3>
            <BlockStream blocks={tab.blocks} locale={locale} nested />
          </section>
        ))}
      </div>
    </div>
  );
}
