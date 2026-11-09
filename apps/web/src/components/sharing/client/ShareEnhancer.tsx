"use client";

import { useEffect } from "react";
import { TIME_EVENT, type TimeDetail } from "@/components/video/events";
import { recordShare } from "@/lib/sharing/api";
import { fill, type ShareKind } from "@/components/sharing/labels";
import { facebookHref, formatTime, shareText, shareUrl, type ShareChannel, whatsappHref } from "@/lib/sharing/url";

type Props = {
  id: string;
  kind: ShareKind;
  itemKey: string;
  locale: string;
  title: string;
  canonical: string;
  campaign: string;
  labels: { copied: string; copyFailed: string; startAt: string; text: string };
};

/** Touch devices with a share sheet use it; desktops keep our popover (research R4). */
function nativeShareAvailable(): boolean {
  return typeof navigator.share === "function" && window.matchMedia("(pointer: coarse)").matches;
}

/**
 * Enhances the server-rendered share popover (slice 008 US2): native sharing, copy to clipboard,
 * "Start at" on video lessons, and share counting. Renders nothing; the markup is ShareBar's.
 */
export function ShareEnhancer({ id, kind, itemKey, locale, title, canonical, campaign, labels }: Props) {
  useEffect(() => {
    const root = document.querySelector<HTMLElement>(`[data-share="${id}"]`);
    const sheet = document.getElementById(id);
    if (!root || !sheet) return;
    const opener = root.querySelector<HTMLButtonElement>("[data-share-open]")!;
    const whatsapp = sheet.querySelector<HTMLAnchorElement>('[data-share-channel="whatsapp"]')!;
    const facebook = sheet.querySelector<HTMLAnchorElement>('[data-share-channel="facebook"]')!;
    const copy = sheet.querySelector<HTMLButtonElement>("[data-share-copy]")!;
    const field = sheet.querySelector<HTMLInputElement>("[data-share-url]")!;
    const status = sheet.querySelector<HTMLElement>("[data-share-status]")!;
    const start = sheet.querySelector<HTMLLabelElement>("[data-share-start]");
    const startBox = start?.querySelector<HTMLInputElement>("input");
    const startLabel = start?.querySelector<HTMLElement>("[data-share-start-label]");

    let videoTime = 0;
    const startAt = () => (startBox?.checked && videoTime >= 1 ? videoTime : undefined);
    const urlFor = (channel: ShareChannel) => shareUrl(canonical, channel, campaign, startAt());

    // one anonymous event per completed share (US4); it never affects the share itself
    const record = (channel: ShareChannel) =>
      recordShare({ kind, key: itemKey, channel, language: locale === "hi" ? "hi" : "en" });

    const refresh = () => {
      whatsapp.href = whatsappHref(shareText(labels.text, title, urlFor("whatsapp")));
      facebook.href = facebookHref(urlFor("facebook"));
      field.value = urlFor("copy");
    };

    const onTime = (event: Event) => {
      videoTime = (event as CustomEvent<TimeDetail>).detail.time;
    };
    const onToggle = (event: Event) => {
      if ((event as ToggleEvent).newState !== "open") return;
      if (start && startLabel) {
        start.hidden = videoTime < 1;
        startLabel.textContent = fill(labels.startAt, { time: formatTime(videoTime) });
      }
      refresh();
    };
    const onOpen = (event: MouseEvent) => {
      if (!nativeShareAvailable()) return;
      event.preventDefault(); // no popover: the device's share sheet instead
      const url = urlFor("native");
      navigator.share({ title, text: shareText(labels.text, title, "").trim(), url }).then(
        () => record("native"),
        () => undefined, // cancelled: nothing happened, nothing is counted
      );
    };
    const onCopy = async () => {
      const url = urlFor("copy");
      field.value = url;
      status.textContent = "";
      try {
        await navigator.clipboard.writeText(url);
        status.textContent = labels.copied;
        record("copy");
      } catch {
        status.textContent = labels.copyFailed;
        field.focus();
        field.select();
      }
    };
    const onLink = (channel: ShareChannel) => () => record(channel);
    const onWhatsapp = onLink("whatsapp");
    const onFacebook = onLink("facebook");

    window.addEventListener(TIME_EVENT, onTime);
    sheet.addEventListener("toggle", onToggle);
    opener.addEventListener("click", onOpen);
    copy.addEventListener("click", onCopy);
    whatsapp.addEventListener("click", onWhatsapp);
    facebook.addEventListener("click", onFacebook);
    startBox?.addEventListener("change", refresh);
    root.dataset.shareReady = "true";
    return () => {
      delete root.dataset.shareReady;
      window.removeEventListener(TIME_EVENT, onTime);
      sheet.removeEventListener("toggle", onToggle);
      opener.removeEventListener("click", onOpen);
      copy.removeEventListener("click", onCopy);
      whatsapp.removeEventListener("click", onWhatsapp);
      facebook.removeEventListener("click", onFacebook);
      startBox?.removeEventListener("change", refresh);
    };
  }, [id, kind, itemKey, locale, title, canonical, campaign, labels]);

  return null;
}
