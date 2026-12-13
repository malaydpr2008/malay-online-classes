import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { SetuHome } from "@/components/setu/SetuHome";
import type { Locale } from "@/i18n/routing";
import { getCentre } from "@/lib/institute-centre";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "setu" });
  return { title: t("title"), robots: { index: false } };
}

/** The institute service (formerly Vidya Setu) for the signed-in person (slice 024): their institutes, and the way to open one. */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me", "setu"]}>
      <AccountShell>
        <SetuHome registerOpen={Boolean((await getCentre())?.registration_open)} />
      </AccountShell>
    </AuthMessages>
  );
}
