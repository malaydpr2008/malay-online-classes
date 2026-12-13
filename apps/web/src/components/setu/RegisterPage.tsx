"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link, usePathname } from "@/i18n/navigation";
import { getMe, type Me } from "@/lib/me";
import { type OpenInstitute, openPictureAddress, sendRegistration } from "@/lib/setu";
import { InstituteFace } from "./InstituteFace";
import { Loading } from "./parts";
import { RegisterForm } from "./RegisterForm";

type Props = {
  slug: string;
  institute: OpenInstitute | "missing" | "failed";
  /** `/institute/register` (026c): the form of the brand's own centre, without its page body. */
  formOnly?: boolean;
};

/**
 * `/institute/{slug}`: the institute's public page with its registration form (025 US2, US5). Anybody reads it, also
 * without JavaScript; the form opens after signing in.
 */
export function RegisterPage({ slug, institute, formOnly = false }: Props) {
  const t = useTranslations("setu");
  const pathname = usePathname();
  const prefix = useLocale() === "hi" ? "/hi" : "";
  const [me, setMe] = useState<Me | null>(); // undefined: not known yet
  const [sent, setSent] = useState(false);
  const thanks = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    void getMe()
      .catch(() => null)
      .then(setMe);
  }, []);

  useEffect(() => {
    if (sent) thanks.current?.focus();
  }, [sent]);

  if (typeof institute === "string") {
    return (
      <div className="space-y-5">
        <h1 className="text-3xl font-bold text-text">{t("register.title")}</h1>
        <Alert variant="warning">{t(institute === "missing" ? "register.missing" : "loadFailed")}</Alert>
      </div>
    );
  }

  const next = { pathname: "/auth/login", query: { next: `${prefix}${pathname}` } } as const;
  const courses = institute.courses.length ? (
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
  ) : null;
  return (
    <div className="space-y-8" data-testid="setu-open">
      <InstituteFace
        name={institute.name}
        city={institute.city}
        page={formOnly ? null : institute.page}
        picture={(id) => openPictureAddress(slug, id)}
      >
        {courses}
      </InstituteFace>
      {sent ? (
        <div className="max-w-xl space-y-4" data-testid="setu-registered">
          <h2 ref={thanks} tabIndex={-1} className="text-xl font-semibold text-text">
            {t("register.sentTitle")}
          </h2>
          <p className="text-text">{t("register.sentBody", { institute: institute.name })}</p>
          <div className="flex flex-wrap gap-3">
            <Link href="/institute/work" prefetch={false} className={buttonClasses()}>
              {t("register.see")}
            </Link>
            <Button variant="outline" onClick={() => setSent(false)}>
              {t("register.another")}
            </Button>
          </div>
        </div>
      ) : (
        <section aria-labelledby="register" className="space-y-4">
          <h2 id="register" className="text-xl font-semibold text-text">
            {t("register.title")}
          </h2>
          {!institute.courses.length ? (
            <Alert>{t("register.noCourses")}</Alert>
          ) : me === undefined ? (
            <Loading />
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
      )}
    </div>
  );
}
