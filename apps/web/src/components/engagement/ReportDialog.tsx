"use client";

import { useId, useRef, useState } from "react";
import { type ReportReason, reportComment } from "@/lib/engagement/api";
import type { EngagementLabels } from "./labels";
import { buttonClasses } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";
import { Radio } from "@/components/ui/choice";
import { Label } from "@/components/ui/field";

const REASONS: { value: ReportReason; label: keyof EngagementLabels }[] = [
  { value: "spam", label: "reasonSpam" },
  { value: "abuse", label: "reasonAbuse" },
  { value: "inappropriate", label: "reasonInappropriate" },
  { value: "other", label: "reasonOther" },
];

/** A native dialog: focus trap, Escape and the backdrop come with it, and no library is needed. */
export function ReportButton({
  commentId,
  reported,
  labels,
  actionClass,
}: {
  commentId: number;
  reported: boolean;
  labels: EngagementLabels;
  actionClass: string;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const noteId = useId();
  const [done, setDone] = useState(reported);
  const [thanks, setThanks] = useState(false);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);

  if (done) {
    return (
      <span role={thanks ? "status" : undefined} className="px-2 text-sm text-muted">
        {thanks ? labels.reportThanks : labels.reported}
      </span>
    );
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setFailed(false);
    const ok = await reportComment(
      commentId,
      form.get("reason") as ReportReason,
      String(form.get("note") ?? "").trim(),
    );
    setBusy(false);
    if (!ok) {
      setFailed(true);
      return;
    }
    dialog.current?.close();
    setThanks(true);
    setDone(true);
  }

  return (
    <>
      <button type="button" className={actionClass} onClick={() => dialog.current?.showModal()}>
        {labels.report}
      </button>
      <dialog
        ref={dialog}
        aria-labelledby={`${noteId}-title`}
        data-testid="report-dialog"
        className="m-auto w-[min(28rem,calc(100vw-2rem))] rounded-xl border border-border bg-surface p-6 text-text shadow-lg backdrop:bg-overlay/60"
      >
        <form onSubmit={(event) => void submit(event)} className="space-y-4">
          <h3 id={`${noteId}-title`} className="text-lg font-semibold">
            {labels.reportTitle}
          </h3>
          <fieldset className="space-y-2">
            <legend className="sr-only">{labels.reportTitle}</legend>
            {REASONS.map(({ value, label }, index) => (
              <Radio
                key={value}
                name="reason"
                value={value}
                defaultChecked={index === 0}
                required
                label={labels[label]}
              />
            ))}
          </fieldset>
          <div>
            <Label htmlFor={noteId} className="mb-1.5 block">
              {labels.reportNote}
            </Label>
            <Textarea id={noteId} name="note" rows={2} maxLength={300} dir="auto" className="min-h-20" />
          </div>
          {failed && (
            <p role="alert" className="text-sm text-danger">
              {labels.actionFailed}
            </p>
          )}
          <div className="flex flex-wrap justify-end gap-2">
            <button
              type="button"
              onClick={() => dialog.current?.close()}
              className={buttonClasses({ variant: "outline" })}
            >
              {labels.cancel}
            </button>
            <button type="submit" disabled={busy} className={buttonClasses({ variant: "accent" })}>
              {labels.reportSend}
            </button>
          </div>
        </form>
      </dialog>
    </>
  );
}
