import { NextIntlClientProvider } from "next-intl";
import { getMessages } from "next-intl/server";
import type { ReactNode } from "react";

type Messages = Record<string, unknown>;

/** `all` reduced to the namespaces in `pick`; a dotted name ("cms.languageBadge") keeps only that part. */
function picked(all: Messages, pick: string[]): Messages {
  const messages: Messages = {};
  for (const name of pick) {
    const [ns = name, ...rest] = name.split(".");
    if (rest.length === 0) {
      messages[ns] = all[ns];
      continue;
    }
    let source = all[ns] as Messages | undefined;
    let target = (messages[ns] ??= {}) as Messages;
    rest.forEach((part, index) => {
      if (index === rest.length - 1) target[part] = source?.[part];
      else {
        source = source?.[part] as Messages | undefined;
        target = (target[part] ??= {}) as Messages;
      }
    });
  }
  return messages;
}

/**
 * Gives the auth/account client components their messages (auth.*, plus common for labels).
 * Pages wrap their forms in this instead of adding `auth` to the global client namespaces,
 * so other pages never ship these strings. `extra` may name part of a namespace ("cms.languageBadge").
 */
export async function AuthMessages({ children, extra = [] }: { children: ReactNode; extra?: string[] }) {
  const all = (await getMessages()) as Messages;
  const messages = picked(all, ["common", "auth", ...extra]);
  return <NextIntlClientProvider messages={messages as never}>{children}</NextIntlClientProvider>;
}
