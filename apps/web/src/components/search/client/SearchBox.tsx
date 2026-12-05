"use client";

import { Clock, Search as SearchIcon } from "lucide-react";
import { useTranslations } from "next-intl";
import { type KeyboardEvent, useEffect, useId, useMemo, useRef, useState } from "react";
import { ResultBody } from "@/components/search/ResultBody";
import { useRouter } from "@/i18n/navigation";
import { type Locale, MIN_QUERY, type SearchPreview, type SearchResult, searchPreview } from "@/lib/search/api";
import { clearRecent, readRecent, remember } from "@/lib/search/recent";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";

const DEBOUNCE_MS = 150;
const GROUP_LABEL = {
  course: "groupCourses",
  lesson: "groupLessons",
  question: "groupAnswers",
  path: "groupPaths",
  article: "groupArticles",
} as const;

type Option =
  | { type: "result"; id: string; result: SearchResult }
  | { type: "recent"; id: string; text: string }
  | { type: "all"; id: string };

export function resultsHref(locale: Locale, query: string, kind?: string): string {
  const params = new URLSearchParams({ q: query });
  if (kind) params.set("kind", kind);
  return `${locale === "en" ? "" : `/${locale}`}/search?${params.toString()}`;
}

/**
 * The search field with instant, grouped results (slice 010 US1, FR-009/FR-010): a WAI-ARIA combobox
 * whose listbox holds the results, grouped by kind, then "See all results". ↑/↓ move, Enter opens,
 * Escape is left to the dialog. Only the newest query's answer is shown (older requests are aborted).
 * In `page` mode it is the field of the /search form (name `q`): Enter without a highlighted option
 * submits the form, so the page also works before this script runs.
 */
export function SearchBox({
  locale,
  mode,
  initialQuery = "",
}: {
  locale: Locale;
  mode: "dialog" | "page";
  initialQuery?: string;
}) {
  const t = useTranslations("search");
  const router = useRouter();
  const id = useId();
  const listId = `${id}-list`;
  const inputId = `${id}-input`;
  const input = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState(initialQuery);
  const [preview, setPreview] = useState<SearchPreview | null>(null);
  const [failed, setFailed] = useState(false);
  const [open, setOpen] = useState(mode === "dialog");
  const [active, setActive] = useState(-1);
  const [recent, setRecent] = useState<string[]>([]);
  const latest = useRef(0);

  useEffect(() => {
    if (mode === "dialog") input.current?.focus(); // loads recent searches through onFocus
  }, [mode]);

  const trimmed = query.trim();
  const searching = trimmed.length >= MIN_QUERY;

  useEffect(() => {
    if (!searching) return; // results and errors only show while searching
    const request = ++latest.current;
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      const found = await searchPreview(trimmed, locale, controller.signal);
      if (request !== latest.current || controller.signal.aborted) return; // a newer query won
      setFailed(found === null);
      setActive(-1);
      if (found) setPreview(found);
    }, DEBOUNCE_MS);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [trimmed, searching, locale]);

  const shown = searching ? preview : null;
  const showFailure = searching && failed;
  const groups = useMemo(() => shown?.groups.filter((group) => group.results.length > 0) ?? [], [shown]);
  const total = groups.reduce((sum, group) => sum + group.total, 0);

  const options = useMemo<Option[]>(() => {
    if (!searching) return recent.map((text, n) => ({ type: "recent", id: `${id}-r${n}`, text }));
    const found: Option[] = groups.flatMap((group) =>
      group.results.map((result) => ({ type: "result" as const, id: `${id}-${result.kind}-${result.key}`, result })),
    );
    return found.length ? [...found, { type: "all", id: `${id}-all` }] : [];
  }, [groups, recent, searching, id]);

  const choose = (option: Option) => {
    if (option.type === "recent") {
      setQuery(option.text);
      setActive(-1);
      document.getElementById(inputId)?.focus();
      return;
    }
    setRecent(remember(trimmed));
    if (option.type === "all") window.location.assign(resultsHref(locale, trimmed));
    else router.push(option.result.path);
  };

  const onKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      if (!options.length) return;
      event.preventDefault();
      setOpen(true);
      const last = options.length - 1;
      setActive((current) =>
        event.key === "ArrowDown" ? (current >= last ? 0 : current + 1) : current <= 0 ? last : current - 1,
      );
      return;
    }
    if (event.key === "Enter") {
      const option = options[active];
      if (option) {
        event.preventDefault();
        choose(option);
      } else if (mode === "dialog" && searching) {
        event.preventDefault();
        setRecent(remember(trimmed));
        window.location.assign(resultsHref(locale, trimmed));
      } else if (searching) {
        setRecent(remember(trimmed)); // page mode: the form submits
      }
      return;
    }
    if (event.key === "Escape" && mode === "page") setOpen(false);
  };

  const activeOption = options[active];
  const allOption = options.find((option) => option.type === "all");
  const expanded = open && (options.length > 0 || shown !== null);
  let status = "";
  if (showFailure) status = t("error");
  else if (shown)
    status = total === 0 ? t("resultsNone") : total === 1 ? t("resultsOne") : t("resultsMany", { count: total });

  const position = new Map(options.map((option, n) => [option.id, n]));
  const optionProps = (option: Option) => {
    const n = position.get(option.id) ?? -1;
    return {
      id: option.id,
      role: "option" as const,
      "aria-selected": n === active,
      onMouseDown: (event: { preventDefault: () => void }) => event.preventDefault(), // keep focus in the field
      onClick: () => choose(option),
      onMouseMove: () => setActive(n),
      className: `flex cursor-pointer items-center gap-3 rounded-md px-3 py-2 ${n === active ? "bg-surface-2" : ""}`,
    };
  };

  return (
    <div className="relative">
      <label htmlFor={inputId} className="sr-only">
        {t("label")}
      </label>
      <div className="relative">
        <SearchIcon
          aria-hidden="true"
          className="pointer-events-none absolute inset-y-0 start-4 my-auto size-5 text-muted"
        />
        <Input
          ref={input}
          controlSize="lg"
          id={inputId}
          name="q"
          type="search"
          role="combobox"
          aria-expanded={expanded}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={activeOption?.id}
          autoComplete="off"
          enterKeyHint="search"
          maxLength={200}
          placeholder={t("placeholder")}
          value={query}
          onChange={(event) => {
            setQuery(event.target.value);
            setActive(-1);
            setOpen(true);
          }}
          onFocus={() => {
            setRecent(readRecent());
            setOpen(true);
          }}
          onBlur={() => mode === "page" && setOpen(false)}
          onKeyDown={onKeyDown}
          className="ps-12 [&::-webkit-search-cancel-button]:appearance-none"
        />
      </div>
      <p className="sr-only" role="status" aria-live="polite">
        {status}
      </p>
      <div
        id={listId}
        role="listbox"
        aria-label={t("label")}
        hidden={!expanded}
        className={
          mode === "page"
            ? "absolute inset-x-0 top-full z-30 mt-1 max-h-[60vh] overflow-y-auto rounded-lg border border-border bg-surface p-2 shadow-lg"
            : "mt-3 space-y-3"
        }
      >
        {!searching && recent.length > 0 && (
          <div role="group" aria-labelledby={`${id}-recent`}>
            <div className="flex items-center justify-between px-3 pb-1">
              <span id={`${id}-recent`} className="text-xs font-semibold tracking-wide text-muted uppercase">
                {t("recent")}
              </span>
              <button
                type="button"
                onMouseDown={(event) => event.preventDefault()}
                onClick={() => {
                  clearRecent();
                  setRecent([]);
                  document.getElementById(inputId)?.focus();
                }}
                className="inline-flex min-h-11 items-center rounded px-3 text-xs text-muted underline-offset-4 hover:underline"
              >
                {t("clearRecent")}
              </button>
            </div>
            {options.map((option) =>
              option.type === "recent" ? (
                <div key={option.id} {...optionProps(option)}>
                  <Clock aria-hidden="true" className="size-4 text-muted" />
                  <span className="truncate text-text">{option.text}</span>
                </div>
              ) : null,
            )}
          </div>
        )}
        {groups.map((group) => (
          <div key={group.kind} role="group" aria-labelledby={`${id}-g-${group.kind}`}>
            <p
              id={`${id}-g-${group.kind}`}
              className="px-3 pb-1 text-xs font-semibold tracking-wide text-muted uppercase"
            >
              {t(GROUP_LABEL[group.kind])}
            </p>
            {options
              .filter((option) => option.type === "result" && option.result.kind === group.kind)
              .map((option) =>
                option.type === "result" ? (
                  <div key={option.id} {...optionProps(option)}>
                    <ResultBody result={option.result} />
                  </div>
                ) : null,
              )}
          </div>
        ))}
        {allOption && (
          <div {...optionProps(allOption)}>
            <span className="font-medium text-text underline underline-offset-4">{t("seeAll")}</span>
          </div>
        )}
      </div>
      {/* first results on their way: result-shaped placeholders (016a FR-015) */}
      {mode === "dialog" && searching && !shown && !showFailure && (
        <ul aria-hidden="true" className="mt-4 space-y-3 px-1">
          {[0, 1, 2].map((i) => (
            <li key={i} className="flex items-center gap-3">
              <Skeleton className="h-9 w-16 shrink-0 rounded-md" />
              <span className="flex flex-1 flex-col gap-1.5">
                <Skeleton className="w-3/4" />
                <Skeleton className="h-3 w-1/3" />
              </span>
            </li>
          ))}
        </ul>
      )}
      {/* on /search the page shows its own drawn empty state (016a) */}
      {mode === "dialog" && shown && total === 0 && !showFailure && (
        <div className="mt-4 px-1 text-sm text-muted">
          <p>{t("empty", { query: trimmed })}</p>
          <p className="mt-1">
            {t("emptyHint")}{" "}
            <a
              className="text-text underline underline-offset-4"
              href={locale === "en" ? "/courses" : `/${locale}/courses`}
            >
              {t("browseCourses")}
            </a>{" "}
            ·{" "}
            <a
              className="text-text underline underline-offset-4"
              href={locale === "en" ? "/answers" : `/${locale}/answers`}
            >
              {t("browseAnswers")}
            </a>
          </p>
        </div>
      )}
      {showFailure && <p className="mt-4 px-1 text-sm text-danger">{t("error")}</p>}
    </div>
  );
}
