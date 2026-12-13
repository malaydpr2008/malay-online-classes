"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link, useRouter } from "@/i18n/navigation";
import { getSetu, type Place, type Setu } from "@/lib/setu";
import { MyStudents } from "./MyStudents";
import { Loading, Part, StatusBadge, useRoleNames } from "./parts";

/** `/institute/work`: the person's institutes and applications, and the way to open one (024 FR-001). */
export function SetuHome({ registerOpen = false }: { registerOpen?: boolean }) {
  const t = useTranslations("setu");
  const [found, setFound] = useState<Setu | "failed" | null>(null);
  const router = useRouter();
  // a parent or student needs no words about opening institutes; null until their cards have answered
  const [registered, setRegistered] = useState<boolean | null>(null);

  useEffect(() => {
    void getSetu().then(({ data }) => setFound(data ?? "failed"));
  }, []);

  useEffect(() => {
    // 026a: one institute and nothing else to show → straight in; the "Shreeji Tutorials" link inside the institute
    // adds `?list` to come back to this list
    if (found === null || found === "failed" || registered !== false) return;
    const [only, ...more] = found.institutes;
    const inside = only?.status === "approved" || only?.status === "paused";
    if (!only || more.length || !inside || new URLSearchParams(window.location.search).has("list")) return;
    router.replace(`/institute/work/${only.slug}`);
  }, [found, registered, router]);

  return (
    <Part
      title={t("title")}
      intro={
        <>
          {t("home.intro")}{" "}
          <Link href="/institute/for-institutes" prefetch={false} className="font-semibold text-text underline">
            {t("home.more")}
          </Link>
        </>
      }
    >
      {found === null ? (
        <Loading />
      ) : found === "failed" ? (
        <Alert variant="warning">{t("loadFailed")}</Alert>
      ) : (
        <>
          <MyStudents onFound={setRegistered} />
          {found.institutes.length ? (
            <ul className="space-y-4" data-testid="setu-places">
              {found.institutes.map((place) => (
                <PlaceCard key={place.slug} place={place} />
              ))}
            </ul>
          ) : registered ? null : (
            <>
              <p className="text-text">{t("home.none")}</p>
              {registerOpen && (
                <Link href="/institute/register" prefetch={false} className={buttonClasses({ size: "lg" })}>
                  {t("home.register")}
                </Link>
              )}
            </>
          )}
          {!found.may_apply ? (
            registered ? null : (
              <Alert>{t("home.closed")}</Alert>
            )
          ) : found.institutes.some((place) => place.status === "waiting") ? null : (
            <Link href="/institute/apply" prefetch={false} className={buttonClasses({ size: "lg" })}>
              {t("home.apply")}
            </Link>
          )}
          <p className="text-text">
            {t("home.slipBody")}{" "}
            <Link
              href="/institute/join"
              prefetch={false}
              className="inline-flex min-h-11 items-center font-semibold underline"
            >
              {t("home.slip")}
            </Link>
          </p>
        </>
      )}
    </Part>
  );
}

function PlaceCard({ place }: { place: Place }) {
  const t = useTranslations("setu.home");
  const roleNames = useRoleNames();
  const inside = place.status === "approved" || place.status === "paused";
  return (
    <li className={cardClasses({ className: "flex flex-wrap items-center justify-between gap-4 p-5" })}>
      <div className="min-w-0 space-y-1.5">
        <h3 className="text-lg font-semibold break-words text-text">{place.name}</h3>
        <p className="text-sm text-muted">
          {place.city}
          {place.roles.length ? ` · ${roleNames(place.roles)}` : null}
        </p>
        <StatusBadge status={place.status} />
        {place.status === "waiting" ? <p className="max-w-prose text-sm text-text">{t("waitingBody")}</p> : null}
        {place.reason ? <p className="text-sm text-text">{t("reason", { reason: place.reason })}</p> : null}
      </div>
      <Link
        href={inside ? `/institute/work/${place.slug}` : `/institute/apply/${place.slug}`}
        prefetch={false}
        className={buttonClasses({ variant: inside ? "primary" : "outline" })}
        aria-label={inside ? t("openNamed", { name: place.name }) : undefined}
      >
        {t(inside ? "open" : place.status === "declined" ? "correct" : "look")}
      </Link>
    </li>
  );
}
