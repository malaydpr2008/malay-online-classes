import type { ReactNode } from "react";
import { Footer } from "./Footer";
import { Header } from "./Header";
import { MobileTabBar } from "./MobileTabBar";
import { SkipLink } from "./SkipLink";

/** Header, main landmark, footer and mobile tab bar shared by every page. */
export function SiteShell({ children, devStatus }: { children: ReactNode; devStatus?: ReactNode }) {
  return (
    <>
      <SkipLink />
      <Header />
      {/* bottom padding keeps content clear of the fixed mobile tab bar (4rem + 1px border + safe area), with room to spare */}
      <main
        id="main"
        tabIndex={-1}
        className="pb-[calc(4.5rem+env(safe-area-inset-bottom))] outline-none md:pb-0"
      >
        {children}
      </main>
      <Footer devStatus={devStatus} />
      <MobileTabBar />
    </>
  );
}
