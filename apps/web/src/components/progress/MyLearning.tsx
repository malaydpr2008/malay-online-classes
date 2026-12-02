"use client";

import { useLocale, useTranslations } from "next-intl";
import { type ReactNode, useCallback, useEffect, useState } from "react";
import { CourseCard } from "@/components/courses/CourseCard";
import { buttonClasses } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { BookmarksArt, LearningArt } from "@/components/ui/illustrations";
import { SkeletonCard } from "@/components/ui/skeleton";
import { Link } from "@/i18n/navigation";
import {
  fetchLearningCourses,
  fetchLearningPaths,
  fetchSaved,
  type LearningCourse,
  type LearningPathProgress,
  type SavedItem,
} from "@/lib/progress/api";

type Page<T> = { results: T[]; next_page: number | null } | null;

/** One section: loads its first page, offers more, and says something useful when empty. */
function Section<T>({
  id,
  title,
  empty,
  art,
  load,
  list,
}: {
  id: string;
  title: string;
  empty: string;
  art: ReactNode;
  load: (page: number) => Promise<Page<T>>;
  list: (rows: T[]) => ReactNode;
}) {
  const t = useTranslations("learning");
  const [rows, setRows] = useState<T[] | null>(null);
  const [next, setNext] = useState<number | null>(null);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);

  const fetchPage = useCallback(
    async (page: number) => {
      setBusy(true);
      const body = await load(page).catch(() => null);
      setBusy(false);
      if (!body) {
        setFailed(true);
        return;
      }
      setFailed(false);
      setRows((current) => [...(page === 1 ? [] : (current ?? [])), ...body.results]);
      setNext(body.next_page);
    },
    [load],
  );

  useEffect(() => {
    // data for the signed-in user, loaded in the browser
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void fetchPage(1);
  }, [fetchPage]);

  return (
    <section aria-labelledby={id} data-testid={id} aria-busy={rows === null && !failed} className="mb-12">
      <h2 id={id} className="mb-4 text-xl font-bold tracking-heading text-text">
        {title}
      </h2>
      {failed && (
        <p role="alert" className="text-danger">
          {t("loadFailed")}
        </p>
      )}
      {rows === null && !failed && (
        // card-sized placeholders, so the grid doesn't jump when the first page arrives (016a R12)
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          <SkeletonCard />
          <SkeletonCard className="hidden sm:flex" />
          <SkeletonCard className="hidden lg:flex" />
        </div>
      )}
      {rows?.length === 0 && (
        <EmptyState
          level={3}
          art={art}
          title={empty}
          action={
            <Link href="/courses" className={buttonClasses({ variant: "outline" })}>
              {t("browseCourses")}
            </Link>
          }
        />
      )}
      {rows && rows.length > 0 && list(rows)}
      {next !== null && (
        <button
          type="button"
          disabled={busy}
          onClick={() => void fetchPage(next)}
          className={buttonClasses({ variant: "outline", className: "mt-6" })}
        >
          {t("loadMore")}
        </button>
      )}
    </section>
  );
}

function CourseGrid({ rows }: { rows: LearningCourse[] }) {
  const t = useTranslations("learning");
  const tCourse = useTranslations("course");
  return (
    <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
      {rows.map(({ course, progress }) => (
        <li key={course.key} className="flex flex-col gap-2">
          <CourseCard course={course} />
          <p className="text-sm text-muted">
            {tCourse("progress", { completed: progress.completed, total: progress.total })}
          </p>
          {progress.status === "in_progress" && progress.resume && (
            <Link href={progress.resume.path} className="text-sm font-semibold text-text underline underline-offset-4">
              {t("nextLesson", { lesson: progress.resume.title })}
            </Link>
          )}
        </li>
      ))}
    </ul>
  );
}

function PathList({ rows }: { rows: LearningPathProgress[] }) {
  const t = useTranslations("learning");
  const tCourse = useTranslations("course");
  return (
    <ul className="space-y-3">
      {rows.map((path) => {
        const completed = path.courses.filter((step) => step.progress.status === "completed").length;
        return (
          <li
            key={path.key}
            className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-surface p-4"
          >
            <div>
              <Link href={path.path} className="font-semibold text-text underline-offset-4 hover:underline">
                {path.title}
              </Link>
              <p className="text-sm text-muted">
                {tCourse("percentComplete", {
                  percent: path.courses.length ? Math.floor((completed * 100) / path.courses.length) : 0,
                })}
              </p>
            </div>
            {path.next_course && (
              <Link
                href={path.next_course.path}
                className="text-sm font-semibold text-text underline underline-offset-4"
              >
                {t("continuePath")}
              </Link>
            )}
          </li>
        );
      })}
    </ul>
  );
}

function SavedList({ rows }: { rows: SavedItem[] }) {
  return (
    <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
      {rows.map((item) => (
        <li key={`${item.type}:${item.key}`} className="flex flex-col gap-2">
          <CourseCard course={item.course} />
          {item.lesson && (
            <Link href={item.lesson.path} className="text-sm font-semibold text-text underline underline-offset-4">
              {item.lesson.title}
            </Link>
          )}
        </li>
      ))}
    </ul>
  );
}

/** `/me/learning` (FR-020). */
export function MyLearning() {
  const t = useTranslations("learning");
  const locale = useLocale();
  const inProgress = useCallback((page: number) => fetchLearningCourses("in_progress", page, locale), [locale]);
  const completed = useCallback((page: number) => fetchLearningCourses("completed", page, locale), [locale]);
  const paths = useCallback((page: number) => fetchLearningPaths(page, locale), [locale]);
  const savedItems = useCallback((page: number) => fetchSaved(page, locale), [locale]);
  return (
    <div data-testid="my-learning">
      <Section
        id="learning-in-progress"
        title={t("inProgress")}
        empty={t("empty.inProgress")}
        art={<LearningArt />}
        load={inProgress}
        list={(rows) => <CourseGrid rows={rows} />}
      />
      <Section
        id="learning-completed"
        title={t("completedSection")}
        empty={t("empty.completed")}
        art={<LearningArt />}
        load={completed}
        list={(rows) => <CourseGrid rows={rows} />}
      />
      <Section
        id="learning-saved"
        title={t("savedSection")}
        empty={t("empty.saved")}
        art={<BookmarksArt />}
        load={savedItems}
        list={(rows) => <SavedList rows={rows} />}
      />
      <Section
        id="learning-paths"
        title={t("paths")}
        empty={t("empty.paths")}
        art={<LearningArt />}
        load={paths}
        list={(rows) => <PathList rows={rows} />}
      />
    </div>
  );
}
