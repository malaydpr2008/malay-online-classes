# Quickstart: Video Q&A (Slice 007)

Prerequisites: `just dev-up`, `just migrate`, `just seed-cms`, `just seed-courses`, `just seed-videos`, `just seed-engagement`, then `just seed-qa` (development and CI only). It makes the Answers section in both languages, 30 published Questions across subjects and tags (some with Hindi versions, one with 25 likes), block 8 on the home page, and suggestions in every status. `just seed-qa --questions 2000` adds volume for timing.

## Demo (acceptance criterion)

1. **Publish a video answer.** As a Content Editor (`just totp <secret>`), `/cms-admin/` → Answers → add a Question with a ready library video, subject and tags; submit. As a Reviewer, publish. Open `/answers/{slug}` and `/hi/answers/{slug}` as a Visitor: the video plays. Try publishing with a processing video: refused.
2. **A suggestion flows through the queue.** As a Learner, `/answers/ask`: submit with "Show my name" ticked. `/me/questions` shows New. As an Editor, Suggested questions → accept → Create Question (prefilled), add the video, publish. The suggestion is Answered; `/me/questions` links to it; `just mail` shows the email; the page shows "Asked by …".
3. **Decline.** Decline another suggestion as a duplicate with a link: the Learner sees the reason, note and link; no email.

## Other checks

4. **Browse.** `/answers`: filter by subject and tag, "Most liked", search an English and a Hindi word, load more; addresses are shareable.
5. **Engagement.** Like, comment, report on a Question; the report appears in Comments to review.
6. **Block 8.** Home shows the 4 newest Questions; switch to manual in the admin and publish.
7. **Limits.** A fourth suggestion in a day is refused and keeps the text.

## Gates

`just verify`, `just e2e-ci`, `just lcp-compare` (now includes `/answers` and a Question page). Timing for search over 2,000 Questions goes in `validation.md`.
