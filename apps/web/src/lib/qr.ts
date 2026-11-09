import { encode } from "uqr";

export type QrPath = { size: number; path: string };

const OPTIONS = { ecc: "M", border: 4 } as const;

/**
 * A QR code as one SVG path (slice 009 research R5): dark modules on a light square with a 4-module
 * quiet zone and error correction M (tolerates screen glare). Runs of dark modules in a row become one
 * rectangle, which keeps the inline SVG small. Rendered on the server only.
 */
export function qrPath(text: string): QrPath {
  const { data, size } = encode(text, OPTIONS);
  let path = "";
  data.forEach((row, y) => {
    let x = 0;
    while (x < size) {
      if (!row[x]) {
        x += 1;
        continue;
      }
      const start = x;
      while (x < size && row[x]) x += 1;
      path += `M${start} ${y}h${x - start}v1h-${x - start}z`;
    }
  });
  return { size, path };
}

/** The module matrix (true = dark), including the quiet zone; the unit test decodes it. */
export function qrMatrix(text: string): boolean[][] {
  return encode(text, OPTIONS).data;
}
