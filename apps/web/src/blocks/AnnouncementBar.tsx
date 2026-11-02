import { X } from "lucide-react";
import { useTranslations } from "next-intl";
import { CmsLink } from "@/components/cms/CmsLink";
import type { CmsLinkData } from "@/lib/cms";
import type { BlockProps } from "./types";

const LEVEL = {
  info: "bg-surface-2 text-text border-b border-border",
  success: "bg-success/15 text-text border-b border-success/40",
  urgent: "bg-accent text-on-accent",
} as const;

type Announcement = {
  /** Dismissal key: changes when the announcement changes, so a new version shows again. */
  dismissKey: string;
  message: string;
  link: CmsLinkData | null;
  level: keyof typeof LEVEL;
  dismissible: boolean;
};

/**
 * Hides a dismissed bar before first paint (no layout shift) and wires the dismiss button. An inline
 * script, not a client component: the site-wide bar is on every page and the home JS budget is full.
 * The button stays hidden unless this script ran (progressive enhancement).
 */
function dismissScript(elementId: string, key: string): string {
  const id = JSON.stringify(elementId);
  const storageKey = JSON.stringify(`moc-announcement:${key}`);
  return `(function(){var e=document.getElementById(${id});if(!e)return;try{if(localStorage.getItem(${storageKey})){e.hidden=true;return}}catch(_){}var b=e.querySelector("[data-dismiss]");if(!b)return;b.hidden=false;b.addEventListener("click",function(){e.hidden=true;try{localStorage.setItem(${storageKey},"1")}catch(_){}})})()`;
}

/** #29 Announcement bar — used site-wide (Announcement snippet) and as a page block. */
export function AnnouncementBar({ dismissKey, message, link, level, dismissible }: Announcement) {
  const t = useTranslations("blocks.announcement");
  const elementId = `announcement-${dismissKey.replace(/[^\w-]/g, "-")}`;
  return (
    <>
      <div
        id={elementId}
        data-announcement={level}
        role="region"
        aria-label={message}
        suppressHydrationWarning
        className={LEVEL[level]}
      >
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-2 text-sm sm:px-6">
          <p className="flex-1">
            <span className="font-medium">{message}</span>
            {link && (
              <>
                {" "}
                <CmsLink link={link} className="font-semibold underline underline-offset-4">
                  {link.label}
                </CmsLink>
              </>
            )}
          </p>
          {dismissible && (
            <button
              type="button"
              data-dismiss=""
              hidden
              suppressHydrationWarning
              aria-label={t("dismiss")}
              className="grid size-11 shrink-0 place-items-center rounded-md hover:bg-black/5"
            >
              <X aria-hidden="true" className="size-4" />
            </button>
          )}
        </div>
      </div>
      {dismissible && <script dangerouslySetInnerHTML={{ __html: dismissScript(elementId, dismissKey) }} />}
    </>
  );
}

export function AnnouncementBlock({ value, id }: BlockProps<"announcement">) {
  return (
    <AnnouncementBar
      dismissKey={`block-${id}`}
      message={value.message}
      link={value.link}
      level={value.level}
      dismissible={value.dismissible}
    />
  );
}
