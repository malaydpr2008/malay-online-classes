"use client";

import { ExternalLink } from "lucide-react";
import { useEffect, useState } from "react";
import { type QuestionCard, similarQuestions } from "@/lib/qa/api";

const MIN_WORDS = 3;
const PAUSE_MS = 600;

/**
 * Already-answered Questions like the one being typed (slice 010 US4, FR-017): after three words and a
 * pause, up to five links that open in a new tab so the draft stays. Nothing shows when nothing is
 * similar enough (the server decides). Sending is never blocked.
 */
export function SimilarQuestions({ text, locale, title }: { text: string; locale: "en" | "hi"; title: string }) {
  const [found, setFound] = useState<{ text: string; results: QuestionCard[] }>({ text: "", results: [] });
  const words = text.trim().split(/\s+/).filter(Boolean);
  const enough = words.length >= MIN_WORDS;
  const query = words.join(" ");

  useEffect(() => {
    if (!enough) return;
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      const results = await similarQuestions(locale, query, controller.signal);
      if (!controller.signal.aborted) setFound({ text: query, results });
    }, PAUSE_MS);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [enough, query, locale]);

  const shown = enough ? found.results : [];
  return (
    <div aria-live="polite" data-testid="similar-questions">
      {shown.length > 0 && (
        <section className="mt-3 rounded-lg border border-border bg-surface-2 p-4">
          <h3 className="text-sm font-semibold text-text">{title}</h3>
          <ul className="mt-2 space-y-1">
            {shown.map((question) => (
              <li key={question.key}>
                <a
                  href={`${locale === "en" ? "" : `/${locale}`}${question.path}`}
                  target="_blank"
                  rel="noopener"
                  className="inline-flex items-center gap-1 text-text underline underline-offset-4"
                  lang={question.fallback ? question.content_locale : undefined}
                >
                  {question.title}
                  <ExternalLink aria-hidden="true" className="size-3.5 shrink-0 text-muted" />
                </a>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
