import type { ReactNode } from "react";

// Placeholder root layout (T016). Replaced by the locale layout in US2 (T042).
export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
