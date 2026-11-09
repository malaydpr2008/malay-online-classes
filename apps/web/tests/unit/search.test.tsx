// Slice 010: recent searches (FR-013) and the search combobox (FR-009, FR-010).
import { act, fireEvent, render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { SearchPreview } from "@/lib/search/api";
import { clearRecent, RECENT_KEY, readRecent, remember } from "@/lib/search/recent";
import en from "../../messages/en.json";

const push = vi.fn();
vi.mock("@/i18n/navigation", () => ({ useRouter: () => ({ push, back: vi.fn() }) }));

const searchPreview = vi.fn();
vi.mock("@/lib/search/api", async (original) => ({
  ...(await original<typeof import("@/lib/search/api")>()),
  searchPreview: (...args: unknown[]) => searchPreview(...args),
}));

const { SearchBox } = await import("@/components/search/client/SearchBox");

function result(kind: "course" | "lesson", key: string, title: string) {
  return {
    kind,
    key,
    title,
    context: "Python for beginners",
    path: `/courses/${key}`,
    thumbnail: null,
    fallback: false,
    lesson_count: null,
    minutes: null,
  }; // fmt: skip
}

function preview(query: string, titles: string[]): SearchPreview {
  return {
    query,
    semantic: true,
    groups: [
      { kind: "course", total: 0, results: [] },
      { kind: "lesson", total: titles.length, results: titles.map((t, n) => result("lesson", `k${n}`, t)) },
      { kind: "question", total: 0, results: [] },
      { kind: "path", total: 0, results: [] },
    ],
  } as SearchPreview;
}

function renderBox() {
  return render(
    <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Kolkata">
      <SearchBox locale="en" mode="dialog" />
    </NextIntlClientProvider>,
  );
}

async function type(text: string) {
  fireEvent.change(screen.getByRole("combobox"), { target: { value: text } });
  await act(async () => {
    await vi.advanceTimersByTimeAsync(200);
  });
}

beforeEach(() => {
  vi.useFakeTimers();
  localStorage.clear();
  push.mockReset();
  searchPreview.mockReset();
});
afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe("recent searches", () => {
  it("keeps 5, newest first, without duplicates, and clears", () => {
    for (const q of ["a1", "b2", "c3", "d4", "e5", "f6", "B2"]) remember(q);
    expect(readRecent()).toEqual(["B2", "f6", "e5", "d4", "c3"]);
    clearRecent();
    expect(readRecent()).toEqual([]);
  });

  it("survives broken or blocked storage", () => {
    localStorage.setItem(RECENT_KEY, "{not json");
    expect(readRecent()).toEqual([]);
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("quota");
    });
    expect(remember("algebra")).toEqual(["algebra"]);
  });
});

describe("search combobox", () => {
  it("shows grouped results, moves with the arrows and opens the highlighted one", async () => {
    searchPreview.mockResolvedValue(preview("loops", ["Loops in Python", "While loops"]));
    renderBox();
    await type("loops");
    expect(screen.getByText("Lessons")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("2 results");
    const input = screen.getByRole("combobox");
    fireEvent.keyDown(input, { key: "ArrowDown" });
    fireEvent.keyDown(input, { key: "ArrowDown" });
    const options = screen.getAllByRole("option");
    expect(options).toHaveLength(3); // two results + "See all results"
    expect(input).toHaveAttribute("aria-activedescendant", options[1]!.id);
    expect(options[1]).toHaveAttribute("aria-selected", "true");
    fireEvent.keyDown(input, { key: "Enter" });
    expect(push).toHaveBeenCalledWith("/courses/k1");
    expect(readRecent()).toEqual(["loops"]);
  });

  it("wraps around from the last option to the first", async () => {
    searchPreview.mockResolvedValue(preview("loops", ["Loops in Python"]));
    renderBox();
    await type("loops");
    const input = screen.getByRole("combobox");
    for (let n = 0; n < 3; n += 1) fireEvent.keyDown(input, { key: "ArrowDown" });
    expect(screen.getAllByRole("option")[0]).toHaveAttribute("aria-selected", "true");
  });

  it("never lets an older answer replace a newer one", async () => {
    let resolveSlow: (value: SearchPreview) => void = () => {};
    searchPreview
      .mockImplementationOnce(() => new Promise((resolve) => (resolveSlow = resolve)))
      .mockResolvedValueOnce(preview("python", ["Python basics"]));
    renderBox();
    await type("pyt");
    await type("python");
    await act(async () => resolveSlow(preview("pyt", ["Stale result"])));
    expect(screen.queryByText("Stale result")).not.toBeInTheDocument();
    expect(screen.getByText("Python basics")).toBeInTheDocument();
  });

  it("says when nothing matches and when search fails, without searching under 2 letters", async () => {
    searchPreview.mockResolvedValueOnce(preview("zzz", [])).mockResolvedValueOnce(null);
    renderBox();
    await type("z");
    expect(searchPreview).not.toHaveBeenCalled();
    await type("zzz");
    expect(screen.getByText("Nothing matches “zzz”.")).toBeInTheDocument();
    await type("zzzz");
    expect(screen.getAllByText("Search isn't available right now. Please try again.").length).toBeGreaterThan(0);
  });

  it("offers recent searches when empty, and fills the field from one", async () => {
    remember("algebra");
    renderBox();
    fireEvent.click(screen.getByRole("option", { name: "algebra" }));
    expect(screen.getByRole("combobox")).toHaveValue("algebra");
  });
});
