import { Hourglass } from "lucide-react";
import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { AuthMessages } from "@/components/auth/AuthMessages";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "nav" });
  return { title: t("myLearning"), robots: { index: false } };
}

/** Requires sign-in now (FR-026); progress and "continue learning" arrive in slice 005. */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("comingSoon");
  const section = (await getTranslations("nav"))("myLearning");
  return (
    <AuthMessages extra={["me"]}>
      <AccountShell>
        <div data-testid="coming-soon" className="flex max-w-xl flex-col items-start gap-3">
          <span className="grid size-12 place-items-center rounded-xl bg-accent-soft text-text">
            <Hourglass aria-hidden="true" className="size-6" />
          </span>
          <h2 className="text-xl font-semibold text-text">{t("title", { section })}</h2>
          <p className="text-muted">{t("body")}</p>
        </div>
      </AccountShell>
    </AuthMessages>
  );
}
