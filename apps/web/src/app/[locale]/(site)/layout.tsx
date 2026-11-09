import type { ReactNode } from "react";

/**
 * Every page route lives in this group so the search dialog's slot (`@modal`, slice 010 research R1)
 * belongs to this light layout, not to the locale document: opening the dialog then sends only this
 * segment's payload, not the document shell with its inlined CSS (spike T016: 172 KB → a few KB).
 */
export default function SiteLayout({ children, modal }: { children: ReactNode; modal: ReactNode }) {
  return (
    <>
      {children}
      {modal}
    </>
  );
}
