import { Link2, MessageCircle, Share2, X } from "lucide-react";
import type { Locale } from "@/i18n/routing";
import { absoluteUrl, localePath } from "@/lib/seo";
import { campaignOf, facebookHref, shareText, shareUrl, whatsappHref } from "@/lib/sharing/url";
import { ShareEnhancer } from "./client/ShareEnhancer";
import { fill, type ShareKind } from "./labels";
import { shareLabels } from "./server-labels";

type Props = {
  kind: ShareKind;
  /** the content's `key` (translation_key), shared by language versions */
  itemKey: string;
  title: string;
  /** locale-less path, e.g. "/courses/algebra-basics" */
  path: string;
  locale: Locale;
  /** a video lesson: offer "Start at mm:ss" */
  startAt?: boolean;
  tone?: "page" | "video";
};

/**
 * Share (slice 008 US2, research R4). Server markup: a native popover with WhatsApp and Facebook links
 * (UTM applied), Copy link and the link itself, so sharing works without JavaScript. The island adds
 * the device's share sheet, copying, "Start at" and share counting.
 */
export async function ShareBar({ kind, itemKey, title, path, locale, startAt = false, tone = "page" }: Props) {
  const labels = await shareLabels(kind);
  const canonical = absoluteUrl(localePath(path, locale));
  const campaign = campaignOf(path);
  const id = `share-${itemKey}`;
  const whatsappUrl = shareUrl(canonical, "whatsapp", campaign);
  const copyUrl = shareUrl(canonical, "copy", campaign);
  const colours = tone === "video" ? "border-on-video text-on-video" : "border-border text-text hover:bg-surface-2";
  const option =
    "flex min-h-11 w-full items-center gap-3 rounded-md px-3 py-2 text-left font-semibold hover:bg-surface-2 focus-visible:outline-2 focus-visible:outline-focus";

  return (
    <div data-share={id} className="inline-flex">
      <button
        type="button"
        popoverTarget={id}
        data-share-open
        data-testid="share-button"
        className={`inline-flex min-h-11 items-center gap-2 rounded-md border px-4 py-2 text-sm font-semibold ${colours}`}
      >
        <Share2 aria-hidden="true" className="size-4" />
        {labels.share}
      </button>
      <div
        id={id}
        popover="auto"
        role="dialog"
        aria-labelledby={`${id}-title`}
        data-testid="share-sheet"
        className="m-auto w-[min(24rem,calc(100vw-2rem))] rounded-2xl border border-border bg-surface p-5 text-text shadow-xl backdrop:bg-black/50"
      >
        <div className="mb-3 flex items-center justify-between gap-4">
          {/* a dialog title, not a section of the page outline */}
          <p id={`${id}-title`} className="text-lg font-bold">
            {labels.sheetTitle}
          </p>
          <button
            type="button"
            popoverTarget={id}
            popoverTargetAction="hide"
            aria-label={labels.close}
            className="inline-flex size-11 items-center justify-center rounded-md hover:bg-surface-2"
          >
            <X aria-hidden="true" className="size-5" />
          </button>
        </div>
        <ul className="space-y-1">
          <li>
            <a
              href={whatsappHref(shareText(labels.text, title, whatsappUrl))}
              target="_blank"
              rel="noopener noreferrer"
              data-share-channel="whatsapp"
              className={option}
            >
              <MessageCircle aria-hidden="true" className="size-5 text-success" />
              {labels.whatsapp}
            </a>
          </li>
          <li>
            <a
              href={facebookHref(shareUrl(canonical, "facebook", campaign))}
              target="_blank"
              rel="noopener noreferrer"
              data-share-channel="facebook"
              className={option}
            >
              <svg aria-hidden="true" viewBox="0 0 24 24" className="size-5 fill-current text-primary">
                <path d="M14 8h3V4h-3c-2.8 0-4.5 1.9-4.5 4.7V11H7v4h2.5v9h4v-9h3l.5-4h-3.5V8.9c0-.6.3-.9 1-.9Z" />
              </svg>
              {labels.facebook}
            </a>
          </li>
          <li>
            <button type="button" data-share-copy className={option}>
              <Link2 aria-hidden="true" className="size-5 text-muted" />
              {labels.copy}
            </button>
          </li>
        </ul>
        {startAt && (
          <label data-share-start hidden className="mt-3 flex min-h-11 items-center gap-3 px-3 text-sm">
            <input type="checkbox" className="size-5 accent-accent" />
            <span data-share-start-label>{fill(labels.startAt, { time: "0:00" })}</span>
          </label>
        )}
        <label className="mt-3 block text-sm text-muted">
          {labels.linkLabel}
          <input
            readOnly
            value={copyUrl}
            data-share-url
            className="mt-1 block min-h-11 w-full rounded-md border border-border bg-bg px-3 py-2 text-sm text-text"
          />
        </label>
        <p role="status" aria-live="polite" data-share-status className="mt-2 min-h-5 text-sm font-semibold" />
      </div>
      <ShareEnhancer
        id={id}
        kind={kind}
        itemKey={itemKey}
        locale={locale}
        title={title}
        canonical={canonical}
        campaign={campaign}
        labels={{ copied: labels.copied, copyFailed: labels.copyFailed, startAt: labels.startAt, text: labels.text }}
      />
    </div>
  );
}
