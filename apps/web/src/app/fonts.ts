// Self-hosted at build time by next/font (no runtime requests to Google). FR-013.
import { Inter, Noto_Sans_Devanagari } from "next/font/google";

export const inter = Inter({
  subsets: ["latin"],
  display: "swap",
  variable: "--font-inter",
  // not preloaded: on slow 4G the preload competed with the render-blocking CSS and delayed first
  // paint; text paints in the metric-matched fallback (adjustFontFallback) and swaps without shift
  preload: false,
});

export const devanagari = Noto_Sans_Devanagari({
  subsets: ["devanagari"],
  weight: ["400", "500", "600", "700"],
  display: "swap",
  variable: "--font-devanagari",
  preload: false, // only needed on Hindi pages; avoid preloading it for English visitors
});
