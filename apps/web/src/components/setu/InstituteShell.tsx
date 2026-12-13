"use client";

import { useTranslations } from "next-intl";
import { createContext, type ReactNode, useCallback, useContext, useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { buttonClasses } from "@/components/ui/button";
import { Link, usePathname, useRouter } from "@/i18n/navigation";
import { getInstitute, type Institute, type Role } from "@/lib/setu";
import { CodeStep } from "./CodeStep";
import { Loading, useRoleNames } from "./parts";
import { TelegramFirst } from "./TelegramFirst";

type Value = {
  institute: Institute;
  setInstitute: (institute: Institute) => void;
  /** Asks again, for example when an answer said the code is needed. */
  reload: () => Promise<Institute | undefined>;
  isHead: boolean;
  /** A head in an institute that isn't paused: shows the buttons. The API decides again. */
  mayChange: boolean;
  /** Head or front desk: courses, registrations and students (slice 025). */
  isDesk: boolean;
  mayDesk: boolean;
};

const InstituteContext = createContext<Value | null>(null);

export function useInstitute() {
  const value = useContext(InstituteContext);
  if (!value) throw new Error("useInstitute() outside <InstituteShell>");
  return value;
}

const DESK = ["head", "front_desk"] as const satisfies readonly Role[];
// no roles: for everybody
const PARTS = [
  { path: "", key: "overview", roles: [] },
  { path: "/today", key: "today", roles: [...DESK, "teacher"] }, // slice 026: attendance
  { path: "/registrations", key: "registrations", roles: DESK },
  { path: "/students", key: "students", roles: DESK },
  { path: "/documents", key: "documents", roles: DESK }, // slice 026
  { path: "/courses", key: "courses", roles: DESK },
  { path: "/courses", key: "batches", roles: ["teacher"] }, // a teacher's own; the desk has them under its courses
  { path: "/page", key: "page", roles: ["head", "page_manager"] },
  { path: "/people", key: "people", roles: [] },
  { path: "/details", key: "details", roles: [] },
  { path: "/records", key: "records", roles: ["head"] },
] as const satisfies readonly { path: string; key: string; roles: readonly Role[] }[];

/**
 * The frame of `/institute/work/{slug}/…` (024): signed in, one of its people, Telegram and code for a head. Which of these is
 * missing is the API's `gate`; until it is open the pages inside aren't rendered at all.
 */
export function InstituteShell({ slug, children }: { slug: string; children: ReactNode }) {
  const t = useTranslations("setu");
  const router = useRouter();
  const pathname = usePathname();
  const roleNames = useRoleNames();
  const [institute, setInstitute] = useState<Institute | "missing" | "failed" | null>(null);

  const reload = useCallback(
    () =>
      getInstitute(slug).then(({ data, status }) => {
        if (status === 401 || status === 403) {
          const next = window.location.pathname + window.location.search;
          router.replace({ pathname: "/auth/login", query: { next } });
        } else setInstitute(data ?? (status === 404 ? "missing" : "failed"));
        return data;
      }),
    [router, slug],
  );

  useEffect(() => {
    void reload();
  }, [reload]);

  if (institute === null || typeof institute === "string") {
    return (
      <section className="mx-auto w-full max-w-5xl space-y-5 px-4 py-10 sm:px-6">
        <h1 className="text-3xl font-bold text-text">{t("title")}</h1>
        {institute === null ? (
          <Loading />
        ) : (
          <>
            <Alert variant="warning">{t(institute === "missing" ? "shell.missing" : "loadFailed")}</Alert>
            <Link href="/institute/work" prefetch={false} className={buttonClasses({ variant: "outline" })}>
              {t("apply.back")}
            </Link>
          </>
        )}
      </section>
    );
  }

  const isHead = institute.roles.includes("head");
  const has = (roles: readonly Role[]) => roles.some((role) => institute.roles.includes(role));
  const isDesk = has(DESK);
  const approved = institute.status === "approved";
  const open = institute.gate === "open";
  const parts = PARTS.filter(({ key, roles }) => (!roles.length || has(roles)) && !(key === "batches" && isDesk));
  return (
    <section className="mx-auto w-full max-w-5xl px-4 py-10 sm:px-6" data-testid="setu-institute">
      <p className="text-base">
        <Link
          href={{ pathname: "/institute/work", query: { list: "1" } }}
          prefetch={false}
          className="inline-flex min-h-11 items-center font-semibold text-text underline"
        >
          <span aria-hidden="true">←&nbsp;</span>
          {t("title")}
        </Link>
      </p>
      <h1 className="mt-1 text-3xl font-bold break-words text-text">{institute.name}</h1>
      <p className="mt-1 text-muted">{t("shell.yourRoles", { roles: roleNames(institute.roles) })}</p>
      {open ? (
        // 026a: the parts wrap onto more lines, so on a phone all of them are seen (no sideways strip)
        <nav aria-label={t("shell.nav.label")} className="mt-6 flex flex-wrap gap-1 border-b border-border pb-2">
          {parts.map(({ path, key }) => {
            const href = `/institute/work/${slug}${path}`;
            const active = pathname === href || (path !== "" && pathname.startsWith(`${href}/`));
            return (
              <Link
                key={key}
                href={href}
                prefetch={false}
                aria-current={active ? "page" : undefined}
                className={`inline-flex min-h-11 items-center rounded-md px-3 text-base font-semibold whitespace-nowrap ${
                  active ? "bg-accent-soft text-text" : "text-muted hover:bg-surface-2 hover:text-text"
                }`}
              >
                {t(`shell.nav.${key}`)}
              </Link>
            );
          })}
        </nav>
      ) : null}
      <div className="mt-8 space-y-6">
        {open && institute.status === "paused" ? (
          <Alert variant="warning">{t("shell.paused", { reason: institute.reason })}</Alert>
        ) : null}
        {open ? (
          <InstituteContext.Provider
            value={{
              institute,
              setInstitute,
              reload,
              isHead,
              mayChange: isHead && approved,
              isDesk,
              mayDesk: isDesk && approved,
            }}
          >
            {children}
          </InstituteContext.Provider>
        ) : institute.gate === "telegram" ? (
          <TelegramFirst
            title={t("gate.telegramTitle")}
            body={t("gate.telegramBody")}
            onContinue={async () => (await reload())?.gate !== "telegram"}
          />
        ) : (
          <CodeStep onDone={reload} />
        )}
      </div>
    </section>
  );
}
