import { NextIntlClientProvider } from "next-intl";
import { getMessages } from "next-intl/server";
import type { ReactNode } from "react";

/**
 * Gives the search client components their strings (`search.*`) on the search routes only, instead of
 * adding the namespace to every page's client messages (slice 010, as AuthMessages does for auth).
 */
export async function SearchMessages({ children }: { children: ReactNode }) {
  const all = await getMessages();
  return <NextIntlClientProvider messages={{ search: all.search }}>{children}</NextIntlClientProvider>;
}
