# 00 · Vision & Scope

## Mission
**Malay Online Classes** makes high-quality education free for anyone, in English and Hindi. It
offers well-structured video and text courses, and it also runs the offline classes of our partner
institute, **Shreeji Tutorials** in Dungarpur, from the same platform (`docs/07-institute.md`).

## Goals
1. **Learners:** a premium, distraction-free experience that is easy to use on low-end phones.
   Anyone can watch without an account. Signing in unlocks progress tracking, comments and likes.
2. **Admin and staff:** full control over courses, pages, media and people from one admin. Roles
   let work be delegated as the workload grows.
3. **Institute (Shreeji Tutorials):** registrations, students, batches, documents and attendance in one system,
   instead of registers and spreadsheets, all under the Shreeji Tutorials name and its page `/institute`; other
   institutes may join under the brand (owner, 2026-12-13; ADR-0020, `docs/12-prd.md`).
4. **Growth:** content that is easy to share on WhatsApp and Facebook, with rich previews,
   good SEO and UPI donations.
5. **Community (owner, 2026-12-08/09):** people register with a phone number and a profile, connect Telegram, and
   staff reach them and run our Telegram groups, posts, events and announcements from the workspace
   (`docs/10-profile-and-telegram.md`). No separate community site.
6. **Sustainability:** runs on our own home server at near-zero cost, and is well organized
   enough to scale content, staff and a future mobile app.

## Users (personas)
| Persona | Needs |
|---|---|
| **Learner** (student, often on mobile) | Find a course fast, start in one tap, resume where they left off, read notes in Hindi or English |
| **Guardian** | See the offline student's attendance, fees and results |
| **Offline student** | Portal for batches, materials, fee receipts and announcements |
| **Member** (any registered person) | A profile; Telegram linked in one tap; the right groups, events and announcements |
| **Admin / owner** | Create courses and pages, upload video, manage everything, see reports |
| **Content editor / instructor** | Write and edit lessons and pages, with drafts and review |
| **Front desk / accountant / teacher** | Enquiries and admissions, fee entry and receipts, attendance and results |

## In scope (v1)
Video and text courses (series, masterclass, text course) · learning paths · catalog with search ·
lesson player with progress · comments and likes (likes displayed at ≥25) · video Q&A page ·
CMS pages with a premium block library · UPI donations · WhatsApp/FB sharing and SEO · email,
Google and Facebook sign-in · roles and permissions · institute management (programs, batches,
enquiries, admissions, fees, attendance, results, student portal) · self-hosted ops.

## Out of scope (v1, planned later)
React Native app (the API is ready for it from day one) · paid courses or payment gateway ·
quizzes and certificates · live classes · WhatsApp Business API automation.

## Success metrics
- Home page LCP < 2 s on 4G mobile. Lighthouse ≥ 90 on all categories.
- An admin can publish a new multi-chapter course in < 15 minutes, excluding upload time.
- Share previews render correctly on WhatsApp and Facebook for 100% of public pages.
- Zero data loss, proven by a monthly restore drill.
- Fee dues and receipts are fully digital for every offline student.
