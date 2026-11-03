"use client";

import { AArrowDown, AArrowUp } from "lucide-react";
import { useSyncExternalStore } from "react";
import { READER_SIZE_KEY, READER_SIZES, type ReaderSize } from "../reader-size";

const listeners = new Set<() => void>();

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function currentSize(targetId: string): ReaderSize {
  const value = document.getElementById(targetId)?.dataset.readerSize;
  return value === "sm" || value === "lg" ? value : "md";
}

/** Smaller / larger text for the lesson reader (FR-022), remembered on the device. Route-local. */
export function ReaderControls({
  targetId,
  labels,
}: {
  targetId: string;
  labels: { group: string; smaller: string; larger: string };
}) {
  // the size lives on the reader element (set before first paint by readerSizeScript)
  const size = useSyncExternalStore(
    subscribe,
    () => currentSize(targetId),
    () => "md" as ReaderSize,
  );

  function apply(next: ReaderSize) {
    const element = document.getElementById(targetId);
    if (element) element.dataset.readerSize = next;
    try {
      localStorage.setItem(READER_SIZE_KEY, next);
    } catch {
      // private mode: the size just isn't remembered
    }
    listeners.forEach((listener) => listener());
  }

  const index = READER_SIZES.indexOf(size);
  const button =
    "grid size-11 place-items-center rounded-md border border-border bg-surface text-text hover:bg-surface-2 disabled:opacity-40";
  return (
    <div role="group" aria-label={labels.group} className="flex gap-2">
      <button
        type="button"
        className={button}
        aria-label={labels.smaller}
        disabled={index === 0}
        onClick={() => apply(READER_SIZES[index - 1] ?? "sm")}
      >
        <AArrowDown aria-hidden="true" className="size-5" />
      </button>
      <button
        type="button"
        className={button}
        aria-label={labels.larger}
        disabled={index === READER_SIZES.length - 1}
        onClick={() => apply(READER_SIZES[index + 1] ?? "lg")}
      >
        <AArrowUp aria-hidden="true" className="size-5" />
      </button>
    </div>
  );
}
