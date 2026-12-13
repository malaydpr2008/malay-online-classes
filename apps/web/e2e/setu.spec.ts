// Slices 024 to 026 · Shreeji Tutorials (formerly Vidya Setu): an institute applies, the owner approves it, its head signs in with a code from
// Telegram and brings people in with a link; a parent registers a child and sees the batch. The only spec that turns "Who may open an institute", so it is one test.
import { readFileSync } from "node:fs";
import { inflateSync } from "node:zlib";
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { PNG_1PX, ready, signUpAndVerify } from "./helpers/account";
import { slow } from "./helpers/gate";
import { staffWithTwoFactor } from "./helpers/staff";
import { newChat, say, sentTo } from "./helpers/telegram";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");
test.use({ actionTimeout: slow(30_000) }); // one long test: say early where it stops

const t = en.setu;

async function accessible(page: Page, where: string) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations, where).toEqual([]);
  await fitsPhone(page, where);
}

/** 026a: on a 360 px phone nothing scrolls sideways (tables scroll inside their own box). */
async function fitsPhone(page: Page, where: string) {
  const size = page.viewportSize();
  await page.setViewportSize({ width: 360, height: 780 });
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(wide, `${where} at 360 px`).toBeLessThanOrEqual(0);
  if (size) await page.setViewportSize(size);
}

/** The owner's way to the page: the menu, never an address. */
async function openShreejiTutorials(page: Page) {
  await page.goto("/cms-admin/");
  await page
    .getByRole("link", { name: /^Shreeji Tutorials/ })
    .first()
    .click();
  await expect(page.getByTestId("setu-who")).toBeVisible();
}

async function whoMayOpen(page: Page, who: "Only our own staff" | "Every member of the website") {
  await openShreejiTutorials(page);
  await page.getByTestId("setu-who").getByLabel(who).check();
  await page.getByTestId("setu-who").getByRole("button", { name: "Save" }).click();
  await expect(page.getByTestId("setu-who").getByLabel(who)).toBeChecked();
}

/** The newest code the bot sent to this chat. */
const codeIn = (chat: number) =>
  sentTo(chat)
    .map((text) => /^(\d{6}) is your code/.exec(text)?.[1])
    .filter(Boolean)
    .at(-1);

/** Where a tap on the joining slip leads: the address stands in one of the packed parts of the PDF. */
function slipAddress(file: string): string {
  const pdf = readFileSync(file);
  const parts = [pdf.toString("latin1")];
  for (let at = pdf.indexOf("stream\n"); at >= 0; at = pdf.indexOf("stream\n", at + 7)) {
    try {
      parts.push(inflateSync(pdf.subarray(at + 7)).toString("latin1"));
    } catch {
      // "endstream", or a part that isn't packed
    }
  }
  const found = /\/institute\/join\/[0-9A-Z]{4}-[0-9A-Z]{4}/.exec(parts.join("\n"));
  expect(found, "the address on the slip").toBeTruthy();
  return found![0];
}

test("what Shreeji Tutorials is for institutes, in both languages", async ({ page }) => {
  for (const [path, words] of [
    ["/institute/for-institutes", en.setuAbout],
    ["/hi/institute/for-institutes", hi.setuAbout],
  ] as const) {
    await ready(page, path);
    await expect(page.getByRole("heading", { level: 1, name: words.title })).toBeVisible();
    await accessible(page, path);
  }
});

test("a signed-out person is asked to sign in and keeps the invitation", async ({ page }) => {
  await ready(page, "/institute/invite/not-a-real-link");
  await expect(page).toHaveURL(/\/auth\/login\?next=%2Finstitute%2Finvite%2Fnot-a-real-link/);
});

test("an institute from the application to its first colleague", async ({ page: owner, browser }) => {
  test.setTimeout(slow(720_000));
  const institute = `Setu Classes ${Date.now() % 1_000_000}`;
  const chat = newChat();

  await staffWithTwoFactor(owner, "Super Admin");
  await whoMayOpen(owner, "Every member of the website");
  const headContext = await browser.newContext();
  const colleagueContext = await browser.newContext();
  const parentContext = await browser.newContext();
  const motherContext = await browser.newContext();
  const visitorContext = await browser.newContext();
  try {
    // ── the application, Telegram first ──
    const head = await headContext.newPage();
    await signUpAndVerify(head, "setu-head", "Asha Head");
    await ready(head, "/me");
    await head.getByRole("link", { name: en.me.setu.cardOpen }).click();
    await head.getByRole("link", { name: t.home.apply }).click();
    await expect(head.getByText(t.apply.telegramBody)).toBeVisible();
    await head.getByRole("checkbox", { name: en.me.telegram.consent }).check();
    const bot = new URL((await head.locator("[data-telegram-open]").getAttribute("href"))!);
    await say(head, chat, `/start ${bot.searchParams.get("start")}`);
    await head.getByRole("button", { name: t.apply.continue }).click();

    const form = head.getByRole("form", { name: t.apply.title });
    await form.getByRole("button", { name: t.apply.send }).click();
    await expect(form.getByRole("alert")).toContainText(t.errors.required);
    await accessible(head, "the application with errors");
    await form.getByLabel(t.fields.name).fill(institute);
    await form.getByLabel(t.fields.city).fill("Pratapgarh");
    await form.getByLabel(t.fields.address).fill("12 Station Road");
    await form.getByLabel(t.fields.phone).fill("98765 43210");
    await form.getByLabel(t.fields.teaches).fill("Maths and science, classes 9 to 12");
    await form.getByLabel(t.fields.paper).setInputFiles({ name: "sign.png", mimeType: "image/png", buffer: PNG_1PX });
    await form.getByRole("button", { name: t.apply.send }).click();
    await expect(head.getByRole("heading", { name: t.apply.sentTitle })).toBeVisible();
    await head.getByRole("link", { name: t.apply.back }).click();
    await expect(head.getByTestId("setu-places")).toContainText(t.status.waiting);

    // ── the owner reads it and approves ──
    await openShreejiTutorials(owner);
    await owner
      .getByTestId("setu-waiting")
      .getByRole("row", { name: institute })
      .getByRole("link", { name: /^Look at it/ })
      .click();
    await expect(owner.getByTestId("setu-applicant")).toContainText("Asha Head");
    const paper = await owner.request.get(
      (await owner.getByRole("link", { name: /See the paper/ }).getAttribute("href"))!,
    );
    expect(paper.headers()["content-type"]).toContain("image/jpeg");
    await owner.locator("summary", { hasText: "Approve" }).click();
    await owner.getByRole("button", { name: `Yes, approve ${institute}` }).click();
    await expect(owner.getByTestId("setu-state")).toHaveText("Open");
    await expect.poll(() => sentTo(chat).some((text) => text.includes(`${institute} is approved`))).toBe(true);

    // ── the head's code ──
    await head.goto("/institute/work"); // one institute and nothing else: Shreeji Tutorials opens it straight away (026a)
    await expect(head).toHaveURL(/\/institute\/work\/[a-z0-9-]+$/);
    await head.getByRole("button", { name: t.gate.send, exact: true }).click();
    await expect.poll(() => codeIn(chat)).toBeTruthy();
    const code = codeIn(chat)!;
    await head.getByLabel(t.gate.code).fill(code === "000000" ? "111111" : "000000");
    await head.getByRole("button", { name: t.gate.check }).click();
    await expect(head.getByTestId("setu-institute").getByRole("alert")).toContainText(t.gate.wrong);
    await accessible(head, "the code");
    await head.getByLabel(t.gate.code).fill(code);
    await head.getByRole("button", { name: t.gate.check }).click();
    await expect(head.getByRole("heading", { name: t.overview.title, exact: true })).toBeVisible();
    const inside = new URL(head.url()).pathname;

    // ── 026a: from any page, the picture menu → Shreeji Tutorials → straight in → the day's work ──
    await ready(head, "/");
    await head.getByRole("button", { name: en.common.accountMenu }).click();
    await head.locator("#account-menu").getByRole("link", { name: en.common.shreejiTutorials }).click();
    await expect(head).toHaveURL(new RegExp(`${inside}$`));
    await expect(head.getByRole("link", { name: t.overview.work.attendance })).toHaveAttribute(
      "href",
      `${inside}/today`,
    );
    await expect(head.getByRole("link", { name: t.overview.work.receipt })).toBeVisible();
    await head.getByRole("button", { name: t.overview.hide }).click();
    await expect(head.getByRole("heading", { name: t.overview.firstTitle })).toHaveCount(0);
    await accessible(head, "the institute's home");
    await head.getByRole("link", { name: t.title, exact: true }).click(); // back to the list, not straight in again
    await expect(head.getByRole("link", { name: `Open ${institute}` })).toBeVisible();
    await head.getByRole("link", { name: `Open ${institute}` }).click();
    await expect(head.getByRole("heading", { name: t.overview.title, exact: true })).toBeVisible();

    // ── a colleague comes in with a link ──
    const nav = head.getByRole("navigation", { name: t.shell.nav.label });
    await nav.getByRole("link", { name: t.shell.nav.people }).click();
    await head.getByLabel(t.people.inviteName).fill("Ravi");
    await head.getByRole("checkbox", { name: t.roles.front_desk }).check();
    await head.getByRole("button", { name: t.people.inviteMake }).click();
    const link = new URL(await head.getByLabel(t.people.link, { exact: true }).inputValue());
    expect(link.pathname).toMatch(/^\/institute\/invite\/.{20,}/);
    await expect(head.getByTestId("setu-invites")).toContainText("Ravi");
    await accessible(head, "people");

    const colleague = await colleagueContext.newPage();
    await signUpAndVerify(colleague, "setu-desk", "Ravi Desk");
    await ready(colleague, link.pathname);
    await expect(colleague.getByTestId("setu-invitation")).toContainText(institute);
    await accessible(colleague, "the invitation");
    await colleague.getByRole("button", { name: t.invite.accept }).click();
    await expect(colleague.getByTestId("setu-institute")).toContainText(t.roles.front_desk); // no code: not a head
    await expect(colleague.getByRole("link", { name: t.shell.nav.records })).toHaveCount(0);
    await ready(colleague, `${inside}/details`);
    await expect(colleague.getByText("12 Station Road")).toBeVisible();
    await expect(colleague.getByRole("button", { name: t.details.save })).toHaveCount(0);
    await ready(colleague, link.pathname); // the link worked once
    await expect(colleague.getByText(t.invite.gone)).toBeVisible();

    // ── roles, details, records ──
    await ready(head, `${inside}/people`);
    await head.getByRole("button", { name: "Change the roles of Ravi Desk" }).click();
    const ravi = head.getByTestId("setu-people").getByRole("listitem").filter({ hasText: "Ravi Desk" });
    await ravi.getByRole("checkbox", { name: t.roles.teacher }).check();
    await ravi.getByRole("button", { name: t.people.save }).click();
    await expect(ravi).toContainText(`${t.roles.front_desk}, ${t.roles.teacher}`);
    await head.getByRole("button", { name: t.people.leave }).click();
    await head.getByRole("button", { name: t.people.leaveYes }).click();
    await expect(head.getByTestId("setu-institute").getByRole("alert")).toContainText(t.errors.last_head);

    await nav.getByRole("link", { name: t.shell.nav.details }).click();
    await head.getByLabel(t.fields.city).fill("Udaipur");
    await head.getByRole("button", { name: t.details.save }).click();
    await expect(head.getByText(t.saved)).toBeVisible();
    await accessible(head, "details");
    await nav.getByRole("link", { name: t.shell.nav.records }).click();
    await expect(head.getByTestId("setu-records")).toContainText("Ravi Desk joined");
    await accessible(head, "records");
    await ready(head, `/hi${inside}/records`);
    await expect(head.getByRole("heading", { name: hi.setu.records.title })).toBeVisible();
    await accessible(head, "records in Hindi");

    // ── a course with a batch (slice 025) ──
    const desk = colleague.getByTestId("setu-institute");
    const deskNav = colleague.getByRole("navigation", { name: t.shell.nav.label });
    await ready(colleague, inside);
    await deskNav.getByRole("link", { name: t.shell.nav.courses }).click();
    await desk.getByRole("button", { name: t.courses.add }).click();
    await desk.getByLabel(t.courses.name).fill("Class 10");
    await desk.getByLabel(t.courses.subjects).fill("Maths, Science");
    await desk.getByRole("button", { name: t.details.save }).click();
    await desk.getByRole("button", { name: "New batch in Class 10" }).click();
    await desk.getByRole("button", { name: t.details.save }).click();
    await expect(desk.getByText(t.errors.required).first()).toBeVisible();
    await accessible(colleague, "a batch with errors");
    await desk.getByLabel(t.batch.name).fill("10-A");
    await desk.getByLabel(t.batch.starts).fill("07:00");
    await desk.getByLabel(t.batch.ends).fill("09:00");
    await desk.getByLabel(t.batch.room).fill("Room 2");
    await desk.getByRole("button", { name: t.details.save }).click();
    await expect(desk.getByTestId("setu-batch")).toContainText("07:00 – 09:00");
    await accessible(colleague, "courses");

    // ── a parent registers a child with the institute's link ──
    await deskNav.getByRole("link", { name: t.shell.nav.registrations }).click();
    await desk.getByRole("button", { name: t.registrations.share }).click();
    const register = new URL(await desk.getByLabel(t.people.link, { exact: true }).inputValue()).pathname;
    expect(register).toMatch(/^\/institute\/[a-z0-9-]+$/);
    const parent = await parentContext.newPage();
    await ready(parent, register);
    await expect(parent.getByRole("heading", { level: 1, name: institute })).toBeVisible();
    await expect(parent.getByTestId("setu-open")).toContainText("Maths, Science");
    await expect(parent.getByTestId("setu-open")).not.toContainText("10-A"); // visitors never see batches
    await accessible(parent, "the open page");

    // ── 026c: the owner makes it Shreeji Tutorials' own centre; its form opens from the door on /institute ──
    await openShreejiTutorials(owner);
    await owner.getByTestId("setu-institutes").getByRole("link", { name: institute, exact: true }).click();
    await owner
      .getByTestId("setu-centre")
      .getByRole("button", { name: "Make it Shreeji Tutorials' own centre" })
      .click();
    await expect(owner.getByTestId("setu-centre").getByRole("button")).toHaveText("It is not our own centre");
    const doorRegister = parent
      .locator("[data-institute-door]")
      .getByRole("link", { name: en.institute.door.register });
    await expect
      .poll(async () => {
        await ready(parent, "/institute"); // the mark expires the cached page (cms tag)
        return doorRegister.count();
      })
      .toBe(1);
    await doorRegister.click();
    await expect(parent).toHaveURL(/\/institute\/register$/);
    await expect(parent.getByTestId("setu-open")).toContainText("Maths, Science");
    await accessible(parent, "the centre's form");
    await expect.poll(async () => (await parent.request.get(register, { maxRedirects: 0 })).status()).toBe(308); // the centre's own page is /institute itself
    await owner.getByTestId("setu-centre").getByRole("button", { name: "It is not our own centre" }).click();
    await expect.poll(async () => (await parent.request.get(register, { maxRedirects: 0 })).status()).toBe(200);
    await ready(parent, register);
    await expect(parent.getByRole("link", { name: t.register.signInButton })).toHaveAttribute(
      "href",
      `/auth/login?next=${encodeURIComponent(register)}`,
    );
    await signUpAndVerify(parent, "setu-parent", "Suresh Shah");
    await ready(parent, register);
    const filled = parent.getByTestId("setu-register");
    await filled.getByRole("button", { name: t.register.send }).click();
    await filled.getByLabel(t.register.child).check();
    await filled.getByLabel("Date of birth").fill("2013-05-04");
    await filled.getByRole("button", { name: t.register.send }).click();
    await expect(filled.getByRole("alert")).toContainText(t.errors.agreement);
    await accessible(parent, "the form with errors");
    await filled.getByLabel("Full name").fill("Meena Shah");
    await filled.getByLabel("Phone number we can call").fill("98765 43210");
    await filled.getByLabel("Parent or guardian: name").fill("Suresh Shah");
    await filled.getByLabel(/^I am a parent or guardian/).check();
    await filled.getByRole("button", { name: t.register.send }).click();
    await expect(parent.getByTestId("setu-registered")).toContainText(institute);
    await expect.poll(() => sentTo(chat).some((text) => text.startsWith("A new registration came to"))).toBe(true);
    expect(sentTo(chat).join(" ")).not.toContain("Meena");
    await parent.getByRole("link", { name: t.register.see }).click();
    await expect(parent.getByTestId("setu-my-registrations")).toContainText(t.registrationStatus.new);
    await accessible(parent, "what was sent");
    await parent.getByRole("link", { name: "Correct the registration of Meena Shah" }).click();
    await parent.getByTestId("setu-register").getByLabel("City or village").fill("Dungarpur");
    await parent.getByRole("button", { name: t.details.save }).click();
    await expect(parent.getByTestId("setu-my-registrations")).toBeVisible();

    // ── the front desk accepts ──
    await ready(colleague, inside);
    await expect(desk.getByRole("link", { name: `${t.overview.work.registrations} 1 new` })).toBeVisible(); // 026a
    await deskNav.getByRole("link", { name: t.shell.nav.registrations }).click();
    await accessible(colleague, "registrations");
    await desk.getByRole("link", { name: "Look at Meena Shah" }).click();
    await expect(desk.getByTestId("setu-answers")).toContainText("Dungarpur");
    await desk.getByRole("button", { name: t.registrations.accept, exact: true }).click();
    await desk.getByLabel(t.seat.batch, { exact: true }).selectOption({ index: 1 });
    await accessible(colleague, "a registration");
    await desk.getByRole("button", { name: t.registrations.acceptYes }).click();
    await expect(desk.getByTestId("setu-student")).toContainText(/\d{4}-0001/);
    await expect(desk.getByTestId("setu-accounts")).toContainText("Suresh Shah");

    // ── photo, paper, the forms to print and the slip for the mother ──
    const sign = { name: "meena.png", mimeType: "image/png", buffer: PNG_1PX };
    const addPhoto = desk.getByRole("form", { name: t.papers.addPhoto });
    await addPhoto.getByRole("button", { name: t.details.save }).click();
    await expect(addPhoto).toContainText(t.errors.required);
    await addPhoto.getByLabel(t.papers.photo).setInputFiles(sign);
    await addPhoto.getByRole("button", { name: t.details.save }).click();
    await expect(desk.getByRole("img", { name: "Photo of Meena Shah" })).toBeVisible();
    const addPaper = desk.getByRole("form", { name: t.papers.addPaper });
    await addPaper.getByLabel(t.papers.name).fill("Mark sheet");
    await addPaper.getByLabel(t.papers.file).setInputFiles(sign);
    await addPaper.getByRole("button", { name: t.details.save }).click();
    await expect(desk.getByTestId("setu-papers")).toContainText("Mark sheet");
    const printed = await colleague.request.get(
      (await desk.getByRole("link", { name: t.papers.form }).getAttribute("href"))!,
    );
    expect([printed.status(), printed.headers()["content-type"]]).toEqual([200, "application/pdf"]);
    const saved = colleague.waitForEvent("download");
    await desk.getByRole("button", { name: t.papers.slip }).click();
    const slip = slipAddress(await (await saved).path());
    await expect(desk.getByText(t.papers.slipMade)).toBeVisible();
    await accessible(colleague, "a student");

    const mother = await motherContext.newPage();
    await signUpAndVerify(mother, "setu-mother", "Rekha Shah");
    await ready(mother, "/institute/work");
    await mother.getByRole("link", { name: t.home.slip }).click();
    await mother.getByLabel(t.join.code).fill("ABCD 2345");
    await mother.getByRole("button", { name: t.join.next }).click();
    await expect(mother.getByText(t.errors.slip_gone)).toBeVisible();
    await accessible(mother, "a wrong code");
    await ready(mother, slip);
    await expect(mother.getByTestId("setu-slip")).toContainText(`Meena at ${institute}`);
    await accessible(mother, "the slip");
    await mother.getByLabel("Parent or guardian of Meena").check();
    await mother.getByRole("button", { name: t.join.connect, exact: true }).click();
    await expect(mother.getByTestId("setu-my-students")).toContainText("07:00 – 09:00");
    await ready(mother, `/hi${slip}`); // it works once
    await expect(mother.getByText(hi.setu.errors.slip_gone)).toBeVisible();

    await deskNav.getByRole("link", { name: t.shell.nav.students }).click();
    await desk.getByLabel(t.students.find).fill("meena");
    await desk.getByRole("button", { name: t.students.go, exact: true }).click();
    await expect(desk.getByTestId("setu-students").getByRole("link", { name: "Meena Shah" })).toBeVisible();
    await accessible(colleague, "students");
    await expect(desk.getByRole("link", { name: t.students.download })).toHaveCount(0); // for a head only
    await deskNav.getByRole("link", { name: t.shell.nav.registrations }).click();
    const empty = await colleague.request.get(
      (await desk.getByRole("link", { name: t.registrations.print.hi }).getAttribute("href"))!,
    );
    expect(empty.headers()["content-type"]).toBe("application/pdf");
    await ready(head, `${inside}/students`);
    await expect(head.getByRole("link", { name: t.students.download })).toBeVisible();
    const list = head.waitForEvent("download");
    await head.getByRole("link", { name: t.students.download }).click();
    expect(readFileSync(await (await list).path(), "utf8")).toContain("Meena Shah");
    await ready(head, `${inside}/form`);
    await expect(head.getByRole("heading", { name: t.formSettings.questions })).toBeVisible();
    await accessible(head, "the form's settings");

    // ── papers: the head sets them up, the front desk makes a receipt, anybody checks it (slice 026) ──
    const docs = t.documents;
    await deskNav.getByRole("link", { name: t.shell.nav.documents }).click();
    await expect(desk.getByText(docs.askHead)).toBeVisible();
    await ready(head, `${inside}/documents`);
    await expect(head.getByText(docs.firstSettings)).toBeVisible();
    await head.getByRole("link", { name: docs.settings }).first().click();
    await head.getByLabel(docs.signerName).fill("Asha Head");
    await head.getByLabel(docs.signerTitle).fill("Head");
    await head.getByRole("checkbox", { name: docs.kinds.receipt }).check();
    await head.getByRole("checkbox", { name: docs.kinds.admission }).check();
    await head.getByRole("checkbox", { name: docs.kinds.card }).check();
    await head.getByRole("button", { name: docs.saveSettings }).click();
    await expect(head.getByText(docs.settingsSaved)).toBeVisible();
    await accessible(head, "the papers' settings");

    await ready(colleague, `${inside}/documents`);
    await desk.getByRole("link", { name: docs.newReceipt }).click();
    const started = Date.now(); // SC-001: at the desk in under a minute
    await desk.getByLabel(docs.findStudent).fill("meena");
    await desk.getByRole("button", { name: /^Meena Shah/ }).click();
    await expect(desk.getByLabel(docs.receivedFrom)).not.toHaveValue("");
    await desk.getByLabel(docs.purpose, { exact: true }).fill("Fee for April");
    await desk.getByLabel(docs.rupees).fill("1500");
    await desk.getByRole("button", { name: docs.make }).click();
    await expect(desk.getByText(docs.madeNow)).toBeVisible();
    expect(Date.now() - started).toBeLessThan(60_000);
    const madeOne = desk.getByTestId("setu-document");
    await expect(madeOne).toContainText("Rupees One Thousand Five Hundred only");
    await accessible(colleague, "a receipt");
    const receipt = await colleague.request.get(
      (await desk.getByRole("link", { name: docs.downloadPdf }).getAttribute("href"))!,
    );
    expect(receipt.headers()["content-type"]).toBe("application/pdf");
    const checkCode = (await madeOne.getByText(/^[2-9A-Z]{5}-[2-9A-Z]{5}$/).textContent())!;
    await expect(desk.getByRole("button", { name: docs.cancel })).toHaveCount(0); // only a head cancels

    const checker = await visitorContext.newPage();
    await ready(checker, `/check/${checkCode}`);
    await expect(checker.getByTestId("check-result")).toContainText(en.check.valid);
    await expect(checker.getByTestId("check-result")).not.toContainText("Meena");
    await accessible(checker, "the check");

    await ready(head, `${inside}/documents`);
    await head.getByTestId("setu-documents").getByRole("link").first().click();
    await head.getByRole("button", { name: docs.cancel }).click();
    await head.getByLabel(docs.cancelReason).fill("Wrong amount");
    await head.getByRole("button", { name: docs.cancelYes }).click();
    await expect(head.getByText(docs.cancelledNow)).toBeVisible();
    await ready(checker, `/hi/check/${checkCode}`);
    await expect(checker.getByTestId("check-result")).toContainText("रद्द");
    await accessible(checker, "the check in Hindi");
    await checker.close();

    // ── attendance (slice 026): everybody present, one tap for the absent one, one Save ──
    const att = t.attendance;
    await ready(colleague, inside);
    await deskNav.getByRole("link", { name: t.shell.nav.today }).click();
    await expect(colleague.getByRole("heading", { name: att.today })).toBeVisible();
    await accessible(colleague, "today");
    await deskNav.getByRole("link", { name: t.shell.nav.courses }).click();
    const marking = Date.now();
    await desk.getByRole("link", { name: "Attendance of 10-A" }).click();
    const meena = desk.getByTestId("setu-marks").getByRole("button", { name: /Meena Shah/ });
    await expect(meena).toHaveAttribute("aria-pressed", "false");
    await meena.click();
    await expect(meena).toHaveAttribute("aria-pressed", "true");
    await expect(desk.getByRole("status").filter({ hasText: "1 absent of 1" })).toBeVisible();
    await accessible(colleague, "attendance");
    await desk.getByRole("button", { name: att.save }).click();
    await expect(desk.getByText("Attendance saved: 1 absent.")).toBeVisible();
    expect(Date.now() - marking).toBeLessThan(30_000);
    await expect(desk.getByText(/Last saved by/)).toBeVisible();
    const sheet = await colleague.request.get(
      (await desk.getByRole("link", { name: att.sheetPdf }).getAttribute("href"))!,
    );
    expect([sheet.status(), sheet.headers()["content-type"]]).toEqual([200, "application/pdf"]);

    // ── a letter for the student and a sheet of identity cards for the batch (slice 026 delivery C) ──
    await deskNav.getByRole("link", { name: t.shell.nav.students }).click();
    await desk.getByTestId("setu-students").getByRole("link", { name: "Meena Shah" }).click();
    await desk.getByRole("button", { name: docs.paper.admission, exact: true }).click();
    await accessible(colleague, "a letter to make");
    await desk.getByRole("button", { name: docs.paperNow.admission }).click();
    await expect(desk.getByTestId("setu-document")).toContainText(/AL\/\d{4}-\d{2}\/0001/);
    const letter = await colleague.request.get(
      (await desk.getByRole("link", { name: docs.downloadPdf }).getAttribute("href"))!,
    );
    expect(letter.headers()["content-type"]).toBe("application/pdf");
    await deskNav.getByRole("link", { name: t.shell.nav.courses }).click();
    await desk.getByRole("button", { name: "Identity cards for 10-A" }).click();
    await accessible(colleague, "identity cards");
    const cards = colleague.waitForEvent("download");
    await desk.getByRole("button", { name: t.batch.cardsMake }).click();
    expect(
      readFileSync(await (await cards).path())
        .subarray(0, 4)
        .toString(),
    ).toBe("%PDF");
    await expect(desk.getByText(t.batch.cardsMade)).toBeVisible();

    // ── and the parent sees the batch, in Hindi too ──
    await ready(parent, "/me");
    await parent.getByRole("link", { name: en.me.setu.cardOpen }).click();
    const child = parent.getByTestId("setu-my-students");
    await expect(child).toContainText("Meena Shah");
    await expect(child).toContainText("07:00 – 09:00");
    await expect(child).toContainText("Room 2");
    await expect(child).toContainText(/present 0 of 1 class days/);
    await expect(child).toContainText("Absent on");
    await accessible(parent, "the child's page");
    await ready(parent, "/hi/institute/work");
    await expect(parent.getByRole("heading", { name: hi.setu.mine.students })).toBeVisible();
    await accessible(parent, "the child's page in Hindi");

    // ── the public page: written, checked by the owner, then for everybody ──
    await ready(head, inside);
    await nav.getByRole("link", { name: t.shell.nav.page, exact: true }).click();
    const editor = head.getByTestId("setu-institute");
    await editor.getByRole("button", { name: t.page.send }).click();
    await expect(editor).toContainText(t.errors.required);
    await editor.getByLabel(t.page.about).fill("We teach maths and science since 1998.");
    await editor.getByLabel(t.page.addLogo).setInputFiles(sign);
    await expect(editor.getByRole("img", { name: t.page.logo })).toBeVisible();
    await editor.getByLabel(t.page.addPicture).setInputFiles(sign);
    await editor.getByLabel("What does picture 1 show?").fill("Our classroom");
    await editor.getByRole("button", { name: t.page.addTeacher }).click();
    await editor.getByLabel("Teacher 1: name").fill("Ravi Verma");
    await editor.getByRole("button", { name: t.page.save, exact: true }).click();
    await expect(editor.getByText(t.page.agreedMissing).first()).toBeVisible();
    await accessible(head, "the page's editor with errors");
    await editor.getByRole("checkbox", { name: t.page.agreed }).check();
    await editor.getByRole("button", { name: t.page.send }).click();
    await expect(editor.getByTestId("setu-page-state")).toContainText(t.page.states.waiting);
    await editor.getByRole("button", { name: t.page.previewShow }).click();
    await expect(editor.getByTestId("setu-page-preview")).toContainText("Our classroom");
    await accessible(head, "the page's preview");

    const visitor = await visitorContext.newPage();
    await ready(visitor, register);
    await expect(visitor.getByTestId("setu-open")).not.toContainText("since 1998");
    await openShreejiTutorials(owner);
    await owner
      .getByTestId("setu-pages")
      .getByRole("row", { name: institute })
      .getByRole("link", { name: /^Check the page/ })
      .click();
    await expect(owner.getByTestId("setu-page")).toContainText("We teach maths and science since 1998.");
    await owner.getByRole("button", { name: "Publish this page" }).click();
    await expect(owner.getByRole("link", { name: "See the page that is public now" })).toBeVisible();
    await ready(visitor, register);
    const face = visitor.getByTestId("setu-open");
    for (const words of ["since 1998", "Ravi Verma", "Our classroom", "Class 10", "12 Station Road"]) {
      await expect(face).toContainText(words);
    }
    const shown = await visitor.request.get((await face.locator("figure img").getAttribute("src"))!);
    expect(shown.headers()["content-type"]).toBe("image/jpeg");
    await accessible(visitor, "the public page");
    await ready(visitor, `/hi${register}`);
    await expect(visitor.getByRole("heading", { name: hi.setu.face.contact })).toBeVisible();
    await accessible(visitor, "the public page in Hindi");

    // ── and out again ──
    await ready(head, `${inside}/people`);
    await head.getByRole("button", { name: "Remove Ravi Desk" }).click();
    await head.getByRole("button", { name: t.people.removeYes }).click();
    await expect(head.getByText("Ravi Desk was removed.")).toBeVisible();
    await ready(colleague, inside);
    await expect(colleague.getByText(t.shell.missing)).toBeVisible();
  } finally {
    await whoMayOpen(owner, "Only our own staff");
    await headContext.close();
    await colleagueContext.close();
    await parentContext.close();
    await motherContext.close();
    await visitorContext.close();
  }
});
