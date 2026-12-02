"use client";

import { Check } from "lucide-react";
import { useState } from "react";
import { toggleComplete, useProgress } from "@/lib/progress/store";
import type { ProgressLabels } from "./labels";
import { buttonClasses } from "@/components/ui/button";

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
  const variant = tone === "video" ? "onVideo" : "outline";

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
      className={buttonClasses({ variant })}
    >
      <Check aria-hidden="true" className={`size-4 ${complete ? "" : "opacity-40"}`} />
      {complete ? labels.completedUndo : labels.markComplete}
    </button>
  );
}
