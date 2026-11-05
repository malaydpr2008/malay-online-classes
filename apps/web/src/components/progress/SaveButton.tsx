"use client";

import { Bookmark } from "lucide-react";
import { useEffect, useState } from "react";
import { useRouter } from "@/i18n/navigation";
import { changeSaved, useProgress } from "@/lib/progress/store";
import type { ProgressLabels } from "./labels";

const PENDING = "moc-pending-save";

type Kind = "course" | "lesson";

/**
 * Save for later (FR-025, FR-026). A Visitor goes to sign-in and comes back with the item saved: the
 * wish waits in sessionStorage, not in the URL, so a link can't make someone save something (research R13).
 */
export function SaveButton({
  kind,
  itemKey,
  labels,
  tone = "page",
}: {
  kind: Kind;
  itemKey: string;
  labels: ProgressLabels;
  tone?: "page" | "video";
}) {
  const { ready, signedIn, saved } = useProgress();
  const router = useRouter();
  const [failed, setFailed] = useState(false);
  const pressed = saved.includes(itemKey);
  const colours = tone === "video" ? "border-on-video text-on-video" : "border-border text-text hover:bg-surface-2";

  useEffect(() => {
    if (!ready || !signedIn) return;
    try {
      if (sessionStorage.getItem(PENDING) !== `${kind}:${itemKey}`) return;
      sessionStorage.removeItem(PENDING);
    } catch {
      return;
    }
    void changeSaved(kind, itemKey, true);
  }, [ready, signedIn, kind, itemKey]);

  async function toggle() {
    setFailed(false);
    if (ready && !signedIn) {
      try {
        sessionStorage.setItem(PENDING, `${kind}:${itemKey}`);
      } catch {
        // storage unavailable: they sign in, and press Save again
      }
      // the browser's path keeps the language prefix: the return trip stays in Hindi
      router.push(`/auth/login?next=${encodeURIComponent(window.location.pathname)}`);
      return;
    }
    if (!(await changeSaved(kind, itemKey, !pressed))) setFailed(true);
  }

  return (
    <span className="inline-flex flex-col items-start gap-1">
      <button
        type="button"
        aria-pressed={pressed}
        disabled={!ready}
        onClick={() => void toggle()}
        data-testid={`save-${kind}`}
        className={`inline-flex min-h-11 items-center gap-2 rounded-md border px-4 py-2 text-sm font-semibold disabled:opacity-60 ${colours}`}
      >
        <Bookmark aria-hidden="true" className={`size-4 ${pressed ? "fill-current" : ""}`} />
        {pressed ? labels.saved : labels.save}
      </button>
      {failed && (
        <span role="alert" className="text-sm text-danger">
          {labels.saveFailed}
        </span>
      )}
    </span>
  );
}
