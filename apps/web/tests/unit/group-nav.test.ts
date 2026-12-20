// Slice 026b FR-001, FR-005: the CMS menu in groups (Learn, Read), empty sections left out, Courses kept.
import { describe, expect, it } from "vitest";
import { entryActive, groupNav, menuSections, type NavEntry, type NavItem, type NavSections } from "@/config/nav";

const item = (href: string, label = href): NavItem => ({ label, href, external: false });
const labels = { learn: "Learn", read: "Read", paths: "Learning paths" };
const all: NavSections = { courses: true, paths: false, answers: true, blog: true };

function shape(entries: NavEntry[]) {
  return entries.map((entry) =>
    entry.kind === "link" ? entry.item.href : `${entry.label}: ${entry.items.map((i) => i.href).join(" ")}`,
  );
}

const live = [item("/courses"), item("/answers"), item("/blog"), item("/institute"), item("/donate")];

describe("groupNav", () => {
  it("shows the live menu as Learn, Read, Shreeji Tutorials and Donate (US1 scenario 5)", () => {
    // Read has only the blog until Scriptures (026e) is live: a one-link group is a plain link
    expect(shape(groupNav(live, all, labels))).toEqual(["Learn: /courses /answers", "/blog", "/institute", "/donate"]);
  });

  it("gathers Read once Scriptures joins, where its first link stood", () => {
    const items = [item("/courses"), item("/blog"), item("/answers"), item("/scriptures"), item("/donate")];
    expect(shape(groupNav(items, all, labels))).toEqual([
      "Learn: /courses /answers",
      "Read: /blog /scriptures",
      "/donate",
    ]);
  });

  it("adds Learning paths under Learn once one is published", () => {
    const entries = groupNav(live, { ...all, paths: true }, labels);
    expect(shape(entries)[0]).toBe("Learn: /courses /paths /answers");
    const learn = entries[0];
    expect(learn?.kind === "group" && learn.items[1]?.label).toBe("Learning paths");
  });

  it("keeps a paths link the CMS lists itself, once", () => {
    const items = [item("/courses"), item("/paths", "Paths"), item("/answers")];
    expect(shape(groupNav(items, { ...all, paths: true }, labels))).toEqual(["Learn: /courses /paths /answers"]);
  });

  it("leaves out empty sections but never Courses (FR-005)", () => {
    const empty: NavSections = { courses: false, paths: false, answers: false, blog: false };
    expect(shape(groupNav([...live, item("/paths")], empty, labels))).toEqual(["/courses", "/institute", "/donate"]);
  });

  it("assumes content when the API sent no sections", () => {
    expect(shape(groupNav(live, null, labels))[0]).toBe("Learn: /courses /answers");
  });

  it("keeps external links and other pages in CMS order", () => {
    const external = { label: "YouTube", href: "https://youtube.com/@x", external: true };
    const items = [item("/about"), item("/courses"), external, item("/answers")];
    expect(shape(groupNav(items, all, labels))).toEqual([
      "/about",
      "Learn: /courses /answers",
      "https://youtube.com/@x",
    ]);
  });
});

describe("entryActive", () => {
  it("marks a group current when the page is inside any of its links", () => {
    const learn = groupNav(live, all, labels)[0]!;
    expect(entryActive("/answers/what-is-a-fraction", learn)).toBe(true);
    expect(entryActive("/blog", learn)).toBe(false);
  });
});

describe("menuSections", () => {
  it("heads the phone Menu with Learn, Read, Shreeji Tutorials and Support us, others last (FR-003)", () => {
    const items = [item("/donate"), item("/about"), ...live.filter((i) => i.href !== "/donate")];
    const sections = menuSections(groupNav(items, all, labels));
    expect(sections.map((s) => `${s.key}: ${s.items.map((i) => i.href).join(" ")}`)).toEqual([
      "learn: /courses /answers",
      "read: /blog",
      "institute: /institute",
      "support: /donate",
      "more: /about",
    ]);
    expect(menuSections(groupNav([item("/courses")], all, labels)).map((s) => s.items.length)).toEqual([1, 0, 0, 0, 0]);
  });
});
