# ADR-0011: Discussions load in the browser and aren't indexed

**Status:** accepted (slice 006, 2026-11-05)

## Context
Public pages are ISR (ADR-0007, ADR-0010). Comments change constantly, carry learners' names, some of them minors', and
hold unmoderated text. A page's HTML can't include them without one of: revalidating a page per comment, rendering each
request, or serving stale discussions.

## Decision
The discussion is fetched by the browser as its section nears the screen, through a route-local bundle imported in an
effect (`DiscussionLoader`). Comment text isn't in the HTML, so search engines don't index it through normal crawling. On
public pages a learner's name is shortened ("Priya S.") with no photo.

## Consequences
- Pages stay cached, and the discussion can't affect LCP or the home budget.
- Discussions bring no search traffic and aren't readable without JavaScript. A lesson without JavaScript shows only the
  section's heading.
- Slice 007 reuses the same mechanism through `engagement/targets.py`. If Q&A needs its *question and answer* indexed,
  those are editor-written page content and render on the server as usual; only comments stay out.
- Slice 008's structured data must not claim comment counts the HTML doesn't show.

## Alternatives
Server-rendered first page of comments: stale within ISR's 300 s, adds query cost to each render, and publishes minors'
names to search engines. Rejected.
