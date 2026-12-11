import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { RegisterPage } from "@/components/setu/RegisterPage";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale; slug: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "setu" });
  return { title: t("register.title"), robots: { index: false } };
}

/** The link an institute sends (slice 025): its courses and the registration form. Delivery B makes it its public page. */
export default async function Page({ params }: Props) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["setu"]}>
      <div className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6">
        <RegisterPage slug={slug} />
      </div>
    </AuthMessages>
  );
}
