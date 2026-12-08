# Web contract: No lost content (Slice 018d)

## Routes (unchanged URLs)

| Route | Change |
|---|---|
| `/[[...slug]]`, `/courses/[course]`, `/courses/[course]/[lesson]`, `/masterclass/[course]`, `/answers/[question]` | render one-language items in both locales; `FallbackNotice language={payload.language}`; `lang` on the content when `fallback`; `pageMetadata` canonical = the shown version's address, hreflang only for existing languages |
| `/courses`, `/answers`, subject, path, home blocks, search dialog/page, My Learning | cards and rows show the language badge when `fallback` (`language` from the API, never assumed English) |
| `/cms-preview` | renders `PreviewPayload` by `kind` with the type's view component and `preview`; 404 → expired message, any other failure → unavailable message |

## View components (research R10)

Server components, one per page type, used by the public route **and** `/cms-preview`:
`components/courses/views/{CatalogView,CourseView,LessonView,MasterclassView}.tsx`,
`components/qa/views/{AnswersView,QuestionView}.tsx`, `components/blog/views/ArticleView.tsx`, and the existing
`CmsPageView`. Prop `preview?: boolean` removes engagement, progress, bookmark, share and edit islands and keeps the
video as its poster facade.

## Strings (en / hi)

| Key | en | hi |
|---|---|---|
| `cms.onlyIn.en` | This page is available only in English. | यह पेज केवल अंग्रेज़ी में उपलब्ध है। |
| `cms.onlyIn.hi` | This page is available only in Hindi. | यह पेज केवल हिंदी में उपलब्ध है। |
| `cms.languageBadge.en` / `.hi` | English / हिंदी | English / हिंदी |
| `cms.preview.unavailableTitle` | This preview couldn't be shown | यह प्रीव्यू नहीं दिखाया जा सका |
| `cms.preview.unavailableBody` | Save the draft and open the preview again. If it still fails, tell the site admin. | ड्राफ़्ट सेव करें और प्रीव्यू फिर से खोलें। फिर भी न दिखे तो साइट एडमिन को बताएं। |

`cms.fallbackNotice` is removed (replaced by `cms.onlyIn.*`) and `blog.badge` is removed (replaced by
`cms.languageBadge.*`, used by the article card and header too); `blog.onlyIn` stays for its article wording. `just i18n-check`
holds both files in step. Labels reach client components only through the namespaces in `LocaleDocument.tsx` (no new
client namespace: notice and badge are server markup).
