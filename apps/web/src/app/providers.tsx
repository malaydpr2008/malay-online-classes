"use client";

import { ThemeProvider } from "next-themes";
import { type ReactNode, useEffect } from "react";

// Keep this provider tree tiny: everything here ships to every page (home JS budget < 150 KB).
// Data-fetching providers belong to the features that need them.
export function Providers({ children }: { children: ReactNode }) {
  // Marks the document as interactive (used by E2E tests to avoid clicking before hydration).
  useEffect(() => {
    document.documentElement.dataset.hydrated = "true";
  }, []);

  return (
    // class strategy + inline script from next-themes: the right theme is set before first paint
    <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange storageKey="theme">
      {children}
    </ThemeProvider>
  );
}
