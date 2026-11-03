"use client";

import { type ReactNode, useEffect } from "react";

// Keep this provider tree tiny: everything here ships to every page (home JS budget < 150 KB).
// Data-fetching providers belong to the features that need them.
export function Providers({ script, children }: { script: string; children: ReactNode }) {
  // Marks the document as interactive (used by E2E tests to avoid clicking before hydration).
  useEffect(() => {
    document.documentElement.dataset.hydrated = "true";
  }, []);

  return (
    <>
      {/* The shell's one inline script (theme before first paint + progressive enhancement), passed in as a
          prop so its text ships in the HTML, not in this chunk. Executable only as server-rendered HTML:
          when React itself creates the tag (client-rendered 404s) it is a data block, which React allows and
          which would not run anyway. */}
      <script
        suppressHydrationWarning
        type={typeof window === "undefined" ? undefined : "application/json"}
        dangerouslySetInnerHTML={{ __html: script }}
      />
      {children}
    </>
  );
}
