// Slice 003 acceptance (SC-001, SC-006): a 3-chapter text course, written in the content admin and
// published by an Admin, is browsable, filterable and readable in English and Hindi; unpublishing
// removes it within 10 s. The chapters, lessons and Hindi translation are prepared as drafts through
// `manage.py shell` (the Wagtail chooser modals make full UI authoring brittle); the Admin publishes
// the course in /cms-admin/. Needs the compose.ci.yml stack (worker + revalidation webhook).
import { type Browser, expect, test } from "./helpers/test";
import { manage } from "./helpers/account";
import { staffWithTwoFactor } from "./helpers/staff";

test.skip(({ browserName }) => browserName === "webkit", "admin flows run once (desktop Chromium)");
test.describe.configure({ mode: "serial" });

const SLUG = "e2e-fractions";
const DEADLINE_MS = 10_000;
const LESSONS = ["what-is-a-fraction", "parts-of-a-whole", "equal-fractions", "simplifying", "adding", "subtracting"];

// Wagtail deletes one page at a time (it unpublishes each subtree first): English, then Hindi
const DROP = `def drop():
    for pk in list(CoursePage.objects.filter(slug="${SLUG}").order_by("locale_id").values_list("pk", flat=True)):
        page = CoursePage.objects.filter(pk=pk).first()
        if page:
            page.delete()
`;

function shell(code: string): string {
  return manage("shell", "-c", code);
}

/** Draft course (en) with 3 chapters × 2 published article lessons, plus its Hindi translation. */
function prepareDraftCourse() {
  shell(`
import io
from django.core.files.images import ImageFile
from PIL import Image as PILImage
from wagtail.images.models import Image
from cms.site_setup import ensure_translation
from courses.models import ChapterPage, CoursePage, LessonPage, Subject
from courses.public import courses_index
${DROP}drop()
buffer = io.BytesIO(); PILImage.new("RGB", (1600, 900), (120, 40, 90)).save(buffer, "PNG")
cover = Image.objects.create(title="e2e fractions", file=ImageFile(buffer, name="e2e.png"))
rich = lambda h: [{"type": "rich_text", "value": {"body": h, "options": {"theme": "default", "spacing": "md", "width": "default", "anchor_id": "", "visible_on": "all"}}}]
course = CoursePage(live=False, title="Fractions made easy", slug="${SLUG}", format="text", level="intermediate",
    content_language="bilingual", subject=Subject.objects.get(slug="mathematics", locale__language_code="en"),
    cover=cover, cover_alt="Fractions cover", short_description="Understand and use fractions.",
    outcomes=[{"type": "outcome", "value": v} for v in ["Read fractions", "Compare fractions", "Simplify", "Add and subtract"]])
courses_index().add_child(instance=course)
course.save_revision()
lessons = ${JSON.stringify(LESSONS)}
for c in range(3):
    chapter = ChapterPage(title=f"Part {c + 1}", slug=f"part-{c + 1}")
    course.add_child(instance=chapter); chapter.save_revision().publish()
    for n in range(2):
        slug = lessons[c * 2 + n]
        lesson = LessonPage(title=slug.replace("-", " ").capitalize(), slug=slug, body=rich(f"<h2>Idea</h2><p>Lesson {slug}.</p>"))
        chapter.add_child(instance=lesson); lesson.save_revision().publish()
hi = ensure_translation(course, "hi", title="भिन्न आसान तरीक़े से", short_description="भिन्न समझें और इस्तेमाल करें।")
for chapter in ChapterPage.objects.child_of(course):
    ensure_translation(chapter, "hi", title=f"भाग {chapter.slug[-1]}")
    for lesson in LessonPage.objects.child_of(chapter):
        ensure_translation(lesson, "hi", title=f"पाठ {lesson.slug}", body=rich("<h2>विचार</h2><p>हिंदी पाठ।</p>"))
# a fresh copy: ensure_translation publishes via a revision, so hi still reads live=False and
# unpublish() would do nothing (the Hindi course stayed public: hidden only by the old English-only rule)
CoursePage.objects.get(pk=hi.pk).unpublish()
print(course.pk)
`);
}

function courseId(): number {
  const out = shell(
    `from courses.models import CoursePage\nprint(CoursePage.objects.get(slug="${SLUG}", locale__language_code="en").pk)`,
  );
  return Number(out.trim().split("\n").pop());
}

async function eventually(browser: Browser, path: string, check: (html: string, status: number) => boolean) {
  const page = await (await browser.newContext()).newPage();
  const started = Date.now();
  for (;;) {
    const response = await page.goto(path);
    if (check((await response?.text()) ?? "", response?.status() ?? 0)) return Date.now() - started;
    if (Date.now() - started > DEADLINE_MS) throw new Error(`${path}: not as expected after ${DEADLINE_MS} ms`);
    await page.waitForTimeout(500);
  }
}

test.afterAll(({ browserName }) => {
  if (browserName === "webkit") return; // the test itself runs only on desktop Chromium
  shell(`from courses.models import CoursePage
${DROP}drop()`);
});

test("an Admin publishes a 3-chapter text course; it is browsable, filterable and readable in en and hi", async ({
  page,
  browser,
}) => {
  test.setTimeout(180_000); // several `manage.py shell` round trips plus the admin sign-in
  prepareDraftCourse();
  expect((await page.request.get(`/courses/${SLUG}`)).status()).toBe(404); // a draft is not public

  await staffWithTwoFactor(page, "Admin", `/cms-admin/pages/${courseId()}/edit/`);
  await page.locator('button[name="action-publish"]').evaluate((button: HTMLButtonElement) => button.click());
  await expect(page.locator(".messages, [role='status']").first()).toContainText(/published/i);
  // the Hindi translation is published from the admin too
  shell(
    `from courses.models import CoursePage\nCoursePage.objects.get(slug="${SLUG}", locale__language_code="hi").save_revision().publish()`,
  );

  // browsable and filterable within 10 s
  await eventually(browser, `/courses?subject=mathematics&format=text&level=intermediate`, (html) =>
    html.includes("Fractions made easy"),
  );
  await eventually(browser, `/hi/courses?format=text`, (html) => html.includes("भिन्न आसान तरीक़े से"));

  // readable, lesson by lesson, in both languages
  for (const prefix of ["", "/hi"]) {
    // the draft check above cached a 404: the first request after publishing can still get it, and refreshes it
    await eventually(browser, `${prefix}/courses/${SLUG}`, (_html, status) => status === 200);
    await page.goto(`${prefix}/courses/${SLUG}`);
    await expect(page.locator("section[aria-labelledby='curriculum'] details")).toHaveCount(3);
    await page.locator(`a[href$="/courses/${SLUG}/${LESSONS[0]}"]`).first().click();
    for (const [index, slug] of LESSONS.entries()) {
      await expect(page).toHaveURL(new RegExp(`${prefix}/courses/${SLUG}/${slug}$`));
      if (prefix) await expect(page.getByRole("heading", { level: 1 })).toHaveText(/पाठ/);
      if (index < LESSONS.length - 1) await page.locator('a[rel="next"]').click();
    }
  }

  // unpublishing English keeps the course public in Hindi (slice 018d: no content is lost to language)
  shell(
    `from courses.models import CoursePage\nCoursePage.objects.get(slug="${SLUG}", locale__language_code="en").unpublish()`,
  );
  await eventually(browser, `/courses/${SLUG}`, (html, status) => status === 200 && html.includes("भिन्न आसान तरीक़े से"));

  // unpublishing both versions removes it everywhere within 10 s
  shell(
    `from courses.models import CoursePage\nCoursePage.objects.get(slug="${SLUG}", locale__language_code="hi").unpublish()`,
  );
  await eventually(browser, `/courses/${SLUG}`, (_html, status) => status === 404);
  await eventually(browser, `/courses?subject=mathematics`, (html) => !html.includes("Fractions made easy"));
});
