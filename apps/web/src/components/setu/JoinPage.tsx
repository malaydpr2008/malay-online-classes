"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import { useMe } from "@/components/account/AccountShell";
import { ErrorSummary, TextField } from "@/components/auth/fields";
import { Button } from "@/components/ui/button";
import { Radio } from "@/components/ui/choice";
import { useRouter } from "@/i18n/navigation";
import { getSlip, joinStudent, type Slip } from "@/lib/setu";
import { Loading, Part, useProblem } from "./parts";

/** As it goes into the address: people type spaces and the dash. */
const plain = (typed: string) => typed.replace(/[^0-9a-z]/gi, "");

/** `/institute/join` and, from the QR on the slip, `/institute/join/{code}` (025 US5): one code, one connection. */
export function JoinPage({ code = "" }: { code?: string }) {
  const t = useTranslations("setu");
  const { me } = useMe();
  const router = useRouter();
  const problem = useProblem();
  const scanned = plain(code);
  const [typed, setTyped] = useState(code);
  const [slip, setSlip] = useState<Slip | null>(null);
  const [looking, setLooking] = useState(Boolean(scanned));
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string>();

  const look = useCallback(
    (which: string) =>
      getSlip(which).then((answer) => {
        setSlip(answer.data ?? null);
        setError(answer.data ? undefined : problem(answer.status === 404 ? { ...answer, code: "slip_gone" } : answer));
        setLooking(false);
        setPending(false);
      }),
    [problem],
  );

  useEffect(() => {
    if (scanned) void look(scanned);
  }, [scanned, look]);

  function find(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!plain(typed)) return setError(t("errors.required"));
    setPending(true);
    void look(plain(typed));
  }

  async function connect(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const relation = new FormData(event.currentTarget).get("relation");
    if (relation !== "self" && relation !== "parent") return setError(t("join.whoMissing"));
    setPending(true);
    const answer = await joinStudent(plain(typed), relation);
    if (answer.status === 204) return router.push("/institute/work");
    setPending(false);
    setError(problem(answer));
    if (answer.code === "slip_gone") setSlip(null);
  }

  function another() {
    setSlip(null);
    setTyped("");
    setError(undefined);
  }

  const errors = <ErrorSummary errors={error ? [error] : []} />;
  return (
    <Part title={t("join.title")} intro={t("join.intro")}>
      {looking ? (
        <Loading />
      ) : slip ? (
        <form onSubmit={connect} noValidate className="max-w-xl space-y-5" data-testid="setu-slip">
          <p className="text-lg text-text">{t("join.found", { name: slip.name, institute: slip.institute })}</p>
          {errors}
          <fieldset>
            <legend className="font-semibold text-text">{t("join.who")}</legend>
            <Radio name="relation" value="parent" label={t("join.parent", { name: slip.name })} />
            <Radio name="relation" value="self" label={t("join.self", { name: slip.name })} />
          </fieldset>
          <p className="text-muted">{t("join.account", { email: me.email })}</p>
          <div className="flex flex-wrap gap-3">
            <Button type="submit" size="lg" loading={pending}>
              {t("join.connect")}
            </Button>
            <Button variant="outline" size="lg" disabled={pending} onClick={another}>
              {t("join.other")}
            </Button>
          </div>
        </form>
      ) : (
        <form onSubmit={find} noValidate className="max-w-sm space-y-5" aria-label={t("join.title")}>
          {errors}
          <TextField
            label={t("join.code")}
            hint={t("join.codeHint")}
            name="code"
            value={typed}
            maxLength={12}
            autoComplete="off"
            autoCapitalize="characters"
            spellCheck={false}
            onChange={(event) => setTyped(event.target.value)}
          />
          <Button type="submit" size="lg" loading={pending}>
            {t("join.next")}
          </Button>
        </form>
      )}
    </Part>
  );
}
