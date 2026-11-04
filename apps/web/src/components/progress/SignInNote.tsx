"use client";

import { X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, usePathname } from "@/i18n/navigation";
import { useProgress } from "@/lib/progress/store";
import type { ProgressLabels } from "./labels";

const DISMISSED = "moc-signin-note-dismissed";

/** A gentle note for Visitors with progress on the device (FR-018). Fixed: it never moves the page. */
export function SignInNote({ labels }: { labels: ProgressLabels }) {
  const { ready, signedIn, lessons } = useProgress();
  const pathname = usePathname();
  const [dismissed, setDismissed] = useState(true);

  useEffect(() => {
    try {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- only known in the browser
      setDismissed(localStorage.getItem(DISMISSED) === "1");
    } catch {
      setDismissed(false);
    }
  }, []);

  if (!ready || signedIn || dismissed || Object.keys(lessons).length === 0) return null;

  function dismiss() {
    setDismissed(true);
    try {
      localStorage.setItem(DISMISSED, "1");
    } catch {
      // not remembered
    }
  }

  return (
    <div
      role="note"
      data-testid="signin-note"
      className="fixed inset-x-4 bottom-20 z-20 mx-auto flex max-w-md items-center gap-3 rounded-lg border border-border bg-surface p-3 text-sm text-text shadow-lg lg:bottom-6"
    >
      <p className="flex-1">
        {labels.signInNote}{" "}
        <Link
          href={`/auth/login?next=${encodeURIComponent(pathname)}`}
          className="font-semibold underline underline-offset-4"
        >
          {labels.signIn}
        </Link>
      </p>
      <button
        type="button"
        onClick={dismiss}
        aria-label={labels.dismiss}
        className="grid size-11 shrink-0 place-items-center rounded-md hover:bg-surface-2"
      >
        <X aria-hidden="true" className="size-4" />
      </button>
    </div>
  );
}
