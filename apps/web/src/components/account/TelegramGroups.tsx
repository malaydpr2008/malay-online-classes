"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { telegramGroups, type TelegramGroup } from "@/lib/me";

/**
 * The groups and channels this member may join (slice 021), under their connection. Who a group is for is the API's
 * answer; here is only the list. It is asked again on coming back from Telegram, where joining happens.
 */
export function TelegramGroups() {
  const t = useTranslations("me.telegram.groups");
  const [groups, setGroups] = useState<TelegramGroup[]>([]);

  useEffect(() => {
    let shown = true;
    const ask = () => {
      if (document.hidden) return;
      void telegramGroups().then((found) => {
        if (shown && found) setGroups(found);
      });
    };
    ask();
    document.addEventListener("visibilitychange", ask);
    return () => {
      shown = false;
      document.removeEventListener("visibilitychange", ask);
    };
  }, []);

  if (groups.length === 0) return null;
  return (
    <section aria-labelledby="telegram-groups" className="space-y-3" data-telegram-groups>
      <h3 id="telegram-groups" className="font-semibold text-text">
        {t("title")}
      </h3>
      <p className="text-sm text-muted">{t("intro")}</p>
      <ul className="space-y-3">
        {groups.map((group) => (
          <li
            key={group.url}
            className={cardClasses({ className: "flex flex-wrap items-center justify-between gap-3 p-4" })}
          >
            <div className="min-w-0">
              <p className="font-medium break-words">{group.title}</p>
              <p className="text-sm text-muted">{t(group.kind)}</p>
            </div>
            {group.state === "in" ? (
              <div className="flex flex-wrap items-center gap-3">
                <Badge variant="success">{t("in")}</Badge>
                <GroupLink group={group} label={t("open")} variant="outline" />
              </div>
            ) : group.state === "waiting" ? (
              <Badge variant="info">{t("waiting")}</Badge>
            ) : (
              <GroupLink group={group} label={t("join")} variant="primary" />
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

function GroupLink({ group, label, variant }: { group: TelegramGroup; label: string; variant: "primary" | "outline" }) {
  return (
    <a
      href={group.url}
      target="_blank"
      rel="noopener noreferrer"
      className={buttonClasses({ variant, size: "sm" })}
      aria-label={`${label}: ${group.title}`}
    >
      {label}
    </a>
  );
}
