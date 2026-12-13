import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { DocumentSettingsForm } from "@/components/setu/DocumentSettingsForm";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale; slug: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "setu" });
  return { title: t("documents.settings"), robots: { index: false } };
}

export default async function Page({ params }: Props) {
  setRequestLocale((await params).locale);
  return <DocumentSettingsForm />;
}
