// Slice 016 contracts/ui.md § Header and phone Menu: Shreeji Tutorials and Donate lead the phone Menu (research R6).
import { describe, expect, it } from "vitest";
import { menuOrder, type NavItem } from "@/config/nav";

const item = (href: string, label = href): NavItem => ({ label, href, external: false });

describe("menuOrder", () => {
  it("puts /institute, then /donate, first and keeps the rest in menu order", () => {
    const items = [item("/courses"), item("/answers"), item("/institute"), item("/donate"), item("/about")];
    expect(menuOrder(items).map((link) => link.href)).toEqual([
      "/institute",
      "/donate",
      "/courses",
      "/answers",
      "/about",
    ]);
  });

  it("without the institute link (page still a draft), Donate leads", () => {
    const items = [item("/courses"), item("/answers"), item("/donate")];
    expect(menuOrder(items).map((link) => link.href)).toEqual(["/donate", "/courses", "/answers"]);
  });

  it("leaves a menu without either link unchanged and doesn't mutate its input", () => {
    const items = [item("/courses"), item("https://blog.example.org")];
    const copy = [...items];
    expect(menuOrder(items)).toEqual(copy);
    menuOrder([item("/courses"), item("/donate")]);
    expect(items).toEqual(copy);
  });
});
