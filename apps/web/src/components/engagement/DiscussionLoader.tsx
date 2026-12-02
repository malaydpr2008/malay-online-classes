"use client";

import { type ComponentType, useEffect, useRef, useState } from "react";
import { type EngagementKind, fetchSummary, primeComments } from "@/lib/engagement/api";
import { ACTION_SLOT, BODY_SLOT, DiscussionSkeleton } from "./DiscussionSkeleton";
import type { EngagementLabels } from "./labels";

type Props = { kind: EngagementKind; itemKey: string; labels: EngagementLabels; heading: string };
type DiscussionProps = Omit<Props, "heading">;

/**
 * The boundary that keeps the discussion out of the route's first-load JS (research R2): `import()` runs
 * in an effect, and only when the section nears the screen or a link points at a comment. A tab panel
 * that isn't showing has no size, so its section loads when the tab opens.
 */
export function DiscussionLoader({ kind, itemKey, labels, heading }: Props) {
  const section = useRef<HTMLElement>(null);
  const [Discussion, setDiscussion] = useState<ComponentType<DiscussionProps> | null>(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const element = section.current;
    if (!element) return;
    let done = false;
    const load = () => {
      if (done) return;
      done = true;
      observer?.disconnect();
      primeComments(kind, itemKey);
      void fetchSummary(kind, itemKey);
      import("./Discussion").then((module) => setDiscussion(() => module.Discussion)).catch(() => setFailed(true));
    };
    let observer: IntersectionObserver | null = null;
    const panel = element.closest<HTMLElement>("[data-tab-panel]");
    const isDesktop = window.matchMedia("(min-width: 1024px)").matches;
    // The lesson has one copy for its mobile tab and one for desktop: only the showing one wakes.
    const shown = panel ? !isDesktop : element.offsetParent !== null;
    if (shown && (window.location.hash.startsWith("#comment-") || !("IntersectionObserver" in window))) {
      if (panel) document.querySelector<HTMLElement>(`[data-tab="${panel.id}"]`)?.click();
      load();
    } else {
      observer = new IntersectionObserver((entries) => entries.some((entry) => entry.isIntersecting) && load(), {
        rootMargin: "400px",
      });
      observer.observe(element);
    }
    return () => observer?.disconnect();
  }, [attempt, kind, itemKey]);

  return (
    <section ref={section} data-testid="discussion" className="scroll-mt-20">
      {Discussion ? (
        <Discussion kind={kind} itemKey={itemKey} labels={labels} />
      ) : (
        <>
          <h2 className="text-xl font-semibold text-text">{heading}</h2>
          {/* the same slots as the loaded discussion, so its arrival moves nothing below */}
          <div className={ACTION_SLOT} />
          <div className={BODY_SLOT}>
            {failed ? (
              <p role="alert" className="text-sm text-danger">
                {labels.loadFailed}{" "}
                <button
                  type="button"
                  className="font-semibold underline"
                  onClick={() => {
                    setFailed(false);
                    setAttempt((value) => value + 1);
                  }}
                >
                  {labels.retry}
                </button>
              </p>
            ) : (
              <DiscussionSkeleton />
            )}
          </div>
        </>
      )}
    </section>
  );
}
