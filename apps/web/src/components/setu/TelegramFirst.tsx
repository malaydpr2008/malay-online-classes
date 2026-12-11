"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { TelegramConnect } from "@/components/account/TelegramConnect";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";

/** Telegram is mandatory for institutes (V12): the connect page of slice 020, then Continue. */
export function TelegramFirst({
  title,
  body,
  onContinue,
}: {
  title: string;
  body: string;
  /** Asks the API again; false: still not connected. */
  onContinue: () => Promise<boolean>;
}) {
  const t = useTranslations("setu.apply");
  const [missing, setMissing] = useState(false);
  const [pending, setPending] = useState(false);

  async function again() {
    setPending(true);
    setMissing(!(await onContinue()));
    setPending(false);
  }

  return (
    <div className="max-w-xl space-y-6" data-testid="setu-telegram-first">
      <Alert title={title}>{body}</Alert>
      <TelegramConnect required />
      {missing ? <Alert variant="warning">{t("notYet")}</Alert> : null}
      <Button variant="primary" size="lg" loading={pending} onClick={() => void again()}>
        {t("continue")}
      </Button>
    </div>
  );
}
