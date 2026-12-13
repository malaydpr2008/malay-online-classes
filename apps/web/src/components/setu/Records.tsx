"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { getRecords, type InstituteRecord, type Role } from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, useDay, useProblem, useRoleNames } from "./parts";

const FIELDS = ["city", "address", "phone", "teaches"] as const;

/** `/institute/work/{slug}/records`: who did what, for the heads (FR-012). */
export function Records() {
  const t = useTranslations("setu");
  const problem = useProblem();
  const { institute } = useInstitute();
  const [found, setFound] = useState<InstituteRecord[] | string | null>(null);

  useEffect(() => {
    void getRecords(institute.slug).then((answer) => setFound(answer.data ?? problem(answer)));
  }, [institute.slug, problem]);

  return (
    <Part title={t("records.title")} intro={t("records.intro")}>
      {found === null ? (
        <Loading />
      ) : typeof found === "string" ? (
        <Alert variant="warning">{found}</Alert>
      ) : (
        <ol className="max-w-3xl divide-y divide-border" data-testid="setu-records">
          {found.map((row, index) => (
            <Row key={`${row.at}-${index}`} row={row} />
          ))}
        </ol>
      )}
    </Part>
  );
}

function Row({ row }: { row: InstituteRecord }) {
  const t = useTranslations("setu.records");
  const fields = useTranslations("setu.fields");
  const roleNames = useRoleNames();
  const day = useDay();
  const { detail } = row;
  const list = (value: unknown) => (Array.isArray(value) ? value : []);
  const text = (value: unknown) => (typeof value === "string" ? value : "");
  const changed = FIELDS.filter((name) => list(detail.fields).includes(name));
  const self = row.action === "joined" || row.action === "left"; // the person named did it
  return (
    <li className="py-3">
      <p className="break-words text-text">
        {t(`actions.${row.action}`, {
          subject: row.subject ?? t("former"),
          roles: roleNames(list(detail.roles) as Role[]),
          reason: text(detail.reason),
          name: text(detail.name),
          number: text(detail.number),
          kind: text(detail.kind),
          count: Number(detail.count) || 0,
          old: text(detail.old),
          new: text(detail.new),
          fields: changed.map((name) => fields(name)).join(", "),
        })}
      </p>
      <p className="text-sm text-muted">
        {day(row.at, true)}
        {self ? null : ` · ${t("by", { name: row.actor ?? t("former") })}`}
      </p>
    </li>
  );
}
