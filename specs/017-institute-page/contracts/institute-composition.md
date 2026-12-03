# Contract: `/institute` default composition (Slice 017)

Built by `institute.content.institute_body(texts, teachers, gallery_page)`; texts live in `institute/content.py`
(`INSTITUTE_PAGE["en" | "hi"]`). Every claim below is in docs/07 (SC-006: a test compares the composition's texts to
an allow-list). Hindi is a first draft for the owner's review (the Hindi spelling of the name is an open question).
Order follows docs/05; each block's theme/spacing in brackets. Group titles use the Feature grid's new heading
level `h3` (cards then `h4`), so they sit one level below "Programs" (found in the first visual check).

| # | Block | Content (en) | Content (hi) |
|---|---|---|---|
| 1 | Hero `gradient-mesh` [default/lg] | eyebrow "Our partner institute" · title "Shreeji Tutorials" · subtitle "English, art, animation and game development, taught in person in Dungarpur, Rajasthan. New batches from April 2027." · primary "WhatsApp us" (WhatsApp) · secondary "Call" (call) | "हमारा सहयोगी संस्थान" · "श्रीजी ट्यूटोरियल्स" · "अंग्रेज़ी, कला, एनिमेशन और गेम डेवलपमेंट: डूंगरपुर, राजस्थान में आमने-सामने कक्षाएँ। नए बैच अप्रैल 2027 से।" · "WhatsApp पर संदेश भेजें" · "कॉल करें" |
| 2 | Stats [muted/md] | 25 "years of teaching" · 1000 "+" "students taught" · 100 "%" "results so far" | "वर्षों का अध्यापन" · "विद्यार्थियों को पढ़ाया" · "अब तक का परिणाम" |
| 3 | Instructor spotlight `grid`, `chosen` [default/md] | heading "Our teachers" · Padmja Dixit, Malay Dixit (the 016 Instructor records; titles from them) | "हमारे शिक्षक" |
| 4 | Heading + intro `h2` [default/sm] | title "Programs" · subtitle "Classes start from April 2027. Ask us on WhatsApp for timings and fees." | "कोर्स" · "कक्षाएँ अप्रैल 2027 से। समय और फ़ीस के लिए WhatsApp पर पूछें।" |
| 5 | Feature grid `2` cols, style icon, heading level `h3` [default/sm] | "English" · "School English" — "Padmja Dixit · Class 9 to 12 · English compulsory and English literature" · "College English" — "Padmja Dixit · College students · English compulsory and English literature" · each link "Ask on WhatsApp" (WhatsApp) | "अंग्रेज़ी" · "स्कूल अंग्रेज़ी" — "पद्मजा दीक्षित · कक्षा 9 से 12 · अनिवार्य अंग्रेज़ी और अंग्रेज़ी साहित्य" · "कॉलेज अंग्रेज़ी" — "पद्मजा दीक्षित · कॉलेज के विद्यार्थी · अनिवार्य अंग्रेज़ी और अंग्रेज़ी साहित्य" · "WhatsApp पर पूछें" |
| 6 | Feature grid `3` cols, style icon, heading level `h3` [default/md] | "Art, Animation and Game Development" · "Sketching, painting and colour theory" — "Malay Dixit" · "Basic animation" — "Malay Dixit" · "Game development" — "Malay Dixit · The full pipeline, from idea to a playable game" · links "Ask on WhatsApp" | "कला, एनिमेशन और गेम डेवलपमेंट" · "स्केचिंग, पेंटिंग और रंग सिद्धांत" — "मलय दीक्षित" · "बेसिक एनिमेशन" — "मलय दीक्षित" · "गेम डेवलपमेंट" — "मलय दीक्षित · आइडिया से खेलने लायक गेम तक, पूरी प्रक्रिया" · "WhatsApp पर पूछें" |
| 7 | Testimonials `carousel`, `manual`, no items [muted/md] | heading "What students and parents say" (renders nothing until an Editor chooses testimonials) | "विद्यार्थी और अभिभावक क्या कहते हैं" |
| 8 | Institute gallery (#36), count 6 [default/md] | heading "Gallery" (renders nothing until the gallery page is live with items) | "गैलरी" |
| 9 | CTA banner `simple` [accent/md] | title "New batches from April 2027" · body "Message us to ask about a place in a batch." · button "WhatsApp us" (WhatsApp) | "नए बैच अप्रैल 2027 से" · "बैच में जगह के बारे में पूछने के लिए हमें संदेश भेजें।" · "WhatsApp पर संदेश भेजें" |
| 10 | Accordion / FAQ, `faq_schema` on [default/md] | heading "Questions parents ask" · Q&A below | "अभिभावकों के सवाल" |
| 11 | Contact & map (#28) [muted/lg] | heading "" (→ "Visit us"), hours and directions on | — |

Not in the default (no content yet): results timeline (#11), logo (the hero uses the text title), photos, films,
demo classes and workshops.

## FAQ (en / hi)

1. **Where is Shreeji Tutorials?** BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan. "Get directions" below opens
   it in Maps. / **श्रीजी ट्यूटोरियल्स कहाँ है?** बीएम70, ब्रह्मस्थली, न्यू कॉलोनी, डूंगरपुर, राजस्थान। नीचे "रास्ता
   देखें" से मैप में खोलें।
2. **What do you teach?** English compulsory and English literature for Class 9 to 12 and college, with Padmja Dixit;
   sketching, painting, colour theory, basic animation and game development, with Malay Dixit. / **आप क्या पढ़ाते
   हैं?** पद्मजा दीक्षित के साथ कक्षा 9 से 12 और कॉलेज के लिए अनिवार्य अंग्रेज़ी और अंग्रेज़ी साहित्य; मलय दीक्षित के
   साथ स्केचिंग, पेंटिंग, रंग सिद्धांत, बेसिक एनिमेशन और गेम डेवलपमेंट।
3. **When do new batches start?** From April 2027. / **नए बैच कब शुरू होंगे?** अप्रैल 2027 से।
4. **How do I ask about timings and fees?** Message us on WhatsApp or call +91 94687 39118. / **समय और फ़ीस के बारे में
   कैसे पूछें?** WhatsApp पर संदेश भेजें या +91 94687 39118 पर कॉल करें।
5. **Are the classes online?** No, classes are in person in Dungarpur. The free online courses are on this website.
   / **क्या कक्षाएँ ऑनलाइन हैं?** नहीं, कक्षाएँ डूंगरपुर में आमने-सामने होती हैं। मुफ़्त ऑनलाइन कोर्स इसी वेबसाइट पर हैं।

The phone number in FAQ 4 is text: if the record's phone changes, the Editor updates the FAQ (noted in the
quickstart's owner checklist).

## SEO

`seo_title` "Shreeji Tutorials, Dungarpur: English, art and game development classes" / "श्रीजी ट्यूटोरियल्स, डूंगरपुर:
अंग्रेज़ी, कला और गेम डेवलपमेंट की कक्षाएँ"; `search_description` "Our partner institute in Dungarpur, Rajasthan: English
for Class 9 to 12 and college, and art, animation and game development. New batches from April 2027." / Hindi
equivalent. Preview card from the API (slice 008, standard page card).

## Gallery page (`/institute/gallery`, draft)

Title "Gallery" / "गैलरी", intro "", empty collections.
