import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { ReceiptForm } from "@/components/setu/ReceiptForm";
import type { Locale } from "@/i18n/routing";

type Props = {
  params: Promise<{ locale: Locale; slug: string }>;
  searchParams: Promise<{ student?: string }>;
};

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "setu" });
  return { title: t("documents.newReceipt"), robots: { index: false } };
}

export default async function Page({ params, searchParams }: Props) {
  setRequestLocale((await params).locale);
  const student = Number((await searchParams).student);
  return <ReceiptForm student={Number.isInteger(student) && student > 0 ? student : undefined} />;
}
