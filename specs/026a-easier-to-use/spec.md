# Feature Specification: Easier to use (Slice 026a)

**Feature Branch**: `026a-easier-to-use`

**Created**: 2026-12-12

**Status**: Approved and building (owner, 2026-12-12: "start 026a", then "implement fully then wrapup")

**Input**: owner, 2026-12-11: "the whole interface must become easy and accessible for people" (`docs/08-slice-roadmap.md`
§ 026a). Few steps, plain words, big buttons, everything from the menu, Hindi as good as English.

**Who uses it**: institute offices (head, front desk), teachers, parents and students. Not technical, mostly on phones,
some with weak eyes. Shreeji starts on 2027-03-01, so 026a goes live before then.

**Scope so far**: the owner has not yet said which screens felt hard. This draft fixes what a walk through the screens
found (below). The owner's answers add to it as **delivery D**, page by page, before D is built.

**Data, not code**: as always, no names or phones of Shreeji's people in code, tests or docs.

## What the walk through the screens found

1. **Vidya Setu is hard to find.** No menu has it. A head goes: picture → My account → the Vidya Setu card → Vidya Setu →
   Open → the institute. That is five taps every morning. A parent takes the same road to see attendance.
2. **The institute's parts are hidden on a phone.** Up to ten tabs sit in one strip that scrolls sideways. On a 360 px phone
   only three or four show, and nothing says there are more. My account has the same strip (five tabs).
3. **The institute's first page doesn't help with the day.** It shows "first steps" forever (even when done) and a
   "Coming soon" box. The daily work (mark attendance, a new receipt, add a student, new registrations) is one or two
   tabs away.
4. **Buttons and tabs use small letters** (14 px). Large enough for the rules, small for older eyes on a phone.
5. **Some texts are long**: two intros are over 160 letters, and a few words are office words ("What happened",
   "Registrations", "Records"). Hindi has every text, but nobody has read all the Hindi aloud on a phone yet.

## User Stories

### US1 · Reach it in one tap (P1, delivery A)
A signed-in person finds **Vidya Setu** in the picture menu and in the phone Menu. A person with just one institute and no
children registered goes straight into that institute. A parent finds their children's attendance and papers from the
same place.

**Acceptance**:
1. Signed in, the picture menu and the phone Menu show "Vidya Setu" (Hindi "विद्या सेतु"); signed out they don't.
2. Opening Vidya Setu with exactly one institute and nothing else to show opens that institute; with more, the list.
3. From the home page, a head reaches marking attendance in **at most 3 taps** on a phone.

### US2 · All parts visible, the day's work first (P1, delivery A)
The institute's parts wrap onto two lines instead of scrolling sideways, so all are seen. The first page of an institute
shows large buttons for the person's daily work, by role: **Mark attendance**, **New receipt**, **Add a student**, **New
registrations (count)**, **Make a letter or card**. First steps show only until they are done, and can be hidden. The
"Coming soon" box goes.

**Acceptance**:
1. At 360 px no page of Vidya Setu or My account scrolls sideways (checked in E2E for every part).
2. A teacher sees Mark attendance and My batches; the front desk sees the desk buttons; nobody sees a button the API would
   refuse.
3. First steps show to a head until "Hide these" (kept in that browser).

### US3 · Bigger, plainer (P2, delivery B)
Buttons and tabs use 16 px letters across the whole site; important pages get one short line instead of a paragraph;
office words get everyday words in both languages. Every inner page has a back link to where the person came from.

**Acceptance**:
1. Medium buttons, tabs and menu items are 16 px; the home page still meets its speed budget (CSS only, no new JS).
2. No intro on a Vidya Setu or My account page is over 120 letters (a unit test counts them in both languages).
3. The owner (or someone at Shreeji) reads the Hindi of Vidya Setu on a phone and marks what sounds wrong; we change it.

### US4 · What the owner found hard (delivery D)
Filled in from the owner's answers: the screen, what was hard, the change. Built after A and B.

## Out of scope
The look of the site (colours, fonts, logo); the staff area's own Wagtail screens unless the owner names them in D; new
features. The mobile app.

## Clarifications (decided while writing, to change if the owner objects)
- **Straight in** only when there is exactly one open institute and no child cards. The "Vidya Setu" link inside the
  institute opens `/setu?list=1`, which shows the list (applying again, a slip code) instead of going straight in.
- The picture menu stays tiny (home JS budget): a plain link, no list of institutes in it.
- **No API change.** First steps are hidden with a button, remembered in the browser, instead of a new "done" field:
  the head knows best when they are done, and 026a stays web-only (no new client, one CI round less).
- **Words:** "Overview" becomes "Home" (हिंदी "मुख्य"), "What happened" becomes "History" ("इतिहास").
- **Delivery D** waits for the owner's list; 026a closes without it, and D becomes its own small step when the owner names
  screens (owner, 2026-12-12: "implement fully then wrapup").
