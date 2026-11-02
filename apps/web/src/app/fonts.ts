// Self-hosted at build time by next/font (no runtime requests to Google). FR-013.
import { Inter, Noto_Sans_Devanagari } from "next/font/google";

// display "optional": the web font is used only if it is ready within ~100 ms; otherwise the
// system font stays for that page view (the cached font is used from the next page on).
// This guarantees zero font-swap layout shift — the metric-matched fallback relies on Arial,
// which Android phones and Linux don't have (CI measured CLS 0.14 with "swap").

export const inter = Inter({
  subsets: ["latin"],
  display: "optional",
  variable: "--font-inter",
  preload: true, // small (~48 KB) and needed by every page; CSS is inlined, so no contention
});

export const devanagari = Noto_Sans_Devanagari({
  subsets: ["devanagari"],
  weight: ["400", "500", "600", "700"],
  display: "optional",
  variable: "--font-devanagari",
  preload: false, // only needed on Hindi pages; avoid preloading it for English visitors
});
