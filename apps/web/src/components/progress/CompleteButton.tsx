"use client";

import { Check } from "lucide-react";
import { useState } from "react";
import { toggleComplete, useProgress } from "@/lib/progress/store";
import type { ProgressLabels } from "./labels";

/** Mark complete, with undo (FR-008). A real toggle: its state is exposed to assistive technology. */
export function CompleteButton({
  lessonKey,
  labels,
  tone = "page",
}: {
  lessonKey: string;
  labels: ProgressLabels;
  tone?: "page" | "video";
}) {
  const { lessons } = useProgress();
  const [busy, setBusy] = useState(false);
  const complete = Boolean(lessons[lessonKey]?.completed_at);
  const colours = tone === "video" ? "border-on-video text-on-video" : "border-border text-text hover:bg-surface-2";

  async function toggle() {
    setBusy(true);
    await toggleComplete(lessonKey, !complete).catch(() => null);
    setBusy(false);
  }

  return (
    <button
      type="button"
      aria-pressed={complete}
      disabled={busy}
      onClick={() => void toggle()}
      data-testid="mark-complete"
      className={`inline-flex min-h-11 items-center gap-2 rounded-md border px-4 py-2 text-sm font-semibold disabled:opacity-60 ${colours}`}
    >
      <Check aria-hidden="true" className={`size-4 ${complete ? "" : "opacity-40"}`} />
      {complete ? labels.completedUndo : labels.markComplete}
    </button>
  );
}
