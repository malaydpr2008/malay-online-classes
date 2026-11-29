# Contract: Default home composition and the Shreeji Tutorials band (Slice 016)

Written by `seed_cms` (dev/CI) and `setup_site` (production) from `institute/content.py` (research R9). Editors can
change everything afterwards (FR-003).

## Order (FR-001)

| # | Block | Options | Notes |
|---|---|---|---|
| 1 | Announcement bar | site-wide snippet | not in the body; shows only when one is active |
| 2 | `hero` | `gradient-mesh`, spacing `lg` | primary "Browse free courses" → `/courses`; secondary "Visit Shreeji Tutorials" → `InstitutePage` (page chooser; hidden while draft) |
| 3 | `stats` | theme `muted`, spacing `md` | the site's own honest stats (unchanged) |
| 4 | `continue_learning` | spacing `md` | renders nothing for Visitors |
| 5 | `course_carousel` | source `featured`, size M, spacing `md` | renders nothing without featured courses |
| 6a | `heading` | theme `accent`, spacing `sm`, align start | band: see below |
| 6b | `stats` | theme `accent`, spacing `none` | band |
| 6c | `instructor_spotlight` | theme `accent`, spacing `none`, variant `grid`, source `chosen` | band |
| 6d | `cta_banner` | theme `accent`, spacing `sm`, variant `simple` | band |
| 7 | `path_showcase` | spacing `md` | renders nothing without public paths |
| 8 | `qa_highlights` | source `latest`, limit 4, spacing `md` | renders nothing without Questions |
| 9 | `testimonials` | spacing `md` | renders nothing without approved testimonials |
| 10 | `upi_donation` | variant `compact`, spacing `sm` | slice 009 contract, unchanged |
| 11 | `faq` | width `narrow`, spacing `lg` | existing questions |

## Band content

| Part | English | Hindi |
|---|---|---|
| 6a eyebrow | Our partner institute | हमारा सहयोगी संस्थान |
| 6a title | Shreeji Tutorials | श्रीजी ट्यूटोरियल्स |
| 6a subtitle | English, art, animation and game development, taught in person in Dungarpur, Rajasthan. | अंग्रेज़ी, कला, एनिमेशन और गेम डेवलपमेंट: डूंगरपुर, राजस्थान में आमने-सामने कक्षाएँ। |
| 6b stat 1 | 25 · "years of teaching" | 25 · "वर्षों का अध्यापन" |
| 6b stat 2 | 1000 + "+" · "students taught" | 1000 + "+" · "विद्यार्थियों को पढ़ाया" |
| 6b stat 3 | 100 + "%" · "results so far" | 100 + "%" · "अब तक का परिणाम" |
| 6c instructors | Padmja Dixit, Malay Dixit (Instructor snippets) | same records, Hindi titles |
| 6d title | New batches from April 2027 | नए बैच अप्रैल 2027 से |
| 6d button 1 | "See Shreeji Tutorials" → `InstitutePage`, style primary | "श्रीजी ट्यूटोरियल्स देखें" |
| 6d button 2 | "WhatsApp us" → WhatsApp target, style secondary | "WhatsApp पर संदेश भेजें" |

The Hindi text is a first draft for the owner to review in the CMS (Hindi spelling of the name is still an open
question in `docs/07`).

## Behaviour pinned by tests

- `cms/tests/test_seed.py`: block types in this exact order; band blocks share theme `accent`; hero secondary and
  band button 1 are page links to the `InstitutePage`; band button 2 is a WhatsApp link.
- E2E `home-band.spec.ts`: band follows the featured courses; contains the label, name, three numbers, two teacher
  names, "WhatsApp us" with a `wa.me/919468739118` href; "See Shreeji Tutorials" absent while the page is a draft; same in
  `/hi`; no horizontal scroll and buttons ≥ 44 px at 360 px; axe passes.
