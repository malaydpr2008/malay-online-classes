import type { Metadata } from "next";
import type { ReactNode } from "react";
import { devanagari, inter } from "@/app/fonts";
import "@/styles/globals.css";

export const metadata: Metadata = { robots: { index: false, follow: false } };

/**
 * The embed document (004 research R7): just the player, no site shell, framed by our own pages
 * (Video embed block, course trailer). Outside `[locale]`: the language comes from `?locale=`.
 */
export default function EmbedLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${devanagari.variable} dark`}>
      <body className="m-0 grid min-h-dvh place-items-center bg-video text-on-video">{children}</body>
    </html>
  );
}
