/** Joins class names, skipping falsy parts. Deliberately not tailwind-merge (home JS budget, 016a research R1). */
export function cn(...parts: (string | false | null | undefined)[]): string {
  return parts.filter(Boolean).join(" ");
}
