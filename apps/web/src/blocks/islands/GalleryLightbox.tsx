"use client";

import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import type { CmsImage } from "@/lib/cms";

type Labels = { open: string; close: string; previous: string; next: string; counter: string };
type Item = { image: CmsImage; caption: string };

const fill = (template: string, index: number, total: number) =>
  template.replace("{index}", String(index)).replace("{total}", String(total));

/**
 * #13 Gallery, lightbox variant: a grid of buttons opening a native modal <dialog> (focus trap,
 * Esc to close, focus returns to the thumbnail). Only pages with this block load this island.
 */
export function GalleryLightbox({ items, labels }: { items: Item[]; labels: Labels }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const thumbs = useRef<(HTMLButtonElement | null)[]>([]);
  const [current, setCurrent] = useState<number | null>(null);
  const total = items.length;

  const show = useCallback((index: number) => setCurrent(((index % total) + total) % total), [total]);

  useEffect(() => {
    const el = dialog.current;
    if (current !== null && el && !el.open) el.showModal();
  }, [current]);

  function close() {
    const index = current;
    dialog.current?.close();
    setCurrent(null);
    if (index !== null) thumbs.current[index]?.focus();
  }

  const item = current !== null ? items[current] : undefined;

  return (
    <>
      <ul className="grid grid-cols-2 gap-3 md:grid-cols-3">
        {items.map((entry, i) => (
          <li key={i}>
            <button
              type="button"
              ref={(el) => {
                thumbs.current[i] = el;
              }}
              aria-label={`${fill(labels.open, i + 1, total)}${entry.image.alt ? `: ${entry.image.alt}` : ""}`}
              onClick={() => show(i)}
              className="block w-full overflow-hidden rounded-lg"
            >
              {/* eslint-disable-next-line @next/next/no-img-element -- Wagtail rendition */}
              <img
                src={entry.image.src}
                width={entry.image.width}
                height={entry.image.height}
                alt=""
                loading="lazy"
                decoding="async"
                className="aspect-[4/3] h-auto w-full object-cover transition-transform duration-[var(--duration-base)] hover:scale-105"
              />
            </button>
          </li>
        ))}
      </ul>
      {/* Backdrop click closes; keyboard users use Esc or the close button. */}
      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions */}
      <dialog
        ref={dialog}
        aria-label={
          item ? item.image.alt || item.caption || fill(labels.counter, (current ?? 0) + 1, total) : undefined
        }
        onClose={() => setCurrent(null)}
        onClick={(event) => event.target === dialog.current && close()}
        onKeyDown={(event) => {
          if (event.key === "ArrowRight") show((current ?? 0) + 1);
          if (event.key === "ArrowLeft") show((current ?? 0) - 1);
        }}
        className="m-auto max-h-[92dvh] w-[min(64rem,94vw)] rounded-xl bg-surface p-0 text-text shadow-lg backdrop:bg-black/80"
      >
        {item && (
          <figure className="relative">
            {/* eslint-disable-next-line @next/next/no-img-element -- Wagtail rendition */}
            <img
              src={item.image.src}
              srcSet={item.image.sources.find((s) => s.type === "image/webp")?.srcset}
              sizes="94vw"
              width={item.image.width}
              height={item.image.height}
              alt={item.image.alt}
              className="max-h-[80dvh] w-full object-contain"
            />
            <figcaption className="flex items-center justify-between gap-4 px-4 py-3 text-sm text-muted">
              <span>{item.caption}</span>
              <span aria-live="polite">{fill(labels.counter, (current ?? 0) + 1, total)}</span>
            </figcaption>
            <div className="absolute inset-x-2 top-1/2 flex -translate-y-1/2 justify-between">
              <button
                type="button"
                aria-label={labels.previous}
                onClick={() => show((current ?? 0) - 1)}
                className="grid size-11 place-items-center rounded-full bg-surface/90 text-text shadow-md"
              >
                <ChevronLeft aria-hidden="true" className="size-6" />
              </button>
              <button
                type="button"
                aria-label={labels.next}
                onClick={() => show((current ?? 0) + 1)}
                className="grid size-11 place-items-center rounded-full bg-surface/90 text-text shadow-md"
              >
                <ChevronRight aria-hidden="true" className="size-6" />
              </button>
            </div>
            <button
              type="button"
              aria-label={labels.close}
              onClick={close}
              className="absolute end-2 top-2 grid size-11 place-items-center rounded-full bg-surface/90 text-text shadow-md"
            >
              <X aria-hidden="true" className="size-5" />
            </button>
          </figure>
        )}
      </dialog>
    </>
  );
}
