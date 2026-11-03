import type { Metadata } from "next";
import { devanagari, inter } from "@/app/fonts";
import { NotFoundContent } from "@/components/shell/NotFoundContent";
import "@/styles/globals.css";

// Every unknown path (/random-xyz, /hi/random-xyz, ...) lands here.
// Deliberately static and bilingual: Next 16 only server-renders a 404 when it reads no request
// data (reading the locale makes it a client-only error shell), and a static page works without JS.
export const metadata: Metadata = {
  title: "Page not found · पेज नहीं मिला",
  robots: { index: false },
};

export default function RootNotFound() {
  return (
    <html lang="en" className={`${inter.variable} ${devanagari.variable}`}>
      <body className="bg-bg text-text antialiased">
        <NotFoundContent standalone />
      </body>
    </html>
  );
}
