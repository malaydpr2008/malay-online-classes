import type { ReactNode } from "react";
import { cn } from "../cn";
// Empty-state line drawings (slice 016a R11, clarification 3): original, drawn in code, in the site's colours.
// Lines use the current text colour (muted), highlights the accent token, so they follow light and dark themes.
// Decorative only: aria-hidden. Keep each under 2 KB of markup (ui-kit.test.tsx).

function Art({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 160 120"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={cn("h-28 w-auto text-muted", className)}
    >
      {children}
    </svg>
  );
}

/** Highlight strokes in the saffron accent. */
function Hi({ children }: { children: ReactNode }) {
  return <g className="text-accent">{children}</g>;
}

type ArtProps = { className?: string };

/** An open book with a bookmark ribbon (My Learning). */
export function LearningArt({ className }: ArtProps) {
  return (
    <Art className={className}>
      <path d="M80 36c-12-8-30-10-48-8v60c18-2 36 0 48 8 12-8 30-10 48-8V28c-18-2-36 0-48 8Z" />
      <path d="M80 36v60" />
      <path d="M44 46h22M44 56h22M44 66h16M94 46h22M94 56h22" />
      <Hi>
        <path d="M104 26v28l7-6 7 6V24" />
      </Hi>
      <path d="M24 102h112" opacity=".4" />
    </Art>
  );
}

/** A magnifier over two cards (no search results). */
export function SearchArt({ className }: ArtProps) {
  return (
    <Art className={className}>
      <rect x="22" y="30" width="62" height="44" rx="8" />
      <rect x="34" y="46" width="62" height="44" rx="8" />
      <path d="M44 62h30M44 72h20" />
      <Hi>
        <circle cx="108" cy="50" r="20" />
        <path d="m123 65 16 16" />
      </Hi>
      <path d="M20 104h120" opacity=".4" />
    </Art>
  );
}

/** Speech bubble with a question mark (My questions, Q&A). */
export function QuestionsArt({ className }: ArtProps) {
  return (
    <Art className={className}>
      <path d="M30 26h76a10 10 0 0 1 10 10v36a10 10 0 0 1-10 10H62L44 96V82H30a10 10 0 0 1-10-10V36a10 10 0 0 1 10-10Z" />
      <Hi>
        <path d="M60 46a8 8 0 1 1 12 7c-3 2-4 3-4 7M68 68h.01" />
      </Hi>
      <path d="M124 52h12a6 6 0 0 1 6 6v20a6 6 0 0 1-6 6h-4v8l-10-8h-6" opacity=".6" />
    </Art>
  );
}

/** Two overlapping bubbles with lines (an empty discussion). */
export function DiscussionArt({ className }: ArtProps) {
  return (
    <Art className={className}>
      <path d="M26 24h62a8 8 0 0 1 8 8v28a8 8 0 0 1-8 8H54L40 80V68H26a8 8 0 0 1-8-8V32a8 8 0 0 1 8-8Z" />
      <path d="M34 40h44M34 52h28" />
      <Hi>
        <path d="M134 50H82a8 8 0 0 0-8 8v24a8 8 0 0 0 8 8h28l14 10V90h10a8 8 0 0 0 8-8V58a8 8 0 0 0-8-8Z" />
        <path d="M90 66h36M90 76h20" />
      </Hi>
    </Art>
  );
}

/** A bookmark on a stack of pages (saved lessons). */
export function BookmarksArt({ className }: ArtProps) {
  return (
    <Art className={className}>
      <rect x="44" y="22" width="72" height="80" rx="8" />
      <path d="M36 32v66a8 8 0 0 0 8 8h64" opacity=".6" />
      <path d="M58 62h44M58 74h44M58 86h28" />
      <Hi>
        <path d="M86 22v26l9-7 9 7V22" />
      </Hi>
    </Art>
  );
}

/** A signpost on a path (page not found). */
export function NotFoundArt({ className }: ArtProps) {
  return (
    <Art className={className}>
      <path d="M80 20v84" />
      <Hi>
        <path d="M80 30h38l10 9-10 9H80" />
      </Hi>
      <path d="M80 56H42l-10 9 10 9h38" />
      <path d="M50 104h60M22 104h14M124 104h14" opacity=".4" />
    </Art>
  );
}

/** An unplugged cable (something went wrong). */
export function ErrorArt({ className }: ArtProps) {
  return (
    <Art className={className}>
      <path d="M14 60h30" />
      <rect x="44" y="48" width="22" height="24" rx="4" />
      <path d="M66 54h8M66 66h8" />
      <Hi>
        <path d="M84 48l6-8M96 44l-1-10M90 72l6 8" />
      </Hi>
      <rect x="100" y="48" width="22" height="24" rx="4" />
      <path d="M122 60h24" />
    </Art>
  );
}
