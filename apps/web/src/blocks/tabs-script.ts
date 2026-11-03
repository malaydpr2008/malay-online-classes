/** A block id made safe for HTML ids and ARIA references (letters, digits, `-`, `_`). */
export function domId(id: string): string {
  return id.replace(/[^\w-]/g, "-");
}
