"use client";

import { useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import type { PublicPage } from "@/lib/setu";

type Props = {
  name: string;
  city: string;
  /** Null until the owner published one: then only name and city are shown. */
  page: PublicPage | null;
  /** Where a picture is: another address for visitors than for the institute's own people. */
  picture: (id: number) => string;
  /** Inside the editor the headings stand deeper, and the buttons lead nowhere else. */
  preview?: boolean;
  /** The courses, between the text and the teachers. */
  children?: ReactNode;
};

/** An institute as everybody sees it (025 US5): the public page and its preview are this one component. */
export function InstituteFace({ name, city, page, picture, preview = false, children }: Props) {
  const t = useTranslations("setu.face");
  const Title = preview ? "h4" : "h1";
  const Sub = preview ? "h5" : "h2";
  const sub = "text-xl font-semibold text-text";
  return (
    <div className="space-y-8">
      <header className="flex flex-wrap items-center gap-5">
        {page?.logo ? (
          // eslint-disable-next-line @next/next/no-img-element -- a picture of the institute, sized by our API
          <img
            src={picture(page.logo.id)}
            alt=""
            width={page.logo.width}
            height={page.logo.height}
            className="size-24 rounded-xl border border-border bg-surface object-contain p-1"
          />
        ) : null}
        <div className="min-w-0 space-y-1">
          <Title className="text-3xl font-bold break-words text-text">{name}</Title>
          <p className="text-muted">{city}</p>
        </div>
      </header>
      {preview ? null : (
        <div className="flex flex-wrap gap-3">
          <a href="#register" className={buttonClasses({ size: "lg" })}>
            {t("register")}
          </a>
          {page ? (
            <a href={`tel:${page.phone}`} className={buttonClasses({ variant: "outline", size: "lg" })}>
              {t("call")}
            </a>
          ) : null}
          {page?.whatsapp ? (
            <a
              href={`https://wa.me/${page.whatsapp.replace(/\D/g, "")}`}
              target="_blank"
              rel="noopener noreferrer"
              className={buttonClasses({ variant: "outline", size: "lg" })}
            >
              WhatsApp
            </a>
          ) : null}
        </div>
      )}
      {page ? <p className="max-w-prose break-words whitespace-pre-line text-text">{page.about}</p> : null}
      {children}
      {page?.teachers.length ? (
        <section className="space-y-4">
          <Sub className={sub}>{t("teachers")}</Sub>
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {page.teachers.map((teacher, index) => (
              <li key={index} className={cardClasses({ className: "p-4" })}>
                <p className="font-semibold break-words text-text">{teacher.name}</p>
                {teacher.teaches ? <p className="text-sm break-words text-muted">{teacher.teaches}</p> : null}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {page?.pictures.length ? (
        <section className="space-y-4">
          <Sub className={sub}>{t("pictures")}</Sub>
          <ul className="grid gap-4 sm:grid-cols-2">
            {page.pictures.map((one) => (
              <li key={one.id}>
                <figure className="space-y-2">
                  {/* eslint-disable-next-line @next/next/no-img-element -- as above */}
                  <img
                    src={picture(one.id)}
                    alt=""
                    width={one.width}
                    height={one.height}
                    loading="lazy"
                    className="h-auto w-full rounded-xl border border-border"
                  />
                  <figcaption className="text-sm break-words text-muted">{one.text}</figcaption>
                </figure>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {page ? (
        <section className="space-y-4">
          <Sub className={sub}>{t("contact")}</Sub>
          <dl className="grid gap-4 text-text sm:grid-cols-2">
            <div>
              <dt className="text-sm text-muted">{t("address")}</dt>
              <dd className="break-words">
                {page.address}, {city}
              </dd>
            </div>
            <div>
              <dt className="text-sm text-muted">{t("phone")}</dt>
              <dd>
                <a href={`tel:${page.phone}`} className="inline-flex min-h-11 items-center font-semibold underline">
                  {page.phone}
                </a>
              </dd>
            </div>
            {page.hours ? (
              <div>
                <dt className="text-sm text-muted">{t("hours")}</dt>
                <dd className="break-words">{page.hours}</dd>
              </div>
            ) : null}
          </dl>
        </section>
      ) : null}
    </div>
  );
}
