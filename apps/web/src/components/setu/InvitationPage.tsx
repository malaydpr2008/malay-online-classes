"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { useMe } from "@/components/account/AccountShell";
import { ErrorSummary } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { useRouter } from "@/i18n/navigation";
import { acceptInvitation, getInvitation, type Invitation } from "@/lib/setu";
import { Loading, Part, useProblem, useRoleNames } from "./parts";

/** `/institute/invite/{token}`: who invites, as what, and Accept (024 US2). The account is chosen by signing in. */
export function InvitationPage({ token }: { token: string }) {
  const t = useTranslations("setu");
  const { me } = useMe();
  const router = useRouter();
  const roleNames = useRoleNames();
  const problem = useProblem();
  const [found, setFound] = useState<Invitation | "gone" | "failed" | null>(null);
  const [error, setError] = useState<string>();
  const [pending, setPending] = useState(false);

  useEffect(() => {
    void getInvitation(token).then(({ data, status }) => setFound(data ?? (status === 404 ? "gone" : "failed")));
  }, [token]);

  async function accept() {
    setPending(true);
    setError(undefined);
    const answer = await acceptInvitation(token);
    if (answer.data) return router.push(`/institute/work/${answer.data.slug}`);
    setPending(false);
    if (answer.status === 404) return setFound("gone");
    setError(problem(answer));
  }

  return (
    <Part title={t("invite.title")}>
      {found === null ? (
        <Loading />
      ) : found === "gone" ? (
        <Alert variant="warning">{t("invite.gone")}</Alert>
      ) : found === "failed" ? (
        <Alert variant="warning">{t("loadFailed")}</Alert>
      ) : (
        <div className="max-w-xl space-y-5" data-testid="setu-invitation">
          <p className="text-lg text-text">
            {t("invite.body", {
              institute: found.institute,
              city: found.city,
              roles: roleNames(found.roles),
            })}
          </p>
          <p className="text-muted">{t("invite.account", { email: me.email })}</p>
          <ErrorSummary errors={error ? [error] : []} />
          <Button size="lg" loading={pending} onClick={() => void accept()}>
            {t("invite.accept")}
          </Button>
        </div>
      )}
    </Part>
  );
}
