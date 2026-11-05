"use client";

import { useEffect, useId, useRef, useState } from "react";
import { type EngagementLabels, fill } from "./labels";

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
      <textarea
        id={id}
        value={text}
        rows={3}
        maxLength={MAX}
        dir="auto"
        ref={input}
        placeholder={placeholder}
        data-testid="comment-input"
        onChange={(event) => setText(event.target.value)}
        className="w-full rounded-md border border-border bg-surface px-3 py-2 text-base text-text placeholder:text-muted focus-visible:ring-2 focus-visible:ring-focus focus-visible:outline-none"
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
          className="min-h-11 rounded-md bg-accent px-4 py-2 text-sm font-semibold text-on-accent disabled:opacity-60"
        >
          {submitLabel}
        </button>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="min-h-11 rounded-md border border-border px-4 py-2 text-sm font-semibold text-text hover:bg-surface-2"
          >
            {labels.cancel}
          </button>
        )}
      </div>
    </form>
  );
}
