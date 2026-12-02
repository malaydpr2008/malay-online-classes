// Slice 016a (research R5, R10; contracts/ui-kit.md): the component kit stays server-renderable, every kit component
// is on the /dev/ui preview, forms use the kit's controls, and there is one course card.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

const SRC = join(__dirname, "../../src");
const UI = join(SRC, "components/ui");
const PREVIEW = join(SRC, "app/[locale]/(site)/dev/ui/page.tsx");

function files(dir: string, ext = /\.(ts|tsx)$/): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return files(path, ext);
    return ext.test(name) ? [path] : [];
  });
}

const rel = (path: string) => relative(SRC, path).replaceAll("\\", "/");

/** Kit modules usable anywhere: directly in ui/ and ui/illustrations/ (ui/client/ is the exception, R2). */
const kitFiles = () => [
  ...readdirSync(UI)
    .filter((name) => /\.tsx?$/.test(name))
    .map((name) => join(UI, name)),
  ...files(join(UI, "illustrations")),
];

/**
 * Raw form controls outside the kit: file → number allowed. Hidden inputs never count. Entries tagged
 * "016a: remove in USn" are today's debt (T049 checks that none is left).
 */
const RAW_CONTROLS_ALLOWED: Record<string, [number, string]> = {
  "components/video/Player.tsx": [2, "range sliders of the always-dark player chrome"],
  "components/donations/client/TellUsForm.tsx": [5, "016a: remove in US4"],
  "components/account/PrivacyPanel.tsx": [1, "016a: remove in US5"],
  "components/account/ProfileForm.tsx": [2, "016a: remove in US5"],
  "components/auth/fields.tsx": [2, "016a: remove in US5"],
  "components/auth/forms.tsx": [1, "016a: remove in US5"],
  "components/auth/social.tsx": [1, "016a: remove in US5"],
  "components/courses/CatalogBrowser.tsx": [3, "016a: remove in US3"],
  "components/engagement/CommentForm.tsx": [1, "016a: remove in US4"],
  "components/engagement/ReportDialog.tsx": [2, "016a: remove in US4"],
  "components/qa/client/MySuggestions.tsx": [1, "016a: remove in US4"],
  "components/qa/client/SuggestionForm.tsx": [4, "016a: remove in US4"],
  "components/qa/QuestionFilters.tsx": [1, "016a: remove in US4"],
  "components/search/client/SearchBox.tsx": [1, "016a: remove in US4"],
  "components/sharing/ShareBar.tsx": [2, "016a: remove in US4"],
  "components/shell/ThemeToggle.tsx": [
    1,
    "invisible radios inside the segmented theme control (each covers its option)",
  ],
};

function rawControls(text: string): number {
  return [...text.matchAll(/<(input|select|textarea)\b([^>]*)/g)].filter(
    ([, , attrs]) => !/type="hidden"/.test(attrs ?? ""),
  ).length;
}

describe("component kit", () => {
  it("kit modules are server components (no 'use client', no hooks)", () => {
    const offenders = kitFiles().filter((path) => {
      const text = readFileSync(path, "utf8");
      return (
        /^\s*["']use client["']/m.test(text) ||
        /\buse(State|Effect|Ref|Context|Reducer|LayoutEffect|Id|Transition|SyncExternalStore)\b/.test(text)
      );
    });
    expect(offenders.map(rel)).toEqual([]);
  });

  it("every exported kit component is shown on /dev/ui", () => {
    expect(existsSync(PREVIEW), "src/app/[locale]/(site)/dev/ui/page.tsx").toBe(true);
    const preview = readFileSync(PREVIEW, "utf8");
    const missing = kitFiles().flatMap((path) =>
      [...readFileSync(path, "utf8").matchAll(/export function ([A-Z]\w*)/g)]
        .map(([, name]) => name!)
        .filter((name) => !new RegExp(`<${name}[\\s/>]`).test(preview))
        .map((name) => `${rel(path)}: ${name}`),
    );
    expect(missing).toEqual([]);
  });

  it("form controls come from the kit", () => {
    const counts: Record<string, number> = {};
    for (const path of files(SRC, /\.tsx$/)) {
      const key = rel(path);
      if (key.startsWith("components/ui/")) continue;
      const count = rawControls(readFileSync(path, "utf8"));
      if (count) counts[key] = count;
    }
    const allowed = Object.fromEntries(Object.entries(RAW_CONTROLS_ALLOWED).map(([key, [n]]) => [key, n]));
    expect(counts).toEqual(allowed);
  });

  it("shell client components take kit classes as props instead of importing the kit (home JS budget)", () => {
    const offenders = files(join(SRC, "components/shell"))
      .filter((path) => {
        const text = readFileSync(path, "utf8");
        return /^\s*["']use client["']/m.test(text) && /from ["']@\/components\/ui\//.test(text);
      })
      .map(rel);
    expect(offenders).toEqual([]);
  });

  it("only CourseCard renders the course card", () => {
    const owners = files(SRC)
      .filter((path) => readFileSync(path, "utf8").includes('data-ui="course-card"'))
      .map(rel);
    expect(owners).toEqual(["components/courses/CourseCard.tsx"]);
  });
});
