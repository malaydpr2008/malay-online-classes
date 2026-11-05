# Quickstart: Engagement (Slice 006)

Prerequisites: `just dev-up`, `just migrate`, `just seed-cms`, `just seed-courses`, `just seed-videos`, then `just seed-engagement` (development and CI only). It makes one course with 24 likes and one with 25, and a discussion with replies, a report and a flagged comment. `just seed-engagement --comments 1000` adds a long discussion for timing.

## Demo

1. **Threshold.** Open the catalog as a Visitor. The 24-like course shows no count, the 25-like one shows 25. Sign in, like the 24-like course: the button shows it as liked, and within the page's revalidation time the count shows 25.
2. **Reading.** Open a lesson without signing in. Comments load as you scroll to them, in both `/` and `/hi`, with the same discussion.
3. **Writing.** Sign in. Post, reply to a reply, edit, then delete. The name shows as "Priya S."
4. **Rate limit.** Post 6 comments in a minute. The sixth is refused and its text stays.
5. **Reporting.** Report a comment as another Learner. Sign in as a Reviewer (`just totp <secret>`), open `/cms-admin/` → Comments to review: it is listed, and it stays public until you decide. Approve it.
6. **Profanity.** Post text with a listed word. It shows "awaiting review" to you and nothing to a Visitor. Approve it in the queue.
7. **Instructor.** With `Instructor.user` linked, post as a Learner: `just mail` shows the email. As the instructor, reply (badge), pin, mark an answer, hide. Try the same on another course: refused.

## Checks

`just verify`, `just e2e-ci`, `just lcp-compare`. Timing of a first comment page at 1,000 comments is recorded in `validation.md`.
