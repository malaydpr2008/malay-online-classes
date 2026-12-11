import { setRequestLocale } from "next-intl/server";
import type { ReactNode } from "react";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { InstituteShell } from "@/components/setu/InstituteShell";
import type { Locale } from "@/i18n/routing";

type Props = { children: ReactNode; params: Promise<{ locale: string; slug: string }> };

/** Inside one institute (slice 024). The frame stays while its parts change, so the gate is asked once. */
export default async function Layout({ children, params }: Props) {
  const { locale, slug } = await params;
  setRequestLocale(locale as Locale);
  return (
    <AuthMessages extra={["me", "setu"]}>
      <InstituteShell slug={slug}>{children}</InstituteShell>
    </AuthMessages>
  );
}
