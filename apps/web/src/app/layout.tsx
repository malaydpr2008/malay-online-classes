import type { ReactNode } from "react";

// The <html> element lives in app/[locale]/layout.tsx so `lang` matches the page locale.
// This pass-through root layout only exists for the root not-found page.
export default function RootLayout({ children }: { children: ReactNode }) {
  return children;
}
