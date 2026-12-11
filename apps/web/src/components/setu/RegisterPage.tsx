"use client";

import { useLocale, useTranslations } from "next-intl";
import { useCallback, useEffect, useRef, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link, usePathname } from "@/i18n/navigation";
import { getMe, type Me } from "@/lib/me";
import { getOpenInstitute, type OpenInstitute, sendRegistration } from "@/lib/setu";
import { Loading } from "./parts";
import { RegisterForm } from "./RegisterForm";

type Found = { institute: OpenInstitute; me: Me | null };

/** `/institutes/{slug}`: the link an institute sends (025 US2). Anybody reads it; the form opens after signing in. */
export function RegisterPage({ slug }: { slug: string }) {
  const t = useTranslations("setu");
  const pathname = usePathname();
  const prefix = useLocale() === "hi" ? "/hi" : "";
  const [found, setFound] = useState<Found | "missing" | "failed" | null>(null);
  const [sent, setSent] = useState(false);
  const thanks = useRef<HTMLHeadingElement>(null);

  const load = useCallback(
    () =>
      Promise.all([getOpenInstitute(slug), getMe().catch(() => null)]).then(([{ data, status }, me]) =>
        setFound(data ? { institute: data, me } : status === 404 ? "missing" : "failed"),
      ),
    [slug],
  );

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (sent) thanks.current?.focus();
  }, [sent]);

  if (found === null || typeof found === "string") {
    return (
      <div className="space-y-5">
        <h1 className="text-3xl font-bold text-text">{t("register.title")}</h1>
        {found === null ? (
          <Loading />
        ) : (
          <Alert variant="warning">{t(found === "missing" ? "register.missing" : "loadFailed")}</Alert>
        )}
      </div>
    );
  }

  const { institute, me } = found;
  const next = { pathname: "/auth/login", query: { next: `${prefix}${pathname}` } } as const;
  return (
    <div className="space-y-8" data-testid="setu-open">
      <header className="space-y-1">
        <h1 className="text-3xl font-bold break-words text-text">{institute.name}</h1>
        <p className="text-muted">{institute.city}</p>
      </header>
      {sent ? (
        <div className="max-w-xl space-y-4" data-testid="setu-registered">
          <h2 ref={thanks} tabIndex={-1} className="text-xl font-semibold text-text">
            {t("register.sentTitle")}
          </h2>
          <p className="text-text">{t("register.sentBody", { institute: institute.name })}</p>
          <div className="flex flex-wrap gap-3">
            <Link href="/setu" prefetch={false} className={buttonClasses()}>
              {t("register.see")}
            </Link>
            <Button variant="outline" onClick={() => setSent(false)}>
              {t("register.another")}
            </Button>
          </div>
        </div>
      ) : (
        <>
          {institute.courses.length ? (
            <section aria-labelledby="courses" className="space-y-4">
              <h2 id="courses" className="text-xl font-semibold text-text">
                {t("courses.title")}
              </h2>
              <ul className="grid gap-4 sm:grid-cols-2">
                {institute.courses.map((course) => (
                  <li key={course.id} className={cardClasses({ className: "space-y-1 p-5" })}>
                    <h3 className="font-semibold break-words text-text">{course.name}</h3>
                    {course.subjects.length ? <p className="text-sm text-muted">{course.subjects.join(", ")}</p> : null}
                    {course.about ? <p className="text-text">{course.about}</p> : null}
                  </li>
                ))}
              </ul>
            </section>
          ) : null}
          <section aria-labelledby="register" className="space-y-4">
            <h2 id="register" className="text-xl font-semibold text-text">
              {t("register.title")}
            </h2>
            {!institute.courses.length ? (
              <Alert>{t("register.noCourses")}</Alert>
            ) : me ? (
              <>
                <p className="max-w-prose text-muted">{t("register.intro")}</p>
                <RegisterForm
                  institute={institute}
                  submit={t("register.send")}
                  send={(body) => sendRegistration(slug, body)}
                  onDone={() => setSent(true)}
                />
              </>
            ) : (
              <div className="max-w-xl space-y-4">
                <p className="text-text">{t("register.signIn")}</p>
                <Link href={next} prefetch={false} className={buttonClasses({ size: "lg" })}>
                  {t("register.signInButton")}
                </Link>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
