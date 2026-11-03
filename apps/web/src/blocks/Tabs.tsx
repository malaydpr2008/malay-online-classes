import { useTranslations } from "next-intl";
import { BlockStream } from "./BlockStream";
import { domId, tabsScript } from "./tabs-script";
import type { BlockProps } from "./types";

/**
 * #21 Tabs — every panel is server-rendered; an inline script upgrades them to WAI-ARIA tabs
 * (research R10). Without JavaScript the panels show one after another with their titles.
 */
export function Tabs({ value, id, locale }: BlockProps<"tabs">) {
  const t = useTranslations("blocks.tabs");
  const containerId = `tabs-${domId(id)}`;
  return (
    <div id={containerId}>
      <div data-tablist="" hidden aria-label={t("label")} className="mb-6 flex flex-wrap gap-1 border-b border-border">
        {value.tabs.map((tab, i) => (
          <button key={i} type="button" data-tab={`${containerId}-${i}`} className="lesson-tab">
            {tab.title}
          </button>
        ))}
      </div>
      <div className="space-y-8">
        {value.tabs.map((tab, i) => (
          <section key={i} id={`${containerId}-${i}`} data-tab-panel="" className="space-y-6">
            <h3 data-tab-title="" className="text-xl font-semibold text-text">
              {tab.title}
            </h3>
            <BlockStream blocks={tab.blocks} locale={locale} nested />
          </section>
        ))}
      </div>
      <script dangerouslySetInnerHTML={{ __html: tabsScript(containerId) }} />
    </div>
  );
}
