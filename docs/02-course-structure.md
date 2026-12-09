# 02 · Course Structure Design

> This is the core product design. Change it only with a recorded decision, because catalog,
> player, progress, SEO and the mobile app all depend on it.

## 1. Content hierarchy
```
Subject (Category)            e.g. Mathematics, Physics, Computer, Spoken English
 └─ Course                    format: series | masterclass | text
     └─ Chapter (Section)     ordered; optional for masterclass
         └─ Lesson            kind: video | article | resource   (later: quiz, live_recording)

Learning Path                 ordered list of Courses with a goal, e.g. "Class 10 Maths – complete"
Tag                           cross-cutting, e.g. "board-exam", "beginner", "formula-sheet"
```
- A course belongs to **one primary Subject** and has any number of Tags.
- A course can appear in many Learning Paths.
- In Wagtail the tree is `CoursesIndex → CoursePage → ChapterPage → LessonPage`. This gives
  drafts, revisions and per-subtree permissions (an instructor can edit only their own course).

## 2. Course formats (one model, a `format` field)

| Format | Use when | Structure | Page layout |
|---|---|---|---|
| **Series** | Multi-part teaching (most courses) | ≥1 chapter, ≥1 lesson each; video, article and resource lessons can be mixed | Course landing → lesson player with curriculum sidebar |
| **Masterclass** | One long, deep-dive video | Exactly 1 video lesson with **chapter markers** (timestamps), a transcript and notes | Cinematic single page: player at the top, marker list, notes below. No separate player page |
| **Text course** | Written tutorials / notes | Chapters of article lessons | Landing → reader with a sticky TOC, reading time and progress bar |

A text lesson can appear inside a video series (for example "Formula sheet" after a video), and
a video lesson can have a long article description. Every lesson kind supports a rich block body.

## 3. Models (fields)

### Course
| Field | Notes |
|---|---|
| title, subtitle, slug | localized (en/hi) |
| format | series / masterclass / text |
| subject (FK), tags (M2M) | |
| level | beginner / intermediate / advanced / all-levels |
| language | en / hi / bilingual (the language spoken in the content, independent of UI language) |
| cover image, trailer (VideoAsset, optional) | cover is 16:9, and the OG image is generated from it |
| short description (≤ 160 chars) | used for cards, meta description and share text |
| about (blocks) | long description |
| outcomes[] | "What you'll learn", 4–8 bullet points |
| prerequisites[], audience[] | |
| instructors (M2M → Instructor profile) | |
| faq[] (question, answer) | also produces FAQPage JSON-LD |
| resources (documents) | course-level downloads |
| related courses (M2M) | manual, otherwise falls back to pgvector similarity |
| status | draft → in review → published / scheduled; also archived |
| featured, sort priority | for the home page and catalog curation |
| computed: total duration, lesson count, last updated | denormalized on publish |
| offline program link (optional) | promotes the matching offline program |

### Chapter
title, slug, order, summary (optional), and `is_preview_free` (reserved for future paid use; ignored for now).

### Lesson
| Field | Notes |
|---|---|
| title, slug, order, kind | |
| video (FK VideoAsset) | for kind = video |
| markers[] | (time, label), for in-video chapter navigation |
| transcript | VTT or text, searchable, bilingual optional |
| captions[] | VTT per language, for accessibility |
| body (blocks) | article content or video notes/description |
| resources (documents) | PDFs, worksheets |
| duration | auto from the video, or reading time for articles |
| allow comments | default on |

### VideoAsset (media library)
provider (self / youtube / bunny), source id, status (uploaded / processing / ready / failed),
duration, poster, sprite (thumbnails while scrubbing), renditions, original (private), size and
checksum. One asset can be reused by several lessons.

**As built (slice 004, `specs/004-video-pipeline/`):** `videos.VideoAsset` (providers self / YouTube; Bunny
reserved), uploads via tus (≤ 5 GB, 50 MB chunks), one ffmpeg pass into an fMP4 HLS ladder 360p–1080p (never
above the source), automatic poster and scrub thumbnails. Video lessons hold `markers` (pasted as
`MM:SS label` lines; labels translatable, times synced), WebVTT captions per language and transcripts (VTT or
text; without a transcript the captions are shown as one). A video lesson is public only while its video is
playable. Masterclasses: exactly one chapter with one video lesson, served at `/masterclass/{slug}`.

**YouTube playlist sync (slice 007a, [ADR-0013](adr/0013-youtube-playlist-sync.md)):** a series course or one chapter
can follow a YouTube playlist. New videos arrive as draft video lessons; YouTube owns the English title, the lesson's
**About this video** text (`LessonPage.about_video`, plain text with links, shown above the notes), the poster,
duration and order inside a chapter, and those fields are read-only in the admin while synced. The website owns
chapters, Hindi, publishing and slugs. Videos that become unavailable on YouTube, or leave the playlist, are hidden
(not unpublished) and the editor is emailed once. Admin: "YouTube sync" (`/cms-admin/youtube-sync/`).

### LearningPath
title, slug, description, cover, ordered courses with optional notes like "Do this after…",
level, and estimated total hours.

**One-language content and mixed courses (slice 018d, [ADR-0017](adr/0017-two-way-language-fallback.md)):** a
course, lesson, subject, learning path or Question may exist in English only, Hindi only or both; each is public for
readers of both languages (the reader's version when live, otherwise the other with a badge or notice). A course's
curriculum is the **union of its live versions**: a lesson or chapter written in one language only is listed in its
place (after the item before it in its own version), and `lesson_count` / `total_minutes` count the union. Likes,
comments, bookmarks and progress point at an item's first-created version, so they stay when the other language is
added. A Hindi-only course lives under the Hindi courses section and is public while that section is live.

## 4. Pages and UX

### Catalog (`/courses`): one page for all types
- Search bar (FTS + typo tolerance) with instant results. (As built in slice 010: a `q` field above the results; typing
  swaps the results in place, the words stay in the address, relevance is the default order with a query.)
- Facets: Subject · Format (Series / Masterclass / Text) · Level · Language · Duration buckets
  (< 1 h, 1–5 h, 5 h +).
- Sort: Recommended (featured, then popular) · Newest · Most watched · Shortest.
- Rows when no filter is set: "Continue learning" (signed in), Featured, Learning Paths,
  per-Subject rows. With filters set it becomes a responsive grid with infinite scroll.
- Filters are kept in the URL, so filtered views can be shared on WhatsApp.
- Course card: cover, format badge, title, instructor, lesson count and duration, level,
  progress ring (signed in), and the like count only when ≥ 25.

### Course landing (`/courses/[slug]`)
1. Hero: cover or trailer, title, subtitle, badges (format, level, language), stats
   (lessons, duration, updated), primary CTA (**Start learning** / **Resume lesson X**),
   secondary actions (Share, Save).
2. What you'll learn (outcome grid).
3. Curriculum accordion: chapters → lessons with kind icon, duration and a done tick. The first
   chapter is expanded.
4. About (blocks) · Prerequisites and audience · Instructor card.
5. Resources · FAQ.
6. Share bar (WhatsApp, Facebook, copy link) and a gentle donate card.
7. Related courses and the Learning Paths containing this course.
8. Comments (always visible). The like count appears at ≥ 25.

### Lesson player (`/courses/[course]/[lesson]`)
- **Desktop:** the player or reader takes the main column. A collapsible curriculum sidebar on
  the right shows progress.
- **Mobile:** the player sticks to the top, with tabs below it: *Notes · Transcript · Resources ·
  Curriculum · Comments*.
- Player: HLS adaptive, speed 0.5–2×, quality, captions, keyboard shortcuts, marker ticks on the
  timeline, resume position, "share at current time" link, picture-in-picture.
- Footer: **Mark complete** (automatic at 90% watched or when an article is scrolled to the end),
  Previous / Next. Next autoplays after a 5 s countdown, and this can be cancelled.
- Article reader: sticky TOC, reading progress bar, font-size toggle, and good Devanagari
  typography (line-height 1.75).

### Masterclass page (`/masterclass/[slug]`, which redirects from `/courses/[slug]`)
A cinematic hero player, a marker list as a clickable "chapters" rail, a notes article,
resources and comments, all on one page.

### Learning path (`/paths/[slug]`)
A vertical stepper of courses with progress per course and a "Continue path" CTA.

## 5. Progress model
- `LessonProgress(user, lesson, position, percent, completed_at, last_touched_at)`, one per learner
  and lesson across language versions. `position` is seconds for a video and reading depth (0–100) for
  an article. Sent every 15 s while playing and on pause or leave. Reading progress is based on scroll depth.
- Rules live in the backend: a video completes at 90%, an article at 95% (or after 5 s on screen if it
  can't be scrolled), a resource lesson by **Mark complete** only. Undo clears completion and resets the percent.
- `CourseProgress` is derived: completed lessons / total. Resume points to the last lesson
  touched.
- Anonymous users: progress is kept in localStorage and **merged on sign-in**.
- "My Learning" (`/me/learning`): in progress, completed, saved, and paths.

## 6. Engagement (applies to Course, Lesson, Question, CMS article)
- **Likes:** one per user per object. The public count shows only when it reaches ≥ 25
  (`LIKE_DISPLAY_THRESHOLD`, set in admin). The user always sees their own like state.
- **Comments:** always visible. Two levels (comment → replies). Signed-in users only. Edit
  window of 15 min. Report button. Rate limit of 5/min. Optional pre-moderation for accounts
  under 24 h old. Admin can pin a comment and mark an "Instructor answer".
- Moderation queue in the admin, with a profanity list (en/hi) to auto-flag.

**As built (slice 006, `specs/006-engagement/`):** courses, masterclasses and lessons (a masterclass uses its course's
likes and discussion); Questions join in slice 007. No CMS article page type exists yet, so About, Goals and Legal pages
have neither (blog articles join as kind `article` in slice 018). Discussions and likes are shared by language versions. Comments are plain text of up to 2,000 characters
with no clickable links, and names show as "Priya S." with no profile photo. A listed word holds a comment hidden until
a moderator approves it; reports only add to the queue and never hide anything by themselves. Pre-moderation of accounts
under 24 hours old is a site setting, off by default. Discussions load in the browser, so comment text isn't in the
page's HTML or indexed by search engines.

## 7. Video Q&A (`/answers`)
- `Question`: title, question body, **video answer** (VideoAsset), optional text answer (blocks),
  subject or tags, linked course or lesson, asked-by (optional credit), published date.
- The list page has search (FTS + semantic), subject and tag chips, "Most liked", "Newest".
- Detail page: question, video answer, related questions (pgvector), comments.
- **Ask a question:** signed-in users submit, and the admin gets a queue (new → accepted →
  answered / declined). While typing, "similar answered questions" are suggested to reduce
  duplicates.

**As built (slice 007, `specs/007-video-qa/`):** a Question is a Wagtail page under the Answers section and can't be
published without a video that is ready to play; the written answer uses the lesson block set. `/answers` has word search
(English and Hindi, title before text), subject and topic chips, "Most liked" and "Load more"; related questions are
chosen by shared topics, then subject. Meaning-based search, typo tolerance and "similar questions while typing" are
slice 010. **As built (slice 010, ADR-0014):** `/answers` uses the site search (typos, Hindi, meaning); related
questions keep the topic rule first and are filled by the most similar Questions; `/answers/ask` suggests up to 5
already-answered Questions after three words. Lessons list up to 3 "Answers about this topic"; course pages fill
"Related courses" after the Editor's choices. Learners send at most 3 suggestions a day from `/answers/ask` and follow them in `/me/questions`; staff work
"Suggested questions" in `/cms-admin/` (accept, decline with a reason and note, reopen, "Create Question"), and
publishing a Question made from a suggestion marks it answered and emails the learner once. The asker is named
("Priya S.") only if they ticked "Show my name", which they can untick later. Questions share the slice 006 likes and
discussion; they have no instructor, so no instructor email or badge.

## 8. Authoring workflow (admin)
1. Create Course (format, subject, cover, short description, outcomes).
2. Add Chapters, then add Lessons inline. Video lessons pick from or upload to the media library
   (tus resumable, with progress). Articles use the block editor.
3. Add markers (paste `00:00 Intro` lines, parsed automatically) and upload VTT captions or a
   transcript.
4. Preview in the Next.js view (draft mode) → Submit for review (optional) → Publish or
   Schedule.
5. On publish: durations are computed, the search index and embeddings are updated, ISR pages
   revalidate, the OG image regenerates and the sitemap is pinged. (As built in slice 008: the card
   URL carries a content version, so a change gives a new image; the sitemap is always current and
   named in robots.txt. Search engines retired sitemap pings.)

## 9. URL scheme (stable, shareable, bilingual)
```
/{locale}/courses                      catalog          (locale = en | hi; en is the default and has no prefix)
/{locale}/courses/{course}             course landing
/{locale}/courses/{course}/{lesson}    lesson player
/{locale}/masterclass/{course}
/{locale}/paths/{path}
/{locale}/answers, /answers/{question}
/{locale}/subjects/{subject}
```
Slugs are ASCII (transliterated for Hindi titles) and never change after publish. Renaming
creates an automatic redirect.

As built in slice 003 (ADR-0008): lesson URLs skip the chapter, so lesson slugs are unique within a
course; a course is public only when it has a published lesson in a published chapter; catalog search
waits for slice 010 (the catalog has facets, sorts and URL filters); "Most watched" waits for slice 005.
