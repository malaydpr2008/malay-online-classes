"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Field } from "@/components/ui/field";
import { Input, Select } from "@/components/ui/input";
import { Link, useRouter } from "@/i18n/navigation";
import {
  DOCUMENT_KINDS,
  type DocumentKind,
  type DocumentRow,
  type DocumentSearch,
  type DocumentSettings,
  getDocumentSettings,
  getDocuments,
  makePaper,
  type PaperKind,
  receiptsFileAddress,
} from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, Said, useChange, useDay, useProblem } from "./parts";

/** `/institute/work/{slug}/documents`: receipts, letters and cards made here (slice 026). No amounts, no totals (FR-005). */
export function Documents() {
  const t = useTranslations("setu.documents");
  const problem = useProblem();
  const locale = useLocale();
  const day = useDay();
  const { institute, isHead, mayDesk } = useInstitute();
  const slug = institute.slug;
  const [search, setSearch] = useState<DocumentSearch>({});
  const [found, setFound] = useState<{ rows: DocumentRow[]; pages: number } | string | null>(null);
  const [setup, setSetup] = useState<DocumentSettings | null>(null);

  const load = useCallback(
    () => getDocuments(slug, search).then((answer) => setFound(answer.data ?? problem(answer))),
    [slug, search, problem],
  );
  useEffect(() => {
    void load();
  }, [load]);
  useEffect(() => {
    void getDocumentSettings(slug).then(({ data }) => setSetup(data ?? null));
  }, [slug]);

  function find(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const kind = String(form.get("kind") ?? "");
    setSearch({
      q: String(form.get("q") ?? "").trim() || undefined,
      month: String(form.get("month") ?? "") || undefined,
      kind: DOCUMENT_KINDS.find((one) => one === kind),
    });
  }

  const ready = setup !== null && setup.signer_name !== "" && setup.kinds.length > 0;
  const page = search.page ?? 1;
  return (
    <Part title={t("title")} intro={t("intro")}>
      {setup !== null && !ready ? (
        <Alert variant="info">
          {isHead ? t("firstSettings") : t("askHead")}{" "}
          {isHead ? (
            <Link
              href={`/institute/work/${slug}/documents/settings`}
              prefetch={false}
              className="font-semibold underline"
            >
              {t("settings")}
            </Link>
          ) : null}
        </Alert>
      ) : null}
      <div className="flex flex-wrap gap-3">
        {mayDesk && setup?.kinds.includes("receipt") && setup.signer_name ? (
          <Link
            href={`/institute/work/${slug}/documents/new`}
            prefetch={false}
            className={buttonClasses({ variant: "primary", size: "lg" })}
          >
            {t("newReceipt")}
          </Link>
        ) : null}
        {isHead ? (
          <Link
            href={`/institute/work/${slug}/documents/settings`}
            prefetch={false}
            className={buttonClasses({ variant: "outline", size: "lg" })}
          >
            {t("settings")}
          </Link>
        ) : null}
        {isHead ? (
          <a
            href={receiptsFileAddress(slug, locale === "hi" ? "hi" : "en")}
            className={buttonClasses({ variant: "outline", size: "lg" })}
          >
            {t("download")}
          </a>
        ) : null}
      </div>
      <form onSubmit={find} className="flex flex-wrap items-end gap-3" role="search" aria-label={t("search")}>
        <Field id="documents-q" label={t("searchLabel")}>
          {(control) => <Input {...control} name="q" type="search" maxLength={100} controlSize="lg" />}
        </Field>
        <Field id="documents-kind" label={t("kind")}>
          {(control) => (
            <Select {...control} name="kind" controlSize="lg" defaultValue="">
              <option value="">{t("allKinds")}</option>
              {DOCUMENT_KINDS.map((kind) => (
                <option key={kind} value={kind}>
                  {t(`kinds.${kind}`)}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field id="documents-month" label={t("month")}>
          {(control) => <Input {...control} name="month" type="month" controlSize="lg" />}
        </Field>
        <Button type="submit" size="lg" variant="outline">
          {t("find")}
        </Button>
      </form>
      {found === null ? (
        <Loading />
      ) : typeof found === "string" ? (
        <Alert variant="warning">{found}</Alert>
      ) : found.rows.length === 0 ? (
        <p className="text-muted">{t("none")}</p>
      ) : (
        <>
          <ul className="max-w-3xl space-y-3" data-testid="setu-documents">
            {found.rows.map((row) => (
              <li key={row.id}>
                <Link
                  href={`/institute/work/${slug}/documents/${row.id}`}
                  prefetch={false}
                  className={cardClasses({
                    className: "flex min-h-11 flex-wrap items-center justify-between gap-3 p-4 hover:border-accent",
                  })}
                >
                  <span className="min-w-0 break-words text-text">
                    <span className="font-semibold">{row.name}</span>
                    <span className="block text-sm text-muted">
                      {t(`kinds.${row.kind as DocumentKind}`)} · {row.number} · {day(row.date)}
                    </span>
                  </span>
                  {row.cancelled ? <Badge variant="danger">{t("cancelled")}</Badge> : null}
                </Link>
              </li>
            ))}
          </ul>
          {found.pages > 1 ? (
            <div className="flex flex-wrap items-center gap-3">
              <Button variant="outline" disabled={page <= 1} onClick={() => setSearch({ ...search, page: page - 1 })}>
                {t("newer")}
              </Button>
              <span className="text-muted">{t("page", { page, pages: found.pages })}</span>
              <Button
                variant="outline"
                disabled={page >= found.pages}
                onClick={() => setSearch({ ...search, page: page + 1 })}
              >
                {t("older")}
              </Button>
            </div>
          ) : null}
        </>
      )}
    </Part>
  );
}

/** On a student's page: their papers, and a receipt with them already chosen (026 US1). */
export function StudentDocuments({ slug, student, mayDesk }: { slug: string; student: number; mayDesk: boolean }) {
  const t = useTranslations("setu.documents");
  const day = useDay();
  const [rows, setRows] = useState<DocumentRow[] | null>(null);
  const [making, setMaking] = useState<PaperKind | null>(null);

  useEffect(() => {
    void getDocuments(slug, { student }).then(({ data }) => setRows(data?.rows ?? []));
  }, [slug, student]);

  return (
    <section aria-labelledby="student-documents" className="space-y-4">
      <h3 id="student-documents" className="text-lg font-semibold text-text">
        {t("title")}
      </h3>
      {rows === null ? (
        <Loading />
      ) : rows.length ? (
        <ul className="max-w-xl space-y-2" data-testid="setu-student-documents">
          {rows.map((row) => (
            <li key={row.id}>
              <Link
                href={`/institute/work/${slug}/documents/${row.id}`}
                prefetch={false}
                className="inline-flex min-h-11 items-center gap-2 font-semibold text-text underline"
              >
                {t(`kinds.${row.kind as DocumentKind}`)} {row.number} · {day(row.date)}
                {row.cancelled ? <Badge variant="danger">{t("cancelled")}</Badge> : null}
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-muted">{t("noneForStudent")}</p>
      )}
      {mayDesk ? (
        <div className="flex flex-wrap gap-2">
          <Link
            href={`/institute/work/${slug}/documents/new?student=${student}`}
            prefetch={false}
            className={buttonClasses({ variant: "outline", size: "lg" })}
          >
            {t("newReceipt")}
          </Link>
          {PAPERS.map((kind) => (
            <Button
              key={kind}
              variant="outline"
              size="lg"
              aria-expanded={making === kind}
              onClick={() => setMaking(making === kind ? null : kind)}
            >
              {t(`paper.${kind}`)}
            </Button>
          ))}
        </div>
      ) : null}
      {making ? <MakePaper slug={slug} student={student} kind={making} /> : null}
    </section>
  );
}

const PAPERS = ["admission", "studies", "card"] as const satisfies readonly PaperKind[];

/** A letter or a card for one student: made at once, then opened to download or share (026 US4). */
function MakePaper({ slug, student, kind }: { slug: string; student: number; kind: PaperKind }) {
  const t = useTranslations("setu.documents");
  const router = useRouter();
  const { reload } = useInstitute();
  const { run, ...said } = useChange(reload, async () => undefined);
  const [purpose, setPurpose] = useState("");
  const [until, setUntil] = useState("");
  const [pending, setPending] = useState(false);

  async function make(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    const body = {
      purpose: kind === "studies" ? purpose : "",
      ...(kind === "card" && until ? { valid_until: until } : {}),
    };
    const answer = await run(() => makePaper(slug, student, kind, body), t("madeNow"));
    setPending(false);
    if (answer.data) router.push(`/institute/work/${slug}/documents/${answer.data.id}`);
  }

  return (
    <form onSubmit={(event) => void make(event)} className="max-w-xl space-y-4 rounded-lg bg-surface-2 p-4">
      <p className="text-text">{t(`paperIntro.${kind}`)}</p>
      {kind === "studies" ? (
        <Field id="paper-purpose" label={t("letterPurpose")} help={t("letterPurposeHint")}>
          {(control) => (
            <Input {...control} value={purpose} maxLength={160} onChange={(event) => setPurpose(event.target.value)} />
          )}
        </Field>
      ) : null}
      {kind === "card" ? (
        <Field id="paper-until" label={t("validUntil")} help={t("validUntilHint")}>
          {(control) => (
            <Input {...control} type="date" value={until} onChange={(event) => setUntil(event.target.value)} />
          )}
        </Field>
      ) : null}
      <Said {...said} />
      <Button type="submit" size="lg" loading={pending}>
        {t(`paperNow.${kind}`)}
      </Button>
    </form>
  );
}
