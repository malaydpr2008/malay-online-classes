"use client";

import { useEffect, useId, useRef, useState } from "react";
import { type EngagementLabels, fill } from "./labels";
import { buttonClasses } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";

const MAX = 2000;
const SHOW_COUNTER_FROM = 1800;

/** Posting, replying and editing. A failure keeps what was typed (FR-014). */
export function CommentForm({
  labels,
  label,
  placeholder,
  submitLabel,
  initial = "",
  notice,
  focusOnOpen = false,
  onCancel,
  onSubmit,
}: {
  labels: EngagementLabels;
  label: string;
  placeholder: string;
  submitLabel: string;
  initial?: string;
  notice?: string;
  /** The person just opened this form, so their cursor belongs in it. */
  focusOnOpen?: boolean;
  onCancel?: () => void;
  /** Resolves to an error message, or null on success. */
  onSubmit: (text: string) => Promise<string | null>;
}) {
  const id = useId();
  const [text, setText] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const left = MAX - text.length;
  const input = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (focusOnOpen) input.current?.focus();
  }, [focusOnOpen]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (busy || !text.trim()) return;
    setBusy(true);
    setError(null);
    const problem = await onSubmit(text);
    setBusy(false);
    if (problem) setError(problem);
    else setText("");
  }

  return (
    <form onSubmit={(event) => void submit(event)} className="space-y-2">
      <label htmlFor={id} className="sr-only">
        {label}
      </label>
      <Textarea
        id={id}
        value={text}
        rows={3}
        maxLength={MAX}
        dir="auto"
        ref={input}
        placeholder={placeholder}
        data-testid="comment-input"
        onChange={(event) => setText(event.target.value)}
        className="min-h-24"
      />
      {left <= MAX - SHOW_COUNTER_FROM && (
        <p aria-live="polite" className="text-sm text-muted">
          {fill(labels.charsLeft, { count: left })}
        </p>
      )}
      {notice && <p className="text-sm text-muted">{notice}</p>}
      {error && (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <button
          type="submit"
          disabled={busy || !text.trim()}
          data-testid="comment-submit"
          className={buttonClasses({ variant: "accent" })}
        >
          {submitLabel}
        </button>
        {onCancel && (
          <button type="button" onClick={onCancel} className={buttonClasses({ variant: "outline" })}>
            {labels.cancel}
          </button>
        )}
      </div>
    </form>
  );
}
