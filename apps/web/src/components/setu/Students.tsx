"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, useEffect, useState } from "react";
import type { Schemas } from "@moc/api-client";
import { TextField } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Button, buttonClasses } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Select } from "@/components/ui/input";
import { Table, TableCell, TableHead, TableHeaderCell, TableRow } from "@/components/ui/table";
import { Link } from "@/i18n/navigation";
import { type Course, getCourses, getStudents, type StudentSearch, studentsFileAddress } from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part } from "./parts";

/** `/institute/work/{slug}/students` (025 US4): found by name, number or phone. */
export function Students() {
  const t = useTranslations("setu.students");
  const common = useTranslations("setu");
  const { institute, isHead, mayDesk } = useInstitute();
  const locale = useLocale();
  const { slug } = institute;
  const [asked, setAsked] = useState<StudentSearch>({});
  const [found, setFound] = useState<Schemas["Students"] | "failed" | null>(null);
  const [courses, setCourses] = useState<Course[]>([]);

  useEffect(() => {
    let last = true;
    void getStudents(slug, asked).then(({ data }) => {
      if (last) setFound(data ?? "failed"); // an answer that came too late isn't shown
    });
    return () => {
      last = false;
    };
  }, [slug, asked]);

  useEffect(() => {
    void getCourses(slug).then(({ data }) => setCourses(data ?? []));
  }, [slug]);

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const q = String(form.get("q") ?? "").trim();
    setAsked({
      q: q || undefined,
      course: Number(form.get("course")) || undefined,
      status: form.get("status") === "left" ? "left" : undefined,
    });
  }

  const page = asked.page ?? 1;
  return (
    <Part title={common("shell.nav.students")}>
      {mayDesk ? (
        <Link href={`/institute/work/${slug}/students/new`} prefetch={false} className={buttonClasses({ size: "lg" })}>
          {t("add")}
        </Link>
      ) : null}
      <form
        onSubmit={onSubmit}
        role="search"
        aria-label={t("search")}
        className="grid items-end gap-4 sm:grid-cols-[2fr_1fr_1fr_auto]"
      >
        <TextField label={t("find")} name="q" type="search" maxLength={100} autoComplete="off" />
        <Field id="students-course" label={common("form.course")}>
          {(control) => (
            <Select {...control} name="course" controlSize="lg">
              <option value="">{t("allCourses")}</option>
              {courses.map((course) => (
                <option key={course.id} value={course.id}>
                  {course.name}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field id="students-status" label={t("which")}>
          {(control) => (
            <Select {...control} name="status" controlSize="lg">
              <option value="active">{t("active")}</option>
              <option value="left">{t("left")}</option>
            </Select>
          )}
        </Field>
        <Button type="submit" variant="outline" size="lg">
          {t("go")}
        </Button>
      </form>
      {found === null ? (
        <Loading />
      ) : found === "failed" ? (
        <Alert variant="warning">{common("loadFailed")}</Alert>
      ) : (
        <>
          <p role="status" className="text-muted">
            {t("total", { count: found.total })}
          </p>
          {found.rows.length ? (
            <div data-testid="setu-students">
              <Table caption={common("shell.nav.students")} captionHidden>
                <TableHead>
                  <TableRow>
                    <TableHeaderCell>{t("name")}</TableHeaderCell>
                    <TableHeaderCell>{t("number")}</TableHeaderCell>
                    <TableHeaderCell>{t("courseBatch")}</TableHeaderCell>
                    <TableHeaderCell>{t("phone")}</TableHeaderCell>
                  </TableRow>
                </TableHead>
                <tbody>
                  {found.rows.map((row) => (
                    <TableRow key={row.id}>
                      <TableCell>
                        <Link
                          href={`/institute/work/${slug}/students/${row.id}`}
                          prefetch={false}
                          className="inline-flex min-h-6 items-center font-semibold underline"
                        >
                          {row.name}
                        </Link>
                      </TableCell>
                      <TableCell className="whitespace-nowrap">{row.number}</TableCell>
                      <TableCell>{[row.course_name, row.batch_name].filter(Boolean).join(" · ")}</TableCell>
                      <TableCell className="whitespace-nowrap">{row.phone}</TableCell>
                    </TableRow>
                  ))}
                </tbody>
              </Table>
            </div>
          ) : null}
          {found.pages > 1 ? (
            <div className="flex flex-wrap items-center gap-3">
              <Button variant="outline" disabled={page <= 1} onClick={() => setAsked({ ...asked, page: page - 1 })}>
                {t("before")}
              </Button>
              <span className="text-text">{t("page", { page, pages: found.pages })}</span>
              <Button
                variant="outline"
                disabled={page >= found.pages}
                onClick={() => setAsked({ ...asked, page: page + 1 })}
              >
                {t("after")}
              </Button>
            </div>
          ) : null}
          {isHead ? (
            <div className="space-y-2 border-t border-border pt-6">
              <a
                href={studentsFileAddress(slug, locale === "hi" ? "hi" : "en")}
                className={buttonClasses({ variant: "outline" })}
              >
                {t("download")}
              </a>
              <p className="max-w-prose text-sm text-muted">{t("downloadBody")}</p>
            </div>
          ) : null}
        </>
      )}
    </Part>
  );
}
