// Slice 003 US6: a renamed lesson keeps its old URL working, in English and Hindi
// (needs the compose.ci.yml stack: the lesson is renamed through `manage.py shell`).
import { expect, test } from "@playwright/test";
import { manage } from "./helpers/account";

test.skip(({ browserName }) => browserName === "webkit", "content-changing flows run once (desktop Chromium)");
test.describe.configure({ mode: "serial" });

const COURSE = "/courses/python-for-beginners";

function renameLesson(from: string, to: string) {
  manage(
    "shell",
    "-c",
    [
      "from courses.models import LessonPage",
      `page = LessonPage.objects.get(slug="${from}", locale__language_code="en")`,
      `page.slug = "${to}"`,
      "page.save_revision().publish()",
    ].join("\n"),
  );
}

test.afterAll(({ browserName }) => {
  if (browserName !== "webkit") renameLesson("loops-renamed", "loops"); // the test runs on Chromium only
});

test("old lesson URL redirects permanently to the new one, in both languages", async ({ page }) => {
  renameLesson("loops", "loops-renamed");
  for (const prefix of ["", "/hi"]) {
    const response = await page.request.get(`${prefix}${COURSE}/loops`, { maxRedirects: 0 });
    expect(response.status(), `${prefix || "/"}: permanent redirect`).toBe(308);
    expect(response.headers()["location"]).toMatch(new RegExp(`${prefix}${COURSE}/loops-renamed$`));
  }
  await page.goto(`${COURSE}/loops`);
  await expect(page).toHaveURL(new RegExp(`${COURSE}/loops-renamed$`));
  await expect(page.getByRole("heading", { level: 1, name: "Repeating with loops" })).toBeVisible();
});
