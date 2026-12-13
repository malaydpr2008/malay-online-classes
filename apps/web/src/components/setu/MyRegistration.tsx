"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import type { Schemas } from "@moc/api-client";
import { Alert } from "@/components/ui/alert";
import { buttonClasses } from "@/components/ui/button";
import { Link, useRouter } from "@/i18n/navigation";
import { correctRegistration, getMyRegistration, getOpenInstitute, type OpenInstitute } from "@/lib/setu";
import { Loading, Part } from "./parts";
import { RegisterForm } from "./RegisterForm";

type Found = { row: Schemas["MyRegistrationForm"]; institute: OpenInstitute };

async function find(id: number): Promise<Found | null> {
  const { data: row } = await getMyRegistration(id);
  if (!row || row.status === "accepted" || row.status === "declined") return null;
  const { data: institute } = await getOpenInstitute(row.slug);
  return institute ? { row, institute } : null;
}

/** `/institute/my/{id}`: the person who sent a registration corrects it until it is decided (025 US2). */
export function MyRegistration({ id }: { id: number }) {
  const t = useTranslations("setu");
  const router = useRouter();
  const [found, setFound] = useState<Found | "gone" | null>(null);

  useEffect(() => {
    void find(id).then((row) => setFound(row ?? "gone"));
  }, [id]);

  const back = (
    <Link href="/institute/work" prefetch={false} className={buttonClasses({ variant: "outline", size: "lg" })}>
      {t("cancel")}
    </Link>
  );
  return (
    <Part title={t("mine.correctTitle")}>
      {found === null ? (
        <Loading />
      ) : found === "gone" ? (
        <>
          <Alert variant="warning">{t("mine.gone")}</Alert>
          {back}
        </>
      ) : (
        <>
          <p className="font-semibold text-text">{found.institute.name}</p>
          <RegisterForm
            institute={found.institute}
            before={found.row}
            submit={t("details.save")}
            send={(body) => correctRegistration(id, body)}
            onDone={() => router.push("/institute/work")}
          >
            {back}
          </RegisterForm>
        </>
      )}
    </Part>
  );
}
