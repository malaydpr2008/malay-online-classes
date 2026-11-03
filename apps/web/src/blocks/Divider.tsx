import type { BlockProps } from "./types";

/** #32 Divider / spacer — purely visual; only the line style is announced as a separator. */
export function Divider({ value }: BlockProps<"divider">) {
  switch (value.style) {
    case "line":
      return <hr className="border-border" />;
    case "dots":
      return (
        <div aria-hidden="true" className="flex justify-center gap-3">
          {[0, 1, 2].map((i) => (
            <span key={i} className="size-1.5 rounded-full bg-muted" />
          ))}
        </div>
      );
    case "wave":
      return (
        <svg aria-hidden="true" viewBox="0 0 1200 24" preserveAspectRatio="none" className="h-6 w-full text-border">
          <path
            d="M0 12 C 100 0, 200 24, 300 12 S 500 0, 600 12 S 800 24, 900 12 S 1100 0, 1200 12"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          />
        </svg>
      );
    default:
      return <div aria-hidden="true" className="h-8" />;
  }
}
