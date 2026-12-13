# 12 · Product Requirements (PRD)

> Started 2026-12-13. **This is the product's one list of requirements:** what we build, for whom, and why. It sums up
> and points to the detailed docs. When they disagree, the constitution (`.specify/memory/constitution.md`) wins, then
> the newest owner decision (marked with its date), then this file. Every change to code goes through the Spec Kit
> pipeline (`docs/08-slice-roadmap.md`): a requirement here becomes a slice brief, never a direct change.
> Architecture decisions are recorded in `docs/adr/` (the newest is ADR-0020).

## 1. Product
**Malay Online Classes** (malayonlineclasses.in) makes good education free for anyone, in English and Hindi. It has two
parts on one website, one repo and one set of accounts:

| Part | What it is | Detail |
|---|---|---|
| **Online classes** | Free video and text courses, Answers, blog, community on Telegram, donations | `docs/00`, `02`, `10` |
| **Shreeji Tutorials** | Our partner institute in Dungarpur and the institute service under its name: public page, registration, students, documents, attendance, events, promotion | `docs/07`, `docs/11`, ADR-0020 |

**Since 2026-12-13 (owner, ADR-0020):** the institute service formerly called **Vidya Setu** is part of Shreeji Tutorials
and carries its name. The Shreeji Tutorials page `/institute` is the door to all of it. Other institutes may still join
under the Shreeji Tutorials brand. Coins and programs stay with Malay Online Classes as a whole.

## 2. People
| Person | Needs |
|---|---|
| **Learner / visitor** | Find a course fast on a cheap phone, start in one tap, continue where they stopped, read in Hindi or English |
| **Member** | A profile, Telegram in one tap, the right groups, events and announcements; coins and their history (027) |
| **Shreeji staff** (head, front desk, page manager, teacher) | Registrations, students, batches, documents and attendance on a phone, in plain words |
| **Student and parent** | Their batch and times, attendance, documents and notices; one parent account for several children |
| **Owner and our staff** | Courses, pages, media, people, Telegram and the institute's totals from one workspace |
| **Writer, reviewer, instructor** | Write and review lessons and articles, with drafts and review |

## 3. Requirements
### 3.1 Online classes (built, slices 000 to 023)
- R1 Courses (series, masterclass, text), learning paths, catalog and search, player with progress (`docs/02`).
- R2 Likes (shown at 25 or more), comments with moderation, video Q&A (`docs/02`, slices 006 and 007).
- R3 CMS pages from a block library, blog, both languages with fallback either way (ADR-0016, ADR-0017).
- R4 Sharing with drawn preview cards, SEO, UPI donations (slices 008, 009).
- R5 Profiles, Telegram link, groups, posts, events and automatic posts (`docs/10`).
- R6 Staff workspace with reports as totals only (slice 015).

### 3.2 Shreeji Tutorials (the institute)
Built in slices 016, 017 and 024 to 026a; renamed and moved under `/institute` by slice 026c.
- R7 **One name and one home** (ADR-0020): everything people see says Shreeji Tutorials; every institute address lives
  under `/institute/…`; old Vidya Setu addresses redirect for good (printed slips and QR codes keep working).
- R8 Public page of the institute, composed by editors, plus the gallery (slices 016, 017).
- R9 Registration from the website, at the counter and on paper, from one form; alerts; accept into a batch; joining
  slips with a code (slice 025, `docs/11` part 4).
- R10 People and roles inside the institute (head, front desk, page manager, teacher); a Telegram code guards the work
  area (slice 024).
- R11 Documents (receipts, letters, identity cards) numbered per financial year, never changed, checked by QR;
  attendance on a phone, 30 students in under 30 s (slice 026).
- R12 Easy to use: fits a 360 px phone, the day's work first, 16 px buttons, plain words in both languages (026a).
- R13 Events with passes and reminders; news, gallery, visitors, newsletter (028).
- R14 Promotion: posters, home page and Telegram promotion, reach report counted without names (029).
- R15 Student and parent page in full, notices, questions (030).
- R16 Ready for other institutes under the brand: download and leaving, guides, load test (031).
- **Never:** payment details, accounts, dues or sums of an institute's money (V4); a child's data to anybody who
  doesn't need it; one institute's records to another (ADR-0019).

### 3.3 Programs and coins (Malay Online Classes, slice 027 and on)
- R17 Only the owner creates coins; institutes (Shreeji Tutorials first) and our own events receive volumes for approved
  programs and hand them out as one-time cards (`docs/11` part 7, decisions V8 and V13).
- R18 Scan a card → website → sign in or sign up (sign-up unchanged) → coins; members see their coins and where they came
  from. The coin book is append-only and its totals always match.
- R19 Later (032 and on): game profile, challenges, lobbies, tasks, the mobile game; never shows marks.

## 4. Quality bars (all slices)
Home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1 (median of 3); WCAG AA; English and Hindi together; business rules only in the
backend; every public read through its public rule; CI green before merge (`CLAUDE.md`, constitution).

## 5. Open questions (for slice 026c's `/speckit-clarify`)
| # | Question | Leaning |
|---|---|---|
| Q1 | How does another institute appear under the brand: "Shreeji Tutorials · {name}", a partner, a centre? | Ask the owner |
| Q2 | Addresses of another institute's public page and work area under `/institute/…` (Shreeji's own page is `/institute`) | `/institute/{slug}` with reserved sub-paths |
| Q3 | Which sub-paths does the service reserve under `/institute` (e.g. `register`, `work`, `join`, `my`), and how are they kept apart from CMS children such as `gallery`? | Reserve a fixed list; page forms refuse it |
| Q4 | Does "Find an institute" (029) stay, and under which name? | Keep, as "Institutes with Shreeji Tutorials" |
| Q5 | Hindi spelling of the name in the interface | श्रीजी ट्यूटोरियल्स |
| Q6 | Staff menu label for the owner's screens (formerly "Vidya Setu") | "Shreeji Tutorials" |

## 6. Change log
| Date | Change | Source |
|---|---|---|
| 2026-12-13 | PRD created. Vidya Setu moves under Shreeji Tutorials and takes its name; code keeps `setu`; coins stay site-wide | Owner; ADR-0020 |
