# Admin contract: Editor comfort (Slice 018b)

## Block picker
- Every child of every body stream (page, article, lesson, course about, Section columns, Columns, Tabs panels, FAQ
  answers where a stream is offered) shows, on hover and focus in Wagtail's block picker:
  - its description: `BLOCK_HELP[type]` (`cms/blocks/help.py`), one sentence, plain words, ≤ 120 characters;
  - its preview: `cms/block_preview.html` showing `static/cms/block-previews/{type}.jpg` (alt = the description).
- Allow-list of children without help (explained in the test): `saved_block` (the placement; the saved block's own name
  says what it is).
- The page editor's side Preview panel is unchanged.

## Page types
- "Add child page" shows each type's `page_description` (one sentence, ≤ 120 characters).

## Slugs
- Page forms (BasePage types, course, chapter, lesson, article, Question) and snippet forms (Author, BlogCategory, Tag,
  Subject, LearningPath) fill an empty or admin-proposed Unicode slug from the title/name, transliterated (R9).
- Snippet forms sync the slug from the name while creating (`TitleFieldPanel`), as page titles do.
- Messages: a typed non-ASCII slug gets the same message in page and snippet forms (snippet forms replace Django's
  "Enter a valid slug" with it): "Use English letters, digits and hyphens only (transliterate
  Hindi titles)."

## Snippet copies
- Creating an item of the seven kinds in one language shows it in the other language's listing at once (same text).
- `manage.py ensure_translations` prints `created N copies (author A, category C, …), skipped S` and exits 0; `setup_site`
  runs the same and prints its line.

## Command for pictures
- `just block-shots` (host, needs Docker and Playwright browsers): starts the CI-like stack, retakes every picture into
  `apps/api/cms/static/cms/block-previews/`, prints the count and any gallery type without a picture. `just
  ui-shots-down` stops the stack.
