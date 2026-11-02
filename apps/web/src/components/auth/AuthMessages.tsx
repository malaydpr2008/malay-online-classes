import { NextIntlClientProvider } from "next-intl";
import { getMessages } from "next-intl/server";
import type { ReactNode } from "react";

/**
 * Gives the auth/account client components their messages (auth.*, plus common for labels).
 * Pages wrap their forms in this instead of adding `auth` to the global client namespaces,
 * so other pages never ship these strings.
 */
export async function AuthMessages({ children, extra = [] }: { children: ReactNode; extra?: string[] }) {
  const all = await getMessages();
  const pick = ["common", "auth", ...extra];
  const messages = Object.fromEntries(pick.map((ns) => [ns, all[ns]]));
  return <NextIntlClientProvider messages={messages}>{children}</NextIntlClientProvider>;
}
