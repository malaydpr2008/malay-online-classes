import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { TellUsForm } from "@/components/donations/client/TellUsForm";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "donate.tellUs" });
  return { title: t("title"), robots: { index: false, follow: true } };
}

/** "Tell us about your donation" (slice 009 US3). The form is this route's only client code. */
export default async function TellUsPage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("donate.tellUs");
  const backHref = locale === "hi" ? "/hi/donate" : "/donate";
  return (
    <div className="mx-auto max-w-2xl px-4 py-10 sm:px-6">
      <nav className="mb-3 text-sm text-muted">
        <Link href="/donate" prefetch={false} className="underline-offset-4 hover:underline">
          {t("back")}
        </Link>
      </nav>
      <h1 className="text-3xl font-bold text-text">{t("title")}</h1>
      <p className="mt-3 mb-6 text-muted">{t("intro")}</p>
      <TellUsForm
        backHref={backHref}
        labels={{
          amount: t("amount"),
          name: t("name"),
          message: t("message"),
          wall: t("wall"),
          wallNote: t("wallNote"),
          submit: t("submit"),
          thanks: t("thanks"),
          later: t("later"),
          error: t("error"),
          amountInvalid: t("amountInvalid"),
          back: t("back"),
        }}
      />
    </div>
  );
}
