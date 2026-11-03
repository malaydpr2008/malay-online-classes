# ADR-0008 · Course URLs, the public rule and redirects

**Status:** accepted (slice 003) · **Date:** 2026-11-03

## Context
Courses are Wagtail pages (`CoursesIndexPage → CoursePage → ChapterPage → LessonPage`, ADR-0001).
Links to courses and lessons are shared on WhatsApp, so they must be short and stable. Wagtail
publishes parents and children separately, and editors build courses over several sessions.

## Decision
1. **Lesson URLs skip the chapter:** `/courses/{course}/{lesson}`. Chapters have no page of their own
   (`/courses/{course}#{chapter}`). Lesson slugs are unique within a course. Paths come from the English
   source page; `/hi/...` mirrors them (ADR-0007).
2. **A derived public rule** instead of publish-time validation: a course is public when it, its courses
   section, at least one chapter and a lesson in that chapter are live. Lesson count, total minutes and
   last-updated are denormalised onto every language version on each structural change. One queryset
   (`courses.public.public_courses()`) is the only way the API reads courses.
3. **Redirects** are Wagtail `Redirect` rows maintained by our own handlers (`courses/redirects.py`):
   on slug change or move of an English page, every live page in the subtree gets a permanent redirect
   from its old *public* path. Page redirects point at the page, so chains resolve in one hop; snippet
   pages (subjects, paths) point at a link that later renames update. Wagtail's auto-create is off: it
   records `url_path`s, which include chapters. The web asks `/api/v1/redirects/resolve/` only after a
   404 and answers 308 in the request's language.

## Consequences
- Moving a lesson between chapters of the same course changes nothing for Visitors.
- A published course without published lessons is invisible (the admin warns); masterclass courses stay
  invisible until video lessons exist (slice 004).
- Lookups cost nothing on live pages; redirect lookups are cached under the `cms` tag like all content.
